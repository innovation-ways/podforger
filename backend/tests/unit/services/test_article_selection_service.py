"""Unit tests for ArticleSelectionService.

Tests article selection for episodes based on composite scoring.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta, timezone

from app.services.article_selection_service import ArticleSelectionService
from app.models.classification import RSSArticleClassification
from app.models.rss import RSSArticle


class TestArticleSelectionService:
    """Tests for ArticleSelectionService."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        session.get = AsyncMock()
        return session

    @pytest.fixture
    def mock_classification(self):
        """Create mock RSSArticleClassification."""
        classification = MagicMock(spec=RSSArticleClassification)
        classification.article_id = 1
        classification.podcast_id = 1
        classification.is_relevant = True
        classification.confidence_score = 85
        classification.status = "completed"
        classification.extracted_topics = ["AI", "Technology"]
        return classification

    @pytest.fixture
    def mock_article(self):
        """Create mock RSSArticle."""
        article = MagicMock(spec=RSSArticle)
        article.article_id = 1
        article.published_date = datetime.now(timezone.utc) - timedelta(hours=12)
        return article

    @pytest.fixture
    def service(self, mock_session):
        """Create ArticleSelectionService instance."""
        return ArticleSelectionService(mock_session)

    @pytest.mark.asyncio
    async def test_select_articles_for_episode_returns_articles(
        self, service, mock_session, mock_classification
    ):
        """Test select_articles_for_episode returns scored articles."""
        # Arrange
        classifications = [mock_classification]
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = classifications
        mock_session.execute.return_value = mock_result

        # Mock article retrieval for scoring
        mock_article = MagicMock()
        mock_article.published_date = datetime.now(timezone.utc) - timedelta(hours=6)
        mock_session.get.return_value = mock_article

        # Patch metrics and langfuse
        with patch("app.services.article_selection_service.article_selection_duration"):
            with patch("app.services.article_selection_service.article_composite_score"):
                with patch("app.services.article_selection_service.langfuse_client"):
                    # Act
                    result = await service.select_articles_for_episode(
                        podcast_id=1,
                        target_article_count=5,
                    )

        # Assert
        assert len(result) == 1
        assert result[0] == mock_classification

    @pytest.mark.asyncio
    async def test_select_articles_for_episode_returns_empty_when_no_candidates(
        self, service, mock_session
    ):
        """Test select_articles_for_episode returns empty list when no candidates."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        with patch("app.services.article_selection_service.article_selection_duration"):
            with patch("app.services.article_selection_service.langfuse_client"):
                # Act
                result = await service.select_articles_for_episode(
                    podcast_id=1,
                    target_article_count=5,
                )

        # Assert
        assert result == []

    @pytest.mark.asyncio
    async def test_select_articles_for_episode_respects_target_count(self, service, mock_session):
        """Test select_articles_for_episode respects target article count."""
        # Arrange - create 10 classifications
        classifications = []
        for i in range(10):
            c = MagicMock(spec=RSSArticleClassification)
            c.article_id = i
            c.podcast_id = 1
            c.confidence_score = 90 - i  # Descending confidence
            c.extracted_topics = [f"Topic{i}"]
            classifications.append(c)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = classifications
        mock_session.execute.return_value = mock_result

        # Mock article retrieval
        mock_article = MagicMock()
        mock_article.published_date = datetime.now(timezone.utc) - timedelta(hours=2)
        mock_session.get.return_value = mock_article

        with patch("app.services.article_selection_service.article_selection_duration"):
            with patch("app.services.article_selection_service.article_composite_score"):
                with patch("app.services.article_selection_service.article_relevance_score"):
                    with patch("app.services.article_selection_service.article_freshness_score"):
                        with patch(
                            "app.services.article_selection_service.article_diversity_score"
                        ):
                            with patch("app.services.article_selection_service.langfuse_client"):
                                # Act
                                result = await service.select_articles_for_episode(
                                    podcast_id=1,
                                    target_article_count=3,
                                )

        # Assert - should return at most 3 articles
        assert len(result) <= 3

    @pytest.mark.asyncio
    async def test_calculate_article_score_with_recent_article(
        self, service, mock_session, mock_classification
    ):
        """Test _calculate_article_score gives high freshness to recent articles."""
        # Arrange - article published 1 hour ago
        mock_article = MagicMock()
        mock_article.published_date = datetime.now(timezone.utc) - timedelta(hours=1)
        mock_session.get.return_value = mock_article

        mock_classification.confidence_score = 80
        mock_classification.extracted_topics = None

        with patch("app.services.article_selection_service.article_relevance_score"):
            with patch("app.services.article_selection_service.article_freshness_score"):
                with patch("app.services.article_selection_service.article_diversity_score"):
                    # Act
                    score = await service._calculate_article_score(
                        article=mock_classification,
                        max_age_days=7,
                        diversity_weight=0.2,
                        selected_topics=set(),
                    )

        # Assert - score should be relatively high (freshness near 100 + relevance 80)
        # With 20% diversity weight: (80 + ~99) * 0.8 + 0 * 0.2 = ~143
        assert score > 100  # Combined score should be high

    @pytest.mark.asyncio
    async def test_calculate_article_score_with_old_article(
        self, service, mock_session, mock_classification
    ):
        """Test _calculate_article_score gives low freshness to old articles."""
        # Arrange - article published 6 days ago
        mock_article = MagicMock()
        mock_article.published_date = datetime.now(timezone.utc) - timedelta(days=6)
        mock_session.get.return_value = mock_article

        mock_classification.confidence_score = 80
        mock_classification.extracted_topics = None

        with patch("app.services.article_selection_service.article_relevance_score"):
            with patch("app.services.article_selection_service.article_freshness_score"):
                with patch("app.services.article_selection_service.article_diversity_score"):
                    # Act
                    score = await service._calculate_article_score(
                        article=mock_classification,
                        max_age_days=7,
                        diversity_weight=0.2,
                        selected_topics=set(),
                    )

        # Assert - score should be lower due to age
        # Freshness ~ (100 - (144/168 * 100)) ~ 14
        # Score = (80 + 14) * 0.8 = 75.2
        assert score < 100

    @pytest.mark.asyncio
    async def test_calculate_article_score_returns_zero_for_missing_article(
        self, service, mock_session, mock_classification
    ):
        """Test _calculate_article_score returns 0 for missing article."""
        # Arrange
        mock_session.get.return_value = None

        # Act
        score = await service._calculate_article_score(
            article=mock_classification,
            max_age_days=7,
            diversity_weight=0.2,
            selected_topics=set(),
        )

        # Assert
        assert score == 0.0

    @pytest.mark.asyncio
    async def test_calculate_article_score_with_diversity(
        self, service, mock_session, mock_classification
    ):
        """Test _calculate_article_score considers topic diversity."""
        # Arrange
        mock_article = MagicMock()
        mock_article.published_date = datetime.now(timezone.utc) - timedelta(hours=2)
        mock_session.get.return_value = mock_article

        mock_classification.confidence_score = 80
        mock_classification.extracted_topics = ["AI", "Robotics", "ML"]

        # Already selected topics
        selected_topics = {"AI"}  # 1 of 3 topics already selected

        with patch("app.services.article_selection_service.article_relevance_score"):
            with patch("app.services.article_selection_service.article_freshness_score"):
                with patch("app.services.article_selection_service.article_diversity_score"):
                    # Act
                    score = await service._calculate_article_score(
                        article=mock_classification,
                        max_age_days=7,
                        diversity_weight=0.3,
                        selected_topics=selected_topics,
                    )

        # Assert - diversity score = (2 unique / 3 total) * 100 = 66.67
        assert score > 0

    def test_calculate_target_article_count_default(self, service):
        """Test calculate_target_article_count with default parameters."""
        # Act
        count = service.calculate_target_article_count(
            target_duration_minutes=10,
        )

        # Assert - 10 minutes / 2 minutes per article = 5 articles
        assert count == 5

    def test_calculate_target_article_count_custom_duration(self, service):
        """Test calculate_target_article_count with custom duration."""
        # Act
        count = service.calculate_target_article_count(
            target_duration_minutes=20,
            avg_article_duration_minutes=4.0,
        )

        # Assert - 20 minutes / 4 minutes per article = 5 articles
        assert count == 5

    def test_calculate_target_article_count_minimum_one(self, service):
        """Test calculate_target_article_count returns at least 1."""
        # Act
        count = service.calculate_target_article_count(
            target_duration_minutes=1,
            avg_article_duration_minutes=5.0,
        )

        # Assert - should return at least 1
        assert count == 1

    def test_calculate_target_article_count_rounds_result(self, service):
        """Test calculate_target_article_count rounds the result."""
        # Act
        count = service.calculate_target_article_count(
            target_duration_minutes=7,
            avg_article_duration_minutes=2.0,
        )

        # Assert - 7/2 = 3.5, rounded to 4
        assert count == 4

    @pytest.mark.asyncio
    async def test_get_episode_articles(self, service, mock_session, mock_classification):
        """Test get_episode_articles returns articles for episode."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_classification]
        mock_session.execute.return_value = mock_result

        # Act
        result = await service.get_episode_articles(episode_id=1)

        # Assert
        assert len(result) == 1
        assert result[0] == mock_classification

    @pytest.mark.asyncio
    async def test_select_articles_alias_method(self, service, mock_session):
        """Test select_articles maps to select_articles_for_episode."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        with patch("app.services.article_selection_service.article_selection_duration"):
            with patch("app.services.article_selection_service.langfuse_client"):
                # Act
                result = await service.select_articles(
                    podcast_id=1,
                    min_articles=5,
                    max_articles=15,
                )

        # Assert
        assert result == []
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_select_articles_calculates_target_from_range(self, service, mock_session):
        """Test select_articles calculates target from min/max range."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        with patch("app.services.article_selection_service.article_selection_duration"):
            with patch("app.services.article_selection_service.langfuse_client"):
                # Act - min=3, max=20, should use min(max, 15) = 15, max(3, 15) = 15
                result = await service.select_articles(
                    podcast_id=1,
                    min_articles=3,
                    max_articles=20,
                )

        # Assert
        assert result == []

    @pytest.mark.asyncio
    async def test_select_articles_for_episode_updates_selected_topics(self, service, mock_session):
        """Test select_articles_for_episode updates topics as articles are selected."""
        # Arrange
        c1 = MagicMock(spec=RSSArticleClassification)
        c1.article_id = 1
        c1.podcast_id = 1
        c1.confidence_score = 95
        c1.extracted_topics = ["AI", "ML"]

        c2 = MagicMock(spec=RSSArticleClassification)
        c2.article_id = 2
        c2.podcast_id = 1
        c2.confidence_score = 90
        c2.extracted_topics = ["Robotics"]

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [c1, c2]
        mock_session.execute.return_value = mock_result

        mock_article = MagicMock()
        mock_article.published_date = datetime.now(timezone.utc) - timedelta(hours=1)
        mock_session.get.return_value = mock_article

        with patch("app.services.article_selection_service.article_selection_duration"):
            with patch("app.services.article_selection_service.article_composite_score"):
                with patch("app.services.article_selection_service.article_relevance_score"):
                    with patch("app.services.article_selection_service.article_freshness_score"):
                        with patch(
                            "app.services.article_selection_service.article_diversity_score"
                        ):
                            with patch("app.services.article_selection_service.langfuse_client"):
                                # Act
                                result = await service.select_articles_for_episode(
                                    podcast_id=1,
                                    target_article_count=5,
                                )

        # Assert - both articles should be selected
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_select_articles_for_episode_tracks_metrics(
        self, service, mock_session, mock_classification
    ):
        """Test select_articles_for_episode tracks Prometheus metrics."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_classification]
        mock_session.execute.return_value = mock_result

        mock_article = MagicMock()
        mock_article.published_date = datetime.now(timezone.utc) - timedelta(hours=1)
        mock_session.get.return_value = mock_article

        with patch(
            "app.services.article_selection_service.article_selection_duration"
        ) as mock_duration:
            with patch(
                "app.services.article_selection_service.article_composite_score"
            ) as mock_composite:
                with patch("app.services.article_selection_service.article_relevance_score"):
                    with patch("app.services.article_selection_service.article_freshness_score"):
                        with patch(
                            "app.services.article_selection_service.article_diversity_score"
                        ):
                            with patch("app.services.article_selection_service.langfuse_client"):
                                # Act
                                await service.select_articles_for_episode(
                                    podcast_id=1,
                                    target_article_count=5,
                                )

        # Assert - metrics should be tracked
        mock_duration.labels.assert_called()
        mock_composite.labels.assert_called()
