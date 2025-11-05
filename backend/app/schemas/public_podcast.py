"""
Pydantic schemas for Public Podcast Discovery API (DD-17).

Response schemas for publicly accessible podcast discovery without authentication.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class PublicPodcastSummary(BaseModel):
    """Schema for public podcast summary in list view."""

    podcast_id: int = Field(..., description="Podcast ID")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(..., description="ISO 639-1 language code")
    topic_keywords: list[str] = Field(default_factory=list, description="Topic keywords")
    owner_username: str = Field(..., description="Owner username")
    episode_count: int = Field(..., description="Total published episode count")
    created_at: datetime = Field(..., description="Creation timestamp")
    is_public: bool = Field(..., description="Public visibility status (always True in this context)")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "podcast_id": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast covering AI, startups, and innovation",
                "language_code": "en",
                "topic_keywords": ["technology", "AI", "startups"],
                "owner_username": "techhost",
                "episode_count": 45,
                "created_at": "2025-01-15T10:00:00Z",
                "is_public": True,
            }
        },
    }


class PublicPodcastDetail(BaseModel):
    """Schema for public podcast detail view."""

    podcast_id: int = Field(..., description="Podcast ID")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(..., description="ISO 639-1 language code")
    target_duration_minutes: int = Field(..., description="Target episode duration in minutes")
    topic_focus: str | None = Field(None, description="Topic focus description")
    topic_keywords: list[str] = Field(default_factory=list, description="Topic keywords")
    owner_username: str = Field(..., description="Owner username")
    episode_count: int = Field(..., description="Total published episode count")
    created_at: datetime = Field(..., description="Creation timestamp")
    last_episode_date: datetime | None = Field(None, description="Date of most recent episode")
    is_public: bool = Field(..., description="Public visibility status (always True)")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "podcast_id": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast covering AI, startups, and innovation",
                "language_code": "en",
                "target_duration_minutes": 20,
                "topic_focus": "Technology trends, AI developments, startup ecosystem",
                "topic_keywords": ["technology", "AI", "startups", "innovation"],
                "owner_username": "techhost",
                "episode_count": 45,
                "created_at": "2025-01-15T10:00:00Z",
                "last_episode_date": "2025-10-30T08:00:00Z",
                "is_public": True,
            }
        },
    }


class PublicPodcastListResponse(BaseModel):
    """Schema for paginated list of public podcasts."""

    items: list[PublicPodcastSummary] = Field(..., description="List of public podcasts")
    total: int = Field(..., description="Total number of public podcasts matching filters")
    limit: int = Field(..., description="Page size limit")
    offset: int = Field(..., description="Pagination offset")

    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [
                    {
                        "podcast_id": 1,
                        "title": "Tech News Daily",
                        "description": "Daily technology news podcast",
                        "language_code": "en",
                        "topic_keywords": ["technology", "AI"],
                        "owner_username": "techhost",
                        "episode_count": 45,
                        "created_at": "2025-01-15T10:00:00Z",
                        "is_public": True,
                    }
                ],
                "total": 150,
                "limit": 20,
                "offset": 0,
            }
        }
    }


class PublicPodcastSearchParams(BaseModel):
    """Query parameters for public podcast search and filtering."""

    search: str | None = Field(None, max_length=200, description="Search term for title/description")
    language: str | None = Field(None, pattern="^[a-z]{2}$", description="ISO 639-1 language code filter")
    topic: str | None = Field(None, max_length=100, description="Topic keyword filter")
    order_by: Literal["created_at", "title", "episode_count"] = Field(
        default="created_at", description="Sort field"
    )
    order_direction: Literal["asc", "desc"] = Field(default="desc", description="Sort direction")
    limit: int = Field(default=20, ge=1, le=100, description="Page size (max 100)")
    offset: int = Field(default=0, ge=0, description="Pagination offset")

    model_config = {
        "json_schema_extra": {
            "example": {
                "search": "technology",
                "language": "en",
                "topic": "AI",
                "order_by": "created_at",
                "order_direction": "desc",
                "limit": 20,
                "offset": 0,
            }
        }
    }
