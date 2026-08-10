"""T-301: POST /negotiation-sim/run -- accepts {vendor_audio: base64,
contract_id: uuid} per the ticket's own request shape, glues together
STT (T-210) and the negotiation engine (extraction -> similarity search ->
contradiction check), and returns {transcript, contradiction_detected,
alert_card, citation}.
"""

import base64
import binascii

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.engines.negotiation_engine import (
    AUDIO_OUTPUT_DIR,
    cache_negotiation_sim_result,
    run_negotiation_sim,
)
from app.schemas.negotiation import (
    AlertCard,
    Citation,
    NegotiationSimRunRequest,
    NegotiationSimRunResponse,
)
from app.utils.audio_decode import decode_audio_file
from app.voice.stt import transcribe_audio

router = APIRouter()


@router.post("/run", response_model=NegotiationSimRunResponse)
async def run_negotiation_sim_endpoint(
    payload: NegotiationSimRunRequest, db: AsyncSession = Depends(get_db)
) -> NegotiationSimRunResponse:
    try:
        content = base64.b64decode(payload.vendor_audio, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=400, detail="vendor_audio must be valid base64")

    pcm_bytes, sample_rate = decode_audio_file(content)
    transcript_result = await transcribe_audio(pcm_bytes, sample_rate_hertz=sample_rate)
    transcript = transcript_result.transcript
    if not transcript.strip():
        raise HTTPException(status_code=422, detail="No speech detected in audio")

    result = await run_negotiation_sim(db, transcript, payload.contract_id)
    await cache_negotiation_sim_result(db, result)
    await db.commit()

    alert_card = None
    citation = None
    if result.contradictions:
        top = result.contradictions[0]  # already sorted most-severe-first
        alert_card = AlertCard(
            claim=top.claim, contract_says=top.clause_text, section_number=top.section_number,
            explanation=top.explanation, severity=top.severity,
        )
        citation = Citation(clause_id=top.clause_id, section_number=top.section_number)

    return NegotiationSimRunResponse(
        transcript=transcript, contradiction_detected=result.contradiction_detected,
        alert_card=alert_card, citation=citation, audio_url=result.audio_url,
    )

@router.get("/cached")
async def get_cached_negotiation_sim(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    from app.models.demo_cache import DemoCache
    from datetime import datetime, timezone
    
    cached = (
        await db.execute(select(DemoCache).where(DemoCache.cache_key == "negotiation_sim_default"))
    ).scalar_one_or_none()
    
    if cached is not None and cached.expires_at > datetime.now(timezone.utc):
        return cached.response_data
    raise HTTPException(status_code=404, detail="No cached negotiation simulation found")


@router.get("/audio/{filename}")
async def get_negotiation_sim_audio(filename: str):
    if "/" in filename or "\\" in filename or not filename.endswith(".mp3"):
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = AUDIO_OUTPUT_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Audio not found")
    return FileResponse(str(path), media_type="audio/mpeg")
