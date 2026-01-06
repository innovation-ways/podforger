"""
Episode Pydantic schemas for API request/response validation.
"""

from datetime import date as date_type
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class EpisodeGenerateRequest(BaseModel):
    """Schema for episode generation request."""

    podcast_id: int = Field(..., alias="podcastId", description="Podcast ID")
    date: date_type = Field(..., description="Episode date (YYYY-MM-DD)")

    model_config = ConfigDict(populate_by_name=True)


class EpisodeRegenerateRequest(BaseModel):
    """Schema for episode regeneration request."""

    regenerate_topics: bool = Field(
        False, alias="regenerateTopics", description="Regenerate topics"
    )
    regenerate_scripts: bool = Field(
        True, alias="regenerateScripts", description="Regenerate scripts"
    )
    regenerate_audio: bool = Field(False, alias="regenerateAudio", description="Regenerate audio")

    model_config = ConfigDict(populate_by_name=True)


class EpisodeResponse(BaseModel):
    """Schema for episode response."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    title: str
    description: str | None
    date: date_type
    status: str
    duration_seconds: int | None = Field(None, serialization_alias="durationSeconds")
    audio_file_path: str | None = Field(None, serialization_alias="audioFilePath")
    script_generated_at: datetime | None = Field(None, serialization_alias="scriptGeneratedAt")
    audio_generated_at: datetime | None = Field(None, serialization_alias="audioGeneratedAt")
    error_message: str | None = Field(None, serialization_alias="errorMessage")
    created_at: datetime = Field(..., serialization_alias="createdAt")
    updated_at: datetime = Field(..., serialization_alias="updatedAt")

    model_config = ConfigDict(from_attributes=True)


class EpisodeSegmentResponse(BaseModel):
    """Schema for episode segment response."""

    segment_id: int = Field(..., serialization_alias="segmentId")
    episode_id: int = Field(..., serialization_alias="episodeId")
    topic_id: int | None = Field(None, serialization_alias="topicId")
    segment_type: str = Field(..., serialization_alias="segmentType")
    segment_order: int = Field(..., serialization_alias="segmentOrder")
    script_text: str | None = Field(None, serialization_alias="scriptText")
    participating_casters: list[int] = Field(..., serialization_alias="participatingCasters")
    audio_file_path: str | None = Field(None, serialization_alias="audioFilePath")
    duration_seconds: int | None = Field(None, serialization_alias="durationSeconds")
    status: str
    llm_config_id: int | None = Field(None, serialization_alias="llmConfigId")
    llm_cost: Decimal | None = Field(None, serialization_alias="llmCost")
    created_at: datetime = Field(..., serialization_alias="createdAt")
    updated_at: datetime = Field(..., serialization_alias="updatedAt")

    model_config = ConfigDict(from_attributes=True)


# DD-12: Additional schemas for Episode Management API


class EpisodeListItem(BaseModel):
    """Episode item in list view."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    episode_number: int = Field(..., serialization_alias="episodeNumber")
    title: str | None = None
    description: str | None = None
    status: str
    audio_file_path: str | None = Field(None, serialization_alias="audioFilePath")
    audio_duration_seconds: int | None = Field(None, serialization_alias="audioDurationSeconds")
    total_cost_usd: float = Field(..., serialization_alias="totalCostUsd")
    created_date: str | None = Field(None, serialization_alias="createdDate")
    completed_date: str | None = Field(None, serialization_alias="completedDate")
    # F106: Visibility time
    published_date: datetime | None = Field(None, serialization_alias="publishedDate")
    # F025: Public/Private Episode Publishing (renamed from published_at)
    is_public: bool = Field(False, serialization_alias="isPublic")
    public_published_date: datetime | None = Field(None, serialization_alias="publicPublishedDate")

    model_config = ConfigDict(from_attributes=True)


class EpisodeListResponse(BaseModel):
    """Paginated list of episodes."""

    total: int
    page: int
    per_page: int = Field(..., serialization_alias="perPage")
    items: list[EpisodeListItem]

    model_config = ConfigDict(from_attributes=True)


class EpisodeArticleResponse(BaseModel):
    """Episode article association information."""

    article_id: int = Field(..., serialization_alias="articleId")
    assigned_date: str | None = Field(None, serialization_alias="assignedDate")

    model_config = ConfigDict(from_attributes=True)


class EpisodeDetailResponse(BaseModel):
    """Detailed episode information with relationships."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    podcast_id: int = Field(..., serialization_alias="podcastId")
    podcast_title: str | None = Field(None, serialization_alias="podcastTitle")
    episode_number: int = Field(..., serialization_alias="episodeNumber")
    title: str | None = None
    description: str | None = None
    status: str
    script_content: str | None = Field(None, serialization_alias="scriptContent")
    audio_file_path: str | None = Field(None, serialization_alias="audioFilePath")
    audio_stream_url: str | None = Field(None, serialization_alias="audioStreamUrl")
    audio_duration_seconds: int | None = Field(None, serialization_alias="audioDurationSeconds")
    audio_file_size_bytes: int | None = Field(None, serialization_alias="audioFileSizeBytes")
    total_cost_usd: float = Field(..., serialization_alias="totalCostUsd")
    created_date: str | None = Field(None, serialization_alias="createdDate")
    completed_date: str | None = Field(None, serialization_alias="completedDate")
    # F106: Visibility time (previously published_date str, now datetime)
    published_date: datetime | None = Field(None, serialization_alias="publishedDate")
    # F025: Public/Private Episode Publishing (renamed from published_at)
    is_public: bool = Field(False, serialization_alias="isPublic")
    public_published_date: datetime | None = Field(None, serialization_alias="publicPublishedDate")
    # F093: Enhanced segments with topic_info and news_articles
    segments: list["EpisodeSegmentDetailResponse"]
    articles: list[EpisodeArticleResponse]

    model_config = ConfigDict(from_attributes=True)


class EpisodeGenerationRequest(BaseModel):
    """Request to trigger episode generation."""

    podcast_id: int = Field(
        ..., alias="podcastId", description="Podcast ID to generate episode for", examples=[1]
    )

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
    podcast_cover_url: str | None = Field(None, serialization_alias="podcastCoverUrl")
    episode_number: int = Field(..., serialization_alias="episodeNumber")
    title: str | None = None
    description: str | None = None
    status: str
    display_status: str = Field(..., serialization_alias="displayStatus")
    status_icon: str | None = Field(None, serialization_alias="statusIcon")
    status_color: str | None = Field(None, serialization_alias="statusColor")
    audio_file_path: str | None = Field(None, serialization_alias="audioFilePath")
    audio_duration_seconds: int | None = Field(None, serialization_alias="audioDurationSeconds")
    total_cost_usd: float = Field(0.0, serialization_alias="totalCostUsd")
    created_date: str | None = Field(None, serialization_alias="createdDate")
    completed_date: str | None = Field(None, serialization_alias="completedDate")
    # F106: Visibility time (previously str, now datetime)
    published_date: datetime | None = Field(None, serialization_alias="publishedDate")
    # F025: Public/Private Episode Publishing (renamed from published_at)
    is_public: bool = Field(False, serialization_alias="isPublic")
    public_published_date: datetime | None = Field(None, serialization_alias="publicPublishedDate")

    model_config = ConfigDict(from_attributes=True)


class RecentEpisodesResponse(BaseModel):
    """Response for recent episodes endpoint."""

    total: int
    items: list[RecentEpisodeItem]

    model_config = ConfigDict(from_attributes=True)


class EpisodeFilteredListResponse(BaseModel):
    """Paginated and filtered episodes list response."""

    total: int
    page: int
    per_page: int = Field(..., serialization_alias="perPage")
    items: list[RecentEpisodeItem]  # Reuse same schema as recent episodes

    model_config = ConfigDict(from_attributes=True)


class PodcastCountResponse(BaseModel):
    """Podcast count response for empty state detection."""

    count: int
    has_podcasts: bool = Field(..., serialization_alias="hasPodcasts")

    model_config = ConfigDict(from_attributes=True)


# F025: Episode Publishing Schemas
# F101: Episode-Driven Podcast Visibility


class EpisodePublishRequest(BaseModel):
    """Request body for publishing an episode (F101)."""

    make_podcast_public: bool = Field(
        default=False,
        alias="makePodcastPublic",
        description="If true, also make the podcast public when publishing",
    )

    model_config = ConfigDict(populate_by_name=True)


class EpisodePublishResponse(BaseModel):
    """Schema for publish/unpublish responses.

    F101: Extended with podcast visibility fields.
    """

    episode_id: int = Field(..., serialization_alias="episodeId")
    is_public: bool = Field(..., serialization_alias="isPublic")
    # F025: Renamed from published_at
    public_published_date: datetime | None = Field(None, serialization_alias="publicPublishedDate")
    message: str

    # F101: New fields for episode-driven podcast visibility
    requires_podcast_public: bool = Field(
        default=False,
        serialization_alias="requiresPodcastPublic",
        description="True if podcast is private and confirmation needed to publish",
    )
    podcast_visibility_changed: bool = Field(
        default=False,
        serialization_alias="podcastVisibilityChanged",
        description="True if podcast visibility was changed by this operation",
    )
    podcast_is_public: bool = Field(
        default=False,
        serialization_alias="podcastIsPublic",
        description="Current podcast public status after operation",
    )

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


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
    cover_image_url: str | None = Field(None, serialization_alias="coverImageUrl")
    content_areas: list[ContentAreaItem] = Field(
        default_factory=list, serialization_alias="contentAreas"
    )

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
    title: str | None = None
    description: str | None = None
    status: str
    audio_file_path: str | None = Field(None, serialization_alias="audioFilePath")
    audio_duration_seconds: int | None = Field(None, serialization_alias="audioDurationSeconds")
    published_date: datetime | None = Field(None, serialization_alias="publishedDate")

    # Nested data
    podcast: PodcastInfo
    creator: CreatorInfo

    model_config = ConfigDict(from_attributes=True)


class PublicEpisodeListResponse(BaseModel):
    """Paginated response for public episodes list."""

    items: list[PublicEpisodeItem]
    total: int = Field(..., description="Total number of episodes matching filter")
    page: int = Field(..., description="Current page number (1-based)")
    per_page: int = Field(..., serialization_alias="perPage", description="Episodes per page")
    pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(
        ..., serialization_alias="hasNext", description="Whether there is a next page"
    )
    has_prev: bool = Field(
        ..., serialization_alias="hasPrev", description="Whether there is a previous page"
    )

    model_config = ConfigDict(from_attributes=True)


# Episode Navigation Schemas (Episode Detail Redesign)


class AdjacentEpisodeInfo(BaseModel):
    """Basic info for an adjacent episode in navigation."""

    episode_id: int = Field(..., serialization_alias="episodeId")
    episode_number: int = Field(..., serialization_alias="episodeNumber")
    title: str | None = None

    model_config = ConfigDict(from_attributes=True)


class AdjacentEpisodesResponse(BaseModel):
    """Response for adjacent episodes navigation endpoint."""

    previous: AdjacentEpisodeInfo | None = None
    next: AdjacentEpisodeInfo | None = Field(None, serialization_alias="next")

    model_config = ConfigDict(from_attributes=True)


# Segment Caster Details (Episode Detail Redesign)


class SegmentCasterInfo(BaseModel):
    """Detailed caster information for segment display."""

    caster_id: int = Field(..., serialization_alias="casterId")
    caster_name: str = Field(..., serialization_alias="casterName")
    caster_bio: str | None = Field(None, serialization_alias="casterBio")
    role: str  # 'host' or 'guest'
    personality_traits: dict[str, Any] | None = Field(None, serialization_alias="personalityTraits")
    expertise_areas: list[str] | None = Field(None, serialization_alias="expertiseAreas")
    avatar_url: str | None = Field(None, serialization_alias="avatarUrl")

    model_config = ConfigDict(from_attributes=True)


class EpisodeSegmentDetailResponse(BaseModel):
    """Enhanced segment response with caster details and timing."""

    segment_id: int = Field(..., serialization_alias="segmentId")
    episode_id: int = Field(..., serialization_alias="episodeId")
    topic_id: int | None = Field(None, serialization_alias="topicId")
    segment_type: str = Field(..., serialization_alias="segmentType")
    segment_order: int = Field(..., serialization_alias="segmentOrder")
    script_text: str | None = Field(None, serialization_alias="scriptText")
    participating_casters: list[int] = Field(..., serialization_alias="participatingCasters")
    audio_file_path: str | None = Field(None, serialization_alias="audioFilePath")
    audio_stream_url: str | None = Field(None, serialization_alias="audioStreamUrl")
    duration_seconds: int | None = Field(None, serialization_alias="durationSeconds")
    start_time_seconds: float = Field(0.0, serialization_alias="startTimeSeconds")
    status: str
    llm_config_id: int | None = Field(None, serialization_alias="llmConfigId")
    llm_cost: Decimal | None = Field(None, serialization_alias="llmCost")
    created_at: datetime = Field(..., serialization_alias="createdAt")
    updated_at: datetime = Field(..., serialization_alias="updatedAt")
    casters: list[SegmentCasterInfo] = Field(default_factory=list)
    # F093: Enhanced segment data
    topic_info: "TopicInfoResponse | None" = Field(None, serialization_alias="topicInfo")
    news_articles: list["NewsArticleResponse"] = Field(
        default_factory=list, serialization_alias="newsArticles"
    )

    model_config = ConfigDict(from_attributes=True)


# F093: Episode Segment Enhancement Schemas


class TopicReferenceResponse(BaseModel):
    """Reference source for a topic from search results."""

    result_id: int = Field(..., serialization_alias="resultId")
    title: str
    url: str
    domain: str  # Extracted domain (e.g., "techcrunch.com", "mckinsey.com")
    summary: str | None = None  # Extracted from JSON result_summary
    fetched_date: datetime = Field(..., serialization_alias="fetchedDate")
    relevance_score: int | None = Field(None, serialization_alias="relevanceScore")

    model_config = ConfigDict(from_attributes=True)


class TopicInfoResponse(BaseModel):
    """Topic information with research references."""

    topic_id: int = Field(..., serialization_alias="topicId")
    title: str
    description: str | None = None
    references: list[TopicReferenceResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class NewsArticleResponse(BaseModel):
    """News article used in episode generation."""

    article_id: int = Field(..., serialization_alias="articleId")
    title: str
    url: str
    domain: str  # Extracted domain (e.g., "techcrunch.com", "wired.com")
    author: str | None = None
    summary: str | None = None
    published_date: datetime | None = Field(None, serialization_alias="publishedDate")
    article_order: int = Field(..., serialization_alias="articleOrder")

    model_config = ConfigDict(from_attributes=True)
