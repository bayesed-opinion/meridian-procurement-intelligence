import uuid

from sqlalchemy import CheckConstraint, Float, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class CollusionSignal(Base):
    __tablename__ = "collusion_signals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vendor_a_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"))
    vendor_b_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"))
    signal_type: Mapped[str] = mapped_column(String)
    strength: Mapped[float] = mapped_column(Float)
    tender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenders.id"))

    __table_args__ = (
        CheckConstraint("strength >= 0 AND strength <= 1", name="check_collusion_strength"),
        Index("idx_collusion_signals_tender", "tender_id"),
    )
