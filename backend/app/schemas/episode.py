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

    podcast_id: int = Field(..., alias="podcastId", description="Podcast ID")
    date: date_type = Field(..., description="Episode date (YYYY-MM-DD)")

    model_config = ConfigDict(populate_by_name=True)


class EpisodeRegenerateRequest(BaseModel):
    """Schema for episode regeneration request."""

    regenerate_topics: bool = Field(False, alias="regenerateTopics", description="Regenerate topics")
    regenerate_scripts: bool = Field(True, alias="regenerateScripts", description="Regenerate scripts")
    regenerate_audio: bool = Field(False, alias="regenerateAudio", description="Regenerate audio")

    model_config = ConfigDict(populate_by_name=True)


class EpisodeResponse(BaseModel):
    """Schema for episode response."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: Optional[str]
    date: date_type
    status: str
    duration_seconds: Optional[int] = Field(None, serialization_alias="durationSeconds")
    audio_file_path: Optional[str] = Field(None, serialization_alias="audioFilePath")
    script_generated_at: Optional[datetime] = Field(None, serialization_alias="scriptGeneratedAt")
    audio_generated_at: Optional[datetime] = Field(None, serialization_alias="audioGeneratedAt")
    error_message: Optional[str] = Field(None, serialization_alias="errorMessage")
    created_at: datetime = Field(..., serialization_alias="createdAt")
    updated_at: datetime = Field(..., serialization_alias="updatedAt")

    model_config = ConfigDict(from_attributes=True)


class EpisodeSegmentResponse(BaseModel):
    """Schema for episode segment response."""

    segment_id: int = Field(..., serialization_alias="segmentId")
    episode_id: int = Field(..., serialization_alias="episodeId")
    topic_id: Optional[int] = Field(None, serialization_alias="topicId")
    segment_type: str = Field(..., serialization_alias="segmentType")
    segment_order: int = Field(..., serialization_alias="segmentOrder")
    script_text: Optional[str] = Field(None, serialization_alias="scriptText")
    participating_casters: List[int] = Field(..., serialization_alias="participatingCasters")
    audio_file_path: Optional[str] = Field(None, serialization_alias="audioFilePath")
    duration_seconds: Optional[int] = Field(None, serialization_alias="durationSeconds")
    status: str
    llm_config_id: Optional[int] = Field(None, serialization_alias="llmConfigId")
    llm_cost: Optional[Decimal] = Field(None, serialization_alias="llmCost")
    created_at: datetime = Field(..., serialization_alias="createdAt")
    updated_at: datetime = Field(..., serialization_alias="updatedAt")

    model_config = ConfigDict(from_attributes=True)


# DD-12: Additional schemas for Episode Management API

class EpisodeListItem(BaseModel):
    """Episode item in list view."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    episode_number: int = Field(..., serialization_alias="episodeNumber")
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    audio_file_path: Optional[str] = Field(None, serialization_alias="audioFilePath")
    audio_duration_seconds: Optional[int] = Field(None, serialization_alias="audioDurationSeconds")
    total_cost_usd: float = Field(..., serialization_alias="totalCostUsd")
    created_date: Optional[str] = Field(None, serialization_alias="createdDate")
    completed_date: Optional[str] = Field(None, serialization_alias="completedDate")
    # F025: Public/Private Episode Publishing
    is_public: bool = Field(False, serialization_alias="isPublic")
    published_at: Optional[datetime] = Field(None, serialization_alias="publishedAt")

    model_config = ConfigDict(from_attributes=True)


class EpisodeListResponse(BaseModel):
    """Paginated list of episodes."""

    total: int
    page: int
    per_page: int = Field(..., serialization_alias="perPage")
    items: List[EpisodeListItem]

    model_config = ConfigDict(from_attributes=True)


class EpisodeArticleResponse(BaseModel):
    """Episode article association information."""

    article_id: int = Field(..., serialization_alias="articleId")
    assigned_date: Optional[str] = Field(None, serialization_alias="assignedDate")

    model_config = ConfigDict(from_attributes=True)


class EpisodeDetailResponse(BaseModel):
    """Detailed episode information with relationships."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    podcast_title: Optional[str] = Field(None, serialization_alias="podcastTitle")
    episode_number: int = Field(..., serialization_alias="episodeNumber")
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    script_content: Optional[str] = Field(None, serialization_alias="scriptContent")
    audio_file_path: Optional[str] = Field(None, serialization_alias="audioFilePath")
    audio_stream_url: Optional[str] = Field(None, serialization_alias="audioStreamUrl")
    audio_duration_seconds: Optional[int] = Field(None, serialization_alias="audioDurationSeconds")
    audio_file_size_bytes: Optional[int] = Field(None, serialization_alias="audioFileSizeBytes")
    total_cost_usd: float = Field(..., serialization_alias="totalCostUsd")
    created_date: Optional[str] = Field(None, serialization_alias="createdDate")
    completed_date: Optional[str] = Field(None, serialization_alias="completedDate")
    published_date: Optional[str] = Field(None, serialization_alias="publishedDate")
    # F025: Public/Private Episode Publishing
    is_public: bool = Field(False, serialization_alias="isPublic")
    published_at: Optional[datetime] = Field(None, serialization_alias="publishedAt")
    segments: List[EpisodeSegmentResponse]
    articles: List[EpisodeArticleResponse]

    model_config = ConfigDict(from_attributes=True)


class EpisodeGenerationRequest(BaseModel):
    """Request to trigger episode generation."""

    podcast_id: int = Field(..., alias="podcastId", description="Podcast ID to generate episode for", example=1)

    model_config = ConfigDict(populate_by_name=True)


class EpisodeGenerationResponse(BaseModel):
    """Response from episode generation trigger."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    episode_number: int = Field(..., serialization_alias="episodeNumber")
    status: str

    model_config = ConfigDict(from_attributes=True)


class EpisodeStatusResponse(BaseModel):
    """Episode generation status with progress."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    status: str
    total_segments: int = Field(..., serialization_alias="totalSegments")
    completed_segments: int = Field(..., serialization_alias="completedSegments")
    progress_percent: int = Field(..., serialization_alias="progressPercent")

    model_config = ConfigDict(from_attributes=True)


class EpisodeRetryResponse(BaseModel):
    """Response from episode retry."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    status: str

    model_config = ConfigDict(from_attributes=True)


class EpisodeStatisticsResponse(BaseModel):
    """Episode statistics calculated from segments."""

    total_segments: int = Field(..., serialization_alias="totalSegments")
    total_duration_seconds: int = Field(..., serialization_alias="totalDurationSeconds")
    total_cost_usd: float = Field(..., serialization_alias="totalCostUsd")

    model_config = ConfigDict(from_attributes=True)


# F056: Recent Episodes Module Schemas

class RecentEpisodeItem(BaseModel):
    """Episode item with podcast info and status mapping for recent episodes list."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    podcast_title: str = Field(..., serialization_alias="podcastTitle")
    podcast_cover_url: Optional[str] = Field(None, serialization_alias="podcastCoverUrl")
    episode_number: int = Field(..., serialization_alias="episodeNumber")
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    display_status: str = Field(..., serialization_alias="displayStatus")
    status_icon: Optional[str] = Field(None, serialization_alias="statusIcon")
    status_color: Optional[str] = Field(None, serialization_alias="statusColor")
    audio_file_path: Optional[str] = Field(None, serialization_alias="audioFilePath")
    audio_duration_seconds: Optional[int] = Field(None, serialization_alias="audioDurationSeconds")
    total_cost_usd: float = Field(0.0, serialization_alias="totalCostUsd")
    created_date: Optional[str] = Field(None, serialization_alias="createdDate")
    completed_date: Optional[str] = Field(None, serialization_alias="completedDate")
    published_date: Optional[str] = Field(None, serialization_alias="publishedDate")
    # F025: Public/Private Episode Publishing
    is_public: bool = Field(False, serialization_alias="isPublic")
    published_at: Optional[datetime] = Field(None, serialization_alias="publishedAt")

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
    per_page: int = Field(..., serialization_alias="perPage")
    items: List[RecentEpisodeItem]  # Reuse same schema as recent episodes

    model_config = ConfigDict(from_attributes=True)


class PodcastCountResponse(BaseModel):
    """Podcast count response for empty state detection."""

    count: int
    has_podcasts: bool = Field(..., serialization_alias="hasPodcasts")

    model_config = ConfigDict(from_attributes=True)


# F025: Episode Publishing Schemas

class EpisodePublishResponse(BaseModel):
    """Schema for publish/unpublish responses."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    is_public: bool = Field(..., serialization_alias="isPublic")
    published_at: Optional[datetime] = Field(None, serialization_alias="publishedAt")
    message: str

    model_config = ConfigDict(from_attributes=True)


# F026: Public Library Browsing Page Schemas

class ContentAreaItem(BaseModel):
    """Content area information."""
    content_area_id: int = Field(..., serialization_alias="contentAreaId")
    name: str
    slug: str

    model_config = ConfigDict(from_attributes=True)


class PodcastInfo(BaseModel):
    """Nested podcast information for public episode."""
    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    cover_image_url: Optional[str] = Field(None, serialization_alias="coverImageUrl")
    content_areas: List[ContentAreaItem] = Field(default_factory=list, serialization_alias="contentAreas")

    model_config = ConfigDict(from_attributes=True)


class CreatorInfo(BaseModel):
    """Creator (user) information for public episode."""
    user_id: int = Field(..., serialization_alias="userId")
    first_name: str = Field(..., serialization_alias="firstName")
    last_name: str = Field(..., serialization_alias="lastName")
    full_name: str = Field(..., serialization_alias="fullName")

    model_config = ConfigDict(from_attributes=True)


class PublicEpisodeItem(BaseModel):
    """Single public episode with nested podcast and creator data."""

    # Episode fields
    episode_id: int = Field(..., serialization_alias="episodeId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    episode_number: int = Field(..., serialization_alias="episodeNumber")
    title: Optional[str] = None
    description: Optional[str] = None
    status: str
    audio_file_path: Optional[str] = Field(None, serialization_alias="audioFilePath")
    audio_duration_seconds: Optional[int] = Field(None, serialization_alias="audioDurationSeconds")
    published_date: Optional[datetime] = Field(None, serialization_alias="publishedDate")

    # Nested data
    podcast: PodcastInfo
    creator: CreatorInfo

    model_config = ConfigDict(from_attributes=True)


class PublicEpisodeListResponse(BaseModel):
    """Paginated response for public episodes list."""

    items: List[PublicEpisodeItem]
    total: int = Field(..., description="Total number of episodes matching filter")
    page: int = Field(..., description="Current page number (1-based)")
    per_page: int = Field(..., serialization_alias="perPage", description="Episodes per page")
    pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., serialization_alias="hasNext", description="Whether there is a next page")
    has_prev: bool = Field(..., serialization_alias="hasPrev", description="Whether there is a previous page")

    model_config = ConfigDict(from_attributes=True)


# Episode Navigation Schemas (Episode Detail Redesign)

class AdjacentEpisodeInfo(BaseModel):
    """Basic info for an adjacent episode in navigation."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    episode_number: int = Field(..., serialization_alias="episodeNumber")
    title: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class AdjacentEpisodesResponse(BaseModel):
    """Response for adjacent episodes navigation endpoint."""

    previous: Optional[AdjacentEpisodeInfo] = None
    next: Optional[AdjacentEpisodeInfo] = Field(None, serialization_alias="next")

    model_config = ConfigDict(from_attributes=True)


# Segment Caster Details (Episode Detail Redesign)

class SegmentCasterInfo(BaseModel):
    """Detailed caster information for segment display."""

    caster_id: int = Field(..., serialization_alias="casterId")
    caster_name: str = Field(..., serialization_alias="casterName")
    caster_bio: Optional[str] = Field(None, serialization_alias="casterBio")
    role: str  # 'host' or 'guest'
    personality_traits: Optional[str] = Field(None, serialization_alias="personalityTraits")
    expertise_areas: Optional[List[str]] = Field(None, serialization_alias="expertiseAreas")
    avatar_url: Optional[str] = Field(None, serialization_alias="avatarUrl")

    model_config = ConfigDict(from_attributes=True)


class EpisodeSegmentDetailResponse(BaseModel):
    """Enhanced segment response with caster details and timing."""

    segment_id: int = Field(..., serialization_alias="segmentId")
    episode_id: int = Field(..., serialization_alias="episodeId")
    topic_id: Optional[int] = Field(None, serialization_alias="topicId")
    segment_type: str = Field(..., serialization_alias="segmentType")
    segment_order: int = Field(..., serialization_alias="segmentOrder")
    script_text: Optional[str] = Field(None, serialization_alias="scriptText")
    participating_casters: List[int] = Field(..., serialization_alias="participatingCasters")
    audio_file_path: Optional[str] = Field(None, serialization_alias="audioFilePath")
    audio_stream_url: Optional[str] = Field(None, serialization_alias="audioStreamUrl")
    duration_seconds: Optional[int] = Field(None, serialization_alias="durationSeconds")
    start_time_seconds: int = Field(0, serialization_alias="startTimeSeconds")
    status: str
    llm_config_id: Optional[int] = Field(None, serialization_alias="llmConfigId")
    llm_cost: Optional[Decimal] = Field(None, serialization_alias="llmCost")
    created_at: datetime = Field(..., serialization_alias="createdAt")
    updated_at: datetime = Field(..., serialization_alias="updatedAt")
    casters: List[SegmentCasterInfo] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
