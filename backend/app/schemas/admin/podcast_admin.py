"""
Admin API Schemas for Podcasts CRUD (DD-F005 Phase 2).

Admin-specific request/response schemas with full CRUD support.
Reuses validation from DD-F004 podcast_wizard.py where applicable.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

from app.schemas.podcast_wizard import PublicationSchedule, SegmentMix


class PodcastAdminCreateRequest(BaseModel):
    """
    Admin request schema for creating a podcast.

    Supports full configuration including user assignment,
    relations, and scheduling.
    """

    user_id: int = Field(..., description="Owner user ID", gt=0)
    title: str = Field(..., min_length=1, max_length=200, description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(
        default="en", min_length=2, max_length=10, description="Language code (ISO 639-1)"
    )
    target_duration_minutes: int = Field(
        default=15, ge=5, le=120, description="Target episode duration"
    )
    status: str | None = Field(default="active", description="Podcast status")

    # Segment configuration (DD-F004 validation)
    segment_mix: SegmentMix | None = Field(
        None, description="Episode segment configuration (optional for admin)"
    )

    # Scheduling
    episode_frequency: str = Field(
        default="manual",
        description="Episode frequency (daily/weekly/weekly_custom/monthly/manual)",
    )
    publication_schedule: PublicationSchedule | None = Field(
        None, description="Publication schedule configuration"
    )

    # Relations
    content_area_ids: list[int] = Field(..., min_length=1, description="Content area IDs")
    rss_source_ids: list[int] | None = Field(default_factory=lambda: [], description="RSS source IDs")
    eligible_host_casters: list[int] | None = Field(
        default_factory=lambda: [], description="Eligible host caster IDs"
    )
    eligible_guest_casters: list[int] | None = Field(
        default_factory=lambda: [], description="Eligible guest caster IDs"
    )

    @field_validator("episode_frequency")
    @classmethod
    def validate_frequency(cls, v: str) -> str:
        """Validate episode frequency enum"""
        valid = ["daily", "weekly", "weekly_custom", "monthly", "manual"]
        if v not in valid:
            raise ValueError(f"episode_frequency must be one of {valid}")
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str:
        """Validate podcast status"""
        if v is None:
            return "active"
        valid = ["active", "archived"]
        if v not in valid:
            raise ValueError(f"status must be one of {valid}")
        return v

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "userId": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "languageCode": "en",
                "targetDurationMinutes": 20,
                "status": "active",
                "episodeFrequency": "daily",
                "publicationSchedule": {"timeOfDay": "09:00"},
                "segmentMix": {
                    "totalDurationMinutes": 20,
                    "segments": {
                        "intro": {"included": True, "estimatedMinutes": 1},
                        "news": {"included": True, "targetMinutes": 15},
                        "outro": {"included": True, "estimatedMinutes": 1},
                    },
                },
                "contentAreaIds": [1, 2],
                "rssSourceIds": [1, 2],
                "eligibleHostCasters": [1],
                "eligibleGuestCasters": [2, 3],
            }
        },
    )


class PodcastAdminUpdateRequest(BaseModel):
    """
    Admin request schema for updating a podcast.

    All fields optional for partial updates.
    """

    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None)
    language_code: str | None = Field(None, min_length=2, max_length=10)
    target_duration_minutes: int | None = Field(None, ge=5, le=120)
    status: str | None = Field(None)

    # Segment configuration
    segment_mix: SegmentMix | None = Field(None)

    # Scheduling
    episode_frequency: str | None = Field(None)
    publication_schedule: PublicationSchedule | None = Field(None)

    # Relations (None means don't update, empty list means clear)
    content_area_ids: list[int] | None = Field(None)
    rss_source_ids: list[int] | None = Field(None)
    eligible_host_casters: list[int] | None = Field(None)
    eligible_guest_casters: list[int] | None = Field(None)

    @field_validator("episode_frequency")
    @classmethod
    def validate_frequency(cls, v: str | None) -> str | None:
        """Validate episode frequency enum"""
        if v is None:
            return v
        valid = ["daily", "weekly", "weekly_custom", "monthly", "manual"]
        if v not in valid:
            raise ValueError(f"episode_frequency must be one of {valid}")
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        """Validate podcast status"""
        if v is None:
            return v
        valid = ["active", "archived"]
        if v not in valid:
            raise ValueError(f"status must be one of {valid}")
        return v

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "title": "Updated Podcast Title",
                "description": "Updated description",
                "targetDurationMinutes": 30,
                "status": "active",
            }
        },
    )


class BulkUpdateRequest(BaseModel):
    """Request schema for bulk status update"""

    ids: list[int] = Field(..., min_length=1, description="Podcast IDs to update")
    status: str = Field(..., description="New status")

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Validate podcast status"""
        valid = ["active", "archived"]
        if v not in valid:
            raise ValueError(f"status must be one of {valid}")
        return v

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={"example": {"ids": [1, 2, 3], "status": "archived"}},
    )


class PodcastAdminResponse(BaseModel):
    """
    Admin response schema for podcast.

    Includes all fields for admin management.
    """

    podcast_id: int = Field(..., description="Podcast ID")
    user_id: int = Field(..., description="Owner user ID")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(..., description="Language code")
    status: str = Field(..., description="Podcast status")
    target_duration_minutes: int = Field(..., description="Target episode duration")

    # Segment mix (returned as JSON)
    segment_mix: dict | None = Field(None, description="Segment configuration")

    # Scheduling
    episode_frequency: str = Field(..., description="Episode frequency")
    publication_schedule: dict | None = Field(None, description="Publication schedule")

    # Relations
    eligible_host_casters: list[int] | None = Field(
        default_factory=lambda: [], description="Eligible host caster IDs"
    )
    eligible_guest_casters: list[int] | None = Field(
        default_factory=lambda: [], description="Eligible guest caster IDs"
    )

    # Metadata
    is_active: bool = Field(..., description="Active status")
    created_date: datetime = Field(..., description="Creation timestamp")
    archived_at: datetime | None = Field(None, description="Archive timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "podcastId": 1,
                "userId": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "languageCode": "en",
                "status": "active",
                "targetDurationMinutes": 20,
                "segmentMix": {
                    "totalDurationMinutes": 20,
                    "segments": {
                        "intro": {"included": True, "estimatedMinutes": 1},
                        "news": {"included": True, "targetMinutes": 15},
                        "outro": {"included": True, "estimatedMinutes": 1},
                    },
                },
                "episodeFrequency": "daily",
                "publicationSchedule": {"timeOfDay": "09:00"},
                "eligibleHostCasters": [1],
                "eligibleGuestCasters": [2, 3],
                "isActive": True,
                "createdDate": "2025-11-07T10:00:00Z",
                "archivedAt": None,
            }
        },
    )


class BulkOperationResponse(BaseModel):
    """Response schema for bulk operations"""

    success: bool = Field(..., description="Operation success status")
    updated: int | None = Field(None, description="Number of records updated")
    archived: int | None = Field(None, description="Number of records archived")
    message: str | None = Field(None, description="Operation message")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        json_schema_extra={
            "example": {
                "success": True,
                "archived": 3,
                "message": "Successfully archived 3 podcasts",
            }
        },
    )
