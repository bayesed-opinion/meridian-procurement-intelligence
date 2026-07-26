from __future__ import annotations

from typing import Optional

import uuid

from sqlalchemy import CheckConstraint, Float, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import uuid_pk


class VendorScore(Base):
    __tablename__ = "vendor_scores"
    __table_args__ = (
        CheckConstraint("score >= 0 AND score <= 2", name="chk_score_range"),
        UniqueConstraint("vendor_id", "tender_id", "criterion", name="uq_vendor_criterion"),
        Index("idx_vendor_scores_tender", "tender_id", "vendor_id"),
        Index(
            "idx_vendor_scores_clause",
            "cited_clause_id",
            postgresql_where="cited_clause_id IS NOT NULL",
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    vendor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"), nullable=False)
    tender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenders.id"), nullable=False)
    criterion: Mapped[str] = mapped_column(String, nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    reasoning: Mapped[Optional[str]] = mapped_column(Text)
    cited_clause_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("clauses.id"))

    tender: Mapped["Tender"] = relationship(back_populates="vendor_scores")
