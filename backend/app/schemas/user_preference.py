"""User preferences Pydantic schemas for API."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ThemeType = Literal["light", "dark", "system"]


class UserPreferencesRead(BaseModel):
    """User preferences response schema."""

    preference_id: int = Field(..., alias="preferenceId", serialization_alias="preferenceId")
    user_id: int = Field(..., alias="userId", serialization_alias="userId")

    # Display preferences
    theme: ThemeType = "system"

    # Email notification preferences
    email_on_episode_complete: bool = Field(
        True, alias="emailOnEpisodeComplete", serialization_alias="emailOnEpisodeComplete"
    )
    email_on_episode_error: bool = Field(
        True, alias="emailOnEpisodeError", serialization_alias="emailOnEpisodeError"
    )
    email_on_podcast_invite: bool = Field(
        True, alias="emailOnPodcastInvite", serialization_alias="emailOnPodcastInvite"
    )
    email_weekly_digest: bool = Field(
        False, alias="emailWeeklyDigest", serialization_alias="emailWeeklyDigest"
    )
    email_marketing: bool = Field(
        False, alias="emailMarketing", serialization_alias="emailMarketing"
    )

    # Timestamps
    created_date: datetime = Field(..., alias="createdDate", serialization_alias="createdDate")
    updated_date: datetime = Field(..., alias="updatedDate", serialization_alias="updatedDate")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class UserPreferencesUpdate(BaseModel):
    """User preferences partial update schema.

    All fields are optional for PATCH operations.
    Uses validation_alias for camelCase input from frontend.
    """

    # Display preferences
    theme: ThemeType | None = None

    # Email notification preferences - use validation_alias for camelCase input
    email_on_episode_complete: bool | None = Field(None, validation_alias="emailOnEpisodeComplete")
    email_on_episode_error: bool | None = Field(None, validation_alias="emailOnEpisodeError")
    email_on_podcast_invite: bool | None = Field(None, validation_alias="emailOnPodcastInvite")
    email_weekly_digest: bool | None = Field(None, validation_alias="emailWeeklyDigest")
    email_marketing: bool | None = Field(None, validation_alias="emailMarketing")

    model_config = ConfigDict(populate_by_name=True)


class UserPreferencesReplace(BaseModel):
    """User preferences full replace schema for PUT operations.

    All fields required - replaces entire preferences object.
    Uses validation_alias for camelCase input from frontend.
    """

    # Display preferences
    theme: ThemeType = "system"

    # Email notification preferences - use validation_alias for camelCase input
    email_on_episode_complete: bool = Field(True, validation_alias="emailOnEpisodeComplete")
    email_on_episode_error: bool = Field(True, validation_alias="emailOnEpisodeError")
    email_on_podcast_invite: bool = Field(True, validation_alias="emailOnPodcastInvite")
    email_weekly_digest: bool = Field(False, validation_alias="emailWeeklyDigest")
    email_marketing: bool = Field(False, validation_alias="emailMarketing")

    model_config = ConfigDict(populate_by_name=True)


class AvatarUploadResponse(BaseModel):
    """Response schema for avatar upload."""

    success: bool
    message: str
    has_avatar: bool = Field(..., alias="hasAvatar", serialization_alias="hasAvatar")
    avatar_updated_date: datetime = Field(
        ..., alias="avatarUpdatedDate", serialization_alias="avatarUpdatedDate"
    )

    model_config = ConfigDict(populate_by_name=True, use_enum_values=True)


class AvatarInfoResponse(BaseModel):
    """Response schema for avatar information."""

    has_avatar: bool = Field(..., alias="hasAvatar", serialization_alias="hasAvatar")
    avatar_url: str | None = Field(None, alias="avatarUrl", serialization_alias="avatarUrl")
    avatar_updated_date: datetime | None = Field(
        None, alias="avatarUpdatedDate", serialization_alias="avatarUpdatedDate"
    )

    model_config = ConfigDict(populate_by_name=True)
