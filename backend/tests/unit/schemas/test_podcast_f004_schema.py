"""
Unit tests for DD-F004 Enhanced Podcast schemas.

Tests validation, serialization, and field constraints for F004 podcast schemas.
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.podcast_f004 import (
    SegmentMix,
    PublicationSchedule,
    PodcastBase,
    PodcastCreateRequest,
    PodcastUpdateRequest,
    PodcastStatusUpdate,
    EpisodeStats,
    PodcastResponseF004,
    PodcastDetailResponse,
    CoverImageUploadResponse,
)


class TestSegmentMix:
    """Tests for SegmentMix schema."""

    def test_default_values(self):
        """Test that default values are applied."""
        segment_mix = SegmentMix()
        assert segment_mix.include_intro is True
        assert segment_mix.include_news is True
        assert segment_mix.include_topics is True
        assert segment_mix.include_outro is True

    def test_custom_values(self):
        """Test with custom segment configuration."""
        segment_mix = SegmentMix(
            include_intro=True,
            include_news=False,
            include_topics=True,
            include_outro=True,
        )
        assert segment_mix.include_news is False
        assert segment_mix.include_topics is True

    def test_all_disabled(self):
        """Test with all segments disabled."""
        segment_mix = SegmentMix(
            include_intro=False,
            include_news=False,
            include_topics=False,
            include_outro=False,
        )
        assert segment_mix.include_intro is False
        assert segment_mix.include_outro is False


class TestPublicationSchedule:
    """Tests for PublicationSchedule schema."""

    def test_default_time(self):
        """Test default time of day."""
        schedule = PublicationSchedule()
        assert schedule.time_of_day == "09:00"
        assert schedule.day_of_week is None

    def test_with_day_of_week(self):
        """Test schedule with day of week."""
        schedule = PublicationSchedule(day_of_week=1, time_of_day="10:00")
        assert schedule.day_of_week == 1  # Monday
        assert schedule.time_of_day == "10:00"

    def test_day_of_week_validation_valid(self):
        """Test valid day of week values (0-6)."""
        for day in range(7):
            schedule = PublicationSchedule(day_of_week=day)
            assert schedule.day_of_week == day

    def test_day_of_week_validation_too_low(self):
        """Test that day_of_week below 0 is rejected."""
        with pytest.raises(ValidationError):
            PublicationSchedule(day_of_week=-1)

    def test_day_of_week_validation_too_high(self):
        """Test that day_of_week above 6 is rejected."""
        with pytest.raises(ValidationError):
            PublicationSchedule(day_of_week=7)


class TestPodcastBase:
    """Tests for PodcastBase schema."""

    def test_valid_creation(self):
        """Test creating base podcast with valid data."""
        podcast = PodcastBase(title="Test Podcast")
        assert podcast.title == "Test Podcast"
        assert podcast.language == "en"  # default
        assert podcast.target_duration_minutes == 20  # default
        assert podcast.description is None

    def test_title_max_length(self):
        """Test title max length validation."""
        with pytest.raises(ValidationError):
            PodcastBase(title="x" * 201)

    def test_language_max_length(self):
        """Test language max length validation."""
        with pytest.raises(ValidationError):
            PodcastBase(title="Test", language="x" * 11)

    def test_duration_validation_min(self):
        """Test minimum duration validation."""
        with pytest.raises(ValidationError):
            PodcastBase(title="Test", target_duration_minutes=4)

    def test_duration_validation_max(self):
        """Test maximum duration validation."""
        with pytest.raises(ValidationError):
            PodcastBase(title="Test", target_duration_minutes=121)

    def test_duration_boundary_values(self):
        """Test boundary values for duration."""
        podcast_min = PodcastBase(title="Test", target_duration_minutes=5)
        assert podcast_min.target_duration_minutes == 5

        podcast_max = PodcastBase(title="Test", target_duration_minutes=120)
        assert podcast_max.target_duration_minutes == 120


class TestPodcastCreateRequest:
    """Tests for PodcastCreateRequest schema."""

    def test_valid_creation_minimal(self):
        """Test creating podcast with minimal required fields."""
        request = PodcastCreateRequest(
            title="Test Podcast",
            content_area_ids=[1],
        )
        assert request.title == "Test Podcast"
        assert request.status == "active"  # default
        assert request.episode_frequency == "weekly"  # default
        assert len(request.content_area_ids) == 1

    def test_valid_creation_full(self):
        """Test creating podcast with all fields."""
        request = PodcastCreateRequest(
            title="Full Podcast",
            description="Full description",
            language="en",
            target_duration_minutes=30,
            cover_image_url="https://example.com/cover.jpg",
            segment_mix=SegmentMix(include_intro=True, include_news=True),
            episode_frequency="daily",
            publication_schedule=PublicationSchedule(time_of_day="08:00"),
            host_caster_id=1,
            guest_caster_ids=[2, 3],
            content_area_ids=[1, 2],
            status="active",
        )
        assert request.title == "Full Podcast"
        assert request.host_caster_id == 1
        assert len(request.guest_caster_ids) == 2

    def test_episode_frequency_validation_valid(self):
        """Test valid episode frequency values."""
        valid_frequencies = ["daily", "weekly", "manual"]
        for freq in valid_frequencies:
            request = PodcastCreateRequest(
                title="Test",
                content_area_ids=[1],
                episode_frequency=freq,
            )
            assert request.episode_frequency == freq

    def test_episode_frequency_validation_invalid(self):
        """Test invalid episode frequency is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            PodcastCreateRequest(
                title="Test",
                content_area_ids=[1],
                episode_frequency="hourly",
            )
        assert "daily, weekly, or manual" in str(exc_info.value).lower()

    def test_status_validation_valid(self):
        """Test valid status values."""
        for status in ["active", "archived"]:
            request = PodcastCreateRequest(
                title="Test",
                content_area_ids=[1],
                status=status,
            )
            assert request.status == status

    def test_status_validation_invalid(self):
        """Test invalid status is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            PodcastCreateRequest(
                title="Test",
                content_area_ids=[1],
                status="pending",
            )
        assert "active or archived" in str(exc_info.value).lower()

    def test_content_area_ids_required(self):
        """Test that content_area_ids is required."""
        with pytest.raises(ValidationError):
            PodcastCreateRequest(title="Test")

    def test_content_area_ids_min_length(self):
        """Test that at least one content area is required."""
        with pytest.raises(ValidationError):
            PodcastCreateRequest(title="Test", content_area_ids=[])

    def test_content_area_ids_max_length(self):
        """Test that max 5 content areas are allowed."""
        with pytest.raises(ValidationError):
            PodcastCreateRequest(title="Test", content_area_ids=[1, 2, 3, 4, 5, 6])

    def test_cover_image_url_max_length(self):
        """Test cover image URL max length."""
        with pytest.raises(ValidationError):
            PodcastCreateRequest(
                title="Test",
                content_area_ids=[1],
                cover_image_url="x" * 501,
            )


class TestPodcastUpdateRequest:
    """Tests for PodcastUpdateRequest schema."""

    def test_empty_update(self):
        """Test empty update (all fields optional)."""
        update = PodcastUpdateRequest()
        assert update.title is None
        assert update.episode_frequency is None

    def test_partial_update(self):
        """Test partial field update."""
        update = PodcastUpdateRequest(
            title="Updated Title",
            target_duration_minutes=45,
        )
        assert update.title == "Updated Title"
        assert update.target_duration_minutes == 45
        assert update.description is None

    def test_episode_frequency_validation(self):
        """Test episode frequency validation on update."""
        # Valid
        update = PodcastUpdateRequest(episode_frequency="daily")
        assert update.episode_frequency == "daily"

        # Invalid
        with pytest.raises(ValidationError):
            PodcastUpdateRequest(episode_frequency="biweekly")

    def test_content_area_ids_validation(self):
        """Test content area IDs validation on update."""
        # Valid within limits
        update = PodcastUpdateRequest(content_area_ids=[1, 2, 3])
        assert len(update.content_area_ids) == 3

        # Empty is not allowed when field is provided
        with pytest.raises(ValidationError):
            PodcastUpdateRequest(content_area_ids=[])

        # Max 5
        with pytest.raises(ValidationError):
            PodcastUpdateRequest(content_area_ids=[1, 2, 3, 4, 5, 6])

    def test_segment_mix_as_dict(self):
        """Test segment mix accepts dict."""
        update = PodcastUpdateRequest(
            segment_mix={"include_intro": True, "include_news": False}
        )
        assert update.segment_mix["include_news"] is False

    def test_publication_schedule_as_dict(self):
        """Test publication schedule accepts dict."""
        update = PodcastUpdateRequest(
            publication_schedule={"time_of_day": "10:00", "day_of_week": 2}
        )
        assert update.publication_schedule["time_of_day"] == "10:00"


class TestPodcastStatusUpdate:
    """Tests for PodcastStatusUpdate schema."""

    def test_valid_status_active(self):
        """Test setting status to active."""
        update = PodcastStatusUpdate(status="active")
        assert update.status == "active"

    def test_valid_status_archived(self):
        """Test setting status to archived."""
        update = PodcastStatusUpdate(status="archived")
        assert update.status == "archived"

    def test_invalid_status(self):
        """Test invalid status is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            PodcastStatusUpdate(status="deleted")
        assert "active or archived" in str(exc_info.value).lower()

    def test_status_required(self):
        """Test that status field is required."""
        with pytest.raises(ValidationError):
            PodcastStatusUpdate()


class TestEpisodeStatsF004:
    """Tests for EpisodeStats schema (F004 version)."""

    def test_default_values(self):
        """Test default values."""
        stats = EpisodeStats()
        assert stats.total == 0
        assert stats.published == 0
        assert stats.draft == 0
        assert stats.generating == 0

    def test_with_values(self):
        """Test with actual values."""
        stats = EpisodeStats(total=10, published=5, draft=3, generating=2)
        assert stats.total == 10
        assert stats.published == 5
        assert stats.draft == 3
        assert stats.generating == 2


class TestPodcastResponseF004:
    """Tests for PodcastResponseF004 schema."""

    def test_valid_response(self):
        """Test creating valid response."""
        response = PodcastResponseF004(
            title="Test Podcast",
            podcast_id=1,
            status="active",
            created_date=datetime(2025, 11, 1, 10, 0, 0),
        )
        assert response.podcast_id == 1
        assert response.status == "active"

    def test_response_with_all_fields(self):
        """Test response with all fields populated."""
        response = PodcastResponseF004(
            title="Full Response",
            description="Description",
            language="en",
            target_duration_minutes=30,
            podcast_id=1,
            user_id=2,
            cover_image_url="https://example.com/cover.jpg",
            status="active",
            segment_mix={"include_intro": True},
            episode_frequency="weekly",
            publication_schedule={"time_of_day": "09:00"},
            host_caster_id=1,
            guest_caster_ids=[2, 3],
            content_areas=[],
            created_date=datetime(2025, 11, 1),
            archived_at=None,
        )
        assert response.user_id == 2
        assert response.host_caster_id == 1
        assert len(response.guest_caster_ids) == 2

    def test_optional_fields(self):
        """Test optional fields default to None or empty."""
        response = PodcastResponseF004(
            title="Minimal",
            podcast_id=1,
            status="active",
            created_date=datetime.now(),
        )
        assert response.user_id is None
        assert response.cover_image_url is None
        assert response.segment_mix is None
        assert response.episode_frequency is None
        assert response.host_caster_id is None
        assert response.archived_at is None

    def test_from_attributes_config(self):
        """Test that from_attributes is enabled in config."""
        assert PodcastResponseF004.model_config.get("from_attributes") is True


class TestPodcastDetailResponse:
    """Tests for PodcastDetailResponse schema."""

    def test_inherits_from_response(self):
        """Test that detail response includes episode stats."""
        stats = EpisodeStats(total=10, published=5)
        response = PodcastDetailResponse(
            title="Detailed Podcast",
            podcast_id=1,
            status="active",
            created_date=datetime.now(),
            episode_stats=stats,
        )
        assert response.podcast_id == 1
        assert response.episode_stats.total == 10
        assert response.episode_stats.published == 5

    def test_episode_stats_required(self):
        """Test that episode_stats is required for detail response."""
        with pytest.raises(ValidationError):
            PodcastDetailResponse(
                title="Test",
                podcast_id=1,
                status="active",
                created_date=datetime.now(),
                # Missing episode_stats
            )


class TestCoverImageUploadResponse:
    """Tests for CoverImageUploadResponse schema."""

    def test_valid_response(self):
        """Test creating valid cover image response."""
        response = CoverImageUploadResponse(url="https://example.com/cover.jpg")
        assert response.url == "https://example.com/cover.jpg"

    def test_url_required(self):
        """Test that URL is required."""
        with pytest.raises(ValidationError):
            CoverImageUploadResponse()

    def test_data_url(self):
        """Test with data URL."""
        response = CoverImageUploadResponse(url="data:image/png;base64,ABC123...")
        assert response.url.startswith("data:image/")
