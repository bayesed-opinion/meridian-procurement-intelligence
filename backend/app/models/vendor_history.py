from __future__ import annotations

from typing import Optional

import uuid

from sqlalchemy import DECIMAL, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import uuid_pk


class VendorHistory(Base):
    __tablename__ = "vendor_history"

    id: Mapped[uuid.UUID] = uuid_pk()
    vendor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String)
    late_delivery_rate: Mapped[Optional[float]] = mapped_column(Float)
    dispute_count: Mapped[Optional[int]] = mapped_column(Integer)
    avg_order_value: Mapped[Optional[float]] = mapped_column(DECIMAL)
    price_volatility_index: Mapped[Optional[float]] = mapped_column(Float)

    vendor: Mapped["Vendor"] = relationship(back_populates="vendor_history")
