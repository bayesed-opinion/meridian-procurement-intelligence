"""Pydantic request/response schemas for /vendors routes (T-203)."""

import uuid

from pydantic import BaseModel


class VendorCompareRequest(BaseModel):
    tender_id: uuid.UUID
    vendor_ids: list[uuid.UUID]


class VendorListItem(BaseModel):
    id: uuid.UUID
    name: str


class CriterionScoreOut(BaseModel):
    criterion: str
    score: float
    reasoning: str
    cited_clause_id: uuid.UUID | None = None
    confidence: str | None = None


class VendorCompareResult(BaseModel):
    vendor_id: uuid.UUID
    vendor_name: str
    overall_score: float
    scores: dict[str, float]
    criteria: list[CriterionScoreOut]
    # Summary fields for the top-level vendor card — drawn from the
    # contract_terms criterion, the one dimension that cites a clause.
    reasoning: str
    cited_clause_id: uuid.UUID | None = None


class CounterfactualOut(BaseModel):
    winning_vendor_id: uuid.UUID
    runner_up_id: uuid.UUID
    losing_vendor_id: uuid.UUID | None = None
    flipping_criterion: str
    required_delta: float
    explanation: str


class VendorCompareResponse(BaseModel):
    ranked_vendors: list[VendorCompareResult]
    counterfactual: CounterfactualOut | None = None


class RecomputeCounterfactualRequest(BaseModel):
    tender_id: uuid.UUID
    adjusted_scores: dict[str, dict[str, float]] = {}
    criteria_weights: dict[str, float] | None = None

