from __future__ import annotations

from typing import Optional

import uuid
from datetime import date

from sqlalchemy import DECIMAL, Date, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import uuid_pk


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    __table_args__ = (Index("idx_purchase_orders_vendor", "vendor_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    vendor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String)
    value: Mapped[float] = mapped_column(DECIMAL, nullable=False)
    order_date: Mapped[Optional[date]] = mapped_column(Date)
    expected_delivery_date: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="purchase_orders")
    vendor: Mapped["Vendor"] = relationship(back_populates="purchase_orders")
    invoices: Mapped[list["Invoice"]] = relationship(back_populates="purchase_order")
    ghost_po_scores: Mapped[list["GhostPOScore"]] = relationship(back_populates="purchase_order")
