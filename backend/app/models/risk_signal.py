from __future__ import annotations

from typing import Optional

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import ENUM, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import RiskSourceType, SeverityLevel
from app.models.mixins import uuid_pk

risk_source_type_enum = ENUM(RiskSourceType, name="risk_source_type")
severity_level_enum = ENUM(SeverityLevel, name="severity_level")


class RiskSignal(Base):
    """The join every engine reads (Ghost PO, Vendor, Negotiation Sim) --
    `clause_id` FK is the citation chain root. `invoice_id` added per T-118
    (folded into T-101); `risk_source_type` includes 'invoice'.
    """

    __tablename__ = "risk_signals"
    __table_args__ = (
        UniqueConstraint(
            "source_type", "clause_id", "vendor_history_id", "po_id", name="uq_risk_signal"
        ),
        Index("idx_risk_signals_vendor_id", "vendor_id"),
        Index("idx_risk_signals_contract_id", "contract_id"),
        Index("idx_risk_signals_source_type", "source_type"),
        Index("idx_risk_signals_invoice", "invoice_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    source_type: Mapped[RiskSourceType] = mapped_column(risk_source_type_enum, nullable=False)
    clause_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("clauses.id"))
    vendor_history_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("vendor_history.id"))
    po_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("purchase_orders.id"))
    vendor_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"))
    contract_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("contracts.id"))
    invoice_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("invoices.id"))
    signal_type: Mapped[str] = mapped_column(String, nullable=False)
    severity: Mapped[SeverityLevel] = mapped_column(severity_level_enum, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    clause: Mapped["Clause"] = relationship(back_populates="risk_signals")
    contract: Mapped["Contract"] = relationship(back_populates="risk_signals")
    invoice: Mapped["Invoice"] = relationship(back_populates="risk_signals")
