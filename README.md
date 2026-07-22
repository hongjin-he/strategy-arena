# Strategy Arena

**Your insight. Quantified. Ranked globally.**

Strategy Arena bridges the gap between intuition and execution: retail investors describe trading ideas in natural language, Claude AI converts them into precise strategy rules, and our multi-market backtesting engine produces audited, comparable performance metrics.

---

## The Problem

Most retail investors have genuine market insights — but lack the mathematical and programming skills to:
1. Express those insights as executable trading rules
2. Test them rigorously on historical data
3. Control risk systematically
4. Compare themselves against other strategies or legendary traders

Strategy Arena solves all four.

---

## How It Works

```
User writes:  "當MACD日線金叉且成交量放大1.5倍時買入，跌破5日線止損"
                              ↓  Claude AI (parser)
Structured:   entry: [MACD golden_cross 1D, VOLUME ratio>1.5 1D]
              exit:  stop_loss=5%, universe=CSI300
                              ↓  Market Router
Engine:       QLib (A股) | LEAN (US) | Freqtrade (Crypto) | ...
                              ↓  Backtest (2018–2024)
Result:       Annual +23.4% | Sharpe 1.42 | MaxDD -18.2% | Rank #47 globally
```

---

## Markets & Engines

| Market | Engine | Status |
|---|---|---|
| 🇨🇳 A股 | QLib (Microsoft) | ✅ Mock ready · 🔧 Prod: `pip install pyqlib` |
| 🇺🇸 US / FX | QuantConnect LEAN | 🔧 Adapter ready |
| ₿ Crypto | Freqtrade + CCXT | 🔧 Adapter ready |
| 🇹🇼 Taiwan | Shioaji (永豐金) | 🔧 Adapter ready |
| 🇭🇰 Hong Kong | Futu OpenD | 🔧 Adapter ready |

---

## Legend Trader Schools

Learn from distilled wisdom of history's greatest traders:

| School | Figure | Core Signal |
|---|---|---|
| 量價關係派 | 威科夫 (Wyckoff) | Supply/demand cycles via volume-price divergence |
| 趨勢動量派 | 利弗莫爾 (Livermore) | Pivot point breakouts, trend momentum |
| 突破瓶頸派 | 白髮女 | Key resistance breakout with volume surge |
| 量化統計派 | 梁聖 | Factor IC scoring, statistical edge |
| 宏觀基本面派 | 達利歐 / 巴菲特 | Economic cycles + valuation anchoring |
| A股游資派 | 徐翔 | Sector rotation, hot money flows, chip concentration |

Each school generates canonical strategies you can run directly, study, or adapt.

---

## Platform

| Platform | Tech | Status |
|---|---|---|
| 🌐 Web (desktop + mobile responsive) | Next.js 14 + TypeScript + Tailwind | ✅ |
| 🖥️ Desktop App | Tauri (wraps web) | 🔧 |
| 📱 Mobile App (iOS + Android) | Expo (React Native) | 🔧 |
| ⚙️ Backend API | FastAPI + PostgreSQL + Redis + Celery | ✅ |

---

## Quick Start

```bash
# 1. Clone
git clone https://github.com/Abstractor-bit/strategy-arena
cd strategy-arena

# 2. Start all services (mock mode — no API keys needed)
docker-compose up

# 3. Open web app
open http://localhost:3000

# 4. Test the API
curl -X POST http://localhost:8000/api/v1/parse \
  -H "Content-Type: application/json" \
  -d '{"insight": "当MACD金叉且成交量放大时买入，止损5%", "market": "A_SHARE"}'
```

### Switch to real Claude API
```bash
# .env
USE_MOCK=false
ANTHROPIC_API_KEY=sk-ant-...
```

### Enable real QLib data (A股)
```bash
pip install pyqlib
python -m qlib.run.get_data qlib_data --target_dir ~/.qlib/qlib_data/cn_data --region cn
export QLIB_DATA_DIR=~/.qlib/qlib_data/cn_data
USE_MOCK=false docker-compose up
```

---

## Architecture

```
strategy-arena/
├── backend/
│   └── strategy_arena/
│       ├── core/
│       │   ├── schema.py       # Canonical data models (Pydantic)
│       │   └── parser.py       # NL → Strategy (Claude API / mock)
│       ├── engines/
│       │   ├── base.py         # Abstract engine + shared metrics
│       │   ├── qlib_adapter.py # A股 (QLib)
│       │   ├── lean_adapter.py # US/FX (QuantConnect LEAN)
│       │   ├── freqtrade_adapter.py
│       │   └── shioaji_adapter.py
│       ├── analytics/
│       │   ├── performance.py  # Sharpe, MaxDD, Alpha, IR
│       │   └── leaderboard.py
│       ├── legends/
│       │   ├── wyckoff.py      # 威科夫
│       │   ├── livermore.py    # 利弗莫爾
│       │   ├── baifanv.py      # 白髮女
│       │   ├── liangsheng.py   # 梁聖
│       │   ├── macro_fundamental.py  # 達利歐/巴菲特
│       │   └── xu_xiang.py    # 徐翔
│       └── api/main.py         # FastAPI
├── apps/
│   ├── web/                    # Next.js 14
│   ├── mobile/                 # Expo React Native
│   └── desktop/                # Tauri
├── packages/
│   ├── types/                  # Shared TypeScript types
│   ├── api-client/             # Shared API client
│   └── ui/                     # Shared component library
└── docker-compose.yml
```

---

## API Reference

```
POST /api/v1/parse              → StrategySchema
POST /api/v1/backtest           → job_id
GET  /api/v1/backtest/{job_id}  → PerformanceMetrics
GET  /api/v1/leaderboard        → LeaderboardEntry[]
POST /api/v1/legends/strategy   → StrategySchema (from school)
POST /api/v1/legends/explain    → natural language market analysis
```

Full OpenAPI docs at `http://localhost:8000/docs`

---

## Roadmap

- [x] Core schema + Claude parser (mock + real)
- [x] QLib adapter (A股) with mock equity curve
- [x] Base metrics engine (Sharpe, MaxDD, Alpha, IR, Calmar)
- [x] Wyckoff school (canonical strategy + market explanation)
- [x] FastAPI with async backtest jobs
- [x] Next.js web app (parse → review → backtest → results)
- [x] Shared TypeScript types
- [x] Docker-compose (full stack)
- [ ] LEAN adapter (美股/外匯)
- [ ] Freqtrade adapter (加密貨幣)
- [ ] Shioaji adapter (台股)
- [ ] PostgreSQL persistence + Alembic migrations
- [ ] Redis leaderboard cache
- [ ] Remaining 5 legend schools
- [ ] Expo mobile app
- [ ] Tauri desktop app
- [ ] Equity curve chart (Recharts)
- [ ] Strategy comparison view

---

*Built by [HongJin HE](https://github.com/Abstractor-bit) · Alpha Flow Research*
