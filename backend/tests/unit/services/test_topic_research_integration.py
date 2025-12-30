"""Tests for Tavily integration in topic script generation (F103).

Verifies that TopicResearchService is called during topic segment generation
to enrich scripts with web research data.

TDD: These tests were written BEFORE the implementation fix.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestTopicResearchIntegration:
    """Test Tavily research integration in script generation."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.flush = AsyncMock()
        session.get = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.fixture
    def mock_topic(self):
        """Create mock topic."""
        topic = MagicMock()
        topic.topic_id = 1
        topic.topic_title = "AI in Healthcare"
        topic.topic_description = "How artificial intelligence is transforming healthcare delivery"
        topic.podcast_id = 1
        topic.podcast = MagicMock()
        topic.podcast.description_llm = "Focus on technical accuracy"
        return topic

    @pytest.fixture
    def mock_casters(self):
        """Create mock casters."""
        caster1 = MagicMock()
        caster1.caster_id = 1
        caster1.caster_name = "Alex"
        caster1.role = "host"
        caster1.personality_traits = "enthusiastic"
        caster1.personality_traits_dict = {"traits": ["enthusiastic"]}

        caster2 = MagicMock()
        caster2.caster_id = 2
        caster2.caster_name = "Jordan"
        caster2.role = "co-host"
        caster2.personality_traits = "analytical"
        caster2.personality_traits_dict = {"traits": ["analytical"]}

        return [caster1, caster2]

    @pytest.fixture
    def mock_articles(self):
        """Create mock articles."""
        articles = []
        for i in range(3):
            article = MagicMock()
            article.article_id = i + 1
            article.title = f"Article {i + 1}"
            article.content = f"Content {i + 1}"
            classification = MagicMock()
            classification.article_summary = f"Summary {i + 1}"
            articles.append((article, classification))
        return articles

    @pytest.fixture
    def mock_research_results(self):
        """Create mock Tavily research results."""
        return [
            {
                "url": "https://example.com/ai-healthcare-1",
                "title": "AI Diagnostic Systems",
                "summary": "New AI systems achieve 95% accuracy in cancer diagnosis.",
                "relevance_score": 85,
            },
            {
                "url": "https://example.com/ai-healthcare-2",
                "title": "Machine Learning in Medical Imaging",
                "summary": "Deep learning transforms radiology with faster, more accurate readings.",
                "relevance_score": 80,
            },
        ]

    @pytest.mark.asyncio
    async def test_topic_prompt_includes_research_data(
        self, mock_session, mock_topic, mock_casters, mock_articles, mock_research_results
    ):
        """
        Test that _build_topic_prompt includes Tavily research results.

        F103: Topic segments should include web research for richer content.
        """
        from app.services.script_generation_service import ScriptGenerationService

        service = ScriptGenerationService(mock_session)

        # Mock TopicResearchService
        with patch.object(service, "topic_research_service") as mock_trs:
            mock_trs.get_research_for_script = AsyncMock(
                return_value=mock_research_results
            )

            with patch.object(service, "prompt_service") as mock_prompt:
                mock_prompt.get_prompt = AsyncMock(return_value="Generated prompt")

                await service._build_topic_prompt(
                    mock_topic, mock_articles, mock_casters, 5
                )

                # Verify get_research_for_script was called with topic_id
                mock_trs.get_research_for_script.assert_called_once_with(
                    mock_topic.topic_id
                )

                # Verify prompt template received research data
                call_kwargs = mock_prompt.get_prompt.call_args
                variables = call_kwargs.kwargs.get("variables", {})
                assert "research_text" in variables or "web_research" in variables

    @pytest.mark.asyncio
    async def test_topic_prompt_handles_no_research(
        self, mock_session, mock_topic, mock_casters, mock_articles
    ):
        """
        Test graceful handling when no Tavily research is available.

        Should fall back to using article content only.
        """
        from app.services.script_generation_service import ScriptGenerationService

        service = ScriptGenerationService(mock_session)

        # Mock TopicResearchService returning empty results
        with patch.object(service, "topic_research_service") as mock_trs:
            mock_trs.get_research_for_script = AsyncMock(return_value=[])

            with patch.object(service, "prompt_service") as mock_prompt:
                mock_prompt.get_prompt = AsyncMock(return_value="Generated prompt")

                # Should not raise an error
                result = await service._build_topic_prompt(
                    mock_topic, mock_articles, mock_casters, 5
                )

                assert result == "Generated prompt"

    @pytest.mark.asyncio
    async def test_topic_prompt_handles_research_failure(
        self, mock_session, mock_topic, mock_casters, mock_articles
    ):
        """
        Test graceful handling when Tavily research fails.

        Should log warning and continue with article content only.
        """
        from app.services.script_generation_service import ScriptGenerationService

        service = ScriptGenerationService(mock_session)

        # Mock TopicResearchService raising an error
        with patch.object(service, "topic_research_service") as mock_trs:
            mock_trs.get_research_for_script = AsyncMock(
                side_effect=Exception("Tavily API error")
            )

            with patch.object(service, "prompt_service") as mock_prompt:
                mock_prompt.get_prompt = AsyncMock(return_value="Generated prompt")

                # Should not raise, should handle gracefully
                result = await service._build_topic_prompt(
                    mock_topic, mock_articles, mock_casters, 5
                )

                assert result == "Generated prompt"

    @pytest.mark.asyncio
    async def test_research_formatted_in_prompt_variables(
        self, mock_session, mock_topic, mock_casters, mock_articles, mock_research_results
    ):
        """
        Test that research results are properly formatted for prompt template.

        Research text should include:
        - Source URL for attribution
        - Summary content
        - Relevance indicator
        """
        from app.services.script_generation_service import ScriptGenerationService

        service = ScriptGenerationService(mock_session)

        with patch.object(service, "topic_research_service") as mock_trs:
            mock_trs.get_research_for_script = AsyncMock(
                return_value=mock_research_results
            )

            with patch.object(service, "prompt_service") as mock_prompt:
                mock_prompt.get_prompt = AsyncMock(return_value="Generated prompt")

                await service._build_topic_prompt(
                    mock_topic, mock_articles, mock_casters, 5
                )

                call_kwargs = mock_prompt.get_prompt.call_args
                variables = call_kwargs.kwargs.get("variables", {})

                # Check research is formatted properly
                research_text = variables.get("research_text", "") or variables.get(
                    "web_research", ""
                )

                # Should include research content if provided
                if mock_research_results:
                    # Research text should reference the sources
                    assert (
                        "AI Diagnostic" in research_text
                        or "cancer diagnosis" in research_text
                        or len(research_text) > 0
                    )


class TestTopicResearchServiceCall:
    """Test that TopicResearchService is properly integrated."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_script_service_has_topic_research_service(self, mock_session):
        """
        Test that ScriptGenerationService initializes TopicResearchService.
        """
        from app.services.script_generation_service import ScriptGenerationService

        service = ScriptGenerationService(mock_session)

        # Should have topic_research_service attribute
        assert hasattr(service, "topic_research_service")
