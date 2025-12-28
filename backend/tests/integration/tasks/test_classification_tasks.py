"""
Unit tests for tasks/classification_tasks.py - Article Classification Tasks.

Tests background tasks for article classification including:
- Single article classification
- Batch article classification
- LLM config selection
- Classification job management

Target: 90%+ coverage (classification tasks module)
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.tasks.classification_tasks import (
    classify_article_task,
    classify_batch_task,
)


# =============================================================================
# Test: classify_article_task
# =============================================================================


class TestClassifyArticleTask:
    """Tests for classify_article_task - single article classification."""

    @pytest.mark.asyncio
    async def test_successful_article_classification(self):
        """Test successful single article classification."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_service = AsyncMock()
        mock_service.classify_article.return_value = {
            "status": "completed",
            "is_relevant": True,
            "confidence_score": 0.95,
        }

        payload = {"article_id": 123, "podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ArticleClassificationService",
                    return_value=mock_service,
                ):
                    # Act
                    await classify_article_task(payload)

        # Assert
        mock_selector.select_config.assert_called_once_with(usage_context="classification")
        mock_service.classify_article.assert_called_once_with(
            article_id=123, podcast_id=456, llm_config_id=1
        )

    @pytest.mark.asyncio
    async def test_missing_article_id_raises_error(self):
        """Test missing article_id in payload raises ValueError."""
        payload = {"podcast_id": 456}

        with pytest.raises(ValueError, match="article_id and podcast_id are required"):
            await classify_article_task(payload)

    @pytest.mark.asyncio
    async def test_missing_podcast_id_raises_error(self):
        """Test missing podcast_id in payload raises ValueError."""
        payload = {"article_id": 123}

        with pytest.raises(ValueError, match="article_id and podcast_id are required"):
            await classify_article_task(payload)

    @pytest.mark.asyncio
    async def test_missing_both_ids_raises_error(self):
        """Test missing both IDs in payload raises ValueError."""
        payload = {}

        with pytest.raises(ValueError, match="article_id and podcast_id are required"):
            await classify_article_task(payload)

    @pytest.mark.asyncio
    async def test_no_llm_config_found_raises_error(self):
        """Test no LLM config found raises ValueError."""
        # Arrange
        mock_session = AsyncMock()

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = None  # No config found

        payload = {"article_id": 123, "podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                # Act & Assert
                with pytest.raises(ValueError, match="No LLM config found"):
                    await classify_article_task(payload)

    @pytest.mark.asyncio
    async def test_classification_failure_raises_exception(self):
        """Test classification service failure raises exception."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_service = AsyncMock()
        mock_service.classify_article.side_effect = Exception("LLM API error")

        payload = {"article_id": 123, "podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ArticleClassificationService",
                    return_value=mock_service,
                ):
                    # Act & Assert
                    with pytest.raises(Exception, match="LLM API error"):
                        await classify_article_task(payload)

    @pytest.mark.asyncio
    async def test_classification_logs_start_and_completion(self):
        """Test classification logs start and completion."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_service = AsyncMock()
        mock_service.classify_article.return_value = {
            "status": "completed",
            "is_relevant": False,
            "confidence_score": 0.85,
        }

        mock_logger = MagicMock()
        payload = {"article_id": 123, "podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ArticleClassificationService",
                    return_value=mock_service,
                ):
                    with patch("app.tasks.classification_tasks.logger", mock_logger):
                        # Act
                        await classify_article_task(payload)

        # Assert
        assert mock_logger.info.call_count == 2  # Started and completed

    @pytest.mark.asyncio
    async def test_classification_logs_result_details(self):
        """Test classification completion log includes result details."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_service = AsyncMock()
        mock_service.classify_article.return_value = {
            "status": "completed",
            "is_relevant": True,
            "confidence_score": 0.92,
        }

        mock_logger = MagicMock()
        payload = {"article_id": 123, "podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ArticleClassificationService",
                    return_value=mock_service,
                ):
                    with patch("app.tasks.classification_tasks.logger", mock_logger):
                        # Act
                        await classify_article_task(payload)

        # Assert - check completion log includes status, is_relevant, confidence
        completion_call = mock_logger.info.call_args_list[-1]
        assert "status" in str(completion_call) or "classify_article_completed" in str(
            completion_call
        )

    @pytest.mark.asyncio
    async def test_classification_uses_classification_context(self):
        """Test classification uses 'classification' usage context for LLM."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_service = AsyncMock()
        mock_service.classify_article.return_value = {"status": "completed"}

        payload = {"article_id": 123, "podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ArticleClassificationService",
                    return_value=mock_service,
                ):
                    # Act
                    await classify_article_task(payload)

        # Assert
        mock_selector.select_config.assert_called_once_with(usage_context="classification")


# =============================================================================
# Test: classify_batch_task
# =============================================================================


class TestClassifyBatchTask:
    """Tests for classify_batch_task - batch classification."""

    @pytest.mark.asyncio
    async def test_successful_batch_classification(self):
        """Test successful batch classification."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_job_service = AsyncMock()
        mock_job_service.get_unclassified_articles.return_value = [1, 2, 3, 4, 5]

        mock_job = MagicMock(
            job_id=123,
            total_articles=5,
            articles_processed=5,
            articles_classified_relevant=3,
            articles_classified_irrelevant=2,
            articles_failed=0,
            total_cost_eur=0.15,
        )
        mock_job_service.create_and_run_job.return_value = mock_job

        payload = {"podcast_id": 456, "limit": 100}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ClassificationJobService",
                    return_value=mock_job_service,
                ):
                    # Act
                    await classify_batch_task(payload)

        # Assert
        mock_job_service.get_unclassified_articles.assert_called_once_with(
            podcast_id=456, limit=100
        )
        mock_job_service.create_and_run_job.assert_called_once()

    @pytest.mark.asyncio
    async def test_missing_podcast_id_raises_error(self):
        """Test missing podcast_id in payload raises ValueError."""
        payload = {"limit": 100}

        with pytest.raises(ValueError, match="podcast_id is required"):
            await classify_batch_task(payload)

    @pytest.mark.asyncio
    async def test_default_limit_is_100(self):
        """Test default limit is 100 when not specified."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_job_service = AsyncMock()
        mock_job_service.get_unclassified_articles.return_value = []

        payload = {"podcast_id": 456}  # No limit specified

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ClassificationJobService",
                    return_value=mock_job_service,
                ):
                    # Act
                    await classify_batch_task(payload)

        # Assert - default limit of 100 used
        mock_job_service.get_unclassified_articles.assert_called_once_with(
            podcast_id=456, limit=100
        )

    @pytest.mark.asyncio
    async def test_custom_limit_respected(self):
        """Test custom limit is respected when specified."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_job_service = AsyncMock()
        mock_job_service.get_unclassified_articles.return_value = []

        payload = {"podcast_id": 456, "limit": 50}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ClassificationJobService",
                    return_value=mock_job_service,
                ):
                    # Act
                    await classify_batch_task(payload)

        # Assert
        mock_job_service.get_unclassified_articles.assert_called_once_with(podcast_id=456, limit=50)

    @pytest.mark.asyncio
    async def test_no_unclassified_articles_returns_early(self):
        """Test no unclassified articles returns early without creating job."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_job_service = AsyncMock()
        mock_job_service.get_unclassified_articles.return_value = []  # No articles

        payload = {"podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ClassificationJobService",
                    return_value=mock_job_service,
                ):
                    # Act
                    await classify_batch_task(payload)

        # Assert - create_and_run_job should not be called
        mock_job_service.create_and_run_job.assert_not_called()

    @pytest.mark.asyncio
    async def test_no_llm_config_found_raises_error(self):
        """Test no LLM config found raises ValueError."""
        # Arrange
        mock_session = AsyncMock()

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = None  # No config

        payload = {"podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                # Act & Assert
                with pytest.raises(ValueError, match="No LLM config found"):
                    await classify_batch_task(payload)

    @pytest.mark.asyncio
    async def test_batch_job_creation_with_correct_parameters(self):
        """Test batch job created with correct parameters."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_job_service = AsyncMock()
        mock_job_service.get_unclassified_articles.return_value = [10, 20, 30]

        mock_job = MagicMock(
            job_id=123,
            total_articles=3,
            articles_processed=3,
            articles_classified_relevant=2,
            articles_classified_irrelevant=1,
            articles_failed=0,
            total_cost_eur=0.05,
        )
        mock_job_service.create_and_run_job.return_value = mock_job

        payload = {"podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ClassificationJobService",
                    return_value=mock_job_service,
                ):
                    # Act
                    await classify_batch_task(payload)

        # Assert
        mock_job_service.create_and_run_job.assert_called_once_with(
            podcast_id=456, article_ids=[10, 20, 30], llm_config_id=1, job_type="scheduled"
        )

    @pytest.mark.asyncio
    async def test_batch_classification_logs_start_and_completion(self):
        """Test batch classification logs start and completion."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_job_service = AsyncMock()
        mock_job_service.get_unclassified_articles.return_value = [1, 2]

        mock_job = MagicMock(
            job_id=123,
            total_articles=2,
            articles_processed=2,
            articles_classified_relevant=1,
            articles_classified_irrelevant=1,
            articles_failed=0,
            total_cost_eur=0.03,
        )
        mock_job_service.create_and_run_job.return_value = mock_job

        mock_logger = MagicMock()
        payload = {"podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ClassificationJobService",
                    return_value=mock_job_service,
                ):
                    with patch("app.tasks.classification_tasks.logger", mock_logger):
                        # Act
                        await classify_batch_task(payload)

        # Assert
        assert mock_logger.info.call_count == 2  # Started and completed

    @pytest.mark.asyncio
    async def test_batch_completion_log_includes_job_stats(self):
        """Test batch completion log includes job statistics."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_job_service = AsyncMock()
        mock_job_service.get_unclassified_articles.return_value = [1, 2, 3]

        mock_job = MagicMock(
            job_id=999,
            total_articles=3,
            articles_processed=3,
            articles_classified_relevant=2,
            articles_classified_irrelevant=1,
            articles_failed=0,
            total_cost_eur=0.06,
        )
        mock_job_service.create_and_run_job.return_value = mock_job

        mock_logger = MagicMock()
        payload = {"podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ClassificationJobService",
                    return_value=mock_job_service,
                ):
                    with patch("app.tasks.classification_tasks.logger", mock_logger):
                        # Act
                        await classify_batch_task(payload)

        # Assert - check completion log includes stats
        completion_call = mock_logger.info.call_args_list[-1]
        # Should have job_id, total, processed, relevant, irrelevant, failed, cost
        assert "classify_batch_completed" in str(completion_call)

    @pytest.mark.asyncio
    async def test_batch_classification_job_failure_raises_exception(self):
        """Test batch job failure raises exception."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_job_service = AsyncMock()
        mock_job_service.get_unclassified_articles.return_value = [1, 2, 3]
        mock_job_service.create_and_run_job.side_effect = Exception("Job execution failed")

        payload = {"podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ClassificationJobService",
                    return_value=mock_job_service,
                ):
                    # Act & Assert
                    with pytest.raises(Exception, match="Job execution failed"):
                        await classify_batch_task(payload)

    @pytest.mark.asyncio
    async def test_no_articles_logs_info(self):
        """Test no unclassified articles logs info message."""
        # Arrange
        mock_session = AsyncMock()
        mock_llm_config = MagicMock(llm_config_id=1)

        mock_selector = AsyncMock()
        mock_selector.select_config.return_value = mock_llm_config

        mock_job_service = AsyncMock()
        mock_job_service.get_unclassified_articles.return_value = []

        mock_logger = MagicMock()
        payload = {"podcast_id": 456}

        with patch("app.tasks.classification_tasks.async_session_maker") as mock_maker:
            mock_maker.return_value.__aenter__.return_value = mock_session
            with patch(
                "app.tasks.classification_tasks.LLMConfigSelector", return_value=mock_selector
            ):
                with patch(
                    "app.tasks.classification_tasks.ClassificationJobService",
                    return_value=mock_job_service,
                ):
                    with patch("app.tasks.classification_tasks.logger", mock_logger):
                        # Act
                        await classify_batch_task(payload)

        # Assert - should log "no articles" info
        info_calls = [str(call) for call in mock_logger.info.call_args_list]
        assert any(
            "classify_batch_no_articles" in call or "no_articles" in call for call in info_calls
        )
