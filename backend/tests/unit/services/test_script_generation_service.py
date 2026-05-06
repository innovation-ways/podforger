"""
Unit tests for Script Generation Service

Tests LLM-based script generation with mocked dependencies.
Follows TDD principles with 80%+ coverage target.
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.script_generation_service import ScriptGenerationService
from app.models.episode import Episode, EpisodeSegment, SegmentType
from app.models.caster import Caster, CasterRole
from app.models.topic import Topic
from app.models.rss import RSSArticle
from app.models.classification import RSSArticleClassification
from app.models.llm import LLMConfiguration


@pytest.fixture
def mock_db_session():
    """Create mock database session."""
    session = AsyncMock(spec=AsyncSession)
    session.add = Mock()
    session.flush = AsyncMock()
    session.get = AsyncMock()
    return session


@pytest.fixture
def mock_episode():
    """Create mock episode."""
    episode = Mock(spec=Episode)
    episode.episode_id = 1
    episode.title = "Tech News Daily - 2025-11-15"
    episode.podcast_id = 1
    return episode


@pytest.fixture
def mock_casters():
    """Create mock casters with different personalities."""
    caster1 = Mock(spec=Caster)
    caster1.caster_id = 1
    caster1.caster_name = "Alex"
    caster1.role = CasterRole.HOST.value
    caster1.personality_traits = "enthusiastic, energetic"
    caster1.personality_traits_dict = {"traits": ["enthusiastic", "energetic"]}

    caster2 = Mock(spec=Caster)
    caster2.caster_id = 2
    caster2.caster_name = "Sam"
    caster2.role = CasterRole.GUEST.value
    caster2.personality_traits = "technical, analytical"
    caster2.personality_traits_dict = {"traits": ["technical", "analytical"]}

    return [caster1, caster2]


@pytest.fixture
def mock_topic():
    """Create mock topic."""
    topic = Mock(spec=Topic)
    topic.topic_id = 1
    topic.topic_title = "AI Breakthrough in Medical Diagnostics"
    topic.topic_description = "New AI system achieves 95% accuracy in early cancer detection"
    return topic


@pytest.fixture
def mock_articles():
    """Create mock articles with classifications."""
    article1 = Mock(spec=RSSArticle)
    article1.article_id = 1
    article1.title = "AI Detects Cancer Earlier Than Ever"
    article1.content = "Researchers have developed an AI system that can detect cancer..." * 50

    article2 = Mock(spec=RSSArticle)
    article2.article_id = 2
    article2.title = "Machine Learning Revolutionizes Healthcare"
    article2.content = "New machine learning algorithms are transforming healthcare..." * 50

    classification1 = Mock(spec=RSSArticleClassification)
    classification1.article_id = 1
    classification1.is_relevant = True

    classification2 = Mock(spec=RSSArticleClassification)
    classification2.article_id = 2
    classification2.is_relevant = True

    return [(article1, classification1), (article2, classification2)]


@pytest.fixture
def mock_llm_config():
    """Create mock LLM configuration."""
    config = Mock(spec=LLMConfiguration)
    config.llm_config_id = 1
    config.provider_name = "ollama"
    config.model_name = "llama3.1"
    config.temperature = 0.8
    config.max_tokens = 2000
    config.cost_per_1k_input_tokens = 0.0
    config.cost_per_1k_output_tokens = 0.0
    return config


class TestScriptGenerationService:
    """Test suite for ScriptGenerationService with mocked dependencies."""

    def test_init_creates_service_with_dependencies(self, mock_db_session):
        """
        Test service initialization.

        Expected behavior:
        - Service is created with db session
        - LLM selector is initialized
        - Prompt service is initialized
        - Segment order starts at 0
        - Langfuse is None when credentials not configured
        """
        service = ScriptGenerationService(mock_db_session)

        assert service.db == mock_db_session
        assert service._segment_order == 0
        assert service.llm_selector is not None
        assert service.prompt_service is not None
        # Langfuse should be None in test environment (no credentials)
        assert service.langfuse is None

    @pytest.mark.asyncio
    async def test_generate_intro_segment_success(
        self, mock_db_session, mock_episode, mock_casters
    ):
        """
        Test intro segment generation with successful LLM call.

        Expected behavior:
        - Segment type is INTRO
        - Script text is populated
        - Participating casters are recorded
        - Status is 'pending'
        - Segment order is incremented
        - Cost tracking is included
        """
        mock_db_session.get.return_value = mock_episode

        service = ScriptGenerationService(mock_db_session)

        # Mock the LLM call
        with (
            patch.object(service, "_build_intro_prompt", return_value="Test prompt"),
            patch.object(
                service,
                "_call_llm_for_script",
                return_value={
                    "script": "Speaker 1: Welcome to Tech News Daily!\nSpeaker 2: Great to be here!",
                    "casters_used": 2,
                    "llm_config_id": 1,
                    "cost": 0.015,
                },
            ),
        ):
            segment = await service.generate_intro_segment(episode_id=1, casters=mock_casters)

            # Assert segment properties
            assert segment.episode_id == 1
            assert segment.segment_type == SegmentType.INTRO
            assert segment.segment_order == 1
            assert "Welcome to Tech News Daily!" in segment.script_text
            assert segment.participating_casters == [1, 2]
            assert segment.status == "pending"
            assert segment.llm_cost == 0.015
            assert segment.llm_config_id == 1

            # Verify database operations
            mock_db_session.add.assert_called_once()
            mock_db_session.flush.assert_called_once()

    @pytest.mark.asyncio
    async def test_generate_intro_segment_single_caster(
        self, mock_db_session, mock_episode, mock_casters
    ):
        """
        Test intro segment with single caster.

        Expected behavior:
        - Works with one caster
        - Only one caster in participating_casters
        - casters_used is limited to 1
        """
        mock_db_session.get.return_value = mock_episode
        single_caster = [mock_casters[0]]

        service = ScriptGenerationService(mock_db_session)

        with (
            patch.object(service, "_build_intro_prompt", return_value="Test prompt"),
            patch.object(
                service,
                "_call_llm_for_script",
                return_value={
                    "script": "Speaker 1: Welcome everyone!",
                    "casters_used": 1,
                    "llm_config_id": 1,
                    "cost": 0.01,
                },
            ),
        ):
            segment = await service.generate_intro_segment(episode_id=1, casters=single_caster)

            assert len(segment.participating_casters) == 1
            assert segment.participating_casters == [1]

    @pytest.mark.asyncio
    async def test_generate_news_segment_success(
        self, mock_db_session, mock_casters, mock_articles
    ):
        """
        Test news segment generation.

        Expected behavior:
        - Segment type is NEWS
        - Target duration is considered
        - Articles are included in prompt
        - Multiple casters participate
        """
        service = ScriptGenerationService(mock_db_session)

        # F104: Mock _get_news_config and new methods
        # Use 5 min duration to ensure we have time for articles (300s - 30s - 20s = 250s, 250/90 = 2 articles)
        with (
            patch.object(
                service,
                "_get_news_config",
                new=AsyncMock(
                    return_value={
                        "news_article_duration": 90,
                        "news_intro_duration": 30,
                        "news_outro_duration": 20,
                        "news_intro_preview_count": 5,
                        "news_transition_styles": ["contrast", "connection"],
                    }
                ),
            ),
            patch.object(
                service,
                "_generate_news_intro",
                new=AsyncMock(return_value="Speaker 1: Today's top story..."),
            ),
            patch.object(
                service,
                "_generate_news_article_script",
                new=AsyncMock(return_value=("Speaker 2: Fascinating developments!", 0.01)),
            ),
            patch.object(
                service,
                "_generate_news_outro",
                new=AsyncMock(return_value="Speaker 1: That's all for news!"),
            ),
            patch.object(service, "_update_article_presentation_order", new=AsyncMock()),
        ):
            segment = await service.generate_news_segment(
                episode_id=1,
                articles=mock_articles,
                casters=mock_casters,
                target_duration_minutes=5,  # Use 5 min to ensure time for articles
            )

            assert segment.segment_type == SegmentType.NEWS
            assert segment.segment_order == 1
            assert "Today's top story" in segment.script_text
            assert len(segment.participating_casters) == 2

    @pytest.mark.asyncio
    async def test_generate_news_segment_empty_articles(self, mock_db_session, mock_casters):
        """
        Test news segment with no articles.

        Expected behavior:
        - Handles empty articles gracefully (headlines mode)
        - Still generates a segment
        - No errors thrown
        """
        service = ScriptGenerationService(mock_db_session)

        # F104: Mock _get_news_config - with no articles, should go to headlines mode
        with (
            patch.object(
                service,
                "_get_news_config",
                new=AsyncMock(
                    return_value={
                        "news_article_duration": 90,
                        "news_intro_duration": 30,
                        "news_outro_duration": 20,
                        "news_intro_preview_count": 5,
                        "news_transition_styles": ["contrast"],
                    }
                ),
            ),
            patch.object(
                service,
                "_generate_headlines_only_segment",
                new=AsyncMock(
                    return_value=EpisodeSegment(
                        episode_id=1,
                        segment_type=SegmentType.NEWS,
                        segment_order=1,
                        script_text="Speaker 1: We have an exciting show today!",
                        participating_casters=[1],
                        status="pending",
                    )
                ),
            ),
        ):
            segment = await service.generate_news_segment(
                episode_id=1, articles=[], casters=mock_casters, target_duration_minutes=2
            )

            assert segment.segment_type == SegmentType.NEWS
            assert segment.script_text is not None
            assert len(segment.script_text) > 0

    @pytest.mark.asyncio
    async def test_generate_topic_segment_success(
        self, mock_db_session, mock_topic, mock_casters, mock_articles
    ):
        """
        Test topic segment generation.

        Expected behavior:
        - Segment type is TOPIC
        - Topic ID is linked
        - Topic title is in context
        - Target duration is considered
        """
        service = ScriptGenerationService(mock_db_session)

        with (
            patch.object(service, "_build_topic_prompt", return_value="Topic prompt"),
            patch.object(
                service,
                "_call_llm_for_script",
                return_value={
                    "script": "Speaker 1: Let's dive into AI in medical diagnostics...",
                    "casters_used": 2,
                    "llm_config_id": 1,
                    "cost": 0.03,
                },
            ) as mock_llm_call,
        ):
            segment = await service.generate_topic_segment(
                episode_id=1,
                topic=mock_topic,
                articles=mock_articles,
                casters=mock_casters,
                target_duration_minutes=5,
            )

            assert segment.segment_type == SegmentType.TOPIC
            assert segment.topic_id == 1
            assert segment.segment_order == 1
            assert segment.llm_cost == 0.03

            # Verify context was passed to LLM call
            call_args = mock_llm_call.call_args
            assert (
                call_args[1]["context"]["topic_title"] == "AI Breakthrough in Medical Diagnostics"
            )

    @pytest.mark.asyncio
    async def test_generate_transition_segment_main(self, mock_db_session, mock_casters):
        """
        Test main transition segment generation.

        Expected behavior:
        - Segment type is MAIN_TRANSITION
        - Uses only one caster
        - Transition type is 'main_transition'
        """
        service = ScriptGenerationService(mock_db_session)

        with (
            patch.object(service, "_build_transition_prompt", return_value="Transition prompt"),
            patch.object(
                service,
                "_call_llm_for_script",
                return_value={
                    "script": "Speaker 1: Let's transition to our next topic...",
                    "casters_used": 1,
                    "llm_config_id": 1,
                    "cost": 0.005,
                },
            ),
        ):
            segment = await service.generate_transition_segment(
                episode_id=1,
                transition_type="main_transition",
                from_segment_type="news",
                to_segment_type="topic",
                casters=mock_casters,
            )

            assert segment.segment_type == SegmentType.MAIN_TRANSITION
            assert len(segment.participating_casters) == 1
            assert segment.participating_casters[0] == 1  # First caster only

    @pytest.mark.asyncio
    async def test_generate_transition_segment_quick(self, mock_db_session, mock_casters):
        """
        Test quick transition segment generation.

        Expected behavior:
        - Segment type is QUICK_TRANSITION
        - Brief script
        - Single caster
        """
        service = ScriptGenerationService(mock_db_session)

        with (
            patch.object(service, "_build_transition_prompt", return_value="Quick transition"),
            patch.object(
                service,
                "_call_llm_for_script",
                return_value={
                    "script": "Speaker 1: Moving on...",
                    "casters_used": 1,
                    "llm_config_id": 1,
                    "cost": 0.003,
                },
            ),
        ):
            segment = await service.generate_transition_segment(
                episode_id=1,
                transition_type="quick_transition",
                from_segment_type="topic",
                to_segment_type="topic",
                casters=mock_casters,
            )

            assert segment.segment_type == SegmentType.QUICK_TRANSITION
            assert len(segment.participating_casters) == 1

    @pytest.mark.asyncio
    async def test_generate_outro_segment_success(
        self, mock_db_session, mock_episode, mock_casters
    ):
        """
        Test outro segment generation.

        Expected behavior:
        - Segment type is OUTRO
        - Episode conclusion
        - Multiple casters for farewell
        """
        mock_db_session.get.return_value = mock_episode

        service = ScriptGenerationService(mock_db_session)

        with (
            patch.object(service, "_build_outro_prompt", return_value="Outro prompt"),
            patch.object(
                service,
                "_call_llm_for_script",
                return_value={
                    "script": "Speaker 1: Thanks for listening!\nSpeaker 2: See you next time!",
                    "casters_used": 2,
                    "llm_config_id": 1,
                    "cost": 0.01,
                },
            ),
        ):
            segment = await service.generate_outro_segment(episode_id=1, casters=mock_casters)

            assert segment.segment_type == SegmentType.OUTRO
            assert "Thanks for listening!" in segment.script_text
            assert len(segment.participating_casters) == 2

    @pytest.mark.asyncio
    async def test_segment_order_increments_correctly(
        self, mock_db_session, mock_episode, mock_casters
    ):
        """
        Test that segment_order increments for each segment.

        Expected behavior:
        - First segment has order 1
        - Second segment has order 2
        - Third segment has order 3
        """
        mock_db_session.get.return_value = mock_episode

        service = ScriptGenerationService(mock_db_session)

        with (
            patch.object(service, "_build_intro_prompt", return_value="Intro"),
            patch.object(service, "_build_outro_prompt", return_value="Outro"),
            patch.object(
                service,
                "_call_llm_for_script",
                return_value={
                    "script": "Test script",
                    "casters_used": 1,
                    "llm_config_id": 1,
                    "cost": 0.01,
                },
            ),
            # F104: Mock news segment methods
            patch.object(
                service,
                "_get_news_config",
                new=AsyncMock(
                    return_value={
                        "news_article_duration": 90,
                        "news_intro_duration": 30,
                        "news_outro_duration": 20,
                        "news_intro_preview_count": 5,
                        "news_transition_styles": ["contrast"],
                    }
                ),
            ),
            patch.object(
                service,
                "_generate_headlines_only_segment",
                new=AsyncMock(
                    return_value=EpisodeSegment(
                        episode_id=1,
                        segment_type=SegmentType.NEWS,
                        segment_order=2,
                        script_text="Test script",
                        participating_casters=[1],
                        status="pending",
                    )
                ),
            ),
        ):
            intro = await service.generate_intro_segment(1, mock_casters)
            news = await service.generate_news_segment(1, [], mock_casters)
            outro = await service.generate_outro_segment(1, mock_casters)

            assert intro.segment_order == 1
            assert news.segment_order == 2
            assert outro.segment_order == 3

    @pytest.mark.asyncio
    async def test_build_intro_prompt(self, mock_db_session, mock_episode, mock_casters):
        """
        Test intro prompt building from database template.

        Expected behavior:
        - Calls PromptTemplateService with 'script_intro'
        - Passes episode_title and caster_info variables
        - Returns formatted prompt
        """
        service = ScriptGenerationService(mock_db_session)

        with patch.object(
            service.prompt_service,
            "get_prompt",
            new=AsyncMock(return_value="Formatted intro prompt"),
        ):
            prompt = await service._build_intro_prompt(mock_episode, mock_casters)

            assert prompt == "Formatted intro prompt"
            service.prompt_service.get_prompt.assert_called_once()
            call_args = service.prompt_service.get_prompt.call_args
            assert call_args[1]["template_name"] == "script_intro"
            assert "episode_title" in call_args[1]["variables"]
            assert "caster_info" in call_args[1]["variables"]

    @pytest.mark.asyncio
    async def test_build_news_prompt(self, mock_db_session, mock_casters, mock_articles):
        """
        Test news prompt building.

        Expected behavior:
        - Calculates target words (duration * 150)
        - Includes article summaries
        - Limits to first 5 articles
        """
        service = ScriptGenerationService(mock_db_session)

        with patch.object(
            service.prompt_service, "get_prompt", new=AsyncMock(return_value="News prompt")
        ):
            prompt = await service._build_news_prompt(mock_articles, mock_casters, 2)

            call_args = service.prompt_service.get_prompt.call_args
            variables = call_args[1]["variables"]

            assert variables["target_duration"] == 2
            assert variables["target_words"] == 300  # 2 * 150
            assert "articles_text" in variables

    @pytest.mark.asyncio
    async def test_build_topic_prompt(
        self, mock_db_session, mock_topic, mock_casters, mock_articles
    ):
        """
        Test topic prompt building.

        Expected behavior:
        - Includes topic title and description
        - Calculates target words
        - Limits to first 3 articles
        - Includes longer article excerpts (500 chars)
        """
        service = ScriptGenerationService(mock_db_session)

        with patch.object(
            service.prompt_service, "get_prompt", new=AsyncMock(return_value="Topic prompt")
        ):
            prompt = await service._build_topic_prompt(mock_topic, mock_articles, mock_casters, 5)

            call_args = service.prompt_service.get_prompt.call_args
            variables = call_args[1]["variables"]

            assert variables["topic_title"] == "AI Breakthrough in Medical Diagnostics"
            assert (
                variables["topic_description"]
                == "New AI system achieves 95% accuracy in early cancer detection"
            )
            assert variables["target_words"] == 750  # 5 * 150
            assert "articles_text" in variables

    @pytest.mark.asyncio
    async def test_build_topic_prompt_no_description(
        self, mock_db_session, mock_topic, mock_casters, mock_articles
    ):
        """
        Test topic prompt when topic has no description.

        Expected behavior:
        - Uses "No description provided" as fallback
        """
        mock_topic.topic_description = None

        service = ScriptGenerationService(mock_db_session)

        with patch.object(
            service.prompt_service, "get_prompt", new=AsyncMock(return_value="Topic prompt")
        ):
            await service._build_topic_prompt(mock_topic, mock_articles, mock_casters, 5)

            call_args = service.prompt_service.get_prompt.call_args
            variables = call_args[1]["variables"]

            assert variables["topic_description"] == "No description provided"

    @pytest.mark.asyncio
    async def test_build_transition_prompt_main(self, mock_db_session, mock_casters):
        """
        Test main transition prompt building.

        Expected behavior:
        - Uses 'script_main_transition' template
        - Includes from_type and to_type
        - Uses only first caster
        """
        service = ScriptGenerationService(mock_db_session)

        with patch.object(
            service.prompt_service, "get_prompt", new=AsyncMock(return_value="Main transition")
        ):
            prompt = await service._build_transition_prompt(
                "main_transition", "news", "topic", mock_casters
            )

            call_args = service.prompt_service.get_prompt.call_args
            assert call_args[1]["template_name"] == "script_main_transition"
            assert call_args[1]["variables"]["from_type"] == "news"
            assert call_args[1]["variables"]["to_type"] == "topic"

    @pytest.mark.asyncio
    async def test_build_transition_prompt_quick(self, mock_db_session, mock_casters):
        """
        Test quick transition prompt building.

        Expected behavior:
        - Uses 'script_quick_transition' template
        - Does not include from/to types
        """
        service = ScriptGenerationService(mock_db_session)

        with patch.object(
            service.prompt_service, "get_prompt", new=AsyncMock(return_value="Quick transition")
        ):
            prompt = await service._build_transition_prompt(
                "quick_transition", "topic", "topic", mock_casters
            )

            call_args = service.prompt_service.get_prompt.call_args
            assert call_args[1]["template_name"] == "script_quick_transition"
            assert "from_type" not in call_args[1]["variables"]
            assert "to_type" not in call_args[1]["variables"]

    @pytest.mark.asyncio
    async def test_build_outro_prompt(self, mock_db_session, mock_episode, mock_casters):
        """
        Test outro prompt building.

        Expected behavior:
        - Uses 'script_outro' template
        - Includes episode title
        - Includes caster info
        """
        service = ScriptGenerationService(mock_db_session)

        with patch.object(
            service.prompt_service, "get_prompt", new=AsyncMock(return_value="Outro prompt")
        ):
            prompt = await service._build_outro_prompt(mock_episode, mock_casters)

            call_args = service.prompt_service.get_prompt.call_args
            assert call_args[1]["template_name"] == "script_outro"
            assert call_args[1]["variables"]["episode_title"] == "Tech News Daily - 2025-11-15"

    def test_format_casters_for_prompt_with_traits_dict(self, mock_db_session, mock_casters):
        """
        Test caster formatting with personality_traits_dict.

        Expected behavior:
        - Uses traits from personality_traits_dict
        - Format: "Name identified as Speaker N has the role of X, their traits are Y"
        - Each caster on separate line
        """
        service = ScriptGenerationService(mock_db_session)

        result = service._format_casters_for_prompt(mock_casters)

        assert (
            "Alex identified as Speaker 1 has the role of host, their traits are enthusiastic, energetic"
            in result
        )
        assert (
            "Sam identified as Speaker 2 has the role of guest, their traits are technical, analytical"
            in result
        )

    def test_format_casters_for_prompt_with_plain_text_traits(self, mock_db_session):
        """
        Test caster formatting with plain text personality_traits.

        Expected behavior:
        - Falls back to personality_traits string
        - Truncates to 100 chars
        """
        caster = Mock(spec=Caster)
        caster.caster_id = 1
        caster.caster_name = "Jordan"
        caster.role = "host"
        caster.personality_traits = "A very detailed personality description " * 10  # Long text
        caster.personality_traits_dict = {"traits": []}  # Empty traits list

        service = ScriptGenerationService(mock_db_session)
        result = service._format_casters_for_prompt([caster])

        assert "Jordan identified as Speaker 1 has the role of host, their traits are" in result
        # Check that traits are truncated to 100 chars
        traits_part = result.split("their traits are ")[1]
        assert len(traits_part) <= 100

    def test_format_casters_for_prompt_no_traits(self, mock_db_session):
        """
        Test caster formatting with no personality traits.

        Expected behavior:
        - Uses 'friendly' as default
        """
        caster = Mock(spec=Caster)
        caster.caster_id = 1
        caster.caster_name = "Casey"
        caster.role = "guest"
        caster.personality_traits = None
        caster.personality_traits_dict = {}

        service = ScriptGenerationService(mock_db_session)
        result = service._format_casters_for_prompt([caster])

        assert (
            "Casey identified as Speaker 1 has the role of guest, their traits are friendly"
            in result
        )

    def test_format_casters_for_prompt_with_jsonb_description(self, mock_db_session):
        """
        Test caster formatting with JSONB personality_traits containing 'description' key.

        This tests the migration format: {"description": "text"}
        Expected behavior:
        - Extracts description from JSONB dict
        - Truncates to 100 chars if needed
        """
        caster = Mock(spec=Caster)
        caster.caster_id = 1
        caster.caster_name = "Morgan"
        caster.role = "host"
        caster.personality_traits = {"description": "analytical, data-driven, methodical"}
        caster.personality_traits_dict = {"traits": []}  # Empty traits list

        service = ScriptGenerationService(mock_db_session)
        result = service._format_casters_for_prompt([caster])

        assert (
            "Morgan identified as Speaker 1 has the role of host, their traits are analytical, data-driven, methodical"
            in result
        )

    def test_format_casters_for_prompt_with_jsonb_description_long(self, mock_db_session):
        """
        Test caster formatting with long JSONB description that needs truncation.

        Expected behavior:
        - Extracts description from JSONB dict
        - Truncates to exactly 100 chars
        """
        long_desc = "A very detailed and comprehensive personality description that goes on and on with many characteristics and traits that should be truncated"
        caster = Mock(spec=Caster)
        caster.caster_id = 1
        caster.caster_name = "Taylor"
        caster.role = "guest"
        caster.personality_traits = {"description": long_desc}
        caster.personality_traits_dict = {"traits": []}

        service = ScriptGenerationService(mock_db_session)
        result = service._format_casters_for_prompt([caster])

        assert "Taylor identified as Speaker 1 has the role of guest, their traits are" in result
        traits_part = result.split("their traits are ")[1]
        assert len(traits_part) <= 100
        assert traits_part == long_desc[:100]

    def test_format_casters_for_prompt_with_jsonb_no_description(self, mock_db_session):
        """
        Test caster formatting with JSONB dict but no 'description' or 'traits' keys.

        Expected behavior:
        - Converts entire dict to string
        - Truncates to 100 chars
        """
        caster = Mock(spec=Caster)
        caster.caster_id = 1
        caster.caster_name = "Riley"
        caster.role = "host"
        caster.personality_traits = {"custom_field": "some value", "another": "data"}
        caster.personality_traits_dict = {"traits": []}

        service = ScriptGenerationService(mock_db_session)
        result = service._format_casters_for_prompt([caster])

        assert "Riley identified as Speaker 1 has the role of host, their traits are" in result
        # Should contain string representation of the dict (truncated)
        traits_part = result.split("their traits are ")[1]
        assert len(traits_part) <= 100
        assert "custom_field" in traits_part or "some value" in traits_part

    @pytest.mark.asyncio
    async def test_call_llm_for_script_success_ollama(
        self, mock_db_session, mock_casters, mock_llm_config
    ):
        """
        Test successful LLM call with Ollama provider.

        Expected behavior:
        - Calls chat_completion with correct parameters
        - Parses response correctly
        - Counts casters used from script
        - Calculates cost (should be 0 for Ollama)
        """
        service = ScriptGenerationService(mock_db_session)

        mock_client = AsyncMock()
        mock_client.chat_completion.return_value = {
            "content": "Speaker 1: Hello!\nSpeaker 2: Hi there!\nSpeaker 1: Welcome!",
            "tokens_input": 500,
            "tokens_output": 200,
        }

        with (
            patch.object(service.llm_selector, "select_config", return_value=mock_llm_config),
            patch.object(service, "_create_llm_client", return_value=mock_client),
        ):
            result = await service._call_llm_for_script("Test prompt", mock_casters)

            assert (
                result["script"] == "Speaker 1: Hello!\nSpeaker 2: Hi there!\nSpeaker 1: Welcome!"
            )
            assert result["casters_used"] == 2  # Max caster number
            assert result["llm_config_id"] == 1
            assert result["cost"] == 0.0  # Ollama is free

            mock_client.chat_completion.assert_called_once()

    @pytest.mark.asyncio
    async def test_call_llm_for_script_with_speaker_format(
        self, mock_db_session, mock_casters, mock_llm_config
    ):
        """
        Test LLM call with 'Speaker N:' format.

        Expected behavior:
        - Recognizes 'Speaker N:' pattern
        - Counts casters correctly
        """
        service = ScriptGenerationService(mock_db_session)

        mock_client = AsyncMock()
        mock_client.chat_completion.return_value = {
            "content": "Speaker 1: Welcome!\nSpeaker 2: Thanks!\nSpeaker 1: Let's begin.",
            "tokens_input": 400,
            "tokens_output": 150,
        }

        with (
            patch.object(service.llm_selector, "select_config", return_value=mock_llm_config),
            patch.object(service, "_create_llm_client", return_value=mock_client),
        ):
            result = await service._call_llm_for_script("Test prompt", mock_casters)

            assert result["casters_used"] == 2

    @pytest.mark.asyncio
    async def test_call_llm_for_script_cost_calculation_openai(self, mock_db_session, mock_casters):
        """
        Test cost calculation for OpenAI.

        Expected behavior:
        - Calculates cost based on token counts
        - Uses config pricing
        """
        openai_config = Mock(spec=LLMConfiguration)
        openai_config.llm_config_id = 2
        openai_config.provider_name = "openai"
        openai_config.model_name = "gpt-4o-mini"
        openai_config.temperature = 0.7
        openai_config.max_tokens = 2000
        openai_config.cost_per_1k_input_tokens = 0.15
        openai_config.cost_per_1k_output_tokens = 0.60

        service = ScriptGenerationService(mock_db_session)

        mock_client = AsyncMock()
        mock_client.chat_completion.return_value = {
            "content": "Speaker 1: Test script",
            "tokens_input": 1000,
            "tokens_output": 500,
        }

        with (
            patch.object(service.llm_selector, "select_config", return_value=openai_config),
            patch.object(service, "_create_llm_client", return_value=mock_client),
        ):
            result = await service._call_llm_for_script("Test prompt", mock_casters)

            # Cost = (1000 * 0.15 / 1000) + (500 * 0.60 / 1000) = 0.15 + 0.30 = 0.45
            # Use approximate comparison for floating point
            assert abs(result["cost"] - 0.45) < 0.001

    @pytest.mark.asyncio
    async def test_call_llm_for_script_no_config_fallback(self, mock_db_session, mock_casters):
        """
        Test fallback when no LLM config found.

        Expected behavior:
        - Returns fallback script
        - No LLM call made
        - Cost is 0
        - llm_config_id is None
        """
        service = ScriptGenerationService(mock_db_session)

        with patch.object(service.llm_selector, "select_config", return_value=None):
            result = await service._call_llm_for_script("Test prompt", mock_casters)

            assert "Speaker 1:" in result["script"]
            assert "Speaker 2:" in result["script"]
            assert result["casters_used"] == 2
            assert result["llm_config_id"] is None
            assert result["cost"] == 0.0

    @pytest.mark.asyncio
    async def test_call_llm_for_script_no_config_fallback_single_caster(
        self, mock_db_session, mock_casters
    ):
        """
        Test fallback with single caster.

        Expected behavior:
        - Single speaker fallback script
        - Only one caster used
        """
        service = ScriptGenerationService(mock_db_session)

        with patch.object(service.llm_selector, "select_config", return_value=None):
            result = await service._call_llm_for_script("Test prompt", [mock_casters[0]])

            assert result["script"].count("Speaker 1:") >= 1
            assert "Speaker 2:" not in result["script"]
            assert result["casters_used"] == 1

    @pytest.mark.asyncio
    async def test_call_llm_for_script_no_config_fallback_with_topic_context(
        self, mock_db_session, mock_casters
    ):
        """
        Test fallback script includes topic title from context.

        Expected behavior:
        - Topic title is included in fallback script
        """
        service = ScriptGenerationService(mock_db_session)

        with patch.object(service.llm_selector, "select_config", return_value=None):
            result = await service._call_llm_for_script(
                "Test prompt", mock_casters, context={"topic_title": "AI Innovation"}
            )

            assert "AI Innovation" in result["script"]

    @pytest.mark.asyncio
    async def test_call_llm_for_script_no_config_fallback_single_caster_with_topic(
        self, mock_db_session, mock_casters
    ):
        """
        Test fallback script with single caster and topic title.

        Expected behavior:
        - Single caster fallback script
        - Topic title is included
        - Only one speaker in script
        """
        service = ScriptGenerationService(mock_db_session)

        with patch.object(service.llm_selector, "select_config", return_value=None):
            result = await service._call_llm_for_script(
                "Test prompt",
                [mock_casters[0]],  # Single caster
                context={"topic_title": "Machine Learning"},
            )

            assert "Machine Learning" in result["script"]
            assert result["casters_used"] == 1
            assert "Speaker 1:" in result["script"]
            assert "Speaker 2:" not in result["script"]

    @pytest.mark.asyncio
    async def test_call_llm_for_script_llm_error_fallback(
        self, mock_db_session, mock_casters, mock_llm_config
    ):
        """
        Test fallback when LLM call fails.

        Expected behavior:
        - Returns fallback script on exception
        - Logs error
        - Cost is 0
        - llm_config_id is still set
        """
        service = ScriptGenerationService(mock_db_session)

        mock_client = AsyncMock()
        mock_client.chat_completion.side_effect = Exception("LLM API timeout")

        with (
            patch.object(service.llm_selector, "select_config", return_value=mock_llm_config),
            patch.object(service, "_create_llm_client", return_value=mock_client),
        ):
            result = await service._call_llm_for_script("Test prompt", mock_casters)

            assert "Speaker 1: Welcome to the show!" in result["script"]
            assert result["cost"] == 0.0
            assert result["llm_config_id"] == 1  # Config ID still recorded

    @pytest.mark.asyncio
    async def test_call_llm_for_script_limits_casters_used(
        self, mock_db_session, mock_casters, mock_llm_config
    ):
        """
        Test that casters_used is capped at available casters.

        Expected behavior:
        - If script mentions CASTER_5 but only 2 casters available
        - casters_used is limited to 2
        """
        service = ScriptGenerationService(mock_db_session)

        mock_client = AsyncMock()
        # Script mentions Speaker 5 which doesn't exist (only 2 casters available)
        mock_client.chat_completion.return_value = {
            "content": "Speaker 5: This shouldn't happen but LLM made a mistake",
            "tokens_input": 100,
            "tokens_output": 50,
        }

        with (
            patch.object(service.llm_selector, "select_config", return_value=mock_llm_config),
            patch.object(service, "_create_llm_client", return_value=mock_client),
        ):
            result = await service._call_llm_for_script("Test prompt", mock_casters)

            assert result["casters_used"] == 2  # Limited to available casters

    @pytest.mark.asyncio
    async def test_call_llm_for_script_no_speaker_pattern_defaults_to_all_casters(
        self, mock_db_session, mock_casters, mock_llm_config
    ):
        """
        Test that when no speaker pattern found, defaults to all casters.

        Expected behavior:
        - If script has no CASTER_N or Speaker N pattern
        - casters_used defaults to len(casters)
        """
        service = ScriptGenerationService(mock_db_session)

        mock_client = AsyncMock()
        mock_client.chat_completion.return_value = {
            "content": "This is a script without speaker labels",
            "tokens_input": 100,
            "tokens_output": 50,
        }

        with (
            patch.object(service.llm_selector, "select_config", return_value=mock_llm_config),
            patch.object(service, "_create_llm_client", return_value=mock_client),
        ):
            result = await service._call_llm_for_script("Test prompt", mock_casters)

            assert result["casters_used"] == 2  # Defaults to all casters

    def test_create_llm_client_ollama(self, mock_db_session):
        """
        Test creating Ollama client.

        Expected behavior:
        - Returns OllamaClient instance
        - Configured with correct model and endpoint
        """
        service = ScriptGenerationService(mock_db_session)

        config = Mock(spec=LLMConfiguration)
        config.provider_name = "ollama"
        config.model_name = "llama3.1"
        config.api_endpoint = "http://iw-dev-01:11434"

        # Patch in centralized factory module
        with patch("app.services.llm_client_factory.OllamaClient") as mock_ollama:
            client = service._create_llm_client(config)

            mock_ollama.assert_called_once_with(
                model_name="llama3.1", api_endpoint="http://iw-dev-01:11434"
            )

    def test_create_llm_client_openai(self, mock_db_session):
        """
        Test creating OpenAI client via centralized factory.

        Expected behavior:
        - Returns OpenAIClient instance
        - Configured with model and API key env var
        """
        service = ScriptGenerationService(mock_db_session)

        config = Mock(spec=LLMConfiguration)
        config.provider_name = "openai"
        config.model_name = "gpt-4o-mini"
        config.api_key_env_var = "OPENAI_API_KEY"

        # Patch in centralized factory module
        with patch("app.services.llm_client_factory.OpenAIClient") as mock_openai:
            client = service._create_llm_client(config)

            mock_openai.assert_called_once_with(
                model_name="gpt-4o-mini", api_key_env_var="OPENAI_API_KEY"
            )

    def test_create_llm_client_anthropic(self, mock_db_session):
        """
        Test creating Anthropic client via centralized factory.

        Expected behavior:
        - Returns AnthropicClient instance
        - Configured with model and API key env var
        """
        service = ScriptGenerationService(mock_db_session)

        config = Mock(spec=LLMConfiguration)
        config.provider_name = "anthropic"
        config.model_name = "claude-3-haiku"
        config.api_key_env_var = "ANTHROPIC_API_KEY"

        # Patch in centralized factory module
        with patch("app.services.llm_client_factory.AnthropicClient") as mock_anthropic:
            client = service._create_llm_client(config)

            mock_anthropic.assert_called_once_with(
                model_name="claude-3-haiku", api_key_env_var="ANTHROPIC_API_KEY"
            )

    def test_create_llm_client_unsupported_provider(self, mock_db_session):
        """
        Test error handling for unsupported provider.

        Expected behavior:
        - Raises ValueError for unknown provider (from centralized factory)
        """
        service = ScriptGenerationService(mock_db_session)

        config = Mock(spec=LLMConfiguration)
        config.provider_name = "unknown_provider"

        with pytest.raises(ValueError, match="Unsupported LLM provider: unknown_provider"):
            service._create_llm_client(config)

    @pytest.mark.asyncio
    async def test_multiple_segments_maintain_order(
        self, mock_db_session, mock_episode, mock_casters, mock_topic, mock_articles
    ):
        """
        Test that generating multiple segments maintains correct order.

        Expected behavior:
        - Order increments: 1, 2, 3, 4, 5
        - Each segment type has correct order
        """
        mock_db_session.get.return_value = mock_episode

        service = ScriptGenerationService(mock_db_session)

        # Mock all prompt building and LLM calls
        with (
            patch.object(service, "_build_intro_prompt", return_value="Intro"),
            patch.object(service, "_build_topic_prompt", return_value="Topic"),
            patch.object(service, "_build_transition_prompt", return_value="Transition"),
            patch.object(service, "_build_outro_prompt", return_value="Outro"),
            patch.object(
                service,
                "_call_llm_for_script",
                return_value={
                    "script": "Test script",
                    "casters_used": 2,
                    "llm_config_id": 1,
                    "cost": 0.01,
                },
            ),
            # F104: Mock news segment methods
            patch.object(
                service,
                "_get_news_config",
                new=AsyncMock(
                    return_value={
                        "news_article_duration": 90,
                        "news_intro_duration": 30,
                        "news_outro_duration": 20,
                        "news_intro_preview_count": 5,
                        "news_transition_styles": ["contrast", "connection"],
                    }
                ),
            ),
            patch.object(
                service, "_generate_news_intro", new=AsyncMock(return_value="Intro script")
            ),
            patch.object(
                service,
                "_generate_news_article_script",
                new=AsyncMock(return_value=("Article script", 0.01)),
            ),
            patch.object(
                service, "_generate_news_outro", new=AsyncMock(return_value="Outro script")
            ),
            patch.object(service, "_update_article_presentation_order", new=AsyncMock()),
        ):
            intro = await service.generate_intro_segment(1, mock_casters)
            # Use 5 min to ensure time for articles (not headlines mode)
            news = await service.generate_news_segment(
                1, mock_articles, mock_casters, target_duration_minutes=5
            )
            transition1 = await service.generate_transition_segment(
                1, "main_transition", "news", "topic", mock_casters
            )
            topic = await service.generate_topic_segment(1, mock_topic, mock_articles, mock_casters)
            outro = await service.generate_outro_segment(1, mock_casters)

            assert intro.segment_order == 1
            assert news.segment_order == 2
            assert transition1.segment_order == 3
            assert topic.segment_order == 4
            assert outro.segment_order == 5
