"""Common Pydantic schemas shared across the application."""

from typing import Any, Optional
from pydantic import BaseModel, Field
import uuid


class ResponseBase(BaseModel):
    """Standard API response envelope."""
    success: bool = True
    data: Any = None
    error: Optional[dict[str, Any]] = None
    request_id: str = Field(default_factory=lambda: f"req_{uuid.uuid4().hex[:12]}")


class ErrorResponse(BaseModel):
    code: str
    message: str


class PaginatedResponse(BaseModel):
    items: list[Any]
    total: int
    page: int = 1
    page_size: int = 20


class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
