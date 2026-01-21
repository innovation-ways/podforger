"""Unit tests for ArticleSummarizationService (F103, F112).

Tests for article summarization functionality that creates podcast-tailored
summaries during episode generation.

F112: Added tests for parallel summarization.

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


class TestParallelSummarization:
    """Tests for parallel article summarization (F112)."""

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
        """Create mock LLM client that returns summaries."""
        client = AsyncMock()
        client.chat_completion = AsyncMock(
            return_value={
                "content": "Test summary",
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
    async def test_summarize_articles_parallel_execution(
        self, mock_session, mock_llm_client, mock_podcast
    ):
        """Articles should be summarized in parallel (F112)."""
        import asyncio
        import time

        from app.services.article_summarization_service import ArticleSummarizationService

        # Create mock episode articles - 5 articles needing summarization
        mock_articles = []
        for i in range(5):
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

        # Track call times to verify parallel execution
        call_times = []

        async def mock_chat(*args, **kwargs):
            call_times.append(time.time())
            await asyncio.sleep(0.05)  # Small delay to measure parallelism
            return {
                "content": "Test summary",
                "tokens_input": 100,
                "tokens_output": 50,
            }

        mock_llm_client.chat_completion = mock_chat

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        # Mock classification lookup - all need summarization
        async def mock_get_class(article_id, podcast_id):
            classification = MagicMock()
            classification.article_summary = None
            return classification

        with patch.object(service, "_get_classification", side_effect=mock_get_class):
            with patch.object(service, "prompt_service") as mock_prompt_service:
                mock_prompt_service.get_prompt = AsyncMock(return_value="Prompt")

                with patch.object(service, "config_service") as mock_config:
                    mock_config.get_config_value = AsyncMock(return_value=1000)

                    start_time = time.time()
                    result = await service.summarize_articles_for_episode(
                        episode_id=1, podcast=mock_podcast, max_concurrent=5
                    )
                    duration = time.time() - start_time

        # All 5 should be summarized
        assert result["summary_count"] == 5

        # Verify parallel execution - if sequential would take 5 * 0.05 = 0.25s
        # Parallel should be close to 0.05s (single batch)
        # Allow some margin for test overhead
        assert duration < 0.2, f"Expected parallel execution, but took {duration}s"

    @pytest.mark.asyncio
    async def test_summarize_articles_respects_max_concurrent(
        self, mock_session, mock_llm_client, mock_podcast
    ):
        """max_concurrent parameter limits parallel execution (F112)."""
        import asyncio
        import time

        from app.services.article_summarization_service import ArticleSummarizationService

        # Create 5 articles
        mock_articles = []
        for i in range(5):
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

        # Track concurrent calls
        concurrent_count = 0
        max_concurrent_observed = 0

        async def mock_chat(*args, **kwargs):
            nonlocal concurrent_count, max_concurrent_observed
            concurrent_count += 1
            max_concurrent_observed = max(max_concurrent_observed, concurrent_count)
            await asyncio.sleep(0.05)
            concurrent_count -= 1
            return {
                "content": "Test summary",
                "tokens_input": 100,
                "tokens_output": 50,
            }

        mock_llm_client.chat_completion = mock_chat

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        async def mock_get_class(article_id, podcast_id):
            classification = MagicMock()
            classification.article_summary = None
            return classification

        with patch.object(service, "_get_classification", side_effect=mock_get_class):
            with patch.object(service, "prompt_service") as mock_prompt_service:
                mock_prompt_service.get_prompt = AsyncMock(return_value="Prompt")

                with patch.object(service, "config_service") as mock_config:
                    mock_config.get_config_value = AsyncMock(return_value=1000)

                    await service.summarize_articles_for_episode(
                        episode_id=1, podcast=mock_podcast, max_concurrent=2
                    )

        # Should never exceed max_concurrent=2
        assert max_concurrent_observed <= 2, (
            f"Expected max 2 concurrent, observed {max_concurrent_observed}"
        )

    @pytest.mark.asyncio
    async def test_summarize_articles_handles_partial_failure(
        self, mock_session, mock_llm_client, mock_podcast
    ):
        """Partial failures don't block other articles (F112)."""
        from app.services.article_summarization_service import ArticleSummarizationService

        # Create 5 articles
        mock_articles = []
        for i in range(5):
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

        # Make second call fail
        call_count = 0

        async def sometimes_fail(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 2:
                raise Exception("LLM Error")
            return {
                "content": "Test summary",
                "tokens_input": 100,
                "tokens_output": 50,
            }

        mock_llm_client.chat_completion = sometimes_fail

        service = ArticleSummarizationService(mock_session, mock_llm_client)

        async def mock_get_class(article_id, podcast_id):
            classification = MagicMock()
            classification.article_summary = None
            return classification

        with patch.object(service, "_get_classification", side_effect=mock_get_class):
            with patch.object(service, "prompt_service") as mock_prompt_service:
                mock_prompt_service.get_prompt = AsyncMock(return_value="Prompt")

                with patch.object(service, "config_service") as mock_config:
                    mock_config.get_config_value = AsyncMock(return_value=1000)

                    result = await service.summarize_articles_for_episode(
                        episode_id=1, podcast=mock_podcast, max_concurrent=5
                    )

        # 4 succeed, 1 fails
        assert result["summary_count"] == 4
        assert result.get("error_count", 0) == 1

    @pytest.mark.asyncio
    async def test_summarize_articles_skips_already_summarized(
        self, mock_session, mock_llm_client, mock_podcast
    ):
        """Already summarized articles are skipped (F112)."""
        from app.services.article_summarization_service import ArticleSummarizationService

        # Create 5 articles
        mock_articles = []
        for i in range(5):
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

        # 2 articles already have summaries
        call_count = 0

        async def mock_get_class(article_id, podcast_id):
            nonlocal call_count
            call_count += 1
            classification = MagicMock()
            # First 2 already have summaries
            classification.article_summary = (
                "Existing summary" if call_count <= 2 else None
            )
            return classification

        with patch.object(service, "_get_classification", side_effect=mock_get_class):
            with patch.object(service, "prompt_service") as mock_prompt_service:
                mock_prompt_service.get_prompt = AsyncMock(return_value="Prompt")

                with patch.object(service, "config_service") as mock_config:
                    mock_config.get_config_value = AsyncMock(return_value=1000)

                    result = await service.summarize_articles_for_episode(
                        episode_id=1, podcast=mock_podcast, max_concurrent=5
                    )

        # 3 summarized, 2 skipped
        assert result["summary_count"] == 3
        assert result["skipped_count"] == 2
        # LLM should only be called 3 times
        assert mock_llm_client.chat_completion.call_count == 3

    @pytest.mark.asyncio
    async def test_summarize_articles_uses_llm_config_selector(
        self, mock_session, mock_podcast
    ):
        """Service should use LLM config selector when no client provided (F112)."""
        from app.services.article_summarization_service import ArticleSummarizationService

        # Create 1 article
        ea = MagicMock()
        ea.article = MagicMock()
        ea.article.article_id = 1
        ea.article.title = "Article 1"
        ea.article.content = "Content for article 1"
        ea.article.summary = "Summary 1"
        ea.article.published_date = "2025-12-30"
        ea.article.rss_source = MagicMock()
        ea.article.rss_source.rss_name = "Source"

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [ea]
        mock_session.execute.return_value = mock_result

        # Mock the config selector
        mock_config = MagicMock()
        mock_config.provider_name = "openai_compatible"
        mock_config.model_name = "llama-3.3-70b"
        mock_config.api_key_env_var = "CEREBRAS_API_KEY"
        mock_config.additional_parameters = {
            "base_url": "https://api.cerebras.ai/v1",
            "rate_limit_rpm": 25,
            "provider_name": "cerebras",
        }

        mock_selector_instance = AsyncMock()
        mock_selector_instance.select_config = AsyncMock(return_value=mock_config)

        mock_llm_client = AsyncMock()
        mock_llm_client.chat_completion = AsyncMock(
            return_value={
                "content": "Summary",
                "tokens_input": 100,
                "tokens_output": 50,
            }
        )

        # Patch the lazy imports in the _get_or_create_llm_client method
        with patch(
            "app.services.llm_config_selector.LLMConfigSelector",
            return_value=mock_selector_instance,
        ):
            with patch(
                "app.services.llm_client_factory.create_llm_client",
                return_value=mock_llm_client,
            ) as mock_create:
                service = ArticleSummarizationService(mock_session)  # No client

                async def mock_get_class(article_id, podcast_id):
                    classification = MagicMock()
                    classification.article_summary = None
                    return classification

                with patch.object(
                    service, "_get_classification", side_effect=mock_get_class
                ):
                    with patch.object(service, "prompt_service") as mock_prompt_service:
                        mock_prompt_service.get_prompt = AsyncMock(return_value="Prompt")

                        with patch.object(service, "config_service") as mock_config_svc:
                            mock_config_svc.get_config_value = AsyncMock(
                                return_value=1000
                            )

                            await service.summarize_articles_for_episode(
                                episode_id=1, podcast=mock_podcast, max_concurrent=5
                            )

                # Should have called config selector with correct context
                mock_selector_instance.select_config.assert_called_with(
                    usage_context="article_summarization"
                )
                # Should have created client from config
                mock_create.assert_called_once_with(mock_config)
