from __future__ import annotations

from typing import Optional

import uuid

from pgvector.sqlalchemy import Vector
from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import ENUM, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import ConfidenceLevel, RiskTier
from app.models.mixins import uuid_pk

risk_tier_enum = ENUM(RiskTier, name="risk_tier")
confidence_level_enum = ENUM(ConfidenceLevel, name="confidence_level")

EMBEDDING_DIM = 768  # text-embedding-004


class Clause(Base):
    __tablename__ = "clauses"
    __table_args__ = (
        CheckConstraint("page > 0", name="chk_clause_page"),
        Index("idx_clauses_contract_id", "contract_id"),
        Index("idx_clauses_risk_tier", "risk_tier"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    contract_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("contracts.id"), nullable=False)
    section_number: Mapped[Optional[str]] = mapped_column(String)
    page: Mapped[int] = mapped_column(Integer, nullable=False)
    text_content: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String)
    risk_tier: Mapped[RiskTier] = mapped_column(risk_tier_enum, nullable=False, default=RiskTier.unscored)
    explanation: Mapped[Optional[str]] = mapped_column(Text)
    confidence: Mapped[Optional[ConfidenceLevel]] = mapped_column(confidence_level_enum)
    embedding_vector: Mapped[Optional[list[float]]] = mapped_column(Vector(EMBEDDING_DIM))
    llm_model_version: Mapped[Optional[str]] = mapped_column(String)

    contract: Mapped["Contract"] = relationship(back_populates="clauses")
    risk_signals: Mapped[list["RiskSignal"]] = relationship(back_populates="clause")
