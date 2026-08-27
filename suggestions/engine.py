"""
Rule-Based Suggestion and Diagnostic Engine
Evaluates Altman Z-Score ratios against healthy thresholds, historical trends,
and sector peer benchmarks to generate actionable, plain-language guidance.
"""

from typing import Dict, Any, List, Optional
import numpy as np
from scoring.zscore import RATIO_CONFIG

SUGGESTION_TEMPLATES = {
    "A": {
        "title": "Short-Term Liquidity Concern",
        "short_text": "Low working capital relative to assets -- consider improving short-term liquidity.",
        "detailed_guidance": "Working capital (current assets minus current liabilities) is low relative to total asset base. Action items: renegotiate vendor terms, accelerate receivable collections, or convert non-core inventory into cash buffer.",
        "action_item": "Optimize working capital cycle and boost cash buffers to withstand operational shocks."
    },
    "B": {
        "title": "Cumulative Profitability & Reinvestment Deficit",
        "short_text": "Low retained earnings relative to assets -- reflects limited reinvested profit history.",
        "detailed_guidance": "Retained earnings indicate cumulative net earnings reinvested in the business over time. A low ratio points to recent startup stage, persistent historical losses, or excessive dividend payouts relative to profits.",
        "action_item": "Prioritize internal capital retention and review capital allocation / dividend distribution policies."
    },
    "C": {
        "title": "Operating Efficiency & EBIT Compression",
        "short_text": "Low EBIT relative to assets -- signals weak operating efficiency.",
        "detailed_guidance": "Operating asset productivity (EBIT / Total Assets) is compressed. Because Altman Z weights EBIT highest (3.3x multiplier), this has the greatest drag on financial health.",
        "action_item": "Conduct an operational cost audit, streamline SG&A overhead, and focus on high-margin product lines."
    },
    "D": {
        "title": "High Leverage & Solvency Vulnerability",
        "short_text": "Low equity value relative to liabilities -- highlights high leverage risk.",
        "detailed_guidance": "Market valuation of equity is insufficient relative to the total obligations on the balance sheet. Elevated leverage exposes the company to refinancing risks and market volatility.",
        "action_item": "Restructure debt maturities, explore equity financing options, and deleverage obligations."
    },
    "E": {
        "title": "Asset Turnover & Revenue Generation Gap",
        "short_text": "Low sales relative to assets -- indicates weak asset utilization.",
        "detailed_guidance": "Asset turnover is trailing standard efficiency levels. The asset base is underutilized relative to the revenue it generates.",
        "action_item": "Divest or rationalize underperforming assets, improve capacity utilization, and expand sales channels."
    }
}


def analyze_ratio_weaknesses(
    ratios: Dict[str, Dict[str, Any]],
    sector_averages: Optional[Dict[str, float]] = None
) -> List[Dict[str, Any]]:
    """
    Evaluates the 5 ratios and ranks weaknesses by relative shortfall below threshold / sector average.
    Returns ranked list of flagged ratio suggestions.
    """
    flagged = []

    for key, data in ratios.items():
        val = data.get("ratio", 0.0)
        healthy = data.get("healthy_threshold", RATIO_CONFIG.get(key, {}).get("healthy_threshold", 0.15))
        danger = data.get("danger_threshold", RATIO_CONFIG.get(key, {}).get("danger_threshold", 0.0))
        weight = data.get("weight", RATIO_CONFIG.get(key, {}).get("weight", 1.0))
        short_name = data.get("short_name", RATIO_CONFIG.get(key, {}).get("short_name", key))
        
        # Calculate shortfall relative to healthy threshold
        threshold_shortfall = max(0.0, (healthy - val) / (healthy + 1e-6))
        
        # Calculate shortfall relative to sector benchmark if available
        sector_shortfall = 0.0
        if sector_averages and key in sector_averages:
            sec_val = sector_averages[key]
            if val < sec_val:
                sector_shortfall = (sec_val - val) / (abs(sec_val) + 1e-6)

        # Composite severity score weighted by Altman component weight
        severity = (0.6 * threshold_shortfall + 0.4 * sector_shortfall) * weight

        is_critical = val <= danger
        is_warning = val < healthy or (sector_averages and sector_shortfall > 0.15)

        if is_critical or is_warning:
            template = SUGGESTION_TEMPLATES[key]
            flagged.append({
                "ratio_key": key,
                "ratio_name": short_name,
                "value": val,
                "healthy_threshold": healthy,
                "sector_average": sector_averages.get(key) if sector_averages else None,
                "severity_score": round(severity, 3),
                "is_critical": is_critical,
                "title": template["title"],
                "short_text": template["short_text"],
                "detailed_guidance": template["detailed_guidance"],
                "action_item": template["action_item"]
            })

    # Sort descending by severity score
    flagged.sort(key=lambda x: x["severity_score"], reverse=True)
    return flagged


def detect_trend_alerts(historical_scores: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    Checks for 2+ consecutive years of Z-score decline and identifies key deterioration drivers.
    """
    if len(historical_scores) < 3:
        return None

    # sorted ascending by year
    recent = sorted(historical_scores, key=lambda x: x["year"])
    
    declines = 0
    decline_years = []
    
    for i in range(len(recent) - 1, 0, -1):
        if recent[i]["z_score"] < recent[i - 1]["z_score"]:
            declines += 1
            decline_years.append(recent[i]["year"])
        else:
            break

    if declines >= 2:
        latest = recent[-1]
        oldest_in_trend = recent[-1 - declines]
        total_drop = round(oldest_in_trend["z_score"] - latest["z_score"], 2)

        # Identify which ratio experienced the largest weighted drop
        ratio_drops = {}
        for r_key in ["A", "B", "C", "D", "E"]:
            latest_contrib = latest.get("ratios", {}).get(r_key, {}).get("contribution", 0.0)
            oldest_contrib = oldest_in_trend.get("ratios", {}).get(r_key, {}).get("contribution", 0.0)
            ratio_drops[r_key] = round(oldest_contrib - latest_contrib, 2)

        primary_driver_key = max(ratio_drops, key=ratio_drops.get)
        primary_driver_name = latest.get("ratios", {}).get(primary_driver_key, {}).get(
            "short_name", RATIO_CONFIG.get(primary_driver_key, {}).get("short_name", f"Ratio {primary_driver_key}")
        )

        return {
            "declines_count": declines,
            "years_span": f"{oldest_in_trend['year']} - {latest['year']}",
            "total_drop": total_drop,
            "primary_driver_key": primary_driver_key,
            "primary_driver_name": primary_driver_name,
            "alert_message": (
                f"Score has declined for {declines} consecutive years (dropped by {total_drop} points from "
                f"{oldest_in_trend['year']} to {latest['year']}). "
                f"The primary driver of the decline is {primary_driver_name} (Ratio {primary_driver_key}) -- "
                f"recommend reviewing operational margins and balance sheet liabilities."
            )
        }

    return None


def analyze_sector_benchmark(
    company_z: float,
    company_ratios: Dict[str, Dict[str, Any]],
    sector_name: str,
    sector_peers: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Compares company against sector peers, identifies the top-performing peer,
    and highlights the ratios driving any performance gap.
    """
    if not sector_peers:
        return {
            "sector_name": sector_name,
            "sector_avg_z": company_z,
            "sector_median_z": company_z,
            "gap_to_avg": 0.0,
            "is_below_avg": False,
            "top_peer": None,
            "gap_drivers": [],
            "suggestion": "No peer group data available for this sector."
        }

    peer_z_scores = [p["latest_z_score"] for p in sector_peers]
    sector_avg_z = round(float(np.mean(peer_z_scores)), 2)
    sector_median_z = round(float(np.median(peer_z_scores)), 2)
    top_peer = max(sector_peers, key=lambda x: x["latest_z_score"])

    gap = round(sector_avg_z - company_z, 2)
    is_below = company_z < sector_avg_z

    # Identify ratios that are lagging behind sector average
    gap_drivers = []
    for r_key in ["A", "B", "C", "D", "E"]:
        comp_val = company_ratios.get(r_key, {}).get("ratio", 0.0)
        peer_vals = [p["latest_ratios"][r_key] for p in sector_peers if "latest_ratios" in p and r_key in p["latest_ratios"]]
        if peer_vals:
            peer_avg_val = np.mean(peer_vals)
            if comp_val < peer_avg_val:
                gap_drivers.append({
                    "key": r_key,
                    "name": company_ratios.get(r_key, {}).get("short_name", RATIO_CONFIG.get(r_key, {}).get("short_name", r_key)),
                    "company_val": comp_val,
                    "peer_avg_val": round(float(peer_avg_val), 4),
                    "shortfall": round(float(peer_avg_val - comp_val), 4)
                })

    gap_drivers.sort(key=lambda x: x["shortfall"], reverse=True)

    if is_below and gap_drivers:
        driver_names = ", ".join([f"{d['name']} (Ratio {d['key']})" for d in gap_drivers[:2]])
        suggestion = (
            f"Z-score is {gap} points below the {sector_name} sector average of {sector_avg_z}. "
            f"The primary gap is driven by lower {driver_names}. "
            f"Top sector peer {top_peer['name']} ({top_peer['ticker']}) maintains a Z-score of {top_peer['latest_z_score']}."
        )
    elif is_below:
        suggestion = f"Z-score is {gap} points below the {sector_name} sector average ({sector_avg_z}). Top peer is {top_peer['name']} (Z = {top_peer['latest_z_score']})."
    else:
        suggestion = f"Outperforming {sector_name} sector average ({sector_avg_z}) by {round(company_z - sector_avg_z, 2)} points. Top sector peer is {top_peer['name']} (Z = {top_peer['latest_z_score']})."

    return {
        "sector_name": sector_name,
        "sector_avg_z": sector_avg_z,
        "sector_median_z": sector_median_z,
        "gap_to_avg": gap,
        "is_below_avg": is_below,
        "top_peer": top_peer,
        "gap_drivers": gap_drivers,
        "suggestion": suggestion
    }


def generate_executive_summary_and_recommendations(
    company_name: str,
    ticker: str,
    latest_score_data: Dict[str, Any],
    historical_scores: List[Dict[str, Any]],
    sector_benchmark: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Synthesizes overall plain-language diagnostic narrative and 'What to Watch' priorities.
    """
    z = latest_score_data["z_score"]
    zone = latest_score_data["zone"]
    ratios = latest_score_data["ratios"]

    # Rank ratio weaknesses
    weaknesses = analyze_ratio_weaknesses(ratios)
    trend_alert = detect_trend_alerts(historical_scores)

    # Narrative generation
    strongest_ratio_key = max(ratios, key=lambda k: ratios[k].get("contribution", 0.0))
    strongest_ratio_name = ratios[strongest_ratio_key].get("short_name", RATIO_CONFIG[strongest_ratio_key]["short_name"])

    if zone == "Safe Zone":
        intro = f"{company_name} ({ticker}) demonstrates strong balance sheet resilience with an Altman Z-score of **{z}**, placing it comfortably in the **Safe Zone**."
        body = f"The primary pillar supporting this rating is its **{strongest_ratio_name}** (Ratio {strongest_ratio_key}), contributing **+{ratios[strongest_ratio_key]['contribution']}** points to the total score."
    elif zone == "Grey Zone":
        intro = f"{company_name} ({ticker}) registers an Altman Z-score of **{z}**, positioning it in the **Grey Zone** of moderate default risk."
        body = f"While supported by **{strongest_ratio_name}**, the company faces performance drags on key asset productivity and leverage metrics that warrant proactive monitoring."
    else:
        intro = f"{company_name} ({ticker}) is positioned in the **Distress Zone** with an Altman Z-score of **{z}**, signaling elevated structural bankruptcy and credit default vulnerability."
        body = f"Low operational margins and heightened liabilities compress its debt-service cushion and working capital stability."

    summary_paragraph = f"{intro} {body}"

    # "What to Watch" Bullet list (top 1-3 priority action items)
    what_to_watch = []
    
    # 1. Top ratio weakness
    if weaknesses:
        top_w = weaknesses[0]
        what_to_watch.append(f"**{top_w['title']}**: {top_w['short_text']} *Action:* {top_w['action_item']}")
        if len(weaknesses) > 1:
            second_w = weaknesses[1]
            what_to_watch.append(f"**{second_w['title']}**: {second_w['short_text']} *Action:* {second_w['action_item']}")
    else:
        what_to_watch.append("**Maintain Balance Sheet Quality**: Continue prudent working capital discipline and debt capacity preservation.")

    # 2. Add trend alert if active
    if trend_alert:
        what_to_watch.append(f"**Consecutive Score Contraction**: {trend_alert['alert_message']}")

    # 3. Add sector gap if below average
    if sector_benchmark.get("is_below_avg") and sector_benchmark.get("gap_drivers"):
        top_driver = sector_benchmark["gap_drivers"][0]
        what_to_watch.append(
            f"**Sector Peer Catch-up**: Trailing {sector_benchmark['sector_name']} average on {top_driver['name']} "
            f"({top_driver['company_val']:.2f} vs sector avg {top_driver['peer_avg_val']:.2f})."
        )

    return {
        "summary_paragraph": summary_paragraph,
        "what_to_watch": what_to_watch[:3],
        "top_weaknesses": weaknesses[:3],
        "trend_alert": trend_alert,
        "sector_benchmark": sector_benchmark
    }
