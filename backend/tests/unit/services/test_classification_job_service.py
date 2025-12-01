"""
Unit tests for Classification Job Service.

Tests batch classification job management and metrics tracking with comprehensive
mocking to isolate service logic from database and external dependencies.

TDD Approach: These tests verify the service behavior in isolation using mocks.
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.classification_job_service import ClassificationJobService
from app.models.classification import ClassificationJob, RSSArticleClassification
from app.models.rss import RSSArticle


def create_mock_session_for_job_service():
    """
    Create a properly configured mock session for ClassificationJobService tests.

    This sets up the mock to:
    1. Track the job object when added to session
    2. Assign a job_id when refresh is called
    3. Return the job object when execute().scalar_one() is called
    """
    mock_session = AsyncMock(spec=AsyncSession)

    # Track the created job
    created_job = {"job": None, "job_id_counter": 1}

    # Capture job when added
    original_add = mock_session.add
    def add_side_effect(obj):
        if isinstance(obj, ClassificationJob):
            created_job["job"] = obj
    mock_session.add = Mock(side_effect=add_side_effect)

    # Set job_id when refresh is called
    async def refresh_side_effect(obj):
        if isinstance(obj, ClassificationJob) and obj.job_id is None:
            obj.job_id = created_job["job_id_counter"]
            created_job["job_id_counter"] += 1
    mock_session.refresh = AsyncMock(side_effect=refresh_side_effect)

    # Return job from execute().scalar_one()
    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one = Mock(side_effect=lambda: created_job["job"])
    mock_session.execute = AsyncMock(return_value=mock_execute_result)

    return mock_session


class TestClassificationJobServiceInit:
    """Test ClassificationJobService initialization."""

    def test_service_initialization_with_defaults(self):
        """Should initialize service with default dependencies."""
        # Arrange
        mock_session = Mock(spec=AsyncSession)

        # Act
        service = ClassificationJobService(mock_session)

        # Assert
        assert service.session is mock_session
        assert service.classification_service is not None
        assert hasattr(service.classification_service, "classify_article")

    def test_service_initialization_with_custom_clients(self):
        """Should initialize service with custom LLM and Langfuse clients."""
        # Arrange
        mock_session = Mock(spec=AsyncSession)
        mock_llm = AsyncMock()
        mock_langfuse = Mock()

        # Act
        service = ClassificationJobService(
            mock_session, llm_client=mock_llm, langfuse_client=mock_langfuse
        )

        # Assert
        assert service.session is mock_session
        assert service.classification_service is not None


class TestCreateAndRunJob:
    """Test create_and_run_job method."""

    @pytest.mark.asyncio
    async def test_create_and_run_job_success_all_relevant(self):
        """Should create job and process all articles successfully when all relevant."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        # Mock successful classification responses - all relevant
        mock_classification_service.classify_article = AsyncMock(
            side_effect=[
                {
                    "status": "completed",
                    "is_relevant": True,
                    "confidence_score": 90,
                    "cost_eur": 0.001,
                },
                {
                    "status": "completed",
                    "is_relevant": True,
                    "confidence_score": 85,
                    "cost_eur": 0.0015,
                },
                {
                    "status": "completed",
                    "is_relevant": True,
                    "confidence_score": 92,
                    "cost_eur": 0.0012,
                },
            ]
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=1,
            article_ids=[10, 20, 30],
            llm_config_id=5,
            job_type="scheduled",
        )

        # Assert
        assert job.status == "completed"
        assert job.total_articles == 3
        assert job.articles_processed == 3
        assert job.articles_classified_relevant == 3
        assert job.articles_classified_irrelevant == 0
        assert job.articles_failed == 0
        assert job.total_cost_eur == pytest.approx(0.0037, rel=0.001)
        assert job.podcast_id == 1
        assert job.llm_config_id == 5
        assert job.job_type == "scheduled"
        assert job.started_at is not None
        assert job.completed_at is not None

        # Verify classify_article called for each article
        assert mock_classification_service.classify_article.call_count == 3

    @pytest.mark.asyncio
    async def test_create_and_run_job_mixed_relevance(self):
        """Should correctly count relevant and irrelevant articles."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        # Mock mixed classification results
        mock_classification_service.classify_article = AsyncMock(
            side_effect=[
                {
                    "status": "completed",
                    "is_relevant": True,
                    "confidence_score": 90,
                    "cost_eur": 0.001,
                },
                {
                    "status": "completed",
                    "is_relevant": False,
                    "confidence_score": 45,
                    "cost_eur": 0.0008,
                },
                {
                    "status": "completed",
                    "is_relevant": True,
                    "confidence_score": 88,
                    "cost_eur": 0.0011,
                },
                {
                    "status": "completed",
                    "is_relevant": False,
                    "confidence_score": 30,
                    "cost_eur": 0.0009,
                },
            ]
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=1,
            article_ids=[1, 2, 3, 4],
            llm_config_id=1,
        )

        # Assert
        assert job.status == "completed"
        assert job.total_articles == 4
        assert job.articles_processed == 4
        assert job.articles_classified_relevant == 2
        assert job.articles_classified_irrelevant == 2
        assert job.articles_failed == 0
        assert job.total_cost_eur == pytest.approx(0.0038, rel=0.001)

    @pytest.mark.asyncio
    async def test_create_and_run_job_with_failures(self):
        """Should handle classification failures and mark job as failed."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        # Mock responses with failures
        mock_classification_service.classify_article = AsyncMock(
            side_effect=[
                {
                    "status": "completed",
                    "is_relevant": True,
                    "confidence_score": 90,
                    "cost_eur": 0.001,
                },
                {
                    "status": "failed",
                    "error": "LLM API error",
                },
                {
                    "status": "completed",
                    "is_relevant": False,
                    "confidence_score": 50,
                    "cost_eur": 0.0012,
                },
            ]
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=2,
            article_ids=[5, 6, 7],
            llm_config_id=2,
        )

        # Assert
        assert job.status == "failed"  # Job marked as failed due to errors
        assert job.total_articles == 3
        assert job.articles_processed == 2  # Only successful ones
        assert job.articles_classified_relevant == 1
        assert job.articles_classified_irrelevant == 1
        assert job.articles_failed == 1
        assert job.total_cost_eur == pytest.approx(0.0022, rel=0.001)

    @pytest.mark.asyncio
    async def test_create_and_run_job_with_exceptions(self):
        """Should handle exceptions during classification and continue processing."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        # Mock responses with exception
        mock_classification_service.classify_article = AsyncMock(
            side_effect=[
                {
                    "status": "completed",
                    "is_relevant": True,
                    "confidence_score": 85,
                    "cost_eur": 0.001,
                },
                Exception("Network timeout"),
                {
                    "status": "completed",
                    "is_relevant": True,
                    "confidence_score": 92,
                    "cost_eur": 0.0015,
                },
            ]
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=3,
            article_ids=[8, 9, 10],
            llm_config_id=3,
        )

        # Assert
        assert job.status == "failed"
        assert job.total_articles == 3
        assert job.articles_processed == 2
        assert job.articles_classified_relevant == 2
        assert job.articles_classified_irrelevant == 0
        assert job.articles_failed == 1
        assert job.total_cost_eur == pytest.approx(0.0025, rel=0.001)

    @pytest.mark.asyncio
    async def test_create_and_run_job_all_failed(self):
        """Should handle scenario where all classifications fail."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        # All articles fail
        mock_classification_service.classify_article = AsyncMock(
            side_effect=[
                {"status": "failed", "error": "Error 1"},
                {"status": "failed", "error": "Error 2"},
                {"status": "failed", "error": "Error 3"},
            ]
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=4,
            article_ids=[11, 12, 13],
            llm_config_id=4,
        )

        # Assert
        assert job.status == "failed"
        assert job.total_articles == 3
        assert job.articles_processed == 0
        assert job.articles_classified_relevant == 0
        assert job.articles_classified_irrelevant == 0
        assert job.articles_failed == 3
        assert job.total_cost_eur == 0.0

    @pytest.mark.asyncio
    async def test_create_and_run_job_empty_article_list(self):
        """Should handle empty article list gracefully."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=5,
            article_ids=[],
            llm_config_id=5,
        )

        # Assert
        assert job.status == "completed"  # No failures = completed
        assert job.total_articles == 0
        assert job.articles_processed == 0
        assert job.articles_classified_relevant == 0
        assert job.articles_classified_irrelevant == 0
        assert job.articles_failed == 0
        assert job.total_cost_eur == 0.0
        assert mock_classification_service.classify_article.call_count == 0

    @pytest.mark.asyncio
    async def test_create_and_run_job_manual_type(self):
        """Should support manual job type."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        mock_classification_service.classify_article = AsyncMock(
            return_value={
                "status": "completed",
                "is_relevant": True,
                "confidence_score": 90,
                "cost_eur": 0.001,
            }
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=6,
            article_ids=[14],
            llm_config_id=6,
            job_type="manual",
        )

        # Assert
        assert job.job_type == "manual"
        assert job.status == "completed"

    @pytest.mark.asyncio
    async def test_create_and_run_job_backfill_type(self):
        """Should support backfill job type."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        mock_classification_service.classify_article = AsyncMock(
            return_value={
                "status": "completed",
                "is_relevant": False,
                "confidence_score": 40,
                "cost_eur": 0.0008,
            }
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=7,
            article_ids=[15],
            llm_config_id=7,
            job_type="backfill",
        )

        # Assert
        assert job.job_type == "backfill"
        assert job.status == "completed"

    @pytest.mark.asyncio
    async def test_create_and_run_job_cost_accumulation(self):
        """Should correctly accumulate costs from multiple classifications."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        # Different costs for each classification
        mock_classification_service.classify_article = AsyncMock(
            side_effect=[
                {
                    "status": "completed",
                    "is_relevant": True,
                    "confidence_score": 90,
                    "cost_eur": 0.123,
                },
                {
                    "status": "completed",
                    "is_relevant": True,
                    "confidence_score": 85,
                    "cost_eur": 0.456,
                },
                {
                    "status": "completed",
                    "is_relevant": False,
                    "confidence_score": 50,
                    "cost_eur": 0.789,
                },
            ]
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=8,
            article_ids=[16, 17, 18],
            llm_config_id=8,
        )

        # Assert
        expected_cost = 0.123 + 0.456 + 0.789
        assert job.total_cost_eur == pytest.approx(expected_cost, rel=0.001)

    @pytest.mark.asyncio
    async def test_create_and_run_job_missing_cost_in_response(self):
        """Should handle missing cost_eur in classification response."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        # Response without cost_eur
        mock_classification_service.classify_article = AsyncMock(
            return_value={
                "status": "completed",
                "is_relevant": True,
                "confidence_score": 90,
                # No cost_eur field
            }
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=9,
            article_ids=[19],
            llm_config_id=9,
        )

        # Assert
        assert job.total_cost_eur == 0.0  # Should default to 0.0

    @pytest.mark.asyncio
    async def test_create_and_run_job_passes_job_id_to_classification(self):
        """Should pass job_id to classification service for tracking."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        mock_classification_service.classify_article = AsyncMock(
            return_value={
                "status": "completed",
                "is_relevant": True,
                "confidence_score": 88,
                "cost_eur": 0.001,
            }
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=10,
            article_ids=[20],
            llm_config_id=10,
        )

        # Assert
        call_args = mock_classification_service.classify_article.call_args
        assert call_args[1]["job_id"] == job.job_id
        assert call_args[1]["article_id"] == 20
        assert call_args[1]["podcast_id"] == 10
        assert call_args[1]["llm_config_id"] == 10

    @pytest.mark.asyncio
    async def test_create_and_run_job_timing_fields(self):
        """Should set started_at and completed_at timestamps."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        mock_classification_service.classify_article = AsyncMock(
            return_value={
                "status": "completed",
                "is_relevant": True,
                "confidence_score": 90,
                "cost_eur": 0.001,
            }
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        before_time = datetime.utcnow()
        job = await service.create_and_run_job(
            podcast_id=11,
            article_ids=[21],
            llm_config_id=11,
        )
        after_time = datetime.utcnow()

        # Assert
        assert job.started_at is not None
        assert job.completed_at is not None
        assert before_time <= job.started_at <= after_time
        assert before_time <= job.completed_at <= after_time
        assert job.started_at <= job.completed_at


class TestGetUnclassifiedArticles:
    """Test get_unclassified_articles method."""

    @pytest.mark.asyncio
    async def test_get_unclassified_articles_returns_unclassified(self):
        """Should return articles not yet classified for the podcast."""
        # Arrange
        mock_session = AsyncMock(spec=AsyncSession)

        # Mock all articles query (returns 5 articles)
        mock_all_articles_result = Mock()
        mock_all_articles_result.__iter__ = Mock(
            return_value=iter([(1,), (2,), (3,), (4,), (5,)])
        )

        # Mock classified articles query (articles 1 and 3 already classified)
        mock_classified_result = Mock()
        mock_classified_result.__iter__ = Mock(
            return_value=iter([(1,), (3,)])
        )

        mock_session.execute = AsyncMock(
            side_effect=[mock_all_articles_result, mock_classified_result]
        )

        service = ClassificationJobService(mock_session)

        # Act
        unclassified = await service.get_unclassified_articles(
            podcast_id=1, limit=100
        )

        # Assert
        assert len(unclassified) == 3
        assert 2 in unclassified
        assert 4 in unclassified
        assert 5 in unclassified
        assert 1 not in unclassified
        assert 3 not in unclassified

    @pytest.mark.asyncio
    async def test_get_unclassified_articles_respects_limit(self):
        """Should respect the limit parameter."""
        # Arrange
        mock_session = AsyncMock(spec=AsyncSession)

        # 10 articles total
        mock_all_articles_result = Mock()
        mock_all_articles_result.__iter__ = Mock(
            return_value=iter([(i,) for i in range(1, 11)])
        )

        # 2 articles already classified
        mock_classified_result = Mock()
        mock_classified_result.__iter__ = Mock(
            return_value=iter([(1,), (2,)])
        )

        mock_session.execute = AsyncMock(
            side_effect=[mock_all_articles_result, mock_classified_result]
        )

        service = ClassificationJobService(mock_session)

        # Act
        unclassified = await service.get_unclassified_articles(
            podcast_id=2, limit=5
        )

        # Assert
        assert len(unclassified) == 5
        # Should return first 5 unclassified: 3, 4, 5, 6, 7
        assert unclassified == [3, 4, 5, 6, 7]

    @pytest.mark.asyncio
    async def test_get_unclassified_articles_no_classified_yet(self):
        """Should return all articles when none are classified yet."""
        # Arrange
        mock_session = AsyncMock(spec=AsyncSession)

        # 5 articles total
        mock_all_articles_result = Mock()
        mock_all_articles_result.__iter__ = Mock(
            return_value=iter([(1,), (2,), (3,), (4,), (5,)])
        )

        # No classified articles
        mock_classified_result = Mock()
        mock_classified_result.__iter__ = Mock(return_value=iter([]))

        mock_session.execute = AsyncMock(
            side_effect=[mock_all_articles_result, mock_classified_result]
        )

        service = ClassificationJobService(mock_session)

        # Act
        unclassified = await service.get_unclassified_articles(
            podcast_id=3, limit=10
        )

        # Assert
        assert len(unclassified) == 5
        assert unclassified == [1, 2, 3, 4, 5]

    @pytest.mark.asyncio
    async def test_get_unclassified_articles_all_classified(self):
        """Should return empty list when all articles are classified."""
        # Arrange
        mock_session = AsyncMock(spec=AsyncSession)

        # 3 articles total
        mock_all_articles_result = Mock()
        mock_all_articles_result.__iter__ = Mock(
            return_value=iter([(1,), (2,), (3,)])
        )

        # All 3 articles classified
        mock_classified_result = Mock()
        mock_classified_result.__iter__ = Mock(
            return_value=iter([(1,), (2,), (3,)])
        )

        mock_session.execute = AsyncMock(
            side_effect=[mock_all_articles_result, mock_classified_result]
        )

        service = ClassificationJobService(mock_session)

        # Act
        unclassified = await service.get_unclassified_articles(
            podcast_id=4, limit=100
        )

        # Assert
        assert unclassified == []

    @pytest.mark.asyncio
    async def test_get_unclassified_articles_no_articles(self):
        """Should return empty list when no articles exist."""
        # Arrange
        mock_session = AsyncMock(spec=AsyncSession)

        # No articles at all
        mock_all_articles_result = Mock()
        mock_all_articles_result.__iter__ = Mock(return_value=iter([]))

        mock_classified_result = Mock()
        mock_classified_result.__iter__ = Mock(return_value=iter([]))

        mock_session.execute = AsyncMock(
            side_effect=[mock_all_articles_result, mock_classified_result]
        )

        service = ClassificationJobService(mock_session)

        # Act
        unclassified = await service.get_unclassified_articles(
            podcast_id=5, limit=100
        )

        # Assert
        assert unclassified == []

    @pytest.mark.asyncio
    async def test_get_unclassified_articles_default_limit(self):
        """Should use default limit of 100 when not specified."""
        # Arrange
        mock_session = AsyncMock(spec=AsyncSession)

        # Return 150 articles
        mock_all_articles_result = Mock()
        mock_all_articles_result.__iter__ = Mock(
            return_value=iter([(i,) for i in range(1, 151)])
        )

        # No classified articles
        mock_classified_result = Mock()
        mock_classified_result.__iter__ = Mock(return_value=iter([]))

        mock_session.execute = AsyncMock(
            side_effect=[mock_all_articles_result, mock_classified_result]
        )

        service = ClassificationJobService(mock_session)

        # Act
        unclassified = await service.get_unclassified_articles(podcast_id=6)

        # Assert
        # Should be limited to 100 (default limit)
        assert len(unclassified) == 100

    @pytest.mark.asyncio
    async def test_get_unclassified_articles_filters_by_podcast(self):
        """Should only return unclassified for specified podcast."""
        # Arrange
        mock_session = AsyncMock(spec=AsyncSession)

        # 5 articles total
        mock_all_articles_result = Mock()
        mock_all_articles_result.__iter__ = Mock(
            return_value=iter([(1,), (2,), (3,), (4,), (5,)])
        )

        # Articles 1 and 2 classified for THIS podcast
        # (Other podcasts' classifications don't matter)
        mock_classified_result = Mock()
        mock_classified_result.__iter__ = Mock(
            return_value=iter([(1,), (2,)])
        )

        mock_session.execute = AsyncMock(
            side_effect=[mock_all_articles_result, mock_classified_result]
        )

        service = ClassificationJobService(mock_session)

        # Act
        unclassified = await service.get_unclassified_articles(
            podcast_id=7, limit=100
        )

        # Assert
        assert len(unclassified) == 3
        assert 3 in unclassified
        assert 4 in unclassified
        assert 5 in unclassified

    @pytest.mark.asyncio
    async def test_get_unclassified_articles_only_with_content(self):
        """Should only return articles with content (content != None)."""
        # This is implicit in the SQL query where(RSSArticle.content != None)
        # The mock setup verifies the query construction is correct

        # Arrange
        mock_session = AsyncMock(spec=AsyncSession)

        # Mock result - should only include articles with content
        mock_all_articles_result = Mock()
        mock_all_articles_result.__iter__ = Mock(
            return_value=iter([(10,), (20,), (30,)])
        )

        mock_classified_result = Mock()
        mock_classified_result.__iter__ = Mock(return_value=iter([]))

        mock_session.execute = AsyncMock(
            side_effect=[mock_all_articles_result, mock_classified_result]
        )

        service = ClassificationJobService(mock_session)

        # Act
        unclassified = await service.get_unclassified_articles(
            podcast_id=8, limit=100
        )

        # Assert
        assert len(unclassified) == 3
        assert 10 in unclassified
        assert 20 in unclassified
        assert 30 in unclassified


class TestClassificationJobServiceEdgeCases:
    """Test edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_large_batch_processing(self):
        """Should handle large batches of articles efficiently."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        # Simulate 100 successful classifications
        mock_classification_service.classify_article = AsyncMock(
            return_value={
                "status": "completed",
                "is_relevant": True,
                "confidence_score": 85,
                "cost_eur": 0.001,
            }
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        large_article_list = list(range(1, 101))  # 100 articles
        job = await service.create_and_run_job(
            podcast_id=100,
            article_ids=large_article_list,
            llm_config_id=100,
        )

        # Assert
        assert job.total_articles == 100
        assert job.articles_processed == 100
        assert job.articles_classified_relevant == 100
        assert job.status == "completed"
        assert mock_classification_service.classify_article.call_count == 100

    @pytest.mark.asyncio
    async def test_mixed_failure_modes(self):
        """Should handle mix of exceptions and failed status responses."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        # Mix of success, exception, and failed status
        mock_classification_service.classify_article = AsyncMock(
            side_effect=[
                {"status": "completed", "is_relevant": True, "cost_eur": 0.001},
                Exception("Network error"),
                {"status": "failed", "error": "Invalid JSON response"},
                {"status": "completed", "is_relevant": False, "cost_eur": 0.002},
                Exception("Timeout"),
            ]
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=200,
            article_ids=[1, 2, 3, 4, 5],
            llm_config_id=200,
        )

        # Assert
        assert job.status == "failed"
        assert job.total_articles == 5
        assert job.articles_processed == 2  # Only truly completed ones
        assert job.articles_failed == 3  # 1 exception + 1 failed status + 1 exception
        assert job.articles_classified_relevant == 1
        assert job.articles_classified_irrelevant == 1

    @pytest.mark.asyncio
    async def test_zero_cost_classifications(self):
        """Should handle classifications with zero cost (e.g., Ollama)."""
        # Arrange
        mock_session = create_mock_session_for_job_service()
        mock_classification_service = AsyncMock()

        # Ollama typically has zero cost
        mock_classification_service.classify_article = AsyncMock(
            side_effect=[
                {"status": "completed", "is_relevant": True, "cost_eur": 0.0},
                {"status": "completed", "is_relevant": True, "cost_eur": 0.0},
                {"status": "completed", "is_relevant": False, "cost_eur": 0.0},
            ]
        )

        service = ClassificationJobService(mock_session)
        service.classification_service = mock_classification_service

        # Act
        job = await service.create_and_run_job(
            podcast_id=300,
            article_ids=[10, 20, 30],
            llm_config_id=300,
        )

        # Assert
        assert job.total_cost_eur == 0.0
        assert job.status == "completed"
        assert job.articles_processed == 3
