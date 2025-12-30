"""Unit tests for ArticleSummarizationService (F103).

Tests for article summarization functionality that creates podcast-tailored
summaries during episode generation.

TDD: These tests were written BEFORE the implementation.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestArticleSummarizationService:
    """Test article summarization service."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.get = AsyncMock()
        return session

    @pytest.fixture
    def mock_llm_client(self):
        """Create mock LLM client."""
        client = AsyncMock()
        client.chat_completion = AsyncMock(
            return_value={
                "content": "This is a test summary about the article covering technology trends.",
                "tokens_input": 100,
                "tokens_output": 50,
            }
        )
        return client

    @pytest.fixture
    def mock_podcast(self):
        """Create mock podcast."""
        podcast = MagicMock()
        podcast.podcast_id = 1
        podcast.title = "Tech Daily"
        podcast.description = "A daily tech news podcast"
        podcast.description_llm = "Focus on business impact and technology trends"
        podcast.content_areas = []  # Empty list, not None
        return podcast

    @pytest.fixture
    def mock_article(self):
        """Create mock article."""
        article = MagicMock()
        article.article_id = 1
        article.title = "AI Revolutionizes Healthcare"
        article.content = (
            "Artificial intelligence is transforming healthcare delivery worldwide. "
            "New AI systems can diagnose diseases with higher accuracy than human doctors. "
            "This breakthrough technology is expected to save millions of lives annually."
        )
        article.summary = "AI transforms healthcare"
        article.published_date = "2025-12-30"
        article.rss_source = MagicMock()
        article.rss_source.rss_name = "Tech News Daily"
        return article

    @pytest.fixture
    def mock_classification_no_summary(self):
        """Create mock classification without summary."""
        classification = MagicMock()
        classification.classification_id = 1
        classification.article_id = 1
        classification.podcast_id = 1
        classification.article_summary = None
        return classification

    @pytest.fixture
    def mock_classification_with_summary(self):
        """Create mock classification with existing summary."""
        classification = MagicMock()
        classification.classification_id = 2
        classification.article_id = 2
        classification.podcast_id = 1
        classification.article_summary = "Existing summary from previous run"
        return classification

    @pytest.mark.asyncio
    async def test_summarize_article_success(
        self,
        mock_session,
        mock_llm_client,
        mock_podcast,
        mock_article,
        mock_classification_no_summary,
    ):
        """Test successful article summarization with valid input."""
        from app.services.article_summarization_service import ArticleSummarizationService

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        # Mock the prompt service and config service
        with patch.object(service, "prompt_service") as mock_prompt_service:
            mock_prompt_service.get_prompt = AsyncMock(
                return_value="Summarize this article for the podcast..."
            )

            with patch.object(service, "config_service") as mock_config:
                mock_config.get_config_value = AsyncMock(return_value=1000)

                summary = await service.summarize_article(
                    mock_classification_no_summary, mock_article, mock_podcast
                )

        assert summary is not None
        assert len(summary) > 0
        assert "technology" in summary.lower() or "test summary" in summary.lower()
        mock_llm_client.chat_completion.assert_called_once()

    @pytest.mark.asyncio
    async def test_skip_already_summarized_articles(
        self,
        mock_session,
        mock_llm_client,
        mock_podcast,
        mock_article,
        mock_classification_with_summary,
    ):
        """Test that articles with existing summaries are skipped."""
        from app.services.article_summarization_service import ArticleSummarizationService

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        summary = await service.summarize_article(
            mock_classification_with_summary, mock_article, mock_podcast
        )

        assert summary == "Existing summary from previous run"
        mock_llm_client.chat_completion.assert_not_called()

    @pytest.mark.asyncio
    async def test_summarize_uses_podcast_context(
        self,
        mock_session,
        mock_llm_client,
        mock_podcast,
        mock_article,
        mock_classification_no_summary,
    ):
        """Test that summarization uses podcast description_llm for context."""
        from app.services.article_summarization_service import ArticleSummarizationService

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        with patch.object(service, "prompt_service") as mock_prompt_service:
            mock_prompt_service.get_prompt = AsyncMock(
                return_value="Summarize this article..."
            )

            with patch.object(service, "config_service") as mock_config:
                mock_config.get_config_value = AsyncMock(return_value=1000)

                await service.summarize_article(
                    mock_classification_no_summary, mock_article, mock_podcast
                )

        # Verify prompt service was called with podcast context
        mock_prompt_service.get_prompt.assert_called_once()
        call_kwargs = mock_prompt_service.get_prompt.call_args
        variables = call_kwargs.kwargs.get("variables", {})
        assert variables.get("description_llm") == mock_podcast.description_llm
        assert variables.get("podcast_title") == mock_podcast.title

    @pytest.mark.asyncio
    async def test_summarize_handles_missing_description_llm(
        self,
        mock_session,
        mock_llm_client,
        mock_article,
        mock_classification_no_summary,
    ):
        """Test graceful handling when podcast has no description_llm."""
        from app.services.article_summarization_service import ArticleSummarizationService

        # Create podcast without description_llm
        podcast = MagicMock()
        podcast.podcast_id = 1
        podcast.title = "Tech Podcast"
        podcast.description = "A tech podcast"
        podcast.description_llm = None  # No LLM instructions
        podcast.content_areas = []

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        with patch.object(service, "prompt_service") as mock_prompt_service:
            mock_prompt_service.get_prompt = AsyncMock(
                return_value="Summarize this article..."
            )

            with patch.object(service, "config_service") as mock_config:
                mock_config.get_config_value = AsyncMock(return_value=1000)

                summary = await service.summarize_article(
                    mock_classification_no_summary, mock_article, podcast
                )

        # Should work without error
        assert summary is not None
        # Should use default value for missing description_llm
        call_kwargs = mock_prompt_service.get_prompt.call_args
        variables = call_kwargs.kwargs.get("variables", {})
        assert "No specific guidelines" in variables.get("description_llm", "")

    @pytest.mark.asyncio
    async def test_summarize_includes_source_attribution(
        self,
        mock_session,
        mock_llm_client,
        mock_podcast,
        mock_article,
        mock_classification_no_summary,
    ):
        """Test that source name is included in prompt for attribution."""
        from app.services.article_summarization_service import ArticleSummarizationService

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        with patch.object(service, "prompt_service") as mock_prompt_service:
            mock_prompt_service.get_prompt = AsyncMock(
                return_value="Summarize this article..."
            )

            with patch.object(service, "config_service") as mock_config:
                mock_config.get_config_value = AsyncMock(return_value=1000)

                await service.summarize_article(
                    mock_classification_no_summary, mock_article, mock_podcast
                )

        call_kwargs = mock_prompt_service.get_prompt.call_args
        variables = call_kwargs.kwargs.get("variables", {})
        assert variables.get("source_name") == "Tech News Daily"

    @pytest.mark.asyncio
    async def test_summarize_respects_max_words_config(
        self,
        mock_session,
        mock_llm_client,
        mock_podcast,
        mock_article,
        mock_classification_no_summary,
    ):
        """Test that summary respects max_article_summary_size config."""
        from app.services.article_summarization_service import ArticleSummarizationService

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        with patch.object(service, "prompt_service") as mock_prompt_service:
            mock_prompt_service.get_prompt = AsyncMock(
                return_value="Summarize this article..."
            )

            with patch.object(service, "config_service") as mock_config:
                # Set custom max words
                mock_config.get_config_value = AsyncMock(return_value=500)

                await service.summarize_article(
                    mock_classification_no_summary, mock_article, mock_podcast
                )

        call_kwargs = mock_prompt_service.get_prompt.call_args
        variables = call_kwargs.kwargs.get("variables", {})
        assert variables.get("max_words") == "500"

    @pytest.mark.asyncio
    async def test_summarize_handles_article_without_content(
        self,
        mock_session,
        mock_llm_client,
        mock_podcast,
        mock_classification_no_summary,
    ):
        """Test handling articles with no content (uses summary fallback)."""
        from app.services.article_summarization_service import ArticleSummarizationService

        # Article with no content but has summary
        article = MagicMock()
        article.article_id = 1
        article.title = "Article Title"
        article.content = None  # No content
        article.summary = "This is the RSS summary"  # Has summary
        article.published_date = "2025-12-30"
        article.rss_source = MagicMock()
        article.rss_source.rss_name = "News Source"

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        with patch.object(service, "prompt_service") as mock_prompt_service:
            mock_prompt_service.get_prompt = AsyncMock(
                return_value="Summarize this article..."
            )

            with patch.object(service, "config_service") as mock_config:
                mock_config.get_config_value = AsyncMock(return_value=1000)

                await service.summarize_article(
                    mock_classification_no_summary, article, mock_podcast
                )

        # Should use summary when content is missing
        call_kwargs = mock_prompt_service.get_prompt.call_args
        variables = call_kwargs.kwargs.get("variables", {})
        assert variables.get("article_content") == "This is the RSS summary"


class TestArticleSummarizationServiceBatch:
    """Test batch summarization for episodes."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.get = AsyncMock()
        return session

    @pytest.fixture
    def mock_llm_client(self):
        """Create mock LLM client."""
        client = AsyncMock()
        client.chat_completion = AsyncMock(
            return_value={
                "content": "Generated summary for article",
                "tokens_input": 100,
                "tokens_output": 50,
            }
        )
        return client

    @pytest.fixture
    def mock_podcast(self):
        """Create mock podcast."""
        podcast = MagicMock()
        podcast.podcast_id = 1
        podcast.title = "Test Podcast"
        podcast.description = "Test description"
        podcast.description_llm = "Test guidelines"
        podcast.content_areas = []
        return podcast

    @pytest.mark.asyncio
    async def test_summarize_articles_for_episode_success(
        self, mock_session, mock_llm_client, mock_podcast
    ):
        """Test batch summarization for all articles in an episode."""
        from app.services.article_summarization_service import ArticleSummarizationService

        # Create mock episode articles
        mock_articles = []
        for i in range(3):
            ea = MagicMock()
            ea.article = MagicMock()
            ea.article.article_id = i + 1
            ea.article.title = f"Article {i + 1}"
            ea.article.content = f"Content for article {i + 1}"
            ea.article.summary = f"Summary {i + 1}"
            ea.article.published_date = "2025-12-30"
            ea.article.rss_source = MagicMock()
            ea.article.rss_source.rss_name = "Source"
            mock_articles.append(ea)

        # Mock execute to return episode articles
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_articles
        mock_session.execute.return_value = mock_result

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        # Mock classification lookup - return fresh mock each time to avoid state sharing
        async def mock_get_class(article_id, podcast_id):
            classification = MagicMock()
            classification.article_summary = None
            return classification

        with patch.object(
            service, "_get_classification", side_effect=mock_get_class
        ):
            with patch.object(service, "prompt_service") as mock_prompt_service:
                mock_prompt_service.get_prompt = AsyncMock(return_value="Prompt")

                with patch.object(service, "config_service") as mock_config:
                    mock_config.get_config_value = AsyncMock(return_value=1000)

                    result = await service.summarize_articles_for_episode(
                        episode_id=1, podcast=mock_podcast
                    )

        assert result["summary_count"] == 3
        assert result["skipped_count"] == 0

    @pytest.mark.asyncio
    async def test_summarize_articles_skips_already_summarized(
        self, mock_session, mock_llm_client, mock_podcast
    ):
        """Test that batch summarization skips articles with existing summaries."""
        from app.services.article_summarization_service import ArticleSummarizationService

        # Create mock episode articles - 2 without summary, 1 with summary
        mock_articles = []
        for i in range(3):
            ea = MagicMock()
            ea.article = MagicMock()
            ea.article.article_id = i + 1
            ea.article.title = f"Article {i + 1}"
            ea.article.content = f"Content for article {i + 1}"
            ea.article.summary = f"Summary {i + 1}"
            ea.article.published_date = "2025-12-30"
            ea.article.rss_source = MagicMock()
            ea.article.rss_source.rss_name = "Source"
            mock_articles.append(ea)

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = mock_articles
        mock_session.execute.return_value = mock_result

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        # Return classification - first two without summary, third with summary
        call_count = 0

        async def mock_get_class(article_id, podcast_id):
            nonlocal call_count
            call_count += 1
            classification = MagicMock()
            classification.article_summary = (
                "Existing summary" if call_count == 3 else None
            )
            return classification

        with patch.object(service, "_get_classification", side_effect=mock_get_class):
            with patch.object(service, "prompt_service") as mock_prompt_service:
                mock_prompt_service.get_prompt = AsyncMock(return_value="Prompt")

                with patch.object(service, "config_service") as mock_config:
                    mock_config.get_config_value = AsyncMock(return_value=1000)

                    result = await service.summarize_articles_for_episode(
                        episode_id=1, podcast=mock_podcast
                    )

        assert result["summary_count"] == 2
        assert result["skipped_count"] == 1
