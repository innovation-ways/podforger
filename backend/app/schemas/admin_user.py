"""Admin user management schemas."""

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from pydantic.alias_generators import to_camel

from app.schemas.constants import (
    MAX_EMAIL_LENGTH,
    MAX_FULL_NAME_LENGTH,
    MAX_PASSWORD_LENGTH,
    MAX_ROLE_LENGTH,
    MAX_STATUS_LENGTH,
    MIN_PASSWORD_LENGTH,
)


class AdminUserSummary(BaseModel):
    """User summary for admin list/detail views."""

    id: int
    email: str = Field(..., max_length=MAX_EMAIL_LENGTH)
    name: str = Field(..., max_length=MAX_FULL_NAME_LENGTH)
    role: str = Field(..., max_length=MAX_ROLE_LENGTH)
    status: str = Field(..., max_length=MAX_STATUS_LENGTH)
    is_verified: bool
    podcast_count: int = 0
    last_login_at: str | None = None
    created_at: str | None = None

    model_config = ConfigDict(populate_by_name=True, alias_generator=to_camel)


class AdminUserCreate(BaseModel):
    """Create user request (admin)."""

    email: EmailStr = Field(..., max_length=MAX_EMAIL_LENGTH)
    name: str | None = Field(None, max_length=MAX_FULL_NAME_LENGTH)
    role: str = Field(default="user", max_length=MAX_ROLE_LENGTH)
    status: str = Field(default="active", max_length=MAX_STATUS_LENGTH)
    password: str | None = Field(None, min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)

    model_config = ConfigDict(populate_by_name=True)


class AdminUserUpdate(BaseModel):
    """Update user request (admin)."""

    email: EmailStr | None = Field(None, max_length=MAX_EMAIL_LENGTH)
    name: str | None = Field(None, max_length=MAX_FULL_NAME_LENGTH)
    role: str | None = Field(None, max_length=MAX_ROLE_LENGTH)
    status: str | None = Field(None, max_length=MAX_STATUS_LENGTH)

    model_config = ConfigDict(populate_by_name=True)
