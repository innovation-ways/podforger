"""User preferences Pydantic schemas for API."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ThemeType = Literal["light", "dark", "system"]


class UserPreferencesRead(BaseModel):
    """User preferences response schema."""

    preference_id: int = Field(..., alias="preferenceId")
    user_id: int = Field(..., alias="userId")

    # Display preferences
    theme: ThemeType = "system"

    # Email notification preferences
    email_on_episode_complete: bool = Field(True, alias="emailOnEpisodeComplete")
    email_on_episode_error: bool = Field(True, alias="emailOnEpisodeError")
    email_on_podcast_invite: bool = Field(True, alias="emailOnPodcastInvite")
    email_weekly_digest: bool = Field(False, alias="emailWeeklyDigest")
    email_marketing: bool = Field(False, alias="emailMarketing")

    # Timestamps
    created_date: datetime = Field(..., alias="createdDate")
    updated_date: datetime = Field(..., alias="updatedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class UserPreferencesUpdate(BaseModel):
    """User preferences partial update schema.

    All fields are optional for PATCH operations.
    """

    # Display preferences
    theme: ThemeType | None = None

    # Email notification preferences
    email_on_episode_complete: bool | None = Field(None, alias="emailOnEpisodeComplete")
    email_on_episode_error: bool | None = Field(None, alias="emailOnEpisodeError")
    email_on_podcast_invite: bool | None = Field(None, alias="emailOnPodcastInvite")
    email_weekly_digest: bool | None = Field(None, alias="emailWeeklyDigest")
    email_marketing: bool | None = Field(None, alias="emailMarketing")

    model_config = ConfigDict(populate_by_name=True)


class UserPreferencesReplace(BaseModel):
    """User preferences full replace schema for PUT operations.

    All fields required - replaces entire preferences object.
    """

    # Display preferences
    theme: ThemeType = "system"

    # Email notification preferences
    email_on_episode_complete: bool = Field(True, alias="emailOnEpisodeComplete")
    email_on_episode_error: bool = Field(True, alias="emailOnEpisodeError")
    email_on_podcast_invite: bool = Field(True, alias="emailOnPodcastInvite")
    email_weekly_digest: bool = Field(False, alias="emailWeeklyDigest")
    email_marketing: bool = Field(False, alias="emailMarketing")

    model_config = ConfigDict(populate_by_name=True)


class AvatarUploadResponse(BaseModel):
    """Response schema for avatar upload."""

    success: bool
    message: str
    has_avatar: bool = Field(..., alias="hasAvatar", serialization_alias="hasAvatar")
    avatar_updated_date: datetime = Field(..., alias="avatarUpdatedDate", serialization_alias="avatarUpdatedDate")

    model_config = ConfigDict(populate_by_name=True, use_enum_values=True)


class AvatarInfoResponse(BaseModel):
    """Response schema for avatar information."""

    has_avatar: bool = Field(..., alias="hasAvatar", serialization_alias="hasAvatar")
    avatar_url: str | None = Field(None, alias="avatarUrl", serialization_alias="avatarUrl")
    avatar_updated_date: datetime | None = Field(None, alias="avatarUpdatedDate", serialization_alias="avatarUpdatedDate")

    model_config = ConfigDict(populate_by_name=True)
