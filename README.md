# 🏢 Company Financial Health Analyzer

A financial analytics and distress risk diagnostic web application built with **Streamlit**, **Plotly**, **pandas**, and **SQLite**. It models corporate bankruptcy probability using the **Altman Z-Score** formula, tracks multi-year financial trajectories, generates tactical rule-based improvement suggestions, benchmarks against industry peers, and creates 1-page executive PDF diagnostic summaries.

---

## ⚡ Quick Start

### 1. Launch the Streamlit App
Ensure your virtual environment is active or run directly using `uv`:

```bash
# Using uv (recommended)
uv run streamlit run app.py

# Or using standard python/venv
.venv\Scripts\activate
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

### 2. Run Automated Tests
```bash
uv run pytest -v
```

---

## 📐 Core Scoring Logic: The Altman Z-Score

$$Z = 1.2A + 1.4B + 3.3C + 0.6D + 1.0E$$

| Component | Metric | Financial Meaning | Weight |
|---|---|---|---|
| **Ratio A** | $\text{Working Capital} / \text{Total Assets}$ | Short-term liquidity cushion | **1.2x** |
| **Ratio B** | $\text{Retained Earnings} / \text{Total Assets}$ | Cumulative profitability & reinvested history | **1.4x** |
| **Ratio C** | $\text{EBIT} / \text{Total Assets}$ | Operating asset efficiency & true earnings productivity | **3.3x** |
| **Ratio D** | $\text{Market Value of Equity} / \text{Total Liabilities}$ | Leverage buffer against solvency shocks | **0.6x** |
| **Ratio E** | $\text{Sales} / \text{Total Assets}$ | Asset turnover & revenue generation capacity | **1.0x** |

### 🚦 Risk Zones
- 🟢 **Safe Zone ($Z > 2.99$)**: Robust balance sheet health, negligible short-term default risk.
- 🟡 **Grey Zone ($1.81 \le Z \le 2.99$)**: Moderate distress vulnerability; requires close operational monitoring.
- 🔴 **Distress Zone ($Z < 1.81$)**: High probability of insolvency within 2 years.

---

## 🌟 Key Application Features

1. **Company Directory & Search**:
   - Filter by Sector (Technology, Manufacturing, Consumer Retail).
   - Live company name / ticker search.
   - High-level portfolio risk distribution metrics (% Safe, % Grey, % Distress).

2. **Company Overview & Hero Badge**:
   - Instant visual identification of current Altman Z-score and risk zone.
   - Plain-language executive diagnostic paragraph.
   - **"What to Watch"** priority action items.

3. **5-Ratio Decomposition & Suggestions**:
   - Interactive Plotly chart showing each ratio's weighted contribution to total $Z$.
   - Component status indicators (Healthy / Caution / Weak).
   - Tactical, rule-based recommendations tailored to each flagged ratio.

4. **Multi-Year Historical Trend & Decline Alerts**:
   - Interactive line chart spanning 3–5 years with shaded Safe, Grey, and Distress zone bands.
   - Automated detection for 2+ consecutive years of score deterioration with primary driver identification.

5. **Sector Peer Benchmarking**:
   - Visual comparison of company score vs sector average, median, and peer group.
   - Sector Leaderboard highlighting top-performing peers.
   - Quantitative gap analysis identifying the specific lagging metrics.

6. **1-Page Executive PDF Report Export**:
   - Formatted single-page PDF report with company metadata, score badge, ratio decomposition, historical trend, sector benchmark, and priority action items.

7. **Flexible Ingestion (yfinance + CSV Upload)**:
   - Live financial pull via Yahoo Finance for any public ticker.
   - Custom CSV financial statement upload parser with template download.
   - Local SQLite database caching for instant re-runs.

---

## 📂 Deliverable Codebase Structure

```
company_financial_health_analyzer/
├── app.py                      # Main Streamlit web application
├── requirements.txt            # Project dependencies
├── README.md                   # Application documentation
├── scoring/
│   ├── __init__.py
│   └── zscore.py               # Altman Z-score math, zones & ratio engine
├── suggestions/
│   ├── __init__.py
│   └── engine.py               # Rule-based recommendations & trend alerts
├── data/
│   ├── __init__.py
│   ├── db.py                   # SQLite cache & database manager
│   ├── seed_data.py            # Pre-seeded dataset (21 companies, 2020-2024)
│   ├── financial_health.db     # SQLite database
│   ├── sample_companies.csv    # Exportable master CSV dataset
│   ├── financial_template.csv  # CSV upload template
│   └── uploads/                # Directory for user uploaded CSVs
├── utils/
│   ├── __init__.py
│   ├── fetcher.py              # yfinance live puller + CSV parser
│   ├── charts.py               # Interactive Plotly chart builders
│   └── pdf_export.py           # ReportLab 1-page PDF generator
└── tests/
    ├── __init__.py
    ├── test_scoring.py         # Unit tests for scoring math & boundaries
    └── test_suggestions.py     # Unit tests for rules, trends & PDF generation
```
