"""
Company Financial Health Analyzer
Interactive Streamlit Dashboard for Altman Z-Score Financial Diagnostics
"""

import os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# Internal modules
from data.db import (
    init_db, get_all_companies, get_company_financials,
    get_company_z_scores, get_sector_peers, get_all_companies_summary,
    save_company, save_financial_statement, save_z_score_cache
)
from scoring.zscore import (
    compute_z_score_components, compute_multi_year_scores,
    ZONE_SAFE, ZONE_GREY, ZONE_DISTRESS, ZONE_COLORS, RATIO_CONFIG
)
from suggestions.engine import (
    analyze_ratio_weaknesses, detect_trend_alerts,
    analyze_sector_benchmark, generate_executive_summary_and_recommendations
)
from utils.charts import (
    create_historical_trend_chart, create_ratio_breakdown_chart,
    create_sector_benchmark_chart, create_multi_ratio_history_chart
)
from utils.fetcher import fetch_from_yfinance, parse_custom_csv_statement
from utils.pdf_export import generate_company_pdf_report
from data.seed_data import seed_database

# Page Configuration
st.set_page_config(
    page_title="Company Financial Health Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize database if needed
init_db()

# Custom CSS for polished, modern fintech UI
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    .main-header {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        padding: 22px 28px;
        border-radius: 12px;
        color: white;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
    
    .badge-safe {
        background-color: #d1fae5;
        color: #065f46;
        padding: 6px 14px;
        border-radius: 9999px;
        font-weight: 700;
        font-size: 0.9rem;
        display: inline-block;
        border: 1px solid #10b981;
    }
    
    .badge-grey {
        background-color: #fef3c7;
        color: #92400e;
        padding: 6px 14px;
        border-radius: 9999px;
        font-weight: 700;
        font-size: 0.9rem;
        display: inline-block;
        border: 1px solid #f59e0b;
    }
    
    .badge-distress {
        background-color: #fee2e2;
        color: #991b1b;
        padding: 6px 14px;
        border-radius: 9999px;
        font-weight: 700;
        font-size: 0.9rem;
        display: inline-block;
        border: 1px solid #ef4444;
    }
    
    .metric-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 16px;
        box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
        margin-bottom: 12px;
    }
    
    .ratio-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 12px;
        margin-bottom: 8px;
    }

    .stAlert {
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)


# --- Helper Functions ---
@st.cache_data(ttl=300)
def load_all_companies_data():
    return get_all_companies()


@st.cache_data(ttl=300)
def load_company_summary_df():
    return get_all_companies_summary()


# --- Sidebar Navigation ---
st.sidebar.markdown("### 🏢 Financial Health Analyzer")
st.sidebar.markdown("Altman Z-Score & Bankruptcy Risk Intelligence")
st.sidebar.markdown("---")

all_companies = load_all_companies_data()
if not all_companies:
    seed_database()
    st.cache_data.clear()
    all_companies = load_all_companies_data()

sectors_list = ["All"] + sorted(list(set(c["sector"] for c in all_companies)))

selected_sector = st.sidebar.selectbox("Filter by Sector", sectors_list, index=0)

filtered_companies = all_companies if selected_sector == "All" else [c for c in all_companies if c["sector"] == selected_sector]

# Search input
search_query = st.sidebar.text_input("🔍 Search Company / Ticker", "").strip().lower()

if search_query:
    filtered_companies = [
        c for c in filtered_companies
        if search_query in c["ticker"].lower() or search_query in c["name"].lower()
    ]

# Company Selector
company_options = {f"{c['ticker']} - {c['name']}": c["ticker"] for c in filtered_companies}

if not company_options:
    st.sidebar.warning("No companies match the current filter.")
    selected_ticker = "MSFT" if any(c["ticker"] == "MSFT" for c in all_companies) else all_companies[0]["ticker"]
else:
    selected_label = st.sidebar.selectbox(
        "Select Company to Analyze",
        list(company_options.keys()),
        index=0
    )
    selected_ticker = company_options[selected_label]

st.sidebar.markdown("---")
st.sidebar.markdown("### 🛠️ Tools & Ingestion")

with st.sidebar.expander("🌐 Fetch Live Ticker (yfinance)"):
    live_ticker_input = st.text_input("Enter Ticker Symbol", placeholder="e.g. NVDA, TSLA").strip().upper()
    if st.button("Fetch & Analyze", key="btn_fetch_live"):
        if live_ticker_input:
            with st.spinner(f"Pulling financials for {live_ticker_input}..."):
                success, msg, _ = fetch_from_yfinance(live_ticker_input)
                if success:
                    st.success(msg)
                    st.cache_data.clear()
                    st.rerun()
                else:
                    st.error(msg)
        else:
            st.warning("Please enter a ticker symbol.")

with st.sidebar.expander("📤 Upload Financial CSV"):
    uploaded_file = st.file_uploader("Upload Financial Statements CSV", type=["csv"])
    if uploaded_file is not None:
        if st.button("Process & Ingest CSV", key="btn_upload_csv"):
            success, msg, count = parse_custom_csv_statement(uploaded_file)
            if success:
                st.success(msg)
                st.cache_data.clear()
                st.rerun()
            else:
                st.error(msg)
    
    # Download template button
    template_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "financial_template.csv")
    if os.path.exists(template_path):
        with open(template_path, "rb") as f:
            st.download_button(
                "📥 Download CSV Template",
                data=f.read(),
                file_name="financial_statement_template.csv",
                mime="text/csv",
                key="btn_dl_template"
            )

with st.sidebar.expander("🔄 Data Management"):
    if st.button("Reset / Re-Seed Database", key="btn_reseed"):
        seed_database()
        st.cache_data.clear()
        st.success("Database re-seeded with standard benchmark companies!")
        st.rerun()


# --- Main Dashboard Header ---
st.markdown("""
<div class="main-header">
    <div style="display: flex; justify-content: space-between; align-items: center;">
        <div>
            <h1 style="margin:0; font-size: 1.85rem; font-weight: 800; letter-spacing: -0.5px;">Company Financial Health Analyzer</h1>
            <p style="margin: 4px 0 0 0; color: #94a3b8; font-size: 0.95rem;">
                Automated Altman Z-Score Diagnostics, Multi-Year Distress Risk Modeling & Plain-Language Improvement Engine
            </p>
        </div>
        <div style="text-align: right;">
            <span style="background: #3b82f6; color: white; padding: 6px 12px; border-radius: 6px; font-size: 0.8rem; font-weight: 600;">
                Z = 1.2A + 1.4B + 3.3C + 0.6D + 1.0E
            </span>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# --- Load Selected Company Data ---
company_info = next((c for c in all_companies if c["ticker"] == selected_ticker), None)
if not company_info:
    st.error("Company not found in cache.")
    st.stop()

z_scores_history = get_company_z_scores(selected_ticker)

if not z_scores_history:
    st.warning(f"No computed Z-score records found for {selected_ticker}.")
    st.stop()

# Multi-year historical scores
historical_scores = [z["score_data"] for z in z_scores_history]
for idx, h in enumerate(historical_scores):
    h["year"] = z_scores_history[idx]["year"]

# Ensure sorted by year
historical_scores = sorted(historical_scores, key=lambda x: x["year"])

# Recompute deltas
for i in range(len(historical_scores)):
    if i == 0:
        historical_scores[i]["yoy_change"] = 0.0
    else:
        historical_scores[i]["yoy_change"] = round(historical_scores[i]["z_score"] - historical_scores[i - 1]["z_score"], 2)

latest_score_data = historical_scores[-1]
latest_year = latest_score_data.get("year", 2024)
latest_z = latest_score_data["z_score"]
latest_zone = latest_score_data["zone"]
latest_ratios = latest_score_data["ratios"]

# Sector peers
sector_peers = get_sector_peers(company_info["sector"])
sector_benchmark = analyze_sector_benchmark(
    company_z=latest_z,
    company_ratios=latest_ratios,
    sector_name=company_info["sector"],
    sector_peers=sector_peers
)

# Diagnostic Recommendations
diagnostic_summary = generate_executive_summary_and_recommendations(
    company_name=company_info["name"],
    ticker=company_info["ticker"],
    latest_score_data=latest_score_data,
    historical_scores=historical_scores,
    sector_benchmark=sector_benchmark
)


# --- Top Overview Panel: Company Hero Card ---
col_hero1, col_hero2, col_hero3, col_hero4 = st.columns([3, 2, 2, 2])

with col_hero1:
    st.markdown(f"### {company_info['name']}")
    st.markdown(f"**Ticker:** `{company_info['ticker']}` | **Sector:** {company_info['sector']} | **Industry:** {company_info.get('industry', 'N/A')}")
    st.caption(f"Latest Financial Reporting Year: **{latest_year}**")

with col_hero2:
    if latest_zone == ZONE_SAFE:
        badge_html = f"""
        <div style="background-color:#ecfdf5; border: 2px solid #10b981; border-radius:12px; padding:14px; text-align:center;">
            <div style="color:#065f46; font-size:0.8rem; font-weight:700; text-transform:uppercase;">Financial Health Zone</div>
            <div style="color:#059669; font-size:1.45rem; font-weight:800; margin:2px 0;">SAFE ZONE</div>
            <div style="color:#047857; font-size:0.75rem;">Low Default Probability (Z &gt; 2.99)</div>
        </div>
        """
    elif latest_zone == ZONE_GREY:
        badge_html = f"""
        <div style="background-color:#fffbeb; border: 2px solid #f59e0b; border-radius:12px; padding:14px; text-align:center;">
            <div style="color:#92400e; font-size:0.8rem; font-weight:700; text-transform:uppercase;">Financial Health Zone</div>
            <div style="color:#d97706; font-size:1.45rem; font-weight:800; margin:2px 0;">GREY ZONE</div>
            <div style="color:#b45309; font-size:0.75rem;">Moderate Risk (1.81 ≤ Z ≤ 2.99)</div>
        </div>
        """
    else:
        badge_html = f"""
        <div style="background-color:#fef2f2; border: 2px solid #ef4444; border-radius:12px; padding:14px; text-align:center;">
            <div style="color:#991b1b; font-size:0.8rem; font-weight:700; text-transform:uppercase;">Financial Health Zone</div>
            <div style="color:#dc2626; font-size:1.45rem; font-weight:800; margin:2px 0;">DISTRESS ZONE</div>
            <div style="color:#b91c1c; font-size:0.75rem;">High Default Risk (Z &lt; 1.81)</div>
        </div>
        """
    st.markdown(badge_html, unsafe_allow_html=True)

with col_hero3:
    yoy_chg = latest_score_data.get("yoy_change", 0.0)
    st.metric(
        label="Altman Z-Score",
        value=f"{latest_z:.2f}",
        delta=f"{yoy_chg:+.2f} vs prior yr" if len(historical_scores) > 1 else None
    )

with col_hero4:
    gap_val = sector_benchmark.get("gap_to_avg", 0.0)
    sec_avg = sector_benchmark.get("sector_avg_z", 0.0)
    st.metric(
        label=f"{company_info['sector']} Avg",
        value=f"{sec_avg:.2f}",
        delta=f"{-gap_val:+.2f} vs sector"
    )

st.markdown("<br/>", unsafe_allow_html=True)


# --- Executive Summary & "What to Watch" Callout ---
with st.container():
    col_sum1, col_sum2 = st.columns([5, 4])
    
    with col_sum1:
        st.markdown("#### 📋 Executive Health Diagnostic")
        st.info(diagnostic_summary["summary_paragraph"])
        
        # Trend Alert Callout if active
        if diagnostic_summary.get("trend_alert"):
            alert = diagnostic_summary["trend_alert"]
            st.error(f"⚠️ **Consecutive Decline Alert:** {alert['alert_message']}")

    with col_sum2:
        st.markdown("#### 🎯 'What to Watch' — Priority Action Items")
        for item in diagnostic_summary["what_to_watch"]:
            st.markdown(f"- {item}")


st.markdown("---")


# --- Navigation Tabs for Deep Dive ---
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📊 Ratio Breakdown & Suggestions",
    "📈 Historical Trend & Alerts",
    "🏢 Sector Peer Benchmarks",
    "📑 Financial Statements",
    "📄 One-Page PDF Export",
    "🌐 All Tracked Companies Directory"
])


# ==========================================
# TAB 1: Ratio Breakdown + Suggestions
# ==========================================
with tab1:
    st.markdown("### Altman 5-Ratio Decomposition")
    st.caption("The Altman Z-score combines 5 fundamental balance sheet & income statement ratios with empirical weights.")

    col_chart, col_cards = st.columns([5, 4])

    with col_chart:
        fig_ratios = create_ratio_breakdown_chart(latest_ratios)
        st.plotly_chart(fig_ratios, use_container_width=True)

    with col_cards:
        st.markdown("#### Ratio Health & Diagnostic Cards")
        for k in ["A", "B", "C", "D", "E"]:
            r = latest_ratios[k]
            val = r["ratio"]
            contrib = r["contribution"]
            weight = r["weight"]
            
            if val >= r["healthy_threshold"]:
                status_badge = '<span style="color:#059669; font-weight:700;">● Healthy</span>'
            elif val > r["danger_threshold"]:
                status_badge = '<span style="color:#d97706; font-weight:700;">● Caution</span>'
            else:
                status_badge = '<span style="color:#dc2626; font-weight:700;">● Weak</span>'

            st.markdown(f"""
            <div class="ratio-card">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <div><b>Ratio {k}: {r['short_name']}</b> (x{weight})</div>
                    <div>{status_badge}</div>
                </div>
                <div style="display:flex; justify-content:space-between; margin-top:4px; font-size:0.85rem; color:#475569;">
                    <span>Raw Value: <b>{val:.3f}</b></span>
                    <span>Weighted Score: <b style="color:#2563eb;">+{contrib:.2f} pts</b></span>
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 💡 Rule-Based Operational Improvement Suggestions")
    st.caption("Tactical recommendations generated based on empirical threshold shortfalls and sector peer comparisons.")

    weaknesses = diagnostic_summary["top_weaknesses"]
    if not weaknesses:
        st.success("🎉 All 5 financial ratios exceed standard healthy thresholds! No critical liquidity, solvency, or operational distress flags identified.")
    else:
        for idx, w in enumerate(weaknesses, 1):
            with st.expander(f"Recommendation #{idx}: {w['title']} (Ratio {w['ratio_key']})", expanded=(idx == 1)):
                col_w1, col_w2 = st.columns([6, 3])
                with col_w1:
                    st.markdown(f"**Diagnostic Finding:** {w['short_text']}")
                    st.markdown(f"**Detailed Guidance:** {w['detailed_guidance']}")
                    st.markdown(f"**Recommended Action:** `{w['action_item']}`")
                with col_w2:
                    st.metric(
                        label=f"Current {w['ratio_name']}",
                        value=f"{w['value']:.3f}",
                        delta=f"Target: ≥ {w['healthy_threshold']:.2f}"
                    )
                    if w.get("sector_average"):
                        st.caption(f"Sector Average: **{w['sector_average']:.3f}**")


# ==========================================
# TAB 2: Historical Trend & Trend Alerts
# ==========================================
with tab2:
    st.markdown("### Multi-Year Altman Z-Score Trajectory")
    st.caption("Historical score progression with Safe (>2.99), Grey (1.81 - 2.99), and Distress (<1.81) zone bands.")

    # Historical trend chart
    fig_trend = create_historical_trend_chart(historical_scores, company_info["name"])
    st.plotly_chart(fig_trend, use_container_width=True)

    # Trend Alert Banner
    trend_alert = diagnostic_summary.get("trend_alert")
    if trend_alert:
        st.error(f"🚨 **Trend Alert Triggered:** {trend_alert['alert_message']}")
    else:
        st.success("✅ **Stable or Improving Trajectory:** No 2+ consecutive years of score deterioration detected.")

    st.markdown("---")
    col_hist_tab, col_hist_chart = st.columns([5, 5])
    
    with col_hist_tab:
        st.markdown("#### Annual Scoring Summary")
        hist_table_rows = []
        for h in historical_scores:
            hist_table_rows.append({
                "Year": h["year"],
                "Altman Z-Score": h["z_score"],
                "Zone": h["zone"],
                "YoY Change": f"{h.get('yoy_change', 0.0):+.2f}",
                "A (WC/TA)": h["ratios"]["A"]["ratio"],
                "B (RE/TA)": h["ratios"]["B"]["ratio"],
                "C (EBIT/TA)": h["ratios"]["C"]["ratio"],
                "D (Mkt/Liab)": h["ratios"]["D"]["ratio"],
                "E (Sales/TA)": h["ratios"]["E"]["ratio"]
            })
        st.dataframe(pd.DataFrame(hist_table_rows), use_container_width=True, hide_index=True)

    with col_hist_chart:
        fig_multi = create_multi_ratio_history_chart(historical_scores)
        st.plotly_chart(fig_multi, use_container_width=True)


# ==========================================
# TAB 3: Sector Benchmark & Peer Suggestions
# ==========================================
with tab3:
    st.markdown(f"### {company_info['sector']} Sector Peer Benchmarking")
    st.caption(f"Comparing {company_info['name']} ({company_info['ticker']}) against all {len(sector_peers)} tracked peers in {company_info['sector']}.")

    fig_bench = create_sector_benchmark_chart(
        company_ticker=company_info["ticker"],
        company_z=latest_z,
        sector_peers=sector_peers,
        sector_name=company_info["sector"]
    )
    st.plotly_chart(fig_bench, use_container_width=True)

    # Sector Insight Callout
    st.info(f"💡 **Sector Diagnostic Insight:** {sector_benchmark['suggestion']}")

    # Peer Leaderboard Table
    st.markdown("#### 🏆 Sector Peer Leaderboard")
    peer_table_data = []
    for rank, p in enumerate(sector_peers, 1):
        peer_table_data.append({
            "Rank": rank,
            "Ticker": p["ticker"],
            "Company Name": p["name"],
            "Latest Year": p["year"],
            "Altman Z-Score": p["latest_z_score"],
            "Risk Zone": p["zone"],
            "Ratio A": round(p["latest_ratios"]["A"], 3),
            "Ratio B": round(p["latest_ratios"]["B"], 3),
            "Ratio C": round(p["latest_ratios"]["C"], 3),
            "Ratio D": round(p["latest_ratios"]["D"], 3),
            "Ratio E": round(p["latest_ratios"]["E"], 3)
        })
    st.dataframe(pd.DataFrame(peer_table_data), use_container_width=True, hide_index=True)


# ==========================================
# TAB 4: Raw Financial Statements
# ==========================================
with tab4:
    st.markdown("### Annual Financial Statement Metrics")
    st.caption("Underlying Balance Sheet and Income Statement inputs stored in local database.")

    raw_financials = get_company_financials(company_info["ticker"])
    if raw_financials:
        raw_df = pd.DataFrame(raw_financials)
        cols_display = [
            "year", "total_assets", "current_assets", "current_liabilities",
            "retained_earnings", "ebit", "market_cap", "total_liabilities", "total_revenue"
        ]
        col_rename = {
            "year": "Fiscal Year",
            "total_assets": "Total Assets ($M)",
            "current_assets": "Current Assets ($M)",
            "current_liabilities": "Current Liab ($M)",
            "retained_earnings": "Retained Earnings ($M)",
            "ebit": "EBIT ($M)",
            "market_cap": "Market Cap ($M)",
            "total_liabilities": "Total Liab ($M)",
            "total_revenue": "Total Revenue ($M)"
        }
        df_show = raw_df[[c for c in cols_display if c in raw_df.columns]].rename(columns=col_rename)
        st.dataframe(df_show, use_container_width=True, hide_index=True)

        # Download Company CSV
        csv_data = df_show.to_csv(index=False).encode('utf-8')
        st.download_button(
            label=f"📥 Download {company_info['ticker']} Financials CSV",
            data=csv_data,
            file_name=f"{company_info['ticker']}_financials.csv",
            mime="text/csv"
        )


# ==========================================
# TAB 5: One-Page PDF Export
# ==========================================
with tab5:
    st.markdown("### 📄 Export Executive PDF Summary Report")
    st.caption("Generate a 1-page financial health report containing the score badge, ratio breakdown, historical trajectory, sector comparison, and prioritized action items.")

    col_pdf1, col_pdf2 = st.columns([5, 3])

    with col_pdf1:
        st.markdown("""
        **The generated PDF report includes:**
        - 🏢 Company Identity & Reporting Metadata
        - 🎯 Large Altman Z-Score & Color-Coded Risk Badge (Safe / Grey / Distress)
        - 📋 Executive Diagnostic Narrative
        - 📊 5-Ratio Component Breakdown Table (A to E) with Weights & Benchmark Status
        - 📈 Multi-Year Historical Trajectory Table
        - 🏢 Sector Peer Benchmark & Gap Analysis
        - 🎯 Prioritized 'What to Watch' Action Plan
        """)

        try:
            pdf_bytes = generate_company_pdf_report(
                company_name=company_info["name"],
                ticker=company_info["ticker"],
                sector=company_info["sector"],
                industry=company_info.get("industry", "Diversified"),
                latest_score_data=latest_score_data,
                historical_scores=historical_scores,
                sector_benchmark=sector_benchmark,
                diagnostic_summary=diagnostic_summary
            )

            st.download_button(
                label=f"📥 Download 1-Page PDF Report ({company_info['ticker']})",
                data=pdf_bytes,
                file_name=f"{company_info['ticker']}_Financial_Health_Report.pdf",
                mime="application/pdf",
                type="primary"
            )
        except Exception as e:
            st.error(f"Error generating PDF: {str(e)}")

    with col_pdf2:
        st.markdown("""
        <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:8px; padding:16px;">
            <div style="font-weight:700; color:#1e293b; margin-bottom:8px;">Report Specifications</div>
            <div style="font-size:0.85rem; color:#475569;">• Format: Standard Letter (1-Page)</div>
            <div style="font-size:0.85rem; color:#475569;">• Engine: ReportLab 4.x</div>
            <div style="font-size:0.85rem; color:#475569;">• Ready for C-Suite / Credit Committee presentation</div>
        </div>
        """, unsafe_allow_html=True)


# ==========================================
# TAB 6: All Tracked Companies Directory
# ==========================================
with tab6:
    st.markdown("### 🌐 Tracked Companies Directory & Risk Overview")
    st.caption("Complete database of tracked public companies with latest computed Altman Z-Scores and risk zones.")

    summary_df = load_company_summary_df()
    
    if not summary_df.empty:
        # KPI metrics
        total_tracked = len(summary_df)
        safe_count = len(summary_df[summary_df["Risk Zone"] == "Safe Zone"])
        grey_count = len(summary_df[summary_df["Risk Zone"] == "Grey Zone"])
        distress_count = len(summary_df[summary_df["Risk Zone"] == "Distress Zone"])

        col_kpi1, col_kpi2, col_kpi3, col_kpi4 = st.columns(4)
        col_kpi1.metric("Total Tracked Companies", f"{total_tracked}")
        col_kpi2.metric("🟢 Safe Zone", f"{safe_count} ({safe_count/total_tracked*100:.0f}%)")
        col_kpi3.metric("🟡 Grey Zone", f"{grey_count} ({grey_count/total_tracked*100:.0f}%)")
        col_kpi4.metric("🔴 Distress Zone", f"{distress_count} ({distress_count/total_tracked*100:.0f}%)")

        st.markdown("<br/>", unsafe_allow_html=True)

        # Sector distribution chart
        col_dir_chart, col_dir_filter = st.columns([6, 4])
        with col_dir_chart:
            fig_pie = px.pie(
                summary_df,
                names="Risk Zone",
                title="<b>Portfolio Risk Distribution</b>",
                color="Risk Zone",
                color_discrete_map={
                    "Safe Zone": "#10b981",
                    "Grey Zone": "#f59e0b",
                    "Distress Zone": "#ef4444"
                },
                hole=0.45
            )
            fig_pie.update_layout(margin=dict(l=20, r=20, t=40, b=20), height=280)
            st.plotly_chart(fig_pie, use_container_width=True)

        with col_dir_filter:
            st.markdown("#### Sector Breakdown")
            sector_counts = summary_df.groupby(["Sector", "Risk Zone"]).size().unstack(fill_value=0)
            st.dataframe(sector_counts, use_container_width=True)

        st.markdown("#### All Tracked Companies Table")
        st.dataframe(
            summary_df,
            use_container_width=True,
            hide_index=True
        )

        # Full CSV download
        all_csv = summary_df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Export Full Company Health Dataset (CSV)",
            data=all_csv,
            file_name="company_financial_health_all.csv",
            mime="text/csv"
        )
