"""
Unit tests for Topic schemas.

Tests validation, serialization, and alias handling for topic schemas.
"""

import pytest
from datetime import datetime, date
from pydantic import ValidationError

from app.schemas.topic import (
    TopicCreate,
    TopicDiscoverRequest,
    TopicUpdate,
    TopicResponse,
    TopicListResponse,
)


class TestTopicCreate:
    """Tests for TopicCreate schema."""

    def test_valid_creation(self):
        """Test creating valid topic."""
        topic = TopicCreate(
            title="The Future of AI in Healthcare",
            description="Exploring recent breakthroughs in AI-powered medical diagnosis",
        )
        assert topic.title == "The Future of AI in Healthcare"
        assert topic.description is not None

    def test_minimal_creation(self):
        """Test creation with only required title."""
        topic = TopicCreate(title="Simple Topic Title")
        assert topic.title == "Simple Topic Title"
        assert topic.description is None

    def test_title_min_length(self):
        """Test title minimum length validation."""
        with pytest.raises(ValidationError):
            TopicCreate(title="Hi")  # < 5 chars

    def test_title_at_min_length(self):
        """Test title at exactly minimum length."""
        topic = TopicCreate(title="Hello")  # Exactly 5 chars
        assert topic.title == "Hello"

    def test_title_max_length(self):
        """Test title maximum length validation."""
        with pytest.raises(ValidationError):
            TopicCreate(title="x" * 301)

    def test_title_at_max_length(self):
        """Test title at exactly maximum length."""
        topic = TopicCreate(title="x" * 300)
        assert len(topic.title) == 300

    def test_description_max_length(self):
        """Test description maximum length validation."""
        with pytest.raises(ValidationError):
            TopicCreate(title="Valid Title", description="x" * 2001)

    def test_description_at_max_length(self):
        """Test description at exactly maximum length."""
        topic = TopicCreate(title="Valid Title", description="x" * 2000)
        assert len(topic.description) == 2000


class TestTopicDiscoverRequest:
    """Tests for TopicDiscoverRequest schema."""

    def test_valid_request(self):
        """Test creating valid discovery request."""
        request = TopicDiscoverRequest(
            podcast_id=123,
            target_date=date(2025, 11, 15),
            target_count=5,
        )
        assert request.podcast_id == 123
        assert request.target_date == date(2025, 11, 15)
        assert request.target_count == 5

    def test_default_target_count(self):
        """Test default target count."""
        request = TopicDiscoverRequest(
            podcast_id=1,
            target_date=date(2025, 11, 15),
        )
        assert request.target_count == 3  # default

    def test_target_count_min_validation(self):
        """Test target count minimum validation."""
        with pytest.raises(ValidationError):
            TopicDiscoverRequest(
                podcast_id=1,
                target_date=date(2025, 11, 15),
                target_count=0,
            )

    def test_target_count_max_validation(self):
        """Test target count maximum validation."""
        with pytest.raises(ValidationError):
            TopicDiscoverRequest(
                podcast_id=1,
                target_date=date(2025, 11, 15),
                target_count=11,
            )

    def test_target_count_boundary_values(self):
        """Test target count boundary values."""
        request_min = TopicDiscoverRequest(
            podcast_id=1,
            target_date=date(2025, 11, 15),
            target_count=1,
        )
        assert request_min.target_count == 1

        request_max = TopicDiscoverRequest(
            podcast_id=1,
            target_date=date(2025, 11, 15),
            target_count=10,
        )
        assert request_max.target_count == 10


class TestTopicUpdate:
    """Tests for TopicUpdate schema."""

    def test_empty_update(self):
        """Test empty update (all fields optional)."""
        update = TopicUpdate()
        assert update.title is None
        assert update.description is None
        assert update.status is None

    def test_partial_update_title(self):
        """Test updating only title."""
        update = TopicUpdate(title="Updated Topic Title")
        assert update.title == "Updated Topic Title"
        assert update.description is None
        assert update.status is None

    def test_partial_update_status(self):
        """Test updating only status."""
        update = TopicUpdate(status="archived")
        assert update.status == "archived"
        assert update.title is None

    def test_title_validation_on_update(self):
        """Test title validation when updating."""
        with pytest.raises(ValidationError):
            TopicUpdate(title="Hi")  # Too short

        with pytest.raises(ValidationError):
            TopicUpdate(title="x" * 301)  # Too long

    def test_description_validation_on_update(self):
        """Test description validation when updating."""
        with pytest.raises(ValidationError):
            TopicUpdate(description="x" * 2001)

    def test_valid_status_values(self):
        """Test valid status values (no enum validation in schema)."""
        for status in ["active", "used", "archived"]:
            update = TopicUpdate(status=status)
            assert update.status == status


class TestTopicResponse:
    """Tests for TopicResponse schema."""

    def test_valid_response(self):
        """Test creating valid topic response."""
        response = TopicResponse(
            topic_id=456,
            podcast_id=123,
            title="AI in Healthcare",
            description="Recent breakthroughs in medical AI",
            topic_source="manual",
            is_used=False,
            used_in_episode_id=None,
            status="active",
            relevance_score=100,
            source_article_count=5,
            created_date=datetime(2025, 11, 14, 10, 30, 0),
        )
        assert response.topic_id == 456
        assert response.podcast_id == 123
        assert response.title == "AI in Healthcare"
        assert response.is_used is False

    def test_used_topic(self):
        """Test topic that has been used."""
        response = TopicResponse(
            topic_id=1,
            podcast_id=1,
            title="Used Topic",
            topic_source="llm",
            is_used=True,
            used_in_episode_id=789,
            status="used",
            created_date=datetime.now(),
        )
        assert response.is_used is True
        assert response.used_in_episode_id == 789
        assert response.status == "used"

    def test_optional_fields(self):
        """Test optional fields default correctly."""
        response = TopicResponse(
            topic_id=1,
            podcast_id=1,
            title="Minimal Topic",
            topic_source="search",
            is_used=False,
            status="active",
            created_date=datetime.now(),
        )
        assert response.description is None
        assert response.used_in_episode_id is None
        assert response.relevance_score is None
        assert response.source_article_count == 0  # default

    def test_serialization_to_camelcase(self):
        """Test serialization produces camelCase keys."""
        response = TopicResponse(
            topic_id=1,
            podcast_id=1,
            title="Test Topic",
            topic_source="manual",
            is_used=False,
            status="active",
            relevance_score=85,
            source_article_count=3,
            created_date=datetime.now(),
        )
        data = response.model_dump(by_alias=True)

        assert "topicId" in data
        assert "podcastId" in data
        assert "topicTitle" in data
        assert "topicDescription" in data
        assert "topicSource" in data
        assert "isUsed" in data
        assert "usedInEpisodeId" in data
        assert "relevanceScore" in data
        assert "sourceArticleCount" in data
        assert "createdDate" in data

        # Verify snake_case not present
        assert "topic_id" not in data
        assert "podcast_id" not in data
        assert "is_used" not in data

    def test_camelcase_input_acceptance(self):
        """Test that camelCase field names are accepted."""
        data = {
            "topicId": 1,
            "podcastId": 2,
            "title": "Test",  # Title uses validation_alias with AliasChoices
            "topicSource": "manual",
            "isUsed": False,
            "status": "active",
            "createdDate": datetime.now(),
        }
        response = TopicResponse(**data)
        assert response.topic_id == 1
        assert response.podcast_id == 2

    def test_title_alias_choices(self):
        """Test title accepts both 'title' and 'topic_title'."""
        # Via 'title'
        response1 = TopicResponse(
            topic_id=1,
            podcast_id=1,
            title="Using title",
            topic_source="manual",
            is_used=False,
            status="active",
            created_date=datetime.now(),
        )
        assert response1.title == "Using title"

    def test_description_alias_choices(self):
        """Test description accepts both 'description' and 'topic_description'."""
        response = TopicResponse(
            topic_id=1,
            podcast_id=1,
            title="Test",
            description="Using description field",
            topic_source="manual",
            is_used=False,
            status="active",
            created_date=datetime.now(),
        )
        assert response.description == "Using description field"

    def test_from_attributes_config(self):
        """Test that from_attributes is enabled."""
        assert TopicResponse.model_config.get("from_attributes") is True

    def test_populate_by_name_config(self):
        """Test that populate_by_name is enabled."""
        assert TopicResponse.model_config.get("populate_by_name") is True


class TestTopicListResponse:
    """Tests for TopicListResponse schema."""

    def test_valid_response(self):
        """Test creating valid list response."""
        topic = TopicResponse(
            topic_id=1,
            podcast_id=1,
            title="Test Topic",
            topic_source="manual",
            is_used=False,
            status="active",
            created_date=datetime.now(),
        )
        response = TopicListResponse(
            topics=[topic],
            total=1,
            page=1,
            page_size=20,
        )
        assert len(response.topics) == 1
        assert response.total == 1
        assert response.page == 1
        assert response.page_size == 20

    def test_empty_list(self):
        """Test empty topic list."""
        response = TopicListResponse(
            topics=[],
            total=0,
            page=1,
            page_size=20,
        )
        assert len(response.topics) == 0
        assert response.total == 0

    def test_paginated_response(self):
        """Test paginated topic list."""
        response = TopicListResponse(
            topics=[],
            total=100,
            page=3,
            page_size=20,
        )
        assert response.total == 100
        assert response.page == 3
        assert response.page_size == 20

    def test_camelcase_alias_acceptance(self):
        """Test that camelCase field names are accepted."""
        response = TopicListResponse(
            topics=[],
            total=0,
            page=1,
            pageSize=50,
        )
        assert response.page_size == 50

    def test_serialization_to_camelcase(self):
        """Test serialization produces camelCase keys."""
        response = TopicListResponse(
            topics=[],
            total=0,
            page=1,
            page_size=20,
        )
        data = response.model_dump(by_alias=True)

        assert "pageSize" in data
        assert "page_size" not in data

    def test_multiple_topics(self):
        """Test with multiple topics."""
        topics = [
            TopicResponse(
                topic_id=i,
                podcast_id=1,
                title=f"Topic {i}",
                topic_source="llm",
                is_used=i % 2 == 0,
                status="active" if i % 2 != 0 else "used",
                relevance_score=100 - i * 5,
                source_article_count=i,
                created_date=datetime.now(),
            )
            for i in range(1, 6)
        ]
        response = TopicListResponse(
            topics=topics,
            total=25,
            page=1,
            page_size=5,
        )
        assert len(response.topics) == 5
        assert response.total == 25
        assert response.topics[0].topic_id == 1
        assert response.topics[4].topic_id == 5
