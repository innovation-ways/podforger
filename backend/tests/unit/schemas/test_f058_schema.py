"""Unit tests for F058 Enhanced Podcast View schemas."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.f058 import (
    CoverImageUploadRequest,
    PodcastScheduleUpdate,
    PodcastUpdateRequest,
    CasterResponse,
    ContentAreaResponse,
    PodcastStatsResponse,
    EnhancedPodcastDetailResponse,
    SegmentResponse,
    EpisodeMetadataUpdateRequest,
    EpisodeShareResponse,
)


class TestCoverImageUploadRequest:
    """Tests for CoverImageUploadRequest schema."""

    def test_empty_request(self):
        """Test empty request (no crop)."""
        request = CoverImageUploadRequest()
        assert request.crop_x is None
        assert request.crop_y is None
        assert request.crop_width is None
        assert request.crop_height is None

    def test_full_crop_params(self):
        """Test request with all crop parameters."""
        request = CoverImageUploadRequest(
            cropX=100,
            cropY=50,
            cropWidth=800,
            cropHeight=800,
        )
        assert request.crop_x == 100
        assert request.crop_y == 50
        assert request.crop_width == 800
        assert request.crop_height == 800

    def test_snake_case_input(self):
        """Test snake_case input works."""
        request = CoverImageUploadRequest(
            crop_x=200,
            crop_y=100,
            crop_width=600,
            crop_height=600,
        )
        assert request.crop_x == 200
        assert request.crop_y == 100

    def test_partial_crop_params(self):
        """Test partial crop parameters."""
        request = CoverImageUploadRequest(cropX=50, cropY=75)
        assert request.crop_x == 50
        assert request.crop_y == 75
        assert request.crop_width is None


class TestPodcastScheduleUpdate:
    """Tests for PodcastScheduleUpdate schema."""

    def test_empty_schedule(self):
        """Test empty schedule update."""
        schedule = PodcastScheduleUpdate()
        assert schedule.time_of_day is None
        assert schedule.day_of_week is None

    def test_full_schedule(self):
        """Test full schedule update."""
        schedule = PodcastScheduleUpdate(
            timeOfDay="09:00",
            dayOfWeek="monday",
        )
        assert schedule.time_of_day == "09:00"
        assert schedule.day_of_week == "monday"

    def test_snake_case_input(self):
        """Test snake_case input works."""
        schedule = PodcastScheduleUpdate(
            time_of_day="14:30",
            day_of_week="friday",
        )
        assert schedule.time_of_day == "14:30"
        assert schedule.day_of_week == "friday"


class TestPodcastUpdateRequest:
    """Tests for PodcastUpdateRequest schema."""

    def test_empty_update(self):
        """Test empty update request."""
        update = PodcastUpdateRequest()
        assert update.title is None
        assert update.description is None
        assert update.episode_frequency is None

    def test_partial_update(self):
        """Test partial update."""
        update = PodcastUpdateRequest(
            title="New Podcast Title",
            episodeFrequency="weekly",
        )
        assert update.title == "New Podcast Title"
        assert update.episode_frequency == "weekly"
        assert update.description is None

    def test_title_max_length(self):
        """Test title maximum length validation."""
        with pytest.raises(ValidationError):
            PodcastUpdateRequest(title="A" * 201)

    def test_content_area_ids(self):
        """Test content area IDs."""
        update = PodcastUpdateRequest(contentAreaIds=[1, 2, 3])
        assert update.content_area_ids == [1, 2, 3]

    def test_publication_schedule(self):
        """Test publication schedule update."""
        update = PodcastUpdateRequest(
            publicationSchedule={"dayOfWeek": "tuesday", "timeOfDay": "10:00"}
        )
        assert update.publication_schedule["dayOfWeek"] == "tuesday"

    def test_snake_case_input(self):
        """Test snake_case input works."""
        update = PodcastUpdateRequest(
            episode_frequency="daily",
            content_area_ids=[1],
        )
        assert update.episode_frequency == "daily"


class TestCasterResponse:
    """Tests for CasterResponse schema."""

    def test_valid_caster(self):
        """Test valid caster response."""
        caster = CasterResponse(
            caster_id=1,
            caster_name="Alex",
            role="host",
            language_code="en",
        )
        assert caster.caster_id == 1
        assert caster.caster_name == "Alex"
        assert caster.role == "host"

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        caster = CasterResponse(
            caster_id=1,
            caster_name="Test",
            role="guest",
            language_code="en",
        )
        data = caster.model_dump(by_alias=True)
        assert "casterId" in data
        assert "casterName" in data
        assert "languageCode" in data


class TestContentAreaResponse:
    """Tests for ContentAreaResponse schema."""

    def test_valid_content_area(self):
        """Test valid content area response."""
        area = ContentAreaResponse(
            area_id=1,
            area_name="Technology",
            area_description="Tech news and updates",
        )
        assert area.area_id == 1
        assert area.area_name == "Technology"
        assert area.area_description == "Tech news and updates"

    def test_nullable_description(self):
        """Test nullable description."""
        area = ContentAreaResponse(
            area_id=1,
            area_name="Sports",
            area_description=None,
        )
        assert area.area_description is None

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        area = ContentAreaResponse(
            area_id=1,
            area_name="Test",
        )
        data = area.model_dump(by_alias=True)
        assert "areaId" in data
        assert "areaName" in data
        assert "areaDescription" in data


class TestPodcastStatsResponse:
    """Tests for PodcastStatsResponse schema."""

    def test_valid_stats(self):
        """Test valid podcast stats."""
        now = datetime.now()
        stats = PodcastStatsResponse(
            episode_count=10,
            last_episode_date=now,
            total_duration_minutes=150,
        )
        assert stats.episode_count == 10
        assert stats.last_episode_date == now
        assert stats.total_duration_minutes == 150

    def test_nullable_last_episode_date(self):
        """Test nullable last_episode_date."""
        stats = PodcastStatsResponse(
            episode_count=0,
            last_episode_date=None,
            total_duration_minutes=0,
        )
        assert stats.last_episode_date is None

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        stats = PodcastStatsResponse(
            episode_count=5,
            total_duration_minutes=100,
        )
        data = stats.model_dump(by_alias=True)
        assert "episodeCount" in data
        assert "lastEpisodeDate" in data
        assert "totalDurationMinutes" in data


class TestEnhancedPodcastDetailResponse:
    """Tests for EnhancedPodcastDetailResponse schema."""

    def test_valid_response(self):
        """Test valid enhanced podcast detail response."""
        caster = CasterResponse(
            caster_id=1,
            caster_name="Host",
            role="host",
            language_code="en",
        )
        area = ContentAreaResponse(
            area_id=1,
            area_name="Tech",
        )
        stats = PodcastStatsResponse(
            episode_count=10,
            total_duration_minutes=200,
        )
        response = EnhancedPodcastDetailResponse(
            podcast_id=1,
            title="Tech News Daily",
            description="A tech podcast",
            language_code="en",
            episode_frequency="daily",
            publication_schedule={"timeOfDay": "09:00"},
            casters=[caster],
            content_areas=[area],
            stats=stats,
        )
        assert response.podcast_id == 1
        assert response.title == "Tech News Daily"
        assert len(response.casters) == 1
        assert len(response.content_areas) == 1

    def test_nullable_fields(self):
        """Test nullable fields."""
        stats = PodcastStatsResponse(
            episode_count=0,
            total_duration_minutes=0,
        )
        response = EnhancedPodcastDetailResponse(
            podcast_id=1,
            title="Podcast",
            description=None,
            language_code="en",
            episode_frequency="manual",
            publication_schedule=None,
            casters=[],
            content_areas=[],
            stats=stats,
        )
        assert response.description is None
        assert response.publication_schedule is None

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        stats = PodcastStatsResponse(
            episode_count=0,
            total_duration_minutes=0,
        )
        response = EnhancedPodcastDetailResponse(
            podcast_id=1,
            title="Test",
            description=None,
            language_code="en",
            episode_frequency="daily",
            casters=[],
            content_areas=[],
            stats=stats,
        )
        data = response.model_dump(by_alias=True)
        assert "podcastId" in data
        assert "languageCode" in data
        assert "episodeFrequency" in data
        assert "contentAreas" in data


class TestSegmentResponse:
    """Tests for SegmentResponse schema."""

    def test_valid_segment(self):
        """Test valid segment response."""
        segment = SegmentResponse(
            segment_id=1,
            segment_order=1,
            segment_type="intro",
            script_text="Welcome to the show...",
            audio_file_path="/audio/intro.mp3",
            audio_duration_seconds=30,
        )
        assert segment.segment_id == 1
        assert segment.segment_order == 1
        assert segment.segment_type == "intro"
        assert segment.audio_duration_seconds == 30

    def test_nullable_audio_fields(self):
        """Test nullable audio fields."""
        segment = SegmentResponse(
            segment_id=1,
            segment_order=2,
            segment_type="news",
            script_text="Today's news...",
            audio_file_path=None,
            audio_duration_seconds=None,
        )
        assert segment.audio_file_path is None
        assert segment.audio_duration_seconds is None

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        segment = SegmentResponse(
            segment_id=1,
            segment_order=1,
            segment_type="intro",
            script_text="Hello",
        )
        data = segment.model_dump(by_alias=True)
        assert "segmentId" in data
        assert "segmentOrder" in data
        assert "segmentType" in data
        assert "scriptText" in data
        assert "audioFilePath" in data
        assert "audioDurationSeconds" in data


class TestEpisodeMetadataUpdateRequest:
    """Tests for EpisodeMetadataUpdateRequest schema."""

    def test_empty_update(self):
        """Test empty update request."""
        update = EpisodeMetadataUpdateRequest()
        assert update.title is None
        assert update.description is None

    def test_partial_update(self):
        """Test partial update."""
        update = EpisodeMetadataUpdateRequest(title="New Title")
        assert update.title == "New Title"
        assert update.description is None

    def test_full_update(self):
        """Test full update."""
        update = EpisodeMetadataUpdateRequest(
            title="Episode Title",
            description="Episode description text",
        )
        assert update.title == "Episode Title"
        assert update.description == "Episode description text"

    def test_title_max_length(self):
        """Test title maximum length validation."""
        with pytest.raises(ValidationError):
            EpisodeMetadataUpdateRequest(title="A" * 201)


class TestEpisodeShareResponse:
    """Tests for EpisodeShareResponse schema."""

    def test_valid_response(self):
        """Test valid share response."""
        response = EpisodeShareResponse(
            token="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            expires_hours=72,
        )
        assert response.token.startswith("eyJ")
        assert response.expires_hours == 72

    def test_serialization_aliases(self):
        """Test serialization uses correct aliases."""
        response = EpisodeShareResponse(
            token="test.token",
            expires_hours=24,
        )
        data = response.model_dump(by_alias=True)
        assert "expiresHours" in data
