"""
Unit tests for Episode Pydantic schemas.

Tests validation, serialization, and field constraints for episode API.
"""

from datetime import datetime, timezone, date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.episode import (
    EpisodeGenerateRequest,
    EpisodeRegenerateRequest,
    EpisodeResponse,
    EpisodeSegmentResponse,
    EpisodeListItem,
    EpisodeListResponse,
    EpisodeArticleResponse,
    EpisodeDetailResponse,
    EpisodeGenerationRequest,
    EpisodeGenerationResponse,
    EpisodeStatusResponse,
    EpisodeRetryResponse,
    EpisodeStatisticsResponse,
    RecentEpisodeItem,
    RecentEpisodesResponse,
    EpisodeFilteredListResponse,
    PodcastCountResponse,
    EpisodePublishResponse,
    ContentAreaItem,
    PodcastInfo,
    CreatorInfo,
    PublicEpisodeItem,
    PublicEpisodeListResponse,
    AdjacentEpisodeInfo,
    AdjacentEpisodesResponse,
    SegmentCasterInfo,
    EpisodeSegmentDetailResponse,
)


class TestEpisodeGenerateRequest:
    """Tests for EpisodeGenerateRequest schema."""

    def test_valid_generate_request(self):
        """Test creating generate request with valid data."""
        request = EpisodeGenerateRequest(
            podcast_id=1,
            date=date(2025, 1, 15),
        )

        assert request.podcast_id == 1
        assert request.date == date(2025, 1, 15)

    def test_generate_request_camelcase_input(self):
        """Test camelCase alias for input."""
        data = {
            "podcastId": 123,
            "date": "2025-01-15",
        }

        request = EpisodeGenerateRequest(**data)
        assert request.podcast_id == 123


class TestEpisodeRegenerateRequest:
    """Tests for EpisodeRegenerateRequest schema."""

    def test_regenerate_request_defaults(self):
        """Test regenerate request default values."""
        request = EpisodeRegenerateRequest()

        assert request.regenerate_topics is False
        assert request.regenerate_scripts is True
        assert request.regenerate_audio is False

    def test_regenerate_request_custom_values(self):
        """Test regenerate request with custom values."""
        request = EpisodeRegenerateRequest(
            regenerate_topics=True,
            regenerate_scripts=True,
            regenerate_audio=True,
        )

        assert request.regenerate_topics is True
        assert request.regenerate_audio is True

    def test_regenerate_request_camelcase_input(self):
        """Test camelCase alias input."""
        data = {
            "regenerateTopics": True,
            "regenerateScripts": False,
            "regenerateAudio": True,
        }

        request = EpisodeRegenerateRequest(**data)

        assert request.regenerate_topics is True
        assert request.regenerate_scripts is False


class TestEpisodeResponse:
    """Tests for EpisodeResponse schema."""

    def test_valid_episode_response(self):
        """Test creating episode response with valid data."""
        now = datetime.now(timezone.utc)
        response = EpisodeResponse(
            episode_id=1,
            podcast_id=1,
            title="Episode 1",
            description="First episode",
            date=date(2025, 1, 15),
            status="completed",
            duration_seconds=1800,
            audio_file_path="/audio/episode1.mp3",
            script_generated_at=now,
            audio_generated_at=now,
            error_message=None,
            created_at=now,
            updated_at=now,
        )

        assert response.episode_id == 1
        assert response.status == "completed"
        assert response.duration_seconds == 1800

    def test_episode_response_serialization_alias(self):
        """Test serialization uses camelCase aliases."""
        now = datetime.now(timezone.utc)
        response = EpisodeResponse(
            episode_id=1,
            podcast_id=1,
            title="Test",
            description=None,
            date=date(2025, 1, 15),
            status="pending",
            created_at=now,
            updated_at=now,
        )

        data = response.model_dump(by_alias=True)

        assert "episodeId" in data
        assert "podcastId" in data
        assert "durationSeconds" in data
        assert "audioFilePath" in data
        assert "scriptGeneratedAt" in data
        assert "audioGeneratedAt" in data
        assert "errorMessage" in data
        assert "createdAt" in data
        assert "updatedAt" in data


class TestEpisodeSegmentResponse:
    """Tests for EpisodeSegmentResponse schema."""

    def test_valid_segment_response(self):
        """Test creating segment response with valid data."""
        now = datetime.now(timezone.utc)
        response = EpisodeSegmentResponse(
            segment_id=1,
            episode_id=1,
            topic_id=1,
            segment_type="intro",
            segment_order=0,
            script_text="Welcome to the show!",
            participating_casters=[1, 2],
            audio_file_path="/audio/segment1.mp3",
            duration_seconds=60,
            status="completed",
            llm_config_id=1,
            llm_cost=Decimal("0.05"),
            created_at=now,
            updated_at=now,
        )

        assert response.segment_id == 1
        assert response.segment_type == "intro"
        assert len(response.participating_casters) == 2

    def test_segment_response_serialization(self):
        """Test segment response serialization."""
        now = datetime.now(timezone.utc)
        response = EpisodeSegmentResponse(
            segment_id=1,
            episode_id=1,
            segment_type="news",
            segment_order=1,
            participating_casters=[1],
            status="pending",
            created_at=now,
            updated_at=now,
        )

        data = response.model_dump(by_alias=True)

        assert "segmentId" in data
        assert "episodeId" in data
        assert "topicId" in data
        assert "segmentType" in data
        assert "segmentOrder" in data
        assert "scriptText" in data
        assert "participatingCasters" in data


class TestEpisodeListItem:
    """Tests for EpisodeListItem schema."""

    def test_episode_list_item(self):
        """Test creating episode list item."""
        item = EpisodeListItem(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            title="Episode 1",
            description="Test episode",
            status="completed",
            audio_file_path="/audio/ep1.mp3",
            audio_duration_seconds=1800,
            total_cost_usd=0.50,
            created_date="2025-01-15",
            completed_date="2025-01-15",
            is_public=True,
            public_published_date=datetime.now(timezone.utc),
        )

        assert item.episode_id == 1
        assert item.is_public is True

    def test_episode_list_item_serialization(self):
        """Test episode list item serialization."""
        item = EpisodeListItem(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            status="pending",
            total_cost_usd=0.0,
        )

        data = item.model_dump(by_alias=True)

        assert "episodeId" in data
        assert "podcastId" in data
        assert "episodeNumber" in data
        assert "audioFilePath" in data
        assert "audioDurationSeconds" in data
        assert "totalCostUsd" in data
        assert "isPublic" in data
        assert "publicPublishedDate" in data


class TestEpisodeListResponse:
    """Tests for EpisodeListResponse schema."""

    def test_episode_list_response(self):
        """Test creating episode list response."""
        item = EpisodeListItem(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            status="completed",
            total_cost_usd=0.50,
        )

        response = EpisodeListResponse(
            total=1,
            page=1,
            per_page=20,
            items=[item],
        )

        assert response.total == 1
        assert response.page == 1
        assert len(response.items) == 1


class TestEpisodeDetailResponse:
    """Tests for EpisodeDetailResponse schema."""

    def test_episode_detail_response(self):
        """Test creating episode detail response."""
        now = datetime.now(timezone.utc)
        segment = EpisodeSegmentResponse(
            segment_id=1,
            episode_id=1,
            segment_type="intro",
            segment_order=0,
            participating_casters=[1],
            status="completed",
            created_at=now,
            updated_at=now,
        )
        article = EpisodeArticleResponse(
            article_id=1,
            assigned_date="2025-01-15",
        )

        response = EpisodeDetailResponse(
            episode_id=1,
            podcast_id=1,
            podcast_title="Test Podcast",
            episode_number=1,
            title="Episode 1",
            description="Test description",
            status="completed",
            script_content="Full script here",
            audio_file_path="/audio/ep1.mp3",
            audio_stream_url="/api/v1/episodes/1/audio",
            audio_duration_seconds=1800,
            audio_file_size_bytes=5000000,
            total_cost_usd=0.50,
            created_date="2025-01-15",
            completed_date="2025-01-15",
            is_public=True,
            public_published_date=now,
            segments=[segment],
            articles=[article],
        )

        assert response.episode_id == 1
        assert len(response.segments) == 1
        assert len(response.articles) == 1


class TestEpisodeGenerationRequest:
    """Tests for EpisodeGenerationRequest schema."""

    def test_generation_request(self):
        """Test creating generation request."""
        request = EpisodeGenerationRequest(podcast_id=1)
        assert request.podcast_id == 1

    def test_generation_request_camelcase_input(self):
        """Test camelCase input."""
        data = {"podcastId": 123}
        request = EpisodeGenerationRequest(**data)
        assert request.podcast_id == 123


class TestEpisodeStatusResponse:
    """Tests for EpisodeStatusResponse schema."""

    def test_status_response(self):
        """Test creating status response."""
        response = EpisodeStatusResponse(
            episode_id=1,
            status="generating_audio",
            total_segments=10,
            completed_segments=5,
            progress_percent=50,
        )

        assert response.episode_id == 1
        assert response.progress_percent == 50

    def test_status_response_serialization(self):
        """Test status response serialization."""
        response = EpisodeStatusResponse(
            episode_id=1,
            status="pending",
            total_segments=0,
            completed_segments=0,
            progress_percent=0,
        )

        data = response.model_dump(by_alias=True)

        assert "episodeId" in data
        assert "totalSegments" in data
        assert "completedSegments" in data
        assert "progressPercent" in data


class TestEpisodeStatisticsResponse:
    """Tests for EpisodeStatisticsResponse schema."""

    def test_statistics_response(self):
        """Test creating statistics response."""
        response = EpisodeStatisticsResponse(
            total_segments=10,
            total_duration_seconds=1800,
            total_cost_usd=0.75,
        )

        assert response.total_segments == 10
        assert response.total_duration_seconds == 1800


class TestRecentEpisodeItem:
    """Tests for RecentEpisodeItem schema."""

    def test_recent_episode_item(self):
        """Test creating recent episode item."""
        item = RecentEpisodeItem(
            episode_id=1,
            podcast_id=1,
            podcast_title="Test Podcast",
            podcast_cover_url="/covers/podcast1.jpg",
            episode_number=1,
            title="Episode 1",
            description="Test",
            status="completed",
            display_status="Completed",
            status_icon="check",
            status_color="green",
            audio_file_path="/audio/ep1.mp3",
            audio_duration_seconds=1800,
            total_cost_usd=0.50,
            created_date="2025-01-15",
            completed_date="2025-01-15",
            is_public=True,
        )

        assert item.display_status == "Completed"
        assert item.status_color == "green"


class TestRecentEpisodesResponse:
    """Tests for RecentEpisodesResponse schema."""

    def test_recent_episodes_response(self):
        """Test creating recent episodes response."""
        item = RecentEpisodeItem(
            episode_id=1,
            podcast_id=1,
            podcast_title="Test",
            episode_number=1,
            status="completed",
            display_status="Completed",
        )

        response = RecentEpisodesResponse(
            total=1,
            items=[item],
        )

        assert response.total == 1


class TestPodcastCountResponse:
    """Tests for PodcastCountResponse schema."""

    def test_podcast_count_response(self):
        """Test creating podcast count response."""
        response = PodcastCountResponse(
            count=5,
            has_podcasts=True,
        )

        assert response.count == 5
        assert response.has_podcasts is True

    def test_podcast_count_zero(self):
        """Test podcast count with zero podcasts."""
        response = PodcastCountResponse(
            count=0,
            has_podcasts=False,
        )

        assert response.count == 0
        assert response.has_podcasts is False


class TestEpisodePublishResponse:
    """Tests for EpisodePublishResponse schema."""

    def test_publish_response(self):
        """Test creating publish response."""
        now = datetime.now(timezone.utc)
        response = EpisodePublishResponse(
            episode_id=1,
            is_public=True,
            public_published_date=now,
            message="Episode published successfully",
        )

        assert response.is_public is True
        assert response.message == "Episode published successfully"


class TestContentAreaItem:
    """Tests for ContentAreaItem schema."""

    def test_content_area_item(self):
        """Test creating content area item."""
        item = ContentAreaItem(
            content_area_id=1,
            name="Technology",
            slug="technology",
        )

        assert item.content_area_id == 1
        assert item.slug == "technology"


class TestPodcastInfo:
    """Tests for PodcastInfo schema."""

    def test_podcast_info(self):
        """Test creating podcast info."""
        content_areas = [
            ContentAreaItem(content_area_id=1, name="Tech", slug="tech"),
        ]

        info = PodcastInfo(
            podcast_id=1,
            title="Test Podcast",
            cover_image_url="/covers/podcast1.jpg",
            content_areas=content_areas,
        )

        assert info.podcast_id == 1
        assert len(info.content_areas) == 1


class TestCreatorInfo:
    """Tests for CreatorInfo schema."""

    def test_creator_info(self):
        """Test creating creator info."""
        info = CreatorInfo(
            user_id=1,
            first_name="John",
            last_name="Doe",
            full_name="John Doe",
        )

        assert info.user_id == 1
        assert info.full_name == "John Doe"


class TestPublicEpisodeItem:
    """Tests for PublicEpisodeItem schema."""

    def test_public_episode_item(self):
        """Test creating public episode item."""
        podcast = PodcastInfo(
            podcast_id=1,
            title="Test",
        )
        creator = CreatorInfo(
            user_id=1,
            first_name="John",
            last_name="Doe",
            full_name="John Doe",
        )

        item = PublicEpisodeItem(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            title="Episode 1",
            status="completed",
            podcast=podcast,
            creator=creator,
        )

        assert item.episode_id == 1
        assert item.podcast.title == "Test"
        assert item.creator.full_name == "John Doe"


class TestPublicEpisodeListResponse:
    """Tests for PublicEpisodeListResponse schema."""

    def test_public_episode_list_response(self):
        """Test creating public episode list response."""
        podcast = PodcastInfo(podcast_id=1, title="Test")
        creator = CreatorInfo(
            user_id=1,
            first_name="John",
            last_name="Doe",
            full_name="John Doe",
        )
        item = PublicEpisodeItem(
            episode_id=1,
            podcast_id=1,
            episode_number=1,
            status="completed",
            podcast=podcast,
            creator=creator,
        )

        response = PublicEpisodeListResponse(
            items=[item],
            total=1,
            page=1,
            per_page=20,
            pages=1,
            has_next=False,
            has_prev=False,
        )

        assert len(response.items) == 1
        assert response.total == 1
        assert response.has_next is False


class TestAdjacentEpisodeInfo:
    """Tests for AdjacentEpisodeInfo schema."""

    def test_adjacent_episode_info(self):
        """Test creating adjacent episode info."""
        info = AdjacentEpisodeInfo(
            episode_id=1,
            episode_number=1,
            title="Episode 1",
        )

        assert info.episode_id == 1
        assert info.title == "Episode 1"


class TestAdjacentEpisodesResponse:
    """Tests for AdjacentEpisodesResponse schema."""

    def test_adjacent_episodes_response(self):
        """Test creating adjacent episodes response."""
        prev_ep = AdjacentEpisodeInfo(episode_id=1, episode_number=1)
        next_ep = AdjacentEpisodeInfo(episode_id=3, episode_number=3)

        response = AdjacentEpisodesResponse(
            previous=prev_ep,
            next=next_ep,
        )

        assert response.previous.episode_id == 1
        assert response.next.episode_id == 3

    def test_adjacent_episodes_nullable(self):
        """Test adjacent episodes with null values."""
        response = AdjacentEpisodesResponse(
            previous=None,
            next=None,
        )

        assert response.previous is None
        assert response.next is None


class TestSegmentCasterInfo:
    """Tests for SegmentCasterInfo schema."""

    def test_segment_caster_info(self):
        """Test creating segment caster info."""
        info = SegmentCasterInfo(
            caster_id=1,
            caster_name="Alex",
            caster_bio="Tech journalist",
            role="host",
            personality_traits={"description": "Analytical"},
            expertise_areas=["AI", "Tech"],
            avatar_url="/avatars/alex.jpg",
        )

        assert info.caster_id == 1
        assert info.role == "host"
        assert "AI" in info.expertise_areas


class TestEpisodeSegmentDetailResponse:
    """Tests for EpisodeSegmentDetailResponse schema."""

    def test_segment_detail_response(self):
        """Test creating segment detail response."""
        now = datetime.now(timezone.utc)
        caster = SegmentCasterInfo(
            caster_id=1,
            caster_name="Alex",
            role="host",
        )

        response = EpisodeSegmentDetailResponse(
            segment_id=1,
            episode_id=1,
            topic_id=1,
            segment_type="intro",
            segment_order=0,
            script_text="Welcome!",
            participating_casters=[1],
            audio_file_path="/audio/seg1.mp3",
            audio_stream_url="/api/v1/episodes/1/segments/1/audio",
            duration_seconds=60,
            start_time_seconds=0,
            status="completed",
            llm_config_id=1,
            llm_cost=Decimal("0.05"),
            created_at=now,
            updated_at=now,
            casters=[caster],
        )

        assert response.segment_id == 1
        assert len(response.casters) == 1
        assert response.casters[0].caster_name == "Alex"

    def test_segment_detail_default_start_time(self):
        """Test segment detail default start time."""
        now = datetime.now(timezone.utc)
        response = EpisodeSegmentDetailResponse(
            segment_id=1,
            episode_id=1,
            segment_type="intro",
            segment_order=0,
            participating_casters=[1],
            status="pending",
            created_at=now,
            updated_at=now,
        )

        assert response.start_time_seconds == 0
