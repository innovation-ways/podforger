"""
Unit tests for Public Podcast Discovery schemas (DD-17).

Tests validation, serialization, and camelCase conversion for public podcast schemas.
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.public_podcast import (
    PublicPodcastSummary,
    PublicPodcastDetail,
    PublicPodcastListResponse,
    PublicPodcastSearchParams,
)


class TestPublicPodcastSummary:
    """Tests for PublicPodcastSummary schema."""

    def test_valid_creation(self):
        """Test creating valid summary."""
        summary = PublicPodcastSummary(
            podcast_id=1,
            title="Tech News Daily",
            description="Daily tech news",
            language_code="en",
            topic_keywords=["technology", "AI"],
            owner_username="techhost",
            episode_count=45,
            created_at=datetime(2025, 1, 15, 10, 0, 0),
            is_public=True,
        )
        assert summary.podcast_id == 1
        assert summary.title == "Tech News Daily"
        assert summary.episode_count == 45
        assert summary.is_public is True

    def test_optional_fields(self):
        """Test optional fields default to None."""
        summary = PublicPodcastSummary(
            podcast_id=1,
            title="Test",
            language_code="en",
            episode_count=0,
            created_at=datetime.now(),
            is_public=True,
        )
        assert summary.description is None
        assert summary.owner_username is None

    def test_default_topic_keywords(self):
        """Test topic_keywords defaults to empty list."""
        summary = PublicPodcastSummary(
            podcast_id=1,
            title="Test",
            language_code="en",
            episode_count=0,
            created_at=datetime.now(),
            is_public=True,
        )
        assert summary.topic_keywords == []

    def test_serialization_to_camelcase(self):
        """Test serialization produces camelCase keys."""
        summary = PublicPodcastSummary(
            podcast_id=1,
            title="Test",
            language_code="en",
            topic_keywords=["test"],
            episode_count=10,
            created_at=datetime.now(),
            is_public=True,
        )
        data = summary.model_dump(by_alias=True)

        assert "podcastId" in data
        assert "languageCode" in data
        assert "topicKeywords" in data
        assert "ownerUsername" in data
        assert "episodeCount" in data
        assert "createdAt" in data
        assert "isPublic" in data

        # Verify snake_case not in output
        assert "podcast_id" not in data
        assert "language_code" not in data
        assert "topic_keywords" not in data

    def test_from_attributes_config(self):
        """Test that from_attributes is enabled."""
        assert PublicPodcastSummary.model_config.get("from_attributes") is True


class TestPublicPodcastDetail:
    """Tests for PublicPodcastDetail schema."""

    def test_valid_creation(self):
        """Test creating valid detail response."""
        detail = PublicPodcastDetail(
            podcast_id=1,
            title="Tech News Daily",
            description="Daily tech news podcast",
            language_code="en",
            target_duration_minutes=20,
            topic_focus="Technology trends",
            topic_keywords=["technology", "AI", "startups"],
            owner_username="techhost",
            episode_count=45,
            created_at=datetime(2025, 1, 15, 10, 0, 0),
            last_episode_date=datetime(2025, 10, 30, 8, 0, 0),
            is_public=True,
        )
        assert detail.podcast_id == 1
        assert detail.target_duration_minutes == 20
        assert detail.topic_focus == "Technology trends"
        assert detail.last_episode_date is not None

    def test_optional_fields(self):
        """Test optional fields default correctly."""
        detail = PublicPodcastDetail(
            podcast_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=15,
            episode_count=0,
            created_at=datetime.now(),
            is_public=True,
        )
        assert detail.description is None
        assert detail.topic_focus is None
        assert detail.owner_username is None
        assert detail.last_episode_date is None
        assert detail.topic_keywords == []

    def test_serialization_to_camelcase(self):
        """Test serialization produces camelCase keys."""
        detail = PublicPodcastDetail(
            podcast_id=1,
            title="Test",
            language_code="en",
            target_duration_minutes=20,
            episode_count=5,
            created_at=datetime.now(),
            is_public=True,
        )
        data = detail.model_dump(by_alias=True)

        assert "podcastId" in data
        assert "targetDurationMinutes" in data
        assert "topicFocus" in data
        assert "topicKeywords" in data
        assert "lastEpisodeDate" in data
        assert "isPublic" in data

        # Verify snake_case not present
        assert "target_duration_minutes" not in data
        assert "last_episode_date" not in data


class TestPublicPodcastListResponse:
    """Tests for PublicPodcastListResponse schema."""

    def test_valid_response_with_items(self):
        """Test creating valid list response."""
        summary = PublicPodcastSummary(
            podcast_id=1,
            title="Test",
            language_code="en",
            episode_count=10,
            created_at=datetime.now(),
            is_public=True,
        )
        response = PublicPodcastListResponse(
            items=[summary],
            total=1,
            limit=20,
            offset=0,
        )
        assert len(response.items) == 1
        assert response.total == 1
        assert response.limit == 20
        assert response.offset == 0

    def test_empty_response(self):
        """Test empty list response."""
        response = PublicPodcastListResponse(
            items=[],
            total=0,
            limit=20,
            offset=0,
        )
        assert len(response.items) == 0
        assert response.total == 0

    def test_paginated_response(self):
        """Test paginated list response."""
        response = PublicPodcastListResponse(
            items=[],
            total=150,
            limit=20,
            offset=40,
        )
        assert response.total == 150
        assert response.offset == 40


class TestPublicPodcastSearchParams:
    """Tests for PublicPodcastSearchParams schema."""

    def test_default_values(self):
        """Test default parameter values."""
        params = PublicPodcastSearchParams()
        assert params.search is None
        assert params.language is None
        assert params.topic is None
        assert params.order_by == "created_at"
        assert params.order_direction == "desc"
        assert params.limit == 20
        assert params.offset == 0

    def test_with_search_term(self):
        """Test with search term."""
        params = PublicPodcastSearchParams(search="technology")
        assert params.search == "technology"

    def test_search_max_length(self):
        """Test search term max length validation."""
        with pytest.raises(ValidationError):
            PublicPodcastSearchParams(search="x" * 201)

    def test_language_pattern_valid(self):
        """Test valid language code patterns."""
        valid_codes = ["en", "fr", "de", "ja", "es"]
        for code in valid_codes:
            params = PublicPodcastSearchParams(language=code)
            assert params.language == code

    def test_language_pattern_invalid(self):
        """Test invalid language code patterns."""
        invalid_codes = ["eng", "EN", "e", "123"]
        for code in invalid_codes:
            with pytest.raises(ValidationError):
                PublicPodcastSearchParams(language=code)

    def test_topic_max_length(self):
        """Test topic filter max length."""
        with pytest.raises(ValidationError):
            PublicPodcastSearchParams(topic="x" * 101)

    def test_order_by_valid_values(self):
        """Test valid order_by values."""
        valid_orders = ["created_at", "title", "episode_count"]
        for order in valid_orders:
            params = PublicPodcastSearchParams(orderBy=order)
            assert params.order_by == order

    def test_order_by_invalid_value(self):
        """Test invalid order_by value."""
        with pytest.raises(ValidationError):
            PublicPodcastSearchParams(orderBy="invalid")

    def test_order_direction_valid_values(self):
        """Test valid order_direction values."""
        for direction in ["asc", "desc"]:
            params = PublicPodcastSearchParams(orderDirection=direction)
            assert params.order_direction == direction

    def test_order_direction_invalid_value(self):
        """Test invalid order_direction value."""
        with pytest.raises(ValidationError):
            PublicPodcastSearchParams(orderDirection="random")

    def test_limit_validation_min(self):
        """Test limit minimum value."""
        with pytest.raises(ValidationError):
            PublicPodcastSearchParams(limit=0)

    def test_limit_validation_max(self):
        """Test limit maximum value."""
        with pytest.raises(ValidationError):
            PublicPodcastSearchParams(limit=101)

    def test_limit_boundary_values(self):
        """Test limit boundary values."""
        params_min = PublicPodcastSearchParams(limit=1)
        assert params_min.limit == 1

        params_max = PublicPodcastSearchParams(limit=100)
        assert params_max.limit == 100

    def test_offset_validation_min(self):
        """Test offset minimum value."""
        with pytest.raises(ValidationError):
            PublicPodcastSearchParams(offset=-1)

    def test_offset_valid(self):
        """Test valid offset."""
        params = PublicPodcastSearchParams(offset=100)
        assert params.offset == 100

    def test_camelcase_alias_acceptance(self):
        """Test that camelCase field names are accepted."""
        params = PublicPodcastSearchParams(
            orderBy="title",
            orderDirection="asc",
        )
        assert params.order_by == "title"
        assert params.order_direction == "asc"

    def test_full_search_params(self):
        """Test with all parameters populated."""
        params = PublicPodcastSearchParams(
            search="technology",
            language="en",
            topic="AI",
            orderBy="episode_count",
            orderDirection="desc",
            limit=50,
            offset=20,
        )
        assert params.search == "technology"
        assert params.language == "en"
        assert params.topic == "AI"
        assert params.order_by == "episode_count"
        assert params.order_direction == "desc"
        assert params.limit == 50
        assert params.offset == 20
