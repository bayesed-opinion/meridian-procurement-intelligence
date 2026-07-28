"""Contract model — core entity for document analysis."""

import uuid
import enum
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Text, Float, ForeignKey, DateTime, func, CheckConstraint, Index, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.models.base import Base


class ContractStatus(str, enum.Enum):
    uploading = "uploading"
    processing = "processing"
    extracting = "extracting"
    segmenting = "segmenting"
    scoring = "scoring"
    scored = "scored"
    error = "error"


class Contract(Base):
    __tablename__ = "contracts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"))
    vendor_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"), nullable=True)
    filename: Mapped[str] = mapped_column(String)
    file_path: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    status: Mapped[ContractStatus] = mapped_column(
        SAEnum(ContractStatus, name="contract_status"),
        default=ContractStatus.uploading
    )
    overall_risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    top_drivers: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    raw_text_ref: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    clauses: Mapped[List["Clause"]] = relationship("Clause", back_populates="contract", lazy="selectin")
    risk_signals: Mapped[List["RiskSignal"]] = relationship(
        "RiskSignal", back_populates="contract", foreign_keys="RiskSignal.contract_id", lazy="selectin"
    )

    __table_args__ = (
        CheckConstraint(
            "overall_risk_score IS NULL OR (overall_risk_score >= 0 AND overall_risk_score <= 100)",
            name="chk_overall_risk_score"
        ),
        Index("idx_contracts_status", "status"),
        Index("idx_contracts_project", "project_id"),
    )
