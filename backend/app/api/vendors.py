import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.models.vendor_score import VendorScore, Counterfactual
from app.models.vendor import Vendor
from app.engines.vendor_engine import compare_vendors as run_compare_vendors
from app.engines.counterfactual_engine import (
    compute_and_store_counterfactual,
    recompute_slider_ranking,
    solve_counterfactual,
)
from app.schemas.vendors import (
    CriterionScoreOut,
    VendorCompareRequest,
    VendorCompareResponse,
    VendorCompareResult,
    VendorListItem,
    CounterfactualOut,
    RecomputeCounterfactualRequest,
)

router = APIRouter()


@router.get("", response_model=list[VendorListItem])
async def list_vendors(db: AsyncSession = Depends(get_db)):
    """All vendors in the system. The schema has no tender<->vendor bid
    relationship, so this is the only way the frontend can know which
    vendor_ids to send to POST /compare -- there's no per-tender bidder
    list to filter by."""
    result = await db.execute(select(Vendor.id, Vendor.name).order_by(Vendor.name))
    return [VendorListItem(id=row.id, name=row.name) for row in result.all()]


@router.post("/compare", response_model=VendorCompareResponse)
async def compare_vendors(payload: VendorCompareRequest, db: AsyncSession = Depends(get_db)):
    """Score and rank vendors for a tender (T-203), and compute counterfactual ranking flip (T-208)."""
    results = await run_compare_vendors(payload.tender_id, payload.vendor_ids, db)

    ranked = []
    for r in results:
        contract_terms = next((c for c in r.criteria if c.criterion == "contract_terms"), None)
        reasoning = contract_terms.reasoning if contract_terms else ""
        cited_clause_id = contract_terms.cited_clause_id if contract_terms else None

        ranked.append(VendorCompareResult(
            vendor_id=r.vendor_id,
            vendor_name=r.vendor_name,
            overall_score=r.overall_score_100,
            scores=r.scores_dict(),
            criteria=[
                CriterionScoreOut(
                    criterion=c.criterion,
                    score=c.score,
                    reasoning=c.reasoning,
                    cited_clause_id=c.cited_clause_id,
                    confidence=c.confidence,
                )
                for c in r.criteria
            ],
            reasoning=reasoning,
            cited_clause_id=cited_clause_id,
        ))

    # Compute counterfactual if 2 or more vendors
    counterfactual_out = None
    if len(ranked) >= 2:
        cf_raw = await compute_and_store_counterfactual(
            db=db,
            tender_id=payload.tender_id,
            ranked_vendors=ranked,
        )
        if cf_raw:
            counterfactual_out = CounterfactualOut(
                winning_vendor_id=cf_raw["winning_vendor_id"],
                runner_up_id=cf_raw["runner_up_id"],
                losing_vendor_id=cf_raw.get("losing_vendor_id"),
                flipping_criterion=cf_raw["flipping_criterion"],
                required_delta=cf_raw["required_delta"],
                explanation=cf_raw["explanation"],
            )

    await db.commit()
    return VendorCompareResponse(ranked_vendors=ranked, counterfactual=counterfactual_out)


@router.get("/counterfactual")
async def get_counterfactual(
    tender_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Fetch cached counterfactual condition for a tender."""
    stmt = (
        select(Counterfactual)
        .where(Counterfactual.tender_id == tender_id)
        .order_by(desc(Counterfactual.generated_at))
        .limit(1)
    )
    result = await db.execute(stmt)
    cf = result.scalar_one_or_none()

    if not cf:
        raise HTTPException(status_code=404, detail="No counterfactual found for this tender")

    # Fetch vendor names for clear explanation
    winner_res = await db.execute(select(Vendor.name).where(Vendor.id == cf.winning_vendor_id))
    winner_name = winner_res.scalar_one_or_none() or "Winner"
    loser_res = await db.execute(select(Vendor.name).where(Vendor.id == cf.losing_vendor_id))
    loser_name = loser_res.scalar_one_or_none() or "Runner-up"

    explanation = (
        f"{loser_name} would outrank {winner_name} if {cf.flipping_criterion.replace('_', ' ')} "
        f"scored {cf.required_delta:.1f} points higher."
    )

    return {
        "tender_id": str(cf.tender_id),
        "winning_vendor_id": str(cf.winning_vendor_id),
        "runner_up_id": str(cf.losing_vendor_id),
        "losing_vendor_id": str(cf.losing_vendor_id),
        "flipping_criterion": cf.flipping_criterion,
        "required_delta": float(cf.required_delta),
        "explanation": explanation,
        "generated_at": cf.generated_at.isoformat() if cf.generated_at else None,
    }


@router.post("/counterfactual/recompute")
async def recompute_counterfactual(
    payload: RecomputeCounterfactualRequest,
    db: AsyncSession = Depends(get_db),
):
    """Live slider recompute — accepts modified criteria scores/weights, returns instant re-ranked vendors and flip condition."""
    # Load existing vendor scores for this tender
    stmt = select(VendorScore, Vendor.name).join(Vendor, VendorScore.vendor_id == Vendor.id).where(VendorScore.tender_id == payload.tender_id)
    result = await db.execute(stmt)
    rows = result.all()

    if not rows:
        raise HTTPException(status_code=404, detail="No vendor scores found for this tender. Run comparison first.")

    # Group by vendor
    vendor_map = {}
    for vs, vname in rows:
        vid_str = str(vs.vendor_id)
        if vid_str not in vendor_map:
            vendor_map[vid_str] = {
                "vendor_id": vs.vendor_id,
                "vendor_name": vname,
                "scores": {},
                "criteria": [],
            }
        vendor_map[vid_str]["scores"][vs.criterion] = float(vs.score)
        vendor_map[vid_str]["criteria"].append({
            "criterion": vs.criterion,
            "score": float(vs.score),
            "reasoning": vs.reasoning,
            "cited_clause_id": str(vs.cited_clause_id) if vs.cited_clause_id else None,
        })

    vendors_data = list(vendor_map.values())
    recomputed = recompute_slider_ranking(
        vendors_data=vendors_data,
        adjusted_scores=payload.adjusted_scores,
        criteria_weights=payload.criteria_weights,
    )

    return recomputed

