"""
Interactive Plotly Visualizations for Company Financial Health Analyzer
"""

from typing import List, Dict, Any, Optional
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np


def create_historical_trend_chart(
    historical_scores: List[Dict[str, Any]],
    company_name: str
) -> go.Figure:
    """
    Creates an interactive line chart of Altman Z-score trajectory over 3-5 years
    with shaded background bands for Safe, Grey, and Distress zones.
    """
    df = pd.DataFrame(historical_scores)
    df = df.sort_values("year")

    years = df["year"].tolist()
    scores = df["z_score"].tolist()
    zones = df["zone"].tolist()

    min_val = min(scores) if scores else 0
    max_val = max(scores) if scores else 5.0
    y_min = min(0.0, min_val - 0.8)
    y_max = max(5.0, max_val + 1.0)

    fig = go.Figure()

    # Distress Zone Band (y_min to 1.81)
    fig.add_shape(
        type="rect",
        xref="paper", yref="y",
        x0=0, x1=1,
        y0=y_min, y1=1.81,
        fillcolor="rgba(239, 68, 68, 0.12)",
        line=dict(width=0),
        layer="below"
    )

    # Grey Zone Band (1.81 to 2.99)
    fig.add_shape(
        type="rect",
        xref="paper", yref="y",
        x0=0, x1=1,
        y0=1.81, y1=2.99,
        fillcolor="rgba(245, 158, 11, 0.12)",
        line=dict(width=0),
        layer="below"
    )

    # Safe Zone Band (2.99 to y_max)
    fig.add_shape(
        type="rect",
        xref="paper", yref="y",
        x0=0, x1=1,
        y0=2.99, y1=y_max,
        fillcolor="rgba(16, 185, 129, 0.12)",
        line=dict(width=0),
        layer="below"
    )

    # Threshold horizontal lines
    fig.add_trace(go.Scatter(
        x=[years[0], years[-1]],
        y=[2.99, 2.99],
        mode="lines",
        line=dict(color="#10b981", width=1.5, dash="dash"),
        name="Safe Boundary (2.99)",
        hoverinfo="skip"
    ))

    fig.add_trace(go.Scatter(
        x=[years[0], years[-1]],
        y=[1.81, 1.81],
        mode="lines",
        line=dict(color="#ef4444", width=1.5, dash="dash"),
        name="Distress Boundary (1.81)",
        hoverinfo="skip"
    ))

    # Point marker colors based on zone
    point_colors = []
    for z in zones:
        if z == "Safe Zone":
            point_colors.append("#10b981")
        elif z == "Grey Zone":
            point_colors.append("#f59e0b")
        else:
            point_colors.append("#ef4444")

    # Main Z-Score Trajectory Line
    fig.add_trace(go.Scatter(
        x=years,
        y=scores,
        mode="lines+markers+text",
        name="Altman Z-Score",
        text=[f"{s:.2f}" for s in scores],
        textposition="top center",
        textfont=dict(size=12, color="#1e293b", family="Arial Black"),
        line=dict(color="#2563eb", width=3.5),
        marker=dict(
            size=12,
            color=point_colors,
            line=dict(color="#ffffff", width=2)
        ),
        hovertemplate="<b>Year: %{x}</b><br>Altman Z-Score: <b>%{y:.2f}</b><br>Zone: %{customdata[0]}<extra></extra>",
        customdata=[[z] for z in zones]
    ))

    # Zone annotations on right axis
    fig.add_annotation(
        xref="paper", yref="y",
        x=1.01, y=(2.99 + y_max) / 2,
        text="<b>SAFE ZONE</b>",
        showarrow=False,
        font=dict(color="#059669", size=10),
        xanchor="left"
    )
    fig.add_annotation(
        xref="paper", yref="y",
        x=1.01, y=2.40,
        text="<b>GREY ZONE</b>",
        showarrow=False,
        font=dict(color="#d97706", size=10),
        xanchor="left"
    )
    fig.add_annotation(
        xref="paper", yref="y",
        x=1.01, y=(1.81 + y_min) / 2,
        text="<b>DISTRESS</b>",
        showarrow=False,
        font=dict(color="#dc2626", size=10),
        xanchor="left"
    )

    fig.update_layout(
        title=dict(
            text=f"<b>Historical Altman Z-Score Trajectory: {company_name}</b>",
            font=dict(size=16, color="#0f172a")
        ),
        xaxis=dict(
            title="Fiscal Reporting Year",
            tickmode="array",
            tickvals=years,
            tickformat="d",
            gridcolor="#f1f5f9",
            zeroline=False
        ),
        yaxis=dict(
            title="Altman Z-Score",
            range=[y_min, y_max],
            gridcolor="#f1f5f9",
            zeroline=True,
            zerolinecolor="#e2e8f0"
        ),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        margin=dict(l=50, r=90, t=50, b=50),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified"
    )

    return fig


def create_ratio_breakdown_chart(ratios: Dict[str, Dict[str, Any]]) -> go.Figure:
    """
    Creates a horizontal bar chart showing each ratio's weighted contribution to the Altman Z-score.
    """
    labels = []
    contributions = []
    raw_ratios = []
    colors = []

    order = ["E", "D", "C", "B", "A"]  # Bottom to top for horizontal bar

    for k in order:
        r = ratios[k]
        labels.append(f"<b>Ratio {k}</b>: {r['short_name']} (x{r['weight']})")
        contributions.append(r["contribution"])
        raw_ratios.append(r["ratio"])

        # Health color
        if r["ratio"] >= r["healthy_threshold"]:
            colors.append("#10b981")  # Green
        elif r["ratio"] > r["danger_threshold"]:
            colors.append("#f59e0b")  # Yellow
        else:
            colors.append("#ef4444")  # Red

    fig = go.Figure()

    fig.add_trace(go.Bar(
        y=labels,
        x=contributions,
        orientation="h",
        marker=dict(
            color=colors,
            line=dict(color="#ffffff", width=1.5)
        ),
        text=[f"+{c:.2f} pts (raw: {rw:.2f})" if c >= 0 else f"{c:.2f} pts (raw: {rw:.2f})" for c, rw in zip(contributions, raw_ratios)],
        textposition="auto",
        textfont=dict(size=11, family="Arial", color="#ffffff"),
        hovertemplate="<b>%{y}</b><br>Weighted Contribution: <b>%{x:.2f}</b><extra></extra>"
    ))

    fig.update_layout(
        title=dict(
            text="<b>Weighted Contribution of 5 Ratios to Total Z-Score</b>",
            font=dict(size=15, color="#0f172a")
        ),
        xaxis=dict(
            title="Weighted Points Contributed to Z-Score",
            gridcolor="#f1f5f9",
            zeroline=True,
            zerolinecolor="#cbd5e1"
        ),
        yaxis=dict(
            gridcolor="#ffffff"
        ),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        margin=dict(l=10, r=30, t=50, b=40),
        height=320
    )

    return fig


def create_sector_benchmark_chart(
    company_ticker: str,
    company_z: float,
    sector_peers: List[Dict[str, Any]],
    sector_name: str
) -> go.Figure:
    """
    Creates a comparison bar chart of the selected company vs sector average, median, and peers.
    """
    if not sector_peers:
        fig = go.Figure()
        fig.add_trace(go.Bar(x=[company_ticker], y=[company_z], marker_color="#2563eb"))
        return fig

    peer_df = pd.DataFrame(sector_peers).sort_values("latest_z_score", ascending=True)
    
    tickers = []
    scores = []
    colors = []
    hover_texts = []

    for _, row in peer_df.iterrows():
        t = row["ticker"]
        s = row["latest_z_score"]
        tickers.append(t)
        scores.append(s)
        
        if t == company_ticker:
            colors.append("#2563eb")  # Highlight selected company in Blue
            hover_texts.append(f"<b>{row['name']} ({t}) [SELECTED]</b><br>Z-Score: {s:.2f}<br>Zone: {row['zone']}")
        elif row["zone"] == "Safe Zone":
            colors.append("#86efac")  # Soft green
            hover_texts.append(f"<b>{row['name']} ({t})</b><br>Z-Score: {s:.2f}<br>Zone: {row['zone']}")
        elif row["zone"] == "Grey Zone":
            colors.append("#fde047")  # Soft yellow
            hover_texts.append(f"<b>{row['name']} ({t})</b><br>Z-Score: {s:.2f}<br>Zone: {row['zone']}")
        else:
            colors.append("#fca5a5")  # Soft red
            hover_texts.append(f"<b>{row['name']} ({t})</b><br>Z-Score: {s:.2f}<br>Zone: {row['zone']}")

    avg_z = np.mean(scores)
    median_z = np.median(scores)

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=tickers,
        y=scores,
        marker=dict(
            color=colors,
            line=dict(color="#0f172a", width=[2.5 if t == company_ticker else 0.5 for t in tickers])
        ),
        text=[f"{s:.2f}" for s in scores],
        textposition="outside",
        hovertext=hover_texts,
        hoverinfo="text",
        name="Peers"
    ))

    # Sector Average line
    fig.add_hline(
        y=avg_z,
        line_dash="dash",
        line_color="#475569",
        line_width=2,
        annotation_text=f"Sector Avg ({avg_z:.2f})",
        annotation_position="top left",
        annotation_font=dict(size=11, color="#334155")
    )

    # Safe Zone line
    fig.add_hline(
        y=2.99,
        line_dash="dot",
        line_color="#10b981",
        line_width=1.5,
        annotation_text="Safe Boundary (2.99)",
        annotation_position="bottom right",
        annotation_font=dict(size=10, color="#059669")
    )

    fig.update_layout(
        title=dict(
            text=f"<b>Sector Peer Benchmark: {sector_name} ({len(sector_peers)} Companies)</b>",
            font=dict(size=15, color="#0f172a")
        ),
        xaxis=dict(
            title="Peer Company Ticker",
            gridcolor="#f1f5f9"
        ),
        yaxis=dict(
            title="Altman Z-Score",
            gridcolor="#f1f5f9",
            zeroline=True
        ),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        margin=dict(l=40, r=40, t=50, b=40),
        height=350,
        showlegend=False
    )

    return fig


def create_multi_ratio_history_chart(historical_scores: List[Dict[str, Any]]) -> go.Figure:
    """
    Line chart showing the 5 individual ratio trends over time.
    """
    df = pd.DataFrame(historical_scores).sort_values("year")
    years = df["year"].tolist()

    fig = go.Figure()

    color_map = {
        "A": "#06b6d4",  # Cyan
        "B": "#8b5cf6",  # Purple
        "C": "#f59e0b",  # Amber
        "D": "#ec4899",  # Pink
        "E": "#10b981"   # Emerald
    }

    for k in ["A", "B", "C", "D", "E"]:
        values = [rec["ratios"][k]["ratio"] for rec in historical_scores]
        name = historical_scores[0]["ratios"][k]["short_name"]
        
        fig.add_trace(go.Scatter(
            x=years,
            y=values,
            mode="lines+markers",
            name=f"Ratio {k}: {name}",
            line=dict(color=color_map[k], width=2),
            marker=dict(size=7),
            hovertemplate=f"<b>Ratio {k} ({name})</b><br>Year: %{{x}}<br>Value: %{{y:.3f}}<extra></extra>"
        ))

    fig.update_layout(
        title=dict(
            text="<b>Individual Financial Ratios Progression (A - E)</b>",
            font=dict(size=15, color="#0f172a")
        ),
        xaxis=dict(
            title="Reporting Year",
            tickmode="array",
            tickvals=years,
            tickformat="d",
            gridcolor="#f1f5f9"
        ),
        yaxis=dict(
            title="Raw Ratio Value",
            gridcolor="#f1f5f9"
        ),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        margin=dict(l=40, r=30, t=50, b=40),
        height=320,
        legend=dict(orientation="h", yanchor="bottom", y=-0.35, xanchor="center", x=0.5)
    )

    return fig
