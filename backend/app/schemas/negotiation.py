"""Pydantic request/response schemas for /negotiation-sim routes (T-301)."""

import uuid

from pydantic import BaseModel


class NegotiationSimRunRequest(BaseModel):
    vendor_audio: str  # base64-encoded audio, per the ticket's own request shape
    contract_id: uuid.UUID


class AlertCard(BaseModel):
    claim: str
    contract_says: str
    section_number: str | None = None
    explanation: str
    severity: str


class Citation(BaseModel):
    clause_id: str
    section_number: str | None = None


class NegotiationSimRunResponse(BaseModel):
    transcript: str
    contradiction_detected: bool
    alert_card: AlertCard | None = None
    citation: Citation | None = None
    audio_url: str | None = None
