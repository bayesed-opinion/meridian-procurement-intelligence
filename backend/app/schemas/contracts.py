"""Pydantic schemas for the T-103 document upload API (POST /contracts/upload)."""

from __future__ import annotations

import uuid

from pydantic import BaseModel

from app.models.contract import ContractStatus


class ContractUploadResponse(BaseModel):
    contract_id: uuid.UUID
    filename: str
    status: ContractStatus
