"""
Unit tests for Podcast Wizard Pydantic schemas (DD-F004 Phase 2).

Tests camelCase conversion, segment mix validation, and all wizard schemas.
"""

import pytest
from pydantic import ValidationError

from app.schemas.podcast_wizard import (
    SegmentConfig,
    SegmentMix,
    PublicationSchedule,
    PodcastCreateRequest,
    PodcastUpdateRequest,
    PodcastResponse,
    PodcastPublishRequest,
    CasterReferenceResponse,
    ContentAreaResponse,
    CoverImageUploadResponse,
    validate_segment_mix,
)


class TestSegmentConfig:
    """Test SegmentConfig schema"""

    def test_segment_config_defaults(self):
        """Should apply default values for optional fields"""
        segment = SegmentConfig(included=True, estimatedMinutes=1)

        assert segment.included is True
        assert segment.estimatedMinutes == 1
        assert segment.targetMinutes is None

    def test_segment_config_with_target_minutes(self):
        """Should accept targetMinutes for content segments"""
        segment = SegmentConfig(included=True, targetMinutes=15)

        assert segment.targetMinutes == 15

    def test_segment_config_camelcase_alias(self):
        """Should accept camelCase field names"""
        data = {"included": True, "estimatedMinutes": 2, "targetMinutes": 10}
        segment = SegmentConfig(**data)

        assert segment.estimatedMinutes == 2
        assert segment.targetMinutes == 10

    def test_segment_config_serializes_to_camelcase(self):
        """Should serialize to camelCase"""
        segment = SegmentConfig(included=True, estimatedMinutes=1, targetMinutes=10)
        data = segment.model_dump(by_alias=True)

        assert "estimatedMinutes" in data
        assert "targetMinutes" in data
        assert "estimated_minutes" not in data

    def test_segment_config_accepts_float_target_minutes(self):
        """Should accept float values for targetMinutes (e.g., 0.5 for 30 seconds)"""
        segment = SegmentConfig(included=True, targetMinutes=0.5)

        assert segment.targetMinutes == 0.5
        assert segment.included is True

    def test_segment_config_accepts_float_estimated_minutes(self):
        """Should accept float values for estimatedMinutes"""
        segment = SegmentConfig(included=True, estimatedMinutes=0.5)

        assert segment.estimatedMinutes == 0.5
        assert segment.included is True

    def test_segment_config_accepts_both_float_values(self):
        """Should accept float values for both estimatedMinutes and targetMinutes"""
        segment = SegmentConfig(included=True, estimatedMinutes=0.5, targetMinutes=1.5)

        assert segment.estimatedMinutes == 0.5
        assert segment.targetMinutes == 1.5


class TestSegmentMix:
    """Test SegmentMix schema"""

    def test_segment_mix_full_configuration(self):
        """Should create segment mix with all segments"""
        segment_mix = SegmentMix(
            totalDurationMinutes=30,
            segments={
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 11},
                "intermission": {"included": True, "estimatedMinutes": 1},
                "topics": {"included": True, "targetMinutes": 13},
                "outro": {"included": True, "estimatedMinutes": 1},
            },
        )

        assert segment_mix.totalDurationMinutes == 30
        assert segment_mix.segments["intro"].included is True
        assert segment_mix.segments["news"].targetMinutes == 11

    def test_segment_mix_validates_intro_required(self):
        """Should reject when intro is not included"""
        with pytest.raises(ValidationError) as exc_info:
            SegmentMix(
                totalDurationMinutes=30,
                segments={
                    "intro": {"included": False, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 15},
                    "outro": {"included": True, "estimatedMinutes": 1},
                },
            )

        assert "Intro segment is required" in str(exc_info.value)

    def test_segment_mix_validates_outro_required(self):
        """Should reject when outro is not included"""
        with pytest.raises(ValidationError) as exc_info:
            SegmentMix(
                totalDurationMinutes=30,
                segments={
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 15},
                    "outro": {"included": False, "estimatedMinutes": 1},
                },
            )

        assert "Outro segment is required" in str(exc_info.value)

    def test_segment_mix_validates_at_least_one_content(self):
        """Should reject when neither news nor topics included"""
        with pytest.raises(ValidationError) as exc_info:
            SegmentMix(
                totalDurationMinutes=30,
                segments={
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": False, "targetMinutes": 0},
                    "topics": {"included": False, "targetMinutes": 0},
                    "outro": {"included": True, "estimatedMinutes": 1},
                },
            )

        assert "At least one of news or topics must be included" in str(exc_info.value)

    def test_segment_mix_validates_intermission_requires_both(self):
        """Should reject intermission when only one content type"""
        with pytest.raises(ValidationError) as exc_info:
            SegmentMix(
                totalDurationMinutes=30,
                segments={
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 15},
                    "intermission": {"included": True, "estimatedMinutes": 1},
                    "topics": {"included": False, "targetMinutes": 0},
                    "outro": {"included": True, "estimatedMinutes": 1},
                },
            )

        assert "Intermission requires both news and topics" in str(exc_info.value)

    def test_segment_mix_validates_duration_not_exceeded(self):
        """Should reject when content + overhead exceeds total duration"""
        with pytest.raises(ValidationError) as exc_info:
            SegmentMix(
                totalDurationMinutes=20,  # Only 20 minutes
                segments={
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 15},
                    "intermission": {"included": True, "estimatedMinutes": 1},
                    "topics": {"included": True, "targetMinutes": 15},  # 15 + 15 + overhead > 20
                    "outro": {"included": True, "estimatedMinutes": 1},
                },
            )

        assert "exceeds total duration" in str(exc_info.value)


class TestPublicationSchedule:
    """Test PublicationSchedule schema"""

    def test_publication_schedule_daily(self):
        """Should create daily schedule with just timeOfDay"""
        schedule = PublicationSchedule(timeOfDay="09:00")

        assert schedule.timeOfDay == "09:00"
        assert schedule.dayOfWeek is None
        assert schedule.days is None

    def test_publication_schedule_weekly(self):
        """Should create weekly schedule with dayOfWeek (ISO 8601)"""
        schedule = PublicationSchedule(timeOfDay="09:00", dayOfWeek=1)  # Monday

        assert schedule.dayOfWeek == 1
        assert schedule.days is None

    def test_publication_schedule_weekly_custom(self):
        """Should create weekly custom schedule with days array"""
        schedule = PublicationSchedule(timeOfDay="09:00", days=[1, 3, 5])  # Mon, Wed, Fri

        assert schedule.days == [1, 3, 5]
        assert schedule.dayOfWeek is None

    def test_publication_schedule_monthly(self):
        """Should create monthly schedule with dayOfMonth"""
        schedule = PublicationSchedule(timeOfDay="09:00", dayOfMonth=15)

        assert schedule.dayOfMonth == 15

    def test_publication_schedule_validates_iso_day_of_week(self):
        """Should validate dayOfWeek is 1-7 (ISO 8601)"""
        with pytest.raises(ValidationError):
            PublicationSchedule(timeOfDay="09:00", dayOfWeek=0)  # Invalid

        with pytest.raises(ValidationError):
            PublicationSchedule(timeOfDay="09:00", dayOfWeek=8)  # Invalid

    def test_publication_schedule_validates_day_of_month_range(self):
        """Should validate dayOfMonth is 1-31"""
        with pytest.raises(ValidationError):
            PublicationSchedule(timeOfDay="09:00", dayOfMonth=0)  # Invalid

        with pytest.raises(ValidationError):
            PublicationSchedule(timeOfDay="09:00", dayOfMonth=32)  # Invalid

    def test_publication_schedule_validates_time_format(self):
        """Should validate timeOfDay format HH:MM"""
        with pytest.raises(ValidationError):
            PublicationSchedule(timeOfDay="25:00")  # Invalid hour

        with pytest.raises(ValidationError):
            PublicationSchedule(timeOfDay="09:99")  # Invalid minute

    def test_publication_schedule_camelcase_serialization(self):
        """Should serialize to camelCase"""
        schedule = PublicationSchedule(timeOfDay="09:00", dayOfWeek=1)
        data = schedule.model_dump(by_alias=True)

        assert "timeOfDay" in data
        assert "dayOfWeek" in data
        assert "time_of_day" not in data


class TestPodcastCreateRequest:
    """Test PodcastCreateRequest schema"""

    def test_podcast_create_request_minimal(self):
        """Should create request with minimal required fields"""
        request = PodcastCreateRequest(
            title="Test Podcast",
            description="Test description",
            language="en",
            targetDurationMinutes=30,
            segmentMix=SegmentMix(
                totalDurationMinutes=30,
                segments={
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 15},
                    "outro": {"included": True, "estimatedMinutes": 1},
                },
            ),
            episodeFrequency="daily",
            publicationSchedule=PublicationSchedule(timeOfDay="09:00"),
            hostCasterId=1,
            guestCasterIds=[2, 3],
            contentAreaIds=[1, 2],
        )

        assert request.title == "Test Podcast"
        assert request.episodeFrequency == "daily"
        assert len(request.guestCasterIds) == 2

    def test_podcast_create_request_with_cover_image(self):
        """Should accept cover image data URL"""
        request = PodcastCreateRequest(
            title="Test Podcast",
            description="Test",
            language="en",
            coverImageData="data:image/jpeg;base64,/9j/4AAQSkZJRg...",
            targetDurationMinutes=30,
            segmentMix=SegmentMix(
                totalDurationMinutes=30,
                segments={
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 15},
                    "outro": {"included": True, "estimatedMinutes": 1},
                },
            ),
            episodeFrequency="manual",
            hostCasterId=1,
            guestCasterIds=[],
            contentAreaIds=[1],
        )

        assert request.coverImageData.startswith("data:image/")

    def test_podcast_create_request_validates_frequency(self):
        """Should validate episodeFrequency values"""
        # Test each frequency with appropriate publicationSchedule
        test_cases = [
            ("daily", PublicationSchedule(timeOfDay="09:00")),
            ("weekly", PublicationSchedule(timeOfDay="09:00", dayOfWeek=1)),
            ("weekly_custom", PublicationSchedule(timeOfDay="09:00", days=[1, 3, 5])),
            ("monthly", PublicationSchedule(timeOfDay="09:00", dayOfMonth=15)),
            ("manual", None),  # Manual doesn't require schedule
        ]

        for freq, schedule in test_cases:
            # Should not raise
            PodcastCreateRequest(
                title="Test",
                description="Test",
                language="en",
                targetDurationMinutes=30,
                segmentMix=SegmentMix(
                    totalDurationMinutes=30,
                    segments={
                        "intro": {"included": True, "estimatedMinutes": 1},
                        "news": {"included": True, "targetMinutes": 15},
                        "outro": {"included": True, "estimatedMinutes": 1},
                    },
                ),
                episodeFrequency=freq,
                publicationSchedule=schedule,
                hostCasterId=1,
                guestCasterIds=[],
                contentAreaIds=[1],
            )

        with pytest.raises(ValidationError):
            PodcastCreateRequest(
                title="Test",
                description="Test",
                language="en",
                targetDurationMinutes=30,
                segmentMix=SegmentMix(
                    totalDurationMinutes=30,
                    segments={
                        "intro": {"included": True, "estimatedMinutes": 1},
                        "news": {"included": True, "targetMinutes": 15},
                        "outro": {"included": True, "estimatedMinutes": 1},
                    },
                ),
                episodeFrequency="invalid",
                hostCasterId=1,
                guestCasterIds=[],
                contentAreaIds=[1],
            )

    def test_podcast_create_request_camelcase_fields(self):
        """Should use camelCase field names"""
        data = {
            "title": "Test",
            "description": "Test",
            "language": "en",
            "targetDurationMinutes": 30,
            "segmentMix": {
                "totalDurationMinutes": 30,
                "segments": {
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 15},
                    "outro": {"included": True, "estimatedMinutes": 1},
                },
            },
            "episodeFrequency": "daily",
            "publicationSchedule": {"timeOfDay": "09:00"},
            "hostCasterId": 1,
            "guestCasterIds": [2],
            "contentAreaIds": [1],
        }

        request = PodcastCreateRequest(**data)
        assert request.targetDurationMinutes == 30
        assert request.hostCasterId == 1


class TestPodcastResponse:
    """Test PodcastResponse schema"""

    def test_podcast_response_serializes_to_camelcase(self):
        """Should serialize all fields to camelCase"""
        from datetime import datetime

        response = PodcastResponse(
            podcastId=1,
            userId=1,
            title="Test Podcast",
            description="Test",
            language="en",
            coverImageUrl="/api/v1/podcasts/1/cover",
            status="active",
            isPublic=False,
            targetDurationMinutes=30,
            segmentMix={
                "totalDurationMinutes": 30,
                "segments": {
                    "intro": {"included": True, "estimatedMinutes": 1},
                    "news": {"included": True, "targetMinutes": 15},
                    "outro": {"included": True, "estimatedMinutes": 1},
                },
            },
            episodeFrequency="daily",
            publicationSchedule={"timeOfDay": "09:00"},
            hostCasterId=1,
            guestCasterIds=[2, 3],
            contentAreaIds=[1, 2],
            isActive=True,
            createdDate=datetime.now(),
            archivedAt=None,
        )

        data = response.model_dump(by_alias=True)

        # Verify camelCase
        assert "podcastId" in data
        assert "userId" in data
        assert "coverImageUrl" in data
        assert "isPublic" in data
        assert "targetDurationMinutes" in data
        assert "segmentMix" in data
        assert "episodeFrequency" in data
        assert "publicationSchedule" in data
        assert "hostCasterId" in data
        assert "guestCasterIds" in data
        assert "contentAreaIds" in data
        assert "isActive" in data
        assert "createdDate" in data
        assert "archivedAt" in data

        # Verify no snake_case
        assert "podcast_id" not in data
        assert "user_id" not in data
        assert "cover_image_url" not in data


class TestCasterReferenceResponse:
    """Test CasterReferenceResponse schema"""

    def test_caster_reference_response_full(self):
        """Should create caster reference response with all fields"""
        caster = CasterReferenceResponse(
            casterRefId=1,
            contentAreaSlug="technology",
            casterName="Alex Thompson",
            casterBio="Tech journalist",
            personalityTraits="Analytical, curious",
            expertiseAreas=["AI", "Software"],
            voiceFilename="alex_voice.wav",
            languageCode="en",
            isActive=True,
            hasAvatar=True,
            hasVoiceSample=True,
            avatarUrl="/api/v1/casters/references/1/avatar",
            voiceSampleUrl="/api/v1/casters/references/1/voice-sample",
        )

        assert caster.casterRefId == 1
        assert caster.hasAvatar is True
        assert "AI" in caster.expertiseAreas

    def test_caster_reference_response_camelcase(self):
        """Should serialize to camelCase"""
        caster = CasterReferenceResponse(
            casterRefId=1,
            contentAreaSlug="technology",
            casterName="Alex",
            casterBio="Bio",
            voiceFilename="voice.wav",
            languageCode="en",
            isActive=True,
            hasAvatar=False,
            hasVoiceSample=False,
        )

        data = caster.model_dump(by_alias=True)

        assert "casterRefId" in data
        assert "contentAreaSlug" in data
        assert "casterName" in data
        assert "voiceFilename" in data
        assert "languageCode" in data
        assert "caster_ref_id" not in data


class TestContentAreaResponse:
    """Test ContentAreaResponse schema"""

    def test_content_area_response(self):
        """Should create content area response"""
        area = ContentAreaResponse(
            contentAreaId=1,
            name="Technology",
            slug="technology",
            description="Tech news",
            iconName="cpu",
            displayOrder=1,
            isActive=True,
        )

        assert area.slug == "technology"
        assert area.is_active is True

    def test_content_area_response_camelcase(self):
        """Should serialize to camelCase"""
        area = ContentAreaResponse(
            contentAreaId=1,
            name="Technology",
            slug="technology",
            iconName="cpu",
            displayOrder=1,
            isActive=True,
        )

        data = area.model_dump(by_alias=True)

        assert "contentAreaId" in data
        assert "iconName" in data
        assert "displayOrder" in data
        assert "isActive" in data


class TestCoverImageUploadResponse:
    """Test CoverImageUploadResponse schema"""

    def test_cover_image_upload_response(self):
        """Should create cover image upload response"""
        response = CoverImageUploadResponse(
            url="data:image/jpeg;base64,/9j/4AAQSkZJRg...",
            contentType="image/jpeg",
            sizeBytes=245678,
        )

        assert response.url.startswith("data:image/")
        assert response.contentType == "image/jpeg"
        assert response.sizeBytes == 245678

    def test_cover_image_upload_response_camelcase(self):
        """Should serialize to camelCase"""
        response = CoverImageUploadResponse(
            url="data:image/jpeg;base64,test", contentType="image/jpeg", sizeBytes=1000
        )

        data = response.model_dump(by_alias=True)

        assert "contentType" in data
        assert "sizeBytes" in data
        assert "content_type" not in data


class TestValidateSegmentMix:
    """Test validate_segment_mix helper function"""

    def test_validate_segment_mix_valid(self):
        """Should validate correct segment mix"""
        segment_mix = SegmentMix(
            totalDurationMinutes=30,
            segments={
                "intro": {"included": True, "estimatedMinutes": 1},
                "news": {"included": True, "targetMinutes": 11},
                "intermission": {"included": True, "estimatedMinutes": 1},
                "topics": {"included": True, "targetMinutes": 13},
                "outro": {"included": True, "estimatedMinutes": 1},
            },
        )

        # Should not raise
        errors = validate_segment_mix(segment_mix, default_overhead=3)
        assert len(errors) == 0

    def test_validate_segment_mix_returns_errors(self):
        """Should raise validation errors during construction for invalid data"""
        # Test that invalid segment mix raises ValidationError
        with pytest.raises(ValidationError) as exc_info:
            SegmentMix(
                totalDurationMinutes=30,
                segments={
                    "intro": {"included": False, "estimatedMinutes": 1},
                    "news": {"included": False, "targetMinutes": 0},
                    "topics": {"included": False, "targetMinutes": 0},
                    "outro": {"included": True, "estimatedMinutes": 1},
                },
            )

        # Verify error messages contain expected validation failures
        error_str = str(exc_info.value).lower()
        assert "intro" in error_str or "news" in error_str or "topics" in error_str
