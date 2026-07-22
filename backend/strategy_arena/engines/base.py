"""
Strategy Arena — Abstract Backtest Engine
All market-specific adapters implement this interface.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List
import math

from ..core.schema import StrategySchema, PerformanceMetrics, Market


class BacktestEngine(ABC):
    """
    Abstract base class for all backtesting engine adapters.

    Each market has a concrete implementation:
      - QLibAdapter      → A股
      - LEANAdapter      → 美股 / 外匯
      - FreqtradeAdapter → 加密貨幣
      - ShioajiAdapter   → 台股
      - FutuAdapter      → 港股
    """

    market: Market  # must be defined in subclass

    @abstractmethod
    def run(self, strategy: StrategySchema) -> PerformanceMetrics:
        """Execute backtest and return performance metrics."""
        ...

    @abstractmethod
    def validate(self, strategy: StrategySchema) -> list[str]:
        """
        Validate strategy is compatible with this engine.
        Returns list of error messages (empty = valid).
        """
        ...

    # ------------------------------------------------------------------
    # Shared utility: compute standard metrics from an equity curve
    # ------------------------------------------------------------------

    @staticmethod
    def compute_metrics(
        strategy_id: str,
        equity_curve: List[float],
        benchmark_curve: List[float],
        total_trades: int,
        winning_trades: int,
        avg_holding_days: float,
        commission_paid: float,
    ) -> PerformanceMetrics:
        """
        Compute all performance metrics from raw equity curve data.
        This is engine-agnostic and shared across all adapters.
        """
        if len(equity_curve) < 2:
            raise ValueError("Equity curve must have at least 2 data points")

        initial = equity_curve[0]
        final = equity_curve[-1]
        n_days = len(equity_curve)
        n_years = n_days / 252

        # Returns
        total_return = (final - initial) / initial
        annual_return = (1 + total_return) ** (1 / n_years) - 1 if n_years > 0 else 0
        monthly_return = (1 + annual_return) ** (1 / 12) - 1
        daily_return = (1 + annual_return) ** (1 / 252) - 1

        # Daily returns series
        daily_returns = [
            (equity_curve[i] - equity_curve[i - 1]) / equity_curve[i - 1]
            for i in range(1, len(equity_curve))
        ]

        # Sharpe ratio (annualized, risk-free = 0 for simplicity)
        if len(daily_returns) > 1:
            mean_dr = sum(daily_returns) / len(daily_returns)
            variance = sum((r - mean_dr) ** 2 for r in daily_returns) / (len(daily_returns) - 1)
            std_dr = math.sqrt(variance) if variance > 0 else 1e-9
            sharpe = (mean_dr / std_dr) * math.sqrt(252)
        else:
            sharpe = 0.0

        # Max drawdown
        peak = equity_curve[0]
        max_dd = 0.0
        for v in equity_curve:
            if v > peak:
                peak = v
            dd = (peak - v) / peak
            if dd > max_dd:
                max_dd = dd

        # Calmar ratio
        calmar = annual_return / max_dd if max_dd > 0 else float("inf")

        # Win rate
        win_rate = winning_trades / total_trades if total_trades > 0 else 0.0

        # Alpha & Beta vs benchmark
        bench_returns = [
            (benchmark_curve[i] - benchmark_curve[i - 1]) / benchmark_curve[i - 1]
            for i in range(1, min(len(benchmark_curve), len(equity_curve)))
        ]
        if len(bench_returns) > 1 and len(daily_returns) >= len(bench_returns):
            strat_r = daily_returns[: len(bench_returns)]
            mean_b = sum(bench_returns) / len(bench_returns)
            mean_s = sum(strat_r) / len(strat_r)
            cov = sum((strat_r[i] - mean_s) * (bench_returns[i] - mean_b) for i in range(len(bench_returns)))
            var_b = sum((r - mean_b) ** 2 for r in bench_returns)
            beta = cov / var_b if var_b > 0 else 1.0
            alpha = (mean_s - beta * mean_b) * 252
        else:
            alpha, beta = 0.0, 1.0

        # Information ratio
        if len(daily_returns) > 1 and len(bench_returns) > 1:
            active = [daily_returns[i] - bench_returns[i] for i in range(min(len(daily_returns), len(bench_returns)))]
            mean_a = sum(active) / len(active)
            var_a = sum((r - mean_a) ** 2 for r in active) / (len(active) - 1)
            ir = (mean_a / math.sqrt(var_a)) * math.sqrt(252) if var_a > 0 else 0.0
        else:
            ir = 0.0

        return PerformanceMetrics(
            strategy_id=strategy_id,
            total_return_pct=round(total_return * 100, 4),
            annual_return_pct=round(annual_return * 100, 4),
            monthly_return_pct=round(monthly_return * 100, 4),
            daily_return_pct=round(daily_return * 100, 6),
            sharpe_ratio=round(sharpe, 4),
            max_drawdown_pct=round(max_dd * 100, 4),
            calmar_ratio=round(calmar, 4),
            win_rate=round(win_rate, 4),
            avg_holding_days=round(avg_holding_days, 2),
            total_trades=total_trades,
            alpha=round(alpha * 100, 4),
            beta=round(beta, 4),
            information_ratio=round(ir, 4),
            equity_curve=equity_curve,
            computed_at=datetime.utcnow().isoformat(),
        )
