import uuid
from typing import Any, List, Optional, Union
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog, ActorType


async def log_action(
    db: AsyncSession,
    entity_type: str,
    entity_id: Any,
    action: str,
    actor: str = "ai",
    reasoning: str = "",
    citations: Optional[Union[List[Any], dict]] = None,
) -> AuditLog:
    """Centralized utility to log an audit action into the database."""
    if citations is None:
        citations = []

    # Ensure entity_id is a valid UUID
    if isinstance(entity_id, uuid.UUID):
        resolved_id = entity_id
    elif isinstance(entity_id, str):
        try:
            resolved_id = uuid.UUID(entity_id)
        except ValueError:
            resolved_id = uuid.uuid5(uuid.NAMESPACE_DNS, entity_id)
    elif entity_id is None:
        resolved_id = uuid.uuid4()
    else:
        resolved_id = uuid.uuid4()

    # Resolve actor enum
    try:
        actor_enum = ActorType(actor.lower())
    except ValueError:
        actor_enum = ActorType.ai

    audit_entry = AuditLog(
        entity_type=entity_type,
        entity_id=resolved_id,
        action=action,
        actor=actor_enum,
        reasoning=reasoning,
        citations=citations if isinstance(citations, (dict, list)) else [str(citations)],
    )

    db.add(audit_entry)
    await db.flush()
    return audit_entry
