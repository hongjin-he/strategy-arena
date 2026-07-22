from ..core.schema import (
    Market, TradingSchool, Engine, StrategySchema, EntryCondition,
    ExitConditions, PositionSizing, BacktestConfig, Indicator, SchoolProfile
)
from .base import LegendTrader
import uuid


class LiangshengSchool(LegendTrader):
    """
    梁聖 — Quantitative Statistical School.
    Uses factor IC (Information Coefficient) scoring and statistical arbitrage.
    Emphasis on multi-factor models, mean reversion, and market-neutral positions.
    Strategies are data-driven with robust out-of-sample validation.
    """

    @property
    def profile(self) -> SchoolProfile:
        return SchoolProfile(
            school=TradingSchool.LIANGSHENG,
            name="梁聖 — Quantitative Factor School",
            chinese_name="梁聖量化統計派",
            core_principle=(
                "Alpha comes from systematic factor exposure, not discretionary judgment. "
                "Build portfolios where each position earns a small, statistically reliable edge "
                "that compounds over hundreds of trades. Risk is managed through diversification, "
                "not position sizing alone."
            ),
            key_signals=[
                "Multi-factor score: momentum + value + quality composite IC > 0.05",
                "Mean reversion: RSI < 30 with positive earnings momentum",
                "Statistical arbitrage: pairs with cointegration p < 0.05, spread > 2σ",
                "Factor decay monitoring: rolling 20-day IC trend",
            ],
            risk_approach="Maximum 2% per position; portfolio-level beta < 0.3; factor exposure limits.",
            suitable_markets=[Market.A_SHARE, Market.US, Market.HK],
        )

    def get_strategy(self, market: Market) -> StrategySchema:
        if market == Market.A_SHARE:
            universe = "CSI500"
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="FACTOR_SCORE", signal="composite_ic>0.05", timeframe="1D"),
                    Indicator(name="MOMENTUM", signal="return_20d_rank>0.7", timeframe="1D"),
                    Indicator(name="VALUE", signal="pb_rank<0.4", timeframe="1W"),
                    Indicator(name="QUALITY", signal="roe_rank>0.6", timeframe="1W"),
                ],
            )
            exit = ExitConditions(
                stop_loss_pct=0.05,
                take_profit_pct=0.15,
            )
            sizing = PositionSizing(fraction=0.02, max_positions=30)
        elif market == Market.US:
            universe = "SP500"
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="MOMENTUM", signal="return_12m_rank>0.7", timeframe="1D"),
                    Indicator(name="VALUE", signal="earnings_yield_rank>0.6", timeframe="1W"),
                    Indicator(name="QUALITY", signal="gross_profit_margin_rank>0.5", timeframe="1W"),
                ],
            )
            exit = ExitConditions(stop_loss_pct=0.05, trailing_stop_pct=0.08)
            sizing = PositionSizing(fraction=0.02, max_positions=25)
        else:  # HK
            universe = "HSI50"
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="MOMENTUM", signal="return_6m_rank>0.65", timeframe="1D"),
                    Indicator(name="VALUE", signal="pe_rank<0.35", timeframe="1W"),
                ],
            )
            exit = ExitConditions(stop_loss_pct=0.06, trailing_stop_pct=0.09)
            sizing = PositionSizing(fraction=0.03, max_positions=15)

        return StrategySchema(
            strategy_id=str(uuid.uuid4()),
            raw_insight=f"梁聖多因子量化策略 for {market.value}",
            market=market,
            engine=Engine.QLIB if market == Market.A_SHARE else Engine.LEAN,
            school=TradingSchool.LIANGSHENG,
            universe=universe,
            entry=entry,
            exit=exit,
            position_sizing=sizing,
            backtest_config=BacktestConfig(start_date="2016-01-01", end_date="2024-12-31", initial_capital=5_000_000),
        )

    def explain_signal(self, market_context: dict) -> str:
        composite_ic = market_context.get("composite_ic", 0.0)
        momentum_rank = market_context.get("momentum_rank", 0.5)
        value_rank = market_context.get("value_rank", 0.5)
        quality_rank = market_context.get("quality_rank", 0.5)
        rolling_ic_trend = market_context.get("rolling_ic_trend", "stable")
        factor_decay = market_context.get("factor_decay_pct", 0.0)

        parts = []

        # Composite IC assessment
        if composite_ic > 0.07:
            parts.append(
                f"STRONG FACTOR SIGNAL: Composite IC = {composite_ic:.3f} (excellent; >0.07 is institutional-grade). "
                "Enter with full position allocation."
            )
        elif composite_ic > 0.05:
            parts.append(
                f"VALID SIGNAL: Composite IC = {composite_ic:.3f}. "
                "Above threshold, proceed with standard allocation."
            )
        elif composite_ic > 0.02:
            parts.append(
                f"WEAK SIGNAL: IC = {composite_ic:.3f} — marginal edge. Reduce position size by 50%."
            )
        else:
            parts.append(
                f"NO SIGNAL: IC = {composite_ic:.3f}. Below 梁聖's minimum threshold of 0.05. Stay out."
            )

        # Factor breakdown
        factor_summary = (
            f"Factor ranks — Momentum: {momentum_rank:.2f} | Value: {value_rank:.2f} | Quality: {quality_rank:.2f}. "
        )
        if momentum_rank > 0.7 and value_rank > 0.6 and quality_rank > 0.6:
            factor_summary += "Triple confluence — highest-conviction setup."
        elif sum(x > 0.6 for x in [momentum_rank, value_rank, quality_rank]) >= 2:
            factor_summary += "Double confluence — standard signal."
        else:
            factor_summary += "Weak factor alignment — low confidence."
        parts.append(factor_summary)

        # Factor decay warning
        if factor_decay > 20:
            parts.append(
                f"⚠️ FACTOR DECAY: Rolling IC has deteriorated {factor_decay:.0f}%. "
                "Regime change may be occurring — reduce exposure until IC stabilizes."
            )
        elif rolling_ic_trend == "improving":
            parts.append("IC trend is improving — factor regime favorable, consider increasing allocation.")

        return " | ".join(parts)
