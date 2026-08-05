"""
T-301 — Negotiation Simulator Engine
========================================
Steps 2-5 of docs/09_voice_experience.md §1.5 (STT is the caller's job --
api/negotiation.py -- same split as voice/intent_router.py not owning
STT/TTS itself):

  2. Statement Extraction: transcript -> factual claims
  3. Semantic Search: each claim -> best-matching clause (T-114, real
     embedding_client.search_similar_clauses -- never the dead
     similarity_search.py stub)
  4. Contradiction Check: claim + matched clause -> contradiction? explanation?
  5. Result assembly + demo_cache/audit_log write

Writes to the SAME demo_cache row Prashant's scripts/demo_reset.py already
pre-populates with a hardcoded fallback (cache_key="negotiation_sim_default",
cache_type="negotiation_sim") -- same pattern as T-302's briefing_engine.py
overwriting "dashboard_summary" with real data instead of competing with a
second cache entry.

Precision > recall by design (see prompts/contradiction_check.py's module
docstring): a claim that finds no matching clause, or a contradiction check
that fails, is silently dropped rather than escalated -- a missed
contradiction is a quiet non-event, a false "contradiction detected" is a
visibly wrong statement live on stage.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import google.genai.types as genai_types
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import ActorType
from app.models.demo_cache import DemoCache
from app.prompts.contradiction_check import InvalidContradictionOutput
from app.prompts.contradiction_check import MODEL_NAME as CONTRADICTION_MODEL
from app.prompts.contradiction_check import RESPONSE_SCHEMA as CONTRADICTION_RESPONSE_SCHEMA
from app.prompts.contradiction_check import SYSTEM_PROMPT as CONTRADICTION_SYSTEM_PROMPT
from app.prompts.contradiction_check import build_contradiction_prompt
from app.prompts.contradiction_check import validate_response as validate_contradiction_response
from app.prompts.statement_extraction import InvalidExtractionOutput
from app.prompts.statement_extraction import MODEL_NAME as EXTRACTION_MODEL
from app.prompts.statement_extraction import RESPONSE_SCHEMA as EXTRACTION_RESPONSE_SCHEMA
from app.prompts.statement_extraction import SYSTEM_PROMPT as EXTRACTION_SYSTEM_PROMPT
from app.prompts.statement_extraction import build_extraction_prompt
from app.prompts.statement_extraction import validate_response as validate_extraction_response
from app.utils.audit_logger import log_action
from app.utils.embedding_client import search_similar_clauses
from app.utils.llm_client import LLMCallFailed, call_with_retry, get_genai_client
from app.voice.tts import synthesize_speech

CACHE_KEY = "negotiation_sim_default"
CACHE_TYPE = "negotiation_sim"
CACHE_TTL = timedelta(days=1)

AUDIO_OUTPUT_DIR = Path(__file__).resolve().parents[3] / "uploads" / "negotiation_sim_audio"


@dataclass
class Contradiction:
    claim: str
    claim_type: str
    clause_id: str
    section_number: Optional[str]
    clause_text: str
    explanation: str
    severity: str


@dataclass
class NegotiationSimResult:
    transcript: str
    contradiction_detected: bool
    contradictions: list[Contradiction] = field(default_factory=list)
    alert_text: Optional[str] = None
    audio_url: Optional[str] = None


async def extract_claims(transcript: str) -> list[dict]:
    """Falls back to an empty claim list on failure -- no claims to check
    is a safe, silent degradation, not a crash."""
    client = get_genai_client()
    prompt = build_extraction_prompt(transcript)

    async def _call():
        response = await client.aio.models.generate_content(
            model=EXTRACTION_MODEL, contents=prompt,
            config=genai_types.GenerateContentConfig(
                system_instruction=EXTRACTION_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=EXTRACTION_RESPONSE_SCHEMA,
                temperature=0.1,
            ),
        )
        data = json.loads(response.text)
        validate_extraction_response(data)
        return data

    try:
        result = await call_with_retry(_call)
        return result["claims"]
    except (LLMCallFailed, InvalidExtractionOutput, json.JSONDecodeError):
        return []


async def check_contradiction(claim_text: str, section_number: Optional[str], clause_text: str) -> dict:
    """Falls back to contradiction=False on failure -- per this module's
    precision-over-recall design, an LLM failure must never surface as a
    false positive alert."""
    client = get_genai_client()
    prompt = build_contradiction_prompt(claim_text, section_number or "n/a", clause_text)

    async def _call():
        response = await client.aio.models.generate_content(
            model=CONTRADICTION_MODEL, contents=prompt,
            config=genai_types.GenerateContentConfig(
                system_instruction=CONTRADICTION_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=CONTRADICTION_RESPONSE_SCHEMA,
                temperature=0.1,
            ),
        )
        data = json.loads(response.text)
        validate_contradiction_response(data)
        return data

    try:
        return await call_with_retry(_call)
    except (LLMCallFailed, InvalidContradictionOutput, json.JSONDecodeError):
        return {"contradiction": False, "explanation": "Check failed", "severity": "low"}


async def run_negotiation_sim(
    db: AsyncSession, transcript: str, contract_id: uuid.UUID
) -> NegotiationSimResult:
    claims = await extract_claims(transcript)

    contradictions: list[Contradiction] = []
    for claim in claims:
        try:
            matches = await search_similar_clauses(db, claim["claim_text"], contract_id, limit=1)
        except LLMCallFailed:
            matches = []
        if not matches:
            continue
        clause = matches[0]
        check = await check_contradiction(
            claim["claim_text"], clause.section_number, clause.text_content
        )
        if check["contradiction"]:
            contradictions.append(Contradiction(
                claim=claim["claim_text"], claim_type=claim["claim_type"],
                clause_id=str(clause.id), section_number=clause.section_number,
                clause_text=clause.text_content, explanation=check["explanation"],
                severity=check["severity"],
            ))

    # Most severe first -- the alert card and spoken alert lead with
    # whichever contradiction matters most, not just the first one found.
    severity_rank = {"high": 0, "medium": 1, "low": 2}
    contradictions.sort(key=lambda c: severity_rank.get(c.severity, 3))

    if contradictions:
        top = contradictions[0]
        alert_text = f"Contradiction detected. {top.explanation}"
    else:
        alert_text = "No contradictions detected in this conversation."

    audio_url = None
    AUDIO_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        audio_bytes = await synthesize_speech(alert_text)
        audio_filename = f"{uuid.uuid4()}.mp3"
        (AUDIO_OUTPUT_DIR / audio_filename).write_bytes(audio_bytes)
        audio_url = f"/api/v1/negotiation-sim/audio/{audio_filename}"
    except Exception:
        pass  # text-only degradation, same as briefing_engine.py

    result = NegotiationSimResult(
        transcript=transcript,
        contradiction_detected=bool(contradictions),
        contradictions=contradictions,
        alert_text=alert_text,
        audio_url=audio_url,
    )

    await log_action(
        db, entity_type="contract", entity_id=contract_id,
        action="contradiction_detected" if contradictions else "negotiation_sim_run",
        actor=ActorType.ai, reasoning=alert_text,
        citations=[{"clause_id": c.clause_id, "section": c.section_number} for c in contradictions],
    )

    return result


async def cache_negotiation_sim_result(db: AsyncSession, result: NegotiationSimResult) -> dict:
    """Writes result into the SAME demo_cache row demo_reset.py's hardcoded
    fallback uses -- see module docstring."""
    payload = {
        "transcript": result.transcript,
        "contradictions": [
            {
                "claim": c.claim,
                "actual_clause": {
                    "clause_id": c.clause_id, "section": c.section_number, "text": c.clause_text,
                },
                "explanation": c.explanation,
                "severity": c.severity,
            }
            for c in result.contradictions
        ],
        "alert_text": result.alert_text,
        "audio_url": result.audio_url,
        "cached": True,
    }
    now = datetime.now(timezone.utc)

    existing = (
        await db.execute(select(DemoCache).where(DemoCache.cache_key == CACHE_KEY))
    ).scalar_one_or_none()
    if existing:
        existing.response_data = payload
        existing.audio_path = result.audio_url or ""
        existing.generated_at = now
        existing.expires_at = now + CACHE_TTL
    else:
        db.add(DemoCache(
            id=uuid.uuid4(), cache_key=CACHE_KEY, cache_type=CACHE_TYPE,
            response_data=payload, audio_path=result.audio_url or "",
            generated_at=now, expires_at=now + CACHE_TTL,
        ))

    return payload
