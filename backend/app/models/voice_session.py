import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class VoiceContext(str, enum.Enum):
    dashboard = "dashboard"
    contract = "contract"
    vendor = "vendor"
    negotiation_sim = "negotiation_sim"
    ghostpo = "ghostpo"
    audit = "audit"

class VoiceSession(Base):
    __tablename__ = "voice_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    context_type: Mapped[VoiceContext] = mapped_column(SAEnum(VoiceContext, name="voice_context"))
    context_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=True)
    transcript: Mapped[str] = mapped_column(Text)
    intent: Mapped[str] = mapped_column(String)
    response_text: Mapped[str] = mapped_column(Text)
    audio_ref: Mapped[str] = mapped_column(String)
    cited_entities: Mapped[dict] = mapped_column(JSONB)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    ended_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_voice_sessions_user", "user_id", "started_at", postgresql_ops={"started_at": "DESC"}),
    )
