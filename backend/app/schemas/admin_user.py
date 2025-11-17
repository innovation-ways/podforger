"""Admin user management schemas."""
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class AdminUserSummary(BaseModel):
    """User summary for admin list/detail views."""

    id: int
    email: str
    name: str
    role: str
    status: str
    is_verified: bool = Field(..., alias="isVerified")
    podcast_count: int = Field(0, alias="podcastCount")
    last_login_at: str | None = Field(None, alias="lastLoginAt")
    created_at: str | None = Field(None, alias="createdAt")

    model_config = ConfigDict(populate_by_name=True)


class AdminUserCreate(BaseModel):
    """Create user request (admin)."""

    email: EmailStr
    name: str | None = None
    role: str = "user"
    status: str = "active"
    password: str | None = Field(None, min_length=12)

    model_config = ConfigDict(populate_by_name=True)


class AdminUserUpdate(BaseModel):
    """Update user request (admin)."""

    email: EmailStr | None = None
    name: str | None = None
    role: str | None = None
    status: str | None = None

    model_config = ConfigDict(populate_by_name=True)
