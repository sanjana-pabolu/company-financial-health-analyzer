"""
Unit tests for Altman Z-Score calculation and zone classification
"""

import pytest
from scoring.zscore import (
    compute_z_score_components, compute_multi_year_scores,
    classify_zone, ZONE_SAFE, ZONE_GREY, ZONE_DISTRESS
)


def test_classify_zone():
    assert classify_zone(4.5)[0] == ZONE_SAFE
    assert classify_zone(3.0)[0] == ZONE_SAFE
    assert classify_zone(2.99)[0] == ZONE_GREY
    assert classify_zone(1.81)[0] == ZONE_GREY
    assert classify_zone(1.80)[0] == ZONE_DISTRESS
    assert classify_zone(0.5)[0] == ZONE_DISTRESS
    assert classify_zone(-1.2)[0] == ZONE_DISTRESS


def test_compute_z_score_math():
    # Test with controlled numbers:
    # TA = 1000, CA = 400, CL = 200 => WC = 200 => A = 0.2 => 1.2 * 0.2 = 0.24
    # RE = 300 => B = 0.3 => 1.4 * 0.3 = 0.42
    # EBIT = 100 => C = 0.1 => 3.3 * 0.1 = 0.33
    # MktCap = 1200, TL = 600 => D = 2.0 => 0.6 * 2.0 = 1.20
    # Sales = 800 => E = 0.8 => 1.0 * 0.8 = 0.80
    # Total Z = 0.24 + 0.42 + 0.33 + 1.20 + 0.80 = 2.99
    res = compute_z_score_components(
        total_assets=1000,
        current_assets=400,
        current_liabilities=200,
        retained_earnings=300,
        ebit=100,
        market_cap=1200,
        total_liabilities=600,
        total_revenue=800
    )

    assert res["z_score"] == 2.99
    assert res["zone"] == ZONE_GREY
    assert res["ratios"]["A"]["contribution"] == 0.24
    assert res["ratios"]["B"]["contribution"] == 0.42
    assert res["ratios"]["C"]["contribution"] == 0.33
    assert res["ratios"]["D"]["contribution"] == 1.20
    assert res["ratios"]["E"]["contribution"] == 0.80


def test_zero_total_assets_raises_error():
    with pytest.raises(ValueError):
        compute_z_score_components(
            total_assets=0,
            current_assets=100,
            current_liabilities=50,
            retained_earnings=20,
            ebit=10,
            market_cap=100,
            total_liabilities=50,
            total_revenue=100
        )


def test_multi_year_calculation_and_deltas():
    history = [
        {"year": 2022, "total_assets": 1000, "current_assets": 400, "current_liabilities": 200, "retained_earnings": 200, "ebit": 50, "market_cap": 800, "total_liabilities": 500, "total_revenue": 700},
        {"year": 2023, "total_assets": 1100, "current_assets": 450, "current_liabilities": 200, "retained_earnings": 280, "ebit": 90, "market_cap": 1200, "total_liabilities": 520, "total_revenue": 850},
        {"year": 2024, "total_assets": 1200, "current_assets": 550, "current_liabilities": 210, "retained_earnings": 350, "ebit": 120, "market_cap": 1600, "total_liabilities": 530, "total_revenue": 1000}
    ]

    scores = compute_multi_year_scores(history)
    assert len(scores) == 3
    assert scores[0]["year"] == 2022
    assert scores[0]["yoy_change"] == 0.0
    assert scores[1]["year"] == 2023
    assert scores[1]["z_score"] > scores[0]["z_score"]
    assert scores[1]["yoy_change"] > 0
