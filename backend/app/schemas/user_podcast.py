"""
Pydantic schemas for User Podcast Management API (DD-17).

Request/response schemas for authenticated user podcast operations.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class UserPodcastSummary(BaseModel):
    """Schema for user's podcast in list view."""

    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: str | None
    description_llm: str | None = Field(None, serialization_alias="descriptionLlm")
    language_code: str = Field(..., serialization_alias="languageCode")
    target_duration_minutes: int = Field(..., serialization_alias="targetDurationMinutes")
    topic_focus: str | None = Field(None, serialization_alias="topicFocus")
    is_public: bool = Field(..., serialization_alias="isPublic")
    user_role: Literal["owner", "editor", "viewer"] = Field(..., serialization_alias="userRole")
    created_at: datetime = Field(..., serialization_alias="createdAt")

    model_config = ConfigDict(from_attributes=True)


class UserPodcastListResponse(BaseModel):
    """Schema for paginated user podcast list."""

    items: list[UserPodcastSummary]
    total: int


class PodcastPrivacyUpdate(BaseModel):
    """Schema for updating podcast privacy."""

    is_public: bool = Field(..., description="Public visibility setting", alias="isPublic")

    model_config = ConfigDict(populate_by_name=True)


class CollaboratorAdd(BaseModel):
    """Schema for adding collaborator."""

    user_id: int = Field(..., description="User ID to add as collaborator", alias="userId")
    role: Literal["owner", "editor", "viewer"] = Field(..., description="Collaborator role")

    model_config = ConfigDict(populate_by_name=True)


class CollaboratorUpdate(BaseModel):
    """Schema for updating collaborator role."""

    role: Literal["owner", "editor", "viewer"] = Field(..., description="New role")


class Collaborator(BaseModel):
    """Schema for collaborator information."""

    user_id: int = Field(..., serialization_alias="userId")
    username: str
    role: Literal["owner", "editor", "viewer"]

    model_config = ConfigDict(from_attributes=True)


class PodcastStats(BaseModel):
    """Schema for podcast statistics."""

    episode_count: int = Field(..., serialization_alias="episodeCount")
    total_duration_minutes: int = Field(..., serialization_alias="totalDurationMinutes")
    last_episode_date: datetime | None = Field(None, serialization_alias="lastEpisodeDate")
    subscriber_count: int = Field(..., serialization_alias="subscriberCount")

    model_config = ConfigDict(from_attributes=True)


class DashboardRecentEpisode(BaseModel):
    """Simplified schema for recent episodes in dashboard."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    title: str | None = None
    created_date: datetime = Field(..., serialization_alias="createdDate")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    podcast_title: str = Field(..., serialization_alias="podcastTitle")

    model_config = ConfigDict(from_attributes=True)


class UserDashboard(BaseModel):
    """Schema for user dashboard summary."""

    total_podcasts: int
    public_podcasts: int
    total_episodes: int
    recent_episodes: list[DashboardRecentEpisode]

    model_config = ConfigDict(from_attributes=True)


class MonthlyStatsResponse(BaseModel):
    """Monthly statistics for user dashboard sidebar.

    Shows completed episodes and audio duration for the current month.
    Used by the sidebar "This Month" quick stats component.
    """

    episodes_count: int = Field(
        ...,
        description="Number of completed episodes this month",
        serialization_alias="episodesCount",
    )
    total_minutes: int = Field(
        ...,
        description="Total audio duration in minutes this month",
        serialization_alias="totalMinutes",
    )
    active_podcasts: int = Field(
        ...,
        description="Number of podcasts with completed episodes this month",
        serialization_alias="activePodcasts",
    )
    period_start: datetime = Field(
        ...,
        description="Start of the current month (UTC)",
        serialization_alias="periodStart",
    )
    period_end: datetime = Field(
        ...,
        description="Current timestamp (UTC)",
        serialization_alias="periodEnd",
    )

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
