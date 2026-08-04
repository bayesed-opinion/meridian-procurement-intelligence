"""Counterfactual Engine — T-208.

Purely arithmetic counterfactual analysis on vendor scoring:
Given vendor criterion scores and criteria weights, solves for the minimum score delta
on any single criterion that flips ranking between the winner and runner-up.
"""

import uuid
from typing import Optional, List, Dict, Any, Tuple
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.vendor_score import VendorScore, Counterfactual
from app.models.vendor import Vendor
from app.utils.audit_logger import log_action


def solve_counterfactual(
    winner_id: uuid.UUID,
    runner_up_id: uuid.UUID,
    winner_name: str,
    runner_up_name: str,
    winner_scores: Dict[str, float],
    runner_up_scores: Dict[str, float],
    criteria_weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Calculate the minimum score delta on any single criterion that flips ranking between winner and runner-up."""
    # Default weights to 1.0 for each criterion
    all_criteria = list(set(list(winner_scores.keys()) + list(runner_up_scores.keys())))
    weights = {c: 1.0 for c in all_criteria}
    if criteria_weights:
        for c, w in criteria_weights.items():
            weights[c] = float(w)

    winner_total = sum(winner_scores.get(c, 0.0) * weights.get(c, 1.0) for c in all_criteria)
    runner_up_total = sum(runner_up_scores.get(c, 0.0) * weights.get(c, 1.0) for c in all_criteria)

    gap = winner_total - runner_up_total

    if gap <= 0:
        # Runner-up is already tied or winning
        return {
            "winning_vendor_id": winner_id,
            "runner_up_id": runner_up_id,
            "losing_vendor_id": runner_up_id,
            "flipping_criterion": all_criteria[0] if all_criteria else "contract_terms",
            "required_delta": 0.0,
            "explanation": f"{runner_up_name} already matches or outranks {winner_name}.",
        }

    best_criterion = None
    min_required_delta = float("inf")
    best_strategy = None  # "increase_runner_up" or "decrease_winner"

    for c in all_criteria:
        w = weights.get(c, 1.0)
        if w <= 0:
            continue

        r_score = runner_up_scores.get(c, 0.0)
        w_score = winner_scores.get(c, 0.0)

        # Delta needed in this criterion: gap / w (adding slight delta > 0.01 for definitive flip)
        delta_needed = round(gap / w + 0.01, 2)

        # Option A: Increase runner-up's score on this criterion (capped at 2.0)
        max_increase = 2.0 - r_score
        if delta_needed <= max_increase:
            if delta_needed < min_required_delta:
                min_required_delta = delta_needed
                best_criterion = c
                best_strategy = "increase_runner_up"

        # Option B: Decrease winner's score on this criterion (down to 0.0)
        max_decrease = w_score
        if delta_needed <= max_decrease:
            if delta_needed < min_required_delta:
                min_required_delta = delta_needed
                best_criterion = c
                best_strategy = "decrease_winner"

    # If no single criterion could strictly flip within [0, 2], pick the criterion where runner-up has the most room to grow
    if not best_criterion:
        most_room_crit = max(all_criteria, key=lambda c: (2.0 - runner_up_scores.get(c, 0.0)) * weights.get(c, 1.0))
        w = weights.get(most_room_crit, 1.0)
        best_criterion = most_room_crit
        min_required_delta = round(gap / w, 2)
        best_strategy = "increase_runner_up"

    readable_criterion = best_criterion.replace("_", " ")
    if best_strategy == "increase_runner_up":
        explanation = (
            f"{runner_up_name} would outrank {winner_name} if {readable_criterion} "
            f"scored {min_required_delta:.1f} points higher (from {runner_up_scores.get(best_criterion, 0.0):.1f} to "
            f"{min(runner_up_scores.get(best_criterion, 0.0) + min_required_delta, 2.0):.1f})."
        )
    else:
        explanation = (
            f"{runner_up_name} would outrank {winner_name} if {winner_name}'s {readable_criterion} "
            f"decreased by {min_required_delta:.1f} points."
        )

    return {
        "winning_vendor_id": winner_id,
        "runner_up_id": runner_up_id,
        "losing_vendor_id": runner_up_id,
        "flipping_criterion": best_criterion,
        "required_delta": min_required_delta,
        "explanation": explanation,
    }


async def compute_and_store_counterfactual(
    db: AsyncSession,
    tender_id: uuid.UUID,
    ranked_vendors: List[Any],
    criteria_weights: Optional[Dict[str, float]] = None,
) -> Optional[Dict[str, Any]]:
    """Given ranked vendors for a tender, compute counterfactual and persist to DB."""
    if len(ranked_vendors) < 2:
        return None

    winner = ranked_vendors[0]
    runner_up = ranked_vendors[1]

    winner_id = winner.vendor_id if hasattr(winner, "vendor_id") else winner["vendor_id"]
    runner_up_id = runner_up.vendor_id if hasattr(runner_up, "vendor_id") else runner_up["vendor_id"]

    winner_name = winner.vendor_name if hasattr(winner, "vendor_name") else winner.get("vendor_name", "Winner")
    runner_up_name = runner_up.vendor_name if hasattr(runner_up, "vendor_name") else runner_up.get("vendor_name", "Runner Up")

    if hasattr(winner, "scores_dict"):
        w_scores = winner.scores_dict()
    elif isinstance(winner, dict) and "scores" in winner:
        w_scores = winner["scores"]
    else:
        w_scores = {c.criterion: c.score for c in getattr(winner, "criteria", [])}

    if hasattr(runner_up, "scores_dict"):
        r_scores = runner_up.scores_dict()
    elif isinstance(runner_up, dict) and "scores" in runner_up:
        r_scores = runner_up["scores"]
    else:
        r_scores = {c.criterion: c.score for c in getattr(runner_up, "criteria", [])}

    cf_result = solve_counterfactual(
        winner_id=winner_id,
        runner_up_id=runner_up_id,
        winner_name=winner_name,
        runner_up_name=runner_up_name,
        winner_scores=w_scores,
        runner_up_scores=r_scores,
        criteria_weights=criteria_weights,
    )

    # Persist or update counterfactual in DB
    cf_record = Counterfactual(
        tender_id=tender_id,
        winning_vendor_id=winner_id,
        losing_vendor_id=runner_up_id,
        flipping_criterion=cf_result["flipping_criterion"],
        required_delta=cf_result["required_delta"],
    )
    db.add(cf_record)

    await log_action(
        db=db,
        entity_type="tender",
        entity_id=tender_id,
        action="counterfactual_computed",
        actor="ai",
        reasoning=cf_result["explanation"],
        citations=[
            {"type": "vendor", "id": str(winner_id), "role": "winner"},
            {"type": "vendor", "id": str(runner_up_id), "role": "runner_up"},
        ],
    )
    await db.flush()

    return cf_result


def recompute_slider_ranking(
    vendors_data: List[Dict[str, Any]],
    adjusted_scores: Dict[str, Dict[str, float]],
    criteria_weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Pure arithmetic recomputation of vendor rankings for interactive UI slider adjustments."""
    weights = criteria_weights or {}
    updated_vendors = []

    for v in vendors_data:
        v_id = str(v["vendor_id"])
        scores = dict(v.get("scores", {}))

        # Apply adjustments if any
        if v_id in adjusted_scores:
            for crit, new_val in adjusted_scores[v_id].items():
                scores[crit] = float(new_val)

        # Compute weighted sum
        total = 0.0
        weight_sum = 0.0
        for crit, score in scores.items():
            w = weights.get(crit, 1.0)
            total += score * w
            weight_sum += 2.0 * w

        overall_100 = round((total / weight_sum) * 100.0, 1) if weight_sum > 0 else 0.0

        updated_vendors.append({
            **v,
            "overall_score": overall_100,
            "scores": scores,
        })

    # Sort by overall score descending
    updated_vendors.sort(key=lambda x: x["overall_score"], reverse=True)

    # Recompute counterfactual on new top 2
    new_cf = None
    if len(updated_vendors) >= 2:
        top1 = updated_vendors[0]
        top2 = updated_vendors[1]
        new_cf = solve_counterfactual(
            winner_id=top1["vendor_id"],
            runner_up_id=top2["vendor_id"],
            winner_name=top1.get("vendor_name", "Winner"),
            runner_up_name=top2.get("vendor_name", "Runner Up"),
            winner_scores=top1["scores"],
            runner_up_scores=top2["scores"],
            criteria_weights=weights,
        )

    return {
        "ranked_vendors": updated_vendors,
        "counterfactual": new_cf,
    }
