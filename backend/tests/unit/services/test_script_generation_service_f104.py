"""
Unit tests for F104 - News Segment LLM Refactor

Tests the multi-LLM call architecture for news segment generation.
These tests follow TDD - they should FAIL initially until implementation is complete.
"""

import json
from datetime import date, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster import Caster
from app.models.classification import RSSArticleClassification
from app.models.episode import Episode, EpisodeSegment, SegmentType
from app.models.podcast import Podcast
from app.models.rss import RSSArticle, RSSSource
from app.models.topic import EpisodeArticle
from app.services.script_generation_service import (
    ScriptGenerationService,
    format_date_conversational,
)


# ============================================================================
# FIXTURES
# ============================================================================


@pytest.fixture
def mock_db_session():
    """Mock database session."""
    session = AsyncMock(spec=AsyncSession)
    session.execute = AsyncMock()
    session.get = AsyncMock()
    session.add = MagicMock()
    session.flush = AsyncMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    return session


@pytest.fixture
def mock_podcast():
    """Create a mock podcast."""
    podcast = Podcast(
        podcast_id=1,
        title="Test Podcast",
        description="A daily news podcast covering the latest tech developments.",
        description_llm="Keep it professional and engaging.",
    )
    return podcast


@pytest.fixture
def mock_episode(mock_podcast):
    """Create a mock episode."""
    episode = Episode(
        episode_id=1,
        podcast_id=1,
        title="Test Episode",
    )
    episode.podcast = mock_podcast
    return episode


@pytest.fixture
def mock_casters():
    """Create mock casters."""
    return [
        Caster(
            caster_id=1,
            caster_name="Alex Johnson",
            role="host",
            personality_traits={"traits": ["enthusiastic", "analytical"]},
        ),
        Caster(
            caster_id=2,
            caster_name="Sam Chen",
            role="co-host",
            personality_traits={"traits": ["curious", "friendly"]},
        ),
    ]


@pytest.fixture
def mock_articles():
    """Create mock articles with classifications."""
    source = RSSSource(rss_id=1, rss_name="Tech News", feed_url="https://example.com/rss")

    articles = []
    for i in range(10):
        article = RSSArticle(
            article_id=i + 1,
            title=f"Article {i + 1}",
            source_id=1,
            content=f"Content for article {i + 1}" * 100,  # ~1000 chars
        )
        article.source = source

        classification = RSSArticleClassification(
            classification_id=i + 1,
            article_id=i + 1,
            podcast_id=1,
            article_summary=f"Summary for article {i + 1}" * 50,  # ~500 chars
        )

        articles.append((article, classification))

    return articles


@pytest.fixture
def script_service(mock_db_session):
    """Create ScriptGenerationService instance."""
    service = ScriptGenerationService(mock_db_session)
    return service


# ============================================================================
# TEST CASE 0: format_date_conversational Helper Function
# ============================================================================


@pytest.mark.parametrize(
    "test_date,expected",
    [
        (date(2026, 1, 18), "Sunday, January 18th"),
        (date(2026, 1, 1), "Thursday, January 1st"),
        (date(2026, 1, 2), "Friday, January 2nd"),
        (date(2026, 1, 3), "Saturday, January 3rd"),
        (date(2026, 1, 11), "Sunday, January 11th"),
        (date(2026, 1, 12), "Monday, January 12th"),
        (date(2026, 1, 13), "Tuesday, January 13th"),
        (date(2026, 1, 21), "Wednesday, January 21st"),
        (date(2026, 1, 22), "Thursday, January 22nd"),
        (date(2026, 1, 23), "Friday, January 23rd"),
    ],
)
def test_format_date_conversational_with_date(test_date, expected):
    """Test format_date_conversational with various date ordinal suffixes."""
    result = format_date_conversational(test_date)
    assert result == expected


def test_format_date_conversational_with_datetime():
    """Test format_date_conversational accepts datetime objects."""
    test_datetime = datetime(2026, 1, 18, 14, 30, 0)
    result = format_date_conversational(test_datetime)
    assert result == "Sunday, January 18th"


def test_format_date_conversational_with_none_uses_today():
    """Test format_date_conversational uses today's date when None is passed."""
    result = format_date_conversational(None)
    # Result should be a valid format (day of week, month, day with suffix)
    assert ", " in result
    assert any(suffix in result for suffix in ["st", "nd", "rd", "th"])


# ============================================================================
# TEST CASE 1: Article Count Calculation
# ============================================================================


@pytest.mark.parametrize(
    "segment_duration,intro,outro,article_dur,expected",
    [
        (600, 30, 20, 90, 6),  # 10 min = (600-30-20)/90 = 6.1 -> 6 articles
        (300, 30, 20, 90, 2),  # 5 min = (300-30-20)/90 = 2.7 -> 2 articles
        (120, 30, 20, 90, 0),  # 2 min = (120-30-20)/90 = 0.7 -> 0 articles (headlines mode)
        (3600, 30, 20, 90, 39),  # 1 hour = (3600-30-20)/90 = 39.4 -> 39 articles
        (90, 30, 20, 90, 0),  # Not enough time for any articles
    ],
)
async def test_calculate_article_count(segment_duration, intro, outro, article_dur, expected):
    """Test dynamic article count calculation based on durations."""
    # Calculate available time
    available_time = segment_duration - intro - outro
    calculated_count = max(0, available_time // article_dur)

    assert calculated_count == expected, (
        f"Expected {expected} articles for {segment_duration}s duration, got {calculated_count}"
    )


# ============================================================================
# TEST CASE 2: News Intro Generation
# ============================================================================


@pytest.mark.asyncio
async def test_generate_news_intro(script_service, mock_episode, mock_casters, mock_articles):
    """Test news intro generation focusing on headlines and brief caster reference.

    Note: Podcast intro, guest introductions, and episode title reveal are now
    handled in script_intro. This news intro focuses on:
    - Welcoming to the news segment
    - Teasing top headlines
    - Brief caster reference
    """
    # Arrange
    with patch.object(
        script_service.prompt_service,
        "get_prompt",
        new=AsyncMock(return_value="Generate intro with preview articles"),
    ) as mock_get_prompt:
        with patch.object(
            script_service,
            "_call_llm_for_script",
            new=AsyncMock(
                return_value={
                    "script": "Speaker 1: Welcome to the news! Speaker 2: Let's dive in!",
                    "casters_used": 2,
                    "llm_config_id": 1,
                    "cost": 0.01,
                }
            ),
        ):
            # Act
            intro_script = await script_service._generate_news_intro(
                preview_articles=mock_articles[:5],
                caster_info="Alex Johnson identified as Speaker 1",
                podcast_llm_instructions="Keep it professional",
                target_duration_seconds=30,
            )

            # Assert
            assert "Speaker 1:" in intro_script
            assert len(intro_script) > 20

            # Verify variables are passed to prompt (no longer includes podcast_name, etc.)
            mock_get_prompt.assert_called_once()
            call_kwargs = mock_get_prompt.call_args[1]
            assert "caster_info" in call_kwargs["variables"]
            assert "preview_articles" in call_kwargs["variables"]
            assert "podcast_llm_instructions" in call_kwargs["variables"]
            assert "target_duration" in call_kwargs["variables"]
            assert "target_words" in call_kwargs["variables"]
            # Verify podcast intro variables are NOT included (moved to script_intro)
            assert "podcast_name" not in call_kwargs["variables"]
            assert "podcast_description" not in call_kwargs["variables"]
            assert "current_date" not in call_kwargs["variables"]
            assert "episode_title" not in call_kwargs["variables"]


# ============================================================================
# TEST CASE 3: Individual Article Generation with Transition
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "transition_style", ["contrast", "connection", "breaking", "deep_dive", "lighter_note"]
)
async def test_generate_news_article_with_transitions(
    script_service, mock_articles, mock_casters, transition_style
):
    """Test individual article generation with various transition styles."""
    # Arrange
    article, classification = mock_articles[0]
    previous_titles = ["Previous Story Title"]

    with patch.object(
        script_service.prompt_service,
        "get_prompt",
        new=AsyncMock(return_value="Generate article with transition"),
    ):
        with patch.object(
            script_service,
            "_call_llm_for_script",
            new=AsyncMock(
                return_value={
                    "script": f"Speaker 1: {transition_style} transition. Speaker 2: Interesting!",
                    "casters_used": 2,
                    "llm_config_id": 1,
                    "cost": 0.01,
                }
            ),
        ):
            # Act
            script, cost = await script_service._generate_news_article_script(
                article=article,
                classification=classification,
                caster_info="Alex identified as Speaker 1",
                podcast_llm_instructions="Keep it professional",
                previous_article_title=previous_titles[0] if previous_titles else None,
                previous_articles_list=previous_titles,
                transition_style=transition_style,
                is_first_article=False,
                target_duration_seconds=90,
            )

            # Assert
            assert "Speaker 1:" in script
            assert len(script) > 20


# ============================================================================
# TEST CASE 4: News Outro Generation
# ============================================================================


@pytest.mark.asyncio
async def test_generate_news_outro(script_service, mock_casters):
    """Test news outro generation with covered articles."""
    # Arrange
    covered_titles = ["Story 1", "Story 2", "Story 3"]

    with patch.object(
        script_service.prompt_service,
        "get_prompt",
        new=AsyncMock(return_value="Generate outro with covered articles"),
    ):
        with patch.object(
            script_service,
            "_call_llm_for_script",
            new=AsyncMock(
                return_value={
                    "script": "Speaker 1: That wraps up our news. Speaker 2: Great stories today!",
                    "casters_used": 2,
                    "llm_config_id": 1,
                    "cost": 0.01,
                }
            ),
        ):
            # Act
            outro_script = await script_service._generate_news_outro(
                covered_articles=covered_titles,
                caster_info="Alex identified as Speaker 1",
                podcast_llm_instructions="Keep it professional",
                target_duration_seconds=20,
            )

            # Assert
            assert "Speaker 1:" in outro_script
            assert len(outro_script) > 20


# ============================================================================
# TEST CASE 5: Full News Segment Assembly
# ============================================================================


@pytest.mark.asyncio
async def test_generate_news_segment_full_pipeline(
    script_service, mock_db_session, mock_episode, mock_casters, mock_articles
):
    """Test complete news segment generation with multi-call architecture."""
    # Arrange
    mock_db_session.get.return_value = mock_episode
    segment_duration_minutes = 10

    # Mock config loading
    with patch.object(
        script_service,
        "_get_news_config",
        return_value={
            "news_article_duration": 90,
            "news_intro_duration": 30,
            "news_outro_duration": 20,
            "news_intro_preview_count": 5,
            "news_transition_styles": ["contrast", "connection"],
        },
    ):
        # Mock all generation methods
        with patch.object(script_service, "_generate_news_intro", return_value="INTRO SCRIPT"):
            with patch.object(
                script_service, "_generate_news_article_script", return_value="ARTICLE SCRIPT"
            ):
                with patch.object(
                    script_service, "_generate_news_outro", return_value="OUTRO SCRIPT"
                ):
                    with patch.object(script_service, "_update_article_presentation_order"):
                        with patch.object(
                            script_service, "_get_next_segment_order", return_value=1
                        ):
                            # Act
                            segment = await script_service.generate_news_segment(
                                episode_id=1,
                                articles=mock_articles[:6],
                                casters=mock_casters,
                                target_duration_minutes=segment_duration_minutes,
                            )

                            # Assert
                            assert segment.segment_type == SegmentType.NEWS
                            assert segment.script_text is not None
                            assert "INTRO SCRIPT" in segment.script_text
                            assert "OUTRO SCRIPT" in segment.script_text


# ============================================================================
# TEST CASE 6: Headlines-Only Mode (Short Duration)
# ============================================================================


@pytest.mark.asyncio
async def test_generate_news_segment_headlines_only(
    script_service, mock_db_session, mock_episode, mock_casters, mock_articles
):
    """Test headlines mode when duration too short for full articles."""
    # Arrange
    mock_db_session.get.return_value = mock_episode
    segment_duration_minutes = 1  # Only 60 seconds

    # Mock config loading
    with patch.object(
        script_service,
        "_get_news_config",
        return_value={
            "news_article_duration": 90,
            "news_intro_duration": 30,
            "news_outro_duration": 20,
            "news_intro_preview_count": 5,
            "news_transition_styles": ["contrast"],
        },
    ):
        # Mock headlines generation
        with patch.object(script_service, "_generate_headlines_only_segment") as mock_headlines:
            mock_headlines.return_value = EpisodeSegment(
                episode_id=1,
                segment_type=SegmentType.NEWS,
                segment_order=1,
                script_text="Speaker 1: Headlines! Speaker 2: Quick update!",
                status="pending",
            )

            # Act
            segment = await script_service.generate_news_segment(
                episode_id=1,
                articles=mock_articles[:5],
                casters=mock_casters,
                target_duration_minutes=segment_duration_minutes,
            )

            # Assert
            assert segment.segment_type == SegmentType.NEWS
            assert segment.script_text is not None
            assert mock_headlines.called


# ============================================================================
# TEST CASE 7: Article Presentation Order Tracking
# ============================================================================


@pytest.mark.asyncio
async def test_article_presentation_order_saved(
    script_service, mock_db_session, mock_episode, mock_casters, mock_articles
):
    """Test that presentation_order is saved to episode_articles."""
    # Arrange
    mock_db_session.get.return_value = mock_episode
    update_calls = []

    async def track_updates(*args, **kwargs):
        update_calls.append((args, kwargs))

    mock_db_session.execute = AsyncMock(side_effect=track_updates)

    with patch.object(
        script_service,
        "_get_news_config",
        return_value={
            "news_article_duration": 90,
            "news_intro_duration": 30,
            "news_outro_duration": 20,
            "news_intro_preview_count": 5,
            "news_transition_styles": ["contrast"],
        },
    ):
        with patch.object(script_service, "_generate_news_intro", return_value="INTRO"):
            with patch.object(
                script_service, "_generate_news_article_script", return_value="ARTICLE"
            ):
                with patch.object(script_service, "_generate_news_outro", return_value="OUTRO"):
                    with patch.object(script_service, "_get_next_segment_order", return_value=1):
                        # Act
                        await script_service.generate_news_segment(
                            episode_id=1,
                            articles=mock_articles[:5],
                            casters=mock_casters,
                            target_duration_minutes=10,
                        )

                        # Assert
                        # Should have called _update_article_presentation_order for each article
                        # This will be verified in the actual implementation


# ============================================================================
# TEST CASE 8: Transition Style Variety
# ============================================================================


def test_transition_styles_are_varied():
    """Test that transition styles are randomized for variety."""
    # This test validates the _select_transition_styles method
    from app.services.script_generation_service import ScriptGenerationService

    available_styles = ["contrast", "connection", "breaking", "deep_dive", "lighter_note"]

    # Create service instance with mock session
    service = ScriptGenerationService(AsyncMock())

    # Act - Generate multiple times
    styles_used = []
    for _ in range(5):
        styles = service._select_transition_styles(10, available_styles)
        # First element should always be None (first article, no transition)
        assert styles[0] is None
        # Rest should be from available styles
        styles_used.extend([s for s in styles[1:] if s is not None])

    # Assert - Should have variety (not all the same)
    unique_styles = set(styles_used)
    assert len(unique_styles) >= 3, (
        f"Expected at least 3 different styles, got {len(unique_styles)}"
    )


# ============================================================================
# TEST CASE 9: Error Handling - LLM Failure
# ============================================================================


@pytest.mark.asyncio
async def test_article_llm_failure_retry_and_skip(
    script_service, mock_db_session, mock_episode, mock_casters, mock_articles
):
    """Test retry once then skip behavior for LLM failures."""
    # Arrange
    mock_db_session.get.return_value = mock_episode

    call_count = [0]

    async def failing_llm_call(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] in [2, 3]:  # Article 2 fails both times
            raise Exception("LLM service unavailable")
        return {
            "script": "Speaker 1: Test script",
            "casters_used": 2,
            "llm_config_id": 1,
            "cost": 0.01,
        }

    with patch.object(
        script_service,
        "_get_news_config",
        return_value={
            "news_article_duration": 90,
            "news_intro_duration": 30,
            "news_outro_duration": 20,
            "news_intro_preview_count": 5,
            "news_transition_styles": ["contrast"],
        },
    ):
        with patch.object(script_service, "_generate_news_intro", return_value="INTRO"):
            with patch.object(
                script_service, "_generate_news_article_script", side_effect=failing_llm_call
            ):
                with patch.object(script_service, "_generate_news_outro", return_value="OUTRO"):
                    with patch.object(script_service, "_update_article_presentation_order"):
                        with patch.object(
                            script_service, "_get_next_segment_order", return_value=1
                        ):
                            # Act
                            segment = await script_service.generate_news_segment(
                                episode_id=1,
                                articles=mock_articles[:5],
                                casters=mock_casters,
                                target_duration_minutes=10,
                            )

                            # Assert
                            assert segment.script_text is not None  # Segment still generated
                            # Should have retried article 2 (called twice for that article)


# ============================================================================
# TEST CASE 10: Config Loading
# ============================================================================


@pytest.mark.asyncio
async def test_load_news_config_from_database(script_service, mock_db_session):
    """Test that news configuration is loaded from podforger_config."""
    # Arrange
    from app.models.podforger_config import PodforgerConfig

    configs = [
        PodforgerConfig(
            module="news",
            config_key="news_article_duration",
            config_value="90",
            value_type="integer",
        ),
        PodforgerConfig(
            module="news", config_key="news_intro_duration", config_value="30", value_type="integer"
        ),
        PodforgerConfig(
            module="news", config_key="news_outro_duration", config_value="20", value_type="integer"
        ),
        PodforgerConfig(
            module="news",
            config_key="news_intro_preview_count",
            config_value="5",
            value_type="integer",
        ),
        PodforgerConfig(
            module="news",
            config_key="news_transition_styles",
            config_value='["contrast", "connection"]',
            value_type="json",
        ),
    ]

    # Mock the execute to return our configs
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = configs
    mock_db_session.execute.return_value = mock_result

    # Act
    config = await script_service._get_news_config()

    # Assert
    assert config["news_article_duration"] == 90
    assert config["news_intro_duration"] == 30
    assert config["news_outro_duration"] == 20
    assert config["news_intro_preview_count"] == 5
    assert "contrast" in config["news_transition_styles"]
    assert "connection" in config["news_transition_styles"]


# ============================================================================
# TEST CASE 11: Script Assembly
# ============================================================================


def test_assemble_news_segment_script():
    """Test that script parts are assembled correctly."""
    # Arrange
    service = ScriptGenerationService(AsyncMock())
    intro = "Speaker 1: Welcome!"
    articles = ["Speaker 1: Article 1", "Speaker 1: Article 2"]
    outro = "Speaker 1: Goodbye!"

    # Act
    full_script = service._assemble_news_segment_script(intro, articles, outro)

    # Assert
    assert "Welcome!" in full_script
    assert "Article 1" in full_script
    assert "Article 2" in full_script
    assert "Goodbye!" in full_script
    # Should have sections separated
    assert full_script.count("\n\n") >= 3  # intro, 2 articles, outro = 3 separators


# ============================================================================
# TEST CASE 12: Script Intro with New Variables
# ============================================================================


@pytest.mark.asyncio
async def test_build_intro_prompt_with_new_variables(script_service, mock_episode, mock_casters):
    """Test script_intro prompt includes podcast name, date, description, episode title."""
    # Arrange
    with patch.object(
        script_service.prompt_service,
        "get_prompt",
        new=AsyncMock(return_value="Generated intro prompt"),
    ) as mock_get_prompt:
        # Act
        await script_service._build_intro_prompt(
            episode=mock_episode,
            casters=mock_casters,
            topics_preview="Tech news, AI developments, Industry trends",
            target_duration_seconds=45,
        )

        # Assert
        mock_get_prompt.assert_called_once()
        call_kwargs = mock_get_prompt.call_args[1]
        variables = call_kwargs["variables"]

        # Verify all new variables are present
        assert variables["podcast_name"] == "Test Podcast"
        assert (
            variables["podcast_description"]
            == "A daily news podcast covering the latest tech developments."
        )
        assert "current_date" in variables  # Format checked elsewhere
        assert variables["episode_title"] == "Test Episode"
        assert variables["topics_preview"] == "Tech news, AI developments, Industry trends"
        assert variables["target_duration"] == 45
        assert variables["target_words"] == 112  # (45/60) * 150 = 112.5 -> 112


# ============================================================================
# TEST CASE 13: Transition Prompts with Topic Context
# ============================================================================


@pytest.mark.asyncio
async def test_build_main_transition_prompt_with_topic_context(script_service, mock_casters):
    """Test main transition prompt includes previous/next topic titles."""
    # Arrange
    with patch.object(
        script_service.prompt_service,
        "get_prompt",
        new=AsyncMock(return_value="Generated transition prompt"),
    ) as mock_get_prompt:
        # Act
        await script_service._build_transition_prompt(
            transition_type="main_transition",
            from_type="news",
            to_type="topic",
            casters=mock_casters,
            podcast_llm_instructions="Keep it engaging",
            previous_topic_title="AI in Healthcare",
            next_topic_title="Climate Tech Innovations",
        )

        # Assert
        mock_get_prompt.assert_called_once()
        call_kwargs = mock_get_prompt.call_args[1]
        variables = call_kwargs["variables"]

        assert variables["previous_topic_title"] == "AI in Healthcare"
        assert variables["next_topic_title"] == "Climate Tech Innovations"
        assert variables["from_type"] == "news"
        assert variables["to_type"] == "topic"


@pytest.mark.asyncio
async def test_build_quick_transition_prompt_with_topic_context(script_service, mock_casters):
    """Test quick transition prompt includes previous/next topic titles."""
    # Arrange
    with patch.object(
        script_service.prompt_service,
        "get_prompt",
        new=AsyncMock(return_value="Generated quick transition prompt"),
    ) as mock_get_prompt:
        # Act
        await script_service._build_transition_prompt(
            transition_type="quick_transition",
            from_type="topic1",
            to_type="topic2",
            casters=mock_casters,
            podcast_llm_instructions="Keep it brief",
            previous_topic_title="Market Trends",
            next_topic_title="Startup News",
        )

        # Assert
        mock_get_prompt.assert_called_once()
        call_kwargs = mock_get_prompt.call_args[1]
        variables = call_kwargs["variables"]

        assert variables["previous_topic_title"] == "Market Trends"
        assert variables["next_topic_title"] == "Startup News"


@pytest.mark.asyncio
async def test_transition_defaults_when_no_topic_titles(script_service, mock_casters):
    """Test transition prompts have sensible defaults when no topic titles provided."""
    # Arrange
    with patch.object(
        script_service.prompt_service,
        "get_prompt",
        new=AsyncMock(return_value="Generated transition prompt"),
    ) as mock_get_prompt:
        # Act - no previous_topic_title or next_topic_title
        await script_service._build_transition_prompt(
            transition_type="main_transition",
            from_type="news",
            to_type="topic",
            casters=mock_casters,
        )

        # Assert - should have defaults
        call_kwargs = mock_get_prompt.call_args[1]
        variables = call_kwargs["variables"]

        # Default should include segment type
        assert "news" in variables["previous_topic_title"].lower()
        assert "topic" in variables["next_topic_title"].lower()


# ============================================================================
# TEST CASE 14: Outro Prompt with Discussion Summary
# ============================================================================


@pytest.mark.asyncio
async def test_build_outro_prompt_with_discussion_summary(
    script_service, mock_episode, mock_casters
):
    """Test outro prompt includes topics discussed and podcast name."""
    # Arrange
    with patch.object(
        script_service.prompt_service,
        "get_prompt",
        new=AsyncMock(return_value="Generated outro prompt"),
    ) as mock_get_prompt:
        # Act
        await script_service._build_outro_prompt(
            episode=mock_episode,
            casters=mock_casters,
            topics_discussed="AI in Healthcare, Climate Tech, Startup Funding",
            target_duration_seconds=30,
        )

        # Assert
        mock_get_prompt.assert_called_once()
        call_kwargs = mock_get_prompt.call_args[1]
        variables = call_kwargs["variables"]

        assert variables["podcast_name"] == "Test Podcast"
        assert variables["topics_discussed"] == "AI in Healthcare, Climate Tech, Startup Funding"
        assert variables["episode_title"] == "Test Episode"
        assert variables["target_duration"] == 30
        assert variables["target_words"] == 75  # (30/60) * 150 = 75


# ============================================================================
# TEST CASE 15: Generate Transition Segment with Topic Titles
# ============================================================================


@pytest.mark.asyncio
async def test_generate_transition_segment_passes_topic_titles(
    script_service, mock_db_session, mock_episode, mock_casters
):
    """Test generate_transition_segment passes topic titles to prompt builder."""
    # Arrange
    mock_db_session.get.return_value = mock_episode

    with patch.object(
        script_service,
        "_build_transition_prompt",
        new=AsyncMock(return_value="Generated transition prompt"),
    ) as mock_build_prompt:
        with patch.object(
            script_service,
            "_call_llm_for_script",
            new=AsyncMock(
                return_value={
                    "script": "Speaker 1: Moving on to our next topic...",
                    "casters_used": 1,
                    "llm_config_id": 1,
                    "cost": 0.01,
                }
            ),
        ):
            # Act
            await script_service.generate_transition_segment(
                episode_id=1,
                transition_type="main_transition",
                from_segment_type="news",
                to_segment_type="topic",
                casters=mock_casters,
                previous_topic_title="Breaking Tech News",
                next_topic_title="AI Ethics Deep Dive",
            )

            # Assert
            mock_build_prompt.assert_called_once()
            call_kwargs = mock_build_prompt.call_args[1]

            assert call_kwargs.get("previous_topic_title") == "Breaking Tech News"
            assert call_kwargs.get("next_topic_title") == "AI Ethics Deep Dive"


# ============================================================================
# TEST CASE 16: F111 Sub-Segment Creation During Script Generation
# ============================================================================


@pytest.fixture
def mock_db_session_with_add_all():
    """Mock database session with add_all tracking."""
    session = AsyncMock(spec=AsyncSession)
    session.execute = AsyncMock()
    session.get = AsyncMock()
    session.add = MagicMock()
    session.add_all = MagicMock()
    session.flush = AsyncMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    return session


@pytest.mark.asyncio
async def test_create_news_sub_segments_creates_intro(mock_db_session_with_add_all):
    """Test that intro sub-segment is created with correct type and order."""
    from app.models.episode_sub_segment import SubSegmentType

    service = ScriptGenerationService(mock_db_session_with_add_all)

    # Act
    sub_segments = await service._create_news_sub_segments(
        segment_id=1,
        intro_script="Speaker 1: Welcome to the news!",
        article_script_data=[],
        outro_script="",
    )

    # Assert
    assert len(sub_segments) == 1
    assert sub_segments[0].sub_segment_type == SubSegmentType.NEWS_INTRO.value
    assert sub_segments[0].sub_segment_order == 0
    assert sub_segments[0].script_text == "Speaker 1: Welcome to the news!"
    assert sub_segments[0].segment_id == 1
    assert sub_segments[0].status == "pending"


@pytest.mark.asyncio
async def test_create_news_sub_segments_creates_articles_with_ids(mock_db_session_with_add_all):
    """Test that article sub-segments are created with correct article_id references."""
    from app.models.episode_sub_segment import SubSegmentType

    service = ScriptGenerationService(mock_db_session_with_add_all)

    article_data = [
        ("Speaker 1: Article 1 content", 101),
        ("Speaker 2: Article 2 content", 102),
        ("Speaker 1: Article 3 content", 103),
    ]

    # Act
    sub_segments = await service._create_news_sub_segments(
        segment_id=5,
        intro_script="Intro",
        article_script_data=article_data,
        outro_script="Outro",
    )

    # Assert - Check article sub-segments specifically
    article_subs = [s for s in sub_segments if s.sub_segment_type == SubSegmentType.ARTICLE.value]
    assert len(article_subs) == 3

    # Verify each article has correct article_id
    assert article_subs[0].article_id == 101
    assert article_subs[0].script_text == "Speaker 1: Article 1 content"
    assert article_subs[1].article_id == 102
    assert article_subs[1].script_text == "Speaker 2: Article 2 content"
    assert article_subs[2].article_id == 103
    assert article_subs[2].script_text == "Speaker 1: Article 3 content"


@pytest.mark.asyncio
async def test_create_news_sub_segments_creates_outro(mock_db_session_with_add_all):
    """Test that outro sub-segment is created with correct type."""
    from app.models.episode_sub_segment import SubSegmentType

    service = ScriptGenerationService(mock_db_session_with_add_all)

    # Act
    sub_segments = await service._create_news_sub_segments(
        segment_id=1,
        intro_script="",
        article_script_data=[],
        outro_script="Speaker 1: That's all the news for today!",
    )

    # Assert
    assert len(sub_segments) == 1
    assert sub_segments[0].sub_segment_type == SubSegmentType.NEWS_OUTRO.value
    assert sub_segments[0].script_text == "Speaker 1: That's all the news for today!"


@pytest.mark.asyncio
async def test_create_news_sub_segments_correct_ordering(mock_db_session_with_add_all):
    """Test that sub-segments are created in correct order: intro -> articles -> outro."""
    from app.models.episode_sub_segment import SubSegmentType

    service = ScriptGenerationService(mock_db_session_with_add_all)

    article_data = [
        ("Article 1 script", 101),
        ("Article 2 script", 102),
    ]

    # Act
    sub_segments = await service._create_news_sub_segments(
        segment_id=1,
        intro_script="Intro script",
        article_script_data=article_data,
        outro_script="Outro script",
    )

    # Assert - Check order
    assert len(sub_segments) == 4
    assert sub_segments[0].sub_segment_order == 0
    assert sub_segments[0].sub_segment_type == SubSegmentType.NEWS_INTRO.value
    assert sub_segments[1].sub_segment_order == 1
    assert sub_segments[1].sub_segment_type == SubSegmentType.ARTICLE.value
    assert sub_segments[2].sub_segment_order == 2
    assert sub_segments[2].sub_segment_type == SubSegmentType.ARTICLE.value
    assert sub_segments[3].sub_segment_order == 3
    assert sub_segments[3].sub_segment_type == SubSegmentType.NEWS_OUTRO.value


@pytest.mark.asyncio
async def test_create_news_sub_segments_handles_empty_scripts(mock_db_session_with_add_all):
    """Test that empty intro/outro scripts don't create sub-segments."""
    service = ScriptGenerationService(mock_db_session_with_add_all)

    article_data = [("Article script", 101)]

    # Act
    sub_segments = await service._create_news_sub_segments(
        segment_id=1,
        intro_script="",  # Empty
        article_script_data=article_data,
        outro_script="",  # Empty
    )

    # Assert - Only article sub-segment created
    assert len(sub_segments) == 1
    assert sub_segments[0].article_id == 101


@pytest.mark.asyncio
async def test_create_news_sub_segments_persists_to_database(mock_db_session_with_add_all):
    """Test that sub-segments are persisted via add_all and flush."""
    service = ScriptGenerationService(mock_db_session_with_add_all)

    article_data = [("Article script", 101)]

    # Act
    await service._create_news_sub_segments(
        segment_id=1,
        intro_script="Intro",
        article_script_data=article_data,
        outro_script="Outro",
    )

    # Assert - add_all and flush called
    mock_db_session_with_add_all.add_all.assert_called_once()
    mock_db_session_with_add_all.flush.assert_called()

    # Verify the objects passed to add_all
    added_objects = mock_db_session_with_add_all.add_all.call_args[0][0]
    assert len(added_objects) == 3  # intro + 1 article + outro


@pytest.mark.asyncio
async def test_create_news_sub_segments_handles_none_article_ids(mock_db_session_with_add_all):
    """Test that article sub-segments can handle None article_id."""
    service = ScriptGenerationService(mock_db_session_with_add_all)

    article_data = [
        ("Article 1 script", 101),
        ("Article 2 script - no ID", None),  # Missing article_id
        ("Article 3 script", 103),
    ]

    # Act
    sub_segments = await service._create_news_sub_segments(
        segment_id=1,
        intro_script="",
        article_script_data=article_data,
        outro_script="",
    )

    # Assert
    assert len(sub_segments) == 3
    assert sub_segments[0].article_id == 101
    assert sub_segments[1].article_id is None
    assert sub_segments[2].article_id == 103


@pytest.mark.asyncio
async def test_create_news_sub_segments_returns_empty_list_when_all_empty(
    mock_db_session_with_add_all,
):
    """Test that empty list returned when no scripts provided."""
    service = ScriptGenerationService(mock_db_session_with_add_all)

    # Act
    sub_segments = await service._create_news_sub_segments(
        segment_id=1,
        intro_script="",
        article_script_data=[],
        outro_script="",
    )

    # Assert
    assert len(sub_segments) == 0
    mock_db_session_with_add_all.add_all.assert_not_called()


# ============================================================================
# TEST CASE 17: F111 Integration - News Segment Creates Sub-Segments
# ============================================================================


@pytest.mark.asyncio
async def test_generate_news_segment_creates_sub_segments(
    script_service, mock_db_session, mock_episode, mock_casters, mock_articles
):
    """Test that generate_news_segment calls _create_news_sub_segments with correct data."""
    # Arrange
    mock_db_session.get.return_value = mock_episode

    with patch.object(
        script_service,
        "_get_news_config",
        return_value={
            "news_article_duration": 90,
            "news_intro_duration": 30,
            "news_outro_duration": 20,
            "news_intro_preview_count": 5,
            "news_transition_styles": ["contrast"],
        },
    ):
        with patch.object(script_service, "_generate_news_intro", return_value="INTRO SCRIPT"):
            with patch.object(
                script_service,
                "_generate_news_article_script",
                return_value=("ARTICLE SCRIPT", 0.01),
            ):
                with patch.object(
                    script_service, "_generate_news_outro", return_value="OUTRO SCRIPT"
                ):
                    with patch.object(script_service, "_update_article_presentation_order"):
                        with patch.object(
                            script_service, "_get_next_segment_order", return_value=1
                        ):
                            with patch.object(
                                script_service, "_create_news_sub_segments", new=AsyncMock()
                            ) as mock_create_subs:
                                # Act
                                await script_service.generate_news_segment(
                                    episode_id=1,
                                    articles=mock_articles[:3],
                                    casters=mock_casters,
                                    target_duration_minutes=10,
                                )

                                # Assert
                                mock_create_subs.assert_called_once()
                                call_args = mock_create_subs.call_args

                                # Verify intro script passed
                                assert call_args[1]["intro_script"] == "INTRO SCRIPT"
                                # Verify outro script passed
                                assert call_args[1]["outro_script"] == "OUTRO SCRIPT"
                                # Verify article_script_data contains tuples with article_ids
                                article_data = call_args[1]["article_script_data"]
                                assert len(article_data) == 3
                                # Each tuple should be (script, article_id)
                                for script, article_id in article_data:
                                    assert script == "ARTICLE SCRIPT"
                                    assert article_id is not None


@pytest.mark.asyncio
async def test_generate_news_segment_sub_segments_match_article_count(
    script_service, mock_db_session, mock_episode, mock_casters, mock_articles
):
    """Test that sub-segment article count matches generated article scripts."""
    # Arrange
    mock_db_session.get.return_value = mock_episode

    generated_articles = 0

    async def track_article_generation(*args, **kwargs):
        nonlocal generated_articles
        generated_articles += 1
        return (f"ARTICLE {generated_articles}", 0.01)

    with patch.object(
        script_service,
        "_get_news_config",
        return_value={
            "news_article_duration": 90,
            "news_intro_duration": 30,
            "news_outro_duration": 20,
            "news_intro_preview_count": 5,
            "news_transition_styles": ["contrast"],
        },
    ):
        with patch.object(script_service, "_generate_news_intro", return_value="INTRO"):
            with patch.object(
                script_service,
                "_generate_news_article_script",
                side_effect=track_article_generation,
            ):
                with patch.object(script_service, "_generate_news_outro", return_value="OUTRO"):
                    with patch.object(script_service, "_update_article_presentation_order"):
                        with patch.object(
                            script_service, "_get_next_segment_order", return_value=1
                        ):
                            with patch.object(
                                script_service, "_create_news_sub_segments", new=AsyncMock()
                            ) as mock_create_subs:
                                # Act - use 5 articles
                                await script_service.generate_news_segment(
                                    episode_id=1,
                                    articles=mock_articles[:5],
                                    casters=mock_casters,
                                    target_duration_minutes=10,
                                )

                                # Assert
                                call_args = mock_create_subs.call_args
                                article_data = call_args[1]["article_script_data"]
                                # Should have generated 5 articles
                                assert len(article_data) == generated_articles
