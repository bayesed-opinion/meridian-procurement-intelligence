"""Pydantic schemas for the contracts API: T-103's upload response, plus
T-115's status-poll and full-report responses."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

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
    overall_risk_score: Optional[float] = None
    vendor_name: Optional[str] = None
    uploaded_at: datetime


class ClauseProgressItem(BaseModel):
    id: uuid.UUID
    section_number: Optional[str] = None
    page: int
    category: Optional[str] = None
    risk_tier: Optional[str] = None
    preview: Optional[str] = None


class ContractStatusProgress(BaseModel):
    total_clauses: int
    scored_clauses: int
    current_stage: str
    current_clause_title: Optional[str] = None
    scored_items: list[ClauseProgressItem] = []
    activities: list[str] = []


class ContractStatusResponse(BaseModel):
    contract_id: uuid.UUID
    filename: str
    status: ContractStatus
    stage: ContractStatus
    progress: Optional[ContractStatusProgress] = None


class TopDriver(BaseModel):
    clause_id: uuid.UUID
    category: Optional[str]
    risk_tier: str
    summary: Optional[str]
    # Optional, defaults to None so old seed-data top_drivers blobs (stored
    # without this field long before it existed) still validate unchanged.
    section_number: Optional[str] = None


class ClauseReport(BaseModel):
    clause_id: uuid.UUID
    section_number: Optional[str]
    page: int
    text: str
    category: Optional[str]
    risk_tier: str
    explanation: Optional[str]
    confidence: Optional[str]


class ContractReportResponse(BaseModel):
    contract_id: uuid.UUID
    filename: str
    status: ContractStatus
    overall_risk_score: Optional[float] = None
    top_drivers: list[TopDriver] = []
    clauses: list[ClauseReport] = []
    # No scored_at column exists on Contract yet (only uploaded_at) -- always
    # None until that's added. Schema changes are Hiruthik-only (CLAUDE.md),
    # flagged rather than worked around here.
    scored_at: Optional[datetime] = None
