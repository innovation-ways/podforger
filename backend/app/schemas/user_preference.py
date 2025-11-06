"""User preferences Pydantic schemas for API."""
from typing import Optional, Literal
from pydantic import BaseModel, Field
from datetime import datetime


ThemeType = Literal["light", "dark", "system"]


class UserPreferencesRead(BaseModel):
    """User preferences response schema."""

    preference_id: int
    user_id: int

    # Display preferences
    theme: ThemeType = "system"

    # Email notification preferences
    email_on_episode_complete: bool = True
    email_on_episode_error: bool = True
    email_on_podcast_invite: bool = True
    email_weekly_digest: bool = False
    email_marketing: bool = False

    # Timestamps
    created_date: datetime
    updated_date: datetime

    model_config = {"from_attributes": True}


class UserPreferencesUpdate(BaseModel):
    """User preferences partial update schema.

    All fields are optional for PATCH operations.
    """

    # Display preferences
    theme: Optional[ThemeType] = None

    # Email notification preferences
    email_on_episode_complete: Optional[bool] = None
    email_on_episode_error: Optional[bool] = None
    email_on_podcast_invite: Optional[bool] = None
    email_weekly_digest: Optional[bool] = None
    email_marketing: Optional[bool] = None


class UserPreferencesReplace(BaseModel):
    """User preferences full replace schema for PUT operations.

    All fields required - replaces entire preferences object.
    """

    # Display preferences
    theme: ThemeType = "system"

    # Email notification preferences
    email_on_episode_complete: bool = True
    email_on_episode_error: bool = True
    email_on_podcast_invite: bool = True
    email_weekly_digest: bool = False
    email_marketing: bool = False


class AvatarUploadResponse(BaseModel):
    """Response schema for avatar upload."""

    success: bool
    message: str
    has_avatar: bool
    avatar_updated_date: datetime


class AvatarInfoResponse(BaseModel):
    """Response schema for avatar information."""

    has_avatar: bool
    avatar_url: Optional[str] = None
    avatar_updated_date: Optional[datetime] = None
