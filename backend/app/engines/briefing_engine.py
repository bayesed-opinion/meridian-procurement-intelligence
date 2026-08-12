"""
T-302 — Dashboard Briefing Engine
====================================
Real generator behind the dashboard_summary demo_cache row.
scripts/demo_reset.py already pre-caches a HARDCODED placeholder under
cache_key="dashboard_summary" (cache_type="dashboard") with a fixed text
string and a made-up audio_url that doesn't correspond to a real file --
that's the safety-net fallback, not a bug to remove. This engine computes
the same shape from real data (real card counts, real top-N ghost_po_scores,
a real LLM-generated briefing, real synthesized audio) and overwrites that
same cache row -- api/dashboard.py's GET /dashboard reads whichever version
is there, live-generated or the hardcoded fallback if this hasn't run yet.

cards/briefing shape matches demo_reset.py's dashboard_payload exactly:
{
  "cards": {"contracts_pending": int, "po_watchlist_count": int,
            "vendor_decisions_pending": int, "high_risk_signals": int},
  "briefing": {"text": str, "audio_url": str|None, "generated_at": iso str}
}

Called from two places: scripts/generate_briefing.py (standalone CLI /
pre-cache regeneration) and api/dashboard.py (live on a cache miss) --
same function, not two implementations.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import google.genai.types as genai_types
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contract import Contract, ContractStatus
from app.models.demo_cache import DemoCache
from app.models.ghost_po import GhostPOScore
from app.models.purchase_order import PurchaseOrder
from app.models.risk_signal import RiskSignal, SeverityLevel
from app.models.tender import Tender
from app.models.vendor import Vendor
from app.prompts.briefing import (
    MODEL_NAME,
    RESPONSE_SCHEMA,
    SYSTEM_PROMPT,
    InvalidBriefingOutput,
    build_briefing_prompt,
    validate_response,
)
from app.utils.llm_client import LLMCallFailed, call_with_retry, get_genai_client
from app.voice.tts import synthesize_speech

CACHE_KEY = "dashboard_summary"
CACHE_TYPE = "dashboard"
# 24h was too long for demo/QA use -- testers reopening the app minutes
# apart got byte-identical briefings and assumed it was frozen/broken.
# 30 min still bounds Gemini+TTS cost but regenerates within a normal
# testing session.
CACHE_TTL = timedelta(minutes=30)

# "Watchlist" = flagged, not just "has any score at all" -- the engine
# scores every PO project-wide (see ghostpo_engine.py), so without a
# threshold this count would just be "total POs", which isn't what a card
# labeled "POs flagged for review" means. 50/100 is the halfway point on
# the engine's own 0-100 scale -- a defensible "above average risk" cutoff
# absent a spec-defined one.
WATCHLIST_RISK_THRESHOLD = 50.0

TOP_N_FOR_BRIEFING = 3

AUDIO_OUTPUT_DIR = Path(__file__).resolve().parents[3] / "uploads" / "briefing_audio"


async def _compute_cards(db: AsyncSession) -> dict:
    contracts_pending = (
        await db.execute(
            select(func.count()).select_from(Contract).where(
                Contract.status.not_in([ContractStatus.scored, ContractStatus.error])
            )
        )
    ).scalar_one()

    po_watchlist_count = (
        await db.execute(
            select(func.count()).select_from(GhostPOScore).where(
                GhostPOScore.risk_score >= WATCHLIST_RISK_THRESHOLD
            )
        )
    ).scalar_one()

    vendor_decisions_pending = (
        await db.execute(
            select(func.count()).select_from(Tender).where(Tender.status == "evaluation")
        )
    ).scalar_one()

    high_risk_signals = (
        await db.execute(
            select(func.count()).select_from(RiskSignal).where(
                RiskSignal.severity == SeverityLevel.high
            )
        )
    ).scalar_one()

    return {
        "contracts_pending": contracts_pending,
        "po_watchlist_count": po_watchlist_count,
        "vendor_decisions_pending": vendor_decisions_pending,
        "high_risk_signals": high_risk_signals,
    }


async def _top_pos_for_briefing(db: AsyncSession, limit: int) -> list[dict]:
    rows = (
        await db.execute(
            select(GhostPOScore, PurchaseOrder, Vendor)
            .join(PurchaseOrder, GhostPOScore.po_id == PurchaseOrder.id)
            .join(Vendor, PurchaseOrder.vendor_id == Vendor.id)
            .where(GhostPOScore.risk_score >= WATCHLIST_RISK_THRESHOLD)
            .order_by(GhostPOScore.risk_score.desc())
            .limit(limit)
        )
    ).all()

    top_pos = []
    for score_row, po_row, vendor_row in rows:
        signals = score_row.driving_signals or []
        # driving_signals is a list of {type, description, score_contribution, ...}
        # (see ghostpo_engine.py) -- pick the single highest-contribution one
        # as "the" reason, per the briefing prompt's instruction to cite one
        # signal per PO, not enumerate all of them.
        top_signal = "an elevated overall risk score"
        if isinstance(signals, list) and signals:
            best = max(signals, key=lambda s: s.get("score_contribution", 0))
            top_signal = best.get("description", top_signal)
        top_pos.append({
            "po_id": str(po_row.id),
            "vendor_name": vendor_row.name,
            "risk_score": round(float(score_row.risk_score)),
            "top_signal": top_signal,
        })
    return top_pos


async def _generate_briefing_text(top_pos: list[dict], cards: dict) -> str:
    data = {
        "po_count": len(top_pos),
        "top_pos": top_pos,
        "contracts_pending": cards["contracts_pending"],
        "vendor_decisions_pending": cards["vendor_decisions_pending"],
    }
    client = get_genai_client()
    prompt = build_briefing_prompt(json.dumps(data))

    async def _call():
        response = await client.aio.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=RESPONSE_SCHEMA,
                temperature=0.2,
            ),
        )
        parsed = json.loads(response.text)
        validate_response(parsed)
        return parsed

    try:
        result = await call_with_retry(_call)
        return result["briefing_text"]
    except (LLMCallFailed, InvalidBriefingOutput, json.JSONDecodeError):
        # Template fallback, not a crash -- still cites real numbers, just
        # without natural-language polish.
        if not top_pos:
            return "Good morning. Nothing needs attention today."
        names = ", ".join(f"{po['vendor_name']} ({po['risk_score']}% risk)" for po in top_pos)
        return f"Good morning. {len(top_pos)} purchase order(s) need attention today: {names}."


async def generate_and_cache_briefing(db: AsyncSession) -> dict:
    """The whole T-302 pipeline: compute cards, pick top-N risky POs, generate
    briefing text, synthesize audio, write to demo_cache under the same
    cache_key demo_reset.py's hardcoded fallback uses. Returns the cached
    payload shape ({cards, briefing})."""
    cards = await _compute_cards(db)
    top_pos = await _top_pos_for_briefing(db, TOP_N_FOR_BRIEFING)
    briefing_text = await _generate_briefing_text(top_pos, cards)

    now = datetime.now(timezone.utc)
    AUDIO_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    audio_filename = f"{uuid.uuid4()}.mp3"
    audio_path = AUDIO_OUTPUT_DIR / audio_filename
    try:
        audio_bytes = await synthesize_speech(briefing_text)
        audio_path.write_bytes(audio_bytes)
        audio_url = f"/api/v1/dashboard/briefing-audio/{audio_filename}"
    except Exception:
        # Text-only degradation (matches the ticket's own "if voice cut,
        # text-only briefing" contingency) -- a TTS failure must not take
        # down the whole dashboard endpoint.
        audio_url = None

    payload = {
        "cards": cards,
        "briefing": {
            "text": briefing_text,
            "audio_url": audio_url,
            "generated_at": now.isoformat(),
        },
    }

    existing = (
        await db.execute(select(DemoCache).where(DemoCache.cache_key == CACHE_KEY))
    ).scalar_one_or_none()
    if existing:
        existing.response_data = payload
        existing.audio_path = audio_url or ""
        existing.generated_at = now
        existing.expires_at = now + CACHE_TTL
    else:
        db.add(DemoCache(
            id=uuid.uuid4(), cache_key=CACHE_KEY, cache_type=CACHE_TYPE,
            response_data=payload, audio_path=audio_url or "",
            generated_at=now, expires_at=now + CACHE_TTL,
        ))

    return payload
