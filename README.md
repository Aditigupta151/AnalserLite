# AnalyserLite — AI-Powered BI Platform v2.0

> Inspired by Power BI · Built with Flask + Pandas · Enhanced per Architecture Blueprint

## 🚀 Quick Start

```bash
pip install -r requirements.txt
python app.py
```

Open → http://localhost:5050

**Demo Accounts:**
| Username | Password | Role |
|----------|----------|------|
| admin    | admin123 | Admin |
| demo     | demo123  | Analyst |

## 📄 Pages Implemented (per Blueprint)

| # | Page | Status |
|---|------|--------|
| 1 | Login | ✅ |
| 2 | Home Dashboard | ✅ |
| 3 | Dataset Manager | ✅ |
| 4 | Dataset Preview | ✅ |
| 5 | Visual ETL Builder | ✅ |
| 6 | Data Modeling | ✅ |
| 7 | Dashboard Builder | ✅ |
| 8 | Chart Builder (Viewer) | ✅ |
| 9 | AI Insights | ✅ |
| 10 | Forecasting | ✅ |
| 11 | Reports | ✅ |
|   | Settings & Profile | ✅ |

## 🏗️ Architecture

```
CSV / Excel / SQL / API
        ↓
  Dataset Manager
        ↓
  Validation Layer
        ↓
  ETL Engine (modules/etl.py)
        ↓
  Analytics Engine (Pandas / NumPy)
        ↓
  Visualization Engine (Chart.js)
        ↓
  Dashboard Builder
        ↓
  AI Insight Engine (Claude API)
        ↓
  Reports Engine
```

## 🧩 Feature Modules

- **`modules/analyzer.py`** — Column stats, extended statistics, summary
- **`modules/data_loader.py`** — CSV/Excel loading
- **`modules/filter.py`** — Filter/slice dataframes
- **`modules/etl.py`** — 8 ETL step types (remove nulls, rename, type cast, filter rows, drop cols, create cols, trim, dedup)
- **`modules/forecasting.py`** — Linear, Moving Average, Prophet (stub), LSTM (stub) with confidence intervals
- **`modules/ai_query.py`** — Claude API for natural language → chart mapping

## 🔑 AI Insights

Set your Anthropic API key for full AI:
```bash
export ANTHROPIC_API_KEY=your_key_here
python app.py
```

Without a key, AI falls back to smart rule-based analysis.

## 🗺️ Roadmap

| Version | Features |
|---------|----------|
| v2.0 *(current)* | Dataset Manager, KPI Cards, Charts, AI Insights, ETL, Forecasting, Dashboard Builder, Reports |
| v3.0 | PostgreSQL backend, Visual Data Modeling, Drill Down |
| v4.0 | AI Copilot, Auto Dashboard Generation, Real forecasting models |
| v5.0 | Real-Time Analytics, Multi-Tenant SaaS, Team Collaboration |
