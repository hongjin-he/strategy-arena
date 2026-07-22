"""
Strategy Arena — FastAPI Backend
"""

from __future__ import annotations
from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Literal
import uuid

from ..core.schema import Market, StrategySchema, PerformanceMetrics, LeaderboardEntry, TradingSchool
from ..core.parser import StrategyParser
from ..engines.qlib_adapter import QLibAdapter
from ..engines.lean_adapter import LEANAdapter
from ..engines.freqtrade_adapter import FreqtradeAdapter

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
_job_to_strategy: dict[str, str] = {}  # job_id → strategy_id
_jobs: dict[str, str] = {}             # job_id → status

parser = StrategyParser()
engines = {
    Market.A_SHARE: QLibAdapter(),
    Market.US:      LEANAdapter(),
    Market.FX:      LEANAdapter(),
    Market.CRYPTO:  FreqtradeAdapter(),
    # Market.TW: ShioajiAdapter(),  # wire up when shioaji dep is available
    # Market.HK: FutuAdapter(),
}

# All legend schools
def _get_school_map():
    from ..legends.wyckoff import WyckoffTrader
    from ..legends.livermore import LivermoreSchool
    from ..legends.baifanv import BaifanvSchool
    from ..legends.liangsheng import LiangshengSchool
    from ..legends.macro_fundamental import MacroFundamentalSchool
    from ..legends.xu_xiang import XuXiangSchool
    return {
        TradingSchool.WYCKOFF:           WyckoffTrader(),
        TradingSchool.LIVERMORE:         LivermoreSchool(),
        TradingSchool.BAIFANV:           BaifanvSchool(),
        TradingSchool.LIANGSHENG:        LiangshengSchool(),
        TradingSchool.MACRO_FUNDAMENTAL: MacroFundamentalSchool(),
        TradingSchool.XU_XIANG:         XuXiangSchool(),
    }


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class ParseRequest(BaseModel):
    insight: str
    market: Market


class ParseResponse(BaseModel):
    strategy_id: str
    strategy: StrategySchema


class BacktestRequest(BaseModel):
    strategy_id: str


class BacktestJobResponse(BaseModel):
    job_id: str
    strategy_id: str
    status: str


class LegendRequest(BaseModel):
    school: TradingSchool
    market: Market


class ExplainRequest(BaseModel):
    school: TradingSchool
    market_context: dict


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
    return ParseResponse(strategy_id=schema.strategy_id, strategy=schema)


@app.post("/api/v1/backtest", response_model=BacktestJobResponse)
def submit_backtest(req: BacktestRequest, background_tasks: BackgroundTasks):
    """Submit a backtest job (async). Poll /api/v1/backtest/{job_id} for result."""
    if req.strategy_id not in _strategies:
        raise HTTPException(status_code=404, detail="Strategy not found. Call /parse first.")

    job_id = str(uuid.uuid4())
    _jobs[job_id] = "pending"
    _job_to_strategy[job_id] = req.strategy_id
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

    return {"job_id": job_id, "status": "done", "result": _results.get(job_id)}


@app.get("/api/v1/leaderboard")
def get_leaderboard(
    market: Optional[Market] = None,
    school: Optional[TradingSchool] = None,
    sort_by: Literal["sharpe_ratio", "annual_return_pct", "calmar_ratio"] = "sharpe_ratio",
    limit: int = Query(default=20, le=100),
):
    """Return ranked strategies."""
    entries = []
    for job_id, metrics in _results.items():
        strategy_id = _job_to_strategy.get(job_id)
        if not strategy_id:
            continue
        schema = _strategies.get(strategy_id)
        if not schema:
            continue
        if market and schema.market != market:
            continue
        if school and schema.school != school:
            continue
        entries.append({
            "strategy_id": strategy_id,
            "raw_insight": schema.raw_insight,
            "market": schema.market,
            "school": schema.school,
            "annual_return_pct": metrics.annual_return_pct,
            "monthly_return_pct": metrics.monthly_return_pct,
            "daily_return_pct": metrics.daily_return_pct,
            "sharpe_ratio": metrics.sharpe_ratio,
            "max_drawdown_pct": metrics.max_drawdown_pct,
            "calmar_ratio": metrics.calmar_ratio,
            "win_rate": metrics.win_rate,
            "total_trades": metrics.total_trades,
            "computed_at": metrics.computed_at,
        })

    # Sort and rank
    entries.sort(key=lambda e: e[sort_by], reverse=True)
    for i, e in enumerate(entries[:limit]):
        e["rank"] = i + 1

    return {"entries": entries[:limit], "total": len(entries)}


@app.post("/api/v1/legends/strategy", response_model=ParseResponse)
def get_legend_strategy(req: LegendRequest):
    """Get the canonical strategy for a given legend trader school and market."""
    school_map = _get_school_map()
    trader = school_map.get(req.school)
    if not trader:
        raise HTTPException(status_code=501, detail=f"School {req.school} not yet implemented")
    if not trader.supports_market(req.market):
        raise HTTPException(status_code=422, detail=f"{req.school} does not support {req.market}")

    schema = trader.get_strategy(req.market)
    _strategies[schema.strategy_id] = schema
    return ParseResponse(strategy_id=schema.strategy_id, strategy=schema)


@app.post("/api/v1/legends/explain")
def explain_market(req: ExplainRequest):
    """Get a legend trader's natural-language analysis of current market conditions."""
    school_map = _get_school_map()
    trader = school_map.get(req.school)
    if not trader:
        raise HTTPException(status_code=501, detail=f"School {req.school} not yet implemented")
    return {"explanation": trader.explain_signal(req.market_context)}


# ---------------------------------------------------------------------------
# Background task
# ---------------------------------------------------------------------------

def _run_backtest(job_id: str, strategy_id: str) -> None:
    _jobs[job_id] = "running"
    try:
        schema = _strategies[strategy_id]
        engine = engines.get(schema.market)
        if not engine:
            # Fall back to QLib mock for unsupported markets
            engine = QLibAdapter()
        metrics = engine.run(schema)
        _results[job_id] = metrics
        _jobs[job_id] = "done"
    except Exception as exc:
        print(f"Backtest failed for job {job_id}: {exc}")
        _jobs[job_id] = "failed"
