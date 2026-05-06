"""Unit tests for ArticleClassificationService.

Tests LLM-based article classification with comprehensive mocking.
"""

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

from app.services.article_classification_service import ArticleClassificationService
from app.models.rss import RSSArticle
from app.models.podcast import Podcast
from app.models.llm import LLMConfiguration
from app.models.classification import RSSArticleClassification


class TestArticleClassificationService:
    """Tests for ArticleClassificationService."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.get = AsyncMock()
        session.scalar = AsyncMock()
        session.add = MagicMock()
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.fixture
    def mock_article(self):
        """Create mock RSSArticle."""
        article = MagicMock(spec=RSSArticle)
        article.article_id = 1
        article.title = "Test Article Title"
        article.content = "This is the article content for testing."
        article.summary = "Article summary"
        article.published_date = datetime.now(timezone.utc)
        return article

    @pytest.fixture
    def mock_podcast(self):
        """Create mock Podcast."""
        podcast = MagicMock(spec=Podcast)
        podcast.podcast_id = 1
        podcast.title = "Test Podcast"
        podcast.description = "A test podcast"
        podcast.topic_focus = "Technology"
        return podcast

    @pytest.fixture
    def mock_llm_config(self):
        """Create mock LLMConfiguration."""
        config = MagicMock(spec=LLMConfiguration)
        config.llm_config_id = 1
        config.provider_name = "ollama"
        config.model_name = "qwen2.5:14b"
        config.temperature = 0.3
        config.max_tokens = 2500
        config.cost_per_1k_input_tokens = 0.0
        config.cost_per_1k_output_tokens = 0.0
        return config

    @pytest.fixture
    def mock_llm_client(self):
        """Create mock LLM client."""
        client = AsyncMock()
        client.chat_completion = AsyncMock(
            return_value={
                "content": json.dumps(
                    {
                        "is_relevant": True,
                        "confidence_score": 85,
                        "reasoning": "Article matches podcast topic",
                        "extracted_topics": ["AI", "Technology"],
                    }
                ),
                "tokens_input": 500,
                "tokens_output": 100,
            }
        )
        return client

    @pytest.fixture
    def service(self, mock_session, mock_llm_client):
        """Create ArticleClassificationService instance."""
        with patch("app.services.article_classification_service.Langfuse") as mock_langfuse:
            mock_langfuse.side_effect = ValueError("Langfuse not configured")
            service = ArticleClassificationService(
                session=mock_session,
                llm_client=mock_llm_client,
            )
        return service

    @pytest.mark.asyncio
    async def test_classify_article_success(
        self,
        service,
        mock_session,
        mock_article,
        mock_podcast,
        mock_llm_config,
    ):
        """Test successful article classification."""
        # Arrange
        mock_session.get.side_effect = [mock_article, mock_podcast, mock_llm_config]
        mock_session.scalar.return_value = None  # No existing classification

        # Mock prompt service
        service.prompt_service.get_prompt = AsyncMock(
            return_value="Classification prompt for article"
        )
        service.validator.validate_article_content = AsyncMock(return_value=True)
        service.validator.sanitize_content = MagicMock(return_value="Sanitized content")

        # Act
        result = await service.classify_article(
            article_id=1,
            podcast_id=1,
            llm_config_id=1,
        )

        # Assert
        assert result["status"] == "completed"
        assert result["is_relevant"] is True
        assert result["confidence_score"] == 85
        assert "extracted_topics" in result
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called()

    @pytest.mark.asyncio
    async def test_classify_article_returns_failed_for_missing_article(
        self, service, mock_session, mock_podcast, mock_llm_config
    ):
        """Test classify_article returns failed when article not found."""
        # Arrange
        mock_session.get.side_effect = [None, mock_podcast, mock_llm_config]

        # Act
        result = await service.classify_article(article_id=999, podcast_id=1, llm_config_id=1)

        # Assert
        assert result["status"] == "failed"
        assert result["error"] == "Resource not found"

    @pytest.mark.asyncio
    async def test_classify_article_returns_failed_for_missing_podcast(
        self, service, mock_session, mock_article, mock_llm_config
    ):
        """Test classify_article returns failed when podcast not found."""
        # Arrange
        mock_session.get.side_effect = [mock_article, None, mock_llm_config]

        # Act
        result = await service.classify_article(article_id=1, podcast_id=999, llm_config_id=1)

        # Assert
        assert result["status"] == "failed"
        assert result["error"] == "Resource not found"

    @pytest.mark.asyncio
    async def test_classify_article_returns_failed_for_missing_llm_config(
        self, service, mock_session, mock_article, mock_podcast
    ):
        """Test classify_article returns failed when LLM config not found."""
        # Arrange
        mock_session.get.side_effect = [mock_article, mock_podcast, None]

        # Act
        result = await service.classify_article(article_id=1, podcast_id=1, llm_config_id=999)

        # Assert
        assert result["status"] == "failed"
        assert result["error"] == "Resource not found"

    @pytest.mark.asyncio
    async def test_classify_article_skips_already_classified(
        self,
        service,
        mock_session,
        mock_article,
        mock_podcast,
        mock_llm_config,
    ):
        """Test classify_article skips already classified articles."""
        # Arrange
        mock_session.get.side_effect = [mock_article, mock_podcast, mock_llm_config]
        existing_classification = MagicMock(spec=RSSArticleClassification)
        mock_session.scalar.return_value = existing_classification

        # Act
        result = await service.classify_article(article_id=1, podcast_id=1, llm_config_id=1)

        # Assert
        assert result["status"] == "skipped"
        assert result["reason"] == "already_classified"

    @pytest.mark.asyncio
    async def test_classify_article_blocks_prompt_injection(
        self,
        service,
        mock_session,
        mock_article,
        mock_podcast,
        mock_llm_config,
    ):
        """Test classify_article blocks prompt injection attempts."""
        # Arrange
        mock_session.get.side_effect = [mock_article, mock_podcast, mock_llm_config]
        mock_session.scalar.return_value = None

        # Mock validator to detect injection
        service.validator.validate_article_content = AsyncMock(return_value=False)

        # Act
        result = await service.classify_article(article_id=1, podcast_id=1, llm_config_id=1)

        # Assert
        assert result["status"] == "failed"
        assert result["error"] == "Prompt injection detected"

    @pytest.mark.asyncio
    async def test_classify_article_handles_llm_error(
        self,
        service,
        mock_session,
        mock_article,
        mock_podcast,
        mock_llm_config,
    ):
        """Test classify_article handles LLM errors gracefully."""
        # Arrange
        mock_session.get.side_effect = [mock_article, mock_podcast, mock_llm_config]
        mock_session.scalar.return_value = None

        service.prompt_service.get_prompt = AsyncMock(return_value="Prompt")
        service.validator.validate_article_content = AsyncMock(return_value=True)
        service.validator.sanitize_content = MagicMock(return_value="Content")

        # Make LLM call fail
        service.llm_client.chat_completion = AsyncMock(side_effect=Exception("LLM API error"))

        # Act
        result = await service.classify_article(article_id=1, podcast_id=1, llm_config_id=1)

        # Assert
        assert result["status"] == "failed"
        assert "LLM API error" in result["error"]

    @pytest.mark.asyncio
    async def test_classify_article_handles_json_parse_error(
        self,
        service,
        mock_session,
        mock_article,
        mock_podcast,
        mock_llm_config,
    ):
        """Test classify_article handles invalid JSON response."""
        # Arrange
        mock_session.get.side_effect = [mock_article, mock_podcast, mock_llm_config]
        mock_session.scalar.return_value = None

        service.prompt_service.get_prompt = AsyncMock(return_value="Prompt")
        service.validator.validate_article_content = AsyncMock(return_value=True)
        service.validator.sanitize_content = MagicMock(return_value="Content")

        # Return invalid JSON
        service.llm_client.chat_completion = AsyncMock(
            return_value={"content": "Not valid JSON", "tokens_input": 100, "tokens_output": 50}
        )

        # Act
        result = await service.classify_article(article_id=1, podcast_id=1, llm_config_id=1)

        # Assert
        assert result["status"] == "failed"

    @pytest.mark.asyncio
    async def test_build_classification_prompt_uses_template_service(
        self, service, mock_article, mock_podcast
    ):
        """Test _build_classification_prompt uses PromptTemplateService."""
        # Arrange
        service.prompt_service.get_prompt = AsyncMock(
            return_value="Generated classification prompt"
        )
        service.validator.sanitize_content = MagicMock(return_value="Sanitized content")

        # Act
        prompt = await service._build_classification_prompt(mock_article, mock_podcast)

        # Assert
        assert prompt == "Generated classification prompt"
        service.prompt_service.get_prompt.assert_called_once_with(
            template_name="article_classification",
            variables={
                "podcast_title": mock_podcast.title,
                "podcast_description": mock_podcast.description,
                "podcast_topics": mock_podcast.topic_focus,
                "podcast_llm_instructions": mock_podcast.description_llm,
                "article_title": mock_article.title,
                "article_published": str(mock_article.published_date),
                "article_content": "Sanitized content",
            },
        )

    @pytest.mark.asyncio
    async def test_build_classification_prompt_handles_missing_fields(self, service):
        """Test _build_classification_prompt handles missing optional fields."""
        # Arrange
        article = MagicMock(spec=RSSArticle)
        article.title = "Test Article"
        article.content = None
        article.summary = "Article summary"
        article.published_date = datetime.now(timezone.utc)

        podcast = MagicMock(spec=Podcast)
        podcast.title = "Test Podcast"
        podcast.description = None
        podcast.topic_focus = None

        service.prompt_service.get_prompt = AsyncMock(return_value="Prompt")
        service.validator.sanitize_content = MagicMock(return_value="Summary content")

        # Act
        await service._build_classification_prompt(article, podcast)

        # Assert
        call_args = service.prompt_service.get_prompt.call_args
        variables = call_args[1]["variables"]
        assert variables["podcast_description"] == "N/A"
        assert variables["podcast_topics"] == "N/A"

    def test_create_llm_client_ollama(self, service):
        """Test _create_llm_client creates OllamaClient via centralized factory."""
        # Arrange
        config = MagicMock(spec=LLMConfiguration)
        config.provider_name = "ollama"
        config.model_name = "qwen2.5:14b"
        config.api_endpoint = "http://iw-dev-01:11434"

        # Act - patch in the centralized factory module
        with patch("app.services.llm_client_factory.OllamaClient") as mock_ollama:
            client = service._create_llm_client(config)

            # Assert
            mock_ollama.assert_called_once_with(
                model_name="qwen2.5:14b",
                api_endpoint="http://iw-dev-01:11434",
            )

    def test_create_llm_client_openai(self, service):
        """Test _create_llm_client creates OpenAIClient via centralized factory."""
        # Arrange
        config = MagicMock(spec=LLMConfiguration)
        config.provider_name = "openai"
        config.model_name = "gpt-4"
        config.api_key_env_var = "OPENAI_API_KEY"

        # Act - patch in the centralized factory module
        with patch("app.services.llm_client_factory.OpenAIClient") as mock_openai:
            client = service._create_llm_client(config)

            # Assert
            mock_openai.assert_called_once_with(
                model_name="gpt-4",
                api_key_env_var="OPENAI_API_KEY",
            )

    def test_create_llm_client_anthropic(self, service):
        """Test _create_llm_client creates AnthropicClient via centralized factory."""
        # Arrange
        config = MagicMock(spec=LLMConfiguration)
        config.provider_name = "anthropic"
        config.model_name = "claude-3-opus"
        config.api_key_env_var = "ANTHROPIC_API_KEY"

        # Act - patch in the centralized factory module
        with patch("app.services.llm_client_factory.AnthropicClient") as mock_anthropic:
            client = service._create_llm_client(config)

            # Assert
            mock_anthropic.assert_called_once_with(
                model_name="claude-3-opus",
                api_key_env_var="ANTHROPIC_API_KEY",
            )

    def test_create_llm_client_unsupported_provider(self, service):
        """Test _create_llm_client raises error for unsupported provider."""
        # Arrange
        config = MagicMock(spec=LLMConfiguration)
        config.provider_name = "unknown"
        config.model_name = "model"

        # Act & Assert - error message from centralized factory
        with pytest.raises(ValueError, match="Unsupported LLM provider"):
            service._create_llm_client(config)

    @pytest.mark.asyncio
    async def test_classify_article_calculates_cost(
        self,
        service,
        mock_session,
        mock_article,
        mock_podcast,
    ):
        """Test classify_article calculates cost correctly."""
        # Arrange
        config = MagicMock(spec=LLMConfiguration)
        config.llm_config_id = 1
        config.provider_name = "openai"
        config.model_name = "gpt-4"
        config.temperature = 0.3
        config.max_tokens = 2500
        config.cost_per_1k_input_tokens = 0.03
        config.cost_per_1k_output_tokens = 0.06

        mock_session.get.side_effect = [mock_article, mock_podcast, config]
        mock_session.scalar.return_value = None

        service.prompt_service.get_prompt = AsyncMock(return_value="Prompt")
        service.validator.validate_article_content = AsyncMock(return_value=True)
        service.validator.sanitize_content = MagicMock(return_value="Content")

        # 1000 input tokens, 500 output tokens
        service.llm_client.chat_completion = AsyncMock(
            return_value={
                "content": json.dumps(
                    {
                        "is_relevant": True,
                        "confidence_score": 90,
                        "reasoning": "Relevant",
                    }
                ),
                "tokens_input": 1000,
                "tokens_output": 500,
            }
        )

        # Act
        result = await service.classify_article(article_id=1, podcast_id=1, llm_config_id=1)

        # Assert
        # Cost = (1000/1000 * 0.03) + (500/1000 * 0.06) = 0.03 + 0.03 = 0.06
        assert result["cost_eur"] == pytest.approx(0.06, rel=0.01)
        assert result["tokens_used"] == 1500

    @pytest.mark.asyncio
    async def test_classify_article_with_langfuse_tracking(self, mock_session):
        """Test classify_article with Langfuse tracking enabled."""
        # Arrange
        mock_langfuse = MagicMock()
        mock_trace = MagicMock()
        mock_trace.id = "trace-123"
        mock_generation = MagicMock()
        mock_trace.generation.return_value = mock_generation
        mock_langfuse.trace.return_value = mock_trace

        service = ArticleClassificationService(
            session=mock_session,
            llm_client=AsyncMock(),
            langfuse_client=mock_langfuse,
        )

        mock_article = MagicMock(spec=RSSArticle)
        mock_article.article_id = 1
        mock_article.title = "Test"
        mock_article.content = "Content"
        mock_article.published_date = datetime.now(timezone.utc)

        mock_podcast = MagicMock(spec=Podcast)
        mock_podcast.podcast_id = 1
        mock_podcast.title = "Podcast"
        mock_podcast.description = "Desc"
        mock_podcast.topic_focus = "Tech"

        mock_config = MagicMock(spec=LLMConfiguration)
        mock_config.llm_config_id = 1
        mock_config.provider_name = "ollama"
        mock_config.model_name = "model"
        mock_config.temperature = 0.3
        mock_config.max_tokens = 2500
        mock_config.cost_per_1k_input_tokens = 0.0
        mock_config.cost_per_1k_output_tokens = 0.0

        mock_session.get.side_effect = [mock_article, mock_podcast, mock_config]
        mock_session.scalar.return_value = None

        service.prompt_service.get_prompt = AsyncMock(return_value="Prompt")
        service.validator.validate_article_content = AsyncMock(return_value=True)
        service.validator.sanitize_content = MagicMock(return_value="Content")

        service.llm_client.chat_completion = AsyncMock(
            return_value={
                "content": json.dumps(
                    {
                        "is_relevant": True,
                        "confidence_score": 85,
                    }
                ),
                "tokens_input": 100,
                "tokens_output": 50,
            }
        )

        # Act
        result = await service.classify_article(article_id=1, podcast_id=1, llm_config_id=1)

        # Assert
        assert result["status"] == "completed"
        mock_langfuse.trace.assert_called_once()
        mock_trace.generation.assert_called_once()
        mock_generation.end.assert_called_once()
        mock_trace.score.assert_called_once()
