import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import uuid_pk


class Tender(Base):
    __tablename__ = "tenders"

    id: Mapped[uuid.UUID] = uuid_pk()
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="tenders")
    vendor_scores: Mapped[list["VendorScore"]] = relationship(back_populates="tender")
    counterfactuals: Mapped[list["Counterfactual"]] = relationship(back_populates="tender")
    collusion_signals: Mapped[list["CollusionSignal"]] = relationship(back_populates="tender")
