import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.audit_log import AuditLog

router = APIRouter()


@router.get("")
@router.get("/")
@router.get("/all")
@router.get("/all/")
@router.get("/all/{entity_id}")
async def get_all_audit_logs(
    entity_id: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    action_filter: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """Fetch audit logs across all entities or filtered by entity_id/action."""
    query = select(AuditLog)

    if entity_id and entity_id.strip() and entity_id != "all":
        try:
            parsed_uuid = uuid.UUID(entity_id)
            query = query.where(AuditLog.entity_id == parsed_uuid)
        except ValueError:
            pass

    if action_filter:
        query = query.where(AuditLog.action == action_filter)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Apply pagination and sorting
    query = query.order_by(desc(AuditLog.created_at)).offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    logs = result.scalars().all()

    events = [
        {
            "id": str(log.id),
            "entity_type": log.entity_type,
            "entity_id": str(log.entity_id),
            "action": log.action,
            "actor": log.actor.value if hasattr(log.actor, "value") else str(log.actor),
            "reasoning": log.reasoning,
            "citations": log.citations if isinstance(log.citations, list) else ([log.citations] if log.citations else []),
            "timestamp": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]

    return {
        "events": events,
        "total": total,
        "page": page,
        "limit": limit,
    }


@router.get("/{entity_type}")
@router.get("/{entity_type}/{entity_id}")
async def get_audit_logs_for_entity(
    entity_type: str,
    entity_id: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    action_filter: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """Fetch complete cited audit trail for a specific entity type and entity ID."""
    if entity_type == "all":
        return await get_all_audit_logs(entity_id=entity_id, page=page, limit=limit, action_filter=action_filter, db=db)

    query = select(AuditLog).where(AuditLog.entity_type == entity_type)

    if entity_id and entity_id.strip() and entity_id != "all":
        try:
            parsed_uuid = uuid.UUID(entity_id)
            query = query.where(AuditLog.entity_id == parsed_uuid)
        except ValueError:
            pass

    if action_filter:
        query = query.where(AuditLog.action == action_filter)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Pagination & sorting
    query = query.order_by(desc(AuditLog.created_at)).offset((page - 1) * limit).limit(limit)
    result = await db.execute(query)
    logs = result.scalars().all()

    events = [
        {
            "id": str(log.id),
            "entity_type": log.entity_type,
            "entity_id": str(log.entity_id),
            "action": log.action,
            "actor": log.actor.value if hasattr(log.actor, "value") else str(log.actor),
            "reasoning": log.reasoning,
            "citations": log.citations if isinstance(log.citations, list) else ([log.citations] if log.citations else []),
            "timestamp": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]

    return {
        "events": events,
        "total": total,
        "page": page,
        "limit": limit,
    }

