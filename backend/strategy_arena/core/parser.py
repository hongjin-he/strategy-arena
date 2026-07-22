"""
Strategy Arena — NL → Strategy Parser
Converts natural language trading insights into StrategySchema objects.

Usage:
    # Mock mode (default, no API key needed)
    parser = StrategyParser(use_mock=True)

    # Real mode (set ANTHROPIC_API_KEY in environment)
    parser = StrategyParser(use_mock=False)

    schema = parser.parse("当MACD金叉且成交量放大时买入，止损5%", Market.A_SHARE)
"""

from __future__ import annotations
import json
import os
from typing import Optional

from .schema import (
    StrategySchema, Market, Engine, TradingSchool,
    EntryCondition, Indicator, ExitConditions,
    PositionSizing, BacktestConfig, MARKET_ENGINE_MAP,
)

# ---------------------------------------------------------------------------
# System prompt sent to Claude — defines the parsing contract
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """You are an expert quantitative trading strategy parser.

Your task: convert a user's natural language trading insight into a structured JSON object.

OUTPUT FORMAT (strict JSON, no markdown):
{
  "school": "custom",
  "universe": "<stock universe or trading pair>",
  "entry": {
    "indicators": [
      {"name": "<indicator>", "signal": "<signal>", "timeframe": "1D", "params": {}}
    ],
    "logic": "AND"
  },
  "exit": {
    "stop_loss_pct": <float or null>,
    "take_profit_pct": <float or null>,
    "trailing_stop_pct": <float or null>,
    "time_based_exit_days": <int or null>,
    "indicator_exit": null
  },
  "position_sizing": {
    "method": "fixed_fraction",
    "fraction": 0.1,
    "max_positions": 10,
    "max_single_position_pct": 0.3
  },
  "backtest_config": {
    "start_date": "2018-01-01",
    "end_date": "2024-12-31",
    "initial_capital": 100000.0,
    "benchmark": "CSI300",
    "commission_rate": 0.0003,
    "slippage_bps": 5.0
  }
}

RULES:
- Extract EVERY condition mentioned (technical indicators, volume, price patterns, time filters)
- Infer reasonable defaults for anything not specified (stop loss 5% if not mentioned and market is A_SHARE)
- indicator names: MACD, RSI, MA, EMA, BOLL, VOLUME, KDJ, ATR, VWAP, OBV, etc.
- signals: golden_cross, death_cross, above_threshold, below_threshold, breakout, breakdown, oversold, overbought
- timeframes: 1m, 5m, 15m, 1H, 4H, 1D, 1W
- school classification: wyckoff | livermore | baifanv | liangsheng | macro_fundamental | xu_xiang | custom
- universe defaults: A_SHARE→CSI300, US→SP500, CRYPTO→BTC/USDT, TW→TWSE50, HK→HSI, FX→EURUSD
- Output ONLY valid JSON. No explanation, no markdown."""


# ---------------------------------------------------------------------------
# Mock responses — realistic examples per market
# ---------------------------------------------------------------------------

_MOCK_RESPONSES: dict[Market, dict] = {
    Market.A_SHARE: {
        "school": "custom",
        "universe": "CSI300",
        "entry": {
            "indicators": [
                {"name": "MACD", "signal": "golden_cross", "timeframe": "1D", "params": {"fast": 12, "slow": 26, "signal": 9}},
                {"name": "VOLUME", "signal": "above_threshold", "timeframe": "1D", "params": {"ratio": 1.5, "reference_period": 20}},
            ],
            "logic": "AND",
        },
        "exit": {
            "stop_loss_pct": 0.05,
            "take_profit_pct": 0.20,
            "trailing_stop_pct": None,
            "time_based_exit_days": None,
            "indicator_exit": None,
        },
        "position_sizing": {"method": "fixed_fraction", "fraction": 0.1, "max_positions": 10, "max_single_position_pct": 0.3},
        "backtest_config": {"start_date": "2018-01-01", "end_date": "2024-12-31", "initial_capital": 100000.0, "benchmark": "CSI300", "commission_rate": 0.0003, "slippage_bps": 5.0},
    },
    Market.US: {
        "school": "livermore",
        "universe": "SP500",
        "entry": {
            "indicators": [
                {"name": "MA", "signal": "golden_cross", "timeframe": "1D", "params": {"fast": 50, "slow": 200}},
                {"name": "RSI", "signal": "above_threshold", "timeframe": "1D", "params": {"period": 14, "threshold": 50}},
            ],
            "logic": "AND",
        },
        "exit": {
            "stop_loss_pct": 0.08,
            "take_profit_pct": None,
            "trailing_stop_pct": 0.05,
            "time_based_exit_days": None,
            "indicator_exit": None,
        },
        "position_sizing": {"method": "fixed_fraction", "fraction": 0.05, "max_positions": 20, "max_single_position_pct": 0.2},
        "backtest_config": {"start_date": "2018-01-01", "end_date": "2024-12-31", "initial_capital": 100000.0, "benchmark": "SPY", "commission_rate": 0.0001, "slippage_bps": 2.0},
    },
    Market.CRYPTO: {
        "school": "custom",
        "universe": "BTC/USDT",
        "entry": {
            "indicators": [
                {"name": "EMA", "signal": "golden_cross", "timeframe": "4H", "params": {"fast": 12, "slow": 26}},
                {"name": "RSI", "signal": "oversold", "timeframe": "4H", "params": {"period": 14, "threshold": 30}},
            ],
            "logic": "AND",
        },
        "exit": {
            "stop_loss_pct": 0.03,
            "take_profit_pct": 0.10,
            "trailing_stop_pct": None,
            "time_based_exit_days": None,
            "indicator_exit": None,
        },
        "position_sizing": {"method": "fixed_fraction", "fraction": 0.02, "max_positions": 5, "max_single_position_pct": 0.4},
        "backtest_config": {"start_date": "2020-01-01", "end_date": "2024-12-31", "initial_capital": 10000.0, "benchmark": "BTC/USDT", "commission_rate": 0.001, "slippage_bps": 10.0},
    },
}


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

class StrategyParser:
    """
    Parse natural language trading insights into StrategySchema.

    Set USE_MOCK=false in environment and provide ANTHROPIC_API_KEY to use Claude.
    """

    def __init__(self, use_mock: Optional[bool] = None):
        if use_mock is None:
            use_mock = os.environ.get("USE_MOCK", "true").lower() == "true"
        self.use_mock = use_mock

        if not use_mock:
            try:
                import anthropic
                self._client = anthropic.Anthropic(
                    api_key=os.environ["ANTHROPIC_API_KEY"]
                )
            except ImportError:
                raise RuntimeError("anthropic package not installed. Run: pip install anthropic")
            except KeyError:
                raise RuntimeError("ANTHROPIC_API_KEY environment variable not set")

    def parse(self, raw_insight: str, market: Market) -> StrategySchema:
        """Convert natural language insight to StrategySchema."""
        if self.use_mock:
            parsed = self._mock_parse(market)
        else:
            parsed = self._claude_parse(raw_insight, market)

        return StrategySchema(
            raw_insight=raw_insight,
            market=market,
            engine=MARKET_ENGINE_MAP[market],
            **parsed,
        )

    def _claude_parse(self, raw_insight: str, market: Market) -> dict:
        """Call Claude API and parse the JSON response."""
        user_message = (
            f"Trading insight: {raw_insight}\n"
            f"Market: {market.value}\n\n"
            "Convert this to the strategy JSON schema."
        )

        response = self._client.messages.create(
            model="claude-opus-4-8",
            max_tokens=1024,
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )

        raw_json = response.content[0].text.strip()
        # Strip markdown code fences if present
        if raw_json.startswith("```"):
            raw_json = raw_json.split("```")[1]
            if raw_json.startswith("json"):
                raw_json = raw_json[4:]
        return json.loads(raw_json)

    def _mock_parse(self, market: Market) -> dict:
        """Return a realistic mock response for the given market."""
        # Fall back to A_SHARE mock for markets without a dedicated mock
        return _MOCK_RESPONSES.get(market, _MOCK_RESPONSES[Market.A_SHARE])
