"""
Unit tests for classification_tasks.py - Article Classification Tasks.

Tests the task implementations for article classification.

Target: 80%+ coverage
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.tasks.classification_tasks import (
    classify_article_task,
    classify_batch_task,
)


class TestClassifyArticleTask:
    """Tests for classify_article_task."""

    @pytest.mark.asyncio
    async def test_missing_article_id_raises_error(self):
        """Test missing article_id raises ValueError."""
        payload = {"podcast_id": 1}

        with pytest.raises(ValueError, match="article_id and podcast_id are required"):
            await classify_article_task(payload)

    @pytest.mark.asyncio
    async def test_missing_podcast_id_raises_error(self):
        """Test missing podcast_id raises ValueError."""
        payload = {"article_id": 100}

        with pytest.raises(ValueError, match="article_id and podcast_id are required"):
            await classify_article_task(payload)

    @pytest.mark.asyncio
    async def test_missing_both_raises_error(self):
        """Test missing both IDs raises ValueError."""
        payload = {}

        with pytest.raises(ValueError, match="article_id and podcast_id are required"):
            await classify_article_task(payload)

    @pytest.mark.asyncio
    async def test_no_llm_config_raises_error(self):
        """Test missing LLM config raises ValueError."""
        payload = {"article_id": 100, "podcast_id": 1}
        mock_session = AsyncMock()

        # Mock selector returning None
        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = None

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with pytest.raises(ValueError, match="No LLM config found"):
                    await classify_article_task(payload)

    @pytest.mark.asyncio
    async def test_successful_classification(self):
        """Test successful article classification."""
        payload = {"article_id": 100, "podcast_id": 1}
        mock_session = AsyncMock()

        # Mock LLM config
        mock_llm_config = MagicMock()
        mock_llm_config.llm_config_id = 5

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        # Mock classification service
        mock_service = AsyncMock()
        mock_service.classify_article.return_value = {
            "status": "success",
            "is_relevant": True,
            "confidence_score": 0.92,
        }

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ArticleClassificationService",
                    return_value=mock_service,
                ):
                    await classify_article_task(payload)

        # Verify classification was called
        mock_service.classify_article.assert_called_once_with(
            article_id=100,
            podcast_id=1,
            llm_config_id=5,
        )

    @pytest.mark.asyncio
    async def test_classification_selects_correct_llm_context(self):
        """Test that classification task selects classification LLM context."""
        payload = {"article_id": 100, "podcast_id": 1}
        mock_session = AsyncMock()

        mock_llm_config = MagicMock()
        mock_llm_config.llm_config_id = 5

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_service = AsyncMock()
        mock_service.classify_article.return_value = {"status": "success"}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ArticleClassificationService",
                    return_value=mock_service,
                ):
                    await classify_article_task(payload)

        # Verify correct usage context
        mock_selector.select_config.assert_called_once_with(usage_context="classification")


class TestClassifyBatchTask:
    """Tests for classify_batch_task."""

    @pytest.mark.asyncio
    async def test_missing_podcast_id_raises_error(self):
        """Test missing podcast_id raises ValueError."""
        payload = {}

        with pytest.raises(ValueError, match="podcast_id is required"):
            await classify_batch_task(payload)

    @pytest.mark.asyncio
    async def test_no_llm_config_raises_error(self):
        """Test missing LLM config raises ValueError."""
        payload = {"podcast_id": 1}
        mock_session = AsyncMock()

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = None

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with pytest.raises(ValueError, match="No LLM config found"):
                    await classify_batch_task(payload)

    @pytest.mark.asyncio
    async def test_no_articles_to_classify_returns_early(self):
        """Test task returns early if no unclassified articles."""
        payload = {"podcast_id": 1}
        mock_session = AsyncMock()

        mock_llm_config = MagicMock()
        mock_llm_config.llm_config_id = 5

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_job_service = AsyncMock()
        mock_job_service.get_unclassified_articles.return_value = []

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ClassificationJobService",
                    return_value=mock_job_service,
                ):
                    await classify_batch_task(payload)

        # Verify create_and_run_job was NOT called
        mock_job_service.create_and_run_job.assert_not_called()

    @pytest.mark.asyncio
    async def test_successful_batch_classification(self):
        """Test successful batch classification."""
        payload = {"podcast_id": 1, "limit": 50}
        mock_session = AsyncMock()

        mock_llm_config = MagicMock()
        mock_llm_config.llm_config_id = 5

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        # Mock job service with articles
        mock_job = MagicMock()
        mock_job.job_id = 10
        mock_job.total_articles = 20
        mock_job.articles_processed = 20
        mock_job.articles_classified_relevant = 15
        mock_job.articles_classified_irrelevant = 5
        mock_job.articles_failed = 0
        mock_job.total_cost_eur = 0.05

        mock_job_service = AsyncMock()
        mock_job_service.get_unclassified_articles.return_value = [1, 2, 3, 4, 5]
        mock_job_service.create_and_run_job.return_value = mock_job

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ClassificationJobService",
                    return_value=mock_job_service,
                ):
                    await classify_batch_task(payload)

        # Verify job service calls
        mock_job_service.get_unclassified_articles.assert_called_once_with(
            podcast_id=1,
            limit=50,
        )
        mock_job_service.create_and_run_job.assert_called_once_with(
            podcast_id=1,
            article_ids=[1, 2, 3, 4, 5],
            llm_config_id=5,
            job_type="scheduled",
        )

    @pytest.mark.asyncio
    async def test_default_limit_is_100(self):
        """Test default limit is 100 articles."""
        payload = {"podcast_id": 1}  # No limit specified
        mock_session = AsyncMock()

        mock_llm_config = MagicMock()
        mock_llm_config.llm_config_id = 5

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_job_service = AsyncMock()
        mock_job_service.get_unclassified_articles.return_value = []

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ClassificationJobService",
                    return_value=mock_job_service,
                ):
                    await classify_batch_task(payload)

        # Verify default limit
        mock_job_service.get_unclassified_articles.assert_called_once_with(
            podcast_id=1,
            limit=100,
        )
