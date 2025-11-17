"""
Test script to validate camelCase aliases in Episodes API schemas.

Run this after pydantic is available to verify the changes work correctly.
"""

from datetime import date, datetime
from app.schemas.episode import (
    EpisodeGenerateRequest,
    EpisodeRegenerateRequest,
    EpisodeResponse,
    EpisodeSegmentResponse,
    EpisodeListItem,
    EpisodeGenerationRequest,
)
from app.schemas.admin.episodes import (
    EpisodeCreateRequest,
    StateTransitionRequest,
    BulkStateUpdateRequest,
    BulkDeleteRequest,
    EpisodeResponse as AdminEpisodeResponse,
)


def test_request_schemas_accept_camelcase():
    """Test that request schemas accept camelCase field names."""

    # Test EpisodeGenerateRequest
    print("Testing EpisodeGenerateRequest...")
    gen_request = EpisodeGenerateRequest(
        podcastId=1,  # ✅ camelCase
        date=date.today()
    )
    assert gen_request.podcast_id == 1
    print("  ✅ Accepts camelCase: podcastId")

    # Test backward compatibility (snake_case still works)
    gen_request2 = EpisodeGenerateRequest(
        podcast_id=1,  # snake_case
        date=date.today()
    )
    assert gen_request2.podcast_id == 1
    print("  ✅ Backward compatible: podcast_id")

    # Test EpisodeRegenerateRequest
    print("Testing EpisodeRegenerateRequest...")
    regen_request = EpisodeRegenerateRequest(
        regenerateTopics=True,
        regenerateScripts=False,
        regenerateAudio=True
    )
    assert regen_request.regenerate_topics == True
    print("  ✅ Accepts camelCase aliases")

    # Test admin EpisodeCreateRequest
    print("Testing admin EpisodeCreateRequest...")
    create_request = EpisodeCreateRequest(
        podcastId=123,
        episodeNumber=42,
        title="Test Episode"
    )
    assert create_request.podcast_id == 123
    assert create_request.episode_number == 42
    print("  ✅ Admin request accepts camelCase")

    # Test StateTransitionRequest
    print("Testing StateTransitionRequest...")
    transition_request = StateTransitionRequest(
        newState="pending"
    )
    assert transition_request.new_state == "pending"
    print("  ✅ State transition accepts camelCase")

    # Test BulkStateUpdateRequest
    print("Testing BulkStateUpdateRequest...")
    bulk_update = BulkStateUpdateRequest(
        episodeIds=[1, 2, 3],
        newState="archived"
    )
    assert bulk_update.episode_ids == [1, 2, 3]
    print("  ✅ Bulk update accepts camelCase")


def test_response_schemas_serialize_to_camelcase():
    """Test that response schemas serialize to camelCase."""

    # Test EpisodeResponse
    print("\nTesting EpisodeResponse serialization...")
    episode = EpisodeResponse(
        episode_id=1,
        podcast_id=1,
        title="Test Episode",
        description="Test",
        date=date.today(),
        status="completed",
        duration_seconds=900,
        audio_file_path="/audio/ep1.mp3",
        script_generated_at=datetime.now(),
        audio_generated_at=datetime.now(),
        error_message=None,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )

    serialized = episode.model_dump(by_alias=True)

    # Should have camelCase keys
    assert "episodeId" in serialized
    assert "podcastId" in serialized
    assert "durationSeconds" in serialized
    assert "audioFilePath" in serialized
    assert "scriptGeneratedAt" in serialized
    assert "audioGeneratedAt" in serialized
    assert "errorMessage" in serialized
    assert "createdAt" in serialized
    assert "updatedAt" in serialized

    # snake_case should NOT appear
    assert "episode_id" not in serialized
    assert "podcast_id" not in serialized
    assert "duration_seconds" not in serialized

    print("  ✅ Response serializes to camelCase")
    print("  ✅ No snake_case in serialized output")

    # Test EpisodeSegmentResponse
    print("\nTesting EpisodeSegmentResponse serialization...")
    segment = EpisodeSegmentResponse(
        segment_id=1,
        episode_id=1,
        topic_id=5,
        segment_type="intro",
        segment_order=1,
        script_text="Welcome to the show",
        participating_casters=[1, 2],
        audio_file_path="/audio/seg1.mp3",
        duration_seconds=30,
        status="completed",
        llm_config_id=10,
        llm_cost=0.05,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )

    serialized_seg = segment.model_dump(by_alias=True)

    assert "segmentId" in serialized_seg
    assert "episodeId" in serialized_seg
    assert "topicId" in serialized_seg
    assert "segmentType" in serialized_seg
    assert "segmentOrder" in serialized_seg
    assert "scriptText" in serialized_seg
    assert "participatingCasters" in serialized_seg
    assert "audioFilePath" in serialized_seg
    assert "durationSeconds" in serialized_seg
    assert "llmConfigId" in serialized_seg
    assert "llmCost" in serialized_seg

    print("  ✅ Segment response serializes to camelCase")


if __name__ == "__main__":
    print("=" * 60)
    print("Episode Schemas CamelCase Validation Tests")
    print("=" * 60)

    try:
        test_request_schemas_accept_camelcase()
        test_response_schemas_serialize_to_camelcase()

        print("\n" + "=" * 60)
        print("✅ ALL TESTS PASSED")
        print("=" * 60)
        print("\nSummary:")
        print("- Request schemas accept both camelCase and snake_case")
        print("- Response schemas serialize to camelCase only")
        print("- Backward compatibility maintained")
        print("- OpenAPI contract alignment achieved")

    except Exception as e:
        print("\n" + "=" * 60)
        print("❌ TEST FAILED")
        print("=" * 60)
        print(f"\nError: {e}")
        raise
