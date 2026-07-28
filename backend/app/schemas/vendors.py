"""Pydantic request/response schemas for /vendors routes (T-203)."""

import uuid
from typing import Optional

from pydantic import BaseModel


class VendorCompareRequest(BaseModel):
    tender_id: uuid.UUID
    vendor_ids: list[uuid.UUID]


class CriterionScoreOut(BaseModel):
    criterion: str
    score: float
    reasoning: str
    cited_clause_id: Optional[uuid.UUID] = None
    confidence: Optional[str] = None


class VendorCompareResult(BaseModel):
    vendor_id: uuid.UUID
    vendor_name: str
    overall_score: float
    scores: dict[str, float]
    criteria: list[CriterionScoreOut]
    # Summary fields for the top-level vendor card — drawn from the
    # contract_terms criterion, the one dimension that cites a clause.
    reasoning: str
    cited_clause_id: Optional[uuid.UUID] = None


class VendorCompareResponse(BaseModel):
    ranked_vendors: list[VendorCompareResult]
