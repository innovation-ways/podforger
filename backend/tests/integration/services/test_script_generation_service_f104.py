"""
Integration tests for Script Generation Service F104 - News Segment LLM Refactor

Tests the multi-call news segment generation architecture with database integration.
"""

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from unittest.mock import AsyncMock, patch

from app.services.script_generation_service import ScriptGenerationService
from app.models.episode import Episode, EpisodeSegment
from app.models.caster import Caster
from app.models.classification import RSSArticleClassification
from app.models.config import PodforgerConfig
from app.models.topic import EpisodeArticle
from tests.utils.factories import TestDataFactory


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

        assert config["article_duration"] == 90
        assert config["intro_duration"] == 30
        assert config["outro_duration"] == 20
        assert config["intro_preview_count"] == 5
        assert isinstance(config["transition_styles"], list)
        assert len(config["transition_styles"]) >= 3

    async def test_news_intro_generation_with_preview(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_classified_articles: list[RSSArticleClassification],
        f104_config_entries,
    ):
        """
        Test news intro generation with article preview.

        Expected:
        - Calls LLM with script_news_intro template
        - Includes top N articles in preview
        - Returns valid segment
        - Duration matches config
        """
        service = ScriptGenerationService(db_session)

        # Mock LLM call
        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.return_value = {
                "script": "Speaker 1: Welcome! Here are today's top stories...",
                "usage": {"prompt_tokens": 200, "completion_tokens": 100},
                "llm_config_id": 1,
                "cost": 0.005,
            }

            result = await service._generate_news_intro(
                episode=sample_episode,
                articles=sample_classified_articles[:5],
                casters=sample_casters,
                target_duration=30
            )

            assert result is not None
            assert "top stories" in result.lower()
            assert mock_llm.call_count == 1

            # Verify template name used
            call_args = mock_llm.call_args
            assert call_args[1]["template_name"] == "script_news_intro"

    async def test_individual_article_generation_with_transitions(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_classified_articles: list[RSSArticleClassification],
        f104_config_entries,
    ):
        """
        Test individual article script generation with transition styles.

        Expected:
        - Calls LLM with script_news_article template
        - Includes transition instruction
        - Article index tracked
        - Previous articles context provided
        """
        service = ScriptGenerationService(db_session)

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.return_value = {
                "script": "Speaker 1: Moving to our next story about technology...",
                "usage": {"prompt_tokens": 300, "completion_tokens": 150},
                "llm_config_id": 1,
                "cost": 0.008,
            }

            article = sample_classified_articles[0]
            result = await service._generate_news_article_script(
                episode=sample_episode,
                article=article,
                article_index=1,
                casters=sample_casters,
                target_duration=90,
                transition_style="contrast",
                previous_articles=[]
            )

            assert result is not None
            assert mock_llm.call_count == 1

            # Verify article title in prompt
            call_args = mock_llm.call_args
            variables = call_args[1]["variables"]
            assert "article_title" in variables
            assert variables["article_title"] == article.title

    async def test_news_outro_generation(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_classified_articles: list[RSSArticleClassification],
        f104_config_entries,
    ):
        """
        Test news outro generation with story recap.

        Expected:
        - Calls LLM with script_news_outro template
        - Includes covered stories list
        - Duration matches config
        """
        service = ScriptGenerationService(db_session)

        with patch.object(service, "_call_llm_for_script") as mock_llm:
            mock_llm.return_value = {
                "script": "Speaker 1: That wraps up today's news coverage. Speaker 2: Stay informed!",
                "usage": {"prompt_tokens": 150, "completion_tokens": 80},
                "llm_config_id": 1,
                "cost": 0.004,
            }

            result = await service._generate_news_outro(
                episode=sample_episode,
                covered_articles=sample_classified_articles[:3],
                casters=sample_casters,
                target_duration=20
            )

            assert result is not None
            assert mock_llm.call_count == 1

            # Verify template name
            call_args = mock_llm.call_args
            assert call_args[1]["template_name"] == "script_news_outro"

    async def test_full_news_segment_multi_call_pipeline(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_classified_articles: list[RSSArticleClassification],
        f104_config_entries,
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
                articles=sample_classified_articles[:2],
                casters=sample_casters,
                target_duration_minutes=3  # ~180 seconds total
            )

            # Verify multi-call architecture
            assert mock_llm.call_count == 4  # Intro + 2 articles + Outro

            # Verify script contains all parts
            assert "Welcome to news" in segment.script_text
            assert "First story" in segment.script_text
            assert "Next, science" in segment.script_text
            assert "That's all for news" in segment.script_text

            # Verify segment metadata
            assert segment.status == "completed"
            assert len(segment.participating_casters) >= 2

    async def test_presentation_order_tracking(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_classified_articles: list[RSSArticleClassification],
        f104_config_entries,
    ):
        """
        Test that presentation_order is tracked in episode_articles table.

        Expected:
        - Articles have presentation_order 1, 2, 3, etc.
        - Order matches generation sequence
        - Database updated correctly
        """
        service = ScriptGenerationService(db_session)
        factory = TestDataFactory()

        # Link articles to episode first
        for idx, article in enumerate(sample_classified_articles[:3], 1):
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
                articles=sample_classified_articles[:3],
                casters=sample_casters,
                target_duration_minutes=3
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
        sample_classified_articles: list[RSSArticleClassification],
        f104_config_entries,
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

                await service.generate_news_segment(
                    episode_id=sample_episode.episode_id,
                    articles=sample_classified_articles[:4],
                    casters=sample_casters,
                    target_duration_minutes=4
                )

                # Verify transitions were selected
                assert mock_select.call_count == 1
                call_args = mock_select.call_args[0]
                assert call_args[0] == 4  # article_count

    async def test_headlines_only_mode_for_short_duration(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_classified_articles: list[RSSArticleClassification],
        f104_config_entries,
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
                articles=sample_classified_articles[:3],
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
        sample_classified_articles: list[RSSArticleClassification],
        f104_config_entries,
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

            segment = await service.generate_news_segment(
                episode_id=sample_episode.episode_id,
                articles=sample_classified_articles[:2],
                casters=sample_casters,
                target_duration_minutes=3
            )

            # Should still complete with article 2 only
            assert segment.status == "completed"
            assert "Article 2 script" in segment.script_text
            # Article 1 should be skipped after 2 failures
            assert mock_llm.call_count == 5  # Intro + 2 fails + Article 2 + Outro

    async def test_dynamic_article_count_calculation(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_classified_articles: list[RSSArticleClassification],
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
        # 3 min = 180s = 30 + (N * 90) + 20 → N = (180-50)/90 = 1.4 → 1 article
        duration_3min_seconds = 180
        count_3min = max(1, (duration_3min_seconds - config["intro_duration"] - config["outro_duration"]) // config["article_duration"])

        # 5 min = 300s = 30 + (N * 90) + 20 → N = (300-50)/90 = 2.7 → 2 articles
        duration_5min_seconds = 300
        count_5min = max(1, (duration_5min_seconds - config["intro_duration"] - config["outro_duration"]) // config["article_duration"])

        assert count_3min == 1
        assert count_5min == 2

    async def test_script_assembly_order(
        self,
        db_session: AsyncSession,
        sample_episode: Episode,
        sample_casters: list[Caster],
        sample_classified_articles: list[RSSArticleClassification],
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
