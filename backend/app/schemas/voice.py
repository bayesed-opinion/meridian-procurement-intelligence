"""Pydantic request/response schemas for /voice routes (T-212)."""


from pydantic import BaseModel


class VoiceQueryResponse(BaseModel):
    transcript: str
    intent: str
    response_text: str
    audio_url: str | None = None
    citations: list[str] = []
