"""Audit log Pydantic schemas."""

import uuid
from pydantic import BaseModel


class AuditLogItem(BaseModel):
    log_id: uuid.UUID
    user_id: uuid.UUID | None = None
    role_code: str | None = None
    action_type: str
    object_type: str | None = None
    object_id: str | None = None
    response_status: str
    risk_level: str
    ip_address: str | None = None
    created_at: str

    model_config = {"from_attributes": True}


class AuditLogListResponse(BaseModel):
    logs: list[AuditLogItem]
    total: int
