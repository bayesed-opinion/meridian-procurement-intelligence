from __future__ import annotations

from typing import Optional

import uuid
from datetime import datetime

from sqlalchemy import DECIMAL, Boolean, DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import uuid_pk


class Invoice(Base):
    """`invoices` -- extended per T-118 (folded into T-101): reconciliation
    columns + the vendor_id FK used by the Invoice Reconciliation Engine (T-120).
    """

    __tablename__ = "invoices"
    __table_args__ = (
        Index("idx_invoices_po_id", "po_id"),
        Index("idx_invoices_vendor_id", "vendor_id"),
        Index("idx_invoices_reconciled", "reconciled"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    po_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("purchase_orders.id"), nullable=False)
    amount: Mapped[float] = mapped_column(DECIMAL, nullable=False)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    matched: Mapped[bool] = mapped_column(Boolean, default=False)

    # --- T-118 reconciliation columns ---
    vendor_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"))
    po_value: Mapped[Optional[float]] = mapped_column(DECIMAL)
    payment_terms: Mapped[Optional[str]] = mapped_column(String)
    line_item_summary: Mapped[Optional[str]] = mapped_column(String)
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    mismatch_type: Mapped[Optional[str]] = mapped_column(String)
    mismatch_delta: Mapped[Optional[float]] = mapped_column(DECIMAL)
    reconciled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reconciled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    purchase_order: Mapped["PurchaseOrder"] = relationship(back_populates="invoices")
    risk_signals: Mapped[list["RiskSignal"]] = relationship(back_populates="invoice")
