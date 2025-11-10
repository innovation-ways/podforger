"""
Episode Pydantic schemas for API request/response validation.
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List
from datetime import datetime
from datetime import date as date_type
from decimal import Decimal


class EpisodeGenerateRequest(BaseModel):
    """Schema for episode generation request."""

    podcast_id: int = Field(..., description="Podcast ID")
    date: date_type = Field(..., description="Episode date (YYYY-MM-DD)")


class EpisodeRegenerateRequest(BaseModel):
    """Schema for episode regeneration request."""

    regenerate_topics: bool = Field(False, description="Regenerate topics")
    regenerate_scripts: bool = Field(True, description="Regenerate scripts")
    regenerate_audio: bool = Field(False, description="Regenerate audio")


class EpisodeResponse(BaseModel):
    """Schema for episode response."""

    episode_id: int
    podcast_id: int
    title: str
    description: Optional[str]
    date: date_type
    status: str
    duration_seconds: Optional[int]
    audio_file_path: Optional[str]
    script_generated_at: Optional[datetime]
    audio_generated_at: Optional[datetime]
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EpisodeSegmentResponse(BaseModel):
    """Schema for episode segment response."""

    segment_id: int
    episode_id: int
    topic_id: Optional[int]
    segment_type: str
    segment_order: int
    script_text: Optional[str]
    participating_casters: List[int]
    audio_file_path: Optional[str]
    duration_seconds: Optional[int]
    status: str
    llm_config_id: Optional[int]
    llm_cost: Optional[Decimal]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# DD-12: Additional schemas for Episode Management API

class EpisodeListItem(BaseModel):
    """Episode item in list view."""

    episode_id: int
    podcast_id: int
    episode_number: int
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    audio_file_path: Optional[str] = None
    audio_duration_seconds: Optional[int] = None
    total_cost_usd: float
    created_date: Optional[str] = None
    completed_date: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class EpisodeListResponse(BaseModel):
    """Paginated list of episodes."""

    total: int
    page: int
    per_page: int
    items: List[EpisodeListItem]

    model_config = ConfigDict(from_attributes=True)


class EpisodeArticleResponse(BaseModel):
    """Episode article association information."""

    article_id: int
    assigned_date: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class EpisodeDetailResponse(BaseModel):
    """Detailed episode information with relationships."""

    episode_id: int
    podcast_id: int
    podcast_title: Optional[str] = None
    episode_number: int
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    script_content: Optional[str] = None
    audio_file_path: Optional[str] = None
    audio_duration_seconds: Optional[int] = None
    audio_file_size_bytes: Optional[int] = None
    total_cost_usd: float
    created_date: Optional[str] = None
    completed_date: Optional[str] = None
    published_date: Optional[str] = None
    segments: List[EpisodeSegmentResponse]
    articles: List[EpisodeArticleResponse]

    model_config = ConfigDict(from_attributes=True)


class EpisodeGenerationRequest(BaseModel):
    """Request to trigger episode generation."""

    podcast_id: int = Field(..., description="Podcast ID to generate episode for", example=1)

    model_config = ConfigDict(from_attributes=True)


class EpisodeGenerationResponse(BaseModel):
    """Response from episode generation trigger."""

    episode_id: int
    podcast_id: int
    episode_number: int
    status: str

    model_config = ConfigDict(from_attributes=True)


class EpisodeStatusResponse(BaseModel):
    """Episode generation status with progress."""

    episode_id: int
    status: str
    total_segments: int
    completed_segments: int
    progress_percent: int

    model_config = ConfigDict(from_attributes=True)


class EpisodeRetryResponse(BaseModel):
    """Response from episode retry."""

    episode_id: int
    status: str

    model_config = ConfigDict(from_attributes=True)


class EpisodeStatisticsResponse(BaseModel):
    """Episode statistics calculated from segments."""

    total_segments: int
    total_duration_seconds: int
    total_cost_usd: float

    model_config = ConfigDict(from_attributes=True)


# F056: Recent Episodes Module Schemas

class RecentEpisodeItem(BaseModel):
    """Episode item with podcast info and status mapping for recent episodes list."""

    episode_id: int
    podcast_id: int
    podcast_title: str
    podcast_cover_url: Optional[str] = None
    episode_number: int
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    display_status: str
    status_icon: Optional[str] = None
    status_color: Optional[str] = None
    audio_file_path: Optional[str] = None
    audio_duration_seconds: Optional[int] = None
    total_cost_usd: float
    created_date: str
    completed_date: Optional[str] = None
    published_date: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class RecentEpisodesResponse(BaseModel):
    """Response for recent episodes endpoint."""

    total: int
    items: List[RecentEpisodeItem]

    model_config = ConfigDict(from_attributes=True)


class EpisodeFilteredListResponse(BaseModel):
    """Paginated and filtered episodes list response."""

    total: int
    page: int
    per_page: int
    items: List[RecentEpisodeItem]  # Reuse same schema as recent episodes

    model_config = ConfigDict(from_attributes=True)


class PodcastCountResponse(BaseModel):
    """Podcast count response for empty state detection."""

    count: int
    has_podcasts: bool

    model_config = ConfigDict(from_attributes=True)
