"""T-302: GET /dashboard -- cache-first (AC: <300ms when cached), falls
back to live generation on a cold/expired cache, same pattern as
api/ghostpo.py's GET /watchlist. See scripts/generate_briefing.py for the
actual generation logic -- this endpoint is a thin cache-read wrapper
around it, not a second implementation.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.engines.briefing_engine import AUDIO_OUTPUT_DIR, CACHE_KEY, generate_and_cache_briefing
from app.models.demo_cache import DemoCache

router = APIRouter()


@router.get("/")
async def get_dashboard(db: AsyncSession = Depends(get_db)):
    cached = (
        await db.execute(select(DemoCache).where(DemoCache.cache_key == CACHE_KEY))
    ).scalar_one_or_none()

    if cached is not None and cached.expires_at > datetime.now(timezone.utc):
        return cached.response_data

    # Cache miss or expired -- generate live. This path does NOT hit the
    # <300ms AC (that's specifically for the cached path); a cold dashboard
    # load pays the real LLM+TTS cost once, then every request after is fast.
    payload = await generate_and_cache_briefing(db)
    await db.commit()
    return payload


@router.get("/briefing-audio/{filename}")
async def get_briefing_audio(filename: str):
    # filename comes from our own generated audio_url, always a bare
    # "<uuid>.mp3" -- reject anything else rather than resolve it against
    # the filesystem, since this is a path segment an attacker could set.
    if "/" in filename or "\\" in filename or not filename.endswith(".mp3"):
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = AUDIO_OUTPUT_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Audio not found")
    return FileResponse(str(path), media_type="audio/mpeg")
