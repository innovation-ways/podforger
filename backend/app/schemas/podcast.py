"""
Pydantic schemas for Podcast Management API (DD-11).

Request and response schemas with validation for podcast operations.
"""

from datetime import datetime
from typing import List

from pydantic import BaseModel, Field, field_validator

from app.schemas.content_area import ContentAreaResponse


class PodcastCreate(BaseModel):
    """Schema for creating a new podcast."""

    title: str = Field(..., min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=1000, description="Podcast description")
    language_code: str = Field(
        default="en", pattern="^[a-z]{2}$", description="ISO 639-1 language code"
    )
    target_duration_minutes: int = Field(
        default=15, ge=5, le=120, description="Target episode duration (5-120 minutes)"
    )
    topic_focus: str | None = Field(None, max_length=500, description="Topic focus description")
    eligible_host_casters: list[int] | None = Field(
        default=None, description="List of eligible host caster IDs"
    )
    eligible_guest_casters: list[int] | None = Field(
        default=None, description="List of eligible guest caster IDs"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "language_code": "en",
                "target_duration_minutes": 20,
                "topic_focus": "Technology, startups, AI",
                "eligible_host_casters": [1, 2],
                "eligible_guest_casters": [3, 4],
            }
        }
    }


class PodcastUpdate(BaseModel):
    """Schema for updating an existing podcast (partial update)."""

    title: str | None = Field(None, min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=1000, description="Podcast description")
    language_code: str | None = Field(
        None, pattern="^[a-z]{2}$", description="ISO 639-1 language code"
    )
    target_duration_minutes: int | None = Field(
        None, ge=5, le=120, description="Target episode duration"
    )
    topic_focus: str | None = Field(None, max_length=500, description="Topic focus description")
    eligible_host_casters: list[int] | None = Field(
        None, description="List of eligible host caster IDs"
    )
    eligible_guest_casters: list[int] | None = Field(
        None, description="List of eligible guest caster IDs"
    )
    content_area_ids: List[int] | None = Field(
        None, max_length=5, description="List of content area IDs (max 5)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {"title": "Updated Podcast Title", "target_duration_minutes": 30}
        }
    }


class PodcastResponse(BaseModel):
    """Schema for podcast response."""

    podcast_id: int = Field(..., description="Podcast ID", serialization_alias="podcastId")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(
        ..., description="ISO 639-1 language code", serialization_alias="languageCode"
    )
    target_duration_minutes: int = Field(
        ...,
        description="Target episode duration in minutes",
        serialization_alias="targetDurationMinutes",
    )
    topic_focus: str | None = Field(
        None, description="Topic focus description", serialization_alias="topicFocus"
    )
    eligible_host_casters: list[int] | None = Field(
        default=None,
        description="List of eligible host caster IDs",
        serialization_alias="eligibleHostCasters",
    )
    eligible_guest_casters: list[int] | None = Field(
        default=None,
        description="List of eligible guest caster IDs",
        serialization_alias="eligibleGuestCasters",
    )
    content_areas: List[ContentAreaResponse] = Field(
        default_factory=list,
        description="List of content areas for this podcast",
        serialization_alias="contentAreas",
    )
    content_area_ids: List[int] = Field(
        default_factory=list,
        description="List of content area IDs (for frontend convenience)",
        serialization_alias="contentAreaIds",
    )
    is_active: bool = Field(..., description="Active status", serialization_alias="isActive")
    created_date: datetime = Field(
        ..., description="Creation timestamp", serialization_alias="createdDate"
    )

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "podcast_id": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "language_code": "en",
                "target_duration_minutes": 20,
                "topic_focus": "Technology, startups, AI",
                "eligible_host_casters": [1, 2],
                "eligible_guest_casters": [3, 4],
                "is_active": True,
                "created_date": "2025-10-25T10:00:00Z",
            }
        },
    }


class PodcastList(BaseModel):
    """Schema for paginated podcast list response."""

    items: list[PodcastResponse] = Field(..., description="List of podcasts")
    total_count: int = Field(..., description="Total number of podcasts matching filter")
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page")

    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [
                    {
                        "podcast_id": 1,
                        "title": "Tech News Daily",
                        "description": "Daily technology news podcast",
                        "language_code": "en",
                        "target_duration_minutes": 20,
                        "topic_focus": "Technology, startups, AI",
                        "eligible_host_casters": [1, 2],
                        "eligible_guest_casters": [3, 4],
                        "is_active": True,
                        "created_date": "2025-10-25T10:00:00Z",
                    }
                ],
                "total_count": 1,
                "page": 1,
                "page_size": 20,
            }
        }
    }


class PodcastStats(BaseModel):
    """Schema for podcast statistics response."""

    episode_count: int = Field(..., description="Total number of episodes")
    last_episode_date: datetime | None = Field(None, description="Date of last episode")
    total_duration_minutes: int = Field(
        ..., description="Total duration of all episodes in minutes"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "episode_count": 15,
                "last_episode_date": "2025-10-24T14:00:00Z",
                "total_duration_minutes": 450,
            }
        }
    }


class UserPodcastCreate(BaseModel):
    """Schema for adding user to podcast (collaboration)."""

    user_id: int = Field(..., gt=0, description="User ID to add")
    role: str = Field(
        ..., pattern="^(owner|editor|viewer)$", description="User role (owner/editor/viewer)"
    )

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        """Validate role is one of allowed values."""
        if v not in ("owner", "editor", "viewer"):
            raise ValueError("Role must be owner, editor, or viewer")
        return v

    model_config = {"json_schema_extra": {"example": {"user_id": 2, "role": "editor"}}}


class UserPodcastResponse(BaseModel):
    """Schema for user-podcast relationship response."""

    id: int = Field(..., description="Relationship ID")
    user_id: int = Field(..., description="User ID")
    podcast_id: int = Field(..., description="Podcast ID")
    role: str = Field(..., description="User role (owner/editor/viewer)")
    created_date: datetime = Field(..., description="Creation timestamp")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": 1,
                "user_id": 2,
                "podcast_id": 1,
                "role": "editor",
                "created_date": "2025-10-25T10:00:00Z",
            }
        },
    }
