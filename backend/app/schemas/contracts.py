"""Pydantic schemas for the contracts API: T-103's upload response, plus
T-115's status-poll and full-report responses."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.contract import ContractStatus


class ContractUploadResponse(BaseModel):
    contract_id: uuid.UUID
    filename: str
    status: ContractStatus


class ContractSummary(BaseModel):
    contract_id: uuid.UUID
    filename: str
    status: ContractStatus
    overall_risk_score: float | None = None
    vendor_name: str | None = None
    uploaded_at: datetime


class ClauseProgressItem(BaseModel):
    id: uuid.UUID
    section_number: str | None = None
    page: int
    category: str | None = None
    risk_tier: str | None = None
    preview: str | None = None


class ContractStatusProgress(BaseModel):
    total_clauses: int
    scored_clauses: int
    current_stage: str
    current_clause_title: str | None = None
    scored_items: list[ClauseProgressItem] = []
    activities: list[str] = []


class ContractStatusResponse(BaseModel):
    contract_id: uuid.UUID
    filename: str
    status: ContractStatus
    stage: ContractStatus
    progress: ContractStatusProgress | None = None


class TopDriver(BaseModel):
    clause_id: uuid.UUID
    category: str | None
    risk_tier: str
    summary: str | None
    # Optional, defaults to None so old seed-data top_drivers blobs (stored
    # without this field long before it existed) still validate unchanged.
    section_number: str | None = None


class ClauseReport(BaseModel):
    clause_id: uuid.UUID
    section_number: str | None
    page: int
    text: str
    category: str | None
    risk_tier: str
    explanation: str | None
    confidence: str | None


class ContractReportResponse(BaseModel):
    contract_id: uuid.UUID
    filename: str
    status: ContractStatus
    overall_risk_score: float | None = None
    top_drivers: list[TopDriver] = []
    clauses: list[ClauseReport] = []
    # No scored_at column exists on Contract yet (only uploaded_at) -- always
    # None until that's added. Schema changes are Hiruthik-only (CLAUDE.md),
    # flagged rather than worked around here.
    scored_at: datetime | None = None
