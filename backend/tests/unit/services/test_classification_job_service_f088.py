"""
Unit tests for ClassificationJobService F088 Enhancements.

Tests the new get_unclassified_articles_for_podcast method that filters articles
by podcast content areas for integrated classification during episode generation.

TDD Approach: RED phase - these tests should FAIL until implementation is complete.
"""

import pytest
from datetime import datetime, timedelta, UTC
from unittest.mock import AsyncMock, Mock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.classification_job_service import ClassificationJobService
from app.models.classification import ClassificationJob


def create_mock_session():
    """Create a properly configured mock session."""
    return AsyncMock(spec=AsyncSession)


class TestGetUnclassifiedArticlesForPodcast:
    """Test get_unclassified_articles_for_podcast method (F088)."""

    @pytest.mark.asyncio
    async def test_returns_unclassified_articles_for_podcast_content_areas(self):
        """Should return articles from RSS sources linked to podcast's content areas."""
        # Arrange
        mock_session = create_mock_session()
        
        # Mock the query result - articles from content area linked RSS sources
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([(1,), (2,), (3,), (4,), (5,)]))
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.get_unclassified_articles_for_podcast(
            podcast_id=1,
            limit=50
        )
        
        # Assert
        assert len(result) == 5
        assert result == [1, 2, 3, 4, 5]

    @pytest.mark.asyncio
    async def test_excludes_already_classified_articles(self):
        """Should not return articles already classified for the podcast."""
        # Arrange
        mock_session = create_mock_session()
        
        # First query returns articles from content areas
        # Second query returns classified article IDs
        mock_all_result = Mock()
        mock_all_result.__iter__ = Mock(return_value=iter([(1,), (2,), (3,), (4,), (5,)]))
        
        mock_classified_result = Mock()
        mock_classified_result.__iter__ = Mock(return_value=iter([(1,), (3,)]))
        
        mock_session.execute = AsyncMock(
            side_effect=[mock_all_result, mock_classified_result]
        )
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.get_unclassified_articles_for_podcast(
            podcast_id=1,
            limit=50
        )
        
        # Assert
        assert len(result) == 3
        assert 1 not in result
        assert 3 not in result
        assert 2 in result
        assert 4 in result
        assert 5 in result

    @pytest.mark.asyncio
    async def test_respects_limit_parameter(self):
        """Should limit the number of returned articles."""
        # Arrange
        mock_session = create_mock_session()
        
        # Return 10 articles but request limit of 3
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([(i,) for i in range(1, 11)]))
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.get_unclassified_articles_for_podcast(
            podcast_id=1,
            limit=3
        )
        
        # Assert
        assert len(result) <= 3

    @pytest.mark.asyncio
    async def test_filters_articles_by_max_age(self):
        """Should only return articles within max_age_days."""
        # Arrange
        mock_session = create_mock_session()
        
        # Mock recent articles only
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([(10,), (20,), (30,)]))
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.get_unclassified_articles_for_podcast(
            podcast_id=1,
            limit=50,
            max_age_days=7
        )
        
        # Assert
        assert len(result) == 3
        # The SQL query should filter by published_at >= NOW() - max_age_days

    @pytest.mark.asyncio
    async def test_returns_empty_list_when_no_content_areas(self):
        """Should return empty list if podcast has no content areas."""
        # Arrange
        mock_session = create_mock_session()
        
        # Empty result - no articles found
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.get_unclassified_articles_for_podcast(
            podcast_id=999,  # Podcast with no content areas
            limit=50
        )
        
        # Assert
        assert result == []

    @pytest.mark.asyncio
    async def test_returns_empty_list_when_all_articles_classified(self):
        """Should return empty list if all articles are already classified."""
        # Arrange
        mock_session = create_mock_session()
        
        # All articles are classified
        mock_all_result = Mock()
        mock_all_result.__iter__ = Mock(return_value=iter([(1,), (2,), (3,)]))
        
        mock_classified_result = Mock()
        mock_classified_result.__iter__ = Mock(return_value=iter([(1,), (2,), (3,)]))
        
        mock_session.execute = AsyncMock(
            side_effect=[mock_all_result, mock_classified_result]
        )
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.get_unclassified_articles_for_podcast(
            podcast_id=1,
            limit=50
        )
        
        # Assert
        assert result == []

    @pytest.mark.asyncio
    async def test_only_returns_articles_with_content(self):
        """Should only return articles that have content (not null)."""
        # Arrange
        mock_session = create_mock_session()
        
        # Only articles with content
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([(5,), (10,), (15,)]))
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.get_unclassified_articles_for_podcast(
            podcast_id=1,
            limit=50
        )
        
        # Assert - the query should have content IS NOT NULL filter
        assert len(result) == 3

    @pytest.mark.asyncio
    async def test_uses_default_limit_when_not_specified(self):
        """Should use default limit of 50 when not provided."""
        # Arrange
        mock_session = create_mock_session()
        
        # Return more than 50 articles
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([(i,) for i in range(1, 61)]))
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.get_unclassified_articles_for_podcast(podcast_id=1)
        
        # Assert
        # Default limit should be applied
        assert len(result) <= 50

    @pytest.mark.asyncio
    async def test_uses_default_max_age_when_not_specified(self):
        """Should use default max_age_days of 7 when not provided."""
        # Arrange
        mock_session = create_mock_session()
        
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([(1,), (2,)]))
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.get_unclassified_articles_for_podcast(podcast_id=1)
        
        # Assert
        assert len(result) == 2
        # The query should use default 7 days max age


class TestGetRelevantArticleCount:
    """Test get_relevant_article_count method (F088)."""

    @pytest.mark.asyncio
    async def test_returns_count_of_relevant_classified_articles(self):
        """Should return count of articles classified as relevant for podcast."""
        # Arrange
        mock_session = create_mock_session()
        
        mock_result = Mock()
        mock_scalar_result = Mock()
        mock_scalar_result.scalar_one.return_value = 15
        mock_session.execute = AsyncMock(return_value=mock_scalar_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        count = await service.get_relevant_article_count(podcast_id=1)
        
        # Assert
        assert count == 15

    @pytest.mark.asyncio
    async def test_returns_zero_when_no_relevant_articles(self):
        """Should return 0 when no articles are classified as relevant."""
        # Arrange
        mock_session = create_mock_session()
        
        mock_scalar_result = Mock()
        mock_scalar_result.scalar_one.return_value = 0
        mock_session.execute = AsyncMock(return_value=mock_scalar_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        count = await service.get_relevant_article_count(podcast_id=999)
        
        # Assert
        assert count == 0

    @pytest.mark.asyncio
    async def test_respects_max_age_days_parameter(self):
        """Should only count relevant articles within max_age_days."""
        # Arrange
        mock_session = create_mock_session()
        
        mock_scalar_result = Mock()
        mock_scalar_result.scalar_one.return_value = 5
        mock_session.execute = AsyncMock(return_value=mock_scalar_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        count = await service.get_relevant_article_count(
            podcast_id=1,
            max_age_days=3
        )
        
        # Assert
        assert count == 5


class TestEnsureMinimumRelevantArticles:
    """Test ensure_minimum_relevant_articles method (F088)."""

    @pytest.mark.asyncio
    async def test_returns_true_when_enough_relevant_articles(self):
        """Should return True when enough relevant articles exist."""
        # Arrange
        mock_session = create_mock_session()
        
        # Mock get_relevant_article_count to return 5
        mock_scalar_result = Mock()
        mock_scalar_result.scalar_one.return_value = 5
        mock_session.execute = AsyncMock(return_value=mock_scalar_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.ensure_minimum_relevant_articles(
            podcast_id=1,
            min_count=3
        )
        
        # Assert
        assert result is True

    @pytest.mark.asyncio
    async def test_returns_false_when_not_enough_relevant_articles(self):
        """Should return False when not enough relevant articles exist."""
        # Arrange
        mock_session = create_mock_session()
        
        # Mock get_relevant_article_count to return only 2
        mock_scalar_result = Mock()
        mock_scalar_result.scalar_one.return_value = 2
        mock_session.execute = AsyncMock(return_value=mock_scalar_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.ensure_minimum_relevant_articles(
            podcast_id=1,
            min_count=3
        )
        
        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_returns_true_when_exactly_minimum_articles(self):
        """Should return True when exactly the minimum number exists."""
        # Arrange
        mock_session = create_mock_session()
        
        mock_scalar_result = Mock()
        mock_scalar_result.scalar_one.return_value = 3
        mock_session.execute = AsyncMock(return_value=mock_scalar_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.ensure_minimum_relevant_articles(
            podcast_id=1,
            min_count=3
        )
        
        # Assert
        assert result is True


class TestClassifyUnclassifiedForPodcast:
    """Test classify_unclassified_for_podcast method (F088)."""

    @pytest.mark.asyncio
    async def test_classifies_unclassified_articles_for_podcast(self):
        """Should classify all unclassified articles for a podcast."""
        # Arrange
        mock_session = create_mock_session()
        
        # Mock get_unclassified_articles_for_podcast to return 3 articles
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([(10,), (20,), (30,)]))
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        service = ClassificationJobService(mock_session)
        
        # Mock classification service
        mock_classification_service = AsyncMock()
        mock_classification_service.classify_article = AsyncMock(
            return_value={
                "status": "completed",
                "is_relevant": True,
                "confidence_score": 85,
                "cost_eur": 0.001,
            }
        )
        service.classification_service = mock_classification_service
        
        # Mock job creation
        with patch.object(service, 'create_and_run_job', new_callable=AsyncMock) as mock_create_job:
            mock_job = Mock()
            mock_job.status = "completed"
            mock_job.articles_classified_relevant = 3
            mock_job.articles_classified_irrelevant = 0
            mock_job.total_articles = 3
            mock_create_job.return_value = mock_job
            
            # Act
            result = await service.classify_unclassified_for_podcast(
                podcast_id=1,
                llm_config_id=5
            )
            
            # Assert
            assert result["status"] == "completed"
            assert result["relevant_count"] == 3

    @pytest.mark.asyncio
    async def test_skips_classification_when_no_unclassified_articles(self):
        """Should skip classification when all articles are already classified."""
        # Arrange
        mock_session = create_mock_session()
        
        # Mock empty unclassified result
        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        service = ClassificationJobService(mock_session)
        
        # Act
        result = await service.classify_unclassified_for_podcast(
            podcast_id=1,
            llm_config_id=5
        )
        
        # Assert
        assert result["status"] == "skipped"
        assert result["message"] == "No unclassified articles found"

    @pytest.mark.asyncio
    async def test_respects_limit_parameter(self):
        """Should respect the limit parameter for classification batch."""
        # Arrange
        mock_session = create_mock_session()
        service = ClassificationJobService(mock_session)
        
        # Mock to verify limit is passed correctly
        with patch.object(service, 'get_unclassified_articles_for_podcast', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = []
            
            # Act
            await service.classify_unclassified_for_podcast(
                podcast_id=1,
                llm_config_id=5,
                limit=25
            )
            
            # Assert
            mock_get.assert_called_once()
            assert mock_get.call_args[1]['limit'] == 25
