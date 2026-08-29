"""Pydantic models for user management and authentication."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class UserLogin(BaseModel):
    """Login request body."""
    username: str
    password: str


class UserCreate(BaseModel):
    """Create user request body (admin only)."""
    username: str = Field(min_length=3, max_length=128)
    password: str = Field(min_length=4, max_length=256)
    role: str = Field(default="viewer", pattern="^(admin|viewer)$")
    tenant: str = Field(default="*", max_length=64)
    restricted_fields: list[str] = Field(default_factory=list)


class UserResponse(BaseModel):
    """Public user information (no password hash)."""
    id: int
    username: str
    role: str
    tenant: str
    restricted_fields: list[str] = Field(default_factory=list)
    is_active: bool
    created_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    """JWT token response after successful login."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
