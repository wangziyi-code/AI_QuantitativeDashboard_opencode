"""Auth-related Pydantic schemas."""

import uuid
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: "UserBrief"


class UserBrief(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    roles: list["RoleBrief"]

    model_config = {"from_attributes": True}


class RoleBrief(BaseModel):
    role_code: str
    role_name: str

    model_config = {"from_attributes": True}


class MenuModule(BaseModel):
    module: str
    permission_level: str


class MenusResponse(BaseModel):
    modules: list[MenuModule]


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8)
