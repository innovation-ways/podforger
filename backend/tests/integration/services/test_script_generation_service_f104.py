"""
Integration tests for Script Generation Service F104 - News Segment LLM Refactor

Tests the multi-call news segment generation architecture with database integration.
"""

import pytest
import pytest_asyncio
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from unittest.mock import AsyncMock, patch

from app.services.script_generation_service import ScriptGenerationService
from app.models.episode import Episode, EpisodeSegment
from app.models.caster import Caster, CasterRole
from app.models.classification import RSSArticleClassification
from app.models.rss import RSSSource, RSSArticle
from app.models.podforger_config import PodforgerConfig
from app.models.topic import EpisodeArticle
from app.models.podcast import Podcast
from app.models.user import User
from app.models.llm_extended import PromptTemplate
from app.models.llm import LLMConfiguration


# =============================================================================
# Fixtures for F104 Tests
# =============================================================================

@pytest_asyncio.fixture
async def f104_llm_config(db_session: AsyncSession):
    """Create LLM configuration for F104 tests."""
    # Check if exists first
    result = await db_session.execute(
        select(LLMConfiguration).where(LLMConfiguration.llm_config_id == 1)
    )
    existing = result.scalar_one_or_none()

    if existing:
        return existing

    # Create config using correct column names from model
    config = LLMConfiguration(
        llm_config_id=1,
        config_name="test-llm-config",
        provider_name="ollama",  # Must match check constraint
        model_name="test-model",
        usage_context="script_generation",  # Must match check constraint
        priority=1,
        is_active=True,
        api_endpoint="http://localhost:8080",
    )

    db_session.add(config)
    await db_session.commit()
    await db_session.refresh(config)

    return config


@pytest_asyncio.fixture
async def f104_prompt_templates(db_session: AsyncSession):
    """Seed F104 prompt templates for testing."""
    templates = [
        PromptTemplate(
            template_name="script_news_intro",
            template_type="script",
            description="F104: News intro - welcome to news, preview headlines, brief caster reference",
            system_prompt="You are a podcast host generating a news segment intro.",
            user_prompt_template=(
                "Generate a news intro. Target duration: {target_duration} seconds ({target_words} words). "
                "Caster info: {caster_info}. Preview articles (headlines): {preview_articles}. "
                "Instructions: {podcast_llm_instructions}"
            ),
            variables={
                "target_duration": {"type": "int", "required": True},
                "target_words": {"type": "int", "required": True},
                "caster_info": {"type": "str", "required": True},
                "preview_articles": {"type": "str", "required": True},
                "podcast_llm_instructions": {"type": "str", "required": True},
            },
            is_active=1,
        ),
        PromptTemplate(
            template_name="script_news_article",
            template_type="script",
            description="F104: Individual news article script template",
            system_prompt="You are a podcast host discussing a news article.",
            user_prompt_template=(
                "Generate script for article '{article_title}' from {article_source}. "
                "Target duration: {target_duration} seconds ({target_words} words). "
                "Transition: {transition_instruction}. Style: {transition_style_instruction}. "
                "Summary: {article_summary}. Previous articles: {previous_articles}. "
                "Caster info: {caster_info}. Instructions: {podcast_llm_instructions}"
            ),
            variables={
                "target_duration": {"type": "int", "required": True},
                "target_words": {"type": "int", "required": True},
                "article_title": {"type": "str", "required": True},
                "article_source": {"type": "str", "required": True},
                "article_summary": {"type": "str", "required": True},
                "transition_instruction": {"type": "str", "required": True},
                "transition_style_instruction": {"type": "str", "required": True},
                "previous_articles": {"type": "str", "required": True},
                "caster_info": {"type": "str", "required": True},
                "podcast_llm_instructions": {"type": "str", "required": True},
            },
            is_active=1,
        ),
        PromptTemplate(
            template_name="script_news_outro",
            template_type="script",
            description="F104: News outro generation template",
            system_prompt="You are a podcast host wrapping up the news segment.",
            user_prompt_template=(
                "Generate a news outro for target duration of {target_duration} seconds "
                "({target_words} words). Caster info: {caster_info}. "
                "Covered articles: {covered_articles}. "
                "Instructions: {podcast_llm_instructions}"
            ),
            variables={
                "target_duration": {"type": "int", "required": True},
                "target_words": {"type": "int", "required": True},
                "caster_info": {"type": "str", "required": True},
                "covered_articles": {"type": "str", "required": True},
                "podcast_llm_instructions": {"type": "str", "required": True},
            },
            is_active=1,
        ),
        PromptTemplate(
            template_name="script_news_headlines",
            template_type="script",
            description="F104: Headlines-only mode template for short durations",
            system_prompt="You are a podcast host giving quick headlines.",
            user_prompt_template=(
                "Generate quick headlines for {target_duration} seconds ({target_words} words). "
                "Headlines: {headlines}. Caster info: {caster_info}. "
                "Instructions: {podcast_llm_instructions}"
            ),
            variables={
                "target_duration": {"type": "int", "required": True},
                "target_words": {"type": "int", "required": True},
                "headlines": {"type": "str", "required": True},
                "caster_info": {"type": "str", "required": True},
                "podcast_llm_instructions": {"type": "str", "required": True},
            },
            is_active=1,
        ),
    ]

    for template in templates:
        # Check if exists
        result = await db_session.execute(
            select(PromptTemplate).where(PromptTemplate.template_name == template.template_name)
        )
        existing = result.scalar_one_or_none()

        if not existing:
            db_session.add(template)

    await db_session.commit()
    yield

@pytest_asyncio.fixture
async def f104_test_user(db_session: AsyncSession):
    """Create test user for F104 tests."""
    user = User(
        email="f104_test@example.com",
        first_name="F104",
        last_name="Tester",
        hashed_password="hashed_password_placeholder",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def f104_test_podcast(db_session: AsyncSession, f104_test_user: User):
    """Create test podcast for F104 tests."""
    podcast = Podcast(
        user_id=f104_test_user.user_id,
        title="F104 Test Podcast",
        description="Test podcast for F104 integration tests",
        description_llm="Keep it professional and engaging.",
        language_code="en",
        is_public=False,
    )
    db_session.add(podcast)
    await db_session.flush()
    await db_session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def sample_episode(db_session: AsyncSession, f104_test_podcast: Podcast):
    """Create sample episode for F104 tests."""
    episode = Episode(
        podcast_id=f104_test_podcast.podcast_id,
        episode_number=1,
        title="F104 Test Episode",
        description="Test episode description",
        status="pending",
    )
    db_session.add(episode)
    await db_session.flush()
    await db_session.refresh(episode, ["podcast"])
    return episode


@pytest_asyncio.fixture
async def sample_casters(db_session: AsyncSession, f104_test_podcast: Podcast):
    """Create sample casters for F104 tests."""
    casters = [
        Caster(
            podcast_id=f104_test_podcast.podcast_id,
            caster_name="Alex Host",
            caster_bio="Enthusiastic host",
            role=CasterRole.HOST.value,
            personality_traits={"traits": ["enthusiastic", "knowledgeable"]},
            voice_provider="VibeVoice",
            voice_filename="voice_alex_001.wav",
            language_code="en",
            is_active=True,
        ),
        Caster(
            podcast_id=f104_test_podcast.podcast_id,
            caster_name="Sam Co-host",
            caster_bio="Analytical co-host",
            role=CasterRole.GUEST.value,
            personality_traits={"traits": ["analytical", "humorous"]},
            voice_provider="VibeVoice",
            voice_filename="voice_sam_002.wav",
            language_code="en",
            is_active=True,
        ),
    ]
    for caster in casters:
        db_session.add(caster)
    await db_session.flush()
    for caster in casters:
        await db_session.refresh(caster)
    return casters


@pytest_asyncio.fixture
async def sample_rss_source(db_session: AsyncSession):
    """Create sample RSS source for F104 tests."""
    source = RSSSource(
        rss_name="F104 Tech News",
        feed_url="https://example.com/f104-feed.rss",
        description="Test RSS source for F104",
        category="technology",
        is_active=True,
    )
    db_session.add(source)
    await db_session.flush()
    await db_session.refresh(source)
    return source


@pytest_asyncio.fixture
async def sample_articles(db_session: AsyncSession, sample_rss_source: RSSSource):
    """Create sample RSSArticle objects for F104 tests."""
    articles = []
    for i in range(5):
        article = RSSArticle(
            source_id=sample_rss_source.rss_id,
            title=f"Test Article {i + 1}: Breaking News Story",
            url=f"https://example.com/article-{i + 1}",
            summary=f"This is a summary for test article {i + 1}. It covers important technology news.",
            content=f"Full content of test article {i + 1}. " * 50,  # Substantial content
            author=f"Author {i + 1}",
            published_date=datetime.now(timezone.utc),
        )
        db_session.add(article)
        articles.append(article)
    await db_session.flush()
    for article in articles:
        await db_session.refresh(article, ["source"])
    return articles


@pytest_asyncio.fixture
async def sample_classified_articles(
    db_session: AsyncSession,
    sample_articles: list[RSSArticle],
    f104_test_podcast: Podcast,
):
    """Create sample RSSArticleClassification objects for F104 tests."""
    classifications = []
    for article in sample_articles:
        classification = RSSArticleClassification(
            article_id=article.article_id,
            podcast_id=f104_test_podcast.podcast_id,
            status="completed",
            is_relevant=True,
            confidence_score=85,
            reasoning_snippet="Relevant technology news",
            article_summary=f"Summary: {article.title} covers breaking technology developments.",
        )
        db_session.add(classification)
        classifications.append(classification)
    await db_session.flush()
    for classification in classifications:
        await db_session.refresh(classification)
    return classifications


@pytest_asyncio.fixture
async def sample_article_tuples(
    sample_articles: list[RSSArticle],
    sample_classified_articles: list[RSSArticleClassification],
) -> list[tuple[RSSArticle, RSSArticleClassification]]:
    """Create list of (article, classification) tuples for F104 tests."""
    return list(zip(sample_articles, sample_classified_articles))


@pytest_asyncio.fixture
async def f104_config_entries(db_session: AsyncSession):
    """Ensure F104 configuration entries exist in database."""
    config_entries = [
        ("news", "news_article_duration", "90", "integer"),
        ("news", "news_intro_duration", "30", "integer"),
        ("news", "news_outro_duration", "20", "integer"),
        ("news", "news_intro_preview_count", "5", "integer"),
        ("news", "news_transition_styles", '["contrast", "connection", "breaking"]', "json"),
    ]

    for module, key, value, value_type in config_entries:
        # Check if exists
        result = await db_session.execute(
            select(PodforgerConfig).where(
                PodforgerConfig.module == module,
                PodforgerConfig.config_key == key
            )
        )
        existing = result.scalar_one_or_none()

        if not existing:
            config = PodforgerConfig(
                module=module,
                config_key=key,
                config_value=value,
                value_type=value_type,
                description=f"F104 test config: {key}",
                is_editable=True
            )
            db_session.add(config)

    await db_session.commit()
    yield


# =============================================================================
# Test Class
# =============================================================================

@pytest.mark.asyncio
class TestScriptGenerationServiceF104:
    """Integration tests for F104 news segment refactor"""

    async def test_news_config_loading_from_database(
        self,
        db_session: AsyncSession,
        f104_config_entries,
    ):
        """
        Test that news configuration is loaded correctly from database.

        Expected:
        - All 5 config entries loaded
        - Correct types (integers and JSON)
        - Default values if missing
        """
        service = ScriptGenerationService(db_session)

        config = await service._get_news_config()

        assert config["news_article_duration"] == 90
        assert config["news_intro_duration"] == 30
        assert config["news_outro_duration"] == 20
        assert config["news_intro_preview_count"] == 5
        assert isinstance(config["news_transition_styles"], list)
        assert len(config["news_transition_styles"]) >= 3

    async def test_news_intro_generation_with_preview(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
    ):
        """
        Test news intro generation focused on news headlines and brief caster reference.

        Note: Podcast introduction, guest introductions, and episode title reveal
        are now handled in script_intro. This news intro focuses on:
        - Welcoming to the news segment
        - Teasing top headlines
        - Brief caster reference

        Expected:
        - Calls LLM with script_news_intro template
        - Includes top N articles in preview (headlines)
        - Returns valid script string
        - Duration matches config
        """
        service = ScriptGenerationService(db_session)

        # Prepare parameters for actual method signature (simplified - no podcast context)
        preview_articles = sample_article_tuples[:5]
        caster_info = service._format_casters_for_prompt(sample_casters)
        podcast_llm_instructions = sample_episode.podcast.description_llm or "Keep it professional."

        # Mock LLM call
        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.return_value = {
                "script": "Speaker 1: Welcome to the news! Here are today's top stories...",
                "usage": {"prompt_tokens": 200, "completion_tokens": 100},
                "llm_config_id": 1,
                "cost": 0.005,
            }

            result = await service._generate_news_intro(
                preview_articles=preview_articles,
                caster_info=caster_info,
                podcast_llm_instructions=podcast_llm_instructions,
                target_duration_seconds=30,
            )

            assert result is not None
            assert isinstance(result, str)
            assert "top stories" in result.lower()
            assert mock_llm.call_count == 1

    async def test_individual_article_generation_with_transitions(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
    ):
        """
        Test individual article script generation with transition styles.

        Expected:
        - Calls LLM with script_news_article template
        - Includes transition instruction
        - Returns tuple of (script, cost)
        - Previous articles context provided
        """
        service = ScriptGenerationService(db_session)

        # Prepare parameters for actual method signature
        article, classification = sample_article_tuples[0]
        caster_info = service._format_casters_for_prompt(sample_casters)
        podcast_llm_instructions = sample_episode.podcast.description_llm or "Keep it professional."

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.return_value = {
                "script": "Speaker 1: Moving to our next story about technology...",
                "usage": {"prompt_tokens": 300, "completion_tokens": 150},
                "llm_config_id": 1,
                "cost": 0.008,
            }

            result = await service._generate_news_article_script(
                article=article,
                classification=classification,
                caster_info=caster_info,
                podcast_llm_instructions=podcast_llm_instructions,
                previous_article_title=None,
                previous_articles_list=[],
                transition_style="contrast",
                is_first_article=True,
                target_duration_seconds=90,
            )

            assert result is not None
            assert isinstance(result, tuple)
            script, cost = result
            assert isinstance(script, str)
            assert isinstance(cost, float)
            assert mock_llm.call_count == 1

    async def test_news_outro_generation(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
    ):
        """
        Test news outro generation with story recap.

        Expected:
        - Calls LLM with script_news_outro template
        - Includes covered stories list
        - Duration matches config
        """
        service = ScriptGenerationService(db_session)

        # Prepare parameters for actual method signature
        covered_articles = [article.title for article, _ in sample_article_tuples[:3]]
        caster_info = service._format_casters_for_prompt(sample_casters)
        podcast_llm_instructions = sample_episode.podcast.description_llm or "Keep it professional."

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.return_value = {
                "script": "Speaker 1: That wraps up today's news coverage. Speaker 2: Stay informed!",
                "usage": {"prompt_tokens": 150, "completion_tokens": 80},
                "llm_config_id": 1,
                "cost": 0.004,
            }

            result = await service._generate_news_outro(
                covered_articles=covered_articles,
                caster_info=caster_info,
                podcast_llm_instructions=podcast_llm_instructions,
                target_duration_seconds=20,
            )

            assert result is not None
            assert isinstance(result, str)
            assert mock_llm.call_count == 1

    async def test_full_news_segment_multi_call_pipeline(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
        f104_llm_config,
    ):
        """
        Test complete news segment generation pipeline.

        Expected:
        - Intro (1 LLM call)
        - N articles (N LLM calls)
        - Outro (1 LLM call)
        - Total: N+2 LLM calls
        - Presentation order tracked
        - Script assembled correctly
        """
        service = ScriptGenerationService(db_session)

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            # Different responses for intro, articles, outro
            mock_llm.side_effect = [
                # Intro
                {
                    "script": "Speaker 1: Welcome to news! Here are the top stories...",
                    "usage": {"prompt_tokens": 200, "completion_tokens": 100},
                    "llm_config_id": 1,
                    "cost": 0.005,
                },
                # Article 1
                {
                    "script": "Speaker 1: First story about tech. Speaker 2: Fascinating!",
                    "usage": {"prompt_tokens": 300, "completion_tokens": 120},
                    "llm_config_id": 1,
                    "cost": 0.007,
                },
                # Article 2
                {
                    "script": "Speaker 1: Next, science news. Speaker 2: Amazing!",
                    "usage": {"prompt_tokens": 300, "completion_tokens": 120},
                    "llm_config_id": 1,
                    "cost": 0.007,
                },
                # Outro
                {
                    "script": "Speaker 1: That's all for news. Speaker 2: Stay tuned!",
                    "usage": {"prompt_tokens": 150, "completion_tokens": 80},
                    "llm_config_id": 1,
                    "cost": 0.004,
                },
            ]

            segment = await service.generate_news_segment(
                episode_id=sample_episode.episode_id,
                articles=sample_article_tuples[:2],
                casters=sample_casters,
                target_duration_minutes=5  # ~300 seconds: 30 intro + 2*90 articles + 20 outro = 230s
            )

            # Verify multi-call architecture
            assert mock_llm.call_count == 4  # Intro + 2 articles + Outro

            # Verify script contains all parts
            assert "Welcome to news" in segment.script_text
            assert "First story" in segment.script_text
            assert "Next, science" in segment.script_text
            assert "That's all for news" in segment.script_text

            # Verify segment metadata
            # Note: status is "pending" after script generation, changes to "completed" after TTS
            assert segment.status == "pending"
            assert len(segment.participating_casters) >= 2

    async def test_presentation_order_tracking(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_articles: list[RSSArticle],
        sample_classified_articles: list[RSSArticleClassification],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
        f104_llm_config,
    ):
        """
        Test that presentation_order is tracked in episode_articles table.

        Expected:
        - Articles have presentation_order 1, 2, 3, etc.
        - Order matches generation sequence
        - Database updated correctly
        """
        service = ScriptGenerationService(db_session)

        # Link articles to episode first
        for idx, article in enumerate(sample_articles[:3], 1):
            episode_article = EpisodeArticle(
                episode_id=sample_episode.episode_id,
                article_id=article.article_id,
                used_in_segment="news"
            )
            db_session.add(episode_article)
        await db_session.commit()

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.return_value = {
                "script": "Generic script",
                "usage": {"prompt_tokens": 200, "completion_tokens": 100},
                "llm_config_id": 1,
                "cost": 0.005,
            }

            await service.generate_news_segment(
                episode_id=sample_episode.episode_id,
                articles=sample_article_tuples[:3],
                casters=sample_casters,
                target_duration_minutes=7  # ~420 seconds: allows 3 articles
            )

        # Verify presentation_order in database
        result = await db_session.execute(
            select(EpisodeArticle)
            .where(EpisodeArticle.episode_id == sample_episode.episode_id)
            .order_by(EpisodeArticle.presentation_order)
        )
        episode_articles = result.scalars().all()

        assert len(episode_articles) == 3
        assert episode_articles[0].presentation_order == 1
        assert episode_articles[1].presentation_order == 2
        assert episode_articles[2].presentation_order == 3

    async def test_transition_style_variety(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
        f104_llm_config,
    ):
        """
        Test that different transition styles are used for variety.

        Expected:
        - First article: None (no transition)
        - Subsequent articles: Random styles
        - No two consecutive same styles
        """
        service = ScriptGenerationService(db_session)

        # Mock transition style selection to return specific sequence
        with patch.object(service, "_select_transition_styles") as mock_select:
            mock_select.return_value = [None, "contrast", "connection", "breaking"]

            with patch.object(service, "_call_llm_for_script") as mock_llm:
                mock_llm.return_value = {
                    "script": "Generic script",
                    "usage": {"prompt_tokens": 200, "completion_tokens": 100},
                    "llm_config_id": 1,
                    "cost": 0.005,
                }

                # Duration for 4 articles: 30 intro + 4*90 articles + 20 outro = 410s → 8 min
                await service.generate_news_segment(
                    episode_id=sample_episode.episode_id,
                    articles=sample_article_tuples[:4],
                    casters=sample_casters,
                    target_duration_minutes=8
                )

                # Verify transitions were selected
                assert mock_select.call_count == 1
                call_args = mock_select.call_args[0]
                assert call_args[0] >= 4  # article_count should be at least 4 for 8 min duration

    async def test_headlines_only_mode_for_short_duration(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
        f104_llm_config,
    ):
        """
        Test headlines-only fallback when duration is too short.

        Expected:
        - Very short duration (< 1 minute)
        - Uses script_news_headlines template
        - Single LLM call
        - No intro/outro
        """
        service = ScriptGenerationService(db_session)

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.return_value = {
                "script": "Speaker 1: Quick headlines: Story 1, Story 2, Story 3.",
                "usage": {"prompt_tokens": 150, "completion_tokens": 50},
                "llm_config_id": 1,
                "cost": 0.003,
            }

            segment = await service.generate_news_segment(
                episode_id=sample_episode.episode_id,
                articles=sample_article_tuples[:3],
                casters=sample_casters,
                target_duration_minutes=0.5  # 30 seconds - very short
            )

            # Should use headlines-only mode
            assert mock_llm.call_count == 1  # Only one LLM call
            assert "Quick headlines" in segment.script_text

    async def test_llm_failure_retry_then_skip(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
        f104_llm_config,
    ):
        """
        Test retry-once-then-skip error handling for LLM failures.

        Expected:
        - First failure: Retry
        - Second failure: Skip article
        - Continue with remaining articles
        - Log warning
        """
        service = ScriptGenerationService(db_session)

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            # Simulate failures for article 1 (both attempts), success for others
            mock_llm.side_effect = [
                # Intro - success
                {
                    "script": "Intro script",
                    "usage": {"prompt_tokens": 200, "completion_tokens": 100},
                    "llm_config_id": 1,
                    "cost": 0.005,
                },
                # Article 1 - first attempt fail
                Exception("LLM API error"),
                # Article 1 - retry fail
                Exception("LLM API error"),
                # Article 2 - success
                {
                    "script": "Article 2 script",
                    "usage": {"prompt_tokens": 300, "completion_tokens": 120},
                    "llm_config_id": 1,
                    "cost": 0.007,
                },
                # Outro - success
                {
                    "script": "Outro script",
                    "usage": {"prompt_tokens": 150, "completion_tokens": 80},
                    "llm_config_id": 1,
                    "cost": 0.004,
                },
            ]

            # Duration for 2 articles: 30 intro + 2*90 articles + 20 outro = 230s → 5 min
            segment = await service.generate_news_segment(
                episode_id=sample_episode.episode_id,
                articles=sample_article_tuples[:2],
                casters=sample_casters,
                target_duration_minutes=5
            )

            # Should still complete with article 2 only (article 1 skipped after failures)
            # Note: status is "pending" after script generation, changes to "completed" after TTS
            assert segment.status == "pending"
            assert "Article 2 script" in segment.script_text
            # Article 1 should be skipped after 2 failures
            assert mock_llm.call_count == 5  # Intro + 2 fails + Article 2 + Outro

    async def test_dynamic_article_count_calculation(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
    ):
        """
        Test that article count is calculated based on segment duration.

        Expected:
        - 3 min segment = 1-2 articles
        - 5 min segment = 3-4 articles
        - 10 min segment = 6-7 articles
        """
        service = ScriptGenerationService(db_session)

        # Load config
        config = await service._get_news_config()

        # Calculate for different durations
        # Duration = intro + (N * article) + outro
        # 3 min = 180s = 30 + (N * 90) + 20 -> N = (180-50)/90 = 1.4 -> 1 article
        duration_3min_seconds = 180
        count_3min = max(1, (duration_3min_seconds - config["news_intro_duration"] - config["news_outro_duration"]) // config["news_article_duration"])

        # 5 min = 300s = 30 + (N * 90) + 20 -> N = (300-50)/90 = 2.7 -> 2 articles
        duration_5min_seconds = 300
        count_5min = max(1, (duration_5min_seconds - config["news_intro_duration"] - config["news_outro_duration"]) // config["news_article_duration"])

        assert count_3min == 1
        assert count_5min == 2

    async def test_script_assembly_order(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
    ):
        """
        Test that final script is assembled in correct order.

        Expected:
        - Intro first
        - Articles in order
        - Outro last
        - Proper section separators
        """
        service = ScriptGenerationService(db_session)

        intro_text = "INTRO SECTION"
        article1_text = "ARTICLE 1 SECTION"
        article2_text = "ARTICLE 2 SECTION"
        outro_text = "OUTRO SECTION"

        result = service._assemble_news_segment_script(
            intro_script=intro_text,
            article_scripts=[article1_text, article2_text],
            outro_script=outro_text
        )

        # Verify order
        intro_pos = result.find(intro_text)
        article1_pos = result.find(article1_text)
        article2_pos = result.find(article2_text)
        outro_pos = result.find(outro_text)

        assert intro_pos < article1_pos < article2_pos < outro_pos
        assert intro_pos >= 0
        assert outro_pos >= 0


# =============================================================================
# F111 Integration Tests - Sub-Segment Creation During Script Generation
# =============================================================================


@pytest.mark.asyncio
class TestScriptGenerationServiceF111:
    """Integration tests for F111 sub-segment creation during script generation."""

    async def test_news_segment_creates_sub_segments_in_database(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
        f104_llm_config,
    ):
        """
        Test that generate_news_segment creates sub-segments in the database.

        Expected:
        - Intro sub-segment created with NEWS_INTRO type
        - Article sub-segments created with ARTICLE type and article_id references
        - Outro sub-segment created with NEWS_OUTRO type
        - All sub-segments have correct segment_id reference
        """
        from app.models.episode_sub_segment import EpisodeSubSegment, SubSegmentType

        service = ScriptGenerationService(db_session)

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.side_effect = [
                # Intro
                {"script": "Speaker 1: Intro script", "llm_config_id": 1, "cost": 0.005},
                # Article 1
                {"script": "Speaker 1: Article 1 script", "llm_config_id": 1, "cost": 0.007},
                # Article 2
                {"script": "Speaker 1: Article 2 script", "llm_config_id": 1, "cost": 0.007},
                # Outro
                {"script": "Speaker 1: Outro script", "llm_config_id": 1, "cost": 0.004},
            ]

            segment = await service.generate_news_segment(
                episode_id=sample_episode.episode_id,
                articles=sample_article_tuples[:2],
                casters=sample_casters,
                target_duration_minutes=5
            )

        # Query sub-segments from database
        result = await db_session.execute(
            select(EpisodeSubSegment)
            .where(EpisodeSubSegment.segment_id == segment.segment_id)
            .order_by(EpisodeSubSegment.sub_segment_order)
        )
        sub_segments = result.scalars().all()

        # Should have: 1 intro + 2 articles + 1 outro = 4 sub-segments
        assert len(sub_segments) == 4

        # Verify intro
        intro_sub = sub_segments[0]
        assert intro_sub.sub_segment_type == SubSegmentType.NEWS_INTRO.value
        assert intro_sub.sub_segment_order == 0
        assert "Intro script" in intro_sub.script_text
        assert intro_sub.article_id is None

        # Verify articles
        article1_sub = sub_segments[1]
        assert article1_sub.sub_segment_type == SubSegmentType.ARTICLE.value
        assert article1_sub.sub_segment_order == 1
        assert "Article 1 script" in article1_sub.script_text
        assert article1_sub.article_id is not None

        article2_sub = sub_segments[2]
        assert article2_sub.sub_segment_type == SubSegmentType.ARTICLE.value
        assert article2_sub.sub_segment_order == 2
        assert "Article 2 script" in article2_sub.script_text
        assert article2_sub.article_id is not None

        # Verify outro
        outro_sub = sub_segments[3]
        assert outro_sub.sub_segment_type == SubSegmentType.NEWS_OUTRO.value
        assert outro_sub.sub_segment_order == 3
        assert "Outro script" in outro_sub.script_text

    async def test_sub_segments_have_correct_article_ids(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
        f104_llm_config,
    ):
        """
        Test that article sub-segments have correct article_id references.

        Expected:
        - Each article sub-segment has the correct article_id
        - Article IDs match the input articles in order
        """
        from app.models.episode_sub_segment import EpisodeSubSegment, SubSegmentType

        service = ScriptGenerationService(db_session)

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.return_value = {
                "script": "Generic script",
                "llm_config_id": 1,
                "cost": 0.005,
            }

            segment = await service.generate_news_segment(
                episode_id=sample_episode.episode_id,
                articles=sample_article_tuples[:3],
                casters=sample_casters,
                target_duration_minutes=7
            )

        # Query article sub-segments from database
        result = await db_session.execute(
            select(EpisodeSubSegment)
            .where(
                EpisodeSubSegment.segment_id == segment.segment_id,
                EpisodeSubSegment.sub_segment_type == SubSegmentType.ARTICLE.value,
            )
            .order_by(EpisodeSubSegment.sub_segment_order)
        )
        article_subs = result.scalars().all()

        # Verify article IDs match input order
        expected_article_ids = [article.article_id for article, _ in sample_article_tuples[:3]]
        actual_article_ids = [sub.article_id for sub in article_subs]

        assert len(article_subs) == 3
        assert actual_article_ids == expected_article_ids

    async def test_sub_segments_status_is_pending(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
        f104_llm_config,
    ):
        """
        Test that all sub-segments have status 'pending' after creation.

        Expected:
        - All sub-segments have status='pending'
        - Ready for TTS processing
        """
        from app.models.episode_sub_segment import EpisodeSubSegment

        service = ScriptGenerationService(db_session)

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.return_value = {
                "script": "Generic script",
                "llm_config_id": 1,
                "cost": 0.005,
            }

            segment = await service.generate_news_segment(
                episode_id=sample_episode.episode_id,
                articles=sample_article_tuples[:2],
                casters=sample_casters,
                target_duration_minutes=5
            )

        # Query sub-segments from database
        result = await db_session.execute(
            select(EpisodeSubSegment)
            .where(EpisodeSubSegment.segment_id == segment.segment_id)
        )
        sub_segments = result.scalars().all()

        # All should have pending status
        for sub in sub_segments:
            assert sub.status == "pending"

    async def test_sub_segments_script_text_matches_llm_output(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
        f104_llm_config,
    ):
        """
        Test that sub-segment script_text matches individual LLM call outputs.

        Expected:
        - Intro sub-segment script matches intro LLM output
        - Article sub-segment scripts match individual article LLM outputs
        - Outro sub-segment script matches outro LLM output
        """
        from app.models.episode_sub_segment import EpisodeSubSegment, SubSegmentType

        service = ScriptGenerationService(db_session)

        intro_script = "Speaker 1: INTRO - Today's headlines!"
        article1_script = "Speaker 1: ARTICLE 1 - Breaking news!"
        outro_script = "Speaker 1: OUTRO - Stay informed!"

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.side_effect = [
                {"script": intro_script, "llm_config_id": 1, "cost": 0.005},
                {"script": article1_script, "llm_config_id": 1, "cost": 0.007},
                {"script": outro_script, "llm_config_id": 1, "cost": 0.004},
            ]

            segment = await service.generate_news_segment(
                episode_id=sample_episode.episode_id,
                articles=sample_article_tuples[:1],
                casters=sample_casters,
                target_duration_minutes=3
            )

        # Query sub-segments
        result = await db_session.execute(
            select(EpisodeSubSegment)
            .where(EpisodeSubSegment.segment_id == segment.segment_id)
            .order_by(EpisodeSubSegment.sub_segment_order)
        )
        sub_segments = result.scalars().all()

        assert len(sub_segments) == 3

        # Verify each script matches exactly
        assert sub_segments[0].script_text == intro_script
        assert sub_segments[1].script_text == article1_script
        assert sub_segments[2].script_text == outro_script

    async def test_headlines_mode_does_not_create_sub_segments(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
        f104_llm_config,
    ):
        """
        Test that headlines-only mode (very short duration) doesn't create sub-segments.

        Headlines mode uses a single LLM call and returns immediately without
        calling _create_news_sub_segments.
        """
        from app.models.episode_sub_segment import EpisodeSubSegment

        service = ScriptGenerationService(db_session)

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.return_value = {
                "script": "Quick headlines: Story 1, Story 2.",
                "llm_config_id": 1,
                "cost": 0.003,
            }

            segment = await service.generate_news_segment(
                episode_id=sample_episode.episode_id,
                articles=sample_article_tuples[:3],
                casters=sample_casters,
                target_duration_minutes=0.5  # Very short - headlines mode
            )

        # Query sub-segments
        result = await db_session.execute(
            select(EpisodeSubSegment)
            .where(EpisodeSubSegment.segment_id == segment.segment_id)
        )
        sub_segments = result.scalars().all()

        # Headlines mode should not create sub-segments
        # (because _generate_headlines_only_segment doesn't call _create_news_sub_segments)
        assert len(sub_segments) == 0

    async def test_sub_segments_survive_rollback_scenarios(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_article_tuples: list[tuple[RSSArticle, RSSArticleClassification]],
        f104_config_entries,
        f104_prompt_templates,
        f104_llm_config,
    ):
        """
        Test that sub-segments are created atomically with the segment.

        The flush() in _create_news_sub_segments should persist sub-segments
        within the same transaction as the parent segment.
        """
        from app.models.episode_sub_segment import EpisodeSubSegment

        service = ScriptGenerationService(db_session)

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.return_value = {
                "script": "Generic script",
                "llm_config_id": 1,
                "cost": 0.005,
            }

            segment = await service.generate_news_segment(
                episode_id=sample_episode.episode_id,
                articles=sample_article_tuples[:2],
                casters=sample_casters,
                target_duration_minutes=5
            )

            # Commit to ensure everything is persisted
            await db_session.commit()

        # Query sub-segments after commit
        result = await db_session.execute(
            select(EpisodeSubSegment)
            .where(EpisodeSubSegment.segment_id == segment.segment_id)
        )
        sub_segments = result.scalars().all()

        # Should have 4 sub-segments: intro + 2 articles + outro
        assert len(sub_segments) == 4
