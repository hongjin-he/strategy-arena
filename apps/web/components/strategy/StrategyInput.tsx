"use client";

import { useState } from "react";
import { Market, StrategySchema, PerformanceMetrics, MARKET_LABELS } from "@strategy-arena/types";

interface Props {
  market: Market;
}

type Step = "input" | "parsed" | "running" | "result";

export default function StrategyInput({ market }: Props) {
  const [step, setStep] = useState<Step>("input");
  const [insight, setInsight] = useState("");
  const [schema, setSchema] = useState<StrategySchema | null>(null);
  const [metrics, setMetrics] = useState<PerformanceMetrics | null>(null);
  const [error, setError] = useState<string | null>(null);

  const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

  async function handleParse() {
    setError(null);
    try {
      const res = await fetch(`${API}/api/v1/parse`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ insight, market }),
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setSchema(data.strategy);
      setStep("parsed");
    } catch (e) {
      setError(String(e));
    }
  }

  async function handleBacktest() {
    if (!schema) return;
    setStep("running");
    setError(null);
    try {
      // Submit job
      const res = await fetch(`${API}/api/v1/backtest`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ strategy_id: schema.strategy_id }),
      });
      const { job_id } = await res.json();

      // Poll until done
      for (let i = 0; i < 60; i++) {
        await new Promise((r) => setTimeout(r, 2000));
        const poll = await fetch(`${API}/api/v1/backtest/${job_id}`);
        const data = await poll.json();
        if (data.status === "done") {
          setMetrics(data.result);
          setStep("result");
          return;
        }
        if (data.status === "failed") throw new Error("Backtest failed");
      }
      throw new Error("Backtest timed out");
    } catch (e) {
      setError(String(e));
      setStep("parsed");
    }
  }

  return (
    <div className="space-y-6">
      {/* Step 1: Input */}
      <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
        <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">
          Your Trading Insight · {MARKET_LABELS[market]}
        </h2>
        <textarea
          value={insight}
          onChange={(e) => setInsight(e.target.value)}
          placeholder={
            market === "A_SHARE"
              ? "例如：當上證指數MACD日線金叉，且成交量放大1.5倍以上時買入，跌破5日均線止損..."
              : market === "US"
              ? "e.g. Buy when 50-day MA crosses above 200-day MA with RSI above 50, stop loss 8%..."
              : "Describe your trading insight in natural language..."
          }
          rows={4}
          className="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-sm resize-none focus:outline-none focus:border-blue-500 placeholder-gray-600"
        />
        <div className="mt-3 flex gap-3">
          <button
            onClick={handleParse}
            disabled={!insight.trim()}
            className="px-5 py-2 bg-blue-600 hover:bg-blue-500 disabled:opacity-40 disabled:cursor-not-allowed rounded-lg text-sm font-medium transition-colors"
          >
            Parse with Claude AI →
          </button>
          {step !== "input" && (
            <button
              onClick={() => { setStep("input"); setSchema(null); setMetrics(null); }}
              className="px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors"
            >
              Reset
            </button>
          )}
        </div>
        {error && (
          <p className="mt-2 text-sm text-red-400">{error}</p>
        )}
      </div>

      {/* Step 2: Parsed Schema */}
      {schema && step !== "input" && (
        <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
          <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
            Parsed Strategy
          </h2>

          {/* Entry conditions */}
          <div className="mb-4">
            <p className="text-xs text-gray-500 mb-2">ENTRY CONDITIONS ({schema.entry.logic})</p>
            <div className="space-y-2">
              {schema.entry.indicators.map((ind, i) => (
                <div key={i} className="flex items-center gap-3 bg-gray-800 rounded-lg px-3 py-2 text-sm">
                  <span className="text-blue-400 font-mono font-bold">{ind.name}</span>
                  <span className="text-gray-400">{ind.signal}</span>
                  <span className="text-gray-600 text-xs">{ind.timeframe}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Exit conditions */}
          <div className="mb-4">
            <p className="text-xs text-gray-500 mb-2">EXIT CONDITIONS</p>
            <div className="flex gap-4 text-sm">
              {schema.exit.stop_loss_pct && (
                <span className="bg-red-900/40 text-red-300 px-3 py-1 rounded-full">
                  Stop Loss {(schema.exit.stop_loss_pct * 100).toFixed(1)}%
                </span>
              )}
              {schema.exit.take_profit_pct && (
                <span className="bg-green-900/40 text-green-300 px-3 py-1 rounded-full">
                  Take Profit {(schema.exit.take_profit_pct * 100).toFixed(1)}%
                </span>
              )}
              {schema.exit.trailing_stop_pct && (
                <span className="bg-yellow-900/40 text-yellow-300 px-3 py-1 rounded-full">
                  Trailing {(schema.exit.trailing_stop_pct * 100).toFixed(1)}%
                </span>
              )}
            </div>
          </div>

          {/* Position sizing */}
          <div className="text-xs text-gray-500">
            Position: {(schema.position_sizing.fraction * 100).toFixed(0)}% per trade ·
            Max {schema.position_sizing.max_positions} positions ·
            Universe: {schema.universe}
          </div>

          {step !== "result" && (
            <button
              onClick={handleBacktest}
              className="mt-4 px-5 py-2 bg-emerald-600 hover:bg-emerald-500 rounded-lg text-sm font-medium transition-colors"
            >
              Run Backtest ({schema.backtest_config.start_date} → {schema.backtest_config.end_date})
            </button>
          )}
        </div>
      )}

      {/* Step 3: Running */}
      {step === "running" && (
        <div className="bg-gray-900 rounded-xl p-6 border border-gray-800 text-center">
          <div className="animate-spin text-2xl mb-3">⚙️</div>
          <p className="text-sm text-gray-400">Running backtest on {MARKET_LABELS[market]} data...</p>
        </div>
      )}

      {/* Step 4: Results */}
      {metrics && step === "result" && (
        <div className="bg-gray-900 rounded-xl p-6 border border-gray-800">
          <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
            Backtest Results
          </h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[
              { label: "Annual Return", value: `${metrics.annual_return_pct.toFixed(2)}%`, color: metrics.annual_return_pct > 0 ? "text-green-400" : "text-red-400" },
              { label: "Sharpe Ratio", value: metrics.sharpe_ratio.toFixed(2), color: metrics.sharpe_ratio > 1 ? "text-green-400" : "text-yellow-400" },
              { label: "Max Drawdown", value: `${metrics.max_drawdown_pct.toFixed(2)}%`, color: "text-red-400" },
              { label: "Win Rate", value: `${(metrics.win_rate * 100).toFixed(1)}%`, color: metrics.win_rate > 0.5 ? "text-green-400" : "text-yellow-400" },
              { label: "Alpha vs Bench", value: `${metrics.alpha.toFixed(2)}%`, color: metrics.alpha > 0 ? "text-green-400" : "text-red-400" },
              { label: "Beta", value: metrics.beta.toFixed(2), color: "text-gray-300" },
              { label: "Total Trades", value: metrics.total_trades.toString(), color: "text-gray-300" },
              { label: "Avg Hold Days", value: metrics.avg_holding_days.toFixed(1), color: "text-gray-300" },
            ].map((m) => (
              <div key={m.label} className="bg-gray-800 rounded-lg p-3">
                <p className="text-xs text-gray-500 mb-1">{m.label}</p>
                <p className={`text-lg font-bold ${m.color}`}>{m.value}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
