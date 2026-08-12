"""
T-111: Per-Clause LLM Risk Scoring Engine
=============================================
Pure LLM-call logic only -- no DB session, no FastAPI import. Given one
clause's text, build T-110's prompt, call Gemini with structured output
constrained to T-110's RESPONSE_SCHEMA, validate the result, and return it.

This module never decides what happens on failure -- it always raises
(LLMCallFailed from the shared retry helper, or InvalidClauseRiskOutput from
T-110's validator) and leaves the fallback decision (mark the clause
`unscored`, never invent a risk tier) to the caller
(app/workers/contract_pipeline.py's run_risk_scoring), the same split
T-105's clause_segmenter.py already uses between LLM-call code and pipeline
orchestration.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from app.prompts.clause_risk import (
    MODEL_NAME,
    RESPONSE_SCHEMA,
    SYSTEM_PROMPT,
    build_clause_risk_prompt,
    validate_response,
)
from app.utils.llm_client import call_with_retry, get_genai_client

# T-112: rollup weights, one per T-110 risk category. Higher weight = a
# high/medium clause in that category pulls the overall score up harder.
# These are a deliberate product/legal judgment call (liability and
# termination clauses are more consequential to a construction buyer than
# IP/confidentiality), not something derivable from the data itself.
WEIGHTS: dict[str, float] = {
    "liability": 1.5,
    "termination": 1.3,
    "payment": 1.2,
    "delivery": 1.1,
    "force_majeure": 1.0,
    "ip_confidentiality": 0.9,
}

# Points per tier before weighting is applied. "unscored" is listed for
# completeness but is never actually multiplied in -- compute_overall_score
# excludes unscored clauses from the sum entirely (see its docstring).
TIER_POINTS: dict[str, int] = {
    "high": 3,
    "medium": 1,
    "low": 0,
    "unscored": 0,
}


@dataclass
class ClauseRiskResult:
    category: str
    risk_tier: str
    explanation: str
    confidence: str
    model_version: str


async def score_clause(
    clause_text: str,
    section_number: str | None = None,
    page: int | None = None,
) -> ClauseRiskResult:
    """
    Classify a single clause. Raises LLMCallFailed (timeout/retry exhausted)
    or InvalidClauseRiskOutput (malformed/out-of-contract response) on
    failure -- never returns a guessed or default result.
    """
    import google.genai.types as genai_types

    client = get_genai_client()
    prompt = build_clause_risk_prompt(clause_text, section_number=section_number, page=page)

    async def _call():
        response = await client.aio.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=RESPONSE_SCHEMA,
                temperature=0.1,
            ),
        )
        return json.loads(response.text)

    data = await call_with_retry(_call)
    validate_response(data)

    return ClauseRiskResult(
        category=data["category"],
        risk_tier=data["risk_tier"],
        explanation=data["explanation"],
        confidence=data["confidence"],
        model_version=MODEL_NAME,
    )


def build_risk_signal_fields(category: str, risk_tier: str, explanation: str) -> dict | None:
    """
    T-113: decide whether a just-scored clause warrants a risk_signals row,
    and if so, the source-agnostic fields for it (signal_type/severity/
    description) -- the caller (contract_pipeline.py) still owns building
    the actual RiskSignal row (source_type/clause_id/contract_id/vendor_id),
    same pure-logic/orchestration split as score_clause and compute_overall_score.

    Returns None for "low" and "unscored" -- risk_signals is a table of
    things other engines should react to, not a full audit trail (that's
    what clauses.risk_tier already is). "unscored" especially must never
    produce a signal: we don't have real evidence of risk, so asserting a
    signal here would silently claim otherwise.

    severity only ever comes out "medium" or "high" here -- RiskSignal's
    severity enum also has "critical", but that headroom belongs to other
    source_types (e.g. vendor_history patterns worse than any single
    clause), not the 3-tier clause classifier this ticket reads from.
    """
    if risk_tier not in ("medium", "high"):
        return None
    return {
        "signal_type": f"{category}_risk",
        "severity": risk_tier,
        "description": explanation,
    }


def compute_overall_score(clauses: list) -> float | None:
    """
    T-112: deterministic weighted rollup, NOT LLM-computed -- same
    every run for the same clause data (CLAUDE.md reliability philosophy).

    score = (Sum tier_points_i * weight_i) / (Sum 3 * weight_i) * 100

    Only clauses with a real tier (high/medium/low) count, in both the
    numerator and the denominator -- an unscored clause (LLM timeout/
    failure) must never silently act like a confirmed "low risk" clause by
    padding the denominator.

    Returns None if every clause is unscored (no signal at all -- the
    caller must not render this as a 0/100 "no risk" score).
    """
    scored = [c for c in clauses if c.risk_tier.value != "unscored"]
    if not scored:
        return None

    numerator = sum(
        TIER_POINTS[c.risk_tier.value] * WEIGHTS[c.category] for c in scored
    )
    denominator = sum(3 * WEIGHTS[c.category] for c in scored)
    return round(numerator / denominator * 100, 1)


def get_top_drivers(clauses: list, n: int = 3) -> list[dict]:
    """
    T-112: the n clauses that contributed most to compute_overall_score's
    numerator (tier_points * weight), highest first. Shape matches
    docs/06_api_specification.md's top_drivers contract exactly:
    {clause_id, category, risk_tier, summary}. Same unscored exclusion as
    compute_overall_score, and for the same reason -- an unscored clause has
    no real contribution to rank.
    """
    scored = [c for c in clauses if c.risk_tier.value != "unscored"]
    ranked = sorted(
        scored,
        key=lambda c: TIER_POINTS[c.risk_tier.value] * WEIGHTS[c.category],
        reverse=True,
    )
    return [
        {
            "clause_id": str(c.id),
            "category": c.category,
            "risk_tier": c.risk_tier.value,
            "summary": c.explanation,
            "section_number": c.section_number,
        }
        for c in ranked[:n]
    ]
