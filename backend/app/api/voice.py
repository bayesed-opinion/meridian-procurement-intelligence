"""T-212: POST /voice/query -- the actual endpoint. Glues together T-210
(stt.py), the intent router (voice/intent_router.py), and T-211 (tts.py),
then writes voice_sessions + audit_logs.
"""

import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.constants import DEMO_USER_ID
from app.database import get_db
from app.models.audit_log import ActorType
from app.models.user import User
from app.models.voice_session import VoiceContext, VoiceSession
from app.schemas.voice import VoiceQueryResponse
from app.utils.audit_logger import log_action
from app.voice.intent_router import route_voice_query
from app.voice.stt import transcribe_audio
from app.voice.tts import synthesize_speech

router = APIRouter()

AUDIO_RESPONSE_DIR = Path(settings.UPLOAD_DIR) / "voice_responses"


def _decode_uploaded_audio(content: bytes) -> tuple[bytes, int]:
    """
    Decode an uploaded audio file into raw LINEAR16 PCM bytes + its native
    sample rate -- stt.transcribe_audio() takes raw PCM + an explicit rate,
    it doesn't parse file containers itself (see its own docstring).

    Uses soundfile/libsndfile, which reliably handles WAV (what every test
    in this codebase, and a browser MediaRecorder configured for audio/wav,
    produces). It does NOT reliably handle WebM/Opus, which is
    MediaRecorder's default in most browsers if not configured otherwise --
    T-213 (mic UI, not yet built) needs to either request audio/wav
    explicitly or this function needs a real container decoder added later.
    Flagging now rather than silently assuming the happy path.
    """
    import io

    import numpy as np
    import soundfile as sf

    try:
        data, sr = sf.read(io.BytesIO(content), dtype="int16")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not decode audio: {exc}")
    if data.ndim > 1:
        data = data[:, 0]
    return data.astype(np.int16).tobytes(), sr


async def _get_or_create_demo_user(db: AsyncSession) -> uuid.UUID:
    """Same get-or-create pattern as contracts.py's _get_or_create_demo_project
    -- keeps this endpoint usable standalone before/without the seed script
    having run."""
    result = await db.execute(select(User).where(User.id == DEMO_USER_ID))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(id=DEMO_USER_ID, name="Demo User", email="demo-voice@meridian.ai",
                     role="procurement_manager")
        db.add(user)
        await db.flush()
    return user.id


@router.post("/query", response_model=VoiceQueryResponse)
async def query_voice(
    audio: UploadFile = File(...),
    context_type: str = Form(...),
    context_id: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
) -> VoiceQueryResponse:
    content = await audio.read()
    pcm_bytes, sample_rate = _decode_uploaded_audio(content)

    transcript_result = await transcribe_audio(pcm_bytes, sample_rate_hertz=sample_rate)
    transcript = transcript_result.transcript
    if not transcript.strip():
        raise HTTPException(status_code=422, detail="No speech detected in audio")

    parsed_context_id = None
    if context_id:
        try:
            parsed_context_id = uuid.UUID(context_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="context_id must be a valid UUID")

    result = await route_voice_query(db, transcript, context_type, parsed_context_id)

    audio_bytes = await synthesize_speech(result.response_text)
    session_id = uuid.uuid4()
    AUDIO_RESPONSE_DIR.mkdir(parents=True, exist_ok=True)
    audio_path = AUDIO_RESPONSE_DIR / f"{session_id}.mp3"
    audio_path.write_bytes(audio_bytes)
    audio_url = f"/api/v1/voice/audio/{session_id}"

    user_id = await _get_or_create_demo_user(db)
    try:
        voice_context = VoiceContext(context_type)
    except ValueError:
        voice_context = VoiceContext.dashboard

    db.add(VoiceSession(
        id=session_id, user_id=user_id, context_type=voice_context, context_id=parsed_context_id,
        transcript=transcript, intent=result.intent, response_text=result.response_text,
        audio_ref=str(audio_path), cited_entities=result.cited_entity_ids,
    ))
    await log_action(
        db, entity_type="voice_session", entity_id=session_id, action="voice_query_processed",
        actor=ActorType.ai, reasoning=result.response_text,
        citations=[{"entity_id": eid} for eid in result.cited_entity_ids],
    )
    await db.commit()

    return VoiceQueryResponse(
        transcript=transcript, intent=result.intent, response_text=result.response_text,
        audio_url=audio_url, citations=result.cited_entity_ids,
    )


@router.get("/audio/{session_id}")
async def get_voice_audio(session_id: uuid.UUID):
    path = AUDIO_RESPONSE_DIR / f"{session_id}.mp3"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Audio not found")
    return FileResponse(str(path), media_type="audio/mpeg")
