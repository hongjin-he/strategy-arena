"""
Strategy Arena — FastAPI Backend
"""

from __future__ import annotations
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import uuid

from ..core.schema import Market, StrategySchema, PerformanceMetrics, LeaderboardEntry, TradingSchool
from ..core.parser import StrategyParser
from ..engines.qlib_adapter import QLibAdapter

app = FastAPI(
    title="Strategy Arena API",
    description="Natural language to backtested trading strategy — global markets",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# In-memory stores (replace with PostgreSQL + Redis in production)
# ---------------------------------------------------------------------------
_strategies: dict[str, StrategySchema] = {}
_results: dict[str, PerformanceMetrics] = {}
_jobs: dict[str, str] = {}  # job_id → "pending" | "running" | "done" | "failed"

parser = StrategyParser()
engines = {
    Market.A_SHARE: QLibAdapter(),
    # Market.US: LEANAdapter(),        # wire up when ready
    # Market.CRYPTO: FreqtradeAdapter(),
}


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class ParseRequest(BaseModel):
    insight: str
    market: Market


class ParseResponse(BaseModel):
    strategy_id: str
    schema: StrategySchema


class BacktestRequest(BaseModel):
    strategy_id: str


class BacktestJobResponse(BaseModel):
    job_id: str
    strategy_id: str
    status: str


class LegendRequest(BaseModel):
    school: TradingSchool
    market: Market


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return {"status": "ok", "version": "0.1.0"}


@app.post("/api/v1/parse", response_model=ParseResponse)
def parse_insight(req: ParseRequest):
    """Convert natural language insight to structured strategy schema."""
    try:
        schema = parser.parse(req.insight, req.market)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    _strategies[schema.strategy_id] = schema
    return ParseResponse(strategy_id=schema.strategy_id, schema=schema)


@app.post("/api/v1/backtest", response_model=BacktestJobResponse)
def submit_backtest(req: BacktestRequest, background_tasks: BackgroundTasks):
    """Submit a backtest job (async). Poll /api/v1/backtest/{job_id} for result."""
    if req.strategy_id not in _strategies:
        raise HTTPException(status_code=404, detail="Strategy not found. Call /parse first.")

    job_id = str(uuid.uuid4())
    _jobs[job_id] = "pending"
    background_tasks.add_task(_run_backtest, job_id, req.strategy_id)
    return BacktestJobResponse(job_id=job_id, strategy_id=req.strategy_id, status="pending")


@app.get("/api/v1/backtest/{job_id}")
def get_backtest_result(job_id: str):
    """Poll backtest job status and retrieve result when done."""
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    status = _jobs[job_id]
    if status != "done":
        return {"job_id": job_id, "status": status}

    strategy_id = next(
        (sid for sid, _ in _strategies.items() if sid in _results),
        None,
    )
    return {"job_id": job_id, "status": "done", "result": _results.get(job_id)}


@app.get("/api/v1/leaderboard", response_model=List[LeaderboardEntry])
def get_leaderboard(
    market: Optional[Market] = None,
    school: Optional[TradingSchool] = None,
    limit: int = 50,
):
    """Return ranked strategies by annual return."""
    entries = []
    for i, (sid, metrics) in enumerate(
        sorted(_results.items(), key=lambda x: x[1].annual_return_pct, reverse=True)[:limit]
    ):
        schema = _strategies.get(sid)
        if not schema:
            continue
        if market and schema.market != market:
            continue
        if school and schema.school != school:
            continue
        entries.append(LeaderboardEntry(
            rank=i + 1,
            strategy_id=sid,
            author="anonymous",
            raw_insight=schema.raw_insight,
            market=schema.market,
            school=schema.school,
            annual_return_pct=metrics.annual_return_pct,
            monthly_return_pct=metrics.monthly_return_pct,
            daily_return_pct=metrics.daily_return_pct,
            sharpe_ratio=metrics.sharpe_ratio,
            max_drawdown_pct=metrics.max_drawdown_pct,
        ))
    return entries


@app.post("/api/v1/legends/strategy", response_model=ParseResponse)
def get_legend_strategy(req: LegendRequest):
    """Get the canonical strategy for a given legend trader school and market."""
    from ..legends.wyckoff import WyckoffTrader
    # from ..legends.livermore import LivermoreTrader  # wire up progressively

    school_map = {
        TradingSchool.WYCKOFF: WyckoffTrader(),
    }

    trader = school_map.get(req.school)
    if not trader:
        raise HTTPException(status_code=501, detail=f"School {req.school} not yet implemented")
    if not trader.supports_market(req.market):
        raise HTTPException(status_code=422, detail=f"{req.school} does not support {req.market}")

    schema = trader.get_strategy(req.market)
    _strategies[schema.strategy_id] = schema
    return ParseResponse(strategy_id=schema.strategy_id, schema=schema)


@app.post("/api/v1/legends/explain")
def explain_market(school: TradingSchool, market_context: dict):
    """Get a legend trader's natural-language analysis of current market conditions."""
    from ..legends.wyckoff import WyckoffTrader
    school_map = {TradingSchool.WYCKOFF: WyckoffTrader()}
    trader = school_map.get(school)
    if not trader:
        raise HTTPException(status_code=501, detail=f"School {school} not yet implemented")
    return {"explanation": trader.explain_signal(market_context)}


# ---------------------------------------------------------------------------
# Background task
# ---------------------------------------------------------------------------

def _run_backtest(job_id: str, strategy_id: str) -> None:
    _jobs[job_id] = "running"
    try:
        schema = _strategies[strategy_id]
        engine = engines.get(schema.market)
        if not engine:
            _jobs[job_id] = "failed"
            return
        metrics = engine.run(schema)
        _results[job_id] = metrics
        _jobs[job_id] = "done"
    except Exception:
        _jobs[job_id] = "failed"
