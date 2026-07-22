"use client";

import { useState } from "react";
import StrategyInput from "@/components/strategy/StrategyInput";
import Leaderboard from "@/components/leaderboard/Leaderboard";
import LegendPanel from "@/components/legends/LegendPanel";
import { Market } from "@strategy-arena/types";

type Tab = "arena" | "legends" | "leaderboard";

export default function Home() {
  const [activeTab, setActiveTab] = useState<Tab>("arena");
  const [selectedMarket, setSelectedMarket] = useState<Market>("A_SHARE");

  return (
    <main className="min-h-screen bg-gray-950 text-white">
      {/* Header */}
      <header className="border-b border-gray-800 px-4 py-4 flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold tracking-tight">Strategy Arena</h1>
          <p className="text-xs text-gray-400 mt-0.5">
            Your insight. Quantified. Ranked globally.
          </p>
        </div>

        {/* Market selector */}
        <select
          value={selectedMarket}
          onChange={(e) => setSelectedMarket(e.target.value as Market)}
          className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:border-blue-500"
        >
          <option value="A_SHARE">🇨🇳 A股</option>
          <option value="US">🇺🇸 美股</option>
          <option value="CRYPTO">₿ 加密貨幣</option>
          <option value="TW">🇹🇼 台股</option>
          <option value="HK">🇭🇰 港股</option>
          <option value="FX">💱 外匯</option>
        </select>
      </header>

      {/* Tabs */}
      <nav className="border-b border-gray-800 px-4">
        <div className="flex gap-6">
          {(["arena", "legends", "leaderboard"] as Tab[]).map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`py-3 text-sm font-medium border-b-2 transition-colors ${
                activeTab === tab
                  ? "border-blue-500 text-blue-400"
                  : "border-transparent text-gray-400 hover:text-gray-200"
              }`}
            >
              {tab === "arena" && "⚔️ My Strategy"}
              {tab === "legends" && "👑 Legend Traders"}
              {tab === "leaderboard" && "🏆 Leaderboard"}
            </button>
          ))}
        </div>
      </nav>

      {/* Content */}
      <div className="max-w-6xl mx-auto px-4 py-6">
        {activeTab === "arena" && (
          <StrategyInput market={selectedMarket} />
        )}
        {activeTab === "legends" && (
          <LegendPanel market={selectedMarket} />
        )}
        {activeTab === "leaderboard" && (
          <Leaderboard market={selectedMarket} />
        )}
      </div>
    </main>
  );
}
