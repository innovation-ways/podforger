"""
Unit tests for Podcast Management schemas (DD-11).

Tests validation, serialization, and camelCase conversion for podcast schemas.
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.podcast import (
    PodcastCreate,
    PodcastUpdate,
    EpisodeStats,
    PodcastResponse,
    PodcastList,
    PodcastStats,
    UserPodcastCreate,
    UserPodcastResponse,
)


class TestPodcastCreate:
    """Tests for PodcastCreate schema."""

    def test_valid_creation_minimal(self):
        """Test creating podcast with minimal required fields."""
        podcast = PodcastCreate(title="Test Podcast")
        assert podcast.title == "Test Podcast"
        assert podcast.language_code == "en"  # default
        assert podcast.target_duration_minutes == 15  # default
        assert podcast.description is None
        assert podcast.topic_focus is None

    def test_valid_creation_all_fields(self):
        """Test creating podcast with all fields."""
        podcast = PodcastCreate(
            title="Tech News Daily",
            description="Daily technology news podcast",
            languageCode="en",
            targetDurationMinutes=20,
            topicFocus="Technology, startups, AI",
            eligibleHostCasters=[1, 2],
            eligibleGuestCasters=[3, 4],
        )
        assert podcast.title == "Tech News Daily"
        assert podcast.description == "Daily technology news podcast"
        assert podcast.language_code == "en"
        assert podcast.target_duration_minutes == 20
        assert podcast.topic_focus == "Technology, startups, AI"
        assert podcast.eligible_host_casters == [1, 2]
        assert podcast.eligible_guest_casters == [3, 4]

    def test_camelcase_alias_acceptance(self):
        """Test that camelCase field names are accepted."""
        data = {
            "title": "Test",
            "languageCode": "fr",
            "targetDurationMinutes": 30,
            "topicFocus": "Music",
            "eligibleHostCasters": [1],
            "eligibleGuestCasters": [2],
        }
        podcast = PodcastCreate(**data)
        assert podcast.language_code == "fr"
        assert podcast.target_duration_minutes == 30

    def test_title_validation_too_short(self):
        """Test that empty title is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            PodcastCreate(title="")
        assert len(exc_info.value.errors()) > 0

    def test_title_validation_too_long(self):
        """Test that title over 200 chars is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            PodcastCreate(title="x" * 201)
        assert len(exc_info.value.errors()) > 0

    def test_description_validation_too_long(self):
        """Test that description over 1000 chars is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            PodcastCreate(title="Test", description="x" * 1001)
        assert len(exc_info.value.errors()) > 0

    def test_language_code_pattern_valid(self):
        """Test valid ISO 639-1 language codes."""
        valid_codes = ["en", "fr", "de", "es", "ja"]
        for code in valid_codes:
            podcast = PodcastCreate(title="Test", languageCode=code)
            assert podcast.language_code == code

    def test_language_code_pattern_invalid(self):
        """Test invalid language codes are rejected."""
        invalid_codes = ["eng", "EN", "e", "123", "e-US"]
        for code in invalid_codes:
            with pytest.raises(ValidationError):
                PodcastCreate(title="Test", languageCode=code)

    def test_target_duration_validation_too_low(self):
        """Test that duration below 5 minutes is rejected."""
        with pytest.raises(ValidationError):
            PodcastCreate(title="Test", targetDurationMinutes=4)

    def test_target_duration_validation_too_high(self):
        """Test that duration above 120 minutes is rejected."""
        with pytest.raises(ValidationError):
            PodcastCreate(title="Test", targetDurationMinutes=121)

    def test_target_duration_boundary_values(self):
        """Test boundary values for duration."""
        # Minimum valid
        podcast_min = PodcastCreate(title="Test", targetDurationMinutes=5)
        assert podcast_min.target_duration_minutes == 5

        # Maximum valid
        podcast_max = PodcastCreate(title="Test", targetDurationMinutes=120)
        assert podcast_max.target_duration_minutes == 120

    def test_topic_focus_validation_too_long(self):
        """Test that topic focus over 500 chars is rejected."""
        with pytest.raises(ValidationError):
            PodcastCreate(title="Test", topicFocus="x" * 501)


class TestPodcastUpdate:
    """Tests for PodcastUpdate schema."""

    def test_empty_update(self):
        """Test that empty update is valid (all fields optional)."""
        update = PodcastUpdate()
        assert update.title is None
        assert update.description is None

    def test_partial_update(self):
        """Test updating only specific fields."""
        update = PodcastUpdate(title="New Title", targetDurationMinutes=25)
        assert update.title == "New Title"
        assert update.target_duration_minutes == 25
        assert update.description is None

    def test_camelcase_alias_acceptance(self):
        """Test that camelCase field names are accepted."""
        update = PodcastUpdate(
            languageCode="de",
            targetDurationMinutes=45,
            topicFocus="Updated focus",
            contentAreaIds=[1, 2, 3],
            isActive=False,
        )
        assert update.language_code == "de"
        assert update.target_duration_minutes == 45
        assert update.content_area_ids == [1, 2, 3]
        assert update.is_active is False

    def test_title_validation(self):
        """Test title validation on update."""
        with pytest.raises(ValidationError):
            PodcastUpdate(title="")  # Too short

        with pytest.raises(ValidationError):
            PodcastUpdate(title="x" * 201)  # Too long

    def test_language_code_pattern_validation(self):
        """Test language code pattern on update."""
        with pytest.raises(ValidationError):
            PodcastUpdate(languageCode="invalid")

    def test_duration_validation(self):
        """Test duration validation on update."""
        with pytest.raises(ValidationError):
            PodcastUpdate(targetDurationMinutes=2)  # Too low

        with pytest.raises(ValidationError):
            PodcastUpdate(targetDurationMinutes=150)  # Too high

    def test_segment_mix_valid(self):
        """Test that valid segment_mix is accepted (F058)."""
        segment_mix = {
            "totalDurationMinutes": 30,
            "segments": {
                "intro": {"included": True, "targetMinutes": 2, "estimatedMinutes": 2},
                "news": {"included": False, "targetMinutes": 0, "estimatedMinutes": 0},
                "topics": {"included": True, "targetMinutes": 15, "estimatedMinutes": 15},
                "outro": {"included": True, "targetMinutes": 1, "estimatedMinutes": 1},
            },
        }
        update = PodcastUpdate(segmentMix=segment_mix)
        assert update.segment_mix == segment_mix

    def test_segment_mix_camelcase_alias(self):
        """Test that segmentMix camelCase alias works (F058)."""
        segment_mix = {
            "totalDurationMinutes": 20,
            "segments": {
                "intro": {"included": True, "targetMinutes": 2},
                "news": {"included": True, "targetMinutes": 5},
                "topics": {"included": True, "targetMinutes": 10},
                "outro": {"included": True, "targetMinutes": 1},
            },
        }
        # Test using camelCase alias
        update = PodcastUpdate(segmentMix=segment_mix)
        assert update.segment_mix is not None
        assert update.segment_mix["totalDurationMinutes"] == 20

    def test_segment_mix_disabled_segments(self):
        """Test segment_mix with disabled segments (F058)."""
        segment_mix = {
            "totalDurationMinutes": 15,
            "segments": {
                "intro": {"included": True, "targetMinutes": 2},
                "news": {"included": False, "targetMinutes": 0},  # Disabled
                "topics": {"included": True, "targetMinutes": 10},
                "outro": {"included": False, "targetMinutes": 0},  # Disabled
            },
        }
        update = PodcastUpdate(segmentMix=segment_mix)
        assert update.segment_mix["segments"]["news"]["included"] is False
        assert update.segment_mix["segments"]["outro"]["included"] is False

    def test_episode_frequency_valid(self):
        """Test that episode_frequency is accepted (F058)."""
        update = PodcastUpdate(episodeFrequency="weekly")
        assert update.episode_frequency == "weekly"

        update = PodcastUpdate(episodeFrequency="manual")
        assert update.episode_frequency == "manual"

    def test_publication_schedule_valid(self):
        """Test that publication_schedule is accepted (F058)."""
        schedule = {"dayOfWeek": 1, "timeOfDay": "09:00"}
        update = PodcastUpdate(publicationSchedule=schedule)
        assert update.publication_schedule == schedule

    def test_host_caster_id_valid(self):
        """Test that host_caster_id is accepted (F058)."""
        update = PodcastUpdate(hostCasterId=16)
        assert update.host_caster_id == 16

    def test_guest_caster_ids_valid(self):
        """Test that guest_caster_ids is accepted (F058)."""
        update = PodcastUpdate(guestCasterIds=[17, 18, 19])
        assert update.guest_caster_ids == [17, 18, 19]

    def test_full_f058_update(self):
        """Test a complete F058 podcast update with all new fields."""
        segment_mix = {
            "totalDurationMinutes": 25,
            "segments": {
                "intro": {"included": True, "targetMinutes": 2, "estimatedMinutes": 2},
                "news": {"included": True, "targetMinutes": 5, "estimatedMinutes": 5},
                "topics": {"included": True, "targetMinutes": 15, "estimatedMinutes": 15},
                "outro": {"included": True, "targetMinutes": 1, "estimatedMinutes": 1},
            },
        }
        update = PodcastUpdate(
            title="Updated Podcast",
            segmentMix=segment_mix,
            episodeFrequency="weekly",
            publicationSchedule={"dayOfWeek": 2, "timeOfDay": "10:00"},
            hostCasterId=16,
            guestCasterIds=[17, 18],
            targetDurationMinutes=25,
        )
        assert update.title == "Updated Podcast"
        assert update.segment_mix is not None
        assert update.episode_frequency == "weekly"
        assert update.publication_schedule["dayOfWeek"] == 2
        assert update.host_caster_id == 16
        assert update.guest_caster_ids == [17, 18]
        assert update.target_duration_minutes == 25


class TestEpisodeStats:
    """Tests for EpisodeStats schema."""

    def test_default_values(self):
        """Test default values are applied."""
        stats = EpisodeStats()
        assert stats.total == 0
        assert stats.published == 0
        assert stats.draft == 0
        assert stats.generating == 0
        assert stats.last_generated_date is None

    def test_with_values(self):
        """Test with actual values."""
        stats = EpisodeStats(
            total=10,
            published=7,
            draft=2,
            generating=1,
            last_generated_date="2025-11-15",
        )
        assert stats.total == 10
        assert stats.published == 7
        assert stats.draft == 2
        assert stats.generating == 1
        assert stats.last_generated_date == "2025-11-15"

    def test_serialization_alias(self):
        """Test that last_generated_date serializes to camelCase."""
        stats = EpisodeStats(last_generated_date="2025-11-15")
        data = stats.model_dump(by_alias=True)
        assert "lastGeneratedDate" in data


class TestPodcastResponse:
    """Tests for PodcastResponse schema."""

    def test_valid_response(self):
        """Test creating a valid response."""
        response = PodcastResponse(
            podcast_id=1,
            title="Test Podcast",
            description="A test podcast",
            language_code="en",
            target_duration_minutes=20,
            topic_focus="Tech",
            eligible_host_casters=[1],
            eligible_guest_casters=[2],
            content_areas=[],
            content_area_ids=[],
            is_active=True,
            created_date=datetime(2025, 10, 25, 10, 0, 0),
        )
        assert response.podcast_id == 1
        assert response.title == "Test Podcast"
        assert response.is_active is True

    def test_serialization_to_camelcase(self):
        """Test that response serializes to camelCase."""
        response = PodcastResponse(
            podcast_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=15,
            is_active=True,
            created_date=datetime.now(),
        )
        data = response.model_dump(by_alias=True)

        assert "podcastId" in data
        assert "languageCode" in data
        assert "targetDurationMinutes" in data
        assert "isActive" in data
        assert "createdDate" in data
        # Verify snake_case not in output
        assert "podcast_id" not in data
        assert "language_code" not in data

    def test_with_episode_stats(self):
        """Test response with episode stats included."""
        stats = EpisodeStats(total=5, published=3)
        response = PodcastResponse(
            podcast_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=15,
            is_active=True,
            created_date=datetime.now(),
            episode_stats=stats,
        )
        assert response.episode_stats is not None
        assert response.episode_stats.total == 5

    def test_optional_fields_default_to_none_or_empty(self):
        """Test optional fields have correct defaults."""
        response = PodcastResponse(
            podcast_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=15,
            is_active=True,
            created_date=datetime.now(),
        )
        assert response.description is None
        assert response.topic_focus is None
        assert response.eligible_host_casters is None
        assert response.eligible_guest_casters is None
        assert response.content_areas == []
        assert response.content_area_ids == []
        assert response.episode_stats is None


class TestPodcastList:
    """Tests for PodcastList schema."""

    def test_valid_list(self):
        """Test creating a valid podcast list."""
        podcast = PodcastResponse(
            podcast_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=15,
            is_active=True,
            created_date=datetime.now(),
        )
        podcast_list = PodcastList(
            items=[podcast],
            total_count=1,
            page=1,
            page_size=20,
        )
        assert len(podcast_list.items) == 1
        assert podcast_list.total_count == 1

    def test_empty_list(self):
        """Test creating an empty podcast list."""
        podcast_list = PodcastList(
            items=[],
            total_count=0,
            page=1,
            page_size=20,
        )
        assert len(podcast_list.items) == 0
        assert podcast_list.total_count == 0

    def test_serialization_to_camelcase(self):
        """Test that list serializes to camelCase."""
        podcast_list = PodcastList(
            items=[],
            total_count=0,
            page=1,
            page_size=20,
        )
        data = podcast_list.model_dump(by_alias=True)
        assert "totalCount" in data
        assert "pageSize" in data


class TestPodcastStats:
    """Tests for PodcastStats schema."""

    def test_valid_stats(self):
        """Test creating valid podcast stats."""
        stats = PodcastStats(
            episode_count=15,
            last_episode_date=datetime(2025, 10, 24, 14, 0, 0),
            total_duration_minutes=450,
        )
        assert stats.episode_count == 15
        assert stats.total_duration_minutes == 450

    def test_null_last_episode_date(self):
        """Test stats with no episodes."""
        stats = PodcastStats(
            episode_count=0,
            last_episode_date=None,
            total_duration_minutes=0,
        )
        assert stats.last_episode_date is None
        assert stats.episode_count == 0

    def test_serialization_to_camelcase(self):
        """Test that stats serialize to camelCase."""
        stats = PodcastStats(
            episode_count=10,
            total_duration_minutes=200,
        )
        data = stats.model_dump(by_alias=True)
        assert "episodeCount" in data
        assert "lastEpisodeDate" in data
        assert "totalDurationMinutes" in data


class TestUserPodcastCreate:
    """Tests for UserPodcastCreate schema."""

    def test_valid_creation(self):
        """Test creating valid user-podcast relationship."""
        user_podcast = UserPodcastCreate(userId=2, role="editor")
        assert user_podcast.user_id == 2
        assert user_podcast.role == "editor"

    def test_camelcase_alias(self):
        """Test camelCase alias for userId."""
        data = {"userId": 5, "role": "viewer"}
        user_podcast = UserPodcastCreate(**data)
        assert user_podcast.user_id == 5

    def test_valid_roles(self):
        """Test all valid role values."""
        valid_roles = ["owner", "editor", "viewer"]
        for role in valid_roles:
            user_podcast = UserPodcastCreate(userId=1, role=role)
            assert user_podcast.role == role

    def test_invalid_role(self):
        """Test that invalid role is rejected."""
        with pytest.raises(ValidationError):
            UserPodcastCreate(userId=1, role="admin")

        with pytest.raises(ValidationError):
            UserPodcastCreate(userId=1, role="invalid")

    def test_role_pattern_validation(self):
        """Test role pattern regex."""
        # Should fail pattern validation
        with pytest.raises(ValidationError):
            UserPodcastCreate(userId=1, role="Owner")  # Case sensitive

    def test_user_id_must_be_positive(self):
        """Test that user_id must be positive."""
        with pytest.raises(ValidationError):
            UserPodcastCreate(userId=0, role="editor")

        with pytest.raises(ValidationError):
            UserPodcastCreate(userId=-1, role="editor")


class TestUserPodcastResponse:
    """Tests for UserPodcastResponse schema."""

    def test_valid_response(self):
        """Test creating valid response."""
        response = UserPodcastResponse(
            id=1,
            user_id=2,
            podcast_id=3,
            role="editor",
            created_date=datetime(2025, 10, 25, 10, 0, 0),
        )
        assert response.id == 1
        assert response.user_id == 2
        assert response.podcast_id == 3
        assert response.role == "editor"

    def test_serialization_to_camelcase(self):
        """Test that response serializes to camelCase."""
        response = UserPodcastResponse(
            id=1,
            user_id=2,
            podcast_id=3,
            role="viewer",
            created_date=datetime.now(),
        )
        data = response.model_dump(by_alias=True)

        assert "userId" in data
        assert "podcastId" in data
        assert "createdDate" in data
        assert "user_id" not in data
        assert "podcast_id" not in data
