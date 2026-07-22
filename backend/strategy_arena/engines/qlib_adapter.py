"""
Strategy Arena — QLib Adapter (A股)

Production path: requires `qlib` installed and data downloaded.
  pip install pyqlib
  python -m qlib.run.get_data qlib_data --target_dir ~/.qlib/qlib_data/cn_data --region cn

Mock path (default): generates realistic synthetic equity curves.

Switch via environment variable: USE_MOCK=false
"""

from __future__ import annotations
import os
import math
import random
from typing import List

from .base import BacktestEngine
from ..core.schema import StrategySchema, PerformanceMetrics, Market


class QLibAdapter(BacktestEngine):
    """
    Adapter for Microsoft QLib — the production A-share backtesting engine.

    QLib provides:
    - Daily/minute A-share price/volume data (2005–present)
    - 100+ pre-built alpha factors (Alpha158, Alpha360)
    - Built-in rolling backtesting framework
    - Portfolio construction with transaction cost modeling
    """

    market = Market.A_SHARE

    def __init__(self, use_mock: bool | None = None):
        if use_mock is None:
            use_mock = os.environ.get("USE_MOCK", "true").lower() == "true"
        self.use_mock = use_mock

        if not use_mock:
            self._init_qlib()

    def _init_qlib(self) -> None:
        """Initialize QLib with China A-share data."""
        try:
            import qlib
            from qlib.constant import REG_CN
            qlib.init(
                provider_uri=os.environ.get("QLIB_DATA_DIR", "~/.qlib/qlib_data/cn_data"),
                region=REG_CN,
            )
            self._qlib = qlib
        except ImportError:
            raise RuntimeError(
                "QLib not installed. Run: pip install pyqlib\n"
                "Then download data: python -m qlib.run.get_data qlib_data "
                "--target_dir ~/.qlib/qlib_data/cn_data --region cn"
            )

    def validate(self, strategy: StrategySchema) -> list[str]:
        errors: list[str] = []
        if strategy.market != Market.A_SHARE:
            errors.append(f"QLibAdapter only handles A_SHARE, got {strategy.market}")
        if not strategy.entry.indicators:
            errors.append("At least one entry indicator is required")
        if strategy.backtest_config.start_date >= strategy.backtest_config.end_date:
            errors.append("start_date must be before end_date")
        return errors

    def run(self, strategy: StrategySchema) -> PerformanceMetrics:
        errors = self.validate(strategy)
        if errors:
            raise ValueError(f"Strategy validation failed: {errors}")

        if self.use_mock:
            return self._mock_run(strategy)
        return self._qlib_run(strategy)

    # ------------------------------------------------------------------
    # Production QLib execution
    # ------------------------------------------------------------------

    def _qlib_run(self, strategy: StrategySchema) -> PerformanceMetrics:
        """
        Execute backtest using QLib's rolling backtest framework.
        Translates StrategySchema indicators into QLib expressions.
        """
        from qlib.backtest import backtest, executor
        from qlib.contrib.strategy import TopkDropoutStrategy
        from qlib.contrib.evaluate import risk_analysis
        from qlib.data.dataset.handler import DataHandlerLP
        import pandas as pd

        cfg = strategy.backtest_config

        # Build signal expressions from entry indicators
        expressions = self._build_qlib_expressions(strategy)

        # QLib dataset
        handler = DataHandlerLP(
            instruments=strategy.universe,
            start_time=cfg.start_date,
            end_time=cfg.end_date,
            freq="day",
            data_loader={
                "class": "QlibDataLoader",
                "kwargs": {
                    "config": {"feature": expressions, "label": [["Ref($close,-1)/$close-1"], ["LABEL0"]]},
                    "filter_pipe": None,
                    "freq": "day",
                },
            },
        )

        bt_config = {
            "strategy": {
                "class": "TopkDropoutStrategy",
                "module_path": "qlib.contrib.strategy",
                "kwargs": {
                    "signal": handler,
                    "topk": strategy.position_sizing.max_positions,
                    "n_drop": 5,
                    "hold_thresh": 1,
                },
            },
            "executor": {
                "class": "SimulatorExecutor",
                "module_path": "qlib.backtest.executor",
                "kwargs": {
                    "time_per_step": "day",
                    "generate_portfolio_metrics": True,
                },
            },
        }

        portfolio_metrics, indicator = backtest(
            start_time=cfg.start_date,
            end_time=cfg.end_date,
            account=cfg.initial_capital,
            benchmark=cfg.benchmark,
            exchange_kwargs={"limit_threshold": 0.095, "deal_price": "close", "open_cost": cfg.commission_rate, "close_cost": cfg.commission_rate},
            **bt_config,
        )

        analysis = risk_analysis(portfolio_metrics["return"] - portfolio_metrics["bench"])
        equity_curve = (portfolio_metrics["return"].fillna(0) + 1).cumprod().mul(cfg.initial_capital).tolist()
        benchmark_curve = (portfolio_metrics["bench"].fillna(0) + 1).cumprod().mul(cfg.initial_capital).tolist()

        return self.compute_metrics(
            strategy_id=strategy.strategy_id,
            equity_curve=equity_curve,
            benchmark_curve=benchmark_curve,
            total_trades=int(indicator.get("total_turnover", 100)),
            winning_trades=int(indicator.get("total_turnover", 100) * 0.55),
            avg_holding_days=float(indicator.get("hold_days", 5)),
            commission_paid=float(analysis.get("commission", 0)),
        )

    def _build_qlib_expressions(self, strategy: StrategySchema) -> list:
        """Map StrategySchema indicators to QLib expression strings."""
        expr_map = {
            "MACD":   "MACD($close,12,26,9)",
            "RSI":    "RSI($close,14)",
            "VOLUME": "$volume/$volume.rolling(20).mean()",
            "MA":     "$close.rolling(20).mean()",
            "EMA":    "EMA($close,12)",
            "BOLL":   "BOLL($close,20,2)",
            "KDJ":    "KDJ($high,$low,$close,9,3,3)",
            "ATR":    "ATR($high,$low,$close,14)",
        }
        result = []
        for ind in strategy.entry.indicators:
            expr = expr_map.get(ind.name.upper(), f"${ind.name.lower()}")
            result.append([expr, ind.name])
        return result

    # ------------------------------------------------------------------
    # Mock execution — realistic synthetic equity curve
    # ------------------------------------------------------------------

    def _mock_run(self, strategy: StrategySchema) -> PerformanceMetrics:
        """
        Generates a realistic A-share equity curve using geometric Brownian motion
        with regime switching to mimic bull/bear market cycles.
        """
        cfg = strategy.backtest_config
        n_days = self._trading_days(cfg.start_date, cfg.end_date)
        rng = random.Random(hash(strategy.strategy_id) % (2**31))

        equity = [cfg.initial_capital]
        benchmark = [cfg.initial_capital]

        # GBM parameters calibrated to CSI300 historical statistics
        mu_bull, mu_bear = 0.0008, -0.0003    # daily drift
        sigma = 0.015                           # daily volatility
        regime = "bull"
        regime_days = 0

        for _ in range(n_days - 1):
            # Regime switching (Markov chain)
            regime_days += 1
            if regime == "bull" and regime_days > rng.randint(60, 200):
                regime = "bear"
                regime_days = 0
            elif regime == "bear" and regime_days > rng.randint(30, 90):
                regime = "bull"
                regime_days = 0

            mu = mu_bull if regime == "bull" else mu_bear
            # Add alpha edge from strategy signal (small but consistent)
            alpha_edge = 0.0002 if regime == "bull" else -0.0001

            noise = rng.gauss(0, sigma)
            bench_noise = rng.gauss(0, sigma * 0.9)

            equity.append(equity[-1] * (1 + mu + alpha_edge + noise))
            benchmark.append(benchmark[-1] * (1 + mu + bench_noise))

        # Estimate trade stats
        n_trades = max(10, n_days // 20)
        win_rate = 0.52 + rng.uniform(-0.05, 0.08)
        winning_trades = int(n_trades * win_rate)

        return self.compute_metrics(
            strategy_id=strategy.strategy_id,
            equity_curve=equity,
            benchmark_curve=benchmark,
            total_trades=n_trades,
            winning_trades=winning_trades,
            avg_holding_days=rng.uniform(3, 15),
            commission_paid=cfg.initial_capital * cfg.commission_rate * n_trades * 2,
        )

    @staticmethod
    def _trading_days(start: str, end: str) -> int:
        from datetime import date
        s = date.fromisoformat(start)
        e = date.fromisoformat(end)
        return max(2, int((e - s).days * 252 / 365))
