from ..core.schema import (
    Market, TradingSchool, Engine, StrategySchema, EntryCondition,
    ExitConditions, PositionSizing, BacktestConfig, Indicator, SchoolProfile
)
from .base import LegendTrader
import uuid


class XuXiangSchool(LegendTrader):
    """
    徐翔 — A股游資派 (Hot Money / Retail Institutional Confluence)
    Known for sector rotation, detecting hot money flows, chip concentration
    analysis, and timing entries based on institutional accumulation signals.
    Operated in A-share market, focused on mid/small caps with strong narratives.
    """

    @property
    def profile(self) -> SchoolProfile:
        return SchoolProfile(
            school=TradingSchool.XU_XIANG,
            name="徐翔 — A股游資 Hot Money School",
            chinese_name="徐翔A股游資派",
            core_principle=(
                "Follow the smart money before the crowd does. "
                "Identify sector rotation early via unusual volume, large-order flow, "
                "and chip concentration. Enter when institutional hands control the float; "
                "exit before the retail crowd arrives in full force."
            ),
            key_signals=[
                "Sector rotation: abnormal volume surge in 2–3 leading sector names",
                "Chip concentration: 龍頭股 (sector leader) holding pattern, LPR declining",
                "Large-order ratio: buy-side large orders > 60% of total volume",
                "Price-volume divergence: price consolidating while OBV accumulates",
                "Relative strength: outperforming CSI300 by >5% in past 5 days",
            ],
            risk_approach="Fast-moving positions: 5% stop, 3–5 day holding max. Not for buy-and-hold.",
            suitable_markets=[Market.A_SHARE],
        )

    def get_strategy(self, market: Market) -> StrategySchema:
        # 徐翔 style is primarily A-share hot money; adapt sector rotation for others
        if market == Market.A_SHARE:
            universe = "ASHARE_MID"  # Mid-cap where hot money has impact
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="VOLUME", signal="sector_volume_surge_3x", timeframe="1D"),
                    Indicator(name="LARGE_ORDER", signal="buy_ratio>0.6", timeframe="1D"),
                    Indicator(name="RELATIVE_STRENGTH", signal="outperform_csi300_5d>5pct", timeframe="1D"),
                    Indicator(name="OBV", signal="accumulation_divergence", timeframe="1D"),
                ],
            )
            exit = ExitConditions(
                stop_loss_pct=0.05,
                take_profit_pct=0.10,
                trailing_stop_pct=0.07,
            )
            sizing = PositionSizing(fraction=0.20, max_positions=3)
            engine = Engine.QLIB
        elif market == Market.HK:
            # Adapt: watch southbound flow (南向資金) as proxy for hot money
            universe = "HSI50"
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="SOUTHBOUND_FLOW", signal="net_buy_3d_rank>0.8", timeframe="1D"),
                    Indicator(name="VOLUME", signal="ratio>2.0", timeframe="1D"),
                    Indicator(name="RELATIVE_STRENGTH", signal="outperform_hsi_5d>3pct", timeframe="1D"),
                ],
            )
            exit = ExitConditions(stop_loss_pct=0.06, trailing_stop_pct=0.08)
            sizing = PositionSizing(fraction=0.15, max_positions=4)
            engine = Engine.FUTU
        else:
            # Generic momentum for other markets
            universe = "SP500" if market == Market.US else "TOP200"
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="VOLUME", signal="ratio>2.5", timeframe="1D"),
                    Indicator(name="RELATIVE_STRENGTH", signal="outperform_bench_5d>5pct", timeframe="1D"),
                ],
            )
            exit = ExitConditions(stop_loss_pct=0.06, trailing_stop_pct=0.08)
            sizing = PositionSizing(fraction=0.15, max_positions=5)
            engine = Engine.LEAN

        return StrategySchema(
            strategy_id=str(uuid.uuid4()),
            raw_insight=f"徐翔游資熱點輪動策略 for {market.value}",
            market=market,
            engine=engine,
            school=TradingSchool.XU_XIANG,
            universe=universe,
            entry=entry,
            exit=exit,
            position_sizing=sizing,
            backtest_config=BacktestConfig(start_date="2018-01-01", end_date="2024-12-31", initial_capital=2_000_000),
        )

    def explain_signal(self, market_context: dict) -> str:
        sector_volume_ratio = market_context.get("sector_volume_ratio", 1.0)
        large_order_buy_ratio = market_context.get("large_order_buy_ratio", 0.5)
        relative_strength_5d = market_context.get("relative_strength_5d_pct", 0.0)
        obv_trend = market_context.get("obv_trend", "neutral")
        sector_rotation_signal = market_context.get("sector_rotation_signal", False)
        chip_concentration = market_context.get("chip_concentration_pct", 50)

        parts = []

        # Hot money detection
        if sector_volume_ratio >= 3.0 and large_order_buy_ratio >= 0.6:
            parts.append(
                f"🔥 HOT MONEY DETECTED: Sector volume {sector_volume_ratio:.1f}× average, "
                f"large buy orders = {large_order_buy_ratio*100:.0f}% of flow. "
                "游資已入場 — follow immediately."
            )
        elif sector_volume_ratio >= 2.0 and large_order_buy_ratio >= 0.55:
            parts.append(
                f"Possible accumulation: Volume {sector_volume_ratio:.1f}×, large buy ratio {large_order_buy_ratio*100:.0f}%. "
                "Wait for one more confirmation candle before entry."
            )
        else:
            parts.append(
                f"No hot money signal: Volume {sector_volume_ratio:.1f}×, large buy ratio {large_order_buy_ratio*100:.0f}%. "
                "Stay on sideline — 徐翔 never chases without flow confirmation."
            )

        # Relative strength
        if relative_strength_5d > 5:
            parts.append(
                f"✅ Leader stock behavior: Outperforming benchmark by {relative_strength_5d:.1f}% in 5 days. "
                "龍頭特徵明顯."
            )
        elif relative_strength_5d < -2:
            parts.append(f"⚠️ Lagging benchmark by {abs(relative_strength_5d):.1f}%. Not a leader — avoid.")

        # OBV / chip concentration
        if obv_trend == "accumulation" and chip_concentration >= 60:
            parts.append(
                f"Chip concentration {chip_concentration:.0f}% in strong hands, OBV accumulating. "
                "Smart money controlling float — high conviction setup."
            )
        elif obv_trend == "distribution":
            parts.append(
                "OBV showing distribution — 游資 may be exiting. "
                "Do not enter; if already holding, prepare to exit."
            )

        # Sector rotation
        if sector_rotation_signal:
            parts.append(
                "Sector rotation signal active — market funds rotating into this sector. "
                "Window typically 3–7 trading days. Act fast."
            )

        return " | ".join(parts)
