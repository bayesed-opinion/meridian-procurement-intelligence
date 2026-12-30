"""T-212: POST /voice/query -- the actual endpoint. Glues together T-210
(stt.py), the intent router (voice/intent_router.py), and T-211 (tts.py),
then writes voice_sessions + audit_logs.
"""

import uuid
from pathlib import Path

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
from app.utils.audio_decode import decode_audio_file
from app.utils.audit_logger import log_action
from app.utils.uploads import MAX_AUDIO_BYTES, read_limited, require_audio
from app.voice.intent_router import route_voice_query
from app.voice.stt import transcribe_audio
from app.voice.tts import synthesize_speech

router = APIRouter()

AUDIO_RESPONSE_DIR = Path(settings.UPLOAD_DIR) / "voice_responses"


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
    context_id: str | None = Form(None),
    db: AsyncSession = Depends(get_db),
) -> VoiceQueryResponse:
    require_audio(audio)
    content = await read_limited(audio, MAX_AUDIO_BYTES)
    pcm_bytes, sample_rate = decode_audio_file(content)

    transcript_result = await transcribe_audio(pcm_bytes, sample_rate_hertz=sample_rate)
    transcript = transcript_result.transcript
    if not transcript.strip():
        raise HTTPException(status_code=422, detail="No speech detected in audio")

    parsed_context_id = None
    if context_id:
        try:
            parsed_context_id = uuid.UUID(context_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="context_id must be a valid UUID") from None

    result = await route_voice_query(db, transcript, context_type, parsed_context_id)

    session_id = uuid.uuid4()
    AUDIO_RESPONSE_DIR.mkdir(parents=True, exist_ok=True)
    audio_path = AUDIO_RESPONSE_DIR / f"{session_id}.mp3"
    audio_url = None

    try:
        audio_bytes = await synthesize_speech(result.response_text)
        if audio_bytes:
            audio_path.write_bytes(audio_bytes)
            audio_url = f"/api/v1/voice/audio/{session_id}"
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Voice synthesis failed (gracefully degraded to text): {e}")

    user_id = await _get_or_create_demo_user(db)
    try:
        voice_context = VoiceContext(context_type)
    except ValueError:
        voice_context = VoiceContext.dashboard

    db.add(VoiceSession(
        id=session_id, user_id=user_id, context_type=voice_context, context_id=parsed_context_id,
        transcript=transcript, intent=result.intent, response_text=result.response_text,
        audio_ref=str(audio_path) if audio_url else None, cited_entities=result.cited_entity_ids,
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


@router.get("/welcome")
async def get_welcome_message():
    """Returns the Dashboard welcome voice message."""
    text = "Welcome to Meridian Autonomous Procurement Governance. Continuous intelligence is active across pre-signature contracts, ghost PO watchlists, and vendor collusion networks. Your morning intelligence briefing is ready."
    session_id = uuid.uuid4()
    AUDIO_RESPONSE_DIR.mkdir(parents=True, exist_ok=True)
    audio_path = AUDIO_RESPONSE_DIR / f"welcome_{session_id}.mp3"
    
    try:
        audio_bytes = await synthesize_speech(text)
        if audio_bytes:
            audio_path.write_bytes(audio_bytes)
            return {
                "text": text,
                "audio_url": f"/api/v1/voice/welcome-audio/welcome_{session_id}.mp3"
            }
    except Exception:
        pass

    return {"text": text, "audio_url": None}


@router.get("/welcome-audio/{filename}")
async def get_welcome_audio(filename: str):
    if "/" in filename or "\\" in filename or not filename.endswith(".mp3"):
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = AUDIO_RESPONSE_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Audio not found")
    return FileResponse(str(path), media_type="audio/mpeg")
