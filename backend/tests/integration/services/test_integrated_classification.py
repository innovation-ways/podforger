"""
Integration tests for F088: Integrated Classification during Episode Generation.

Tests the complete flow of article classification being integrated into
the episode generation workflow.
"""

from datetime import datetime, timedelta, UTC
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.classification import ClassificationJob, RSSArticleClassification
from app.models.content_area import ContentArea, ContentAreaRSSSource, PodcastContentArea
from app.models.llm import LLMConfiguration
from app.models.podcast import Podcast
from app.models.rss import RSSArticle, RSSSource
from app.services.classification_job_service import ClassificationJobService
from app.services.episode_service import EpisodeService
from app.core.exceptions import InsufficientArticlesError
from tests.utils.factories import TestDataFactory


class TestIntegratedClassificationFlow:
    """Test the complete F088 integrated classification flow."""

    @pytest.mark.asyncio
    async def test_get_unclassified_articles_filters_by_content_area(
        self, async_session: AsyncSession, test_user
    ) -> None:
        """
        F088: Should only return articles from RSS sources linked to podcast's content areas.

        Setup:
        - Podcast with 1 content area (Technology)
        - Content area linked to RSS source A
        - RSS source B exists but not linked
        - Articles in both sources

        Expected: Only articles from source A are returned.
        """
        # Arrange - Create content area
        content_area = ContentArea(
            name="Technology",
            description="Tech news",
            created_at=datetime.now(UTC),
        )
        async_session.add(content_area)
        await async_session.flush()

        # Create podcast
        factory = TestDataFactory()
        podcast = await factory.create_podcast(
            async_session,
            title="Tech Podcast",
            topic_focus="Technology",
        )

        # Link podcast to content area
        podcast_content_area = PodcastContentArea(
            podcast_id=podcast.podcast_id,
            content_area_id=content_area.content_area_id,
        )
        async_session.add(podcast_content_area)

        # Create RSS sources
        source_a = RSSSource(
            name="Tech Source A",
            feed_url="https://source-a.com/rss",
            is_active=True,
            created_at=datetime.now(UTC),
        )
        source_b = RSSSource(
            name="Other Source B",
            feed_url="https://source-b.com/rss",
            is_active=True,
            created_at=datetime.now(UTC),
        )
        async_session.add_all([source_a, source_b])
        await async_session.flush()

        # Link only source A to content area
        content_area_source = ContentAreaRSSSource(
            content_area_id=content_area.content_area_id,
            rss_source_id=source_a.rss_id,
        )
        async_session.add(content_area_source)

        # Create articles in both sources
        now = datetime.now(UTC)
        article_a1 = RSSArticle(
            source_id=source_a.rss_id,
            title="Tech Article 1",
            url="https://source-a.com/article-1",
            content="Content for article 1",
            published_date=now - timedelta(days=1),
            created_at=now,
        )
        article_a2 = RSSArticle(
            source_id=source_a.rss_id,
            title="Tech Article 2",
            url="https://source-a.com/article-2",
            content="Content for article 2",
            published_date=now - timedelta(days=2),
            created_at=now,
        )
        article_b1 = RSSArticle(
            source_id=source_b.rss_id,
            title="Other Article 1",
            url="https://source-b.com/article-1",
            content="Content from other source",
            published_date=now - timedelta(days=1),
            created_at=now,
        )
        async_session.add_all([article_a1, article_a2, article_b1])
        await async_session.commit()

        # Act
        service = ClassificationJobService(async_session)
        unclassified = await service.get_unclassified_articles_for_podcast(
            podcast_id=podcast.podcast_id,
            limit=50,
            max_age_days=7,
        )

        # Assert - should only return articles from source A
        assert len(unclassified) == 2
        assert article_a1.article_id in unclassified
        assert article_a2.article_id in unclassified
        assert article_b1.article_id not in unclassified

    @pytest.mark.asyncio
    async def test_get_unclassified_excludes_already_classified(
        self, async_session: AsyncSession, test_user
    ) -> None:
        """
        F088: Should exclude articles that have already been classified for this podcast.
        """
        # Arrange
        content_area = ContentArea(
            name="Technology",
            description="Tech news",
            created_at=datetime.now(UTC),
        )
        async_session.add(content_area)
        await async_session.flush()

        factory = TestDataFactory()
        podcast = await factory.create_podcast(
            async_session,
            title="Tech Podcast",
            topic_focus="Technology",
        )

        podcast_content_area = PodcastContentArea(
            podcast_id=podcast.podcast_id,
            content_area_id=content_area.content_area_id,
        )
        async_session.add(podcast_content_area)

        source = RSSSource(
            name="Tech Source",
            feed_url="https://source.com/rss",
            is_active=True,
            created_at=datetime.now(UTC),
        )
        async_session.add(source)
        await async_session.flush()

        content_area_source = ContentAreaRSSSource(
            content_area_id=content_area.content_area_id,
            rss_source_id=source.rss_id,
        )
        async_session.add(content_area_source)

        now = datetime.now(UTC)
        article1 = RSSArticle(
            source_id=source.rss_id,
            title="Article 1",
            url="https://source.com/article-1",
            content="Content 1",
            published_date=now - timedelta(days=1),
            created_at=now,
        )
        article2 = RSSArticle(
            source_id=source.rss_id,
            title="Article 2",
            url="https://source.com/article-2",
            content="Content 2",
            published_date=now - timedelta(days=2),
            created_at=now,
        )
        async_session.add_all([article1, article2])
        await async_session.flush()

        # Classify article1
        classification = RSSArticleClassification(
            article_id=article1.article_id,
            podcast_id=podcast.podcast_id,
            is_relevant=True,
            confidence_score=85,
            classified_date=now,
        )
        async_session.add(classification)
        await async_session.commit()

        # Act
        service = ClassificationJobService(async_session)
        unclassified = await service.get_unclassified_articles_for_podcast(
            podcast_id=podcast.podcast_id,
            limit=50,
        )

        # Assert - only article2 should be returned
        assert len(unclassified) == 1
        assert article2.article_id in unclassified
        assert article1.article_id not in unclassified

    @pytest.mark.asyncio
    async def test_get_relevant_article_count_returns_correct_count(
        self, async_session: AsyncSession, test_user
    ) -> None:
        """
        F088: Should correctly count relevant classified articles within time window.
        """
        # Arrange
        factory = TestDataFactory()
        podcast = await factory.create_podcast(
            async_session,
            title="Tech Podcast",
            topic_focus="Technology",
        )

        source = RSSSource(
            name="Tech Source",
            feed_url="https://source.com/rss",
            is_active=True,
            created_at=datetime.now(UTC),
        )
        async_session.add(source)
        await async_session.flush()

        now = datetime.now(UTC)
        articles = []
        for i in range(5):
            article = RSSArticle(
                source_id=source.rss_id,
                title=f"Article {i}",
                url=f"https://source.com/article-{i}",
                content=f"Content {i}",
                published_date=now - timedelta(days=1),
                created_at=now,
            )
            async_session.add(article)
            articles.append(article)
        await async_session.flush()

        # Create classifications: 3 relevant, 2 irrelevant
        for i, article in enumerate(articles):
            classification = RSSArticleClassification(
                article_id=article.article_id,
                podcast_id=podcast.podcast_id,
                is_relevant=(i < 3),  # First 3 are relevant
                confidence_score=80 + i,
                classified_date=now,
            )
            async_session.add(classification)
        await async_session.commit()

        # Act
        service = ClassificationJobService(async_session)
        count = await service.get_relevant_article_count(
            podcast_id=podcast.podcast_id,
            max_age_days=7,
        )

        # Assert
        assert count == 3

    @pytest.mark.asyncio
    async def test_ensure_minimum_relevant_articles_passes(
        self, async_session: AsyncSession, test_user
    ) -> None:
        """
        F088: ensure_minimum_relevant_articles should return True when enough articles exist.
        """
        # Arrange
        factory = TestDataFactory()
        podcast = await factory.create_podcast(
            async_session,
            title="Tech Podcast",
            topic_focus="Technology",
        )

        source = RSSSource(
            name="Tech Source",
            feed_url="https://source.com/rss",
            is_active=True,
            created_at=datetime.now(UTC),
        )
        async_session.add(source)
        await async_session.flush()

        now = datetime.now(UTC)
        # Create 5 relevant articles
        for i in range(5):
            article = RSSArticle(
                source_id=source.rss_id,
                title=f"Article {i}",
                url=f"https://source.com/article-{i}",
                content=f"Content {i}",
                published_date=now - timedelta(days=1),
                created_at=now,
            )
            async_session.add(article)
            await async_session.flush()

            classification = RSSArticleClassification(
                article_id=article.article_id,
                podcast_id=podcast.podcast_id,
                is_relevant=True,
                confidence_score=85,
                classified_date=now,
            )
            async_session.add(classification)
        await async_session.commit()

        # Act
        service = ClassificationJobService(async_session)
        result = await service.ensure_minimum_relevant_articles(
            podcast_id=podcast.podcast_id,
            min_count=3,
        )

        # Assert
        assert result is True

    @pytest.mark.asyncio
    async def test_ensure_minimum_relevant_articles_fails(
        self, async_session: AsyncSession, test_user
    ) -> None:
        """
        F088: ensure_minimum_relevant_articles should return False when not enough articles.
        """
        # Arrange
        factory = TestDataFactory()
        podcast = await factory.create_podcast(
            async_session,
            title="Tech Podcast",
            topic_focus="Technology",
        )

        source = RSSSource(
            name="Tech Source",
            feed_url="https://source.com/rss",
            is_active=True,
            created_at=datetime.now(UTC),
        )
        async_session.add(source)
        await async_session.flush()

        now = datetime.now(UTC)
        # Create only 2 relevant articles
        for i in range(2):
            article = RSSArticle(
                source_id=source.rss_id,
                title=f"Article {i}",
                url=f"https://source.com/article-{i}",
                content=f"Content {i}",
                published_date=now - timedelta(days=1),
                created_at=now,
            )
            async_session.add(article)
            await async_session.flush()

            classification = RSSArticleClassification(
                article_id=article.article_id,
                podcast_id=podcast.podcast_id,
                is_relevant=True,
                confidence_score=85,
                classified_date=now,
            )
            async_session.add(classification)
        await async_session.commit()

        # Act
        service = ClassificationJobService(async_session)
        result = await service.ensure_minimum_relevant_articles(
            podcast_id=podcast.podcast_id,
            min_count=5,  # Require 5 but only have 2
        )

        # Assert
        assert result is False


class TestEpisodeServiceF088Integration:
    """Test EpisodeService F088 integration with real database."""

    @pytest.mark.asyncio
    async def test_get_llm_config_for_classification_returns_correct_config(
        self, async_session: AsyncSession
    ) -> None:
        """
        F088: Should return LLM config with article_classification usage context.
        """
        # Arrange - Create LLM config with article_classification context
        llm_config = LLMConfiguration(
            config_name="Classification Config",
            provider_name="ollama",
            model_name="llama3.2",
            usage_context="article_classification",
            is_active=True,
            cost_per_1k_input_tokens=0.0,
            cost_per_1k_output_tokens=0.0,
        )
        async_session.add(llm_config)
        await async_session.commit()
        await async_session.refresh(llm_config)

        # Act
        service = EpisodeService(async_session)
        config_id = await service.get_llm_config_for_classification()

        # Assert
        assert config_id == llm_config.llm_config_id

    @pytest.mark.asyncio
    async def test_get_llm_config_for_classification_returns_none_when_not_exists(
        self, async_session: AsyncSession
    ) -> None:
        """
        F088: Should return None when no classification LLM config exists.
        """
        # Arrange - Create LLM config with different usage context
        llm_config = LLMConfiguration(
            config_name="Script Gen Config",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="script_generation",
            is_active=True,
            cost_per_1k_input_tokens=0.01,
            cost_per_1k_output_tokens=0.03,
        )
        async_session.add(llm_config)
        await async_session.commit()

        # Act
        service = EpisodeService(async_session)
        config_id = await service.get_llm_config_for_classification()

        # Assert
        assert config_id is None
