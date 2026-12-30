import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class VendorScore(Base):
    __tablename__ = "vendor_scores"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vendor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"))
    tender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenders.id"))
    criterion: Mapped[str] = mapped_column(String)
    score: Mapped[float] = mapped_column(Float)
    reasoning: Mapped[str] = mapped_column(Text)
    cited_clause_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("clauses.id"), nullable=True)

    __table_args__ = (
        CheckConstraint("score >= 0 AND score <= 2", name="check_vendor_score"),
        UniqueConstraint("vendor_id", "tender_id", "criterion", name="uq_vendor_scores"),
        Index("idx_vendor_scores_tender", "tender_id", "vendor_id"),
        Index("idx_vendor_scores_clause", "cited_clause_id", postgresql_where="cited_clause_id IS NOT NULL"),
    )

class Counterfactual(Base):
    __tablename__ = "counterfactuals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenders.id"))
    winning_vendor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"))
    losing_vendor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"))
    flipping_criterion: Mapped[str] = mapped_column(String)
    required_delta: Mapped[float] = mapped_column(Float)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    __table_args__ = (
        CheckConstraint("winning_vendor_id != losing_vendor_id", name="check_counterfactual_vendors"),
    )
