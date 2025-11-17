#!/usr/bin/env python3
"""
Test script to verify F058 schema camelCase aliases work correctly.
This can be run in the Docker environment with dependencies installed.
"""

def test_request_schemas():
    """Test that request schemas accept both camelCase and snake_case"""
    from backend.app.schemas.f058 import (
        CoverImageUploadRequest,
        PodcastScheduleUpdate,
        PodcastUpdateRequest,
    )

    print("Testing Request Schemas...")

    # Test CoverImageUploadRequest - camelCase
    crop_request = CoverImageUploadRequest(
        cropX=100,
        cropY=100,
        cropWidth=800,
        cropHeight=800
    )
    assert crop_request.crop_x == 100
    assert crop_request.crop_y == 100
    print("✅ CoverImageUploadRequest accepts camelCase")

    # Test backward compatibility - snake_case still works
    crop_request2 = CoverImageUploadRequest(
        crop_x=200,
        crop_y=200,
        crop_width=600,
        crop_height=600
    )
    assert crop_request2.crop_x == 200
    print("✅ CoverImageUploadRequest accepts snake_case (backward compatibility)")

    # Test PodcastScheduleUpdate - camelCase
    schedule = PodcastScheduleUpdate(
        dayOfWeek="monday",
        timeOfDay="09:00"
    )
    assert schedule.day_of_week == "monday"
    assert schedule.time_of_day == "09:00"
    print("✅ PodcastScheduleUpdate accepts camelCase")

    # Test PodcastUpdateRequest - camelCase
    podcast_update = PodcastUpdateRequest(
        title="Updated Title",
        episodeFrequency="weekly",
        publicationSchedule={"dayOfWeek": "monday", "timeOfDay": "09:00"},
        contentAreaIds=[1, 2, 3]
    )
    assert podcast_update.episode_frequency == "weekly"
    assert podcast_update.content_area_ids == [1, 2, 3]
    print("✅ PodcastUpdateRequest accepts camelCase")

    print("\n✅ All request schema tests passed!")


def test_response_schemas():
    """Test that response schemas serialize to camelCase"""
    from backend.app.schemas.f058 import (
        CasterResponse,
        ContentAreaResponse,
        PodcastStatsResponse,
        EpisodeShareResponse,
        SegmentResponse,
    )
    from datetime import datetime

    print("\nTesting Response Schemas...")

    # Test CasterResponse serialization
    caster = CasterResponse(
        caster_id=1,
        caster_name="Alex",
        role="host",
        language_code="en"
    )
    serialized = caster.model_dump(by_alias=True)
    assert "casterId" in serialized
    assert "casterName" in serialized
    assert "languageCode" in serialized
    assert "caster_id" not in serialized
    print("✅ CasterResponse serializes to camelCase")

    # Test ContentAreaResponse serialization
    content_area = ContentAreaResponse(
        area_id=1,
        area_name="Technology",
        area_description="Tech news"
    )
    serialized = content_area.model_dump(by_alias=True)
    assert "areaId" in serialized
    assert "areaName" in serialized
    assert "areaDescription" in serialized
    print("✅ ContentAreaResponse serializes to camelCase")

    # Test PodcastStatsResponse serialization
    stats = PodcastStatsResponse(
        episode_count=10,
        last_episode_date=datetime(2025, 11, 12),
        total_duration_minutes=150
    )
    serialized = stats.model_dump(by_alias=True)
    assert "episodeCount" in serialized
    assert "lastEpisodeDate" in serialized
    assert "totalDurationMinutes" in serialized
    print("✅ PodcastStatsResponse serializes to camelCase")

    # Test SegmentResponse serialization
    segment = SegmentResponse(
        segment_id=1,
        segment_order=1,
        segment_type="intro",
        script_text="Welcome...",
        audio_file_path="/audio/intro.mp3",
        audio_duration_seconds=30
    )
    serialized = segment.model_dump(by_alias=True)
    assert "segmentId" in serialized
    assert "segmentOrder" in serialized
    assert "segmentType" in serialized
    assert "scriptText" in serialized
    assert "audioFilePath" in serialized
    assert "audioDurationSeconds" in serialized
    print("✅ SegmentResponse serializes to camelCase")

    # Test EpisodeShareResponse serialization
    share_response = EpisodeShareResponse(
        token="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        expires_hours=72
    )
    serialized = share_response.model_dump(by_alias=True)
    assert "expiresHours" in serialized
    assert "expires_hours" not in serialized
    print("✅ EpisodeShareResponse serializes to camelCase")

    print("\n✅ All response schema tests passed!")


if __name__ == "__main__":
    try:
        test_request_schemas()
        test_response_schemas()
        print("\n" + "="*60)
        print("🎉 ALL TESTS PASSED!")
        print("="*60)
        print("\nSummary:")
        print("- ✅ Request schemas accept camelCase (from frontend)")
        print("- ✅ Request schemas accept snake_case (backward compatibility)")
        print("- ✅ Response schemas serialize to camelCase (to frontend)")
        print("- ✅ Internal code uses snake_case (database compatibility)")
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
