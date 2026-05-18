"""Audit log service — writes audit records for key operations."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.audit import AuditLog


async def log_audit(
    db: AsyncSession,
    *,
    user_id: Optional[uuid.UUID] = None,
    role_code: Optional[str] = None,
    action_type: str,
    object_type: Optional[str] = None,
    object_id: Optional[str] = None,
    request_payload: Optional[dict] = None,
    response_status: str = "success",
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    risk_level: str = "low",
) -> AuditLog:
    """Write an audit log entry. Call this after any key operation."""
    entry = AuditLog(
        user_id=user_id,
        role_code=role_code,
        action_type=action_type,
        object_type=object_type,
        object_id=object_id,
        request_payload=request_payload,
        response_status=response_status,
        ip_address=ip_address,
        user_agent=user_agent,
        risk_level=risk_level,
    )
    db.add(entry)
    await db.commit()
    return entry


# Map action types to risk levels for automatic classification
ACTION_RISK_LEVELS: dict[str, str] = {
    # High risk
    "export_positions": "high",
    "update_risk_thresholds": "high",
    "delete_strategy": "high",
    "modify_permissions": "high",
    # Medium risk
    "view_sensitive_document": "medium",
    "ai_generate_report": "medium",
    "create_strategy": "medium",
    "run_backtest": "medium",
    # Low risk (default)
    "login": "low",
    "logout": "low",
    "query_assets": "low",
    "query_positions": "low",
    "view_backtest_result": "low",
}


def get_risk_level(action_type: str) -> str:
    return ACTION_RISK_LEVELS.get(action_type, "low")
