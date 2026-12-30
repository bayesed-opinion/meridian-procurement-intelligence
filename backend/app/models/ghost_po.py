import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class GhostPOScore(Base):
    __tablename__ = "ghost_po_scores"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    po_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("purchase_orders.id"))
    risk_score: Mapped[float] = mapped_column(Float)
    driving_signals: Mapped[dict] = mapped_column(JSONB)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    __table_args__ = (
        CheckConstraint("risk_score >= 0 AND risk_score <= 100", name="check_ghost_po_risk_score"),
        Index("idx_ghost_po_scores_po_id", "po_id"),
        Index("idx_ghost_po_scores_risk", "risk_score", postgresql_ops={"risk_score": "DESC"}),
    )
