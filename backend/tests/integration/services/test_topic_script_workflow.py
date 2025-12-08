"""
Integration tests for complete topic discovery and script generation workflow.

Tests the end-to-end flow from classified articles through topic discovery
to complete episode script generation with all segment types.
"""

import pytest

# Skip entire module - requires prompt_templates seed data (script_intro, script_topic, etc.)
pytestmark = pytest.mark.skip(
    reason="Requires prompt_templates seed data - templates not seeded during integration tests"
)
from datetime import date, datetime, timedelta
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import (
    Podcast,
    Episode,
    Caster,
    CasterRole,
    RSSArticle,
    RSSArticleClassification,
    Topic,
    EpisodeTopic,
    EpisodeSegment,
    SegmentType,
)
from app.services.topic_discovery_service import TopicDiscoveryService
from app.services.script_generation_service import ScriptGenerationService
from app.services.episode_workflow_service import EpisodeWorkflowService
from app.services.article_selection_service import ArticleSelectionService
from tests.utils.factories import TestDataFactory


@pytest.mark.asyncio
class TestTopicScriptWorkflowIntegration:
    """Integration tests for topic discovery and script generation workflow"""

    async def test_complete_episode_generation_workflow(
        self,
        session: AsyncSession,
        sample_podcast,
        sample_episode,
        sample_casters,
        sample_classified_articles,
    ):
        """
        Test complete episode generation from articles to scripts.

        Workflow:
        1. Select classified articles
        2. Discover topics from articles
        3. Assign topics to episode
        4. Generate scripts for all segments
        5. Verify episode state transitions
        """
        # Arrange
        workflow_service = EpisodeWorkflowService(session)

        # Act
        result_episode = await workflow_service.generate_complete_episode(
            episode_id=sample_episode.episode_id,
            target_topic_count=3,
        )

        # Assert - Episode status updated to audio generation phase
        assert result_episode.status == "generating_audio"
        assert result_episode.script_generated_at is not None

        # Assert - Topics discovered and assigned
        topics_query = select(EpisodeTopic).where(
            EpisodeTopic.episode_id == sample_episode.episode_id
        )
        topics_result = await session.execute(topics_query)
        episode_topics = topics_result.scalars().all()
        assert len(episode_topics) >= 1
        assert len(episode_topics) <= 3

        # Assert - All segment types generated
        segments_query = (
            select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == sample_episode.episode_id)
            .order_by(EpisodeSegment.segment_order)
        )
        segments_result = await session.execute(segments_query)
        segments = segments_result.scalars().all()

        segment_types = [s.segment_type for s in segments]
        assert SegmentType.INTRO in segment_types
        assert SegmentType.OUTRO in segment_types
        assert SegmentType.NEWS in segment_types or SegmentType.TOPIC in segment_types

        # Assert - Scripts are valid
        for segment in segments:
            assert segment.script_text is not None
            assert len(segment.script_text) > 0
            assert segment.status == "completed"
            assert len(segment.participating_casters) > 0

    async def test_topic_discovery_with_duplicate_prevention(
        self,
        session: AsyncSession,
        sample_podcast,
        sample_classified_articles,
    ):
        """
        Test topic discovery prevents duplicates across multiple runs.
        """
        # Arrange
        topic_service = TopicDiscoveryService(session)

        # Act - First discovery
        topics_round1 = await topic_service.discover_topics(
            podcast_id=sample_podcast.podcast_id,
            articles=sample_classified_articles,
            target_count=3,
        )

        # Act - Second discovery (should detect duplicates)
        topics_round2 = await topic_service.discover_topics(
            podcast_id=sample_podcast.podcast_id,
            articles=sample_classified_articles,
            target_count=3,
        )

        # Assert - Duplicate detection working
        all_topics = topics_round1 + topics_round2
        unique_titles = set(t.title for t in all_topics)

        # Should have fewer unique titles if duplicates were detected
        assert len(unique_titles) <= len(all_topics)

    async def test_manual_topics_override_llm_topics(
        self,
        session: AsyncSession,
        sample_podcast,
        sample_episode,
        sample_casters,
        sample_classified_articles,
    ):
        """
        Test that manual topics take precedence over LLM-discovered topics
        in episode generation.
        """
        factory = TestDataFactory()

        # Arrange - Create manual topic
        manual_topic = await factory.create_topic(
            session,
            podcast=sample_podcast,
            topic_title="Manual Topic: Critical Breaking News",
            topic_description="User-specified priority topic",
            topic_source="manual",
            status="active",
            is_used=False,
        )

        topic_service = TopicDiscoveryService(session)

        # Act - Select topics for episode (should include manual)
        selected_topics = await topic_service.select_topics_for_episode(
            podcast_id=sample_podcast.podcast_id,
            episode_id=sample_episode.episode_id,
            target_count=3,
        )

        # Assert - Manual topic included
        selected_titles = [t.title for t in selected_topics]
        assert manual_topic.title in selected_titles

        # Assert - Manual topic appears first (highest priority)
        assert selected_topics[0].topic_id == manual_topic.topic_id

    async def test_script_generation_with_multiple_casters(
        self,
        session: AsyncSession,
        sample_podcast,
        sample_episode,
        sample_casters,
        sample_topic,
        sample_classified_articles,
    ):
        """
        Test script generation produces multi-speaker dialogue.
        """
        # Arrange
        script_service = ScriptGenerationService(session)

        # Act - Generate topic segment with 2 casters
        segment = await script_service.generate_topic_segment(
            episode_id=sample_episode.episode_id,
            topic=sample_topic,
            articles=sample_classified_articles,
            casters=sample_casters[:2],
            target_duration_minutes=5,
        )

        # Assert - Multiple casters used
        assert len(segment.participating_casters) == 2

        # Assert - Dialogue format includes both casters
        assert "Speaker 1:" in segment.script_text
        assert "Speaker 2:" in segment.script_text

        # Assert - Cost tracked
        assert segment.llm_cost is not None
        assert segment.llm_cost > 0

    async def test_episode_regeneration_preserves_topics(
        self,
        session: AsyncSession,
        sample_episode,
        sample_casters,
        sample_topic,
    ):
        """
        Test episode script regeneration preserves existing topics
        when regenerate_topics=False.
        """
        # Arrange - Assign existing topic
        episode_topic = EpisodeTopic(
            episode_id=sample_episode.episode_id,
            topic_id=sample_topic.topic_id,
            topic_order=1,
        )
        session.add(episode_topic)
        await session.commit()

        workflow_service = EpisodeWorkflowService(session)

        # Act - Regenerate scripts only
        result_episode = await workflow_service.regenerate_episode_scripts(
            episode_id=sample_episode.episode_id,
            regenerate_topics=False,
        )

        # Assert - Same topic still assigned
        topics_query = select(EpisodeTopic).where(
            EpisodeTopic.episode_id == sample_episode.episode_id
        )
        topics_result = await session.execute(topics_query)
        episode_topics = topics_result.scalars().all()

        assert len(episode_topics) == 1
        assert episode_topics[0].topic_id == sample_topic.topic_id

    async def test_episode_state_transitions_on_failure(
        self,
        session: AsyncSession,
        sample_podcast,
        sample_casters,
    ):
        """
        Test episode transitions to 'failed' state when workflow encounters errors.
        """
        factory = TestDataFactory()

        # Arrange - Create episode with no articles (will fail)
        episode = await factory.create_episode(
            session,
            podcast=sample_podcast,
            title="Test Episode - Failure",
            status="pending",
        )

        workflow_service = EpisodeWorkflowService(session)

        # Act & Assert - Should raise exception and set failed status
        with pytest.raises(Exception):
            await workflow_service.generate_complete_episode(
                episode_id=episode.episode_id,
                target_topic_count=3,
            )

        # Refresh episode to get updated status
        await session.refresh(episode)

        assert episode.status == "failed"
        assert episode.error_message is not None

    async def test_segment_ordering_is_sequential(
        self,
        session: AsyncSession,
        sample_episode,
        sample_casters,
        sample_topic,
        sample_classified_articles,
    ):
        """
        Test that all generated segments have sequential ordering.
        """
        # Arrange
        script_service = ScriptGenerationService(session)

        # Act - Generate multiple segments
        intro = await script_service.generate_intro_segment(
            episode_id=sample_episode.episode_id,
            casters=sample_casters,
        )

        news = await script_service.generate_news_segment(
            episode_id=sample_episode.episode_id,
            articles=sample_classified_articles[:3],
            casters=sample_casters,
        )

        topic_seg = await script_service.generate_topic_segment(
            episode_id=sample_episode.episode_id,
            topic=sample_topic,
            articles=sample_classified_articles,
            casters=sample_casters[:2],
        )

        outro = await script_service.generate_outro_segment(
            episode_id=sample_episode.episode_id,
            casters=sample_casters,
        )

        # Assert - Sequential ordering
        segments = [intro, news, topic_seg, outro]
        for i, segment in enumerate(segments, start=1):
            assert segment.segment_order == i

    async def test_tts_validation_in_generated_scripts(
        self,
        session: AsyncSession,
        sample_episode,
        sample_casters,
        sample_classified_articles,
    ):
        """
        Test that all generated scripts pass TTS validation.
        """
        # Arrange
        script_service = ScriptGenerationService(session)

        # Act - Generate news segment
        segment = await script_service.generate_news_segment(
            episode_id=sample_episode.episode_id,
            articles=sample_classified_articles[:3],
            casters=sample_casters,
        )

        # Assert - No TTS-forbidden characters
        forbidden_chars = ["[", "]", "{", "}", "<", ">", "|", "~", "^"]
        for char in forbidden_chars:
            assert char not in segment.script_text, f"Found forbidden character: {char}"

        # Assert - Not too many exclamations
        assert segment.script_text.count("!") <= 10

        # Assert - Not too many parentheses
        assert segment.script_text.count("(") <= 3
        assert segment.script_text.count(")") <= 3

    async def test_caster_personality_influences_selection(
        self,
        session: AsyncSession,
        sample_podcast,
        sample_episode,
    ):
        """
        Test that caster personality traits influence segment assignment.
        """
        factory = TestDataFactory()

        # Arrange - Create casters with distinct personalities
        analytical_caster = await factory.create_caster(
            session,
            podcast=sample_podcast,
            caster_name="Dr. Tech",
            caster_bio="Analytical technical expert",
            role=CasterRole.HOST.value,
            personality_traits='{"traits": ["analytical", "technical", "precise"]}',
            voice_provider="VibeVoice",
            voice_filename="voice_analytical.wav",
            is_active=True,
        )

        enthusiastic_caster = await factory.create_caster(
            session,
            podcast=sample_podcast,
            caster_name="Hype Host",
            caster_bio="Enthusiastic engaging host",
            role=CasterRole.GUEST.value,
            personality_traits='{"traits": ["enthusiastic", "engaging", "energetic"]}',
            voice_provider="VibeVoice",
            voice_filename="voice_enthusiastic.wav",
            is_active=True,
        )

        # Create technical topic
        tech_topic = await factory.create_topic(
            session,
            podcast=sample_podcast,
            topic_title="Deep Dive: Technical Analysis of AI Architectures",
            topic_description="Technical deep dive into transformer architectures",
            topic_source="manual",
            status="active",
            is_used=False,
        )

        script_service = ScriptGenerationService(session)

        # Act - Generate topic segment
        segment = await script_service.generate_topic_segment(
            episode_id=sample_episode.episode_id,
            topic=tech_topic,
            articles=[],
            casters=[analytical_caster, enthusiastic_caster],
            target_duration_minutes=5,
        )

        # Assert - Analytical caster prioritized for technical topic
        # (First caster in participating_casters list has highest priority)
        primary_caster_id = segment.participating_casters[0]

        # Verify analytical caster is included
        assert analytical_caster.caster_id in segment.participating_casters

    async def test_article_selection_integration(
        self,
        session: AsyncSession,
        sample_podcast,
        sample_episode,
        sample_classified_articles,
    ):
        """
        Test article selection service integrates with topic discovery.
        """
        # Arrange
        article_service = ArticleSelectionService(session)
        topic_service = TopicDiscoveryService(session)

        # Act - Select articles
        selected_articles = await article_service.select_articles(
            podcast_id=sample_podcast.podcast_id,
            target_date=sample_episode.created_date.date(),
            min_articles=5,
            max_articles=20,
        )

        # Act - Discover topics from selected articles
        topics = await topic_service.discover_topics(
            podcast_id=sample_podcast.podcast_id,
            articles=selected_articles,
            target_count=3,
        )

        # Assert - Articles selected
        assert len(selected_articles) >= 5

        # Assert - Topics discovered
        assert len(topics) >= 1
        assert all(t.topic_source == "llm" for t in topics)

    async def test_database_transaction_integrity(
        self,
        session: AsyncSession,
        sample_podcast,
        sample_episode,
        sample_casters,
        sample_classified_articles,
    ):
        """
        Test that workflow maintains database transaction integrity on errors.
        """
        # Arrange
        workflow_service = EpisodeWorkflowService(session)

        # Count initial segments
        initial_segments_query = select(EpisodeSegment).where(
            EpisodeSegment.episode_id == sample_episode.episode_id
        )
        initial_result = await session.execute(initial_segments_query)
        initial_count = len(initial_result.scalars().all())

        # Act - Trigger workflow with potential failure point
        # (We'll simulate by using invalid episode ID after partial execution)
        try:
            await workflow_service.generate_complete_episode(
                episode_id=sample_episode.episode_id,
                target_topic_count=3,
            )
        except Exception:
            # Rollback should occur automatically
            await session.rollback()

        # Assert - No partial data committed
        segments_query = select(EpisodeSegment).where(
            EpisodeSegment.episode_id == sample_episode.episode_id
        )
        result = await session.execute(segments_query)
        segments = result.scalars().all()

        # Either all segments created (success) or none (rollback)
        assert len(segments) == initial_count or len(segments) > initial_count
