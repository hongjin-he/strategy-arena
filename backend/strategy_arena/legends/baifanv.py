from ..core.schema import (
    Market, TradingSchool, Engine, StrategySchema, EntryCondition,
    ExitConditions, PositionSizing, BacktestConfig, Indicator, SchoolProfile
)
from .base import LegendTrader
import uuid


class BaifanvSchool(LegendTrader):
    """
    白髮女 (Bai Fa Nv) — A股散戶傳奇，以突破頸線+量能放大為核心信號。
    Known for identifying key resistance breakouts with volume confirmation
    in A-share individual stocks. Focuses on stock selection via technical
    pattern recognition combined with market sentiment analysis.
    """

    @property
    def profile(self) -> SchoolProfile:
        return SchoolProfile(
            school=TradingSchool.BAIFANV,
            name="白髮女 — Breakout Neckline School",
            chinese_name="白髮女突破頸線派",
            core_principle=(
                "Find stocks that have formed a solid base (cup-and-handle or double-bottom), "
                "then buy the decisive neckline breakout on explosive volume. "
                "The market punishes those who buy before confirmation."
            ),
            key_signals=[
                "Neckline breakout: close above prior resistance with gap or strong candle",
                "Volume spike: 3× average on breakout day",
                "MACD histogram turning positive on breakout",
                "Prior base duration ≥ 20 trading days (prevents false breakouts)",
            ],
            risk_approach="Stop below neckline. If price re-tests neckline and holds, add; if it breaks, exit immediately.",
            suitable_markets=[Market.A_SHARE],
        )

    def get_strategy(self, market: Market) -> StrategySchema:
        # White-hair woman strategy is A-share specialized
        # For other markets we adapt the breakout pattern logic
        if market == Market.A_SHARE:
            universe = "CSI500"  # Mid-cap where breakouts are more explosive
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="PRICE", signal="close_above_resistance_20d", timeframe="1D"),
                    Indicator(name="VOLUME", signal="ratio>3.0", timeframe="1D"),
                    Indicator(name="MACD", signal="histogram_positive", timeframe="1D"),
                    Indicator(name="BASE", signal="consolidation_days>20", timeframe="1D"),
                ],
            )
            exit = ExitConditions(
                stop_loss_pct=0.07,
                take_profit_pct=0.20,
                trailing_stop_pct=0.10,
            )
        else:
            # Adapt for other markets with similar breakout logic
            universe = "SP500" if market == Market.US else "TOP100"
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="PRICE", signal="breakout_resistance", timeframe="1D"),
                    Indicator(name="VOLUME", signal="ratio>2.0", timeframe="1D"),
                    Indicator(name="RSI", signal="above_50", timeframe="1D"),
                ],
            )
            exit = ExitConditions(stop_loss_pct=0.08, trailing_stop_pct=0.12)

        return StrategySchema(
            strategy_id=str(uuid.uuid4()),
            raw_insight=f"白髮女頸線突破策略 for {market.value}",
            market=market,
            engine=Engine.QLIB if market == Market.A_SHARE else Engine.LEAN,
            school=TradingSchool.BAIFANV,
            universe=universe,
            entry=entry,
            exit=exit,
            position_sizing=PositionSizing(fraction=0.15, max_positions=4),
            backtest_config=BacktestConfig(start_date="2018-01-01", end_date="2024-12-31", initial_capital=500_000),
        )

    def explain_signal(self, market_context: dict) -> str:
        resistance_distance_pct = market_context.get("resistance_distance_pct", 5.0)
        volume_ratio = market_context.get("volume_ratio", 1.0)
        base_days = market_context.get("base_days", 0)
        macd_histogram = market_context.get("macd_histogram", 0)
        breakout_today = market_context.get("breakout_today", False)

        parts = []

        # Base quality
        if base_days >= 20:
            parts.append(
                f"✅ Solid base: {base_days} days of consolidation detected. "
                "This is the foundation 白髮女 looks for — patience is being rewarded."
            )
        elif base_days >= 10:
            parts.append(f"⚠️ Base forming ({base_days} days). Needs more time — wait for ≥20 days before expecting a valid breakout.")
        else:
            parts.append(f"❌ No base: Only {base_days} days consolidation. High-risk for false breakout.")

        # Breakout signal
        if breakout_today and volume_ratio >= 3.0:
            parts.append(
                f"🚨 BREAKOUT CONFIRMED: Closing above resistance with {volume_ratio:.1f}x volume surge. "
                "This is the 白髮女 entry signal — buy on close or next open gap."
            )
        elif resistance_distance_pct < 2.0 and volume_ratio >= 2.0:
            parts.append(
                f"Near breakout: Price within {resistance_distance_pct:.1f}% of resistance, "
                f"volume at {volume_ratio:.1f}x. Ready to act on confirmation."
            )
        elif resistance_distance_pct < 5.0:
            parts.append(
                f"Approaching resistance ({resistance_distance_pct:.1f}% away). "
                "Watch closely but do not anticipate — only buy the confirmed breakout."
            )

        # MACD confirmation
        if macd_histogram > 0:
            parts.append("MACD histogram is positive — momentum aligns with potential breakout.")
        else:
            parts.append("MACD histogram still negative — even if price breaks out, require volume ≥3× for confirmation.")

        return " | ".join(parts)
