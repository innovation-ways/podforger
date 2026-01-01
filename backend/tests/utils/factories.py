"""
Test Data Factory for PodForger Integration Tests

Creates complete database entities with automatic dependency resolution.
Follows the database dependency order to prevent foreign key violations.

IMPORTANT: Transaction Pattern
- Uses flush() + refresh() instead of commit()
- Compatible with test session's transaction rollback pattern
- All changes are isolated per test and auto-rolled back
- Never call commit() - it breaks transaction isolation

Dependency Levels:
- Level 0: users, rss_sources (no dependencies)
- Level 1: podcasts (requires user_id)
- Level 2: episodes, casters, topics (require podcast_id)
- Level 3: segments (require episode_id), tts_jobs (require segment_id + caster_id)
- Level 4: episode_segment_casters, classifications (junction tables)

Usage Example:
    factory = TestDataFactory()

    # Create episode with all dependencies
    episode = await factory.create_episode(session)
    # Auto-creates: user -> podcast -> episode

    # Create with specific podcast
    podcast = await factory.create_podcast(session)
    episode = await factory.create_episode(session, podcast=podcast)
"""

import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.podcast import Podcast
from app.models.episode import Episode, EpisodeSegment
from app.models.caster import Caster
from app.models.rss import RSSSource, RSSArticle
from app.models.topic import Topic
from app.models.classification import RSSArticleClassification, ClassificationJob
from app.models.tts_job import TTSJob
from app.auth.password import hash_password


class TestDataFactory:
    """
    Comprehensive test data factory with automatic dependency creation.

    All methods are async and automatically handle foreign key dependencies.
    Use unique identifiers to prevent duplicate key violations in tests.
    """

    # ========================================================================
    # Level 0: Base Entities (No Dependencies)
    # ========================================================================

    @staticmethod
    async def create_user(session: AsyncSession, email: Optional[str] = None, **kwargs) -> User:
        """
        Create a user with unique email.

        Args:
            session: Database session
            email: User email (auto-generated if None)
            **kwargs: Additional user fields

        Returns:
            Created User instance

        Example:
            user = await factory.create_user(session)
            user = await factory.create_user(session, email="custom@example.com")
        """
        # Generate unique email if not provided
        if email is None:
            unique_id = uuid.uuid4().hex[:8]
            email = f"user_{unique_id}@example.com"

        defaults = {
            "email": email,
            "hashed_password": hash_password("TestPass123!"),
            "first_name": "Test",
            "last_name": "User",
            "is_active": True,
            "is_verified": True,
            "is_superuser": False,
        }
        defaults.update(kwargs)

        user = User(**defaults)
        session.add(user)
        await session.flush()  # Get auto-generated user_id
        await session.refresh(user)
        return user

    @staticmethod
    async def create_rss_source(
        session: AsyncSession, rss_name: Optional[str] = None, **kwargs
    ) -> RSSSource:
        """
        Create an RSS source with unique name.

        Args:
            session: Database session
            rss_name: Source name (auto-generated if None)
            **kwargs: Additional RSS source fields

        Returns:
            Created RSSSource instance

        Example:
            source = await factory.create_rss_source(session)
            source = await factory.create_rss_source(session, feed_url="https://custom.com/feed")
        """
        if rss_name is None:
            unique_id = uuid.uuid4().hex[:8]
            rss_name = f"RSS Source {unique_id}"

        defaults = {
            "rss_name": rss_name,
            "feed_url": f"https://example.com/feed/{uuid.uuid4().hex[:8]}",
            "rss_areas": ["technology"],
            "is_active": True,
        }
        defaults.update(kwargs)

        source = RSSSource(**defaults)
        session.add(source)
        await session.flush()
        await session.refresh(source)
        return source

    # ========================================================================
    # Level 1: Entities Requiring User
    # ========================================================================

    async def create_podcast(
        self,
        session: AsyncSession,
        user: Optional[User] = None,
        title: Optional[str] = None,
        **kwargs,
    ) -> Podcast:
        """
        Create a podcast, auto-creating user if not provided.

        Also creates UserPodcast entry with role="owner" to establish ownership.

        Args:
            session: Database session
            user: Podcast owner (auto-created if None)
            title: Podcast title (auto-generated if None)
            **kwargs: Additional podcast fields

        Returns:
            Created Podcast instance

        Example:
            podcast = await factory.create_podcast(session)
            podcast = await factory.create_podcast(session, user=my_user, title="My Podcast")
        """
        # Auto-create user if not provided
        if user is None:
            user = await self.create_user(session)

        # Generate unique title if not provided
        if title is None:
            unique_id = uuid.uuid4().hex[:8]
            title = f"Test Podcast {unique_id}"

        defaults = {
            "user_id": user.id,
            "title": title,
            "description": "Test podcast description",
            "language_code": "en",
            "target_duration_minutes": 15,
            "status": "active",
            "is_active": True,
        }
        defaults.update(kwargs)

        podcast = Podcast(**defaults)
        session.add(podcast)
        await session.flush()

        # CRITICAL: Create UserPodcast entry to establish ownership
        # UserPodcastService relies on user_podcasts table, not podcasts.user_id
        from app.models.associations import UserPodcast

        user_podcast = UserPodcast(user_id=user.id, podcast_id=podcast.podcast_id, role="owner")
        session.add(user_podcast)

        await session.flush()
        await session.refresh(podcast)
        return podcast

    # ========================================================================
    # Level 2: Entities Requiring Podcast
    # ========================================================================

    async def create_episode(
        self,
        session: AsyncSession,
        podcast: Optional[Podcast] = None,
        episode_number: Optional[int] = None,
        **kwargs,
    ) -> Episode:
        """
        Create an episode, auto-creating podcast+user if not provided.

        Args:
            session: Database session
            podcast: Parent podcast (auto-created if None)
            episode_number: Episode number (auto-generated if None)
            **kwargs: Additional episode fields

        Returns:
            Created Episode instance

        Example:
            episode = await factory.create_episode(session)
            episode = await factory.create_episode(session, podcast=my_podcast)
        """
        # Auto-create podcast if not provided
        if podcast is None:
            podcast = await self.create_podcast(session)

        # Generate episode number if not provided
        if episode_number is None:
            # Use timestamp to ensure uniqueness
            episode_number = int(datetime.now(timezone.utc).timestamp() * 1000) % 1000000

        defaults = {
            "podcast_id": podcast.podcast_id,
            "episode_number": episode_number,
            "title": f"Test Episode {episode_number}",
            "description": "Test episode description",
            "status": "pending",
        }
        defaults.update(kwargs)

        episode = Episode(**defaults)
        session.add(episode)
        await session.flush()
        await session.refresh(episode)
        return episode

    async def create_caster(
        self,
        session: AsyncSession,
        podcast: Optional[Podcast] = None,
        caster_name: Optional[str] = None,
        **kwargs,
    ) -> Caster:
        """
        Create a caster, auto-creating podcast+user if not provided.

        Args:
            session: Database session
            podcast: Parent podcast (auto-created if None)
            caster_name: Caster name (auto-generated if None)
            **kwargs: Additional caster fields

        Returns:
            Created Caster instance

        Example:
            caster = await factory.create_caster(session)
            caster = await factory.create_caster(session, role="host")
        """
        # Auto-create podcast if not provided
        if podcast is None:
            podcast = await self.create_podcast(session)

        # Generate unique caster name if not provided
        if caster_name is None:
            unique_id = uuid.uuid4().hex[:8]
            caster_name = f"Test Caster {unique_id}"

        defaults = {
            "podcast_id": podcast.podcast_id,
            "caster_name": caster_name,
            "caster_bio": f"Bio for {caster_name}",
            "role": "host",
            "personality_traits": {"traits": ["enthusiastic", "knowledgeable"]},
            "voice_provider": "VibeVoice",
            "voice_filename": f"voice_{uuid.uuid4().hex[:8]}.wav",
            "language_code": "en",
            "is_active": True,
        }
        defaults.update(kwargs)

        # Convert JSON string to dict if needed (for backwards compatibility)
        if isinstance(defaults.get("personality_traits"), str):
            import json
            try:
                defaults["personality_traits"] = json.loads(defaults["personality_traits"])
            except json.JSONDecodeError:
                # If it's not valid JSON, wrap it in a description dict
                defaults["personality_traits"] = {"description": defaults["personality_traits"]}

        caster = Caster(**defaults)
        session.add(caster)
        await session.flush()
        await session.refresh(caster)
        return caster

    async def create_topic(
        self,
        session: AsyncSession,
        podcast: Optional[Podcast] = None,
        topic_title: Optional[str] = None,
        **kwargs,
    ) -> Topic:
        """
        Create a topic, auto-creating podcast+user if not provided.

        Args:
            session: Database session
            podcast: Parent podcast (auto-created if None)
            topic_title: Topic title (auto-generated if None)
            **kwargs: Additional topic fields

        Returns:
            Created Topic instance

        Example:
            topic = await factory.create_topic(session)
            topic = await factory.create_topic(session, topic_source="manual")
        """
        # Auto-create podcast if not provided
        if podcast is None:
            podcast = await self.create_podcast(session)

        # Generate unique topic title if not provided
        if topic_title is None:
            unique_id = uuid.uuid4().hex[:8]
            topic_title = f"Test Topic {unique_id}"

        defaults = {
            "podcast_id": podcast.podcast_id,
            "topic_title": topic_title,
            "topic_description": f"Description for {topic_title}",
            "topic_source": "llm",
            "status": "active",
            "is_used": False,
            "relevance_score": 85,
        }
        defaults.update(kwargs)

        topic = Topic(**defaults)
        session.add(topic)
        await session.flush()
        await session.refresh(topic)
        return topic

    # ========================================================================
    # Level 3: Entities Requiring Episode
    # ========================================================================

    async def create_segment(
        self,
        session: AsyncSession,
        episode: Optional[Episode] = None,
        segment_order: Optional[int] = None,
        **kwargs,
    ) -> EpisodeSegment:
        """
        Create an episode segment, auto-creating episode+podcast+user if not provided.

        Args:
            session: Database session
            episode: Parent episode (auto-created if None)
            segment_order: Segment order (auto-generated if None)
            **kwargs: Additional segment fields

        Returns:
            Created EpisodeSegment instance

        Example:
            segment = await factory.create_segment(session)
            segment = await factory.create_segment(session, segment_type="intro")
        """
        # Auto-create episode if not provided
        if episode is None:
            episode = await self.create_episode(session)

        # Generate segment order if not provided
        if segment_order is None:
            # Use timestamp to ensure uniqueness
            segment_order = int(datetime.now(timezone.utc).timestamp() * 1000) % 1000

        defaults = {
            "episode_id": episode.episode_id,
            "segment_order": segment_order,
            "segment_type": "topic",
            "script_text": f"Test segment script content for segment {segment_order}",
            "status": "pending",
        }
        defaults.update(kwargs)

        segment = EpisodeSegment(**defaults)
        session.add(segment)
        await session.flush()
        await session.refresh(segment)
        return segment

    # ========================================================================
    # RSS Articles and Classifications
    # ========================================================================

    async def create_rss_article(
        self,
        session: AsyncSession,
        source: Optional[RSSSource] = None,
        title: Optional[str] = None,
        **kwargs,
    ) -> RSSArticle:
        """
        Create an RSS article, auto-creating source if not provided.

        Args:
            session: Database session
            source: RSS source (auto-created if None)
            title: Article title (auto-generated if None)
            **kwargs: Additional article fields

        Returns:
            Created RSSArticle instance

        Example:
            article = await factory.create_rss_article(session)
            article = await factory.create_rss_article(session, source=my_source)
        """
        # Auto-create source if not provided
        if source is None:
            source = await self.create_rss_source(session)

        # Generate unique title if not provided
        if title is None:
            unique_id = uuid.uuid4().hex[:8]
            title = f"Test Article {unique_id}"

        defaults = {
            "source_id": source.rss_id,
            "title": title,
            "url": f"https://example.com/article/{uuid.uuid4().hex[:8]}",
            "content": "Test article content. " * 100,  # Substantial content
            "published_date": datetime.now(timezone.utc),
        }
        defaults.update(kwargs)

        article = RSSArticle(**defaults)
        session.add(article)
        await session.flush()
        await session.refresh(article)
        return article

    async def create_classification(
        self,
        session: AsyncSession,
        article: Optional[RSSArticle] = None,
        podcast: Optional[Podcast] = None,
        **kwargs,
    ) -> RSSArticleClassification:
        """
        Create an article classification, auto-creating dependencies if not provided.

        Args:
            session: Database session
            article: RSS article (auto-created if None)
            podcast: Podcast (auto-created if None)
            **kwargs: Additional classification fields

        Returns:
            Created RSSArticleClassification instance

        Example:
            classification = await factory.create_classification(session)
            classification = await factory.create_classification(
                session, article=my_article, podcast=my_podcast, is_relevant=True
            )
        """
        # Auto-create article if not provided
        if article is None:
            article = await self.create_rss_article(session)

        # Auto-create podcast if not provided
        if podcast is None:
            podcast = await self.create_podcast(session)

        defaults = {
            "article_id": article.article_id,
            "podcast_id": podcast.podcast_id,
            "status": "completed",
            "is_relevant": True,
            "confidence_score": 85,
            "reasoning_snippet": "This article is relevant to the podcast topic.",
        }
        defaults.update(kwargs)

        classification = RSSArticleClassification(**defaults)
        session.add(classification)
        await session.flush()
        await session.refresh(classification)
        return classification

    async def create_classification_job(
        self, session: AsyncSession, podcast: Optional[Podcast] = None, **kwargs
    ) -> ClassificationJob:
        """
        Create a classification job, auto-creating podcast+user if not provided.

        Args:
            session: Database session
            podcast: Podcast (auto-created if None)
            **kwargs: Additional classification job fields

        Returns:
            Created ClassificationJob instance

        Example:
            job = await factory.create_classification_job(session)
            job = await factory.create_classification_job(session, status="running")
        """
        # Auto-create podcast if not provided
        if podcast is None:
            podcast = await self.create_podcast(session)

        defaults = {
            "podcast_id": podcast.podcast_id,
            "job_type": "manual",
            "status": "pending",
            "total_articles": 0,
            "articles_processed": 0,
            "articles_classified_relevant": 0,
            "articles_failed": 0,
        }
        defaults.update(kwargs)

        job = ClassificationJob(**defaults)
        session.add(job)
        await session.flush()
        await session.refresh(job)
        return job

    # ========================================================================
    # TTS Jobs
    # ========================================================================

    async def create_tts_job(
        self, session: AsyncSession, segment: Optional[EpisodeSegment] = None, **kwargs
    ) -> TTSJob:
        """
        Create a TTS job, auto-creating segment+episode+podcast+user if not provided.

        Args:
            session: Database session
            segment: Episode segment (auto-created if None)
            **kwargs: Additional TTS job fields

        Returns:
            Created TTSJob instance

        Example:
            tts_job = await factory.create_tts_job(session)
            tts_job = await factory.create_tts_job(session, status="completed")
        """
        # Auto-create segment if not provided
        if segment is None:
            segment = await self.create_segment(session)

        defaults = {
            "segment_id": segment.segment_id,
            "script_text": segment.script_text or "Test TTS script",
            "voice_files": ["voice_001.wav"],
            "num_speakers": 1,
            "language_code": "en",
            "status": "pending",
        }
        defaults.update(kwargs)

        tts_job = TTSJob(**defaults)
        session.add(tts_job)
        await session.flush()
        await session.refresh(tts_job)
        return tts_job

    # ========================================================================
    # Convenience Methods
    # ========================================================================

    async def create_complete_podcast_setup(
        self,
        session: AsyncSession,
        num_episodes: int = 3,
        num_casters: int = 2,
        num_topics: int = 5,
    ) -> dict:
        """
        Create a complete podcast setup with episodes, casters, and topics.

        Args:
            session: Database session
            num_episodes: Number of episodes to create
            num_casters: Number of casters to create
            num_topics: Number of topics to create

        Returns:
            Dictionary with created entities:
            {
                "user": User,
                "podcast": Podcast,
                "episodes": [Episode, ...],
                "casters": [Caster, ...],
                "topics": [Topic, ...]
            }

        Example:
            setup = await factory.create_complete_podcast_setup(session)
            podcast = setup["podcast"]
            episodes = setup["episodes"]
        """
        # Create user and podcast
        user = await self.create_user(session)
        podcast = await self.create_podcast(session, user=user)

        # Create episodes
        episodes = []
        for i in range(num_episodes):
            episode = await self.create_episode(
                session,
                podcast=podcast,
                episode_number=i + 1,
                title=f"Episode {i + 1}",
            )
            episodes.append(episode)

        # Create casters
        casters = []
        for i in range(num_casters):
            role = "host" if i == 0 else "guest"
            caster = await self.create_caster(
                session,
                podcast=podcast,
                caster_name=f"Caster {i + 1}",
                role=role,
            )
            casters.append(caster)

        # Create topics
        topics = []
        for i in range(num_topics):
            topic = await self.create_topic(
                session,
                podcast=podcast,
                topic_title=f"Topic {i + 1}",
            )
            topics.append(topic)

        return {
            "user": user,
            "podcast": podcast,
            "episodes": episodes,
            "casters": casters,
            "topics": topics,
        }

    async def create_episode_with_segments(
        self,
        session: AsyncSession,
        podcast: Optional[Podcast] = None,
        num_segments: int = 5,
    ) -> dict:
        """
        Create an episode with multiple segments.

        Args:
            session: Database session
            podcast: Parent podcast (auto-created if None)
            num_segments: Number of segments to create

        Returns:
            Dictionary with created entities:
            {
                "episode": Episode,
                "segments": [EpisodeSegment, ...]
            }

        Example:
            result = await factory.create_episode_with_segments(session, num_segments=6)
            episode = result["episode"]
            segments = result["segments"]
        """
        # Create episode
        episode = await self.create_episode(session, podcast=podcast)

        # Create segments
        segment_types = ["intro", "news", "main_transition", "topic", "quick_transition", "outro"]
        segments = []

        for i in range(num_segments):
            segment_type = segment_types[i % len(segment_types)]
            segment = await self.create_segment(
                session,
                episode=episode,
                segment_order=i + 1,
                segment_type=segment_type,
            )
            segments.append(segment)

        return {
            "episode": episode,
            "segments": segments,
        }
