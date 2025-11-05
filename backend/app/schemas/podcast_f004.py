"""
Enhanced podcast schemas for DD-F004 implementation.

Includes content areas, cover image, and additional fields.
"""

from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.schemas.content_area import ContentAreaResponse


class SegmentMix(BaseModel):
    """Schema for podcast segment configuration."""
    include_intro: bool = Field(default=True)
    include_news: bool = Field(default=True)
    include_topics: bool = Field(default=True)
    include_outro: bool = Field(default=True)


class PublicationSchedule(BaseModel):
    """Schema for podcast publication schedule."""
    day_of_week: Optional[int] = Field(None, ge=0, le=6)  # 0=Monday, 6=Sunday
    time_of_day: str = Field(default="09:00")  # HH:MM format


class PodcastBase(BaseModel):
    """Base schema for podcasts."""
    title: str = Field(..., max_length=200)
    description: Optional[str] = None
    language: str = Field(default="en", max_length=10)
    target_duration_minutes: int = Field(default=20, ge=5, le=120)


class PodcastCreateRequest(PodcastBase):
    """Request schema for creating a podcast."""
    cover_image_url: Optional[str] = Field(None, max_length=500)
    segment_mix: Optional[SegmentMix] = Field(default_factory=SegmentMix)
    episode_frequency: str = Field(default="weekly")  # daily, weekly, manual
    publication_schedule: Optional[PublicationSchedule] = None
    host_caster_id: Optional[int] = None
    guest_caster_ids: List[int] = Field(default_factory=list)
    content_area_ids: List[int] = Field(..., min_length=1, max_length=5)
    status: str = Field(default="active")

    @field_validator('episode_frequency')
    @classmethod
    def validate_frequency(cls, v):
        if v not in ['daily', 'weekly', 'manual']:
            raise ValueError('episode_frequency must be daily, weekly, or manual')
        return v

    @field_validator('status')
    @classmethod
    def validate_status(cls, v):
        if v not in ['active', 'archived']:
            raise ValueError('status must be active or archived')
        return v


class PodcastUpdateRequest(BaseModel):
    """Request schema for updating a podcast."""
    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    language: Optional[str] = Field(None, max_length=10)
    cover_image_url: Optional[str] = Field(None, max_length=500)
    target_duration_minutes: Optional[int] = Field(None, ge=5, le=120)
    segment_mix: Optional[Dict[str, Any]] = None
    episode_frequency: Optional[str] = None
    publication_schedule: Optional[Dict[str, Any]] = None
    host_caster_id: Optional[int] = None
    guest_caster_ids: Optional[List[int]] = None
    content_area_ids: Optional[List[int]] = Field(None, min_length=1, max_length=5)

    @field_validator('episode_frequency')
    @classmethod
    def validate_frequency(cls, v):
        if v is not None and v not in ['daily', 'weekly', 'manual']:
            raise ValueError('episode_frequency must be daily, weekly, or manual')
        return v


class PodcastStatusUpdate(BaseModel):
    """Request schema for updating podcast status."""
    status: str = Field(...)

    @field_validator('status')
    @classmethod
    def validate_status(cls, v):
        if v not in ['active', 'archived']:
            raise ValueError('status must be active or archived')
        return v


class EpisodeStats(BaseModel):
    """Schema for podcast episode statistics."""
    total: int = 0
    published: int = 0
    draft: int = 0
    generating: int = 0


class PodcastResponseF004(PodcastBase):
    """Response schema for podcasts with DD-F004 fields."""
    podcast_id: int
    user_id: Optional[int] = None
    cover_image_url: Optional[str] = None
    status: str
    segment_mix: Optional[Dict[str, Any]] = None
    episode_frequency: Optional[str] = None
    publication_schedule: Optional[Dict[str, Any]] = None
    host_caster_id: Optional[int] = None
    guest_caster_ids: Optional[List[int]] = Field(default_factory=list)
    content_areas: List[ContentAreaResponse] = Field(default_factory=list)
    created_date: datetime
    archived_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PodcastDetailResponse(PodcastResponseF004):
    """Response schema for podcast with full details."""
    episode_stats: EpisodeStats
    # Can add more detailed fields here as needed


class CoverImageUploadResponse(BaseModel):
    """Response schema for cover image upload."""
    url: str