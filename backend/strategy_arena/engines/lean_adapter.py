import os
import random
import math
from .base import BacktestEngine
from ..core.schema import StrategySchema, PerformanceMetrics, Market
from datetime import datetime


class LEANAdapter(BacktestEngine):
    """
    QuantConnect LEAN engine adapter for US stocks and FX.
    Production: LEAN runs as a subprocess via lean-cli; results parsed from JSON report.
    Mock: GBM with US market characteristics (lower vol, higher Sharpe baseline).
    """

    SUPPORTED_MARKETS = {Market.US, Market.FX}

    def validate(self, strategy: StrategySchema) -> bool:
        if strategy.market not in self.SUPPORTED_MARKETS:
            return False
        if not strategy.entry.indicators:
            return False
        return True

    def run(self, strategy: StrategySchema) -> PerformanceMetrics:
        if self.use_mock:
            return self._mock_run(strategy)
        return self._lean_run(strategy)

    def _lean_run(self, strategy: StrategySchema) -> PerformanceMetrics:
        """
        Production path: serialize strategy → LEAN algorithm → parse results.
        Requires: lean-cli installed, LEAN_WORKSPACE env var set.
        """
        workspace = os.getenv("LEAN_WORKSPACE", "./lean_workspace")
        # 1. Generate LEAN algorithm from strategy schema
        algo_code = self._generate_lean_algorithm(strategy)
        algo_path = f"{workspace}/Algorithm.py"
        with open(algo_path, "w") as f:
            f.write(algo_code)

        # 2. Run LEAN backtest
        import subprocess
        result = subprocess.run(
            ["lean", "backtest", algo_path, "--output", f"{workspace}/results"],
            capture_output=True, text=True, timeout=300
        )
        if result.returncode != 0:
            raise RuntimeError(f"LEAN backtest failed: {result.stderr}")

        # 3. Parse LEAN results JSON
        import json
        with open(f"{workspace}/results/backtesting-algorithm-results.json") as f:
            lean_results = json.load(f)

        return self._parse_lean_results(lean_results, strategy)

    def _generate_lean_algorithm(self, strategy: StrategySchema) -> str:
        """Generates a LEAN QCAlgorithm Python script from the strategy schema."""
        indicators_code = self._build_indicator_code(strategy)
        return f'''
from AlgorithmImports import *

class StrategyArenaAlgorithm(QCAlgorithm):
    def Initialize(self):
        self.SetStartDate({strategy.backtest_config.start_date.replace("-", ", ")})
        self.SetEndDate({strategy.backtest_config.end_date.replace("-", ", ")})
        self.SetCash({strategy.backtest_config.initial_capital})
        self.universe = self.AddUniverse(self.CoarseSelectionFunction)
        self.indicators = {{}}
        self.stop_loss = {strategy.exit.stop_loss_pct or 0.08}
        self.take_profit = {strategy.exit.take_profit_pct or 0.20}

    def CoarseSelectionFunction(self, coarse):
        return [x.Symbol for x in sorted(coarse, key=lambda x: x.DollarVolume, reverse=True)[:50]]

    def OnSecuritiesChanged(self, changes):
        for security in changes.AddedSecurities:
            symbol = security.Symbol
            {indicators_code}

    def OnData(self, data):
        for symbol in self.Portfolio.Keys:
            if not self.Portfolio[symbol].Invested:
                if self._should_enter(symbol):
                    self.SetHoldings(symbol, {strategy.position_sizing.fraction})
            else:
                price = self.Portfolio[symbol].AveragePrice
                current = self.Securities[symbol].Price
                if current < price * (1 - self.stop_loss):
                    self.Liquidate(symbol, "stop_loss")
                elif self.take_profit and current > price * (1 + self.take_profit):
                    self.Liquidate(symbol, "take_profit")

    def _should_enter(self, symbol):
        if symbol not in self.indicators:
            return False
        # Entry logic derived from strategy schema indicators
        return all(ind.IsReady for ind in self.indicators[symbol].values())
'''

    def _build_indicator_code(self, strategy: StrategySchema) -> str:
        lines = ["self.indicators[symbol] = {}"]
        for ind in strategy.entry.indicators:
            if ind.name == "MA":
                lines.append(f'self.indicators[symbol]["MA"] = self.SMA(symbol, 20)')
            elif ind.name == "RSI":
                lines.append(f'self.indicators[symbol]["RSI"] = self.RSI(symbol, 14)')
            elif ind.name == "MACD":
                lines.append(f'self.indicators[symbol]["MACD"] = self.MACD(symbol, 12, 26, 9)')
            elif ind.name == "VOLUME":
                lines.append(f'self.indicators[symbol]["VOL_SMA"] = self.SMA(symbol, 20, Field.Volume)')
        return "\n        ".join(lines)

    def _parse_lean_results(self, lean_results: dict, strategy: StrategySchema) -> PerformanceMetrics:
        stats = lean_results.get("Statistics", {})
        equity_curve = [
            v["value"] for v in lean_results.get("Charts", {})
            .get("Strategy Equity", {}).get("Series", {})
            .get("Equity", {}).get("Values", [])
        ]
        metrics = self.compute_metrics(equity_curve, strategy.backtest_config.initial_capital)
        return PerformanceMetrics(
            strategy_id=strategy.strategy_id,
            **metrics,
            total_trades=int(stats.get("Total Trades", 0)),
            avg_holding_days=float(stats.get("Average Win", "0").replace("%", "")),
            computed_at=datetime.utcnow().isoformat(),
        )

    def _mock_run(self, strategy: StrategySchema) -> PerformanceMetrics:
        """
        Mock US/FX backtest: GBM calibrated to S&P 500 characteristics.
        US market: lower daily vol (~0.9%), higher baseline Sharpe (~1.2).
        """
        rng = random.Random(hash(strategy.strategy_id) % (2**32))

        # US market params: lower vol, trend-following friendly
        if strategy.market == Market.FX:
            mu = 0.00015    # FX: near-zero drift
            sigma = 0.006   # FX: lower volatility
        else:
            mu = 0.00045    # US equity: ~12% annual
            sigma = 0.009   # S&P 500: ~14% annual vol

        n_days = 252 * 7
        price = 100.0
        equity = strategy.backtest_config.initial_capital
        curve = [equity]

        # Bull/bear regime switching
        regime = "bull"
        for day in range(n_days):
            if rng.random() < (0.003 if regime == "bull" else 0.015):
                regime = "bear" if regime == "bull" else "bull"

            actual_mu = mu if regime == "bull" else -mu * 1.5
            actual_sigma = sigma if regime == "bull" else sigma * 1.8

            ret = actual_mu + actual_sigma * rng.gauss(0, 1)
            equity *= (1 + ret)
            curve.append(equity)

        metrics = self.compute_metrics(curve, strategy.backtest_config.initial_capital)
        trades = rng.randint(120, 350)
        avg_hold = rng.uniform(3.0, 15.0) if strategy.market == Market.FX else rng.uniform(5.0, 30.0)

        return PerformanceMetrics(
            strategy_id=strategy.strategy_id,
            **metrics,
            total_trades=trades,
            avg_holding_days=round(avg_hold, 1),
            computed_at=datetime.utcnow().isoformat(),
        )
