"""Authentication service — login, token validation, user lookup."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_password, get_password_hash, create_access_token, create_refresh_token
from app.db.models.user import User, Role
from app.schemas.auth import LoginResponse, UserBrief, RoleBrief
from app.services.audit_service import log_audit, get_risk_level


async def authenticate_user(db: AsyncSession, email: str, password: str) -> User | None:
    """Verify email/password. Returns User on success, None on failure."""
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user is None or user.status != "active":
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


async def create_tokens(user: User) -> LoginResponse:
    """Generate access + refresh tokens for a user."""
    token_data = {"sub": str(user.id)}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    user_brief = UserBrief(
        id=user.id,
        name=user.name,
        email=user.email,
        roles=[RoleBrief(role_code=r.role_code, role_name=r.role_name) for r in user.roles],
    )

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=user_brief,
    )


async def log_login(db: AsyncSession, user: User, ip_address: str | None = None, success: bool = True) -> None:
    """Record login event in audit log."""
    role_code = user.roles[0].role_code if user.roles else None
    await log_audit(
        db,
        user_id=user.id,
        role_code=role_code,
        action_type="login" if success else "login_failed",
        object_type="user",
        object_id=str(user.id),
        response_status="success" if success else "failed",
        ip_address=ip_address,
        risk_level="low",
    )


async def log_logout(db: AsyncSession, user: User) -> None:
    role_code = user.roles[0].role_code if user.roles else None
    await log_audit(
        db,
        user_id=user.id,
        role_code=role_code,
        action_type="logout",
        object_type="user",
        object_id=str(user.id),
    )


async def get_user_by_id(db: AsyncSession, user_id: uuid.UUID) -> User | None:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()
