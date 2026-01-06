"""
Unit tests for subscription schemas (F083).

Tests the Pydantic schemas for subscription endpoints with CamelCase serialization.
"""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionResponse,
    SubscriptionListResponse,
    SubscribedPodcast,
    SubscriptionFeedItem,
    SubscriptionFeedResponse,
    EpisodeViewCreate,
    EpisodeViewUpdate,
    EpisodeViewResponse,
    PodcastStatsResponse,
    MyPublicPodcastStats,
)


class TestSubscriptionCreate:
    """Tests for SubscriptionCreate schema."""

    def test_valid_subscription_create(self):
        """Test creating a valid subscription request."""
        data = {"podcast_id": 1}
        schema = SubscriptionCreate(**data)
        assert schema.podcast_id == 1

    def test_subscription_create_requires_podcast_id(self):
        """Test that podcast_id is required."""
        with pytest.raises(ValidationError):
            SubscriptionCreate()


class TestSubscriptionResponse:
    """Tests for SubscriptionResponse schema."""

    def test_valid_subscription_response(self):
        """Test creating a valid subscription response."""
        now = datetime.now(timezone.utc)
        data = {
            "subscription_id": 1,
            "user_id": 10,
            "podcast_id": 20,
            "subscribed_at": now,
            "is_active": True,
            "notification_enabled": True,
        }
        schema = SubscriptionResponse(**data)
        assert schema.subscription_id == 1
        assert schema.user_id == 10
        assert schema.podcast_id == 20

    def test_camelcase_serialization(self):
        """Test that response uses CamelCase in JSON output."""
        now = datetime.now(timezone.utc)
        data = {
            "subscription_id": 1,
            "user_id": 10,
            "podcast_id": 20,
            "subscribed_at": now,
            "is_active": True,
            "notification_enabled": True,
        }
        schema = SubscriptionResponse(**data)
        json_data = schema.model_dump(by_alias=True)
        assert "subscriptionId" in json_data
        assert "userId" in json_data
        assert "podcastId" in json_data
        assert "subscribedAt" in json_data
        assert "isActive" in json_data
        assert "notificationEnabled" in json_data


class TestSubscribedPodcast:
    """Tests for SubscribedPodcast schema."""

    def test_valid_subscribed_podcast(self):
        """Test creating a valid subscribed podcast."""
        now = datetime.now(timezone.utc)
        data = {
            "subscription_id": 1,
            "podcast_id": 20,
            "title": "Test Podcast",
            "description": "A test podcast",
            "cover_image_url": "https://example.com/cover.jpg",
            "subscriber_count": 100,
            "episode_count": 10,
            "latest_episode_date": now,
            "subscribed_at": now,
            "is_active": True,
            "notification_enabled": True,
        }
        schema = SubscribedPodcast(**data)
        assert schema.podcast_id == 20
        assert schema.title == "Test Podcast"
        assert schema.subscriber_count == 100

    def test_optional_fields(self):
        """Test that optional fields can be None."""
        now = datetime.now(timezone.utc)
        data = {
            "subscription_id": 1,
            "podcast_id": 20,
            "title": "Test Podcast",
            "description": None,
            "cover_image_url": None,
            "subscriber_count": 0,
            "episode_count": 0,
            "latest_episode_date": None,
            "subscribed_at": now,
            "is_active": True,
            "notification_enabled": True,
        }
        schema = SubscribedPodcast(**data)
        assert schema.description is None
        assert schema.cover_image_url is None


class TestSubscriptionListResponse:
    """Tests for SubscriptionListResponse schema."""

    def test_valid_subscription_list(self):
        """Test creating a valid subscription list response."""
        now = datetime.now(timezone.utc)
        data = {
            "subscriptions": [
                {
                    "subscription_id": 1,
                    "podcast_id": 20,
                    "title": "Test Podcast",
                    "description": None,
                    "cover_image_url": None,
                    "subscriber_count": 100,
                    "episode_count": 10,
                    "latest_episode_date": now,
                    "subscribed_at": now,
                    "is_active": True,
                    "notification_enabled": True,
                }
            ],
            "total": 1,
            "limit": 20,
            "offset": 0,
        }
        schema = SubscriptionListResponse(**data)
        assert len(schema.subscriptions) == 1
        assert schema.total == 1
        assert schema.limit == 20
        assert schema.offset == 0


class TestSubscriptionFeedItem:
    """Tests for SubscriptionFeedItem schema."""

    def test_valid_feed_item(self):
        """Test creating a valid subscription feed item."""
        now = datetime.now(timezone.utc)
        data = {
            "episode_id": 1,
            "podcast_id": 20,
            "podcast_title": "Test Podcast",
            "podcast_cover_url": "https://example.com/cover.jpg",
            "episode_number": 5,
            "title": "Episode Title",
            "description": "Episode description",
            "audio_duration_seconds": 1800,
            "public_published_date": now,
            "play_count": 150,
        }
        schema = SubscriptionFeedItem(**data)
        assert schema.episode_id == 1
        assert schema.podcast_title == "Test Podcast"


class TestSubscriptionFeedResponse:
    """Tests for SubscriptionFeedResponse schema."""

    def test_valid_feed_response(self):
        """Test creating a valid subscription feed response."""
        now = datetime.now(timezone.utc)
        data = {
            "items": [
                {
                    "episode_id": 1,
                    "podcast_id": 20,
                    "podcast_title": "Test Podcast",
                    "podcast_cover_url": None,
                    "episode_number": 5,
                    "title": "Episode Title",
                    "description": None,
                    "audio_duration_seconds": 1800,
                    "public_published_date": now,
                    "play_count": 0,
                }
            ],
            "total": 1,
            "page": 1,
            "per_page": 20,
            "pages": 1,
            "has_new_episodes": True,
        }
        schema = SubscriptionFeedResponse(**data)
        assert len(schema.items) == 1
        assert schema.has_new_episodes is True


class TestEpisodeViewCreate:
    """Tests for EpisodeViewCreate schema."""

    def test_valid_view_create(self):
        """Test creating a valid episode view request."""
        data = {"episode_id": 1}
        schema = EpisodeViewCreate(**data)
        assert schema.episode_id == 1

    def test_view_create_requires_episode_id(self):
        """Test that episode_id is required."""
        with pytest.raises(ValidationError):
            EpisodeViewCreate()


class TestEpisodeViewUpdate:
    """Tests for EpisodeViewUpdate schema."""

    def test_valid_view_update(self):
        """Test creating a valid episode view update."""
        data = {
            "playback_position_seconds": 300,
            "completed": True,
        }
        schema = EpisodeViewUpdate(**data)
        assert schema.playback_position_seconds == 300
        assert schema.completed is True

    def test_all_fields_optional(self):
        """Test that all fields are optional."""
        schema = EpisodeViewUpdate()
        assert schema.playback_position_seconds is None
        assert schema.completed is None


class TestEpisodeViewResponse:
    """Tests for EpisodeViewResponse schema."""

    def test_valid_view_response(self):
        """Test creating a valid episode view response."""
        now = datetime.now(timezone.utc)
        data = {
            "view_id": 1,
            "episode_id": 10,
            "podcast_id": 20,
            "first_viewed_at": now,
            "last_viewed_at": now,
            "view_count": 3,
            "playback_position_seconds": 120,
            "completed": False,
        }
        schema = EpisodeViewResponse(**data)
        assert schema.view_id == 1
        assert schema.view_count == 3

    def test_camelcase_serialization(self):
        """Test that response uses CamelCase in JSON output."""
        now = datetime.now(timezone.utc)
        data = {
            "view_id": 1,
            "episode_id": 10,
            "podcast_id": 20,
            "first_viewed_at": now,
            "last_viewed_at": now,
            "view_count": 3,
            "playback_position_seconds": None,
            "completed": False,
        }
        schema = EpisodeViewResponse(**data)
        json_data = schema.model_dump(by_alias=True)
        assert "viewId" in json_data
        assert "episodeId" in json_data
        assert "firstViewedAt" in json_data
        assert "lastViewedAt" in json_data
        assert "viewCount" in json_data
        assert "playbackPositionSeconds" in json_data


class TestPodcastStatsResponse:
    """Tests for PodcastStatsResponse schema."""

    def test_valid_stats_response(self):
        """Test creating a valid podcast stats response."""
        data = {
            "podcast_id": 1,
            "subscriber_count": 500,
            "total_play_count": 10000,
            "episode_count": 50,
            "average_plays_per_episode": 200.0,
        }
        schema = PodcastStatsResponse(**data)
        assert schema.podcast_id == 1
        assert schema.subscriber_count == 500
        assert schema.total_play_count == 10000

    def test_camelcase_serialization(self):
        """Test that response uses CamelCase in JSON output."""
        data = {
            "podcast_id": 1,
            "subscriber_count": 500,
            "total_play_count": 10000,
            "episode_count": 50,
            "average_plays_per_episode": 200.0,
        }
        schema = PodcastStatsResponse(**data)
        json_data = schema.model_dump(by_alias=True)
        assert "podcastId" in json_data
        assert "subscriberCount" in json_data
        assert "totalPlayCount" in json_data
        assert "episodeCount" in json_data
        assert "averagePlaysPerEpisode" in json_data


class TestMyPublicPodcastStats:
    """Tests for MyPublicPodcastStats schema."""

    def test_valid_my_public_stats(self):
        """Test creating a valid my public podcast stats response."""
        data = {
            "items": [
                {
                    "podcast_id": 1,
                    "title": "My Podcast",
                    "subscriber_count": 100,
                    "total_play_count": 5000,
                    "episode_count": 20,
                }
            ],
            "total_subscribers": 100,
            "total_plays": 5000,
        }
        schema = MyPublicPodcastStats(**data)
        assert len(schema.items) == 1
        assert schema.total_subscribers == 100
        assert schema.total_plays == 5000

    def test_camelcase_serialization(self):
        """Test that response uses CamelCase in JSON output."""
        data = {
            "items": [],
            "total_subscribers": 0,
            "total_plays": 0,
        }
        schema = MyPublicPodcastStats(**data)
        json_data = schema.model_dump(by_alias=True)
        assert "totalSubscribers" in json_data
        assert "totalPlays" in json_data
