"""Auth API endpoints: login, me, menus."""

import uuid

from fastapi import APIRouter, HTTPException, status, Request

from app.core.deps import CurrentUser, DbSession
from app.core.permissions import MENU_MODULES, get_permission_level, PERMISSION_MATRIX
from app.core.security import decode_token
from app.schemas.auth import LoginRequest, LoginResponse, MenusResponse, MenuModule, RefreshTokenRequest
from app.schemas.common import ResponseBase
from app.services.auth_service import authenticate_user, create_tokens, log_login, log_logout
from app.services.audit_service import log_audit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=ResponseBase)
async def login(request: LoginRequest, req: Request, db: DbSession):
    """Authenticate user and return JWT tokens."""
    user = await authenticate_user(db, request.email, request.password)
    if user is None:
        # Log failed login attempt
        await log_audit(
            db,
            action_type="login_failed",
            object_type="user",
            response_status="failed",
            ip_address=req.client.host if req.client else None,
            risk_level="medium",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    login_response = await create_tokens(user)
    ip = req.client.host if req.client else None
    await log_login(db, user, ip_address=ip)

    return ResponseBase(success=True, data=login_response.model_dump())


@router.get("/me", response_model=ResponseBase)
async def get_me(current_user: CurrentUser):
    """Return current authenticated user info."""
    from app.schemas.auth import UserBrief, RoleBrief

    user_brief = UserBrief(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        roles=[RoleBrief(role_code=r.role_code, role_name=r.role_name) for r in current_user.roles],
    )
    return ResponseBase(success=True, data=user_brief.model_dump())


@router.get("/menus", response_model=ResponseBase)
async def get_menus(current_user: CurrentUser):
    """Return menu modules visible to current user based on their roles."""
    user_role_codes = [r.role_code for r in current_user.roles]

    # Merge modules from all roles (union)
    visible_modules: set[str] = set()
    for rc in user_role_codes:
        visible_modules.update(MENU_MODULES.get(rc, []))

    modules = [
        MenuModule(
            module=m,
            permission_level=get_permission_level(current_user.roles[0].role_code, m)
            if current_user.roles
            else "none",
        )
        for m in sorted(visible_modules)
    ]

    return ResponseBase(success=True, data=MenusResponse(modules=modules).model_dump())


@router.post("/refresh", response_model=ResponseBase)
async def refresh_token(request: RefreshTokenRequest, db: DbSession):
    """Refresh access token using refresh token."""
    payload = decode_token(request.refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    from app.services.auth_service import get_user_by_id

    user = await get_user_by_id(db, uuid.UUID(payload["sub"]))
    if user is None or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or disabled",
        )

    login_response = await create_tokens(user)
    return ResponseBase(success=True, data=login_response.model_dump())


@router.post("/logout", response_model=ResponseBase)
async def logout(current_user: CurrentUser, db: DbSession):
    """Log logout event."""
    await log_logout(db, current_user)
    return ResponseBase(success=True, data={"message": "Logged out"})
