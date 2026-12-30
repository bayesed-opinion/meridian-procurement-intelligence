"""Risk Signal model — unified risk source linking clauses, vendors, POs, invoices."""

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.contract import Contract


class RiskSourceType(str, enum.Enum):
    clause = "clause"
    vendor_history = "vendor_history"
    po = "po"
    invoice = "invoice"


class SeverityLevel(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class RiskSignal(Base):
    __tablename__ = "risk_signals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_type: Mapped[RiskSourceType] = mapped_column(SAEnum(RiskSourceType, name="risk_source_type"))
    clause_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("clauses.id"), nullable=True)
    vendor_history_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("vendor_history.id"), nullable=True)
    po_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("purchase_orders.id"), nullable=True)
    vendor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"), nullable=True)
    contract_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("contracts.id"), nullable=True)
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=True)
    signal_type: Mapped[str] = mapped_column(String)
    severity: Mapped[SeverityLevel] = mapped_column(SAEnum(SeverityLevel, name="severity_level"))
    description: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    contract: Mapped[Optional["Contract"]] = relationship(
        "Contract", back_populates="risk_signals", foreign_keys=[contract_id]
    )

    __table_args__ = (
        Index("idx_risk_signals_vendor_id", "vendor_id"),
        Index("idx_risk_signals_contract_id", "contract_id"),
        Index("idx_risk_signals_source_type", "source_type"),
        Index("idx_risk_signals_invoice", "invoice_id"),
    )
