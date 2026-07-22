from ..core.schema import (
    Market, TradingSchool, Engine, StrategySchema, EntryCondition,
    ExitConditions, PositionSizing, BacktestConfig, Indicator, SchoolProfile
)
from .base import LegendTrader
import uuid


class LivermoreSchool(LegendTrader):
    @property
    def profile(self) -> SchoolProfile:
        return SchoolProfile(
            school=TradingSchool.LIVERMORE,
            name="Jesse Livermore — Trend Momentum School",
            chinese_name="利弗莫爾趨勢動量派",
            core_principle=(
                "Trade in the direction of the main trend. Buy at pivot point breakouts "
                "when price has built a proper base. Never average down. Cut losses immediately."
            ),
            key_signals=[
                "Pivot point breakout above prior reaction high",
                "Price forming a line (tight consolidation 2–3 weeks)",
                "New 52-week high on expanding volume",
                "Trend confirmation: higher highs and higher lows sequence",
            ],
            risk_approach="Strict 8% stop from entry; never hold a losing position overnight in a bear trend.",
            suitable_markets=[Market.US, Market.A_SHARE, Market.HK],
        )

    def get_strategy(self, market: Market) -> StrategySchema:
        if market in (Market.US, Market.HK):
            universe = "SP500" if market == Market.US else "HSI50"
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="PRICE", signal="breakout_52w_high", timeframe="1D"),
                    Indicator(name="VOLUME", signal="ratio>1.5", timeframe="1D"),
                    Indicator(name="TREND", signal="higher_highs_20d", timeframe="1D"),
                ],
            )
            exit = ExitConditions(stop_loss_pct=0.08, trailing_stop_pct=0.12)
        else:  # A_SHARE
            universe = "CSI300"
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="PRICE", signal="breakout_20d_high", timeframe="1D"),
                    Indicator(name="VOLUME", signal="ratio>2.0", timeframe="1D"),
                    Indicator(name="MA", signal="price_above_ma60", timeframe="1D"),
                ],
            )
            exit = ExitConditions(stop_loss_pct=0.07, trailing_stop_pct=0.10)

        return StrategySchema(
            strategy_id=str(uuid.uuid4()),
            raw_insight=f"Livermore pivot breakout strategy for {market.value}",
            market=market,
            engine=Engine.QLIB if market == Market.A_SHARE else Engine.LEAN,
            school=TradingSchool.LIVERMORE,
            universe=universe,
            entry=entry,
            exit=exit,
            position_sizing=PositionSizing(fraction=0.10, max_positions=5),
            backtest_config=BacktestConfig(start_date="2018-01-01", end_date="2024-12-31", initial_capital=1_000_000),
        )

    def explain_signal(self, market_context: dict) -> str:
        price_vs_52w_high = market_context.get("price_vs_52w_high_pct", -10)
        volume_ratio = market_context.get("volume_ratio", 1.0)
        trend_direction = market_context.get("trend_direction", "neutral")
        consolidation_days = market_context.get("consolidation_days", 0)

        parts = []

        if price_vs_52w_high > -2 and volume_ratio > 1.5:
            parts.append(
                f"STRONG BUY SIGNAL: Price is within {abs(price_vs_52w_high):.1f}% of 52-week high "
                f"with volume at {volume_ratio:.1f}x average — classic Livermore pivot breakout setup."
            )
        elif price_vs_52w_high > -5:
            parts.append(
                f"WATCH: Price approaching 52-week high ({abs(price_vs_52w_high):.1f}% away). "
                "Wait for a decisive breakout on volume before entering."
            )
        else:
            parts.append(
                f"No signal: Price is {abs(price_vs_52w_high):.1f}% below 52-week high. "
                "Livermore only buys new highs, never chase recovering stocks."
            )

        if consolidation_days >= 10:
            parts.append(
                f"Positive structure: {consolidation_days}-day tight consolidation visible. "
                "This 'line' formation often precedes explosive moves."
            )

        if trend_direction == "uptrend":
            parts.append("Trend is intact (higher highs and higher lows). Trade with the trend.")
        elif trend_direction == "downtrend":
            parts.append(
                "WARNING: Broad trend is down. Livermore's rule: never trade against the main trend. "
                "Sit in cash or consider short side only."
            )

        return " | ".join(parts) if parts else "Insufficient market data for Livermore analysis."
