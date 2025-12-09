"""
Subscription schemas for F083: Public Library Subscriptions.

Pydantic models for subscription API requests and responses.
Uses CamelCase serialization for frontend compatibility.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


def to_camel(string: str) -> str:
    """Convert snake_case to camelCase."""
    components = string.split("_")
    return components[0] + "".join(x.title() for x in components[1:])


class SubscriptionBase(BaseModel):
    """Base subscription schema with CamelCase configuration."""

    model_config = ConfigDict(
        populate_by_name=True,
        alias_generator=to_camel,
        from_attributes=True,
    )


# ============================================================================
# Subscription Request Schemas
# ============================================================================


class SubscriptionCreate(SubscriptionBase):
    """Request schema for creating a subscription."""

    podcast_id: int = Field(..., description="ID of the podcast to subscribe to")


class SubscriptionUpdate(SubscriptionBase):
    """Request schema for updating subscription settings."""

    notification_enabled: Optional[bool] = Field(
        None, description="Whether to receive notifications for new episodes"
    )


# ============================================================================
# Subscription Response Schemas
# ============================================================================


class SubscriptionResponse(SubscriptionBase):
    """Response schema for a single subscription."""

    subscription_id: int = Field(..., description="Subscription ID")
    user_id: int = Field(..., description="User ID")
    podcast_id: int = Field(..., description="Podcast ID")
    subscribed_at: datetime = Field(..., description="When the subscription was created")
    is_active: bool = Field(..., description="Whether the subscription is active")
    notification_enabled: bool = Field(
        ..., description="Whether notifications are enabled"
    )
    last_viewed_at: Optional[datetime] = Field(
        None, description="When user last viewed the subscription feed"
    )


class SubscribedPodcast(SubscriptionBase):
    """Podcast with subscription info for the subscription list."""

    subscription_id: int = Field(..., description="Subscription ID")
    podcast_id: int = Field(..., description="Podcast ID")
    title: str = Field(..., description="Podcast title")
    description: Optional[str] = Field(None, description="Podcast description")
    cover_image_url: Optional[str] = Field(None, description="Cover image URL")
    subscriber_count: int = Field(..., description="Total subscriber count")
    episode_count: int = Field(..., description="Number of published episodes")
    latest_episode_date: Optional[datetime] = Field(
        None, description="Date of most recent episode"
    )
    subscribed_at: datetime = Field(..., description="When user subscribed")
    is_active: bool = Field(..., description="Whether subscription is active")
    notification_enabled: bool = Field(
        ..., description="Whether notifications are enabled"
    )


class SubscriptionListResponse(SubscriptionBase):
    """Paginated list of subscribed podcasts."""

    items: list[SubscribedPodcast] = Field(..., description="List of subscribed podcasts")
    total: int = Field(..., description="Total number of subscriptions")
    page: int = Field(..., description="Current page number")
    per_page: int = Field(..., description="Items per page")
    pages: int = Field(..., description="Total number of pages")


# ============================================================================
# Subscription Feed Schemas
# ============================================================================


class SubscriptionFeedItem(SubscriptionBase):
    """Episode item in the subscription feed."""

    episode_id: int = Field(..., description="Episode ID")
    podcast_id: int = Field(..., description="Podcast ID")
    podcast_title: str = Field(..., description="Title of the podcast")
    podcast_cover_url: Optional[str] = Field(None, description="Podcast cover image URL")
    episode_number: int = Field(..., description="Episode number")
    title: Optional[str] = Field(None, description="Episode title")
    description: Optional[str] = Field(None, description="Episode description")
    audio_duration_seconds: Optional[int] = Field(
        None, description="Episode duration in seconds"
    )
    published_at: Optional[datetime] = Field(None, description="When episode was published")
    play_count: int = Field(0, description="Total play count for this episode")


class SubscriptionFeedResponse(SubscriptionBase):
    """Paginated subscription feed with recent episodes."""

    items: list[SubscriptionFeedItem] = Field(
        ..., description="List of recent episodes from subscribed podcasts"
    )
    total: int = Field(..., description="Total number of feed items")
    page: int = Field(..., description="Current page number")
    per_page: int = Field(..., description="Items per page")
    pages: int = Field(..., description="Total number of pages")
    has_new_episodes: bool = Field(
        False, description="Whether there are new episodes since last view"
    )


# ============================================================================
# Episode View Schemas
# ============================================================================


class EpisodeViewCreate(SubscriptionBase):
    """Request schema for recording an episode view."""

    episode_id: int = Field(..., description="ID of the episode to record view for")


class EpisodeViewUpdate(SubscriptionBase):
    """Request schema for updating episode playback progress."""

    playback_position_seconds: Optional[int] = Field(
        None, description="Current playback position in seconds"
    )
    completed: Optional[bool] = Field(
        None, description="Whether the episode has been completed"
    )


class EpisodeViewResponse(SubscriptionBase):
    """Response schema for episode view data."""

    view_id: int = Field(..., description="View record ID")
    episode_id: int = Field(..., description="Episode ID")
    podcast_id: int = Field(..., description="Podcast ID")
    first_viewed_at: datetime = Field(..., description="When first viewed")
    last_viewed_at: datetime = Field(..., description="When last viewed")
    view_count: int = Field(..., description="Number of times viewed")
    playback_position_seconds: Optional[int] = Field(
        None, description="Last playback position"
    )
    completed: bool = Field(..., description="Whether episode is completed")


# ============================================================================
# Podcast Stats Schemas
# ============================================================================


class PodcastStatsResponse(SubscriptionBase):
    """Response schema for podcast subscription stats (owner-only)."""

    podcast_id: int = Field(..., description="Podcast ID")
    subscriber_count: int = Field(..., description="Number of subscribers")
    total_play_count: int = Field(..., description="Total plays across all episodes")
    episode_count: int = Field(..., description="Number of episodes")
    average_plays_per_episode: float = Field(
        ..., description="Average plays per episode"
    )


class PodcastStatsItem(SubscriptionBase):
    """Stats for a single podcast in the my-public list."""

    podcast_id: int = Field(..., description="Podcast ID")
    title: str = Field(..., description="Podcast title")
    subscriber_count: int = Field(..., description="Number of subscribers")
    total_play_count: int = Field(..., description="Total plays")
    episode_count: int = Field(..., description="Number of episodes")


class MyPublicPodcastStats(SubscriptionBase):
    """Response schema for user's public podcast stats (Pro tier)."""

    items: list[PodcastStatsItem] = Field(
        ..., description="List of public podcasts with stats"
    )
    total_subscribers: int = Field(
        ..., description="Total subscribers across all public podcasts"
    )
    total_plays: int = Field(
        ..., description="Total plays across all public podcasts"
    )


# ============================================================================
# Unsubscribe Schema
# ============================================================================


class UnsubscribeResponse(SubscriptionBase):
    """Response schema for unsubscribe operation."""

    success: bool = Field(..., description="Whether unsubscribe was successful")
    message: str = Field(..., description="Status message")


# ============================================================================
# Unread Count Schema
# ============================================================================


class UnreadCountResponse(SubscriptionBase):
    """Response schema for unread episode count."""

    unread_count: int = Field(..., description="Number of unread episodes from subscriptions")
