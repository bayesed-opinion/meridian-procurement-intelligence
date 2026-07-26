from __future__ import annotations

from typing import Optional

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Index, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.mixins import uuid_pk


class DemoCache(Base):
    __tablename__ = "demo_cache"
    __table_args__ = (Index("idx_demo_cache_key", "cache_key"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    cache_key: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    cache_type: Mapped[str] = mapped_column(String, nullable=False)
    response_data: Mapped[Optional[dict]] = mapped_column(JSONB)
    audio_path: Mapped[Optional[str]] = mapped_column(String)
    generated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
