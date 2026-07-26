from __future__ import annotations

import uuid

from sqlalchemy import CheckConstraint, Float, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import uuid_pk


class CollusionSignal(Base):
    """Derived pairwise output of backend/app/engines/collusion_engine.py (T-305).

    Note (T-207/T-305): raw bids used to compute this are read directly from
    data/generated/collusion_bids.json, not a `bids` table -- only the
    engine's derived signal rows land here.
    """

    __tablename__ = "collusion_signals"
    __table_args__ = (
        CheckConstraint("strength >= 0 AND strength <= 1", name="chk_strength"),
        Index("idx_collusion_signals_tender", "tender_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    vendor_a_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"), nullable=False)
    vendor_b_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"), nullable=False)
    signal_type: Mapped[str] = mapped_column(String, nullable=False)
    strength: Mapped[float] = mapped_column(Float, nullable=False)
    tender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenders.id"), nullable=False)

    tender: Mapped["Tender"] = relationship(back_populates="collusion_signals")
