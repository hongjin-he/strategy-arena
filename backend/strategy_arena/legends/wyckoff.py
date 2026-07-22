"""
Strategy Arena — Wyckoff School (威科夫量價關係派)

Core thesis: Price and volume together reveal the intentions of the "Composite Operator"
(large institutional money). Markets move through predictable cycles of:
  Accumulation → Markup → Distribution → Markdown

Key signals:
  - Accumulation phase: low volume on down days, expanding volume on up days
  - Spring: price briefly dips below support then snaps back on low volume (trap)
  - Upthrust: price briefly breaks above resistance then reverses (trap)
  - Sign of Strength (SOS): wide spread up day on high volume after accumulation
  - Last Point of Support (LPS): shallow pullback after SOS on low volume = entry
"""

from ..core.schema import (
    StrategySchema, Market, TradingSchool,
    EntryCondition, Indicator, ExitConditions,
    PositionSizing, BacktestConfig, MARKET_ENGINE_MAP,
)
from .base import LegendTrader, SchoolProfile


class WyckoffTrader(LegendTrader):

    @property
    def profile(self) -> SchoolProfile:
        return SchoolProfile(
            school=TradingSchool.WYCKOFF,
            name_en="Wyckoff Price-Volume School",
            name_zh="威科夫量價關係派",
            representative="Richard D. Wyckoff (1873–1934)",
            philosophy="Price and volume together reveal what the composite operator is doing; "
                       "never fight the tape, read it.",
            core_principles=[
                "The Law of Supply and Demand: price rises when demand exceeds supply",
                "The Law of Cause and Effect: accumulation (cause) precedes markup (effect)",
                "The Law of Effort and Result: volume effort should match price result; "
                "divergence signals manipulation",
                "Accumulation = flat range + high volume on down days + low volume on up days",
                "Spring = fake breakdown below support on low volume → reversal signal",
                "Sign of Strength (SOS) = wide spread up day on above-average volume after spring",
                "Last Point of Support (LPS) = pullback after SOS on shrinking volume = optimal entry",
            ],
            suitable_markets=[Market.A_SHARE, Market.US, Market.HK, Market.CRYPTO],
            typical_holding_period="weeks to months",
            risk_profile="moderate",
        )

    def get_strategy(self, market: Market) -> StrategySchema:
        """
        Wyckoff LPS entry strategy:
        Enter after Sign of Strength, on the first pullback to support (LPS).
        Volume must shrink on the pullback confirming weak supply.
        Exit on distribution signals or trailing stop.
        """
        universe_map = {
            Market.A_SHARE: "CSI300",
            Market.US: "SP500",
            Market.HK: "HSI",
            Market.CRYPTO: "BTC/USDT",
        }
        benchmark_map = {
            Market.A_SHARE: "CSI300",
            Market.US: "SPY",
            Market.HK: "HSI",
            Market.CRYPTO: "BTC/USDT",
        }

        return StrategySchema(
            raw_insight=(
                "Wyckoff LPS entry: price must be in an accumulation range for at least 20 bars, "
                "volume shrinking on pullbacks, expanding on rallies. "
                "Enter on first pullback after Sign of Strength (SOS). "
                "Stop loss below the spring low. Trail stop as LPS levels form."
            ),
            market=market,
            engine=MARKET_ENGINE_MAP[market],
            school=TradingSchool.WYCKOFF,
            universe=universe_map.get(market, "CSI300"),
            entry=EntryCondition(
                indicators=[
                    Indicator(
                        name="VOLUME",
                        signal="below_threshold",
                        timeframe="1D",
                        params={"ratio": 0.7, "reference_period": 20,
                                "description": "Volume < 70% of 20-day average on pullback (weak supply)"},
                    ),
                    Indicator(
                        name="OBV",
                        signal="above_threshold",
                        timeframe="1D",
                        params={"lookback": 20,
                                "description": "On-Balance Volume trending up = accumulation in progress"},
                    ),
                    Indicator(
                        name="PRICE_RANGE",
                        signal="above_support",
                        timeframe="1D",
                        params={"support_lookback": 60, "tolerance_pct": 0.02,
                                "description": "Price holding above trading range support"},
                    ),
                ],
                logic="AND",
            ),
            exit=ExitConditions(
                stop_loss_pct=None,           # dynamic: below spring low
                trailing_stop_pct=0.08,       # 8% trailing stop
                take_profit_pct=None,          # let profits run through markup
                time_based_exit_days=None,
                indicator_exit=[
                    Indicator(
                        name="VOLUME",
                        signal="above_threshold",
                        timeframe="1D",
                        params={"ratio": 2.0, "description": "Climactic volume = distribution signal"},
                    )
                ],
            ),
            position_sizing=PositionSizing(
                method="fixed_fraction",
                fraction=0.10,
                max_positions=8,
                max_single_position_pct=0.25,
            ),
            backtest_config=BacktestConfig(
                start_date="2018-01-01",
                end_date="2024-12-31",
                initial_capital=100_000.0,
                benchmark=benchmark_map.get(market, "CSI300"),
                commission_rate=0.0003,
                slippage_bps=5.0,
            ),
        )

    def explain_signal(self, market_context: dict) -> str:
        """
        Interpret current market data through Wyckoff's lens.
        market_context keys: price, volume, volume_20d_avg, obv_trend, range_high, range_low
        """
        price = market_context.get("price", 0)
        volume = market_context.get("volume", 0)
        avg_vol = market_context.get("volume_20d_avg", 1)
        obv_trend = market_context.get("obv_trend", "flat")  # "rising" | "falling" | "flat"
        range_high = market_context.get("range_high", price * 1.05)
        range_low = market_context.get("range_low", price * 0.95)

        vol_ratio = volume / avg_vol if avg_vol > 0 else 1.0
        position_in_range = (price - range_low) / (range_high - range_low) if range_high > range_low else 0.5

        lines = ["[Wyckoff Analysis]"]

        # Volume interpretation
        if vol_ratio < 0.7:
            lines.append(f"Volume {vol_ratio:.1f}× average — WEAK SUPPLY. "
                         "Sellers are exhausted; this is a hallmark of the LPS (Last Point of Support). "
                         "Wyckoff would call this 'no selling pressure' — a bullish sign during pullbacks.")
        elif vol_ratio > 1.8:
            lines.append(f"Volume {vol_ratio:.1f}× average — HIGH EFFORT. "
                         "If price advanced on this volume: Sign of Strength (SOS). "
                         "If price fell: potential distribution. Follow price action closely.")
        else:
            lines.append(f"Volume {vol_ratio:.1f}× average — NEUTRAL. Inconclusive.")

        # OBV interpretation
        if obv_trend == "rising":
            lines.append("OBV trending UP: smart money accumulating in the background. "
                         "The composite operator is positioning long.")
        elif obv_trend == "falling":
            lines.append("OBV trending DOWN: distribution underway. "
                         "Wyckoff warns: do not fight the composite operator.")

        # Price position interpretation
        if position_in_range < 0.2:
            lines.append("Price near RANGE LOW. Watch for a Spring (fake breakdown) — "
                         "if volume is low on the breakdown and price snaps back quickly, "
                         "this is Wyckoff's highest-conviction entry signal.")
        elif position_in_range > 0.8:
            lines.append("Price near RANGE HIGH. Watch for Upthrust (fake breakout) — "
                         "if volume dries up after the breakout, smart money is distributing.")

        return "\n".join(lines)
