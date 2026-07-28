from typing import Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import AuditLog

async def log_action(
    db: AsyncSession,
    entity_type: str,
    entity_id: Any,
    action: str,
    actor: str = "ai",
    reasoning: str = "",
    citations: Optional[List[str]] = None
) -> None:
    """
    Centralized utility to log an audit action into the database.
    """
    if citations is None:
        citations = []
        
    audit_entry = AuditLog(
        entity_type=entity_type,
        entity_id=str(entity_id),
        action=action,
        actor=actor,
        reasoning=reasoning,
        citations=citations
    )
    
    db.add(audit_entry)
    await db.flush()
