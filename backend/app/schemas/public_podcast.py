"""
Pydantic schemas for Public Podcast Discovery API (DD-17).

Response schemas for publicly accessible podcast discovery without authentication.
"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class PublicPodcastSummary(BaseModel):
    """Schema for public podcast summary in list view."""

    podcast_id: int = Field(..., description="Podcast ID", serialization_alias="podcastId")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    language_code: str = Field(
        ..., description="ISO 639-1 language code", serialization_alias="languageCode"
    )
    topic_keywords: list[str] = Field(
        default_factory=list, description="Topic keywords", serialization_alias="topicKeywords"
    )
    owner_username: str | None = Field(
        None, description="Owner username (deprecated)", serialization_alias="ownerUsername"
    )
    owner_display_name: str | None = Field(
        None,
        description="Owner display name (first + last name)",
        serialization_alias="ownerDisplayName",
    )
    episode_count: int = Field(
        ..., description="Total published episode count", serialization_alias="episodeCount"
    )
    target_duration_minutes: int | None = Field(
        None,
        description="Target episode duration in minutes",
        serialization_alias="targetDurationMinutes",
    )
    last_episode_date: datetime | None = Field(
        None, description="Date of most recent episode", serialization_alias="lastEpisodeDate"
    )
    created_at: datetime = Field(
        ..., description="Creation timestamp", serialization_alias="createdAt"
    )
    is_public: bool = Field(
        ...,
        description="Public visibility status (always True in this context)",
        serialization_alias="isPublic",
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "podcastId": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast covering AI, startups, and innovation",
                "languageCode": "en",
                "topicKeywords": ["technology", "AI", "startups"],
                "ownerDisplayName": "John Smith",
                "episodeCount": 45,
                "targetDurationMinutes": 20,
                "lastEpisodeDate": "2025-11-20T10:00:00Z",
                "createdAt": "2025-01-15T10:00:00Z",
                "isPublic": True,
            }
        },
    )


class PublicPodcastDetail(BaseModel):
    """Schema for public podcast detail view."""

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
    topic_keywords: list[str] = Field(
        default_factory=list, description="Topic keywords", serialization_alias="topicKeywords"
    )
    owner_username: str | None = Field(
        None, description="Owner username", serialization_alias="ownerUsername"
    )
    episode_count: int = Field(
        ..., description="Total published episode count", serialization_alias="episodeCount"
    )
    created_at: datetime = Field(
        ..., description="Creation timestamp", serialization_alias="createdAt"
    )
    last_episode_date: datetime | None = Field(
        None, description="Date of most recent episode", serialization_alias="lastEpisodeDate"
    )
    is_public: bool = Field(
        ..., description="Public visibility status (always True)", serialization_alias="isPublic"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "podcastId": 1,
                "title": "Tech News Daily",
                "description": "Daily technology news podcast covering AI, startups, and innovation",
                "languageCode": "en",
                "targetDurationMinutes": 20,
                "topicFocus": "Technology trends, AI developments, startup ecosystem",
                "topicKeywords": ["technology", "AI", "startups", "innovation"],
                "ownerUsername": "techhost",
                "episodeCount": 45,
                "createdAt": "2025-01-15T10:00:00Z",
                "lastEpisodeDate": "2025-10-30T08:00:00Z",
                "isPublic": True,
            }
        },
    )


class PublicPodcastListResponse(BaseModel):
    """Schema for paginated list of public podcasts."""

    items: list[PublicPodcastSummary] = Field(..., description="List of public podcasts")
    total: int = Field(..., description="Total number of public podcasts matching filters")
    limit: int = Field(..., description="Page size limit")
    offset: int = Field(..., description="Pagination offset")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [
                    {
                        "podcastId": 1,
                        "title": "Tech News Daily",
                        "description": "Daily technology news podcast",
                        "languageCode": "en",
                        "topicKeywords": ["technology", "AI"],
                        "ownerUsername": "techhost",
                        "episodeCount": 45,
                        "createdAt": "2025-01-15T10:00:00Z",
                        "isPublic": True,
                    }
                ],
                "total": 150,
                "limit": 20,
                "offset": 0,
            }
        }
    )


class PublicPodcastSearchParams(BaseModel):
    """Query parameters for public podcast search and filtering."""

    search: str | None = Field(
        None, max_length=200, description="Search term for title/description"
    )
    language: str | None = Field(
        None, pattern="^[a-z]{2}$", description="ISO 639-1 language code filter"
    )
    topic: str | None = Field(None, max_length=100, description="Topic keyword filter")
    order_by: Literal["created_at", "title", "episode_count"] = Field(
        default="created_at", description="Sort field", alias="orderBy"
    )
    order_direction: Literal["asc", "desc"] = Field(
        default="desc", description="Sort direction", alias="orderDirection"
    )
    limit: int = Field(default=20, ge=1, le=100, description="Page size (max 100)")
    offset: int = Field(default=0, ge=0, description="Pagination offset")

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "search": "technology",
                "language": "en",
                "topic": "AI",
                "orderBy": "created_at",
                "orderDirection": "desc",
                "limit": 20,
                "offset": 0,
            }
        },
    )


# =============================================================================
# F083: Public Podcast Episodes Schemas
# =============================================================================


class PublicEpisodeListItem(BaseModel):
    """Episode item for public podcast episode list."""

    episode_id: int = Field(..., description="Episode ID", serialization_alias="episodeId")
    episode_number: int = Field(
        ..., description="Episode number", serialization_alias="episodeNumber"
    )
    title: str | None = Field(None, description="Episode title")
    description: str | None = Field(None, description="Episode description")
    audio_duration_seconds: int | None = Field(
        None, description="Audio duration in seconds", serialization_alias="audioDurationSeconds"
    )
    # F106: Scheduled visibility time
    published_date: datetime | None = Field(None, serialization_alias="publishedDate")
    # F025: When published publicly (renamed from published_at)
    public_published_date: datetime | None = Field(None, serialization_alias="publicPublishedDate")
    created_at: datetime = Field(
        ..., description="Episode creation timestamp", serialization_alias="createdAt"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "episodeId": 42,
                "episodeNumber": 5,
                "title": "Latest Tech Trends",
                "description": "Discussing the newest developments in AI",
                "audioDurationSeconds": 1200,
                "publishedDate": "2025-11-15T09:00:00Z",
                "publicPublishedDate": "2025-11-15T10:00:00Z",
                "createdAt": "2025-11-14T08:00:00Z",
            }
        },
    )


class PublicEpisodeListResponse(BaseModel):
    """Response for public podcast episodes list."""

    items: list[PublicEpisodeListItem] = Field(..., description="List of published episodes")
    total: int = Field(..., description="Total number of published episodes")
    limit: int = Field(..., description="Page size limit")
    offset: int = Field(..., description="Pagination offset")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [
                    {
                        "episodeId": 42,
                        "episodeNumber": 5,
                        "title": "Latest Tech Trends",
                        "audioDurationSeconds": 1200,
                        "publishedAt": "2025-11-15T10:00:00Z",
                        "createdAt": "2025-11-14T08:00:00Z",
                    }
                ],
                "total": 10,
                "limit": 20,
                "offset": 0,
            }
        }
    )


class PublicSegmentResponse(BaseModel):
    """Segment response for public episode detail."""

    segment_id: int = Field(..., description="Segment ID", serialization_alias="segmentId")
    segment_type: str = Field(..., description="Segment type", serialization_alias="segmentType")
    segment_order: int = Field(..., description="Segment order", serialization_alias="segmentOrder")
    script_text: str | None = Field(
        None, description="Segment script text", serialization_alias="scriptText"
    )
    participating_casters: list[int] = Field(
        default_factory=list, description="Caster IDs", serialization_alias="participatingCasters"
    )
    audio_duration_seconds: int | None = Field(
        None, description="Segment duration", serialization_alias="audioDurationSeconds"
    )
    topic_id: int | None = Field(
        None, description="Related topic ID", serialization_alias="topicId"
    )

    model_config = ConfigDict(from_attributes=True)


class PublicResearchSource(BaseModel):
    """Research source for public topic."""

    source_id: int = Field(..., description="Source ID", serialization_alias="sourceId")
    url: str = Field(..., description="Source URL")
    title: str = Field(..., description="Source title")
    description: str | None = Field(None, description="Source description")

    model_config = ConfigDict(from_attributes=True)


class PublicTopicResponse(BaseModel):
    """Topic response for public episode detail."""

    topic_id: int = Field(..., description="Topic ID", serialization_alias="topicId")
    title: str = Field(..., description="Topic title")
    description: str | None = Field(None, description="Topic description")
    research_sources: list[PublicResearchSource] = Field(
        default_factory=list, description="Research sources", serialization_alias="researchSources"
    )

    model_config = ConfigDict(from_attributes=True)


class PublicEpisodeDetailResponse(BaseModel):
    """Detailed response for a single public episode."""

    episode_id: int = Field(..., description="Episode ID", serialization_alias="episodeId")
    podcast_id: int = Field(..., description="Podcast ID", serialization_alias="podcastId")
    podcast_title: str = Field(..., description="Podcast title", serialization_alias="podcastTitle")
    episode_number: int = Field(
        ..., description="Episode number", serialization_alias="episodeNumber"
    )
    title: str | None = Field(None, description="Episode title")
    description: str | None = Field(None, description="Episode description")
    status: str = Field(..., description="Episode status")
    audio_duration_seconds: int | None = Field(
        None, description="Audio duration", serialization_alias="audioDurationSeconds"
    )
    # F106: Scheduled visibility time
    published_date: datetime | None = Field(None, serialization_alias="publishedDate")
    # F025: When published publicly (renamed from published_at)
    public_published_date: datetime | None = Field(None, serialization_alias="publicPublishedDate")
    created_at: datetime = Field(..., description="When created", serialization_alias="createdAt")
    segments: list[PublicSegmentResponse] = Field(
        default_factory=list, description="Episode segments"
    )
    topics: list[PublicTopicResponse] = Field(default_factory=list, description="Episode topics")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "episodeId": 42,
                "podcastId": 9,
                "podcastTitle": "Tech News Daily",
                "episodeNumber": 5,
                "title": "Latest Tech Trends",
                "description": "Discussing the newest developments",
                "status": "completed",
                "audioDurationSeconds": 1200,
                "publishedDate": "2025-11-15T09:00:00Z",
                "publicPublishedDate": "2025-11-15T10:00:00Z",
                "createdAt": "2025-11-14T08:00:00Z",
                "segments": [],
                "topics": [],
            }
        },
    )


# =============================================================================
# F091: Landing Page Podcast Schemas
# =============================================================================


class LandingPageCaster(BaseModel):
    """Caster info for landing page podcast display."""

    caster_id: int = Field(..., description="Caster ID", serialization_alias="casterId")
    caster_name: str = Field(..., description="Caster name", serialization_alias="casterName")
    role: str = Field(..., description="Role (host or guest)")
    avatar_url: str | None = Field(
        None, description="Avatar image URL", serialization_alias="avatarUrl"
    )
    personality_traits: dict[str, Any] | None = Field(
        None, description="Personality traits", serialization_alias="personalityTraits"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "casterId": 1,
                "casterName": "Alex",
                "role": "host",
                "avatarUrl": "/api/v1/casters/1/avatar",
                "personalityTraits": {
                    "description": "Energetic and curious",
                    "tone": "conversational"
                },
            }
        },
    )


class LandingPageEpisode(BaseModel):
    """Episode info for landing page podcast display."""

    episode_id: int = Field(..., description="Episode ID", serialization_alias="episodeId")
    title: str | None = Field(None, description="Episode title")
    description: str | None = Field(None, description="Episode description")
    duration_seconds: int | None = Field(
        None, description="Audio duration in seconds", serialization_alias="durationSeconds"
    )
    audio_url: str | None = Field(
        None, description="Audio playback URL", serialization_alias="audioUrl"
    )
    # F106: Scheduled visibility time
    published_date: datetime | None = Field(None, serialization_alias="publishedDate")
    # F025: When published publicly (renamed from published_at)
    public_published_date: datetime | None = Field(None, serialization_alias="publicPublishedDate")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "episodeId": 456,
                "title": "AI Trends in 2025",
                "description": "Exploring the latest AI developments",
                "durationSeconds": 900,
                "audioUrl": "/api/episodes/456/audio",
                "publishedDate": "2025-12-18T07:00:00Z",
                "publicPublishedDate": "2025-12-18T08:00:00Z",
            }
        },
    )


class LandingPagePodcast(BaseModel):
    """Podcast info for landing page display with latest episode and casters."""

    podcast_id: int = Field(..., description="Podcast ID", serialization_alias="podcastId")
    title: str = Field(..., description="Podcast title")
    description: str | None = Field(None, description="Podcast description")
    cover_image_url: str | None = Field(
        None, description="Cover image URL", serialization_alias="coverImageUrl"
    )
    subscriber_count: int = Field(
        0, description="Number of subscribers", serialization_alias="subscriberCount"
    )
    total_play_count: int = Field(
        0, description="Total play count", serialization_alias="totalPlayCount"
    )
    latest_episode: LandingPageEpisode | None = Field(
        None, description="Most recent completed episode", serialization_alias="latestEpisode"
    )
    casters: list[LandingPageCaster] = Field(
        default_factory=list, description="Podcast host and guest casters"
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "podcastId": 123,
                "title": "Tech Daily Digest",
                "description": "Your daily tech news briefing",
                "coverImageUrl": "/api/podcasts/123/cover",
                "subscriberCount": 150,
                "totalPlayCount": 2500,
                "latestEpisode": {
                    "episodeId": 456,
                    "title": "AI Trends in 2025",
                    "description": "Exploring the latest AI developments",
                    "durationSeconds": 900,
                    "audioUrl": "/api/episodes/456/audio",
                    "publishedAt": "2025-12-18T08:00:00Z",
                },
                "casters": [
                    {
                        "casterId": 1,
                        "casterName": "Alex",
                        "role": "host",
                        "avatarUrl": "/api/v1/casters/1/avatar",
                        "personalityTraits": "Energetic and curious",
                    },
                    {
                        "casterId": 2,
                        "casterName": "Jordan",
                        "role": "guest",
                        "avatarUrl": "/api/v1/casters/2/avatar",
                        "personalityTraits": "Analytical and insightful",
                    },
                ],
            }
        },
    )


class LandingPageResponse(BaseModel):
    """Response for landing page podcasts endpoint."""

    podcasts: list[LandingPagePodcast] = Field(..., description="List of featured podcasts")
    total: int = Field(..., description="Total number of featured podcasts")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "podcasts": [
                    {
                        "podcastId": 123,
                        "title": "Tech Daily Digest",
                        "description": "Your daily tech news briefing",
                        "coverImageUrl": "/api/podcasts/123/cover",
                        "subscriberCount": 150,
                        "totalPlayCount": 2500,
                        "latestEpisode": {
                            "episodeId": 456,
                            "title": "AI Trends in 2025",
                            "durationSeconds": 900,
                            "audioUrl": "/api/episodes/456/audio",
                            "publishedAt": "2025-12-18T08:00:00Z",
                        },
                    }
                ],
                "total": 5,
            }
        }
    )
