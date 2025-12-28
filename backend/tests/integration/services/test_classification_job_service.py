"""
Unit tests for Classification Job Service.

Tests batch classification job management and metrics tracking.
"""

from datetime import datetime
from unittest.mock import AsyncMock, Mock

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.classification import ClassificationJob, RSSArticleClassification
from app.models.llm import LLMConfiguration
from app.models.podcast import Podcast
from app.models.rss import RSSArticle
from app.services.classification_job_service import ClassificationJobService
from tests.utils.factories import TestDataFactory


class TestClassificationJobService:
    """Test suite for ClassificationJobService."""

    @pytest.mark.asyncio
    async def test_create_and_run_job_success(
        self, async_session: AsyncSession, test_user, rss_source
    ) -> None:
        """Test batch classification job processes all articles."""
        # Arrange - Create podcast and 5 articles
        factory = TestDataFactory()
        podcast = await factory.create_podcast(
            async_session,
            title="Tech News",
            topic_focus="AI, Software",
        )
        articles = []
        for i in range(5):
            article = await factory.create_rss_article(
                async_session,
                source=rss_source,
                title=f"Article {i + 1}",
                url=f"https://example.com/article-{i + 1}",
                content=f"Content {i + 1}",
            )
            articles.append(article)

        llm_config = LLMConfiguration(
            config_name="Test Config",
            provider_name="ollama",
            model_name="llama3.2",
            usage_context="classification",
        )
        async_session.add(llm_config)
        await async_session.flush()
        await async_session.commit()

        # Mock classification service responses - 3 relevant, 2 irrelevant
        mock_llm_client = AsyncMock()
        mock_llm_client.chat_completion.side_effect = [
            {
                "content": '{"is_relevant": true, "confidence_score": 85}',
                "tokens_input": 1000,
                "tokens_output": 100,
            },
            {
                "content": '{"is_relevant": true, "confidence_score": 90}',
                "tokens_input": 1100,
                "tokens_output": 110,
            },
            {
                "content": '{"is_relevant": false, "confidence_score": 80}',
                "tokens_input": 900,
                "tokens_output": 90,
            },
            {
                "content": '{"is_relevant": true, "confidence_score": 88}',
                "tokens_input": 1200,
                "tokens_output": 120,
            },
            {
                "content": '{"is_relevant": false, "confidence_score": 92}',
                "tokens_input": 950,
                "tokens_output": 95,
            },
        ]

        mock_langfuse = Mock()
        mock_langfuse.trace.return_value = Mock(
            id="trace-123", generation=Mock(return_value=Mock())
        )

        # Act
        service = ClassificationJobService(
            async_session, llm_client=mock_llm_client, langfuse_client=mock_langfuse
        )
        article_ids = [article.article_id for article in articles]
        job = await service.create_and_run_job(
            podcast_id=podcast.podcast_id,
            article_ids=article_ids,
            llm_config_id=llm_config.llm_config_id,
        )

        # Assert
        assert job.status == "completed"
        assert job.total_articles == 5
        assert job.articles_processed == 5
        assert job.articles_classified_relevant == 3
        assert job.articles_classified_irrelevant == 2
        assert job.articles_failed == 0

        # Verify all classifications created
        count = await async_session.scalar(
            select(func.count())
            .select_from(RSSArticleClassification)
            .where(RSSArticleClassification.podcast_id == podcast.podcast_id)
        )
        assert count == 5

    @pytest.mark.asyncio
    async def test_job_handles_partial_failures(
        self, async_session: AsyncSession, test_user, rss_source
    ) -> None:
        """Test job handles some article classification failures gracefully."""
        # Arrange
        factory = TestDataFactory()
        podcast = await factory.create_podcast(
            async_session,
            title="Test Podcast",
        )
        articles = []
        for i in range(3):
            article = await factory.create_rss_article(
                async_session,
                source=rss_source,
                title=f"Article {i + 1}",
                url=f"https://example.com/article-{i + 1}",
                content=f"Content {i + 1}",
            )
            articles.append(article)

        llm_config = LLMConfiguration(
            config_name="Test Config",
            provider_name="ollama",
            model_name="llama3.2",
            usage_context="classification",
        )
        async_session.add(llm_config)
        await async_session.flush()
        await async_session.commit()

        # Mock - 1 success, 1 failure, 1 success
        mock_llm_client = AsyncMock()
        mock_llm_client.chat_completion.side_effect = [
            {
                "content": '{"is_relevant": true, "confidence_score": 85}',
                "tokens_input": 1000,
                "tokens_output": 100,
            },
            Exception("LLM API error"),
            {
                "content": '{"is_relevant": false, "confidence_score": 90}',
                "tokens_input": 1100,
                "tokens_output": 110,
            },
        ]

        mock_langfuse = Mock()
        mock_langfuse.trace.return_value = Mock(
            id="trace-456", generation=Mock(return_value=Mock())
        )

        # Act
        service = ClassificationJobService(
            async_session, llm_client=mock_llm_client, langfuse_client=mock_langfuse
        )
        article_ids = [article.article_id for article in articles]
        job = await service.create_and_run_job(
            podcast_id=podcast.podcast_id,
            article_ids=article_ids,
            llm_config_id=llm_config.llm_config_id,
        )

        # Assert
        assert job.status == "failed"  # Job marked failed due to errors
        assert job.total_articles == 3
        assert job.articles_processed == 2  # 2 succeeded
        assert job.articles_failed == 1  # 1 failed

    @pytest.mark.asyncio
    async def test_get_unclassified_articles(
        self, async_session: AsyncSession, test_user, rss_source
    ) -> None:
        """Test retrieval of unclassified articles for podcast."""
        # Arrange - Create 10 articles, classify 6
        factory = TestDataFactory()
        podcast = await factory.create_podcast(
            async_session,
            title="Test Podcast",
        )
        articles = []
        for i in range(10):
            article = await factory.create_rss_article(
                async_session,
                source=rss_source,
                title=f"Article {i + 1}",
                url=f"https://example.com/article-{i + 1}",
                content=f"Content {i + 1}",
            )
            articles.append(article)

        llm_config = LLMConfiguration(
            config_name="Test Config",
            provider_name="ollama",
            model_name="llama3.2",
            usage_context="classification",
        )
        async_session.add(llm_config)
        await async_session.flush()
        await async_session.commit()

        # Classify first 6 articles
        for i in range(6):
            classification = await factory.create_classification(
                async_session,
                article=articles[i],
                podcast=podcast,
                llm_config_id=llm_config.llm_config_id,
                is_relevant=True,
                confidence_score=85,
            )

        # Act
        service = ClassificationJobService(async_session)
        unclassified = await service.get_unclassified_articles(
            podcast_id=podcast.podcast_id, limit=100
        )

        # Assert - Should return last 4 unclassified articles
        assert len(unclassified) == 4
        unclassified_ids = [articles[i].article_id for i in range(6, 10)]
        assert all(article_id in unclassified_ids for article_id in unclassified)

    @pytest.mark.asyncio
    async def test_job_cost_tracking(
        self, async_session: AsyncSession, test_user, rss_source
    ) -> None:
        """Test that job tracks total cost accurately."""
        # Arrange
        factory = TestDataFactory()
        podcast = await factory.create_podcast(
            async_session,
            title="Test Podcast",
        )
        articles = []
        for i in range(2):
            article = await factory.create_rss_article(
                async_session,
                source=rss_source,
                title=f"Article {i + 1}",
                url=f"https://example.com/article-{i + 1}",
                content=f"Content {i + 1}",
            )
            articles.append(article)

        llm_config = LLMConfiguration(
            config_name="OpenAI Config",
            provider_name="openai",
            model_name="gpt-4o-mini",
            usage_context="classification",
            cost_per_1k_input_tokens=0.15,
            cost_per_1k_output_tokens=0.60,
        )
        async_session.add(llm_config)
        await async_session.flush()
        await async_session.commit()

        # Mock LLM responses with different token counts
        mock_llm_client = AsyncMock()
        mock_llm_client.chat_completion.side_effect = [
            {
                "content": '{"is_relevant": true, "confidence_score": 85}',
                "tokens_input": 1000,  # Cost: (1.0 * 0.15) + (0.1 * 0.60) = 0.21
                "tokens_output": 100,
            },
            {
                "content": '{"is_relevant": false, "confidence_score": 90}',
                "tokens_input": 1500,  # Cost: (1.5 * 0.15) + (0.15 * 0.60) = 0.315
                "tokens_output": 150,
            },
        ]

        mock_langfuse = Mock()
        mock_langfuse.trace.return_value = Mock(
            id="trace-789", generation=Mock(return_value=Mock())
        )

        # Act
        service = ClassificationJobService(
            async_session, llm_client=mock_llm_client, langfuse_client=mock_langfuse
        )
        article_ids = [article.article_id for article in articles]
        job = await service.create_and_run_job(
            podcast_id=podcast.podcast_id,
            article_ids=article_ids,
            llm_config_id=llm_config.llm_config_id,
        )

        # Assert - Total cost should be 0.21 + 0.315 = 0.525
        expected_total_cost = 0.21 + 0.315
        assert job.total_cost_eur == pytest.approx(expected_total_cost, rel=0.001)

    @pytest.mark.asyncio
    async def test_job_timing_tracking(
        self, async_session: AsyncSession, test_user, rss_source
    ) -> None:
        """Test that job tracks start and completion times."""
        # Arrange
        factory = TestDataFactory()
        podcast = await factory.create_podcast(
            async_session,
            title="Test Podcast",
        )
        article = await factory.create_rss_article(
            async_session,
            source=rss_source,
            title="Test Article",
            url="https://example.com/test-article",
            content="Content",
        )

        llm_config = LLMConfiguration(
            config_name="Test Config",
            provider_name="ollama",
            model_name="llama3.2",
            usage_context="classification",
        )
        async_session.add(llm_config)
        await async_session.flush()
        await async_session.commit()

        mock_llm_client = AsyncMock()
        mock_llm_client.chat_completion.return_value = {
            "content": '{"is_relevant": true, "confidence_score": 85}',
            "tokens_input": 1000,
            "tokens_output": 100,
        }

        mock_langfuse = Mock()
        mock_langfuse.trace.return_value = Mock(
            id="trace-time", generation=Mock(return_value=Mock())
        )

        # Act
        service = ClassificationJobService(
            async_session, llm_client=mock_llm_client, langfuse_client=mock_langfuse
        )
        job = await service.create_and_run_job(
            podcast_id=podcast.podcast_id,
            article_ids=[article.article_id],
            llm_config_id=llm_config.llm_config_id,
            job_type="manual",
        )

        # Assert
        assert job.started_at is not None
        assert job.completed_at is not None
        assert job.completed_at >= job.started_at
        assert job.job_type == "manual"
