import enum
import uuid

from sqlalchemy import Enum as SAEnum
from sqlalchemy import Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class ActorType(str, enum.Enum):
    user = "user"
    ai = "ai"

class AuditLog(TimestampMixin, Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entity_type: Mapped[str] = mapped_column(String)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    action: Mapped[str] = mapped_column(String)
    actor: Mapped[ActorType] = mapped_column(SAEnum(ActorType, name="actor_type"))
    reasoning: Mapped[str] = mapped_column(Text)
    citations: Mapped[dict] = mapped_column(JSONB)

    __table_args__ = (
        Index("idx_audit_logs_entity", "entity_type", "entity_id"),
        Index("idx_audit_logs_time", "created_at", postgresql_ops={"created_at": "DESC"}),
    )
