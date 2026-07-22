"use client";

import { useState } from "react";
import {
  Market, TradingSchool, StrategySchema, PerformanceMetrics,
  MARKET_LABELS, SCHOOL_LABELS
} from "@strategy-arena/types";

interface Props {
  market: Market;
}

const SCHOOL_DESCRIPTIONS: Record<TradingSchool, { tagline: string; icon: string; color: string }> = {
  wyckoff:           { tagline: "量價關係 · Supply/demand cycles via volume-price divergence", icon: "📊", color: "blue" },
  livermore:         { tagline: "趨勢動量 · Pivot point breakouts, never average down", icon: "🚀", color: "purple" },
  baifanv:           { tagline: "突破頸線 · Neckline breakout with explosive volume surge", icon: "💥", color: "orange" },
  liangsheng:        { tagline: "量化統計 · Multi-factor IC scoring, statistical edge", icon: "📐", color: "cyan" },
  macro_fundamental: { tagline: "宏觀基本面 · Economic cycles + quality valuation", icon: "🌏", color: "green" },
  xu_xiang:          { tagline: "A股游資 · Hot money flow, sector rotation, chip concentration", icon: "🔥", color: "red" },
  custom:            { tagline: "Custom strategy", icon: "⚙️", color: "gray" },
};

const COLOR_CLASSES: Record<string, string> = {
  blue:   "border-blue-500/40 hover:border-blue-500/80 bg-blue-900/10",
  purple: "border-purple-500/40 hover:border-purple-500/80 bg-purple-900/10",
  orange: "border-orange-500/40 hover:border-orange-500/80 bg-orange-900/10",
  cyan:   "border-cyan-500/40 hover:border-cyan-500/80 bg-cyan-900/10",
  green:  "border-green-500/40 hover:border-green-500/80 bg-green-900/10",
  red:    "border-red-500/40 hover:border-red-500/80 bg-red-900/10",
  gray:   "border-gray-500/40 hover:border-gray-500/80 bg-gray-900/10",
};

const ACTIVE_COLOR_CLASSES: Record<string, string> = {
  blue:   "border-blue-500 bg-blue-900/20",
  purple: "border-purple-500 bg-purple-900/20",
  orange: "border-orange-500 bg-orange-900/20",
  cyan:   "border-cyan-500 bg-cyan-900/20",
  green:  "border-green-500 bg-green-900/20",
  red:    "border-red-500 bg-red-900/20",
  gray:   "border-gray-500 bg-gray-900/20",
};

export default function LegendPanel({ market }: Props) {
  const [selectedSchool, setSelectedSchool] = useState<TradingSchool | null>(null);
  const [schema, setSchema] = useState<StrategySchema | null>(null);
  const [explanation, setExplanation] = useState<string | null>(null);
  const [metrics, setMetrics] = useState<PerformanceMetrics | null>(null);
  const [loading, setLoading] = useState(false);
  const [runningBacktest, setRunningBacktest] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

  const schools = (Object.keys(SCHOOL_DESCRIPTIONS) as TradingSchool[]).filter(s => s !== "custom");

  async function loadSchool(school: TradingSchool) {
    setSelectedSchool(school);
    setSchema(null);
    setMetrics(null);
    setExplanation(null);
    setError(null);
    setLoading(true);
    try {
      const [stratRes, explainRes] = await Promise.all([
        fetch(`${API}/api/v1/legends/strategy`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ school, market }),
        }),
        fetch(`${API}/api/v1/legends/explain`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ school, market_context: { volume_ratio: 1.8, price_vs_52w_high_pct: -3, trend_direction: "uptrend" } }),
        }),
      ]);
      if (!stratRes.ok) throw new Error(await stratRes.text());
      const stratData = await stratRes.json();
      setSchema(stratData.strategy);
      if (explainRes.ok) {
        const explainData = await explainRes.json();
        setExplanation(explainData.explanation);
      }
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }

  async function runLegendBacktest() {
    if (!schema) return;
    setRunningBacktest(true);
    setError(null);
    try {
      const res = await fetch(`${API}/api/v1/backtest`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ strategy_id: schema.strategy_id }),
      });
      const { job_id } = await res.json();

      for (let i = 0; i < 60; i++) {
        await new Promise((r) => setTimeout(r, 2000));
        const poll = await fetch(`${API}/api/v1/backtest/${job_id}`);
        const data = await poll.json();
        if (data.status === "done") { setMetrics(data.result); break; }
        if (data.status === "failed") throw new Error("Backtest failed");
      }
    } catch (e) {
      setError(String(e));
    } finally {
      setRunningBacktest(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold">Legend Trader Schools</h2>
        <p className="text-xs text-gray-400 mt-0.5">
          Distilled wisdom from history's greatest traders · {MARKET_LABELS[market]}
        </p>
      </div>

      {/* School grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {schools.map((school) => {
          const { tagline, icon, color } = SCHOOL_DESCRIPTIONS[school];
          const isActive = selectedSchool === school;
          return (
            <button
              key={school}
              onClick={() => loadSchool(school)}
              className={`text-left p-4 rounded-xl border transition-all ${
                isActive ? ACTIVE_COLOR_CLASSES[color] : COLOR_CLASSES[color]
              }`}
            >
              <div className="flex items-start gap-3">
                <span className="text-2xl">{icon}</span>
                <div>
                  <p className="font-semibold text-sm">{SCHOOL_LABELS[school]}</p>
                  <p className="text-xs text-gray-400 mt-0.5 leading-relaxed">{tagline}</p>
                </div>
              </div>
            </button>
          );
        })}
      </div>

      {/* Detail panel */}
      {selectedSchool && (
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6 space-y-5">
          {loading ? (
            <div className="text-center py-8">
              <div className="animate-spin text-2xl mb-2">⚙️</div>
              <p className="text-sm text-gray-400">Loading {SCHOOL_LABELS[selectedSchool!]} strategy...</p>
            </div>
          ) : error ? (
            <p className="text-red-400 text-sm">{error}</p>
          ) : schema ? (
            <>
              <div>
                <h3 className="font-bold text-base mb-1">{SCHOOL_LABELS[selectedSchool]}</h3>
                <p className="text-xs text-gray-500">{SCHOOL_DESCRIPTIONS[selectedSchool].tagline}</p>
              </div>

              {/* Entry conditions */}
              <div>
                <p className="text-xs text-gray-500 uppercase tracking-wider mb-2">Entry Conditions ({schema.entry.logic})</p>
                <div className="space-y-2">
                  {schema.entry.indicators.map((ind, i) => (
                    <div key={i} className="flex items-center gap-3 bg-gray-800 rounded-lg px-3 py-2 text-sm">
                      <span className="text-blue-400 font-mono font-bold min-w-fit">{ind.name}</span>
                      <span className="text-gray-300">{ind.signal}</span>
                      <span className="text-gray-600 text-xs ml-auto">{ind.timeframe}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Exit + sizing */}
              <div className="flex flex-wrap gap-2 text-xs">
                {schema.exit.stop_loss_pct && (
                  <span className="bg-red-900/40 text-red-300 px-3 py-1.5 rounded-full">
                    Stop Loss {(schema.exit.stop_loss_pct * 100).toFixed(0)}%
                  </span>
                )}
                {schema.exit.take_profit_pct && (
                  <span className="bg-green-900/40 text-green-300 px-3 py-1.5 rounded-full">
                    Take Profit {(schema.exit.take_profit_pct * 100).toFixed(0)}%
                  </span>
                )}
                {schema.exit.trailing_stop_pct && (
                  <span className="bg-yellow-900/40 text-yellow-300 px-3 py-1.5 rounded-full">
                    Trailing {(schema.exit.trailing_stop_pct * 100).toFixed(0)}%
                  </span>
                )}
                <span className="bg-gray-800 text-gray-300 px-3 py-1.5 rounded-full">
                  {(schema.position_sizing.fraction * 100).toFixed(0)}% per position · max {schema.position_sizing.max_positions}
                </span>
                <span className="bg-gray-800 text-gray-300 px-3 py-1.5 rounded-full">
                  Universe: {schema.universe}
                </span>
              </div>

              {/* Explanation */}
              {explanation && (
                <div className="bg-gray-800/60 rounded-lg p-4">
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-2">Current Market Read</p>
                  <div className="space-y-1">
                    {explanation.split(" | ").map((part, i) => (
                      <p key={i} className="text-sm text-gray-300 leading-relaxed">{part}</p>
                    ))}
                  </div>
                </div>
              )}

              {/* Backtest results */}
              {!metrics && !runningBacktest && (
                <button
                  onClick={runLegendBacktest}
                  className="px-5 py-2 bg-emerald-600 hover:bg-emerald-500 rounded-lg text-sm font-medium transition-colors"
                >
                  Run Historical Backtest (2018–2024) →
                </button>
              )}

              {runningBacktest && (
                <div className="flex items-center gap-2 text-sm text-gray-400">
                  <span className="animate-spin">⚙️</span>
                  Running backtest...
                </div>
              )}

              {metrics && (
                <div>
                  <p className="text-xs text-gray-500 uppercase tracking-wider mb-3">Historical Performance</p>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {[
                      { label: "Annual Return", value: `${metrics.annual_return_pct.toFixed(1)}%`, color: metrics.annual_return_pct > 0 ? "text-green-400" : "text-red-400" },
                      { label: "Sharpe Ratio", value: metrics.sharpe_ratio.toFixed(2), color: metrics.sharpe_ratio > 1 ? "text-green-400" : "text-yellow-400" },
                      { label: "Max Drawdown", value: `${metrics.max_drawdown_pct.toFixed(1)}%`, color: "text-red-400" },
                      { label: "Calmar Ratio", value: metrics.calmar_ratio.toFixed(2), color: metrics.calmar_ratio > 1 ? "text-green-400" : "text-yellow-400" },
                      { label: "Win Rate", value: `${(metrics.win_rate * 100).toFixed(1)}%`, color: "text-gray-300" },
                      { label: "Alpha vs Bench", value: `${metrics.alpha.toFixed(1)}%`, color: metrics.alpha > 0 ? "text-green-400" : "text-red-400" },
                      { label: "Total Trades", value: metrics.total_trades.toString(), color: "text-gray-300" },
                      { label: "Avg Hold (days)", value: metrics.avg_holding_days.toFixed(1), color: "text-gray-300" },
                    ].map((m) => (
                      <div key={m.label} className="bg-gray-800 rounded-lg p-3">
                        <p className="text-xs text-gray-500 mb-1">{m.label}</p>
                        <p className={`text-lg font-bold ${m.color}`}>{m.value}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : null}
        </div>
      )}
    </div>
  );
}
