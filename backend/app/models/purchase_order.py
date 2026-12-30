import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"))
    vendor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"))
    category: Mapped[str] = mapped_column(String)
    value: Mapped[float] = mapped_column(Numeric)
    order_date: Mapped[date] = mapped_column(Date)
    expected_delivery_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String)

    __table_args__ = (
        Index("idx_purchase_orders_vendor", "vendor_id"),
    )

class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    po_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("purchase_orders.id"))
    vendor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"))
    amount: Mapped[float] = mapped_column(Numeric)
    po_value: Mapped[float] = mapped_column(Numeric)
    payment_terms: Mapped[str] = mapped_column(String)
    line_item_summary: Mapped[str] = mapped_column(Text)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    matched: Mapped[bool] = mapped_column(Boolean)
    mismatch_type: Mapped[str] = mapped_column(String, nullable=True) # 'amount_overage', 'late_submission', 'terms_mismatch'
    mismatch_delta: Mapped[float] = mapped_column(Numeric, nullable=True)
    reconciled: Mapped[bool] = mapped_column(Boolean, default=False)
    reconciled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_invoices_po_id", "po_id"),
        Index("idx_invoices_vendor_id", "vendor_id"),
        Index("idx_invoices_reconciled", "reconciled"),
    )
