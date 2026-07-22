from ..core.schema import (
    Market, TradingSchool, Engine, StrategySchema, EntryCondition,
    ExitConditions, PositionSizing, BacktestConfig, Indicator, SchoolProfile
)
from .base import LegendTrader
import uuid


class MacroFundamentalSchool(LegendTrader):
    """
    Dalio / Buffett — Macro Fundamental School.
    Ray Dalio: economic machine cycles, debt supercycles, All Weather portfolio.
    Warren Buffett: quality businesses at fair prices, long-term compounding.
    Combined signal: macro cycle timing (Dalio) + valuation anchor (Buffett).
    """

    @property
    def profile(self) -> SchoolProfile:
        return SchoolProfile(
            school=TradingSchool.MACRO_FUNDAMENTAL,
            name="Dalio/Buffett — Macro Fundamental School",
            chinese_name="達利歐/巴菲特宏觀基本面派",
            core_principle=(
                "Understanding where we are in the economic cycle (Dalio) and buying "
                "exceptional businesses when the market offers them at sensible prices (Buffett). "
                "Price is what you pay, value is what you get. Never lose money permanently."
            ),
            key_signals=[
                "Economic cycle: GDP growth rate, yield curve shape, credit spreads",
                "Valuation: P/E < 15 for Buffett; CAPE < historical median for Dalio",
                "Business quality: ROE > 15% consistently for 5+ years",
                "Debt sustainability: net-debt/EBITDA < 2× in normal regimes",
                "Yield curve: 2y10y spread > 0 (avoid inverted curve for cyclicals)",
            ],
            risk_approach="Position sizing by conviction level (1–5%); never concentrate > 30% in one sector.",
            suitable_markets=[Market.US, Market.HK, Market.A_SHARE],
        )

    def get_strategy(self, market: Market) -> StrategySchema:
        if market == Market.US:
            universe = "SP500"
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="VALUATION", signal="pe_ratio<20", timeframe="1W"),
                    Indicator(name="QUALITY", signal="roe>15pct_5yr", timeframe="1Q"),
                    Indicator(name="MACRO", signal="yield_curve_positive", timeframe="1W"),
                    Indicator(name="MOAT", signal="revenue_growth_stable_3yr", timeframe="1Q"),
                ],
            )
            exit = ExitConditions(
                stop_loss_pct=0.15,
                take_profit_pct=None,  # Buffett: never sell quality businesses
            )
            sizing = PositionSizing(fraction=0.05, max_positions=15)
            engine = Engine.LEAN
        elif market == Market.HK:
            universe = "HSI50"
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="VALUATION", signal="pb_ratio<1.5", timeframe="1W"),
                    Indicator(name="QUALITY", signal="roe>12pct_3yr", timeframe="1Q"),
                    Indicator(name="DIVIDEND", signal="yield>3pct", timeframe="1W"),
                ],
            )
            exit = ExitConditions(stop_loss_pct=0.20)
            sizing = PositionSizing(fraction=0.05, max_positions=10)
            engine = Engine.FUTU
        else:  # A_SHARE
            universe = "CSI300"
            entry = EntryCondition(
                logic="AND",
                indicators=[
                    Indicator(name="VALUATION", signal="pe_ratio<25", timeframe="1W"),
                    Indicator(name="QUALITY", signal="roe>15pct_3yr", timeframe="1Q"),
                    Indicator(name="MACRO", signal="pmi_above_50", timeframe="1M"),
                ],
            )
            exit = ExitConditions(stop_loss_pct=0.15)
            sizing = PositionSizing(fraction=0.05, max_positions=12)
            engine = Engine.QLIB

        return StrategySchema(
            strategy_id=str(uuid.uuid4()),
            raw_insight=f"Dalio/Buffett macro-fundamental strategy for {market.value}",
            market=market,
            engine=engine,
            school=TradingSchool.MACRO_FUNDAMENTAL,
            universe=universe,
            entry=entry,
            exit=exit,
            position_sizing=sizing,
            backtest_config=BacktestConfig(start_date="2010-01-01", end_date="2024-12-31", initial_capital=10_000_000),
        )

    def explain_signal(self, market_context: dict) -> str:
        pe_ratio = market_context.get("pe_ratio", 25)
        roe_5yr = market_context.get("roe_5yr_avg", 10)
        yield_curve_spread_bps = market_context.get("yield_curve_2y10y_bps", 50)
        credit_spread_bps = market_context.get("hy_credit_spread_bps", 350)
        cape_ratio = market_context.get("cape_ratio", 30)

        parts = []

        # Dalio macro regime
        if yield_curve_spread_bps > 100 and credit_spread_bps < 400:
            parts.append(
                f"MACRO REGIME: Favorable (yield curve +{yield_curve_spread_bps}bps, credit spreads {credit_spread_bps}bps). "
                "Dalio's economic machine is in expansion — cyclicals and equities overweight."
            )
        elif yield_curve_spread_bps < 0:
            parts.append(
                f"MACRO WARNING: Yield curve inverted ({yield_curve_spread_bps}bps). "
                "Dalio signal: reduce risk, increase bonds/gold. Recession probability elevated."
            )
        else:
            parts.append(
                f"MACRO NEUTRAL: Yield curve {yield_curve_spread_bps}bps, credit spreads {credit_spread_bps}bps. "
                "Mid-cycle — selective quality exposure."
            )

        # Buffett valuation lens
        if pe_ratio < 15:
            parts.append(
                f"BUFFETT BUY: P/E {pe_ratio:.1f} — undervalued territory. "
                "Market is offering a margin of safety. Initiate or add to quality positions."
            )
        elif pe_ratio < 20:
            parts.append(f"FAIR VALUE: P/E {pe_ratio:.1f}. Buy only the highest-quality businesses (ROE>20%+, durable moat).")
        elif pe_ratio < 25:
            parts.append(f"STRETCHED: P/E {pe_ratio:.1f}. Buffett would require exceptional quality (ROE>25%) to justify entry.")
        else:
            parts.append(
                f"EXPENSIVE: P/E {pe_ratio:.1f}. CAPE {cape_ratio:.1f}. "
                "Buffett holds cash and waits. Don't force positions at these valuations."
            )

        # Quality gate
        if roe_5yr >= 15:
            parts.append(
                f"Quality confirmed: 5-year avg ROE = {roe_5yr:.1f}%. "
                "Business has durable competitive advantage — core Buffett criteria met."
            )
        else:
            parts.append(
                f"Quality concern: 5-year avg ROE = {roe_5yr:.1f}% (need ≥15%). "
                "Even cheap, mediocre businesses destroy value long-term."
            )

        return " | ".join(parts)
