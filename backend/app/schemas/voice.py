"""Pydantic request/response schemas for /voice routes (T-212)."""

from typing import Optional

from pydantic import BaseModel


class VoiceQueryResponse(BaseModel):
    transcript: str
    intent: str
    response_text: str
    audio_url: Optional[str] = None
    citations: list[str] = []
