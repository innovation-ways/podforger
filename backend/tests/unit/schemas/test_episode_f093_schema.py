"""
Unit tests for F093 Episode Segment Enhancement schemas.

Tests TopicInfoResponse, TopicReferenceResponse, NewsArticleResponse.
TDD RED phase - write tests before implementation.
"""

from datetime import date, datetime, timezone

import pytest
from pydantic import ValidationError


class TestTopicReferenceResponse:
    """Tests for TopicReferenceResponse schema."""

    def test_valid_topic_reference(self):
        """Valid topic reference data creates object successfully."""
        from app.schemas.episode import TopicReferenceResponse

        data = {
            "result_id": 1,
            "title": "AI advances in healthcare",
            "url": "https://example.com/article",
            "source": "example.com",
            "summary": "This article discusses...",
            "fetched_date": "2025-01-15",
            "relevance_score": 85,
        }
        ref = TopicReferenceResponse(**data)

        assert ref.result_id == 1
        assert ref.title == "AI advances in healthcare"
        assert ref.url == "https://example.com/article"
        assert ref.source == "example.com"
        assert ref.summary == "This article discusses..."
        assert ref.relevance_score == 85

    def test_optional_summary(self):
        """summary is optional."""
        from app.schemas.episode import TopicReferenceResponse

        data = {
            "result_id": 1,
            "title": "Title",
            "url": "https://example.com",
            "source": "example.com",
            "fetched_date": "2025-01-15",
            "relevance_score": 75,
        }
        ref = TopicReferenceResponse(**data)

        assert ref.summary is None

    def test_optional_relevance_score(self):
        """Relevance score is optional."""
        from app.schemas.episode import TopicReferenceResponse

        data = {
            "result_id": 1,
            "title": "Title",
            "url": "https://example.com",
            "source": "example.com",
            "fetched_date": "2025-01-15",
        }
        ref = TopicReferenceResponse(**data)

        assert ref.relevance_score is None

    def test_serialization_aliases(self):
        """Fields use correct serialization aliases."""
        from app.schemas.episode import TopicReferenceResponse

        data = {
            "result_id": 1,
            "title": "Title",
            "url": "https://example.com",
            "source": "example.com",
            "fetched_date": "2025-01-15",
            "summary": "summary text",
            "relevance_score": 90,
        }
        ref = TopicReferenceResponse(**data)
        serialized = ref.model_dump(by_alias=True)

        assert "resultId" in serialized
        assert "relevanceScore" in serialized


class TestTopicInfoResponse:
    """Tests for TopicInfoResponse schema."""

    def test_valid_topic_info(self):
        """Valid topic info creates object successfully."""
        from app.schemas.episode import TopicInfoResponse, TopicReferenceResponse

        reference = TopicReferenceResponse(
            result_id=1,
            title="Ref Title",
            url="https://example.com",
            source="example.com",
            fetched_date=date(2025, 1, 15),
            summary="summary",
            relevance_score=80,
        )

        data = {
            "topic_id": 1,
            "title": "Main Topic Title",
            "description": "Topic description",
            "references": [reference],
        }
        info = TopicInfoResponse(**data)

        assert info.topic_id == 1
        assert info.title == "Main Topic Title"
        assert info.description == "Topic description"
        assert len(info.references) == 1
        assert info.references[0].title == "Ref Title"

    def test_empty_references(self):
        """Topic with no references is valid."""
        from app.schemas.episode import TopicInfoResponse

        data = {
            "topic_id": 1,
            "title": "Title",
            "description": "Description",
            "references": [],
        }
        info = TopicInfoResponse(**data)

        assert info.references == []

    def test_optional_description(self):
        """Description is optional."""
        from app.schemas.episode import TopicInfoResponse

        data = {
            "topic_id": 1,
            "title": "Title",
            "references": [],
        }
        info = TopicInfoResponse(**data)

        assert info.description is None

    def test_default_references_empty_list(self):
        """References defaults to empty list if not provided."""
        from app.schemas.episode import TopicInfoResponse

        data = {
            "topic_id": 1,
            "title": "Title",
        }
        info = TopicInfoResponse(**data)

        assert info.references == []

    def test_serialization_aliases(self):
        """Fields use correct serialization aliases."""
        from app.schemas.episode import TopicInfoResponse

        data = {
            "topic_id": 1,
            "title": "Title",
            "description": "Desc",
            "references": [],
        }
        info = TopicInfoResponse(**data)
        serialized = info.model_dump(by_alias=True)

        assert "topicId" in serialized


class TestNewsArticleResponse:
    """Tests for NewsArticleResponse schema."""

    def test_valid_news_article(self):
        """Valid news article creates object successfully."""
        from app.schemas.episode import NewsArticleResponse

        now = datetime.now(timezone.utc)
        data = {
            "article_id": 1,
            "title": "Breaking News",
            "url": "https://news.example.com/article",
            "source": "news.example.com",
            "published_date": now,
            "article_order": 1,
        }
        article = NewsArticleResponse(**data)

        assert article.article_id == 1
        assert article.title == "Breaking News"
        assert article.url == "https://news.example.com/article"
        assert article.source == "news.example.com"
        assert article.published_date == now
        assert article.article_order == 1

    def test_optional_published_date(self):
        """Published date is optional."""
        from app.schemas.episode import NewsArticleResponse

        data = {
            "article_id": 1,
            "title": "Title",
            "url": "https://example.com",
            "source": "example.com",
            "article_order": 1,
        }
        article = NewsArticleResponse(**data)

        assert article.published_date is None

    def test_serialization_aliases(self):
        """Fields use correct serialization aliases."""
        from app.schemas.episode import NewsArticleResponse

        now = datetime.now(timezone.utc)
        data = {
            "article_id": 1,
            "title": "Title",
            "url": "https://example.com",
            "source": "example.com",
            "published_date": now,
            "article_order": 1,
        }
        article = NewsArticleResponse(**data)
        serialized = article.model_dump(by_alias=True)

        assert "articleId" in serialized
        assert "publishedDate" in serialized
        assert "articleOrder" in serialized


class TestEnhancedSegmentDetailResponse:
    """Tests for enhanced EpisodeSegmentDetailResponse with topic_info and news_articles."""

    def test_segment_with_topic_info(self):
        """Segment with topic info creates object successfully."""
        from app.schemas.episode import (
            EpisodeSegmentDetailResponse,
            TopicInfoResponse,
            TopicReferenceResponse,
        )

        now = datetime.now(timezone.utc)
        ref = TopicReferenceResponse(
            result_id=1,
            title="Ref Title",
            url="https://example.com",
            source="example.com",
            summary="summary",
            fetched_date=now,
            relevance_score=80,
        )
        topic_info = TopicInfoResponse(
            topic_id=1,
            title="Topic Title",
            description="Topic desc",
            references=[ref],
        )

        data = {
            "segment_id": 1,
            "episode_id": 1,
            "topic_id": 1,
            "segment_type": "topic",
            "segment_order": 2,
            "script_text": "Hello world",
            "participating_casters": [1, 2],
            "audio_file_path": "/audio/seg1.mp3",
            "audio_stream_url": "/api/stream/seg1",
            "duration_seconds": 120,
            "start_time_seconds": 60,
            "status": "completed",
            "llm_config_id": 1,
            "llm_cost": "0.0050",
            "created_at": now,
            "updated_at": now,
            "casters": [],
            "topic_info": topic_info,
            "news_articles": [],
        }
        segment = EpisodeSegmentDetailResponse(**data)

        assert segment.topic_info is not None
        assert segment.topic_info.topic_id == 1
        assert segment.topic_info.title == "Topic Title"
        assert len(segment.topic_info.references) == 1

    def test_segment_with_news_articles(self):
        """Segment with news articles creates object successfully."""
        from app.schemas.episode import (
            EpisodeSegmentDetailResponse,
            NewsArticleResponse,
        )

        now = datetime.now(timezone.utc)
        article = NewsArticleResponse(
            article_id=1,
            title="Breaking News",
            url="https://news.example.com",
            source="news.example.com",
            published_date=now,
            article_order=1,
        )

        data = {
            "segment_id": 1,
            "episode_id": 1,
            "topic_id": None,
            "segment_type": "news",
            "segment_order": 1,
            "script_text": "News segment text",
            "participating_casters": [1],
            "audio_file_path": None,
            "audio_stream_url": None,
            "duration_seconds": None,
            "start_time_seconds": 0,
            "status": "pending",
            "llm_config_id": None,
            "llm_cost": None,
            "created_at": now,
            "updated_at": now,
            "casters": [],
            "topic_info": None,
            "news_articles": [article],
        }
        segment = EpisodeSegmentDetailResponse(**data)

        assert segment.news_articles is not None
        assert len(segment.news_articles) == 1
        assert segment.news_articles[0].title == "Breaking News"

    def test_segment_optional_fields_default(self):
        """topic_info and news_articles default to None and empty list."""
        from app.schemas.episode import EpisodeSegmentDetailResponse

        now = datetime.now(timezone.utc)
        data = {
            "segment_id": 1,
            "episode_id": 1,
            "topic_id": None,
            "segment_type": "intro",
            "segment_order": 0,
            "script_text": "Intro text",
            "participating_casters": [1],
            "audio_file_path": None,
            "audio_stream_url": None,
            "duration_seconds": None,
            "start_time_seconds": 0,
            "status": "pending",
            "llm_config_id": None,
            "llm_cost": None,
            "created_at": now,
            "updated_at": now,
            "casters": [],
        }
        segment = EpisodeSegmentDetailResponse(**data)

        assert segment.topic_info is None
        assert segment.news_articles == []
