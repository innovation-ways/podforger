"""
Unit tests for EpisodeService F088 Enhancements.

Tests the new ensure_classified_articles method that integrates classification
into the episode generation workflow.

TDD Approach: GREEN phase - these tests verify the implementation.
"""

import sys
import pytest
from datetime import datetime, UTC
from unittest.mock import AsyncMock, Mock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import InsufficientArticlesError


# Patch storage factory before importing EpisodeService to avoid /output permission errors
_storage_patcher = patch('app.services.storage_factory.create_storage_service', return_value=MagicMock())
_storage_patcher.start()

from app.services.episode_service import EpisodeService

# Clean up patcher after module load (individual tests will re-mock as needed)
_storage_patcher.stop()


@pytest.fixture(autouse=True)
def mock_storage_factory():
    """Mock storage factory to avoid creating /output directory."""
    with patch('app.services.episode_service.create_storage_service') as mock:
        mock.return_value = MagicMock()
        yield mock


def create_mock_session():
    """Create a properly configured mock session."""
    return AsyncMock(spec=AsyncSession)


def create_mock_podcast(
    podcast_id: int = 1,
    include_news: bool = True,
    has_content_areas: bool = True
) -> Mock:
    """Create a mock podcast for testing."""
    mock_podcast = Mock()
    mock_podcast.podcast_id = podcast_id
    mock_podcast.title = f"Test Podcast {podcast_id}"

    # segment_mix is a JSONB field
    mock_podcast.segment_mix = {"include_news": include_news}

    # Content areas relationship
    if has_content_areas:
        mock_content_area = Mock()
        mock_content_area.content_area_id = 1
        mock_content_area.name = "Technology"
        mock_podcast.content_areas = [mock_content_area]
    else:
        mock_podcast.content_areas = []

    return mock_podcast


class TestEnsureClassifiedArticles:
    """Test ensure_classified_articles method (F088)."""

    @pytest.mark.asyncio
    async def test_runs_classification_when_news_enabled_and_unclassified_articles(self):
        """Should run classification when podcast has news enabled and unclassified articles exist."""
        # Arrange
        mock_session = create_mock_session()
        mock_podcast = create_mock_podcast(include_news=True)

        service = EpisodeService(mock_session)

        # Patch where the import happens (inside the method)
        with patch('app.services.classification_job_service.ClassificationJobService') as MockClassService:
            mock_class_service = AsyncMock()
            MockClassService.return_value = mock_class_service

            # Mock unclassified articles exist
            mock_class_service.get_unclassified_articles_for_podcast = AsyncMock(
                return_value=[1, 2, 3, 4, 5]
            )

            # Mock classification runs successfully
            mock_class_service.classify_unclassified_for_podcast = AsyncMock(
                return_value={
                    "status": "completed",
                    "relevant_count": 5,
                    "total_classified": 5
                }
            )

            # Mock enough relevant articles after classification
            mock_class_service.get_relevant_article_count = AsyncMock(return_value=5)

            # Patch get_config_value to return defaults
            with patch('app.services.episode_service.get_config_value', new_callable=AsyncMock) as mock_config:
                mock_config.return_value = 3  # Default min_relevant_articles

                # Act
                result = await service.ensure_classified_articles(
                    podcast=mock_podcast,
                    llm_config_id=1
                )

            # Assert
            assert result["status"] == "completed"
            assert result["classification_ran"] is True
            assert result["relevant_count"] >= 3

    @pytest.mark.asyncio
    async def test_skips_classification_when_news_disabled(self):
        """Should skip classification when podcast.segment_mix.include_news is False."""
        # Arrange
        mock_session = create_mock_session()
        mock_podcast = create_mock_podcast(include_news=False)

        service = EpisodeService(mock_session)

        # Act
        result = await service.ensure_classified_articles(
            podcast=mock_podcast,
            llm_config_id=1
        )

        # Assert
        assert result["status"] == "skipped"
        assert result["reason"] == "news_disabled"
        assert result["classification_ran"] is False

    @pytest.mark.asyncio
    async def test_skips_classification_when_no_content_areas(self):
        """Should skip classification when podcast has no content areas."""
        # Arrange
        mock_session = create_mock_session()
        mock_podcast = create_mock_podcast(has_content_areas=False)

        service = EpisodeService(mock_session)

        # Act
        result = await service.ensure_classified_articles(
            podcast=mock_podcast,
            llm_config_id=1
        )

        # Assert
        assert result["status"] == "skipped"
        assert result["reason"] == "no_content_areas"

    @pytest.mark.asyncio
    async def test_skips_classification_when_all_articles_classified(self):
        """Should skip classification when all articles are already classified."""
        # Arrange
        mock_session = create_mock_session()
        mock_podcast = create_mock_podcast()

        service = EpisodeService(mock_session)

        with patch('app.services.classification_job_service.ClassificationJobService') as MockClassService:
            mock_class_service = AsyncMock()
            MockClassService.return_value = mock_class_service

            # No unclassified articles
            mock_class_service.get_unclassified_articles_for_podcast = AsyncMock(
                return_value=[]
            )

            # Enough relevant articles already exist
            mock_class_service.get_relevant_article_count = AsyncMock(return_value=10)

            with patch('app.services.episode_service.get_config_value', new_callable=AsyncMock) as mock_config:
                mock_config.return_value = 3

                # Act
                result = await service.ensure_classified_articles(
                    podcast=mock_podcast,
                    llm_config_id=1
                )

            # Assert
            assert result["status"] == "completed"
            assert result["classification_ran"] is False
            assert result["relevant_count"] == 10

    @pytest.mark.asyncio
    async def test_raises_error_when_insufficient_relevant_articles(self):
        """Should raise InsufficientArticlesError when not enough relevant articles after classification."""
        # Arrange
        mock_session = create_mock_session()
        mock_podcast = create_mock_podcast()

        service = EpisodeService(mock_session)

        with patch('app.services.classification_job_service.ClassificationJobService') as MockClassService:
            mock_class_service = AsyncMock()
            MockClassService.return_value = mock_class_service

            # Some unclassified articles
            mock_class_service.get_unclassified_articles_for_podcast = AsyncMock(
                return_value=[1, 2]
            )

            # Classification runs but only 1 relevant
            mock_class_service.classify_unclassified_for_podcast = AsyncMock(
                return_value={
                    "status": "completed",
                    "relevant_count": 1,
                    "total_classified": 2
                }
            )

            # Only 1 relevant article total (below minimum of 3)
            mock_class_service.get_relevant_article_count = AsyncMock(return_value=1)

            with patch('app.services.episode_service.get_config_value', new_callable=AsyncMock) as mock_config:
                mock_config.return_value = 50  # Classification limit

                # Act & Assert
                with pytest.raises(InsufficientArticlesError) as exc_info:
                    await service.ensure_classified_articles(
                        podcast=mock_podcast,
                        llm_config_id=1,
                        min_relevant_articles=3
                    )

                assert exc_info.value.required_count == 3
                assert exc_info.value.available_count == 1

    @pytest.mark.asyncio
    async def test_uses_config_for_classification_limit(self):
        """Should use configuration value for classification limit."""
        # Arrange
        mock_session = create_mock_session()
        mock_podcast = create_mock_podcast()

        service = EpisodeService(mock_session)

        with patch('app.services.classification_job_service.ClassificationJobService') as MockClassService:
            mock_class_service = AsyncMock()
            MockClassService.return_value = mock_class_service

            mock_class_service.get_unclassified_articles_for_podcast = AsyncMock(
                return_value=[1, 2, 3]
            )
            mock_class_service.classify_unclassified_for_podcast = AsyncMock(
                return_value={"status": "completed", "relevant_count": 3}
            )
            mock_class_service.get_relevant_article_count = AsyncMock(return_value=3)

            with patch('app.services.episode_service.get_config_value', new_callable=AsyncMock) as mock_config:
                # Return different values for different config keys
                def config_side_effect(db, module, key, default=None):
                    if key == 'default_classification_limit':
                        return 25  # Custom limit from config
                    elif key == 'min_relevant_articles_for_news':
                        return 3  # Matches the relevant_count
                    return default
                mock_config.side_effect = config_side_effect

                # Act
                await service.ensure_classified_articles(
                    podcast=mock_podcast,
                    llm_config_id=1
                )

                # Assert - verify config was called
                mock_config.assert_called()

    @pytest.mark.asyncio
    async def test_uses_config_for_min_relevant_articles(self):
        """Should use configuration value for minimum relevant articles."""
        # Arrange
        mock_session = create_mock_session()
        mock_podcast = create_mock_podcast()

        service = EpisodeService(mock_session)

        with patch('app.services.classification_job_service.ClassificationJobService') as MockClassService:
            mock_class_service = AsyncMock()
            MockClassService.return_value = mock_class_service

            mock_class_service.get_unclassified_articles_for_podcast = AsyncMock(
                return_value=[]
            )
            mock_class_service.get_relevant_article_count = AsyncMock(return_value=5)

            with patch('app.services.episode_service.get_config_value', new_callable=AsyncMock) as mock_config:
                # Config returns 5 as minimum
                mock_config.side_effect = lambda db, module, key, default=None: (
                    5 if key == 'min_relevant_articles_for_news' else default
                )

                # Act
                result = await service.ensure_classified_articles(
                    podcast=mock_podcast,
                    llm_config_id=1
                )

                # Assert
                assert result["status"] == "completed"

    @pytest.mark.asyncio
    async def test_handles_segment_mix_none_gracefully(self):
        """Should handle case where segment_mix is None (use default include_news=True)."""
        # Arrange
        mock_session = create_mock_session()
        mock_podcast = create_mock_podcast()
        mock_podcast.segment_mix = None  # No segment mix defined

        service = EpisodeService(mock_session)

        with patch('app.services.classification_job_service.ClassificationJobService') as MockClassService:
            mock_class_service = AsyncMock()
            MockClassService.return_value = mock_class_service

            mock_class_service.get_unclassified_articles_for_podcast = AsyncMock(
                return_value=[]
            )
            mock_class_service.get_relevant_article_count = AsyncMock(return_value=10)

            with patch('app.services.episode_service.get_config_value', new_callable=AsyncMock) as mock_config:
                mock_config.return_value = 3

                # Act
                result = await service.ensure_classified_articles(
                    podcast=mock_podcast,
                    llm_config_id=1
                )

                # Assert - should default to include_news=True and proceed
                assert result["status"] == "completed"

    @pytest.mark.asyncio
    async def test_handles_classification_job_failure(self):
        """Should handle classification job failure gracefully."""
        # Arrange
        mock_session = create_mock_session()
        mock_podcast = create_mock_podcast()

        service = EpisodeService(mock_session)

        with patch('app.services.classification_job_service.ClassificationJobService') as MockClassService:
            mock_class_service = AsyncMock()
            MockClassService.return_value = mock_class_service

            mock_class_service.get_unclassified_articles_for_podcast = AsyncMock(
                return_value=[1, 2, 3]
            )

            # Classification fails
            mock_class_service.classify_unclassified_for_podcast = AsyncMock(
                return_value={
                    "status": "failed",
                    "error": "LLM service unavailable"
                }
            )

            # Still check relevant count
            mock_class_service.get_relevant_article_count = AsyncMock(return_value=0)

            with patch('app.services.episode_service.get_config_value', new_callable=AsyncMock) as mock_config:
                mock_config.return_value = 50

                # Act & Assert
                with pytest.raises(InsufficientArticlesError):
                    await service.ensure_classified_articles(
                        podcast=mock_podcast,
                        llm_config_id=1,
                        min_relevant_articles=3
                    )


class TestGetLLMConfigForClassification:
    """Test get_llm_config_for_classification method (F088)."""

    @pytest.mark.asyncio
    async def test_returns_classification_llm_config(self):
        """Should return LLM config for article_classification usage context."""
        # Arrange
        mock_session = create_mock_session()

        # Mock the query result - just return the scalar value directly
        mock_result = Mock()
        mock_result.scalar_one_or_none.return_value = 5  # Return config ID directly
        mock_session.execute = AsyncMock(return_value=mock_result)

        service = EpisodeService(mock_session)

        # Act
        config_id = await service.get_llm_config_for_classification()

        # Assert
        assert config_id == 5

    @pytest.mark.asyncio
    async def test_returns_none_when_no_config_available(self):
        """Should return None when no classification LLM config exists."""
        # Arrange
        mock_session = create_mock_session()

        mock_result = Mock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        service = EpisodeService(mock_session)

        # Act
        config_id = await service.get_llm_config_for_classification()

        # Assert
        assert config_id is None
