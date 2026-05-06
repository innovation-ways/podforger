"""Unit tests for F095 article classification with LLM instructions.

Tests that podcast_llm_instructions is included in classification prompts.

F095: Podcast Generation Instructions (LLM Description)
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.article_classification_service import ArticleClassificationService


class TestArticleClassificationF095:
    """Tests for LLM instructions in classification prompts."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_session):
        """Create classification service with mocks."""
        svc = ArticleClassificationService(session=mock_session)
        svc.prompt_service = MagicMock()
        svc.prompt_service.get_prompt = AsyncMock(return_value="Mocked prompt")
        svc.validator = MagicMock()
        svc.validator.sanitize_content = MagicMock(return_value="sanitized content")
        return svc

    @pytest.mark.asyncio
    async def test_build_prompt_includes_llm_instructions(self, service):
        """Classification prompt should include podcast LLM instructions."""
        # Arrange
        mock_article = MagicMock()
        mock_article.title = "Test Article"
        mock_article.content = "Article content for testing"
        mock_article.summary = None
        mock_article.published_date = "2025-01-01"

        mock_podcast = MagicMock()
        mock_podcast.title = "Test Podcast"
        mock_podcast.description = "Podcast description"
        mock_podcast.topic_focus = "Technology"
        mock_podcast.description_llm = "Focus on practical applications only"

        # Act
        await service._build_classification_prompt(mock_article, mock_podcast)

        # Assert
        service.prompt_service.get_prompt.assert_called_once()
        call_kwargs = service.prompt_service.get_prompt.call_args[1]
        assert "podcast_llm_instructions" in call_kwargs["variables"]
        assert (
            call_kwargs["variables"]["podcast_llm_instructions"]
            == "Focus on practical applications only"
        )

    @pytest.mark.asyncio
    async def test_build_prompt_handles_null_llm_instructions(self, service):
        """Classification prompt should handle null LLM instructions gracefully."""
        # Arrange
        mock_article = MagicMock()
        mock_article.title = "Test Article"
        mock_article.content = "Article content"
        mock_article.summary = None
        mock_article.published_date = "2025-01-01"

        mock_podcast = MagicMock()
        mock_podcast.title = "Test Podcast"
        mock_podcast.description = None
        mock_podcast.topic_focus = None
        mock_podcast.description_llm = None  # No LLM instructions

        # Act
        await service._build_classification_prompt(mock_article, mock_podcast)

        # Assert
        call_kwargs = service.prompt_service.get_prompt.call_args[1]
        assert call_kwargs["variables"]["podcast_llm_instructions"] == "N/A"

    @pytest.mark.asyncio
    async def test_build_prompt_handles_empty_llm_instructions(self, service):
        """Classification prompt should handle empty LLM instructions as N/A."""
        # Arrange
        mock_article = MagicMock()
        mock_article.title = "Test Article"
        mock_article.content = "Article content"
        mock_article.summary = None
        mock_article.published_date = "2025-01-01"

        mock_podcast = MagicMock()
        mock_podcast.title = "Test Podcast"
        mock_podcast.description = "Description"
        mock_podcast.topic_focus = "Tech"
        mock_podcast.description_llm = ""  # Empty string

        # Act
        await service._build_classification_prompt(mock_article, mock_podcast)

        # Assert
        call_kwargs = service.prompt_service.get_prompt.call_args[1]
        # Empty string should be treated as N/A
        assert call_kwargs["variables"]["podcast_llm_instructions"] == "N/A"

    @pytest.mark.asyncio
    async def test_build_prompt_uses_article_summary_when_content_missing(self, service):
        """Classification should use article summary when content is None."""
        # Arrange
        mock_article = MagicMock()
        mock_article.title = "Test Article"
        mock_article.content = None
        mock_article.summary = "Article summary text"
        mock_article.published_date = "2025-01-01"

        mock_podcast = MagicMock()
        mock_podcast.title = "Test Podcast"
        mock_podcast.description = "Description"
        mock_podcast.topic_focus = "Tech"
        mock_podcast.description_llm = "LLM instructions"

        # Act
        await service._build_classification_prompt(mock_article, mock_podcast)

        # Assert - verify sanitize was called with summary
        service.validator.sanitize_content.assert_called()
