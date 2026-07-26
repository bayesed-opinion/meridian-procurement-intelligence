from __future__ import annotations

from typing import Optional

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import ENUM, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import ContractStatus
from app.models.mixins import uuid_pk

contract_status_enum = ENUM(ContractStatus, name="contract_status")


class Contract(Base):
    __tablename__ = "contracts"
    __table_args__ = (
        CheckConstraint("overall_risk_score >= 0 AND overall_risk_score <= 100", name="chk_overall_risk"),
        Index("idx_contracts_status", "status"),
        Index("idx_contracts_project", "project_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    vendor_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"))
    filename: Mapped[str] = mapped_column(String, nullable=False)
    file_path: Mapped[Optional[str]] = mapped_column(String)
    status: Mapped[ContractStatus] = mapped_column(contract_status_enum, nullable=False)
    overall_risk_score: Mapped[Optional[float]] = mapped_column(Float)
    top_drivers: Mapped[Optional[dict]] = mapped_column(JSONB)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    raw_text_ref: Mapped[Optional[str]] = mapped_column(Text)

    project: Mapped["Project"] = relationship(back_populates="contracts")
    vendor: Mapped["Vendor"] = relationship(back_populates="contracts")
    clauses: Mapped[list["Clause"]] = relationship(back_populates="contract")
    risk_signals: Mapped[list["RiskSignal"]] = relationship(back_populates="contract")
