#!/usr/bin/env python3
"""
Validation script for Topics API schema camelCase aliases.
Tests that models accept both snake_case and camelCase field names.
"""

import sys
sys.path.insert(0, '/home/user/podforger/backend')

from app.schemas.topic import TopicResponse, TopicListResponse
from datetime import datetime

def test_topic_response_camelcase():
    """Test TopicResponse accepts camelCase"""
    print("Testing TopicResponse with camelCase...")

    topic_data = {
        "topicId": 456,
        "podcastId": 123,
        "title": "AI in Healthcare",
        "description": "Recent breakthroughs in medical AI",
        "topicSource": "manual",
        "isUsed": False,
        "usedInEpisodeId": None,
        "status": "active",
        "relevanceScore": 100,
        "sourceArticleCount": 0,
        "createdDate": "2025-11-14T10:30:00Z",
    }

    topic = TopicResponse(**topic_data)

    # Verify internal field names are snake_case
    assert topic.topic_id == 456, "topic_id should be 456"
    assert topic.podcast_id == 123, "podcast_id should be 123"
    assert topic.topic_source == "manual", "topic_source should be 'manual'"
    assert topic.is_used == False, "is_used should be False"
    assert topic.used_in_episode_id is None, "used_in_episode_id should be None"
    assert topic.relevance_score == 100, "relevance_score should be 100"
    assert topic.source_article_count == 0, "source_article_count should be 0"

    print("✅ TopicResponse camelCase acceptance works")
    return topic


def test_topic_response_snakecase():
    """Test TopicResponse still accepts snake_case (backward compatibility)"""
    print("\nTesting TopicResponse with snake_case (backward compatibility)...")

    topic_data = {
        "topic_id": 789,
        "podcast_id": 456,
        "title": "Climate Science Updates",
        "description": "Latest climate research findings",
        "topic_source": "llm",
        "is_used": True,
        "used_in_episode_id": 100,
        "status": "used",
        "relevance_score": 95,
        "source_article_count": 5,
        "created_date": "2025-11-15T08:00:00Z",
    }

    topic = TopicResponse(**topic_data)

    assert topic.topic_id == 789, "topic_id should be 789"
    assert topic.topic_source == "llm", "topic_source should be 'llm'"
    assert topic.is_used == True, "is_used should be True"

    print("✅ TopicResponse snake_case backward compatibility works")
    return topic


def test_topic_response_serialization(topic):
    """Test camelCase serialization"""
    print("\nTesting camelCase serialization...")

    serialized = topic.model_dump(by_alias=True)

    # Verify camelCase in output
    assert "topicId" in serialized, "topicId should be in serialized output"
    assert "podcastId" in serialized, "podcastId should be in serialized output"
    assert "topicSource" in serialized, "topicSource should be in serialized output"
    assert "isUsed" in serialized, "isUsed should be in serialized output"
    assert "usedInEpisodeId" in serialized, "usedInEpisodeId should be in serialized output"
    assert "relevanceScore" in serialized, "relevanceScore should be in serialized output"
    assert "sourceArticleCount" in serialized, "sourceArticleCount should be in serialized output"
    assert "createdDate" in serialized, "createdDate should be in serialized output"

    # Verify snake_case is NOT in output
    assert "topic_id" not in serialized, "topic_id should NOT be in serialized output"
    assert "podcast_id" not in serialized, "podcast_id should NOT be in serialized output"
    assert "topic_source" not in serialized, "topic_source should NOT be in serialized output"
    assert "is_used" not in serialized, "is_used should NOT be in serialized output"

    print("✅ CamelCase serialization works")
    print(f"\nSample serialized output (first 3 fields):")
    print(f"  topicId: {serialized['topicId']}")
    print(f"  podcastId: {serialized['podcastId']}")
    print(f"  topicSource: {serialized['topicSource']}")


def test_topic_list_response():
    """Test TopicListResponse accepts camelCase"""
    print("\n\nTesting TopicListResponse...")

    list_data = {
        "topics": [],
        "total": 25,
        "page": 1,
        "pageSize": 20,
    }

    topic_list = TopicListResponse(**list_data)

    assert topic_list.page_size == 20, "page_size should be 20"

    print("✅ TopicListResponse camelCase acceptance works")

    # Test serialization
    serialized = topic_list.model_dump(by_alias=True)
    assert "pageSize" in serialized, "pageSize should be in serialized output"
    assert "page_size" not in serialized, "page_size should NOT be in serialized output"

    print("✅ TopicListResponse camelCase serialization works")


if __name__ == "__main__":
    print("=" * 70)
    print("TOPICS API SCHEMA VALIDATION - CamelCase Aliases")
    print("=" * 70)

    try:
        # Test camelCase acceptance
        topic = test_topic_response_camelcase()

        # Test backward compatibility
        test_topic_response_snakecase()

        # Test serialization
        test_topic_response_serialization(topic)

        # Test list response
        test_topic_list_response()

        print("\n" + "=" * 70)
        print("✅ ALL TESTS PASSED!")
        print("=" * 70)
        print("\nSummary:")
        print("  - TopicResponse accepts camelCase ✅")
        print("  - TopicResponse accepts snake_case (backward compatible) ✅")
        print("  - TopicResponse serializes to camelCase ✅")
        print("  - TopicListResponse accepts camelCase ✅")
        print("  - TopicListResponse serializes to camelCase ✅")
        print("\n✅ Contract enforcement: READY")

    except Exception as e:
        print("\n" + "=" * 70)
        print("❌ TEST FAILED!")
        print("=" * 70)
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
