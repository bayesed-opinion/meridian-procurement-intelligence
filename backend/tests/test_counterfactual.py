"""Tests for Counterfactual Engine (T-208)."""

import pytest
import uuid
from app.engines.counterfactual_engine import (
    solve_counterfactual,
    recompute_slider_ranking,
)


def test_solve_counterfactual_basic():
    winner_id = uuid.uuid4()
    runner_up_id = uuid.uuid4()

    winner_scores = {
        "past_performance": 1.8,
        "price_competitiveness": 1.5,
        "contract_terms": 1.6,
        "financial_stability": 1.9,
        "local_preference": 2.0,
    }
    # Total winner = 8.8

    runner_up_scores = {
        "past_performance": 1.7,
        "price_competitiveness": 1.4,
        "contract_terms": 1.2, # room to grow by up to 0.8
        "financial_stability": 1.8,
        "local_preference": 2.0,
    }
    # Total runner-up = 8.1, Gap = 0.7

    result = solve_counterfactual(
        winner_id=winner_id,
        runner_up_id=runner_up_id,
        winner_name="SteelPro Infra",
        runner_up_name="TechVentures Ltd",
        winner_scores=winner_scores,
        runner_up_scores=runner_up_scores,
    )

    assert result["winning_vendor_id"] == winner_id
    assert result["runner_up_id"] == runner_up_id
    assert result["flipping_criterion"] in winner_scores
    assert result["required_delta"] > 0
    assert "TechVentures Ltd" in result["explanation"]


def test_solve_counterfactual_already_tied():
    winner_id = uuid.uuid4()
    runner_up_id = uuid.uuid4()

    scores = {
        "past_performance": 1.5,
        "price_competitiveness": 1.5,
    }

    result = solve_counterfactual(
        winner_id=winner_id,
        runner_up_id=runner_up_id,
        winner_name="Vendor A",
        runner_up_name="Vendor B",
        winner_scores=scores,
        runner_up_scores=scores,
    )

    assert result["required_delta"] == 0.0
    assert "already matches or outranks" in result["explanation"]


def test_recompute_slider_ranking():
    v1_id = str(uuid.uuid4())
    v2_id = str(uuid.uuid4())

    vendors_data = [
        {
            "vendor_id": v1_id,
            "vendor_name": "Vendor 1",
            "scores": {"past_performance": 1.5, "price_competitiveness": 1.0},
        },
        {
            "vendor_id": v2_id,
            "vendor_name": "Vendor 2",
            "scores": {"past_performance": 1.2, "price_competitiveness": 1.1},
        },
    ]

    # Adjust v2's price_competitiveness to 2.0
    adjusted = {
        v2_id: {"price_competitiveness": 2.0}
    }

    res = recompute_slider_ranking(vendors_data, adjusted_scores=adjusted)
    ranked = res["ranked_vendors"]

    assert ranked[0]["vendor_id"] == v2_id  # Vendor 2 now outranks Vendor 1
    assert res["counterfactual"] is not None
