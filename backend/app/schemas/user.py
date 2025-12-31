"""User Pydantic schemas for API."""

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.schemas.constants import (
    MAX_EMAIL_LENGTH,
    MAX_NAME_LENGTH,
    MAX_PASSWORD_LENGTH,
    MAX_SHORT_TOKEN_LENGTH,
    MAX_TYPE_LENGTH,
    MIN_PASSWORD_LENGTH,
)


class UserPreferencesRead(BaseModel):
    """User preferences response schema."""

    theme: str = Field(default="system", max_length=MAX_TYPE_LENGTH)
    email_on_episode_complete: bool = Field(True, alias="emailOnEpisodeComplete")
    email_on_episode_error: bool = Field(True, alias="emailOnEpisodeError")
    email_on_podcast_invite: bool = Field(True, alias="emailOnPodcastInvite")
    email_weekly_digest: bool = Field(False, alias="emailWeeklyDigest")
    email_marketing: bool = Field(False, alias="emailMarketing")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class UserRead(BaseModel):
    """User response schema."""

    user_id: int = Field(..., alias="id")
    email: EmailStr
    first_name: str | None = Field(None, alias="firstName")
    last_name: str | None = Field(None, alias="lastName")
    role: str
    is_active: bool = Field(..., alias="isActive")
    is_verified: bool = Field(..., alias="isVerified")
    is_superuser: bool = Field(..., alias="isSuperuser")

    # User details
    timezone: str = Field(default="UTC")
    country: str | None = None
    preferred_language: str = Field(default="en", alias="preferredLanguage")

    # Avatar info (computed fields, not direct database fields)
    has_avatar: bool = Field(default=False, alias="hasAvatar")

    # User preferences
    preferences: UserPreferencesRead | None = None

    # Timestamps
    created_date: datetime = Field(..., alias="createdDate")
    updated_date: datetime = Field(..., alias="updatedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class UserCreate(BaseModel):
    """User registration schema."""

    email: EmailStr = Field(..., max_length=MAX_EMAIL_LENGTH)
    password: str = Field(..., min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)
    first_name: str | None = Field(None, max_length=MAX_NAME_LENGTH, alias="firstName")
    last_name: str | None = Field(None, max_length=MAX_NAME_LENGTH, alias="lastName")

    model_config = ConfigDict(populate_by_name=True)

    def create_update_dict(self) -> dict:
        """Compatibility method for FastAPI-Users (Pydantic v1 compatibility)."""
        return self.model_dump(exclude_unset=True)

    def create_update_dict_superuser(self) -> dict:
        """Compatibility method for FastAPI-Users superuser creation."""
        return self.model_dump(exclude_unset=True)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """
        Validate password meets complexity requirements.

        Args:
            v: Password to validate

        Returns:
            Password if valid

        Raises:
            ValueError: If password doesn't meet requirements
        """
        if len(v) < 12:
            raise ValueError("Password must be at least 12 characters long")

        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")

        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")

        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")

        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError("Password must contain at least one special character")

        return v


class UserUpdate(BaseModel):
    """User update schema."""

    password: str | None = Field(None, min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)
    email: EmailStr | None = Field(None, max_length=MAX_EMAIL_LENGTH)
    first_name: str | None = Field(None, max_length=MAX_NAME_LENGTH, alias="firstName")
    last_name: str | None = Field(None, max_length=MAX_NAME_LENGTH, alias="lastName")

    # User details
    timezone: str | None = Field(None, max_length=50)
    country: str | None = Field(None, min_length=2, max_length=2)  # ISO 3166-1 alpha-2
    preferred_language: str | None = Field(
        None, max_length=10, alias="preferredLanguage"
    )  # ISO 639-1

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("country")
    @classmethod
    def validate_country_code(cls, v: str | None) -> str | None:
        """Validate country code is uppercase 2-letter ISO code."""
        if v is None:
            return v
        if len(v) != 2 or not v.isalpha() or not v.isupper():
            raise ValueError(
                "Country must be a 2-letter uppercase ISO 3166-1 alpha-2 code (e.g., 'US', 'PT')"
            )
        return v

    @field_validator("preferred_language")
    @classmethod
    def validate_language_code(cls, v: str | None) -> str | None:
        """Validate language code format."""
        if v is None:
            return v
        # ISO 639-1: 2-letter lowercase, optionally with region code (e.g., 'en', 'en-US', 'pt-BR')
        pattern = r"^[a-z]{2}(-[A-Z]{2})?$"
        if not re.match(pattern, v):
            raise ValueError(
                "Language must be ISO 639-1 format (e.g., 'en', 'en-US', 'pt', 'pt-BR')"
            )
        return v

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str | None) -> str | None:
        """Validate password if provided."""
        if v is None:
            return v

        if len(v) < 12:
            raise ValueError("Password must be at least 12 characters long")

        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")

        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")

        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")

        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError("Password must contain at least one special character")

        return v


class PasswordResetRequest(BaseModel):
    """Password reset request schema."""

    email: EmailStr = Field(..., max_length=MAX_EMAIL_LENGTH)


class PasswordResetConfirm(BaseModel):
    """Password reset confirmation schema."""

    token: str = Field(..., min_length=32, max_length=MAX_SHORT_TOKEN_LENGTH)
    new_password: str = Field(..., min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH, alias="newPassword")

    model_config = ConfigDict(populate_by_name=True)


class LoginResponse(BaseModel):
    """Login response schema with JWT token.

    Note: FastAPI-Users library handles the actual login response.
    This model is primarily for OpenAPI documentation.
    """

    access_token: str = Field(..., alias="accessToken", description="JWT access token")
    token_type: str = Field(
        default="bearer", alias="tokenType", description="Token type (always 'bearer')"
    )

    model_config = ConfigDict(populate_by_name=True)


class EmailVerificationRequest(BaseModel):
    """Email verification schema."""

    token: str = Field(..., min_length=32, max_length=MAX_SHORT_TOKEN_LENGTH)


class AvatarUploadResponse(BaseModel):
    """Avatar upload response schema."""

    success: bool
    message: str
    has_avatar: bool
    avatar_updated_date: datetime


class AvatarInfoResponse(BaseModel):
    """Avatar info response schema."""

    has_avatar: bool
    avatar_url: str | None = None
    avatar_updated_date: datetime | None = None
