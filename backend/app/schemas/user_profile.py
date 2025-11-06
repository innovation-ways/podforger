"""
Pydantic schemas for User Profile API (DD-17 Phase 9).

Request/response schemas for user profile management operations.
"""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserProfile(BaseModel):
    """Schema for user profile information."""

    user_id: int
    email: str
    first_name: str | None
    last_name: str | None
    role: str
    is_active: bool
    is_verified: bool

    # User details
    timezone: str
    country: str | None
    preferred_language: str
    has_avatar: bool

    # Timestamps
    created_date: datetime
    last_login: datetime | None

    model_config = {"from_attributes": True}


class UserProfileUpdate(BaseModel):
    """Schema for updating user profile."""

    email: EmailStr | None = Field(None, description="New email address")
    first_name: str | None = Field(None, max_length=100, description="First name")
    last_name: str | None = Field(None, max_length=100, description="Last name")

    # User details
    timezone: str | None = Field(None, max_length=50, description="IANA timezone (e.g., 'America/New_York')")
    country: str | None = Field(None, min_length=2, max_length=2, description="ISO 3166-1 alpha-2 country code")
    preferred_language: str | None = Field(None, max_length=10, description="ISO 639-1 language code")


class UserActivityStats(BaseModel):
    """Schema for user activity statistics."""

    podcasts_created: int = Field(..., description="Number of podcasts user owns")
    podcasts_collaborating: int = Field(..., description="Number of podcasts user collaborates on")
    total_episodes: int = Field(..., description="Total episodes across all podcasts")
    total_listening_time_minutes: int = Field(..., description="Estimated total listening time")
    last_active_date: datetime | None = Field(..., description="Last activity timestamp")


class NotificationPreferences(BaseModel):
    """Schema for user notification preferences.

    NOTE: This schema is deprecated in favor of UserPreferencesRead in user_preference.py
    Kept for backward compatibility only.
    """

    email_on_episode_complete: bool = Field(True, description="Email when episode completes")
    email_on_episode_error: bool = Field(True, description="Email when episode generation fails")
    email_on_podcast_invite: bool = Field(True, description="Email when invited to podcast")
    email_weekly_digest: bool = Field(False, description="Weekly digest email")
    email_marketing: bool = Field(False, description="Marketing and promotional emails")


class NotificationPreferencesUpdate(BaseModel):
    """Schema for updating notification preferences.

    NOTE: This schema is deprecated in favor of UserPreferencesUpdate in user_preference.py
    Kept for backward compatibility only.
    """

    email_on_episode_complete: bool | None = None
    email_on_episode_error: bool | None = None
    email_on_podcast_invite: bool | None = None
    email_weekly_digest: bool | None = None
    email_marketing: bool | None = None
