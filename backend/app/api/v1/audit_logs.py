"""Audit log API endpoints — query and view audit records."""

import uuid

from fastapi import APIRouter, Depends, Query

from app.core.deps import CurrentUser, DbSession
from app.core.permissions import require_permission
from app.db.models.audit import AuditLog
from app.schemas.audit import AuditLogItem, AuditLogListResponse

from sqlalchemy import select, desc, func, and_

router = APIRouter(prefix="/audit-logs", tags=["audit_logs"])


@router.get("", response_model=AuditLogListResponse)
@require_permission("audit_logs", "read")
async def list_audit_logs(
    db: DbSession,
    current_user: CurrentUser,
    user_id: uuid.UUID | None = None,
    action_type: str | None = None,
    object_type: str | None = None,
    risk_level: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """List audit logs with optional filters."""
    conditions = []
    if user_id:
        conditions.append(AuditLog.user_id == user_id)
    if action_type:
        conditions.append(AuditLog.action_type == action_type)
    if object_type:
        conditions.append(AuditLog.object_type == object_type)
    if risk_level:
        conditions.append(AuditLog.risk_level == risk_level)
    if start_date:
        conditions.append(AuditLog.created_at >= start_date)
    if end_date:
        conditions.append(AuditLog.created_at <= end_date)

    where = and_(*conditions) if conditions else True

    # Count
    count_stmt = select(func.count()).select_from(AuditLog).where(where)
    total = (await db.execute(count_stmt)).scalar() or 0

    # Query
    stmt = (
        select(AuditLog)
        .where(where)
        .order_by(desc(AuditLog.created_at))
        .offset(offset)
        .limit(limit)
    )
    result = await db.execute(stmt)
    logs = result.scalars().all()

    items = []
    for log in logs:
        items.append(AuditLogItem(
            log_id=log.id,
            user_id=log.user_id,
            role_code=log.role_code,
            action_type=log.action_type,
            object_type=log.object_type,
            object_id=log.object_id,
            response_status=log.response_status,
            risk_level=log.risk_level,
            ip_address=log.ip_address,
            created_at=log.created_at.isoformat() if log.created_at else "",
        ))

    return AuditLogListResponse(logs=items, total=total)


@router.get("/{log_id}")
@require_permission("audit_logs", "read")
async def get_audit_log(
    log_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Get full audit log detail including request payload."""
    stmt = select(AuditLog).where(AuditLog.id == log_id)
    result = await db.execute(stmt)
    log = result.scalar_one_or_none()
    if not log:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Audit log not found")

    return {
        "log_id": log.id,
        "user_id": log.user_id,
        "role_code": log.role_code,
        "action_type": log.action_type,
        "object_type": log.object_type,
        "object_id": log.object_id,
        "request_payload": log.request_payload,
        "response_status": log.response_status,
        "ip_address": log.ip_address,
        "user_agent": log.user_agent,
        "risk_level": log.risk_level,
        "created_at": log.created_at.isoformat() if log.created_at else "",
    }
