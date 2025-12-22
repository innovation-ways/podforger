"""
Pydantic schemas for F058 - Enhanced Podcast View API.

Request/response models for cover images, voice samples, segments, and sharing.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

# ========== Cover Image Schemas ==========

class CoverImageUploadRequest(BaseModel):
    """Request schema for cover image upload with optional crop"""

    crop_x: int | None = Field(
        None,
        alias="cropX",
        description="X coordinate of crop area (pixels)"
    )
    crop_y: int | None = Field(
        None,
        alias="cropY",
        description="Y coordinate of crop area (pixels)"
    )
    crop_width: int | None = Field(
        None,
        alias="cropWidth",
        description="Width of crop area (pixels)"
    )
    crop_height: int | None = Field(
        None,
        alias="cropHeight",
        description="Height of crop area (pixels)"
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "cropX": 100,
                "cropY": 100,
                "cropWidth": 800,
                "cropHeight": 800
            }
        }
    )


# ========== Podcast Schemas ==========

class PodcastScheduleUpdate(BaseModel):
    """Publication schedule configuration"""

    time_of_day: str | None = Field(
        None,
        alias="timeOfDay",
        description="Time in HH:MM format"
    )
    day_of_week: str | None = Field(
        None,
        alias="dayOfWeek",
        description="Day of week (monday-sunday)"
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "dayOfWeek": "monday",
                "timeOfDay": "09:00"
            }
        }
    )


class PodcastUpdateRequest(BaseModel):
    """Request schema for podcast updates (F058)"""

    title: str | None = Field(None, max_length=200)
    description: str | None = None
    episode_frequency: str | None = Field(
        None,
        alias="episodeFrequency",
        description="daily, weekly, or manual"
    )
    publication_schedule: dict | None = Field(
        None,
        alias="publicationSchedule"
    )
    content_area_ids: list[int] | None = Field(
        None,
        alias="contentAreaIds",
        max_length=5,
        description="Max 5 content areas"
    )
    target_duration_minutes: int | float | None = Field(
        None,
        alias="targetDurationMinutes",
        ge=5,
        le=120,
        description="Target episode duration in minutes"
    )
    segment_mix: dict | None = Field(
        None,
        alias="segmentMix",
        description="Segment configuration (intro, news, topics, outro)"
    )
    host_caster_id: int | None = Field(
        None,
        alias="hostCasterId",
        description="Host caster ID"
    )
    guest_caster_ids: list[int] | None = Field(
        None,
        alias="guestCasterIds",
        description="Guest caster IDs"
    )

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "title": "Updated Podcast Title",
                "episodeFrequency": "weekly",
                "publicationSchedule": {"dayOfWeek": "monday", "timeOfDay": "09:00"},
                "contentAreaIds": [1, 2, 3],
                "targetDurationMinutes": 30,
                "segmentMix": {
                    "totalDurationMinutes": 30,
                    "segments": {
                        "intro": {"included": True, "targetMinutes": 2},
                        "news": {"included": True, "targetMinutes": 10},
                        "topics": {"included": True, "targetMinutes": 15},
                        "outro": {"included": True, "targetMinutes": 1}
                    }
                },
                "hostCasterId": 1,
                "guestCasterIds": [2, 3]
            }
        }
    )


class CasterResponse(BaseModel):
    """Caster response for enhanced detail"""

    caster_id: int = Field(..., serialization_alias="casterId")
    caster_name: str = Field(..., serialization_alias="casterName")
    role: str
    language_code: str = Field(..., serialization_alias="languageCode")

    model_config = ConfigDict(from_attributes=True)


class ContentAreaResponse(BaseModel):
    """Content area response"""

    area_id: int = Field(..., serialization_alias="areaId")
    area_name: str = Field(..., serialization_alias="areaName")
    area_description: str | None = Field(
        None,
        serialization_alias="areaDescription"
    )

    model_config = ConfigDict(from_attributes=True)


class PodcastStatsResponse(BaseModel):
    """Podcast statistics"""

    episode_count: int = Field(..., serialization_alias="episodeCount")
    last_episode_date: datetime | None = Field(
        None,
        serialization_alias="lastEpisodeDate"
    )
    total_duration_minutes: int = Field(
        ...,
        serialization_alias="totalDurationMinutes"
    )

    model_config = ConfigDict(from_attributes=True)


class EnhancedPodcastDetailResponse(BaseModel):
    """Enhanced podcast detail with eager-loaded data (F058)"""

    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: str | None
    language_code: str = Field(..., serialization_alias="languageCode")
    episode_frequency: str = Field(..., serialization_alias="episodeFrequency")
    publication_schedule: dict | None = Field(
        None,
        serialization_alias="publicationSchedule"
    )
    casters: list[CasterResponse]
    content_areas: list[ContentAreaResponse] = Field(
        ...,
        serialization_alias="contentAreas"
    )
    stats: PodcastStatsResponse
    cover_image_url: str | None = Field(
        None,
        serialization_alias="coverImageUrl",
        description="Cover image URL (API endpoint)"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "podcastId": 1,
                "title": "Tech News Daily",
                "description": "Daily tech news podcast",
                "languageCode": "en",
                "episodeFrequency": "daily",
                "publicationSchedule": {"timeOfDay": "09:00"},
                "casters": [{"casterId": 1, "casterName": "Alex", "role": "host", "languageCode": "en"}],
                "contentAreas": [{"areaId": 1, "areaName": "Technology", "areaDescription": "Tech news"}],
                "stats": {"episodeCount": 10, "lastEpisodeDate": "2025-11-12T00:00:00Z", "totalDurationMinutes": 150}
            }
        }
    )


# ========== Episode Schemas ==========

class SegmentResponse(BaseModel):
    """Episode segment response"""

    segment_id: int = Field(..., serialization_alias="segmentId")
    segment_order: int = Field(..., serialization_alias="segmentOrder")
    segment_type: str = Field(..., serialization_alias="segmentType")
    script_text: str = Field(..., serialization_alias="scriptText")
    audio_file_path: str | None = Field(
        None,
        serialization_alias="audioFilePath"
    )
    audio_duration_seconds: int | None = Field(
        None,
        serialization_alias="audioDurationSeconds"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "segmentId": 1,
                "segmentOrder": 1,
                "segmentType": "intro",
                "scriptText": "Welcome to Tech News Daily...",
                "audioFilePath": "/audio/segments/intro_123.mp3",
                "audioDurationSeconds": 30
            }
        }
    )


class EpisodeMetadataUpdateRequest(BaseModel):
    """Request schema for episode metadata updates"""

    title: str | None = Field(None, max_length=200)
    description: str | None = None

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "title": "Updated Episode Title",
                "description": "Updated episode description"
            }
        }
    )


class EpisodeShareResponse(BaseModel):
    """Response for episode share token generation"""

    token: str = Field(..., description="JWT share token")
    expires_hours: int = Field(
        ...,
        serialization_alias="expiresHours",
        description="Token expiry in hours"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "expiresHours": 72
            }
        }
    )
