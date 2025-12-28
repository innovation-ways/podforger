"""Unit tests for F095 script generation with LLM instructions.

Tests that podcast_llm_instructions is included in all script generation prompts.

F095: Podcast Generation Instructions (LLM Description)
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.script_generation_service import ScriptGenerationService


class TestScriptGenerationF095:
    """Tests for LLM instructions in script generation prompts."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        mock = AsyncMock()
        return mock

    @pytest.fixture
    def service(self, mock_session):
        """Create script generation service with mocks."""
        svc = ScriptGenerationService(db_session=mock_session)
        svc.prompt_service = MagicMock()
        svc.prompt_service.get_prompt = AsyncMock(return_value="Mocked prompt")
        return svc

    @pytest.fixture
    def mock_episode(self):
        """Create mock episode with podcast."""
        episode = MagicMock()
        episode.title = "Test Episode"
        episode.podcast = MagicMock()
        episode.podcast.description_llm = "Focus on accessibility. Use simple language."
        return episode

    @pytest.fixture
    def mock_casters(self):
        """Create mock casters list."""
        caster1 = MagicMock()
        caster1.caster_id = 1
        caster1.caster_name = "Alice"
        caster1.role = "host"
        caster1.personality_traits_dict = {"traits": ["friendly", "engaging"]}
        caster1.personality_traits = None

        caster2 = MagicMock()
        caster2.caster_id = 2
        caster2.caster_name = "Bob"
        caster2.role = "guest"
        caster2.personality_traits_dict = {"traits": ["analytical", "insightful"]}
        caster2.personality_traits = None

        return [caster1, caster2]

    @pytest.mark.asyncio
    async def test_build_intro_prompt_includes_llm_instructions(
        self, service, mock_episode, mock_casters
    ):
        """Intro prompt should include podcast LLM instructions."""
        # Act
        await service._build_intro_prompt(mock_episode, mock_casters)

        # Assert
        service.prompt_service.get_prompt.assert_called_once()
        call_kwargs = service.prompt_service.get_prompt.call_args[1]
        assert call_kwargs["template_name"] == "script_intro"
        assert "podcast_llm_instructions" in call_kwargs["variables"]

    @pytest.mark.asyncio
    async def test_build_outro_prompt_includes_llm_instructions(
        self, service, mock_episode, mock_casters
    ):
        """Outro prompt should include podcast LLM instructions."""
        # Act
        await service._build_outro_prompt(mock_episode, mock_casters)

        # Assert
        service.prompt_service.get_prompt.assert_called_once()
        call_kwargs = service.prompt_service.get_prompt.call_args[1]
        assert call_kwargs["template_name"] == "script_outro"
        assert "podcast_llm_instructions" in call_kwargs["variables"]

    @pytest.mark.asyncio
    async def test_build_news_prompt_includes_llm_instructions(self, service, mock_casters):
        """News prompt should include podcast LLM instructions."""
        # Arrange
        mock_article = MagicMock()
        mock_article.title = "Test News"
        mock_article.content = "News content"
        mock_classification = MagicMock()
        articles = [(mock_article, mock_classification)]

        # Act
        await service._build_news_prompt(articles, mock_casters, target_duration=5)

        # Assert
        service.prompt_service.get_prompt.assert_called_once()
        call_kwargs = service.prompt_service.get_prompt.call_args[1]
        assert call_kwargs["template_name"] == "script_news"
        assert "podcast_llm_instructions" in call_kwargs["variables"]

    @pytest.mark.asyncio
    async def test_build_topic_prompt_includes_llm_instructions(self, service, mock_casters):
        """Topic prompt should include podcast LLM instructions."""
        # Arrange
        mock_topic = MagicMock()
        mock_topic.topic_title = "Test Topic"
        mock_topic.topic_description = "Topic description"
        mock_topic.podcast = MagicMock()
        mock_topic.podcast.description_llm = "Focus on practical examples"

        mock_article = MagicMock()
        mock_article.title = "Related Article"
        mock_article.content = "Article content"
        mock_classification = MagicMock()
        articles = [(mock_article, mock_classification)]

        # Act
        await service._build_topic_prompt(mock_topic, articles, mock_casters, target_duration=10)

        # Assert
        service.prompt_service.get_prompt.assert_called_once()
        call_kwargs = service.prompt_service.get_prompt.call_args[1]
        assert call_kwargs["template_name"] == "script_topic"
        assert "podcast_llm_instructions" in call_kwargs["variables"]

    @pytest.mark.asyncio
    async def test_build_main_transition_prompt_includes_llm_instructions(
        self, service, mock_casters
    ):
        """Main transition prompt should include podcast LLM instructions."""
        # Act
        await service._build_transition_prompt("main_transition", "news", "topic", mock_casters)

        # Assert
        service.prompt_service.get_prompt.assert_called_once()
        call_kwargs = service.prompt_service.get_prompt.call_args[1]
        assert call_kwargs["template_name"] == "script_main_transition"
        assert "podcast_llm_instructions" in call_kwargs["variables"]

    @pytest.mark.asyncio
    async def test_build_quick_transition_prompt_includes_llm_instructions(
        self, service, mock_casters
    ):
        """Quick transition prompt should include podcast LLM instructions."""
        # Act
        await service._build_transition_prompt("quick_transition", "topic", "topic", mock_casters)

        # Assert
        service.prompt_service.get_prompt.assert_called_once()
        call_kwargs = service.prompt_service.get_prompt.call_args[1]
        assert call_kwargs["template_name"] == "script_quick_transition"
        assert "podcast_llm_instructions" in call_kwargs["variables"]

    @pytest.mark.asyncio
    async def test_llm_instructions_handles_null_gracefully(self, service, mock_casters):
        """All prompts should handle null LLM instructions."""
        # Arrange
        mock_episode = MagicMock()
        mock_episode.title = "Test Episode"
        mock_episode.podcast = MagicMock()
        mock_episode.podcast.description_llm = None

        # Act
        await service._build_intro_prompt(mock_episode, mock_casters)

        # Assert
        call_kwargs = service.prompt_service.get_prompt.call_args[1]
        # Should use N/A or empty string when description_llm is None
        assert "podcast_llm_instructions" in call_kwargs["variables"]
        assert call_kwargs["variables"]["podcast_llm_instructions"] in ["N/A", "", None]
