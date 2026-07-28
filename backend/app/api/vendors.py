from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.engines.vendor_engine import compare_vendors as run_compare_vendors
from app.schemas.vendors import (
    CriterionScoreOut,
    VendorCompareRequest,
    VendorCompareResponse,
    VendorCompareResult,
)

router = APIRouter()

def not_implemented():
    return JSONResponse(status_code=501, content={"status": "not_implemented", "message": "Coming soon"})

@router.post("/compare", response_model=VendorCompareResponse)
async def compare_vendors(payload: VendorCompareRequest, db: AsyncSession = Depends(get_db)):
    """Score and rank vendors for a tender (T-203). See vendor_engine.py."""
    results = await run_compare_vendors(payload.tender_id, payload.vendor_ids, db)

    ranked = []
    for r in results:
        contract_terms = next(c for c in r.criteria if c.criterion == "contract_terms")
        ranked.append(VendorCompareResult(
            vendor_id=r.vendor_id,
            vendor_name=r.vendor_name,
            overall_score=r.overall_score_100,
            scores=r.scores_dict(),
            criteria=[
                CriterionScoreOut(criterion=c.criterion, score=c.score, reasoning=c.reasoning,
                                   cited_clause_id=c.cited_clause_id, confidence=c.confidence)
                for c in r.criteria
            ],
            reasoning=contract_terms.reasoning,
            cited_clause_id=contract_terms.cited_clause_id,
        ))
    return VendorCompareResponse(ranked_vendors=ranked)

@router.post("/counterfactual/recompute")
async def recompute_counterfactual():
    """Stub: Recompute vendor counterfactual (T-208 — Prashant)"""
    return not_implemented()
