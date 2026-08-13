"""T-302: GET /dashboard -- cache-first (AC: <300ms when cached), falls
back to live generation on a cold/expired cache, same pattern as
api/ghostpo.py's GET /watchlist. See scripts/generate_briefing.py for the
actual generation logic -- this endpoint is a thin cache-read wrapper
around it, not a second implementation.
"""

import asyncio
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db, async_session
from app.engines.briefing_engine import AUDIO_OUTPUT_DIR, CACHE_KEY, generate_and_cache_briefing
from app.models.demo_cache import DemoCache

router = APIRouter()
logger = logging.getLogger(__name__)

# Track whether a background refresh is already running so we don't
# pile up duplicate LLM+TTS calls from rapid-fire dashboard loads.
_refresh_in_progress = False


async def _background_refresh():
    """Run the full LLM+TTS briefing pipeline in the background."""
    global _refresh_in_progress
    if _refresh_in_progress:
        return
    _refresh_in_progress = True
    try:
        async with async_session() as db:
            await generate_and_cache_briefing(db)
            await db.commit()
        logger.info("Background dashboard briefing refresh completed.")
    except Exception:
        logger.exception("Background dashboard briefing refresh failed.")
    finally:
        _refresh_in_progress = False


@router.get("/")
async def get_dashboard(db: AsyncSession = Depends(get_db)):
    cached = (
        await db.execute(select(DemoCache).where(DemoCache.cache_key == CACHE_KEY))
    ).scalar_one_or_none()

    if cached is not None and cached.expires_at > datetime.now(timezone.utc):
        # Fresh cache — return immediately.
        return cached.response_data

    if cached is not None:
        # Stale cache — return it instantly but kick off a background
        # refresh so the *next* load gets fresh data. This avoids the
        # 2-3 minute wait that blocks the entire dashboard on a cold hit.
        asyncio.create_task(_background_refresh())
        return cached.response_data

    # No cache at all (very first load ever) — we have no choice but to
    # generate synchronously. This only happens once in the service's
    # lifetime (or after a database wipe).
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
