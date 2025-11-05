"""
Pydantic schemas for User Podcast Management API (DD-17).

Request/response schemas for authenticated user podcast operations.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class UserPodcastSummary(BaseModel):
    """Schema for user's podcast in list view."""

    podcast_id: int
    title: str
    description: str | None
    language_code: str
    target_duration_minutes: int
    topic_focus: str | None
    is_public: bool
    user_role: Literal["owner", "editor", "viewer"]
    created_at: datetime

    model_config = {"from_attributes": True}


class UserPodcastListResponse(BaseModel):
    """Schema for paginated user podcast list."""

    items: list[UserPodcastSummary]
    total: int


class PodcastPrivacyUpdate(BaseModel):
    """Schema for updating podcast privacy."""

    is_public: bool = Field(..., description="Public visibility setting")


class CollaboratorAdd(BaseModel):
    """Schema for adding collaborator."""

    user_id: int = Field(..., description="User ID to add as collaborator")
    role: Literal["owner", "editor", "viewer"] = Field(..., description="Collaborator role")


class CollaboratorUpdate(BaseModel):
    """Schema for updating collaborator role."""

    role: Literal["owner", "editor", "viewer"] = Field(..., description="New role")


class Collaborator(BaseModel):
    """Schema for collaborator information."""

    user_id: int
    username: str
    role: Literal["owner", "editor", "viewer"]


class PodcastStats(BaseModel):
    """Schema for podcast statistics."""

    episode_count: int
    total_duration_minutes: int
    last_episode_date: datetime | None
    subscriber_count: int


class UserDashboard(BaseModel):
    """Schema for user dashboard summary."""

    total_podcasts: int
    public_podcasts: int
    total_episodes: int
    recent_episodes: list[dict]
