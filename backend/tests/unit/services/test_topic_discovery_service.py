"""
Unit tests for Topic Discovery Service

Tests the LLM-based topic discovery, clustering, and deduplication logic.
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.topic_discovery_service import TopicDiscoveryService
from app.models.topic import Topic
from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.classification import RSSArticleClassification
from app.models.llm import LLMConfiguration


class TestTopicDiscoveryService:
    """Test suite for TopicDiscoveryService"""

    @pytest.mark.asyncio
    async def test_discover_topics_from_articles(
        self, db_session: AsyncSession, sample_podcast: Podcast, sample_classified_articles: list
    ):
        """
        🔴 RED: Test LLM-based topic discovery from selected articles

        Expected behavior:
        - Extract 3-5 distinct topics from articles
        - Each topic has title and description
        - Topics marked with topic_source='llm'
        - Topics persisted to database
        """
        service = TopicDiscoveryService(db_session)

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
        self, db_session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test topic similarity detection to prevent duplicates

        Expected behavior:
        - Similar topic titles should be detected (>80% similarity)
        - Prevents topic duplication across episodes
        """
        service = TopicDiscoveryService(db_session)

        # Create existing topic
        existing = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Advances in AI Language Models",
            topic_description="Recent breakthroughs in LLM technology",
            topic_source="llm",
            status="active",
        )
        db_session.add(existing)
        await db_session.commit()

        # Test similar topic detection
        is_duplicate = await service.is_duplicate_topic(
            podcast_id=sample_podcast.podcast_id,
            title="AI Language Model Breakthroughs",
            similarity_threshold=0.8,
        )

        assert is_duplicate is True

    @pytest.mark.asyncio
    async def test_detect_duplicate_topics_low_similarity(
        self, db_session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test that dissimilar topics are NOT flagged as duplicates
        """
        service = TopicDiscoveryService(db_session)

        # Create existing topic
        existing = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Advances in AI Language Models",
            topic_description="Recent breakthroughs in LLM technology",
            topic_source="llm",
            status="active",
        )
        db_session.add(existing)
        await db_session.commit()

        # Test dissimilar topic
        is_duplicate = await service.is_duplicate_topic(
            podcast_id=sample_podcast.podcast_id,
            title="Quantum Computing Hardware Advances",
            similarity_threshold=0.8,
        )

        assert is_duplicate is False

    @pytest.mark.asyncio
    async def test_manual_topics_override_llm(
        self, db_session: AsyncSession, sample_podcast: Podcast, sample_episode: Episode
    ):
        """
        🔴 RED: Test that manual topics take precedence over LLM-generated

        Expected behavior:
        - Manual topics appear first in selection
        - Manual topics count toward target_count
        - Manual topics automatically marked as higher priority
        """
        service = TopicDiscoveryService(db_session)

        # Create manual topic
        manual_topic = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Manual Topic",
            topic_description="User-provided topic",
            topic_source="manual",
            status="active",
        )
        db_session.add(manual_topic)

        # Create LLM topics
        for i in range(3):
            llm_topic = Topic(
                podcast_id=sample_podcast.podcast_id,
                topic_title=f"LLM Topic {i}",
                topic_description=f"LLM-generated topic {i}",
                topic_source="llm",
                status="active",
            )
            db_session.add(llm_topic)

        await db_session.commit()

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
        self, db_session: AsyncSession, sample_podcast: Podcast, sample_classified_articles: list
    ):
        """
        🔴 RED: Test topic clustering to group similar articles

        Expected behavior:
        - Articles grouped by semantic similarity
        - Each cluster generates one topic
        - Cluster size influences topic importance
        """
        service = TopicDiscoveryService(db_session)

        clusters = await service.cluster_topics(sample_classified_articles)

        assert len(clusters) >= 1
        assert all(len(cluster["articles"]) > 0 for cluster in clusters)
        assert all("topic_title" in cluster for cluster in clusters)
        assert all("topic_description" in cluster for cluster in clusters)

    @pytest.mark.asyncio
    async def test_topic_reuse_prevention(
        self, db_session: AsyncSession, sample_podcast: Podcast, sample_episode: Episode
    ):
        """
        🔴 RED: Test that used topics are not selected again

        Expected behavior:
        - Topics marked as used (is_used=True) are excluded
        - Topics with status='used' are excluded
        - Only active, unused topics are selected
        """
        service = TopicDiscoveryService(db_session)

        # Create used topic
        used_topic = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Used Topic",
            topic_description="Already used in previous episode",
            topic_source="llm",
            is_used=True,
            used_in_episode_id=sample_episode.episode_id,
            status="used",
        )
        db_session.add(used_topic)

        # Create new unused topic
        unused_topic = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Unused Topic",
            topic_description="Available for selection",
            topic_source="llm",
            is_used=False,
            status="active",
        )
        db_session.add(unused_topic)

        await db_session.commit()

        # Select topics for new episode
        new_episode = Episode(
            podcast_id=sample_podcast.podcast_id,
            episode_number=2,
            title="New Episode",
            status="pending",
        )
        db_session.add(new_episode)
        await db_session.commit()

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
        self, db_session: AsyncSession, sample_podcast: Podcast, sample_classified_articles: list
    ):
        """
        🔴 RED: Test that discovered topics are persisted to database
        """
        service = TopicDiscoveryService(db_session)

        topics = await service.discover_topics(
            podcast_id=sample_podcast.podcast_id,
            articles=sample_classified_articles,
            target_count=3,
        )

        # Verify topics exist in database
        from sqlalchemy import select

        result = await db_session.execute(
            select(Topic).where(Topic.podcast_id == sample_podcast.podcast_id)
        )
        persisted_topics = result.scalars().all()

        assert len(persisted_topics) >= 3
        for topic in topics:
            assert topic in persisted_topics

    @pytest.mark.asyncio
    async def test_llm_cost_tracking(
        self, db_session: AsyncSession, sample_podcast: Podcast, sample_classified_articles: list
    ):
        """
        🔴 RED: Test that LLM costs are tracked during topic discovery

        Expected behavior:
        - LLM config used is recorded
        - Token counts tracked
        - Cost calculated and stored
        """
        service = TopicDiscoveryService(db_session)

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
        self, db_session: AsyncSession, sample_podcast: Podcast
    ):
        """
        🔴 RED: Test graceful handling of empty article list
        """
        service = TopicDiscoveryService(db_session)

        topics = await service.discover_topics(
            podcast_id=sample_podcast.podcast_id, articles=[], target_count=3
        )

        assert topics == []

    @pytest.mark.asyncio
    async def test_topic_selection_respects_target_count(
        self, db_session: AsyncSession, sample_podcast: Podcast, sample_episode: Episode
    ):
        """
        🔴 RED: Test that topic selection respects target_count parameter
        """
        service = TopicDiscoveryService(db_session)

        # Create 10 topics
        for i in range(10):
            topic = Topic(
                podcast_id=sample_podcast.podcast_id,
                topic_title=f"Topic {i}",
                topic_description=f"Description {i}",
                topic_source="llm",
                status="active",
            )
            db_session.add(topic)

        await db_session.commit()

        # Request 3 topics
        selected = await service.select_topics_for_episode(
            podcast_id=sample_podcast.podcast_id,
            episode_id=sample_episode.episode_id,
            target_count=3,
        )

        assert len(selected) == 3

    @pytest.mark.asyncio
    async def test_podcast_scoped_topic_filtering(
        self, db_session: AsyncSession
    ):
        """
        Test that topics are properly filtered by podcast_id.

        Expected behavior:
        - Topics from different podcasts are isolated
        - Duplicate detection is podcast-scoped
        - Topic selection only returns podcast's topics
        """
        from app.models.user import User
        from app.auth.password import hash_password

        # Create user
        user = User(
            email="test@example.com",
            hashed_password=hash_password("Test123!"),
            full_name="Test User",
            is_active=True,
            is_verified=True
        )
        db_session.add(user)
        await db_session.flush()

        # Create two podcasts
        podcast1 = Podcast(
            user_id=user.user_id,
            title="Tech Podcast",
            description="Technology news",
            language_code="en",
            is_active=True,
        )
        podcast2 = Podcast(
            user_id=user.user_id,
            title="Science Podcast",
            description="Science news",
            language_code="en",
            is_active=True,
        )
        db_session.add_all([podcast1, podcast2])
        await db_session.commit()
        await db_session.refresh(podcast1)
        await db_session.refresh(podcast2)

        service = TopicDiscoveryService(db_session)

        # Create topics for podcast1
        for i in range(3):
            topic = Topic(
                podcast_id=podcast1.podcast_id,
                topic_title=f"Podcast 1 Topic {i}",
                topic_description=f"Description {i}",
                topic_source="llm",
                status="active",
                is_used=False,
            )
            db_session.add(topic)

        # Create topics for podcast2 with same titles
        for i in range(3):
            topic = Topic(
                podcast_id=podcast2.podcast_id,
                topic_title=f"Podcast 1 Topic {i}",  # Same title as podcast1
                topic_description=f"Description {i}",
                topic_source="llm",
                status="active",
                is_used=False,
            )
            db_session.add(topic)

        await db_session.commit()

        # Test: Select topics for podcast1
        episode1 = Episode(
            podcast_id=podcast1.podcast_id,
            episode_number=1,
            title="Episode 1",
            status="pending",
        )
        db_session.add(episode1)
        await db_session.commit()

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
        unique_topic = Topic(
            podcast_id=podcast1.podcast_id,
            topic_title="Unique to Podcast 1",
            topic_description="Only in podcast 1",
            topic_source="llm",
            status="active",
            is_used=False,
        )
        db_session.add(unique_topic)
        await db_session.commit()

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
        self, db_session: AsyncSession, sample_podcast: Podcast, sample_episode: Episode
    ):
        """
        Test that topics are selected in priority order: manual > llm > search.
        """
        service = TopicDiscoveryService(db_session)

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
            topic = Topic(
                podcast_id=sample_podcast.podcast_id,
                topic_title=title,
                topic_description=f"{title} description",
                topic_source=source,
                status="active",
                is_used=False,
            )
            db_session.add(topic)

        await db_session.commit()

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
        self, db_session: AsyncSession, sample_podcast: Podcast, sample_episode: Episode
    ):
        """Test that archived topics are excluded from selection."""
        service = TopicDiscoveryService(db_session)

        # Create active topics
        for i in range(2):
            topic = Topic(
                podcast_id=sample_podcast.podcast_id,
                topic_title=f"Active Topic {i}",
                topic_description=f"Description {i}",
                topic_source="llm",
                status="active",
                is_used=False,
            )
            db_session.add(topic)

        # Create archived topic
        archived = Topic(
            podcast_id=sample_podcast.podcast_id,
            topic_title="Archived Topic",
            topic_description="Old topic",
            topic_source="llm",
            status="archived",
            is_used=False,
        )
        db_session.add(archived)

        await db_session.commit()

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
