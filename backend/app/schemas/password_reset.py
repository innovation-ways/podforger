"""
Password reset Pydantic schemas.

Request and response schemas for password reset endpoints.
Part of F070: NextAuth.js Migration.
"""

from pydantic import BaseModel, EmailStr, Field

from app.schemas.constants import (
    MAX_EMAIL_LENGTH,
    MAX_FULL_NAME_LENGTH,
    MAX_NAME_LENGTH,
    MAX_PASSWORD_LENGTH,
    MAX_ROLE_LENGTH,
    MAX_SHORT_TOKEN_LENGTH,
    MAX_TIER_LENGTH,
    MAX_TOKEN_LENGTH,
    MAX_URL_LENGTH,
    MIN_PASSWORD_LENGTH,
)


class ForgotPasswordRequest(BaseModel):
    """Request schema for forgot password endpoint."""

    email: EmailStr = Field(
        ..., max_length=MAX_EMAIL_LENGTH, description="Email address to send password reset link to"
    )


class ForgotPasswordResponse(BaseModel):
    """Response schema for forgot password endpoint."""

    message: str = Field(
        default="If that email exists, a password reset link was sent.",
        description="Success message (always same to prevent email enumeration)",
    )


class ResetPasswordRequest(BaseModel):
    """Request schema for reset password endpoint."""

    token: str = Field(
        ...,
        min_length=32,
        max_length=MAX_SHORT_TOKEN_LENGTH,
        description="Password reset token from email link",
    )
    new_password: str = Field(
        ...,
        min_length=MIN_PASSWORD_LENGTH,
        max_length=MAX_PASSWORD_LENGTH,
        description="New password (minimum 12 characters)",
    )


class ResetPasswordResponse(BaseModel):
    """Response schema for reset password endpoint."""

    message: str = Field(default="Password reset successful", description="Success message")


class GoogleOAuthRequest(BaseModel):
    """Request schema for Google OAuth callback."""

    email: EmailStr = Field(
        ..., max_length=MAX_EMAIL_LENGTH, description="User's email from Google"
    )
    name: str | None = Field(
        default=None, max_length=MAX_FULL_NAME_LENGTH, description="User's display name from Google"
    )
    picture: str | None = Field(
        default=None, max_length=MAX_URL_LENGTH, description="User's avatar URL from Google"
    )
    sub: str = Field(
        ..., max_length=MAX_SHORT_TOKEN_LENGTH, description="Google user ID (subject identifier)"
    )


class GoogleOAuthResponse(BaseModel):
    """Response schema for Google OAuth callback."""

    id: int = Field(..., description="User ID")
    email: str = Field(..., max_length=MAX_EMAIL_LENGTH, description="User's email")
    name: str | None = Field(
        default=None, max_length=MAX_FULL_NAME_LENGTH, description="User's display name"
    )
    tier: str = Field(
        default="free", max_length=MAX_TIER_LENGTH, description="User's subscription tier"
    )
    is_verified: bool = Field(
        default=True, description="Email verification status (always True for OAuth)"
    )
    role: str = Field(
        default="user", max_length=MAX_ROLE_LENGTH, description="User's role (user or admin)"
    )
    is_superuser: bool = Field(default=False, description="Whether user is a superuser/admin")
    access_token: str = Field(
        ...,
        max_length=MAX_TOKEN_LENGTH,
        description="JWT access token for backend API authentication",
    )


class SessionResponse(BaseModel):
    """Response schema for session validation endpoint."""

    user_id: int = Field(..., description="User ID")
    email: str = Field(..., max_length=MAX_EMAIL_LENGTH, description="User's email")
    name: str | None = Field(
        default=None, max_length=MAX_FULL_NAME_LENGTH, description="User's display name"
    )
    first_name: str | None = Field(
        default=None, max_length=MAX_NAME_LENGTH, description="User's first name"
    )
    last_name: str | None = Field(
        default=None, max_length=MAX_NAME_LENGTH, description="User's last name"
    )
    tier: str = Field(
        default="free", max_length=MAX_TIER_LENGTH, description="User's subscription tier"
    )
    is_verified: bool = Field(..., description="Email verification status")
    role: str = Field(default="user", max_length=MAX_ROLE_LENGTH, description="User's role")
    is_active: bool = Field(default=True, description="Whether the user account is active")
