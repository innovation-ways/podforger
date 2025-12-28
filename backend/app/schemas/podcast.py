"""
Pydantic schemas for Podcast Management API (DD-11).

Request and response schemas with validation for podcast operations.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.content_area import ContentAreaResponse


class PodcastCreate(BaseModel):
    """Schema for creating a new podcast."""

    title: str = Field(..., min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=500, description="Podcast description")
    # F095: LLM Generation Instructions (private, not visible to public)
    description_llm: str | None = Field(
        None,
        max_length=5000,
        description="Private AI generation instructions (not visible to public)",
        alias="descriptionLlm",
    )
    language_code: str = Field(
        default="en",
        pattern="^[a-z]{2}$",
        description="ISO 639-1 language code",
        alias="languageCode",
    )
    target_duration_minutes: int | float = Field(
        default=15,
        ge=5,
        le=120,
        description="Target episode duration (5-120 minutes)",
        alias="targetDurationMinutes",
    )
    topic_focus: str | None = Field(
        None, max_length=500, description="Topic focus description", alias="topicFocus"
    )
    eligible_host_casters: list[int] | None = Field(
        default=None, description="List of eligible host caster IDs", alias="eligibleHostCasters"
    )
    eligible_guest_casters: list[int] | None = Field(
        default=None, description="List of eligible guest caster IDs", alias="eligibleGuestCasters"
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "descriptionLlm": "Focus on practical applications. Use accessible language for developers.",
                "languageCode": "en",
                "targetDurationMinutes": 20,
                "topicFocus": "Technology, startups, AI",
                "eligibleHostCasters": [1, 2],
                "eligibleGuestCasters": [3, 4],
            }
        },
    )


class PodcastUpdate(BaseModel):
    """Schema for updating an existing podcast (partial update)."""

    title: str | None = Field(None, min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, max_length=500, description="Podcast description")
    # F095: LLM Generation Instructions (private, not visible to public)
    description_llm: str | None = Field(
        None,
        max_length=5000,
        description="Private AI generation instructions (not visible to public)",
        alias="descriptionLlm",
    )
    language_code: str | None = Field(
        None, pattern="^[a-z]{2}$", description="ISO 639-1 language code", alias="languageCode"
    )
    target_duration_minutes: int | float | None = Field(
        None, ge=5, le=120, description="Target episode duration", alias="targetDurationMinutes"
    )
    topic_focus: str | None = Field(
        None, max_length=500, description="Topic focus description", alias="topicFocus"
    )
    eligible_host_casters: list[int] | None = Field(
        None, description="List of eligible host caster IDs", alias="eligibleHostCasters"
    )
    eligible_guest_casters: list[int] | None = Field(
        None, description="List of eligible guest caster IDs", alias="eligibleGuestCasters"
    )
    content_area_ids: list[int] | None = Field(
        None, max_length=5, description="List of content area IDs (max 5)", alias="contentAreaIds"
    )
    is_active: bool | None = Field(
        None, description="Enable/disable automatic episode generation", alias="isActive"
    )
    # F058: Additional fields for segment editing and scheduling
    segment_mix: dict | None = Field(
        None, description="Segment configuration (intro, news, topics, outro)", alias="segmentMix"
    )
    episode_frequency: str | None = Field(
        None,
        description="Episode generation frequency (daily, weekly, manual)",
        alias="episodeFrequency",
    )
    publication_schedule: dict | None = Field(
        None, description="Publication schedule configuration", alias="publicationSchedule"
    )
    host_caster_id: int | None = Field(None, description="Host caster ID", alias="hostCasterId")
    guest_caster_ids: list[int] | None = Field(
        None, description="Guest caster IDs", alias="guestCasterIds"
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "title": "Updated Podcast Title",
                "targetDurationMinutes": 30,
                "isActive": True,
                "descriptionLlm": "Updated AI generation instructions",
            }
        },
    )


class EpisodeStats(BaseModel):
    """Episode statistics for podcast list view."""

    total: int = Field(0, description="Total number of episodes")
    published: int = Field(0, description="Number of published episodes")
    draft: int = Field(0, description="Number of draft episodes")
    generating: int = Field(0, description="Number of generating episodes")
    last_generated_date: str | None = Field(
        None, description="Last episode generation date", serialization_alias="lastGeneratedDate"
    )

    model_config = ConfigDict(from_attributes=True)


class PodcastResponse(BaseModel):
    """Schema for podcast response."""

    podcast_id: int = Field(..., description="Podcast ID", serialization_alias="podcastId")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    # F095: LLM Generation Instructions (private, owner only)
    description_llm: str | None = Field(
        None,
        description="Private AI generation instructions (owner only)",
        serialization_alias="descriptionLlm",
    )
    language_code: str = Field(
        ..., description="ISO 639-1 language code", serialization_alias="languageCode"
    )
    target_duration_minutes: int | float = Field(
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
    content_areas: list[ContentAreaResponse] = Field(
        default_factory=list,
        description="List of content areas for this podcast",
        serialization_alias="contentAreas",
    )
    content_area_ids: list[int] = Field(
        default_factory=list,
        description="List of content area IDs (for frontend convenience)",
        serialization_alias="contentAreaIds",
    )
    is_active: bool = Field(..., description="Active status", serialization_alias="isActive")
    cover_image_url: str | None = Field(
        None, description="Cover image URL (API endpoint)", serialization_alias="coverImageUrl"
    )
    created_date: datetime = Field(
        ..., description="Creation timestamp", serialization_alias="createdDate"
    )
    episode_stats: EpisodeStats | None = Field(
        None, description="Episode statistics", serialization_alias="episodeStats"
    )
    segment_mix: dict | None = Field(
        None,
        description="Segment configuration (intro, news, topics, outro)",
        serialization_alias="segmentMix",
    )
    episode_frequency: str | None = Field(
        None,
        description="Episode generation frequency",
        serialization_alias="episodeFrequency",
    )
    publication_schedule: dict | None = Field(
        None,
        description="Publication schedule configuration",
        serialization_alias="publicationSchedule",
    )
    host_caster_id: int | None = Field(
        None,
        description="Host caster ID",
        serialization_alias="hostCasterId",
    )
    guest_caster_ids: list[int] | None = Field(
        None,
        description="Guest caster IDs",
        serialization_alias="guestCasterIds",
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "podcastId": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "descriptionLlm": "Focus on practical applications. Use accessible language for developers.",
                "languageCode": "en",
                "targetDurationMinutes": 20,
                "topicFocus": "Technology, startups, AI",
                "eligibleHostCasters": [1, 2],
                "eligibleGuestCasters": [3, 4],
                "contentAreas": [],
                "contentAreaIds": [],
                "isActive": True,
                "createdDate": "2025-10-25T10:00:00Z",
                "segmentMix": {
                    "totalDurationMinutes": 30,
                    "segments": {
                        "intro": {"included": True, "targetMinutes": 2},
                        "news": {"included": True, "targetMinutes": 10},
                        "topics": {"included": True, "targetMinutes": 15},
                        "outro": {"included": True, "targetMinutes": 1},
                    },
                },
            }
        },
    )


class PodcastList(BaseModel):
    """Schema for paginated podcast list response."""

    items: list[PodcastResponse] = Field(..., description="List of podcasts")
    total_count: int = Field(
        ...,
        description="Total number of podcasts matching filter",
        serialization_alias="totalCount",
    )
    page: int = Field(..., description="Current page number")
    page_size: int = Field(..., description="Items per page", serialization_alias="pageSize")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [
                    {
                        "podcastId": 1,
                        "title": "Tech News Daily",
                        "description": "Daily technology news podcast",
                        "languageCode": "en",
                        "targetDurationMinutes": 20,
                        "topicFocus": "Technology, startups, AI",
                        "eligibleHostCasters": [1, 2],
                        "eligibleGuestCasters": [3, 4],
                        "contentAreas": [],
                        "contentAreaIds": [],
                        "isActive": True,
                        "createdDate": "2025-10-25T10:00:00Z",
                    }
                ],
                "totalCount": 1,
                "page": 1,
                "pageSize": 20,
            }
        }
    )


class PodcastStats(BaseModel):
    """Schema for podcast statistics response."""

    episode_count: int = Field(
        ..., description="Total number of episodes", serialization_alias="episodeCount"
    )
    last_episode_date: datetime | None = Field(
        None, description="Date of last episode", serialization_alias="lastEpisodeDate"
    )
    total_duration_minutes: int = Field(
        ...,
        description="Total duration of all episodes in minutes",
        serialization_alias="totalDurationMinutes",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "episodeCount": 15,
                "lastEpisodeDate": "2025-10-24T14:00:00Z",
                "totalDurationMinutes": 450,
            }
        }
    )


class UserPodcastCreate(BaseModel):
    """Schema for adding user to podcast (collaboration)."""

    user_id: int = Field(..., gt=0, description="User ID to add", alias="userId")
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

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={"example": {"userId": 2, "role": "editor"}},
    )


class UserPodcastResponse(BaseModel):
    """Schema for user-podcast relationship response."""

    id: int = Field(..., description="Relationship ID")
    user_id: int = Field(..., description="User ID", serialization_alias="userId")
    podcast_id: int = Field(..., description="Podcast ID", serialization_alias="podcastId")
    role: str = Field(..., description="User role (owner/editor/viewer)")
    created_date: datetime = Field(
        ..., description="Creation timestamp", serialization_alias="createdDate"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "userId": 2,
                "podcastId": 1,
                "role": "editor",
                "createdDate": "2025-10-25T10:00:00Z",
            }
        },
    )
