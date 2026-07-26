from __future__ import annotations

from typing import Optional

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import uuid_pk


class GhostPOScore(Base):
    __tablename__ = "ghost_po_scores"
    __table_args__ = (
        CheckConstraint("risk_score >= 0 AND risk_score <= 100", name="chk_risk_range"),
        UniqueConstraint("po_id", "computed_at", name="uq_ghost_po"),
        Index("idx_ghost_po_scores_po_id", "po_id"),
        Index("idx_ghost_po_scores_risk", "risk_score"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    po_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("purchase_orders.id"), nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    driving_signals: Mapped[Optional[dict]] = mapped_column(JSONB)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    purchase_order: Mapped["PurchaseOrder"] = relationship(back_populates="ghost_po_scores")
