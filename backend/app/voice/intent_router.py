"""
T-212: Voice Intent Router
=============================
Orchestration for POST /voice/query. Pipeline (docs/09_voice_experience.md
§1.2): transcript -> classify_intent() -> read-only DB lookup per intent ->
generate_response() -> caller (api/voice.py) synthesizes audio and writes
voice_sessions/audit_logs.

Every read path here is READ-ONLY -- per T-212's own constraint ("Route to
existing read-only engine paths -- no re-computation"), this module never
calls ghostpo_engine.compute_ghost_po_scores(), vendor_engine.score_vendor(),
etc. It queries the tables those engines already wrote (ghost_po_scores,
vendor_scores, clauses) directly, the same way api/ghostpo.py's
GET /watchlist and api/vendors.py's GET /counterfactual already do.

context_type/context_id are supplied by the caller (the frontend already
knows what screen the user is on) -- this module classifies intent and
entities, not context. See prompts/intent_detection.py's module docstring
for why.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Optional

import google.genai.types as genai_types
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.clause import Clause, RiskTier
from app.models.contract import Contract
from app.models.ghost_po import GhostPOScore
from app.models.purchase_order import PurchaseOrder
from app.models.vendor import Vendor
from app.models.vendor_score import Counterfactual, VendorScore
from app.prompts.intent_detection import (
    CONTEXT_TYPES,
    InvalidIntentOutput,
)
from app.prompts.intent_detection import MODEL_NAME as INTENT_MODEL
from app.prompts.intent_detection import RESPONSE_SCHEMA as INTENT_RESPONSE_SCHEMA
from app.prompts.intent_detection import SYSTEM_PROMPT as INTENT_SYSTEM_PROMPT
from app.prompts.intent_detection import build_intent_prompt
from app.prompts.intent_detection import validate_response as validate_intent_response
from app.prompts.voice_response import InvalidVoiceResponseOutput
from app.prompts.voice_response import MODEL_NAME as VOICE_RESPONSE_MODEL
from app.prompts.voice_response import RESPONSE_SCHEMA as VOICE_RESPONSE_SCHEMA
from app.prompts.voice_response import SYSTEM_PROMPT as VOICE_RESPONSE_SYSTEM_PROMPT
from app.prompts.voice_response import build_response_prompt
from app.prompts.voice_response import strip_citation_markers
from app.prompts.voice_response import validate_response as validate_voice_response
from app.utils.embedding_client import search_similar_clauses
from app.utils.llm_client import LLMCallFailed, call_with_retry, get_genai_client

FALLBACK_RESPONSE_TEXT = "I couldn't process that clearly. Could you try asking again?"
NOT_FOUND_RESPONSE_TEXT = "I couldn't find that -- could you name it a bit differently?"
NO_CONTEXT_RESPONSE_TEXT = "I need to know which contract or tender you mean -- try asking from that screen."
# Fixed, not LLM-generated -- a greeting doesn't need a data-grounded
# response, and skipping the second Gemini call here means chitchat can
# never itself fail/hallucinate the way a generated response could.
CHITCHAT_RESPONSE_TEXT = (
    "Hi! I'm the Meridian voice assistant. Ask me about contract risks, "
    "purchase orders that need attention, or vendor comparisons, and I'll "
    "answer using real data from whatever screen you're on."
)


@dataclass
class VoiceQueryResult:
    intent: str
    response_text: str
    cited_entity_ids: list[str] = field(default_factory=list)
    entities: dict = field(default_factory=dict)


async def classify_intent(transcript: str, context_type: str) -> dict:
    """Gemini call -> {intent, entities, confidence}. Falls back to a safe
    default rather than raising -- a voice turn should never hard-fail just
    because intent classification had one bad response."""
    client = get_genai_client()
    prompt = build_intent_prompt(transcript, context_type)

    async def _call():
        response = await client.aio.models.generate_content(
            model=INTENT_MODEL,
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                system_instruction=INTENT_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=INTENT_RESPONSE_SCHEMA,
                temperature=0.1,
            ),
        )
        data = json.loads(response.text)
        validate_intent_response(data)
        return data

    try:
        return await call_with_retry(_call)
    except (LLMCallFailed, InvalidIntentOutput, json.JSONDecodeError):
        # "summarize" is the safest default per docs/09 -- the query was
        # heard fine (STT succeeded), just not confidently classified.
        return {"intent": "summarize",
                "entities": {"clause_reference": None, "vendor_reference": None},
                "confidence": "low"}


async def generate_response(intent: str, data: dict) -> dict:
    """Gemini call -> {response_text, cited_entity_ids}. Falls back to a
    fixed apology string on failure -- never lets a broken response_text
    (e.g. mismatched [cite:id] markers) reach TTS."""
    client = get_genai_client()
    prompt = build_response_prompt(intent, json.dumps(data))

    async def _call():
        response = await client.aio.models.generate_content(
            model=VOICE_RESPONSE_MODEL,
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                system_instruction=VOICE_RESPONSE_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=VOICE_RESPONSE_SCHEMA,
                temperature=0.2,
            ),
        )
        parsed = json.loads(response.text)
        validate_voice_response(parsed)
        # Validate against the raw markers first (needs them to cross-check
        # cited_entity_ids), then strip for every actual consumer -- TTS,
        # the API response, DB storage -- none of which should ever see a
        # literal "[cite:...]" (TTS would read it aloud character by
        # character, which is exactly the "reads nonsense" bug this fixes).
        parsed["response_text"] = strip_citation_markers(parsed["response_text"])
        return parsed

    try:
        return await call_with_retry(_call)
    except (LLMCallFailed, InvalidVoiceResponseOutput, json.JSONDecodeError):
        return {"response_text": FALLBACK_RESPONSE_TEXT, "cited_entity_ids": []}


# ─────────────────────────────────────────────────────────────────────────
# Read-only per-intent data lookups. Every function here only SELECTs --
# see module docstring.
# ─────────────────────────────────────────────────────────────────────────

async def _read_summarize(db: AsyncSession, contract_id: uuid.UUID) -> dict:
    contract = await db.get(Contract, contract_id)
    if contract is None:
        return {"error": "contract_not_found"}
    clauses = (
        await db.execute(select(Clause).where(Clause.contract_id == contract_id))
    ).scalars().all()
    tier_counts = {"high": 0, "medium": 0, "low": 0, "unscored": 0}
    for c in clauses:
        tier_counts[c.risk_tier.value] += 1
    return {
        "overall_risk_score": contract.overall_risk_score,
        "total_clauses": len(clauses),
        "high_count": tier_counts["high"],
        "medium_count": tier_counts["medium"],
        "low_count": tier_counts["low"],
        "top_drivers": contract.top_drivers or [],
    }


async def _read_find_risk(db: AsyncSession, contract_id: uuid.UUID) -> dict:
    clauses = (
        await db.execute(
            select(Clause).where(
                Clause.contract_id == contract_id,
                Clause.risk_tier.in_([RiskTier.high, RiskTier.medium]),
            )
        )
    ).scalars().all()
    return {"clauses": [
        {"clause_id": str(c.id), "section_number": c.section_number, "page": c.page,
         "category": c.category, "risk_tier": c.risk_tier.value, "explanation": c.explanation}
        for c in clauses
    ]}


async def _read_explain_clause(
    db: AsyncSession, context_type: str, context_id: Optional[uuid.UUID], entities: dict
) -> dict:
    if context_type == "contract" and context_id is not None:
        clause_ref = entities.get("clause_reference")
        clause = None
        if clause_ref:
            # Exact section_number match first (user said "clause 4.2") --
            # cheaper and more precise than a semantic search when we can do it.
            clause = (
                await db.execute(
                    select(Clause).where(
                        Clause.contract_id == context_id, Clause.section_number == clause_ref
                    )
                )
            ).scalars().first()
        if clause is None:
            # No exact match (or no clause_reference at all, e.g. "what about
            # the payment terms?") -- fall back to real similarity search
            # (T-114), never the dead similarity_search.py stub.
            try:
                matches = await search_similar_clauses(
                    db, clause_ref or "this clause", context_id, limit=1
                )
                clause = matches[0] if matches else None
            except LLMCallFailed:
                clause = None
        if clause is None:
            return {"found": False}
        return {
            "found": True, "clause_id": str(clause.id), "section_number": clause.section_number,
            "category": clause.category,
            "risk_tier": clause.risk_tier.value if clause.risk_tier else None,
            "explanation": clause.explanation, "text": clause.text_content,
        }

    if context_type in ("ghostpo", "vendor") and entities.get("vendor_reference"):
        vendor = (
            await db.execute(
                select(Vendor).where(Vendor.name.ilike(f"%{entities['vendor_reference']}%"))
            )
        ).scalars().first()
        if vendor is None:
            return {"found": False}
        top_po = (
            await db.execute(
                select(GhostPOScore, PurchaseOrder)
                .join(PurchaseOrder, GhostPOScore.po_id == PurchaseOrder.id)
                .where(PurchaseOrder.vendor_id == vendor.id)
                .order_by(GhostPOScore.risk_score.desc())
                .limit(1)
            )
        ).first()
        if top_po is None:
            return {"found": True, "vendor_id": str(vendor.id), "vendor_name": vendor.name}
        score_row, po_row = top_po
        return {
            "found": True, "vendor_id": str(vendor.id), "vendor_name": vendor.name,
            "po_id": str(po_row.id), "po_value": float(po_row.value),
            "risk_score": float(score_row.risk_score), "driving_signals": score_row.driving_signals,
        }

    return {"found": False}


async def _read_compare_vendors(db: AsyncSession, tender_id: uuid.UUID) -> dict:
    rows = (
        await db.execute(
            select(VendorScore, Vendor.name)
            .join(Vendor, VendorScore.vendor_id == Vendor.id)
            .where(VendorScore.tender_id == tender_id)
        )
    ).all()
    if not rows:
        return {"ranked_vendors": [], "counterfactual": None}

    totals: dict[str, dict] = {}
    for vs, vname in rows:
        vid = str(vs.vendor_id)
        entry = totals.setdefault(vid, {"vendor_id": vid, "vendor_name": vname, "total_score": 0.0})
        entry["total_score"] += float(vs.score)
    ranked = sorted(totals.values(), key=lambda v: v["total_score"], reverse=True)

    cf_row = (
        await db.execute(
            select(Counterfactual)
            .where(Counterfactual.tender_id == tender_id)
            .order_by(Counterfactual.generated_at.desc())
            .limit(1)
        )
    ).scalars().first()
    counterfactual = None
    if cf_row:
        counterfactual = {
            "winning_vendor_id": str(cf_row.winning_vendor_id),
            "losing_vendor_id": str(cf_row.losing_vendor_id),
            "flipping_criterion": cf_row.flipping_criterion,
            "required_delta": float(cf_row.required_delta),
        }
    return {"ranked_vendors": ranked, "counterfactual": counterfactual}


async def _read_what_needs_attention(db: AsyncSession, limit: int = 5) -> dict:
    rows = (
        await db.execute(
            select(GhostPOScore, PurchaseOrder, Vendor)
            .join(PurchaseOrder, GhostPOScore.po_id == PurchaseOrder.id)
            .join(Vendor, PurchaseOrder.vendor_id == Vendor.id)
            .order_by(GhostPOScore.risk_score.desc())
            .limit(limit)
        )
    ).all()
    return {"top_pos": [
        {"po_id": str(po.id), "vendor_name": v.name, "vendor_id": str(v.id),
         "risk_score": float(s.risk_score), "po_value": float(po.value),
         "driving_signals": s.driving_signals}
        for s, po, v in rows
    ]}


async def route_voice_query(
    db: AsyncSession, transcript: str, context_type: str, context_id: Optional[uuid.UUID],
) -> VoiceQueryResult:
    """The whole T-212 pipeline minus STT/TTS (those are the caller's job --
    see api/voice.py): classify intent, read the relevant data (read-only),
    generate a spoken response."""
    if context_type not in CONTEXT_TYPES:
        context_type = "dashboard"  # safest default context if caller sends something unexpected

    intent_result = await classify_intent(transcript, context_type)
    intent = intent_result["intent"]
    entities = intent_result["entities"]

    if intent == "chitchat":
        return VoiceQueryResult(intent=intent, response_text=CHITCHAT_RESPONSE_TEXT, entities=entities)

    if intent == "summarize":
        data = await _read_summarize(db, context_id) if context_id else {"error": "no_context"}
    elif intent == "find_risk":
        data = await _read_find_risk(db, context_id) if context_id else {"error": "no_context"}
    elif intent == "explain_clause":
        data = await _read_explain_clause(db, context_type, context_id, entities)
    elif intent == "compare_vendors":
        data = await _read_compare_vendors(db, context_id) if context_id else {"error": "no_context"}
    else:  # what_needs_attention
        data = await _read_what_needs_attention(db)

    # Fast-path known "nothing to say" cases rather than asking the LLM to
    # improvise a not-found response inside the citation-format contract --
    # cheaper and strictly more reliable than hoping it generalizes correctly.
    if data.get("error") == "no_context":
        return VoiceQueryResult(intent=intent, response_text=NO_CONTEXT_RESPONSE_TEXT, entities=entities)
    if data.get("error") == "contract_not_found" or data.get("found") is False:
        return VoiceQueryResult(intent=intent, response_text=NOT_FOUND_RESPONSE_TEXT, entities=entities)

    response = await generate_response(intent, data)
    return VoiceQueryResult(
        intent=intent,
        response_text=response["response_text"],
        cited_entity_ids=response["cited_entity_ids"],
        entities=entities,
    )
