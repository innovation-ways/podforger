"""
Pydantic schemas for User Profile API (DD-17 Phase 9).

Request/response schemas for user profile management operations.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserProfile(BaseModel):
    """Schema for user profile information."""

    user_id: int = Field(..., alias="userId")
    email: str
    first_name: str | None = Field(None, alias="firstName")
    last_name: str | None = Field(None, alias="lastName")
    role: str
    is_active: bool = Field(..., alias="isActive")
    is_verified: bool = Field(..., alias="isVerified")

    # User details
    timezone: str
    country: str | None
    preferred_language: str = Field(..., alias="preferredLanguage")
    has_avatar: bool = Field(..., alias="hasAvatar")

    # Timestamps
    created_date: datetime = Field(..., alias="createdDate")
    last_login: datetime | None = Field(None, alias="lastLogin")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class UserProfileUpdate(BaseModel):
    """Schema for updating user profile."""

    email: EmailStr | None = Field(None, description="New email address")
    first_name: str | None = Field(
        None, alias="firstName", max_length=100, description="First name"
    )
    last_name: str | None = Field(None, alias="lastName", max_length=100, description="Last name")

    # User details
    timezone: str | None = Field(
        None, max_length=50, description="IANA timezone (e.g., 'America/New_York')"
    )
    country: str | None = Field(
        None, min_length=2, max_length=2, description="ISO 3166-1 alpha-2 country code"
    )
    preferred_language: str | None = Field(
        None, alias="preferredLanguage", max_length=10, description="ISO 639-1 language code"
    )

    model_config = ConfigDict(populate_by_name=True)


class UserActivityStats(BaseModel):
    """Schema for user activity statistics."""

    podcasts_created: int = Field(
        ..., alias="podcastsCreated", description="Number of podcasts user owns"
    )
    podcasts_collaborating: int = Field(
        ..., alias="podcastsCollaborating", description="Number of podcasts user collaborates on"
    )
    total_episodes: int = Field(
        ..., alias="totalEpisodes", description="Total episodes across all podcasts"
    )
    total_listening_time_minutes: int = Field(
        ..., alias="totalListeningTimeMinutes", description="Estimated total listening time"
    )
    last_active_date: datetime | None = Field(
        None, alias="lastActiveDate", description="Last activity timestamp"
    )

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)


class NotificationPreferences(BaseModel):
    """Schema for user notification preferences.

    NOTE: This schema is deprecated in favor of UserPreferencesRead in user_preference.py
    Kept for backward compatibility only.
    """

    email_on_episode_complete: bool = Field(
        True, alias="emailOnEpisodeComplete", description="Email when episode completes"
    )
    email_on_episode_error: bool = Field(
        True, alias="emailOnEpisodeError", description="Email when episode generation fails"
    )
    email_on_podcast_invite: bool = Field(
        True, alias="emailOnPodcastInvite", description="Email when invited to podcast"
    )
    email_weekly_digest: bool = Field(
        False, alias="emailWeeklyDigest", description="Weekly digest email"
    )
    email_marketing: bool = Field(
        False, alias="emailMarketing", description="Marketing and promotional emails"
    )

    model_config = ConfigDict(populate_by_name=True)


class NotificationPreferencesUpdate(BaseModel):
    """Schema for updating notification preferences.

    NOTE: This schema is deprecated in favor of UserPreferencesUpdate in user_preference.py
    Kept for backward compatibility only.
    """

    email_on_episode_complete: bool | None = Field(None, alias="emailOnEpisodeComplete")
    email_on_episode_error: bool | None = Field(None, alias="emailOnEpisodeError")
    email_on_podcast_invite: bool | None = Field(None, alias="emailOnPodcastInvite")
    email_weekly_digest: bool | None = Field(None, alias="emailWeeklyDigest")
    email_marketing: bool | None = Field(None, alias="emailMarketing")

    model_config = ConfigDict(populate_by_name=True)
