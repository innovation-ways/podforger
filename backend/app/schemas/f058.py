"""
Pydantic schemas for F058 - Enhanced Podcast View API.

Request/response models for cover images, voice samples, segments, and sharing.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# ========== Cover Image Schemas ==========

class CoverImageUploadRequest(BaseModel):
    """Request schema for cover image upload with optional crop"""

    crop_x: Optional[int] = Field(None, description="X coordinate of crop area (pixels)")
    crop_y: Optional[int] = Field(None, description="Y coordinate of crop area (pixels)")
    crop_width: Optional[int] = Field(None, description="Width of crop area (pixels)")
    crop_height: Optional[int] = Field(None, description="Height of crop area (pixels)")

    model_config = {
        "json_schema_extra": {
            "example": {
                "crop_x": 100,
                "crop_y": 100,
                "crop_width": 800,
                "crop_height": 800
            }
        }
    }


# ========== Podcast Schemas ==========

class PodcastScheduleUpdate(BaseModel):
    """Publication schedule configuration"""

    time_of_day: Optional[str] = Field(None, description="Time in HH:MM format")
    day_of_week: Optional[str] = Field(None, description="Day of week (monday-sunday)")

    model_config = {
        "json_schema_extra": {
            "example": {
                "day_of_week": "monday",
                "time_of_day": "09:00"
            }
        }
    }


class PodcastUpdateRequest(BaseModel):
    """Request schema for podcast updates (F058)"""

    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    episode_frequency: Optional[str] = Field(None, description="daily, weekly, or manual")
    publication_schedule: Optional[dict] = None
    content_area_ids: Optional[List[int]] = Field(None, max_length=5, description="Max 5 content areas")

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Updated Podcast Title",
                "episode_frequency": "weekly",
                "publication_schedule": {"day_of_week": "monday", "time_of_day": "09:00"},
                "content_area_ids": [1, 2, 3]
            }
        }
    }


class CasterResponse(BaseModel):
    """Caster response for enhanced detail"""

    caster_id: int
    caster_name: str
    role: str
    language_code: str

    model_config = {"from_attributes": True}


class ContentAreaResponse(BaseModel):
    """Content area response"""

    area_id: int
    area_name: str
    area_description: Optional[str]

    model_config = {"from_attributes": True}


class PodcastStatsResponse(BaseModel):
    """Podcast statistics"""

    episode_count: int
    last_episode_date: Optional[datetime]
    total_duration_minutes: int


class EnhancedPodcastDetailResponse(BaseModel):
    """Enhanced podcast detail with eager-loaded data (F058)"""

    podcast_id: int
    title: str
    description: Optional[str]
    language_code: str
    episode_frequency: str
    publication_schedule: Optional[dict]
    casters: List[CasterResponse]
    content_areas: List[ContentAreaResponse]
    stats: PodcastStatsResponse

    model_config = {
        "json_schema_extra": {
            "example": {
                "podcast_id": 1,
                "title": "Tech News Daily",
                "description": "Daily tech news podcast",
                "language_code": "en",
                "episode_frequency": "daily",
                "publication_schedule": {"time_of_day": "09:00"},
                "casters": [{"caster_id": 1, "caster_name": "Alex", "role": "host", "language_code": "en"}],
                "content_areas": [{"area_id": 1, "area_name": "Technology", "area_description": "Tech news"}],
                "stats": {"episode_count": 10, "last_episode_date": "2025-11-12T00:00:00Z", "total_duration_minutes": 150}
            }
        }
    }


# ========== Episode Schemas ==========

class SegmentResponse(BaseModel):
    """Episode segment response"""

    segment_id: int
    segment_order: int
    segment_type: str
    script_text: str
    audio_file_path: Optional[str]
    audio_duration_seconds: Optional[int]

    model_config = {
        "json_schema_extra": {
            "example": {
                "segment_id": 1,
                "segment_order": 1,
                "segment_type": "intro",
                "script_text": "Welcome to Tech News Daily...",
                "audio_file_path": "/audio/segments/intro_123.mp3",
                "audio_duration_seconds": 30
            }
        }
    }


class EpisodeMetadataUpdateRequest(BaseModel):
    """Request schema for episode metadata updates"""

    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Updated Episode Title",
                "description": "Updated episode description"
            }
        }
    }


class EpisodeShareResponse(BaseModel):
    """Response for episode share token generation"""

    token: str = Field(..., description="JWT share token")
    expires_hours: int = Field(..., description="Token expiry in hours")

    model_config = {
        "json_schema_extra": {
            "example": {
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "expires_hours": 72
            }
        }
    }
