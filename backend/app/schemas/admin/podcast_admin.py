"""
Admin API Schemas for Podcasts CRUD (DD-F005 Phase 2).

Admin-specific request/response schemas with full CRUD support.
Reuses validation from DD-F004 podcast_wizard.py where applicable.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime

from app.schemas.podcast_wizard import SegmentMix, PublicationSchedule


class PodcastAdminCreateRequest(BaseModel):
    """
    Admin request schema for creating a podcast.

    Supports full configuration including user assignment,
    relations, and scheduling.
    """

    user_id: int = Field(..., description="Owner user ID", gt=0)
    title: str = Field(..., min_length=1, max_length=200, description="Podcast title")
    description: Optional[str] = Field(None, description="Podcast description")
    language_code: str = Field(
        default="en",
        min_length=2,
        max_length=10,
        description="Language code (ISO 639-1)"
    )
    target_duration_minutes: int = Field(
        default=15,
        ge=5,
        le=120,
        description="Target episode duration"
    )
    status: Optional[str] = Field(default="active", description="Podcast status")

    # Segment configuration (DD-F004 validation)
    segment_mix: Optional[SegmentMix] = Field(
        None,
        description="Episode segment configuration (optional for admin)"
    )

    # Scheduling
    episode_frequency: str = Field(
        default="manual",
        description="Episode frequency (daily/weekly/weekly_custom/monthly/manual)"
    )
    publication_schedule: Optional[PublicationSchedule] = Field(
        None,
        description="Publication schedule configuration"
    )

    # Relations
    content_area_ids: List[int] = Field(
        ...,
        min_length=1,
        description="Content area IDs"
    )
    rss_source_ids: Optional[List[int]] = Field(
        default_factory=list,
        description="RSS source IDs"
    )
    eligible_host_casters: Optional[List[int]] = Field(
        default_factory=list,
        description="Eligible host caster IDs"
    )
    eligible_guest_casters: Optional[List[int]] = Field(
        default_factory=list,
        description="Eligible guest caster IDs"
    )

    @field_validator('episode_frequency')
    @classmethod
    def validate_frequency(cls, v: str) -> str:
        """Validate episode frequency enum"""
        valid = ['daily', 'weekly', 'weekly_custom', 'monthly', 'manual']
        if v not in valid:
            raise ValueError(f"episode_frequency must be one of {valid}")
        return v

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: Optional[str]) -> str:
        """Validate podcast status"""
        if v is None:
            return "active"
        valid = ['active', 'archived']
        if v not in valid:
            raise ValueError(f"status must be one of {valid}")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "user_id": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "language_code": "en",
                "target_duration_minutes": 20,
                "status": "active",
                "episode_frequency": "daily",
                "publication_schedule": {"timeOfDay": "09:00"},
                "segment_mix": {
                    "totalDurationMinutes": 20,
                    "segments": {
                        "intro": {"included": True, "estimatedMinutes": 1},
                        "news": {"included": True, "targetMinutes": 15},
                        "outro": {"included": True, "estimatedMinutes": 1}
                    }
                },
                "content_area_ids": [1, 2],
                "rss_source_ids": [1, 2],
                "eligible_host_casters": [1],
                "eligible_guest_casters": [2, 3]
            }
        }
    }


class PodcastAdminUpdateRequest(BaseModel):
    """
    Admin request schema for updating a podcast.

    All fields optional for partial updates.
    """

    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None)
    language_code: Optional[str] = Field(None, min_length=2, max_length=10)
    target_duration_minutes: Optional[int] = Field(None, ge=5, le=120)
    status: Optional[str] = Field(None)

    # Segment configuration
    segment_mix: Optional[SegmentMix] = Field(None)

    # Scheduling
    episode_frequency: Optional[str] = Field(None)
    publication_schedule: Optional[PublicationSchedule] = Field(None)

    # Relations (None means don't update, empty list means clear)
    content_area_ids: Optional[List[int]] = Field(None)
    rss_source_ids: Optional[List[int]] = Field(None)
    eligible_host_casters: Optional[List[int]] = Field(None)
    eligible_guest_casters: Optional[List[int]] = Field(None)

    @field_validator('episode_frequency')
    @classmethod
    def validate_frequency(cls, v: Optional[str]) -> Optional[str]:
        """Validate episode frequency enum"""
        if v is None:
            return v
        valid = ['daily', 'weekly', 'weekly_custom', 'monthly', 'manual']
        if v not in valid:
            raise ValueError(f"episode_frequency must be one of {valid}")
        return v

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        """Validate podcast status"""
        if v is None:
            return v
        valid = ['active', 'archived']
        if v not in valid:
            raise ValueError(f"status must be one of {valid}")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Updated Podcast Title",
                "description": "Updated description",
                "target_duration_minutes": 30,
                "status": "active"
            }
        }
    }


class BulkUpdateRequest(BaseModel):
    """Request schema for bulk status update"""

    ids: List[int] = Field(..., min_length=1, description="Podcast IDs to update")
    status: str = Field(..., description="New status")

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Validate podcast status"""
        valid = ['active', 'archived']
        if v not in valid:
            raise ValueError(f"status must be one of {valid}")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "ids": [1, 2, 3],
                "status": "archived"
            }
        }
    }


class PodcastAdminResponse(BaseModel):
    """
    Admin response schema for podcast.

    Includes all fields for admin management.
    """

    podcast_id: int = Field(..., description="Podcast ID")
    user_id: int = Field(..., description="Owner user ID")
    title: str = Field(..., description="Podcast title")
    description: Optional[str] = Field(None, description="Podcast description")
    language_code: str = Field(..., description="Language code")
    status: str = Field(..., description="Podcast status")
    target_duration_minutes: int = Field(..., description="Target episode duration")

    # Segment mix (returned as JSON)
    segment_mix: Optional[dict] = Field(None, description="Segment configuration")

    # Scheduling
    episode_frequency: str = Field(..., description="Episode frequency")
    publication_schedule: Optional[dict] = Field(None, description="Publication schedule")

    # Relations
    eligible_host_casters: Optional[List[int]] = Field(
        default_factory=list,
        description="Eligible host caster IDs"
    )
    eligible_guest_casters: Optional[List[int]] = Field(
        default_factory=list,
        description="Eligible guest caster IDs"
    )

    # Metadata
    is_active: bool = Field(..., description="Active status")
    created_date: datetime = Field(..., description="Creation timestamp")
    archived_at: Optional[datetime] = Field(None, description="Archive timestamp")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "podcast_id": 1,
                "user_id": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast",
                "language_code": "en",
                "status": "active",
                "target_duration_minutes": 20,
                "segment_mix": {
                    "totalDurationMinutes": 20,
                    "segments": {
                        "intro": {"included": True, "estimatedMinutes": 1},
                        "news": {"included": True, "targetMinutes": 15},
                        "outro": {"included": True, "estimatedMinutes": 1}
                    }
                },
                "episode_frequency": "daily",
                "publication_schedule": {"timeOfDay": "09:00"},
                "eligible_host_casters": [1],
                "eligible_guest_casters": [2, 3],
                "is_active": True,
                "created_date": "2025-11-07T10:00:00Z",
                "archived_at": None
            }
        }
    }


class BulkOperationResponse(BaseModel):
    """Response schema for bulk operations"""

    success: bool = Field(..., description="Operation success status")
    updated: Optional[int] = Field(None, description="Number of records updated")
    archived: Optional[int] = Field(None, description="Number of records archived")
    message: Optional[str] = Field(None, description="Operation message")

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "archived": 3,
                "message": "Successfully archived 3 podcasts"
            }
        }
    }
