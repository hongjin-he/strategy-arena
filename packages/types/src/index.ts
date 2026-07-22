// Strategy Arena — Shared TypeScript Types
// Used by web, mobile, and desktop apps

export type Market = "A_SHARE" | "US" | "CRYPTO" | "TW" | "HK" | "FX";
export type Engine = "qlib" | "lean" | "freqtrade" | "shioaji" | "futu";
export type TradingSchool =
  | "wyckoff"
  | "livermore"
  | "baifanv"
  | "liangsheng"
  | "macro_fundamental"
  | "xu_xiang"
  | "custom";

export interface Indicator {
  name: string;
  signal: string;
  timeframe: string;
  params: Record<string, unknown>;
}

export interface EntryCondition {
  indicators: Indicator[];
  logic: "AND" | "OR";
}

export interface ExitConditions {
  stop_loss_pct: number | null;
  take_profit_pct: number | null;
  trailing_stop_pct: number | null;
  time_based_exit_days: number | null;
  indicator_exit: Indicator[] | null;
}

export interface PositionSizing {
  method: "fixed_fraction" | "kelly" | "equal_weight";
  fraction: number;
  max_positions: number;
  max_single_position_pct: number;
}

export interface BacktestConfig {
  start_date: string;
  end_date: string;
  initial_capital: number;
  benchmark: string;
  commission_rate: number;
  slippage_bps: number;
}

export interface StrategySchema {
  strategy_id: string;
  raw_insight: string;
  market: Market;
  engine: Engine;
  school: TradingSchool;
  universe: string;
  entry: EntryCondition;
  exit: ExitConditions;
  position_sizing: PositionSizing;
  backtest_config: BacktestConfig;
}

export interface PerformanceMetrics {
  strategy_id: string;
  total_return_pct: number;
  annual_return_pct: number;
  monthly_return_pct: number;
  daily_return_pct: number;
  sharpe_ratio: number;
  max_drawdown_pct: number;
  calmar_ratio: number;
  win_rate: number;
  avg_holding_days: number;
  total_trades: number;
  alpha: number;
  beta: number;
  information_ratio: number;
  equity_curve: number[];
  computed_at: string;
}

export interface LeaderboardEntry {
  rank: number;
  strategy_id: string;
  author: string;
  raw_insight: string;
  market: Market;
  school: TradingSchool;
  annual_return_pct: number;
  monthly_return_pct: number;
  daily_return_pct: number;
  sharpe_ratio: number;
  max_drawdown_pct: number;
}

export const MARKET_LABELS: Record<Market, string> = {
  A_SHARE: "A股",
  US: "美股",
  CRYPTO: "加密貨幣",
  TW: "台股",
  HK: "港股",
  FX: "外匯",
};

export const SCHOOL_LABELS: Record<TradingSchool, { en: string; zh: string }> = {
  wyckoff:           { en: "Wyckoff",           zh: "威科夫量價派" },
  livermore:         { en: "Livermore",          zh: "利弗莫爾趨勢派" },
  baifanv:           { en: "Bottleneck",         zh: "白髮女突破派" },
  liangsheng:        { en: "Quantitative",       zh: "梁聖量化派" },
  macro_fundamental: { en: "Macro/Fundamental",  zh: "達利歐/巴菲特宏觀派" },
  xu_xiang:          { en: "A-Share Hot Money",  zh: "徐翔游資派" },
  custom:            { en: "Custom",             zh: "自定義策略" },
};
