from __future__ import annotations

from typing import Optional

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import ENUM, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import VoiceContext
from app.models.mixins import uuid_pk

voice_context_enum = ENUM(VoiceContext, name="voice_context")


class VoiceSession(Base):
    __tablename__ = "voice_sessions"
    __table_args__ = (Index("idx_voice_sessions_user", "user_id", "started_at"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    context_type: Mapped[VoiceContext] = mapped_column(voice_context_enum, nullable=False)
    context_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    transcript: Mapped[Optional[str]] = mapped_column(Text)
    intent: Mapped[Optional[str]] = mapped_column(String)
    response_text: Mapped[Optional[str]] = mapped_column(Text)
    audio_ref: Mapped[Optional[str]] = mapped_column(String)
    cited_entities: Mapped[Optional[dict]] = mapped_column(JSONB)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship(back_populates="voice_sessions")
