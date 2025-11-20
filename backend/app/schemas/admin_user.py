"""Admin user management schemas."""
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from pydantic.alias_generators import to_camel


class AdminUserSummary(BaseModel):
    """User summary for admin list/detail views."""

    id: int
    email: str
    name: str
    role: str
    status: str
    is_verified: bool
    podcast_count: int = 0
    last_login_at: str | None = None
    created_at: str | None = None

    model_config = ConfigDict(
        populate_by_name=True,
        alias_generator=to_camel
    )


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
