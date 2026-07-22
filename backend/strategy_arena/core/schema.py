"""
Strategy Arena — Core Data Schema
All trading strategies share this canonical representation,
regardless of market or backtesting engine.
"""

from __future__ import annotations
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
import uuid


# ---------------------------------------------------------------------------
# Market & Engine Enums
# ---------------------------------------------------------------------------

class Market(str, Enum):
    A_SHARE = "A_SHARE"   # A股 → QLib
    US      = "US"         # 美股/外匯 → QuantConnect LEAN
    CRYPTO  = "CRYPTO"     # 加密貨幣 → Freqtrade
    TW      = "TW"         # 台股 → Shioaji
    HK      = "HK"         # 港股 → Futu OpenD
    FX      = "FX"         # 外匯 → QuantConnect LEAN


class Engine(str, Enum):
    QLIB       = "qlib"
    LEAN       = "lean"
    FREQTRADE  = "freqtrade"
    SHIOAJI    = "shioaji"
    FUTU       = "futu"


MARKET_ENGINE_MAP: Dict[Market, Engine] = {
    Market.A_SHARE: Engine.QLIB,
    Market.US:      Engine.LEAN,
    Market.CRYPTO:  Engine.FREQTRADE,
    Market.TW:      Engine.SHIOAJI,
    Market.HK:      Engine.FUTU,
    Market.FX:      Engine.LEAN,
}


class TradingSchool(str, Enum):
    WYCKOFF          = "wyckoff"           # 威科夫量價關係派
    LIVERMORE        = "livermore"         # 利弗莫爾趨勢動量派
    BAIFANV          = "baifanv"           # 白髮女突破瓶頸派
    LIANGSHENG       = "liangsheng"        # 梁聖量化統計派
    MACRO_FUNDAMENTAL = "macro_fundamental" # 達利歐/巴菲特宏觀基本面派
    XU_XIANG         = "xu_xiang"          # 徐翔A股游資派
    CUSTOM           = "custom"            # 用戶自定義


# ---------------------------------------------------------------------------
# Sub-models
# ---------------------------------------------------------------------------

class Indicator(BaseModel):
    name: str                              # e.g. "MACD", "RSI", "VOLUME"
    signal: str                            # e.g. "golden_cross", "above_threshold"
    timeframe: str = "1D"                  # "1m","5m","1H","1D","1W"
    params: Dict[str, Any] = Field(default_factory=dict)  # indicator-specific params


class EntryCondition(BaseModel):
    indicators: List[Indicator]
    logic: str = "AND"                     # "AND" | "OR"


class ExitConditions(BaseModel):
    stop_loss_pct: Optional[float] = None           # 0.05 = 5%
    take_profit_pct: Optional[float] = None
    trailing_stop_pct: Optional[float] = None
    time_based_exit_days: Optional[int] = None
    indicator_exit: Optional[List[Indicator]] = None  # e.g. death cross


class PositionSizing(BaseModel):
    method: str = "fixed_fraction"         # "fixed_fraction" | "kelly" | "equal_weight"
    fraction: float = Field(0.1, ge=0.001, le=1.0)
    max_positions: int = Field(10, ge=1, le=100)
    max_single_position_pct: float = Field(0.3, ge=0.01, le=1.0)


class BacktestConfig(BaseModel):
    start_date: str = "2018-01-01"
    end_date: str = "2024-12-31"
    initial_capital: float = 100_000.0
    benchmark: str = "CSI300"              # index to compare against
    commission_rate: float = 0.0003        # 0.03% per trade
    slippage_bps: float = 5.0             # 5 basis points


# ---------------------------------------------------------------------------
# Core Strategy Schema
# ---------------------------------------------------------------------------

class StrategySchema(BaseModel):
    strategy_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    raw_insight: str                        # original natural language input
    market: Market
    engine: Engine                          # auto-set from market if not provided
    school: TradingSchool = TradingSchool.CUSTOM
    universe: str = "CSI300"               # stock universe / trading pair
    entry: EntryCondition
    exit: ExitConditions
    position_sizing: PositionSizing = Field(default_factory=PositionSizing)
    backtest_config: BacktestConfig = Field(default_factory=BacktestConfig)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def from_market(cls, market: Market, **kwargs) -> "StrategySchema":
        """Auto-assign engine from market."""
        kwargs["engine"] = MARKET_ENGINE_MAP[market]
        return cls(market=market, **kwargs)


# ---------------------------------------------------------------------------
# Performance Result Schema (output of backtesting)
# ---------------------------------------------------------------------------

class PerformanceMetrics(BaseModel):
    strategy_id: str
    total_return_pct: float
    annual_return_pct: float
    monthly_return_pct: float
    daily_return_pct: float
    sharpe_ratio: float
    max_drawdown_pct: float
    calmar_ratio: float
    win_rate: float
    avg_holding_days: float
    total_trades: int
    alpha: float                            # vs benchmark
    beta: float
    information_ratio: float
    equity_curve: List[float]              # daily portfolio value series
    computed_at: str                        # ISO timestamp


class LeaderboardEntry(BaseModel):
    rank: Optional[int] = None
    strategy_id: str
    author: Optional[str] = "anonymous"
    raw_insight: str
    market: Market
    school: TradingSchool
    annual_return_pct: float
    monthly_return_pct: float
    daily_return_pct: float
    sharpe_ratio: float
    max_drawdown_pct: float
    calmar_ratio: float = 0.0
    win_rate: float = 0.0
    total_trades: int = 0
    computed_at: Optional[str] = None


class SchoolProfile(BaseModel):
    school: TradingSchool
    name: str
    chinese_name: str
    core_principle: str
    key_signals: List[str]
    risk_approach: str
    suitable_markets: List[Market]
