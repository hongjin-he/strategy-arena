"use client";

import { useEffect, useState } from "react";
import { Market, LeaderboardEntry, MARKET_LABELS, SCHOOL_LABELS } from "@strategy-arena/types";

interface Props {
  market: Market;
}

export default function Leaderboard({ market }: Props) {
  const [entries, setEntries] = useState<LeaderboardEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState<"sharpe_ratio" | "annual_return_pct" | "calmar_ratio">("sharpe_ratio");

  const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

  useEffect(() => {
    setLoading(true);
    setError(null);
    fetch(`${API}/api/v1/leaderboard?market=${market}&sort_by=${sortBy}&limit=20`)
      .then((r) => {
        if (!r.ok) throw new Error("Failed to load leaderboard");
        return r.json();
      })
      .then((data) => {
        setEntries(data.entries ?? []);
        setLoading(false);
      })
      .catch((e) => {
        setError(String(e));
        setLoading(false);
      });
  }, [market, sortBy]);

  const getRankBadge = (rank: number) => {
    if (rank === 1) return "🥇";
    if (rank === 2) return "🥈";
    if (rank === 3) return "🥉";
    return `#${rank}`;
  };

  const getReturnColor = (pct: number) =>
    pct >= 20 ? "text-emerald-400" : pct >= 0 ? "text-green-400" : "text-red-400";

  const getSharpeColor = (s: number) =>
    s >= 1.5 ? "text-emerald-400" : s >= 1.0 ? "text-yellow-400" : "text-red-400";

  return (
    <div className="space-y-4">
      {/* Header + sort */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold">Global Leaderboard</h2>
          <p className="text-xs text-gray-400 mt-0.5">
            Top strategies on {MARKET_LABELS[market]} · Updated daily
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-500">Sort by:</span>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as typeof sortBy)}
            className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:border-blue-500"
          >
            <option value="sharpe_ratio">Sharpe Ratio</option>
            <option value="annual_return_pct">Annual Return</option>
            <option value="calmar_ratio">Calmar Ratio</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="bg-gray-900 rounded-xl border border-gray-800 overflow-hidden">
        {loading ? (
          <div className="p-12 text-center">
            <div className="animate-spin text-2xl mb-2">⚙️</div>
            <p className="text-sm text-gray-400">Loading leaderboard...</p>
          </div>
        ) : error ? (
          <div className="p-12 text-center">
            <p className="text-sm text-red-400">{error}</p>
          </div>
        ) : entries.length === 0 ? (
          <div className="p-12 text-center">
            <p className="text-gray-400 text-sm">No strategies ranked yet.</p>
            <p className="text-gray-600 text-xs mt-1">Submit yours from the ⚔️ My Strategy tab.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-800 text-xs text-gray-500 uppercase tracking-wider">
                  <th className="px-4 py-3 text-left w-12">Rank</th>
                  <th className="px-4 py-3 text-left">Strategy Insight</th>
                  <th className="px-4 py-3 text-left">School</th>
                  <th className="px-4 py-3 text-right">Annual Return</th>
                  <th className="px-4 py-3 text-right">Sharpe</th>
                  <th className="px-4 py-3 text-right">Max DD</th>
                  <th className="px-4 py-3 text-right">Calmar</th>
                  <th className="px-4 py-3 text-right">Win Rate</th>
                </tr>
              </thead>
              <tbody>
                {entries.map((entry, idx) => (
                  <tr
                    key={entry.strategy_id}
                    className="border-b border-gray-800/50 hover:bg-gray-800/40 transition-colors"
                  >
                    <td className="px-4 py-3 font-mono font-bold">
                      {getRankBadge(entry.rank ?? idx + 1)}
                    </td>
                    <td className="px-4 py-3 max-w-xs">
                      <p className="text-gray-200 truncate" title={entry.raw_insight}>
                        {entry.raw_insight}
                      </p>
                      <p className="text-xs text-gray-600 mt-0.5">
                        {entry.computed_at?.slice(0, 10)} · {entry.total_trades} trades
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-xs bg-gray-800 border border-gray-700 px-2 py-0.5 rounded-full text-gray-300">
                        {SCHOOL_LABELS[entry.school] ?? entry.school}
                      </span>
                    </td>
                    <td className={`px-4 py-3 text-right font-mono font-bold ${getReturnColor(entry.annual_return_pct)}`}>
                      {entry.annual_return_pct >= 0 ? "+" : ""}{entry.annual_return_pct.toFixed(1)}%
                    </td>
                    <td className={`px-4 py-3 text-right font-mono ${getSharpeColor(entry.sharpe_ratio)}`}>
                      {entry.sharpe_ratio.toFixed(2)}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-red-400">
                      {entry.max_drawdown_pct.toFixed(1)}%
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-gray-300">
                      {entry.calmar_ratio.toFixed(2)}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-gray-300">
                      {(entry.win_rate * 100).toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Legend */}
      <p className="text-xs text-gray-600 text-center">
        Sharpe ≥ 1.5 = elite · Calmar ≥ 1.0 = disciplined risk · All backtests 2018–2024
      </p>
    </div>
  );
}
