"""
Meridian — Vendor Scoring Engine (T-203)
===========================================
Per-criterion vendor scoring: 4 criteria graded by Gemini (past_performance,
price_competitiveness, contract_terms, financial_stability), 1 criterion
computed by a rule (local_preference). Writes one row per criterion to
`vendor_scores` (see backend/app/models/vendor_score.py — unique on
(vendor_id, tender_id, criterion), so this engine is safe to re-run).

Prompt content lives in backend/app/prompts/vendor_scoring.py (T-110-style
split: prompts are content, this file is orchestration) — this file owns
loading data, calling Gemini with timeout/retry, persisting results, and
writing the audit trail.

SCHEMA NOTE: `vendor_scores` has no `confidence` column (unlike `clauses`,
which does). Confidence is still requested from the model and returned in
VendorScoreResult / the API response, and stashed in the audit log's JSONB
`citations` field so it isn't silently lost — but it cannot be queried or
filtered on at the DB row level today. Worth a schema follow-up with
Hiruthik if the frontend wants to filter/sort by it later.
"""

import asyncio
import json
import uuid
from dataclasses import dataclass, field
from typing import Optional

from google.genai import types
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Clause, Contract, RiskTier, Tender, Vendor, VendorHistory, VendorScore
from app.models.audit_log import ActorType
from app.prompts.vendor_scoring import (
    LLM_CRITERIA,
    MODEL_NAME,
    RESPONSE_SCHEMA,
    SYSTEM_PROMPT,
    InvalidVendorScoreOutput,
    build_vendor_score_prompt,
    validate_response,
)
from app.utils.audit_logger import log_action
from app.utils.llm_client import LLMCallFailed, call_with_retry, get_genai_client

# Registration-address keywords treated as "local" to the project.
# The `projects` table has no location field yet, so this is inferred from
# where our seeded vendors actually cluster (3 of 5 are Delhi-NCR). This
# should move to a real project.region column once one exists — flagged to
# Hiruthik, not something T-203 can fix (no schema changes).
PROJECT_REGION_KEYWORDS = ("Delhi", "NCR", "Gurgaon", "Noida", "Haryana", "Uttar Pradesh")

ALL_CRITERIA = (*LLM_CRITERIA, "local_preference")


@dataclass
class CriterionScore:
    criterion: str
    score: float
    reasoning: str
    cited_clause_id: Optional[uuid.UUID]
    confidence: Optional[str]  # None for local_preference (not an LLM judgment)


@dataclass
class VendorScoreResult:
    vendor_id: uuid.UUID
    tender_id: uuid.UUID
    vendor_name: str
    criteria: list[CriterionScore] = field(default_factory=list)

    @property
    def overall_score_100(self) -> float:
        """Sum of 5 criteria (max 2 each = max 10), rescaled to 0-100."""
        return round(sum(c.score for c in self.criteria) / (2 * len(ALL_CRITERIA)) * 100, 1)

    def scores_dict(self) -> dict[str, float]:
        return {c.criterion: c.score for c in self.criteria}


def compute_local_preference(vendor: Vendor) -> tuple[float, str]:
    """Rule-based, not LLM. 0=not local, 2=local — see PROJECT_REGION_KEYWORDS note above.
    (No certification field exists in the schema, so the "local with certification"
    upper case from the ticket spec collapses to a plain local/not-local match.)"""
    address = (vendor.registration_address or "").lower()
    matched = next((kw for kw in PROJECT_REGION_KEYWORDS if kw.lower() in address), None)
    if matched:
        return 2.0, f"Registered address matches the project region ({matched})."
    return 0.0, "Registered address is outside the project region."


async def _load_vendor_history(vendor_id: uuid.UUID, db: AsyncSession) -> Optional[VendorHistory]:
    stmt = select(VendorHistory).where(VendorHistory.vendor_id == vendor_id).limit(1)
    return (await db.execute(stmt)).scalars().first()


async def _load_flagged_clauses(vendor_id: uuid.UUID, db: AsyncSession) -> list[Clause]:
    stmt = (
        select(Clause)
        .join(Contract, Clause.contract_id == Contract.id)
        .where(
            Contract.vendor_id == vendor_id,
            Clause.risk_tier.in_([RiskTier.high, RiskTier.medium]),
        )
    )
    return list((await db.execute(stmt)).scalars().all())


def _build_data_block(criterion: str, vendor_history: Optional[VendorHistory],
                       flagged_clauses: list[Clause]) -> Optional[str]:
    """Returns None when there isn't enough data to even attempt this criterion."""
    if criterion == "contract_terms":
        clauses_payload = [
            {"clause_id": str(c.id), "category": c.category, "risk_tier": c.risk_tier.value,
             "explanation": c.explanation}
            for c in flagged_clauses
        ]
        return f"flagged_clauses={json.dumps(clauses_payload)}"

    if vendor_history is None:
        return None

    if criterion == "past_performance":
        return (f"late_delivery_rate={vendor_history.late_delivery_rate}, "
                f"dispute_count={vendor_history.dispute_count}, category={vendor_history.category}")
    if criterion == "price_competitiveness":
        return (f"price_volatility_index={vendor_history.price_volatility_index}, "
                f"avg_order_value={vendor_history.avg_order_value}")
    if criterion == "financial_stability":
        return (f"avg_order_value={vendor_history.avg_order_value}, "
                f"dispute_count={vendor_history.dispute_count}, "
                f"late_delivery_rate={vendor_history.late_delivery_rate}")
    raise ValueError(f"unknown criterion: {criterion}")


async def _grade_criterion(vendor_name: str, criterion: str,
                            vendor_history: Optional[VendorHistory],
                            flagged_clauses: list[Clause]) -> CriterionScore:
    data_block = _build_data_block(criterion, vendor_history, flagged_clauses)
    if data_block is None:
        return CriterionScore(criterion, 1.0, "No vendor history on file — neutral score pending "
                               "more data.", None, "low")

    prompt = build_vendor_score_prompt(vendor_name, criterion, data_block)
    client = get_genai_client()

    async def _call():
        response = await client.aio.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=RESPONSE_SCHEMA,
                temperature=0.1,
            ),
        )
        data = json.loads(response.text)
        validate_response(data)
        return data

    try:
        data = await call_with_retry(_call)
    except (LLMCallFailed, InvalidVendorScoreOutput, json.JSONDecodeError) as e:
        # vendor_scores.score is NOT NULL, so we can't persist "unscored" the way
        # clauses can — fail low (0) rather than silently defaulting to a good score,
        # and say exactly why in reasoning so it's visibly not a real assessment.
        return CriterionScore(criterion, 0.0, f"Evaluation failed after retry: {e}", None, "low")

    cited = uuid.UUID(data["cited_clause_id"]) if data.get("cited_clause_id") else None
    return CriterionScore(criterion, float(data["score"]), data["reasoning"], cited,
                           data["confidence"])


async def score_vendor(vendor_id: uuid.UUID, tender_id: uuid.UUID,
                        db: AsyncSession) -> VendorScoreResult:
    vendor = await db.get(Vendor, vendor_id)
    if vendor is None:
        raise ValueError(f"vendor {vendor_id} not found")

    vendor_history = await _load_vendor_history(vendor_id, db)
    flagged_clauses = await _load_flagged_clauses(vendor_id, db)

    result = VendorScoreResult(vendor_id=vendor_id, tender_id=tender_id, vendor_name=vendor.name)

    # The 4 LLM-graded criteria are independent Gemini calls that never touch
    # `db` (see _grade_criterion / _build_data_block -- both take already-
    # loaded vendor_history/flagged_clauses as plain arguments). Running them
    # concurrently instead of sequentially cuts this function's wall time
    # roughly 4x with no risk to the AsyncSession, since nothing here shares
    # it across the concurrent calls. Vendors themselves stay sequential in
    # compare_vendors() below -- score_vendor DOES touch `db`, and an
    # AsyncSession is not safe for concurrent use across coroutines.
    criterion_scores = await asyncio.gather(
        *(
            _grade_criterion(vendor.name, criterion, vendor_history, flagged_clauses)
            for criterion in LLM_CRITERIA
        )
    )
    result.criteria.extend(criterion_scores)

    local_score, local_reasoning = compute_local_preference(vendor)
    result.criteria.append(CriterionScore("local_preference", local_score, local_reasoning,
                                           None, None))

    for c in result.criteria:
        stmt = pg_insert(VendorScore).values(
            id=uuid.uuid4(), vendor_id=vendor_id, tender_id=tender_id, criterion=c.criterion,
            score=c.score, reasoning=c.reasoning, cited_clause_id=c.cited_clause_id,
        ).on_conflict_do_update(
            index_elements=["vendor_id", "tender_id", "criterion"],
            set_={"score": c.score, "reasoning": c.reasoning, "cited_clause_id": c.cited_clause_id},
        )
        await db.execute(stmt)

    tender = await db.get(Tender, tender_id)
    tender_label = tender.name if tender else str(tender_id)

    await log_action(
        db, entity_type="vendor", entity_id=vendor_id, action="vendor_scored", actor=ActorType.ai,
        reasoning=f"Scored {vendor.name} for '{tender_label}': overall "
                  f"{result.overall_score_100}/100.",
        citations=[
            {"criterion": c.criterion, "score": c.score, "cited_clause_id": str(c.cited_clause_id)
             if c.cited_clause_id else None, "confidence": c.confidence}
            for c in result.criteria
        ],
    )
    await db.commit()
    return result


async def compare_vendors(tender_id: uuid.UUID, vendor_ids: list[uuid.UUID],
                           db: AsyncSession) -> list[VendorScoreResult]:
    """Score every vendor in vendor_ids for this tender and return them ranked
    highest-overall-score first."""
    results = [await score_vendor(vid, tender_id, db) for vid in vendor_ids]
    return sorted(results, key=lambda r: r.overall_score_100, reverse=True)
