"""Pydantic request/response schemas for /negotiation-sim routes (T-301)."""

import uuid
from typing import Optional

from pydantic import BaseModel


class NegotiationSimRunRequest(BaseModel):
    vendor_audio: str  # base64-encoded audio, per the ticket's own request shape
    contract_id: uuid.UUID


class AlertCard(BaseModel):
    claim: str
    contract_says: str
    section_number: Optional[str] = None
    explanation: str
    severity: str


class Citation(BaseModel):
    clause_id: str
    section_number: Optional[str] = None


class NegotiationSimRunResponse(BaseModel):
    transcript: str
    contradiction_detected: bool
    alert_card: Optional[AlertCard] = None
    citation: Optional[Citation] = None
    audio_url: Optional[str] = None
