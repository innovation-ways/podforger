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
    full_name: str | None
    role: str
    is_active: bool
    is_verified: bool
    created_date: datetime
    last_login: datetime | None

    model_config = {"from_attributes": True}


class UserProfileUpdate(BaseModel):
    """Schema for updating user profile."""

    email: EmailStr | None = Field(None, description="New email address")
    full_name: str | None = Field(None, description="Full name")


class UserActivityStats(BaseModel):
    """Schema for user activity statistics."""

    podcasts_created: int = Field(..., description="Number of podcasts user owns")
    podcasts_collaborating: int = Field(..., description="Number of podcasts user collaborates on")
    total_episodes: int = Field(..., description="Total episodes across all podcasts")
    total_listening_time_minutes: int = Field(..., description="Estimated total listening time")
    last_active_date: datetime | None = Field(..., description="Last activity timestamp")


class NotificationPreferences(BaseModel):
    """Schema for user notification preferences."""

    email_on_episode_complete: bool = Field(True, description="Email when episode completes")
    email_on_podcast_invite: bool = Field(True, description="Email when invited to podcast")
    email_on_system_updates: bool = Field(False, description="Email for system updates")


class NotificationPreferencesUpdate(BaseModel):
    """Schema for updating notification preferences."""

    email_on_episode_complete: bool | None = None
    email_on_podcast_invite: bool | None = None
    email_on_system_updates: bool | None = None
