"""
Pydantic schemas for Public Podcast Discovery API (DD-17).

Response schemas for publicly accessible podcast discovery without authentication.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PublicPodcastSummary(BaseModel):
    """Schema for public podcast summary in list view."""

    podcast_id: int = Field(..., description="Podcast ID", serialization_alias="podcastId")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(..., description="ISO 639-1 language code", serialization_alias="languageCode")
    topic_keywords: list[str] = Field(default_factory=list, description="Topic keywords", serialization_alias="topicKeywords")
    owner_username: str | None = Field(None, description="Owner username", serialization_alias="ownerUsername")
    episode_count: int = Field(..., description="Total published episode count", serialization_alias="episodeCount")
    created_at: datetime = Field(..., description="Creation timestamp", serialization_alias="createdAt")
    is_public: bool = Field(..., description="Public visibility status (always True in this context)", serialization_alias="isPublic")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "podcastId": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast covering AI, startups, and innovation",
                "languageCode": "en",
                "topicKeywords": ["technology", "AI", "startups"],
                "ownerUsername": "techhost",
                "episodeCount": 45,
                "createdAt": "2025-01-15T10:00:00Z",
                "isPublic": True,
            }
        },
    )


class PublicPodcastDetail(BaseModel):
    """Schema for public podcast detail view."""

    podcast_id: int = Field(..., description="Podcast ID", serialization_alias="podcastId")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(..., description="ISO 639-1 language code", serialization_alias="languageCode")
    target_duration_minutes: int = Field(..., description="Target episode duration in minutes", serialization_alias="targetDurationMinutes")
    topic_focus: str | None = Field(None, description="Topic focus description", serialization_alias="topicFocus")
    topic_keywords: list[str] = Field(default_factory=list, description="Topic keywords", serialization_alias="topicKeywords")
    owner_username: str | None = Field(None, description="Owner username", serialization_alias="ownerUsername")
    episode_count: int = Field(..., description="Total published episode count", serialization_alias="episodeCount")
    created_at: datetime = Field(..., description="Creation timestamp", serialization_alias="createdAt")
    last_episode_date: datetime | None = Field(None, description="Date of most recent episode", serialization_alias="lastEpisodeDate")
    is_public: bool = Field(..., description="Public visibility status (always True)", serialization_alias="isPublic")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "podcastId": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast covering AI, startups, and innovation",
                "languageCode": "en",
                "targetDurationMinutes": 20,
                "topicFocus": "Technology trends, AI developments, startup ecosystem",
                "topicKeywords": ["technology", "AI", "startups", "innovation"],
                "ownerUsername": "techhost",
                "episodeCount": 45,
                "createdAt": "2025-01-15T10:00:00Z",
                "lastEpisodeDate": "2025-10-30T08:00:00Z",
                "isPublic": True,
            }
        },
    )


class PublicPodcastListResponse(BaseModel):
    """Schema for paginated list of public podcasts."""

    items: list[PublicPodcastSummary] = Field(..., description="List of public podcasts")
    total: int = Field(..., description="Total number of public podcasts matching filters")
    limit: int = Field(..., description="Page size limit")
    offset: int = Field(..., description="Pagination offset")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [
                    {
                        "podcastId": 1,
                        "title": "Tech News Daily",
                        "description": "Daily technology news podcast",
                        "languageCode": "en",
                        "topicKeywords": ["technology", "AI"],
                        "ownerUsername": "techhost",
                        "episodeCount": 45,
                        "createdAt": "2025-01-15T10:00:00Z",
                        "isPublic": True,
                    }
                ],
                "total": 150,
                "limit": 20,
                "offset": 0,
            }
        }
    )


class PublicPodcastSearchParams(BaseModel):
    """Query parameters for public podcast search and filtering."""

    search: str | None = Field(None, max_length=200, description="Search term for title/description")
    language: str | None = Field(None, pattern="^[a-z]{2}$", description="ISO 639-1 language code filter")
    topic: str | None = Field(None, max_length=100, description="Topic keyword filter")
    order_by: Literal["created_at", "title", "episode_count"] = Field(
        default="created_at", description="Sort field", alias="orderBy"
    )
    order_direction: Literal["asc", "desc"] = Field(default="desc", description="Sort direction", alias="orderDirection")
    limit: int = Field(default=20, ge=1, le=100, description="Page size (max 100)")
    offset: int = Field(default=0, ge=0, description="Pagination offset")

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "search": "technology",
                "language": "en",
                "topic": "AI",
                "orderBy": "created_at",
                "orderDirection": "desc",
                "limit": 20,
                "offset": 0,
            }
        }
    )
