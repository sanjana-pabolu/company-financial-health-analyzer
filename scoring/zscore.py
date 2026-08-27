"""
Altman Z-Score Calculation Engine
Computes the Altman Z-Score and individual ratio components for public companies.
Formula: Z = 1.2A + 1.4B + 3.3C + 0.6D + 1.0E
"""

from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd

ZONE_SAFE = "Safe Zone"
ZONE_GREY = "Grey Zone"
ZONE_DISTRESS = "Distress Zone"

ZONE_COLORS = {
    ZONE_SAFE: "#10b981",       # Emerald Green
    ZONE_GREY: "#f59e0b",       # Amber / Yellow
    ZONE_DISTRESS: "#ef4444"    # Red
}

ZONE_BG_COLORS = {
    ZONE_SAFE: "rgba(16, 185, 129, 0.15)",
    ZONE_GREY: "rgba(245, 158, 11, 0.15)",
    ZONE_DISTRESS: "rgba(239, 68, 68, 0.15)"
}

RATIO_CONFIG = {
    "A": {
        "name": "Working Capital / Total Assets",
        "short_name": "Working Capital",
        "symbol": "A",
        "weight": 1.2,
        "description": "Measures net liquid assets relative to total firm size. Reflects short-term liquidity.",
        "healthy_threshold": 0.15,
        "danger_threshold": 0.00
    },
    "B": {
        "name": "Retained Earnings / Total Assets",
        "short_name": "Retained Earnings",
        "symbol": "B",
        "weight": 1.4,
        "description": "Measures cumulative profitability over time relative to total assets. Reflects earning power & age.",
        "healthy_threshold": 0.20,
        "danger_threshold": 0.05
    },
    "C": {
        "name": "EBIT / Total Assets",
        "short_name": "Operating Efficiency (EBIT)",
        "symbol": "C",
        "weight": 3.3,
        "description": "Measures operating asset productivity before tax and leverage distortion. Most heavily weighted.",
        "healthy_threshold": 0.10,
        "danger_threshold": 0.02
    },
    "D": {
        "name": "Market Value of Equity / Total Liabilities",
        "short_name": "Market Leverage Solvency",
        "symbol": "D",
        "weight": 0.6,
        "description": "Measures how much enterprise value can decline before liabilities exceed assets.",
        "healthy_threshold": 1.20,
        "danger_threshold": 0.50
    },
    "E": {
        "name": "Sales / Total Assets",
        "short_name": "Asset Turnover (Sales)",
        "symbol": "E",
        "weight": 1.0,
        "description": "Measures sales-generating capacity of firm assets. Asset utilization efficiency.",
        "healthy_threshold": 0.90,
        "danger_threshold": 0.40
    }
}


def classify_zone(z_score: float) -> Tuple[str, str, str]:
    """
    Classifies a Z-score into Safe, Grey, or Distress zone.
    Returns (zone_name, hex_color, description).
    """
    if z_score > 2.99:
        return ZONE_SAFE, ZONE_COLORS[ZONE_SAFE], "Company is in financially sound territory with low default risk."
    elif z_score >= 1.81:
        return ZONE_GREY, ZONE_COLORS[ZONE_GREY], "Company is in caution territory with moderate default risk."
    else:
        return ZONE_DISTRESS, ZONE_COLORS[ZONE_DISTRESS], "Company is in distress territory with elevated bankruptcy risk."


def compute_z_score_components(
    total_assets: float,
    current_assets: float,
    current_liabilities: float,
    retained_earnings: float,
    ebit: float,
    market_cap: float,
    total_liabilities: float,
    total_revenue: float
) -> Dict[str, Any]:
    """
    Computes Altman Z-score components from raw financial data.
    Safeguards against zero/negative denominators.
    """
    if total_assets <= 0:
        raise ValueError("Total Assets must be strictly greater than 0")

    working_capital = current_assets - current_liabilities
    
    # Protect against zero total liabilities for ratio D
    safe_total_liab = total_liabilities if total_liabilities > 0 else 1.0

    ratio_a = working_capital / total_assets
    ratio_b = retained_earnings / total_assets
    ratio_c = ebit / total_assets
    ratio_d = market_cap / safe_total_liab
    ratio_e = total_revenue / total_assets

    contrib_a = 1.2 * ratio_a
    contrib_b = 1.4 * ratio_b
    contrib_c = 3.3 * ratio_c
    contrib_d = 0.6 * ratio_d
    contrib_e = 1.0 * ratio_e

    z_score = contrib_a + contrib_b + contrib_c + contrib_d + contrib_e
    zone, color, zone_desc = classify_zone(z_score)

    return {
        "z_score": round(float(z_score), 2),
        "zone": zone,
        "zone_color": color,
        "zone_description": zone_desc,
        "raw_inputs": {
            "total_assets": total_assets,
            "current_assets": current_assets,
            "current_liabilities": current_liabilities,
            "working_capital": working_capital,
            "retained_earnings": retained_earnings,
            "ebit": ebit,
            "market_cap": market_cap,
            "total_liabilities": total_liabilities,
            "total_revenue": total_revenue
        },
        "ratios": {
            "A": {
                "ratio": round(float(ratio_a), 4),
                "weight": 1.2,
                "contribution": round(float(contrib_a), 2),
                "name": RATIO_CONFIG["A"]["name"],
                "short_name": RATIO_CONFIG["A"]["short_name"],
                "healthy_threshold": RATIO_CONFIG["A"]["healthy_threshold"],
                "danger_threshold": RATIO_CONFIG["A"]["danger_threshold"],
                "description": RATIO_CONFIG["A"]["description"]
            },
            "B": {
                "ratio": round(float(ratio_b), 4),
                "weight": 1.4,
                "contribution": round(float(contrib_b), 2),
                "name": RATIO_CONFIG["B"]["name"],
                "short_name": RATIO_CONFIG["B"]["short_name"],
                "healthy_threshold": RATIO_CONFIG["B"]["healthy_threshold"],
                "danger_threshold": RATIO_CONFIG["B"]["danger_threshold"],
                "description": RATIO_CONFIG["B"]["description"]
            },
            "C": {
                "ratio": round(float(ratio_c), 4),
                "weight": 3.3,
                "contribution": round(float(contrib_c), 2),
                "name": RATIO_CONFIG["C"]["name"],
                "short_name": RATIO_CONFIG["C"]["short_name"],
                "healthy_threshold": RATIO_CONFIG["C"]["healthy_threshold"],
                "danger_threshold": RATIO_CONFIG["C"]["danger_threshold"],
                "description": RATIO_CONFIG["C"]["description"]
            },
            "D": {
                "ratio": round(float(ratio_d), 4),
                "weight": 0.6,
                "contribution": round(float(contrib_d), 2),
                "name": RATIO_CONFIG["D"]["name"],
                "short_name": RATIO_CONFIG["D"]["short_name"],
                "healthy_threshold": RATIO_CONFIG["D"]["healthy_threshold"],
                "danger_threshold": RATIO_CONFIG["D"]["danger_threshold"],
                "description": RATIO_CONFIG["D"]["description"]
            },
            "E": {
                "ratio": round(float(ratio_e), 4),
                "weight": 1.0,
                "contribution": round(float(contrib_e), 2),
                "name": RATIO_CONFIG["E"]["name"],
                "short_name": RATIO_CONFIG["E"]["short_name"],
                "healthy_threshold": RATIO_CONFIG["E"]["healthy_threshold"],
                "danger_threshold": RATIO_CONFIG["E"]["danger_threshold"],
                "description": RATIO_CONFIG["E"]["description"]
            }
        }
    }


def compute_multi_year_scores(financial_history: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Computes Z-scores for a time-series of annual financial records.
    financial_history must be sorted by year ascending.
    """
    results = []
    for rec in sorted(financial_history, key=lambda x: x["year"]):
        score_data = compute_z_score_components(
            total_assets=rec["total_assets"],
            current_assets=rec["current_assets"],
            current_liabilities=rec["current_liabilities"],
            retained_earnings=rec["retained_earnings"],
            ebit=rec["ebit"],
            market_cap=rec["market_cap"],
            total_liabilities=rec["total_liabilities"],
            total_revenue=rec["total_revenue"]
        )
        score_data["year"] = rec["year"]
        results.append(score_data)

    # Compute year-over-year deltas
    for i in range(len(results)):
        if i == 0:
            results[i]["yoy_change"] = 0.0
            results[i]["yoy_pct_change"] = 0.0
        else:
            prev_z = results[i - 1]["z_score"]
            curr_z = results[i]["z_score"]
            results[i]["yoy_change"] = round(curr_z - prev_z, 2)
            results[i]["yoy_pct_change"] = round(((curr_z - prev_z) / abs(prev_z)) * 100, 1) if prev_z != 0 else 0.0

    return results
