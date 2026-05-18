"""RBAC permission system.

Permission matrix is defined here as a single source of truth.
Backend enforces permissions via `require_permission` decorator;
frontend controls menu visibility via role-based config.
"""

from functools import wraps
from typing import Callable, Any

from fastapi import HTTPException, Request
from starlette.status import HTTP_403_FORBIDDEN

# ── Permission matrix: role_code → set of allowed (module, action) tuples ──
# Actions: read, write, manage, approve
PERMISSION_MATRIX: dict[str, dict[str, str]] = {
    "cio": {
        "dashboard": "read",
        "market": "read",
        "assets": "read",
        "factors": "read",
        "strategies": "approve",
        "portfolios": "read",
        "risk": "read",
        "ai": "read",
        "knowledge": "read",
        "audit_logs": "read",
        "permissions": "none",
    },
    "fund_manager": {
        "dashboard": "read",
        "market": "read",
        "assets": "read",
        "factors": "read",
        "strategies": "read",
        "portfolios": "write",
        "risk": "read",
        "ai": "read",
        "knowledge": "read",
        "audit_logs": "none",
        "permissions": "none",
    },
    "researcher": {
        "dashboard": "read",
        "market": "read",
        "assets": "write",
        "factors": "read",
        "strategies": "read",
        "portfolios": "read",
        "risk": "read",
        "ai": "write",
        "knowledge": "write",
        "audit_logs": "none",
        "permissions": "none",
    },
    "quant_researcher": {
        "dashboard": "read",
        "market": "read",
        "assets": "read",
        "factors": "write",
        "strategies": "write",
        "portfolios": "read",
        "risk": "read",
        "ai": "write",
        "knowledge": "read",
        "audit_logs": "none",
        "permissions": "none",
    },
    "risk": {
        "dashboard": "read",
        "market": "read",
        "assets": "read",
        "factors": "read",
        "strategies": "approve",
        "portfolios": "read",
        "risk": "write",
        "ai": "write",
        "knowledge": "read",
        "audit_logs": "read",
        "permissions": "none",
    },
    "compliance": {
        "dashboard": "read",
        "market": "read",
        "assets": "read",
        "factors": "read",
        "strategies": "read",
        "portfolios": "read",
        "risk": "read",
        "ai": "read",
        "knowledge": "read",
        "audit_logs": "write",
        "permissions": "read",
    },
    "data_engineer": {
        "dashboard": "read",
        "market": "read",
        "assets": "write",
        "factors": "write",
        "strategies": "read",
        "portfolios": "read",
        "risk": "read",
        "ai": "read",
        "knowledge": "write",
        "audit_logs": "read",
        "permissions": "none",
    },
    "admin": {
        "dashboard": "manage",
        "market": "manage",
        "assets": "manage",
        "factors": "manage",
        "strategies": "manage",
        "portfolios": "manage",
        "risk": "manage",
        "ai": "manage",
        "knowledge": "manage",
        "audit_logs": "manage",
        "permissions": "write",
    },
}

# Modules visible in sidebar per role (frontend uses this via /auth/menus)
MENU_MODULES: dict[str, list[str]] = {
    "cio": ["dashboard", "market", "assets", "factors", "strategies", "portfolios", "risk", "ai", "knowledge", "audit_logs"],
    "fund_manager": ["dashboard", "market", "assets", "factors", "strategies", "portfolios", "risk", "ai", "knowledge"],
    "researcher": ["dashboard", "market", "assets", "factors", "ai", "knowledge"],
    "quant_researcher": ["dashboard", "market", "assets", "factors", "strategies", "ai", "knowledge"],
    "risk": ["dashboard", "market", "assets", "factors", "strategies", "risk", "ai", "audit_logs"],
    "compliance": ["dashboard", "market", "assets", "audit_logs", "permissions"],
    "data_engineer": ["dashboard", "market", "assets", "factors", "knowledge"],
    "admin": ["dashboard", "market", "assets", "factors", "strategies", "portfolios", "risk", "ai", "knowledge", "audit_logs", "permissions"],
}


def get_permission_level(role_code: str, module: str) -> str:
    """Return the permission level for a role on a module."""
    return PERMISSION_MATRIX.get(role_code, {}).get(module, "none")


def has_permission(role_code: str, module: str, required_level: str = "read") -> bool:
    """Check if a role has at least the required permission level on a module."""
    level = get_permission_level(role_code, module)
    if level == "none":
        return False
    hierarchy = {"read": 1, "write": 2, "approve": 3, "manage": 4}
    return hierarchy.get(level, 0) >= hierarchy.get(required_level, 1)


def require_permission(module: str, action: str = "read") -> Callable:
    """Decorator for FastAPI endpoints that enforces RBAC.

    Usage:
        @router.post("/strategies")
        @require_permission("strategies", "write")
        async def create_strategy(...):
            ...
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            # Extract current_user from kwargs (injected by get_current_user dependency)
            current_user = kwargs.get("current_user")
            if current_user is None:
                # Try to find it in args
                for arg in args:
                    if hasattr(arg, "roles"):
                        current_user = arg
                        break

            if current_user is None:
                raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="Not authenticated")

            # Check all user roles — if any role grants access, allow
            user_roles_codes = [r.role_code for r in current_user.roles] if current_user.roles else []
            granted = any(has_permission(rc, module, action) for rc in user_roles_codes)

            if not granted:
                # Audit log for unauthorized access will be written by middleware
                raise HTTPException(
                    status_code=HTTP_403_FORBIDDEN,
                    detail=f"Permission denied: {action} on {module}",
                )

            return await func(*args, **kwargs)

        return wrapper

    return decorator


# High-risk operations that require confirmation
HIGH_RISK_OPERATIONS = {
    ("strategies", "delete"),
    ("risk", "update_thresholds"),
    ("portfolios", "export_positions"),
    ("permissions", "modify"),
}
