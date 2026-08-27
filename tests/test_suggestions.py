"""
Unit tests for rule-based suggestion engine and PDF report generation
"""

import pytest
from scoring.zscore import compute_z_score_components
from suggestions.engine import (
    analyze_ratio_weaknesses, detect_trend_alerts,
    analyze_sector_benchmark, generate_executive_summary_and_recommendations
)
from utils.pdf_export import generate_company_pdf_report


def test_ratio_weaknesses_identification():
    # Construct a weak working capital and weak EBIT profile
    score_data = compute_z_score_components(
        total_assets=1000,
        current_assets=150,
        current_liabilities=300,
        retained_earnings=50,
        ebit=-50,
        market_cap=500,
        total_liabilities=800,
        total_revenue=400
    )

    weaknesses = analyze_ratio_weaknesses(score_data["ratios"])
    assert len(weaknesses) > 0
    weak_keys = [w["ratio_key"] for w in weaknesses]
    assert "A" in weak_keys
    assert "C" in weak_keys
    assert weaknesses[0]["action_item"] is not None


def test_trend_alert_trigger():
    # 3 years of declining score
    scores = [
        {"year": 2022, "z_score": 3.5, "ratios": {"A": {"contribution": 0.5, "short_name": "Working Capital"}, "B": {"contribution": 0.5}, "C": {"contribution": 1.5}, "D": {"contribution": 0.5}, "E": {"contribution": 0.5}}},
        {"year": 2023, "z_score": 2.6, "ratios": {"A": {"contribution": 0.4, "short_name": "Working Capital"}, "B": {"contribution": 0.4}, "C": {"contribution": 0.9}, "D": {"contribution": 0.5}, "E": {"contribution": 0.4}}},
        {"year": 2024, "z_score": 1.7, "ratios": {"A": {"contribution": 0.2, "short_name": "Working Capital"}, "B": {"contribution": 0.3}, "C": {"contribution": 0.4}, "D": {"contribution": 0.4}, "E": {"contribution": 0.4}}}
    ]

    alert = detect_trend_alerts(scores)
    assert alert is not None
    assert alert["declines_count"] == 2
    assert "declined for 2 consecutive years" in alert["alert_message"]


def test_sector_benchmark_analysis():
    company_ratios = {
        "A": {"ratio": 0.10, "short_name": "Working Capital"},
        "B": {"ratio": 0.20, "short_name": "Retained Earnings"},
        "C": {"ratio": 0.08, "short_name": "Operating Efficiency"},
        "D": {"ratio": 1.10, "short_name": "Leverage"},
        "E": {"ratio": 0.70, "short_name": "Asset Turnover"}
    }
    
    peers = [
        {"ticker": "PEER1", "name": "Peer One", "latest_z_score": 4.2, "latest_ratios": {"A": 0.25, "B": 0.4, "C": 0.15, "D": 2.0, "E": 1.1}},
        {"ticker": "PEER2", "name": "Peer Two", "latest_z_score": 3.8, "latest_ratios": {"A": 0.20, "B": 0.35, "C": 0.12, "D": 1.8, "E": 1.0}}
    ]

    bench = analyze_sector_benchmark(
        company_z=2.5,
        company_ratios=company_ratios,
        sector_name="Technology",
        sector_peers=peers
    )

    assert bench["is_below_avg"] is True
    assert bench["top_peer"]["ticker"] == "PEER1"
    assert len(bench["gap_drivers"]) > 0


def test_pdf_generation():
    score_data = compute_z_score_components(
        total_assets=1000,
        current_assets=400,
        current_liabilities=200,
        retained_earnings=300,
        ebit=100,
        market_cap=1200,
        total_liabilities=600,
        total_revenue=800
    )
    score_data["year"] = 2024

    history = [score_data]
    peers = [{"ticker": "TEST", "name": "Test Co", "latest_z_score": 3.5, "latest_ratios": {"A": 0.2, "B": 0.3, "C": 0.1, "D": 2.0, "E": 0.8}}]
    sector_bench = analyze_sector_benchmark(2.99, score_data["ratios"], "Technology", peers)
    diag = generate_executive_summary_and_recommendations("Test Corp", "TEST", score_data, history, sector_bench)

    pdf_bytes = generate_company_pdf_report(
        company_name="Test Corp",
        ticker="TEST",
        sector="Technology",
        industry="Software",
        latest_score_data=score_data,
        historical_scores=history,
        sector_benchmark=sector_bench,
        diagnostic_summary=diag
    )

    assert pdf_bytes is not None
    assert len(pdf_bytes) > 500
    assert pdf_bytes.startswith(b"%PDF")
