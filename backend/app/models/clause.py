"""Clause model — segmented contract clause with pgvector embeddings."""

import uuid
import enum
from typing import Optional
from sqlalchemy import String, Text, Integer, ForeignKey, Index, CheckConstraint, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from pgvector.sqlalchemy import Vector
from app.models.base import Base


class RiskTier(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    unscored = "unscored"


class ConfidenceLevel(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"


class Clause(Base):
    __tablename__ = "clauses"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contract_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("contracts.id"))
    section_number: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    page: Mapped[int] = mapped_column(Integer)
    text_content: Mapped[str] = mapped_column(Text)
    category: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    risk_tier: Mapped[RiskTier] = mapped_column(
        SAEnum(RiskTier, name="risk_tier"), default=RiskTier.unscored
    )
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confidence: Mapped[Optional[ConfidenceLevel]] = mapped_column(
        SAEnum(ConfidenceLevel, name="confidence_level"), nullable=True
    )
    embedding_vector = mapped_column(Vector(768), nullable=True)
    llm_model_version: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    # Relationships
    contract: Mapped["Contract"] = relationship("Contract", back_populates="clauses")

    __table_args__ = (
        CheckConstraint("page > 0", name="chk_clause_page_positive"),
        Index("idx_clauses_contract_id", "contract_id"),
        Index("idx_clauses_risk_tier", "risk_tier"),
    )
