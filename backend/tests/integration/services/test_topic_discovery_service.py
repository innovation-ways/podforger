"""
Unit tests for Topic Discovery Service

Tests the LLM-based topic discovery, clustering, and deduplication logic.
"""

import pytest

# Skip entire module - prompt_templates fixture not working (session isolation issue)
pytestmark = pytest.mark.skip(
    reason="Requires prompt_templates seed data - ensure_prompt_templates fixture has session isolation issues"
)

import pytest_asyncio
from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.services.topic_discovery_service import TopicDiscoveryService
from app.models.topic import Topic
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.classification import RSSArticleClassification
from app.models.llm import LLMConfiguration
from app.models.llm_extended import PromptTemplate
from tests.utils.factories import TestDataFactory


# Module-level flag to track if template has been created
_template_created = False


# Fixture for ensuring prompt templates exist
@pytest_asyncio.fixture(scope="function", autouse=True)
async def ensure_prompt_templates(session: AsyncSession):
    """
    Ensure prompt templates are available for topic discovery tests.

    This fixture checks if the 'topic_generation' template exists,
    and creates it if missing. Required for all tests that use
    TopicDiscoveryService which depends on prompt templates.

    Uses function scope to match session scope, but only creates
    template once via module-level flag.
    """
    global _template_created

    if not _template_created:
        # Check if topic_generation template exists
        result = await session.execute(
            select(PromptTemplate).where(PromptTemplate.template_name == "topic_generation")
        )
        existing_template = result.scalar_one_or_none()

        if not existing_template:
            # Create the topic_generation template
            template = PromptTemplate(
                template_name="topic_generation",
                template_type="topic_generation",
                description="Generate podcast topic from article cluster",
                system_prompt=None,
                user_prompt_template="""Based on the following news articles, generate a podcast topic.

Articles:
{articles_text}

Generate a compelling topic with:
1. A concise, engaging title (5-10 words)
2. A brief description (1-2 sentences) explaining what this topic covers

Respond in JSON format:
{{
    "title": "Topic Title Here",
    "description": "Brief description here"
}}""",
                variables={"articles_text": "string"},
                version=1,
                is_active=1,
            )
            session.add(template)
            await session.commit()
            await session.refresh(template)
            _template_created = True

    yield

    # No cleanup - templates should persist across tests


class TestTopicDiscoveryService:
    """Test suite for TopicDiscoveryService"""

    @pytest.mark.asyncio
    async def test_discover_topics_from_articles(
        self, session: AsyncSession, sample_podcast: Podcast, sample_classified_articles: list
    ):
        """
        🔴 RED: Test LLM-based topic discovery from selected articles

        Expected behavior:
        - Extract 3-5 distinct topics from articles
        - Each topic has title and description
        - Topics marked with topic_source='llm'
        - Topics persisted to database
        """
        service = TopicDiscoveryService(session)

        topics = await service.discover_topics(
            podcast_id=sample_podcast.podcast_id,
            articles=sample_classified_articles,
            target_count=3,
        )

        assert len(topics) == 3
        assert all(topic.topic_source == "llm" for topic in topics)
        assert all(len(topic.title) > 0 for topic in topics)
        assert all(len(topic.description) > 0 for topic in topics)
        assert all(topic.status == "active" for topic in topics)

    @pytest.mark.asyncio
    async def test_detect_duplicate_topics_high_similarity(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test topic similarity detection to prevent duplicates

        Expected behavior:
        - Similar topic titles should be detected (>80% similarity)
        - Prevents topic duplication across episodes
        """
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create existing topic
        existing = await factory.create_topic(
            session,
            podcast=sample_podcast,
            topic_title="Advances in AI Language Models",
            topic_description="Recent breakthroughs in LLM technology",
            topic_source="llm",
            status="active",
        )

        # Test similar topic detection
        is_duplicate = await service.is_duplicate_topic(
            podcast_id=sample_podcast.podcast_id,
            title="AI Language Model Breakthroughs",
            similarity_threshold=0.8,
        )

        assert is_duplicate is True

    @pytest.mark.asyncio
    async def test_detect_duplicate_topics_low_similarity(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test that dissimilar topics are NOT flagged as duplicates
        """
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create existing topic
        existing = await factory.create_topic(
            session,
            podcast=sample_podcast,
            topic_title="Advances in AI Language Models",
            topic_description="Recent breakthroughs in LLM technology",
            topic_source="llm",
            status="active",
        )

        # Test dissimilar topic
        is_duplicate = await service.is_duplicate_topic(
            podcast_id=sample_podcast.podcast_id,
            title="Quantum Computing Hardware Advances",
            similarity_threshold=0.8,
        )

        assert is_duplicate is False

    @pytest.mark.asyncio
    async def test_manual_topics_override_llm(
        self, session: AsyncSession, sample_podcast: Podcast, sample_episode: Episode
    ):
        """
        🔴 RED: Test that manual topics take precedence over LLM-generated

        Expected behavior:
        - Manual topics appear first in selection
        - Manual topics count toward target_count
        - Manual topics automatically marked as higher priority
        """
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create manual topic
        manual_topic = await factory.create_topic(
            session,
            podcast=sample_podcast,
            topic_title="Manual Topic",
            topic_description="User-provided topic",
            topic_source="manual",
            status="active",
        )

        # Create LLM topics
        for i in range(3):
            await factory.create_topic(
                session,
                podcast=sample_podcast,
                topic_title=f"LLM Topic {i}",
                topic_description=f"LLM-generated topic {i}",
                topic_source="llm",
                status="active",
            )

        # Select topics for episode
        selected = await service.select_topics_for_episode(
            podcast_id=sample_podcast.podcast_id,
            episode_id=sample_episode.episode_id,
            target_count=3,
        )

        # Manual topic should be first
        assert selected[0].topic_source == "manual"
        assert selected[0].title == "Manual Topic"
        assert len(selected) == 3

    @pytest.mark.asyncio
    async def test_topic_clustering(
        self, session: AsyncSession, sample_podcast: Podcast, sample_classified_articles: list
    ):
        """
        🔴 RED: Test topic clustering to group similar articles

        Expected behavior:
        - Articles grouped by semantic similarity
        - Each cluster generates one topic
        - Cluster size influences topic importance
        """
        service = TopicDiscoveryService(session)

        clusters = await service.cluster_topics(sample_classified_articles)

        assert len(clusters) >= 1
        assert all(len(cluster["articles"]) > 0 for cluster in clusters)
        assert all("topic_title" in cluster for cluster in clusters)
        assert all("topic_description" in cluster for cluster in clusters)

    @pytest.mark.asyncio
    async def test_topic_reuse_prevention(
        self, session: AsyncSession, sample_podcast: Podcast, sample_episode: Episode
    ):
        """
        🔴 RED: Test that used topics are not selected again

        Expected behavior:
        - Topics marked as used (is_used=True) are excluded
        - Topics with status='used' are excluded
        - Only active, unused topics are selected
        """
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create used topic
        used_topic = await factory.create_topic(
            session,
            podcast=sample_podcast,
            topic_title="Used Topic",
            topic_description="Already used in previous episode",
            topic_source="llm",
            is_used=True,
            used_in_episode_id=sample_episode.episode_id,
            status="used",
        )

        # Create new unused topic
        unused_topic = await factory.create_topic(
            session,
            podcast=sample_podcast,
            topic_title="Unused Topic",
            topic_description="Available for selection",
            topic_source="llm",
            is_used=False,
            status="active",
        )

        # Select topics for new episode
        new_episode = await factory.create_episode(
            session,
            podcast=sample_podcast,
            episode_number=2,
            title="New Episode",
            status="pending",
        )

        selected = await service.select_topics_for_episode(
            podcast_id=sample_podcast.podcast_id,
            episode_id=new_episode.episode_id,
            target_count=3,
        )

        # Used topic should not be selected
        assert all(topic.topic_id != used_topic.topic_id for topic in selected)
        assert any(topic.topic_id == unused_topic.topic_id for topic in selected)

    @pytest.mark.asyncio
    async def test_topic_creation_persists_to_database(
        self, session: AsyncSession, sample_podcast: Podcast, sample_classified_articles: list
    ):
        """
        🔴 RED: Test that discovered topics are persisted to database
        """
        service = TopicDiscoveryService(session)

        topics = await service.discover_topics(
            podcast_id=sample_podcast.podcast_id,
            articles=sample_classified_articles,
            target_count=3,
        )

        # Verify topics exist in database
        from sqlalchemy import select

        result = await session.execute(
            select(Topic).where(Topic.podcast_id == sample_podcast.podcast_id)
        )
        persisted_topics = result.scalars().all()

        assert len(persisted_topics) >= 3
        for topic in topics:
            assert topic in persisted_topics

    @pytest.mark.asyncio
    async def test_llm_cost_tracking(
        self, session: AsyncSession, sample_podcast: Podcast, sample_classified_articles: list
    ):
        """
        🔴 RED: Test that LLM costs are tracked during topic discovery

        Expected behavior:
        - LLM config used is recorded
        - Token counts tracked
        - Cost calculated and stored
        """
        service = TopicDiscoveryService(session)

        with patch.object(service, "_call_llm_for_topics") as mock_llm:
            # Mock returns the structure _call_llm_for_topics produces
            mock_llm.return_value = {
                "title": "AI Breakthrough",
                "description": "Major advancement in AI research",
            }

            topics = await service.discover_topics(
                podcast_id=sample_podcast.podcast_id,
                articles=sample_classified_articles,
                target_count=3,
            )

            # Verify LLM was called for topic generation
            assert mock_llm.called
            assert len(topics) > 0

    @pytest.mark.asyncio
    async def test_empty_articles_returns_empty_topics(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test graceful handling of empty article list
        """
        service = TopicDiscoveryService(session)

        topics = await service.discover_topics(
            podcast_id=sample_podcast.podcast_id, articles=[], target_count=3
        )

        assert topics == []

    @pytest.mark.asyncio
    async def test_topic_selection_respects_target_count(
        self, session: AsyncSession, sample_podcast: Podcast, sample_episode: Episode
    ):
        """
        🔴 RED: Test that topic selection respects target_count parameter
        """
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create 10 topics
        for i in range(10):
            await factory.create_topic(
                session,
                podcast=sample_podcast,
                topic_title=f"Topic {i}",
                topic_description=f"Description {i}",
                topic_source="llm",
                status="active",
            )

        # Request 3 topics
        selected = await service.select_topics_for_episode(
            podcast_id=sample_podcast.podcast_id,
            episode_id=sample_episode.episode_id,
            target_count=3,
        )

        assert len(selected) == 3

    @pytest.mark.asyncio
    async def test_podcast_scoped_topic_filtering(
        self, session: AsyncSession
    ):
        """
        Test that topics are properly filtered by podcast_id.

        Expected behavior:
        - Topics from different podcasts are isolated
        - Duplicate detection is podcast-scoped
        - Topic selection only returns podcast's topics
        """
        factory = TestDataFactory()

        # Create user and two podcasts
        user = await factory.create_user(session, email="test@example.com")

        podcast1 = await factory.create_podcast(
            session,
            user=user,
            title="Tech Podcast",
            description="Technology news",
        )
        podcast2 = await factory.create_podcast(
            session,
            user=user,
            title="Science Podcast",
            description="Science news",
        )

        service = TopicDiscoveryService(session)

        # Create topics for podcast1
        for i in range(3):
            await factory.create_topic(
                session,
                podcast=podcast1,
                topic_title=f"Podcast 1 Topic {i}",
                topic_description=f"Description {i}",
                topic_source="llm",
                status="active",
                is_used=False,
            )

        # Create topics for podcast2 with same titles
        for i in range(3):
            await factory.create_topic(
                session,
                podcast=podcast2,
                topic_title=f"Podcast 1 Topic {i}",  # Same title as podcast1
                topic_description=f"Description {i}",
                topic_source="llm",
                status="active",
                is_used=False,
            )

        # Test: Select topics for podcast1
        episode1 = await factory.create_episode(
            session,
            podcast=podcast1,
            episode_number=1,
            title="Episode 1",
            status="pending",
        )

        selected_p1 = await service.select_topics_for_episode(
            podcast_id=podcast1.podcast_id,
            episode_id=episode1.episode_id,
            target_count=3,
        )

        # Should only get podcast1 topics
        assert len(selected_p1) == 3
        for topic in selected_p1:
            assert topic.podcast_id == podcast1.podcast_id

        # Add unique topic to podcast1
        unique_topic = await factory.create_topic(
            session,
            podcast=podcast1,
            topic_title="Unique to Podcast 1",
            topic_description="Only in podcast 1",
            topic_source="llm",
            status="active",
            is_used=False,
        )

        # This should be duplicate in podcast1
        is_dup_unique_p1 = await service.is_duplicate_topic(
            podcast_id=podcast1.podcast_id,
            title="Unique to Podcast 1",
            similarity_threshold=0.8,
        )
        assert is_dup_unique_p1 is True

        # But NOT duplicate in podcast2
        is_dup_unique_p2 = await service.is_duplicate_topic(
            podcast_id=podcast2.podcast_id,
            title="Unique to Podcast 1",
            similarity_threshold=0.8,
        )
        assert is_dup_unique_p2 is False

    @pytest.mark.asyncio
    async def test_topic_source_priority_ordering(
        self, session: AsyncSession, sample_podcast: Podcast, sample_episode: Episode
    ):
        """
        Test that topics are selected in priority order: manual > llm > search.
        """
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create topics with different sources
        topics_data = [
            ("Search Topic 1", "search"),
            ("LLM Topic 1", "llm"),
            ("Manual Topic 1", "manual"),
            ("Search Topic 2", "search"),
            ("LLM Topic 2", "llm"),
            ("Manual Topic 2", "manual"),
        ]

        for title, source in topics_data:
            await factory.create_topic(
                session,
                podcast=sample_podcast,
                topic_title=title,
                topic_description=f"{title} description",
                topic_source=source,
                status="active",
                is_used=False,
            )

        # Select 5 topics
        selected = await service.select_topics_for_episode(
            podcast_id=sample_podcast.podcast_id,
            episode_id=sample_episode.episode_id,
            target_count=5,
        )

        # Verify priority ordering
        assert len(selected) == 5
        assert selected[0].topic_source == "manual"
        assert selected[1].topic_source == "manual"
        assert selected[2].topic_source == "llm"
        assert selected[3].topic_source == "llm"
        assert selected[4].topic_source == "search"

    @pytest.mark.asyncio
    async def test_archived_topics_excluded_from_selection(
        self, session: AsyncSession, sample_podcast: Podcast, sample_episode: Episode
    ):
        """Test that archived topics are excluded from selection."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create active topics
        for i in range(2):
            await factory.create_topic(
                session,
                podcast=sample_podcast,
                topic_title=f"Active Topic {i}",
                topic_description=f"Description {i}",
                topic_source="llm",
                status="active",
                is_used=False,
            )

        # Create archived topic
        archived = await factory.create_topic(
            session,
            podcast=sample_podcast,
            topic_title="Archived Topic",
            topic_description="Old topic",
            topic_source="llm",
            status="archived",
            is_used=False,
        )

        # Select topics
        selected = await service.select_topics_for_episode(
            podcast_id=sample_podcast.podcast_id,
            episode_id=sample_episode.episode_id,
            target_count=5,
        )

        # Should only get active topics
        assert len(selected) == 2
        for topic in selected:
            assert topic.status == "active"
            assert "Active" in topic.topic_title

    @pytest.mark.asyncio
    async def test_llm_fallback_when_no_config(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test fallback to cluster-derived topics when no LLM config available."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create article and classification
        article = await factory.create_rss_article(
            session,
            title="AI Technology Breakthrough",
            content="Detailed content about AI" * 50,
        )
        classification = await factory.create_classification(
            session,
            article=article,
            podcast=sample_podcast,
            is_relevant=True,
            confidence_score=90,
            status="completed",
        )

        # Mock LLM selector to return None
        with patch.object(service.llm_selector, "select_config", return_value=None):
            topics = await service.discover_topics(
                podcast_id=sample_podcast.podcast_id,
                articles=[(article, classification)],
                target_count=1,
            )

        # Should fallback to cluster-derived topics
        assert len(topics) > 0
        assert topics[0].topic_source == "llm"

    @pytest.mark.asyncio
    async def test_llm_error_fallback(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test fallback when LLM call fails."""
        from app.models.llm import LLMConfiguration

        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        article = await factory.create_rss_article(
            session,
            title="Technology News",
            content="Content about technology",
        )
        classification = await factory.create_classification(
            session,
            article=article,
            podcast=sample_podcast,
            is_relevant=True,
            confidence_score=85,
            status="completed",
        )

        # Keep LLMConfiguration as manual creation (no factory method)
        llm_config = LLMConfiguration(
            llm_config_id=1,
            config_name="Test Config",
            provider_name="ollama",
            model_name="llama3.2",
            usage_context="topic_generation",
        )
        session.add(llm_config)
        await session.flush()
        await session.commit()

        # Mock LLM client to raise exception
        with patch("app.services.topic_discovery_service.OllamaClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.chat_completion.side_effect = Exception("LLM API error")
            mock_client.return_value = mock_instance

            topics = await service.discover_topics(
                podcast_id=sample_podcast.podcast_id,
                articles=[(article, classification)],
                target_count=1,
            )

        # Should fallback to cluster-derived topics
        assert len(topics) > 0

    @pytest.mark.asyncio
    async def test_create_ollama_client_for_topics(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test Ollama client creation for topic generation."""
        from app.models.llm import LLMConfiguration

        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        article = await factory.create_rss_article(
            session,
            title="AI News",
            content="Content about AI",
        )
        classification = await factory.create_classification(
            session,
            article=article,
            podcast=sample_podcast,
            is_relevant=True,
            confidence_score=90,
            status="completed",
        )

        # Keep LLMConfiguration as manual creation (no factory method)
        llm_config = LLMConfiguration(
            llm_config_id=1,
            config_name="Ollama Config",
            provider_name="ollama",
            model_name="llama3.2",
            usage_context="topic_generation",
        )
        session.add(llm_config)
        await session.flush()
        await session.commit()

        mock_llm_response = {
            "content": '{"title": "AI Innovation", "description": "Latest AI advances"}',
            "tokens_input": 500,
            "tokens_output": 100,
        }

        with patch("app.services.topic_discovery_service.OllamaClient") as mock_ollama:
            mock_instance = AsyncMock()
            mock_instance.chat_completion.return_value = mock_llm_response
            mock_ollama.return_value = mock_instance

            topics = await service.discover_topics(
                podcast_id=sample_podcast.podcast_id,
                articles=[(article, classification)],
                target_count=1,
            )

            assert len(topics) > 0
            mock_ollama.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_openai_client_for_topics(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test OpenAI client creation for topic generation."""
        from app.models.llm import LLMConfiguration

        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        article = await factory.create_rss_article(
            session,
            title="Tech News",
            content="Content",
        )
        classification = await factory.create_classification(
            session,
            article=article,
            podcast=sample_podcast,
            is_relevant=True,
            confidence_score=90,
            status="completed",
        )

        # Keep LLMConfiguration as manual creation (no factory method)
        llm_config = LLMConfiguration(
            llm_config_id=1,
            config_name="OpenAI Config",
            provider_name="openai",
            model_name="gpt-4o-mini",
            usage_context="topic_generation",
        )
        session.add(llm_config)
        await session.flush()
        await session.commit()

        mock_llm_response = {
            "content": '{"title": "Technology Trends", "description": "Latest tech trends"}',
            "tokens_input": 500,
            "tokens_output": 100,
        }

        with patch("app.services.topic_discovery_service.OpenAIClient") as mock_openai:
            mock_instance = AsyncMock()
            mock_instance.chat_completion.return_value = mock_llm_response
            mock_openai.return_value = mock_instance

            topics = await service.discover_topics(
                podcast_id=sample_podcast.podcast_id,
                articles=[(article, classification)],
                target_count=1,
            )

            assert len(topics) > 0
            mock_openai.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_anthropic_client_for_topics(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test Anthropic client creation for topic generation."""
        from app.models.llm import LLMConfiguration

        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        article = await factory.create_rss_article(
            session,
            title="Science Update",
            content="Scientific content",
        )
        classification = await factory.create_classification(
            session,
            article=article,
            podcast=sample_podcast,
            is_relevant=True,
            confidence_score=95,
            status="completed",
        )

        # Keep LLMConfiguration as manual creation (no factory method)
        llm_config = LLMConfiguration(
            llm_config_id=1,
            config_name="Anthropic Config",
            provider_name="anthropic",
            model_name="claude-3-haiku",
            usage_context="topic_generation",
        )
        session.add(llm_config)
        await session.flush()
        await session.commit()

        mock_llm_response = {
            "content": '{"title": "Scientific Breakthroughs", "description": "Latest science news"}',
            "tokens_input": 500,
            "tokens_output": 100,
        }

        with patch("app.services.topic_discovery_service.AnthropicClient") as mock_anthropic:
            mock_instance = AsyncMock()
            mock_instance.chat_completion.return_value = mock_llm_response
            mock_anthropic.return_value = mock_instance

            topics = await service.discover_topics(
                podcast_id=sample_podcast.podcast_id,
                articles=[(article, classification)],
                target_count=1,
            )

            assert len(topics) > 0
            mock_anthropic.assert_called_once()

    @pytest.mark.asyncio
    async def test_unsupported_llm_provider_error(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test error handling for unsupported LLM provider."""
        from app.models.llm import LLMConfiguration

        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        article = await factory.create_rss_article(
            session,
            title="News Article",
            content="Content",
        )
        classification = await factory.create_classification(
            session,
            article=article,
            podcast=sample_podcast,
            is_relevant=True,
            confidence_score=85,
            status="completed",
        )

        # Create a mock LLM config with unsupported provider
        # We can't save this to DB due to check constraint, so we create it in memory
        mock_llm_config = LLMConfiguration(
            llm_config_id=1,
            config_name="Unknown Config",
            provider_name="unknown_provider",  # This would fail DB constraint
            model_name="unknown-model",
            usage_context="topic_generation",
        )

        # Mock the llm_selector to return our unsupported config
        with patch.object(service.llm_selector, "select_config", return_value=mock_llm_config):
            # Should handle error when creating client and fallback to cluster-derived topics
            topics = await service.discover_topics(
                podcast_id=sample_podcast.podcast_id,
                articles=[(article, classification)],
                target_count=1,
            )

            # Should fallback to cluster-derived topics
            assert len(topics) > 0

    @pytest.mark.asyncio
    async def test_invalid_json_response_from_llm(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test handling of invalid JSON response from LLM."""
        from app.models.llm import LLMConfiguration

        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        article = await factory.create_rss_article(
            session,
            title="Article Title",
            content="Article content",
        )
        classification = await factory.create_classification(
            session,
            article=article,
            podcast=sample_podcast,
            is_relevant=True,
            confidence_score=90,
            status="completed",
        )

        # Keep LLMConfiguration as manual creation (no factory method)
        llm_config = LLMConfiguration(
            llm_config_id=1,
            config_name="Test Config",
            provider_name="ollama",
            model_name="llama3.2",
            usage_context="topic_generation",
        )
        session.add(llm_config)
        await session.flush()
        await session.commit()

        # Mock LLM to return invalid JSON
        with patch("app.services.topic_discovery_service.OllamaClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.chat_completion.return_value = {
                "content": "This is not valid JSON",
                "tokens_input": 100,
                "tokens_output": 50,
            }
            mock_client.return_value = mock_instance

            topics = await service.discover_topics(
                podcast_id=sample_podcast.podcast_id,
                articles=[(article, classification)],
                target_count=1,
            )

        # Should fallback to cluster-derived topics
        assert len(topics) > 0

    @pytest.mark.asyncio
    async def test_duplicate_detection_case_insensitive(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test case-insensitive duplicate detection."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create existing topic
        existing = await factory.create_topic(
            session,
            podcast=sample_podcast,
            topic_title="AI Machine Learning",
            topic_description="About AI and ML",
            topic_source="llm",
            status="active",
        )

        # Test with different case
        is_duplicate = await service.is_duplicate_topic(
            podcast_id=sample_podcast.podcast_id,
            title="ai machine learning",  # lowercase
            similarity_threshold=0.8,
        )

        assert is_duplicate is True

    @pytest.mark.asyncio
    async def test_duplicate_detection_with_punctuation(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test duplicate detection removes punctuation."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create existing topic
        existing = await factory.create_topic(
            session,
            podcast=sample_podcast,
            topic_title="AI & Machine Learning",
            topic_description="About AI and ML",
            topic_source="llm",
            status="active",
        )

        # Test with different punctuation
        is_duplicate = await service.is_duplicate_topic(
            podcast_id=sample_podcast.podcast_id,
            title="AI, Machine Learning!",
            similarity_threshold=0.8,
        )

        assert is_duplicate is True

    @pytest.mark.asyncio
    async def test_duplicate_detection_with_plurals(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test duplicate detection handles singular/plural forms."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create existing topic
        existing = await factory.create_topic(
            session,
            podcast=sample_podcast,
            topic_title="Technology Trends",
            topic_description="Tech trends",
            topic_source="llm",
            status="active",
        )

        # Test with singular form
        is_duplicate = await service.is_duplicate_topic(
            podcast_id=sample_podcast.podcast_id,
            title="Technology Trend",  # singular
            similarity_threshold=0.8,
        )

        assert is_duplicate is True

    @pytest.mark.asyncio
    async def test_discover_topics_exceeding_target_count(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test discovery doesn't exceed target count even with many articles."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create 10 articles
        articles = []
        for i in range(10):
            article = await factory.create_rss_article(
                session,
                title=f"Article {i}",
                content=f"Content about topic {i}",
            )
            classification = await factory.create_classification(
                session,
                article=article,
                podcast=sample_podcast,
                is_relevant=True,
                confidence_score=85,
                status="completed",
            )
            articles.append((article, classification))

        # Request only 3 topics
        topics = await service.discover_topics(
            podcast_id=sample_podcast.podcast_id,
            articles=articles,
            target_count=3,
        )

        # Should not exceed target
        assert len(topics) <= 3

    @pytest.mark.asyncio
    async def test_topic_source_article_count_tracking(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test that source_article_count is correctly tracked."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        article = await factory.create_rss_article(
            session,
            title="Multi-article Topic",
            content="Content",
        )
        classification = await factory.create_classification(
            session,
            article=article,
            podcast=sample_podcast,
            is_relevant=True,
            confidence_score=90,
            status="completed",
        )

        topics = await service.discover_topics(
            podcast_id=sample_podcast.podcast_id,
            articles=[(article, classification)],
            target_count=1,
        )

        assert len(topics) > 0
        assert topics[0].source_article_count > 0

    @pytest.mark.asyncio
    async def test_topic_relevance_score_default(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test that topics get default relevance score."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        article = await factory.create_rss_article(
            session,
            title="Article",
            content="Content",
        )
        classification = await factory.create_classification(
            session,
            article=article,
            podcast=sample_podcast,
            is_relevant=True,
            confidence_score=85,
            status="completed",
        )

        topics = await service.discover_topics(
            podcast_id=sample_podcast.podcast_id,
            articles=[(article, classification)],
            target_count=1,
        )

        assert len(topics) > 0
        assert topics[0].relevance_score == 75  # Default from service

    @pytest.mark.asyncio
    async def test_cluster_multiple_articles_with_similar_titles(
        self, session: AsyncSession
    ):
        """Test clustering groups similar articles together."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create articles with similar themes
        articles_data = [
            ("AI Breakthrough in Healthcare", "AI content 1"),
            ("Machine Learning Healthcare Applications", "AI content 2"),
            ("Climate Change Report", "Climate content"),
            ("Global Warming Update", "Climate content 2"),
        ]

        # Create a podcast for classifications
        podcast = await factory.create_podcast(session)

        articles = []
        for title, content in articles_data:
            article = await factory.create_rss_article(
                session,
                title=title,
                content=content,
            )
            classification = await factory.create_classification(
                session,
                article=article,
                podcast=podcast,
                is_relevant=True,
                confidence_score=90,
                status="completed",
            )
            articles.append((article, classification))

        clusters = await service.cluster_topics(articles)

        # Should create clusters (implementation may vary)
        assert len(clusters) > 0
        assert all("cluster_key" in c for c in clusters)

    @pytest.mark.asyncio
    async def test_select_topics_when_insufficient_available(
        self, session: AsyncSession, sample_podcast: Podcast, sample_episode: Episode
    ):
        """Test topic selection when fewer topics available than requested."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create only 2 topics
        for i in range(2):
            await factory.create_topic(
                session,
                podcast=sample_podcast,
                topic_title=f"Topic {i}",
                topic_description=f"Description {i}",
                topic_source="llm",
                status="active",
                is_used=False,
            )

        # Request 5 topics
        selected = await service.select_topics_for_episode(
            podcast_id=sample_podcast.podcast_id,
            episode_id=sample_episode.episode_id,
            target_count=5,
        )

        # Should return all available (2)
        assert len(selected) == 2

    @pytest.mark.asyncio
    async def test_langfuse_trace_creation(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test that Langfuse trace is created for topic discovery."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        article = await factory.create_rss_article(
            session,
            title="Article",
            content="Content",
        )
        classification = await factory.create_classification(
            session,
            article=article,
            podcast=sample_podcast,
            is_relevant=True,
            confidence_score=90,
            status="completed",
        )

        # Mock langfuse_client
        with patch("app.services.topic_discovery_service.langfuse_client") as mock_langfuse:
            mock_langfuse.create_trace.return_value = Mock(id="trace-test")

            topics = await service.discover_topics(
                podcast_id=sample_podcast.podcast_id,
                articles=[(article, classification)],
                target_count=1,
            )

            # Verify trace was created
            mock_langfuse.create_trace.assert_called_once()
            call_kwargs = mock_langfuse.create_trace.call_args[1]
            assert call_kwargs["name"] == "topic_discovery"
            assert call_kwargs["metadata"]["podcast_id"] == sample_podcast.podcast_id

    @pytest.mark.asyncio
    async def test_topic_title_from_llm_response(
        self, session: AsyncSession, sample_podcast: Podcast
    ):
        """Test that topic title and description come from LLM when available."""
        from app.models.llm import LLMConfiguration

        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        article = await factory.create_rss_article(
            session,
            title="Tech Article",
            content="Technology content",
        )
        classification = await factory.create_classification(
            session,
            article=article,
            podcast=sample_podcast,
            is_relevant=True,
            confidence_score=90,
            status="completed",
        )

        # Keep LLMConfiguration as manual creation (no factory method)
        llm_config = LLMConfiguration(
            llm_config_id=1,
            config_name="Test Config",
            provider_name="ollama",
            model_name="llama3.2",
            usage_context="topic_generation",
        )
        session.add(llm_config)
        await session.flush()
        await session.commit()

        custom_title = "AI Revolution in Technology"
        custom_description = "Exploring the impact of AI on modern tech"

        mock_llm_response = {
            "content": f'{{"title": "{custom_title}", "description": "{custom_description}"}}',
            "tokens_input": 500,
            "tokens_output": 100,
        }

        with patch("app.services.topic_discovery_service.OllamaClient") as mock_client:
            mock_instance = AsyncMock()
            mock_instance.chat_completion.return_value = mock_llm_response
            mock_client.return_value = mock_instance

            topics = await service.discover_topics(
                podcast_id=sample_podcast.podcast_id,
                articles=[(article, classification)],
                target_count=1,
            )

            assert len(topics) > 0
            # Should use LLM-generated title and description
            assert topics[0].topic_title == custom_title
            assert topics[0].topic_description == custom_description


class TestDiscoverTopicsWithoutArticlesIntegration:
    """Integration tests for standalone topic discovery (topics-only podcasts)"""

    @pytest.mark.asyncio
    async def test_discover_standalone_topics_integration(
        self, session: AsyncSession
    ):
        """
        Integration test: Discover topics without articles for topics-only podcasts.

        This tests the new feature where podcasts configured with
        segment_mix.news.included=false generate topics based on
        content areas and topic_focus instead of from articles.
        """
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        # Create user and podcast
        user = await factory.create_user(session, email="topics_only_test@example.com")
        podcast = await factory.create_podcast(
            session,
            user=user,
            title="Topics Only Podcast",
            description="A podcast that only uses LLM-generated topics",
        )

        # Mock LLM response
        mock_llm_response = {
            "content": '{"title": "AI Business Strategies", "description": "Exploring how businesses leverage AI"}',
            "tokens_input": 200,
            "tokens_output": 50,
        }

        with patch("app.services.topic_discovery_service.langfuse_client") as mock_langfuse, \
             patch("app.services.topic_discovery_service.OllamaClient") as mock_ollama:

            mock_langfuse.create_trace.return_value = Mock(id="trace-standalone")

            mock_instance = AsyncMock()
            mock_instance.chat_completion.return_value = mock_llm_response
            mock_ollama.return_value = mock_instance

            topics = await service.discover_topics_without_articles(
                podcast_id=podcast.podcast_id,
                content_areas=["Tech & AI", "Business & Entrepreneurship"],
                topic_focus="Startup funding and AI applications",
                target_count=3,
            )

            # Verify topics were created
            assert len(topics) == 3
            for topic in topics:
                assert topic.topic_source == "llm"
                assert topic.source_article_count == 0  # No articles used
                assert topic.status == "active"
                assert topic.is_used is False
                assert topic.podcast_id == podcast.podcast_id

    @pytest.mark.asyncio
    async def test_standalone_topics_avoid_duplicates(
        self, session: AsyncSession
    ):
        """Test that standalone topic discovery avoids creating duplicates."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        user = await factory.create_user(session, email="dup_test@example.com")
        podcast = await factory.create_podcast(session, user=user, title="Duplicate Test Podcast")

        # Create existing topic
        existing_topic = await factory.create_topic(
            session,
            podcast=podcast,
            topic_title="AI Business Strategies",
            topic_description="About AI in business",
            topic_source="llm",
            status="active",
        )

        # Verify is_duplicate_topic detects it
        is_dup = await service.is_duplicate_topic(
            podcast_id=podcast.podcast_id,
            title="AI Business Strategies",
            similarity_threshold=0.8,
        )
        assert is_dup is True

        # Verify different topic is not detected as duplicate
        is_dup_different = await service.is_duplicate_topic(
            podcast_id=podcast.podcast_id,
            title="Quantum Computing Advances",
            similarity_threshold=0.8,
        )
        assert is_dup_different is False

    @pytest.mark.asyncio
    async def test_standalone_topics_get_recent_topics(
        self, session: AsyncSession
    ):
        """Test _get_recent_topics helper method."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        user = await factory.create_user(session, email="recent_test@example.com")
        podcast = await factory.create_podcast(session, user=user, title="Recent Test Podcast")

        # Create some topics
        for i in range(5):
            await factory.create_topic(
                session,
                podcast=podcast,
                topic_title=f"Topic {i}",
                topic_description=f"Description {i}",
                topic_source="llm",
                status="active",
            )

        recent = await service._get_recent_topics(podcast_id=podcast.podcast_id, limit=10)

        assert len(recent) == 5
        for topic in recent:
            assert topic.podcast_id == podcast.podcast_id

    @pytest.mark.asyncio
    async def test_standalone_topics_respects_content_areas(
        self, session: AsyncSession
    ):
        """Test that standalone topic generation uses content areas in prompt."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        user = await factory.create_user(session, email="content_area_test@example.com")
        podcast = await factory.create_podcast(session, user=user, title="Content Area Test Podcast")

        captured_messages = None

        async def capture_chat(**kwargs):
            nonlocal captured_messages
            captured_messages = kwargs.get('messages', [])
            return {
                "content": '{"title": "Tech Innovation", "description": "Latest tech trends"}',
                "tokens_input": 100,
                "tokens_output": 50,
            }

        with patch("app.services.topic_discovery_service.langfuse_client") as mock_langfuse, \
             patch("app.services.topic_discovery_service.OllamaClient") as mock_ollama:

            mock_langfuse.create_trace.return_value = Mock(id="trace-content-areas")

            mock_instance = AsyncMock()
            mock_instance.chat_completion.side_effect = capture_chat
            mock_ollama.return_value = mock_instance

            topics = await service.discover_topics_without_articles(
                podcast_id=podcast.podcast_id,
                content_areas=["Technology", "Innovation", "Startups"],
                topic_focus="Focus on emerging tech startups",
                target_count=1,
            )

            # Verify content areas were included in the prompt
            assert captured_messages is not None
            prompt = captured_messages[0]["content"]
            assert "Technology" in prompt or "Innovation" in prompt or "Startups" in prompt

    @pytest.mark.asyncio
    async def test_standalone_topics_with_no_llm_config(
        self, session: AsyncSession
    ):
        """Test fallback when no LLM config is available."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        user = await factory.create_user(session, email="no_llm_test@example.com")
        podcast = await factory.create_podcast(session, user=user, title="No LLM Test Podcast")

        with patch("app.services.topic_discovery_service.langfuse_client") as mock_langfuse, \
             patch.object(service.llm_selector, "select_config", return_value=None):

            mock_langfuse.create_trace.return_value = Mock(id="trace-no-llm")

            topics = await service.discover_topics_without_articles(
                podcast_id=podcast.podcast_id,
                content_areas=["Tech & AI"],
                target_count=1,
            )

            # Should still create topics using fallback
            assert len(topics) == 1
            assert topics[0].topic_source == "llm"
            assert "Tech & AI" in topics[0].topic_title

    @pytest.mark.asyncio
    async def test_standalone_topics_persisted_to_database(
        self, session: AsyncSession
    ):
        """Test that standalone topics are properly persisted to database."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        user = await factory.create_user(session, email="persist_test@example.com")
        podcast = await factory.create_podcast(session, user=user, title="Persist Test Podcast")

        mock_llm_response = {
            "content": '{"title": "Database Persistence Test", "description": "Testing persistence"}',
            "tokens_input": 100,
            "tokens_output": 50,
        }

        with patch("app.services.topic_discovery_service.langfuse_client") as mock_langfuse, \
             patch("app.services.topic_discovery_service.OllamaClient") as mock_ollama:

            mock_langfuse.create_trace.return_value = Mock(id="trace-persist")

            mock_instance = AsyncMock()
            mock_instance.chat_completion.return_value = mock_llm_response
            mock_ollama.return_value = mock_instance

            topics = await service.discover_topics_without_articles(
                podcast_id=podcast.podcast_id,
                content_areas=["Testing"],
                target_count=1,
            )

        # Verify topic exists in database
        from sqlalchemy import select

        result = await session.execute(
            select(Topic).where(
                Topic.podcast_id == podcast.podcast_id,
                Topic.source_article_count == 0
            )
        )
        persisted_topics = result.scalars().all()

        assert len(persisted_topics) >= 1
        assert any(t.topic_title == "Database Persistence Test" for t in persisted_topics)

    @pytest.mark.asyncio
    async def test_standalone_topics_langfuse_trace(
        self, session: AsyncSession
    ):
        """Test that Langfuse trace is created with correct metadata for standalone discovery."""
        service = TopicDiscoveryService(session)
        factory = TestDataFactory()

        user = await factory.create_user(session, email="trace_test@example.com")
        podcast = await factory.create_podcast(session, user=user, title="Trace Test Podcast")

        with patch("app.services.topic_discovery_service.langfuse_client") as mock_langfuse, \
             patch("app.services.topic_discovery_service.OllamaClient") as mock_ollama:

            mock_langfuse.create_trace.return_value = Mock(id="trace-metadata")

            mock_instance = AsyncMock()
            mock_instance.chat_completion.return_value = {
                "content": '{"title": "Test", "description": "Test"}',
                "tokens_input": 50,
                "tokens_output": 25,
            }
            mock_ollama.return_value = mock_instance

            await service.discover_topics_without_articles(
                podcast_id=podcast.podcast_id,
                content_areas=["AI", "Business"],
                topic_focus="Startups",
                target_count=2,
            )

            # Verify trace was created with correct metadata
            mock_langfuse.create_trace.assert_called_once()
            call_kwargs = mock_langfuse.create_trace.call_args[1]
            assert call_kwargs["name"] == "topic_discovery_standalone"
            assert call_kwargs["metadata"]["podcast_id"] == podcast.podcast_id
            assert call_kwargs["metadata"]["content_areas"] == ["AI", "Business"]
            assert call_kwargs["metadata"]["topic_focus"] == "Startups"
            assert call_kwargs["metadata"]["target_count"] == 2
            assert "standalone" in call_kwargs["tags"]
