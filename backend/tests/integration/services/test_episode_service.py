"""
TDD Integration Tests for Episode Service

These tests MUST fail initially - they define the expected behavior before implementation.
"""
import pytest
from app.services.episode_service import EpisodeService
from app.services.episode_state_machine import InvalidTransitionError
from app.models import Episode, Podcast, EpisodeArticle


class TestEpisodeServiceIntegration:
    """Integration tests for episode service with state machine"""

    @pytest.fixture
    async def episode_service(self, db_session):
        """Provide episode service instance"""
        return EpisodeService(db_session)

    @pytest.fixture
    async def podcast(self, db_session):
        """Create test podcast"""
        # Create user first
        from app.models.user import User
        from app.auth.password import hash_password

        user = User(
            email="episode_test@example.com",
            hashed_password=hash_password("TestPass123!"),
            full_name="Episode Test User",
            is_active=True,
            is_verified=True
        )
        db_session.add(user)
        await db_session.flush()

        podcast = Podcast(
            user_id=user.user_id,
            title="Test Podcast",
            description="Test podcast for episode service tests",
            target_duration_minutes=30,
            language_code="en"
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)
        return podcast

    @pytest.mark.asyncio
    async def test_create_episode_initial_state(
        self,
        episode_service,
        podcast
    ):
        """Test creating episode starts in pending state"""
        episode = await episode_service.create_episode(
            podcast_id=podcast.podcast_id,
            title="Test Episode 1"
        )

        assert episode.status == "pending"
        assert episode.episode_number == 1
        assert episode.created_date is not None
        assert episode.title == "Test Episode 1"
        assert episode.podcast_id == podcast.podcast_id

    @pytest.mark.asyncio
    async def test_create_multiple_episodes_increments_number(
        self,
        episode_service,
        podcast
    ):
        """Test creating multiple episodes increments episode number"""
        episode1 = await episode_service.create_episode(
            podcast_id=podcast.podcast_id
        )
        episode2 = await episode_service.create_episode(
            podcast_id=podcast.podcast_id
        )
        episode3 = await episode_service.create_episode(
            podcast_id=podcast.podcast_id
        )

        assert episode1.episode_number == 1
        assert episode2.episode_number == 2
        assert episode3.episode_number == 3

    @pytest.mark.asyncio
    async def test_transition_episode_state_valid(
        self,
        episode_service,
        podcast,
        db_session
    ):
        """Test valid state transition updates database and timestamp"""
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            status="pending"
        )
        db_session.add(episode)
        await db_session.commit()
        await db_session.refresh(episode)

        initial_updated_at = episode.updated_at

        updated = await episode_service.transition_state(
            episode_id=episode.episode_id,
            new_state="generating_content"
        )

        assert updated.status == "generating_content"
        assert updated.updated_at > initial_updated_at

    @pytest.mark.asyncio
    async def test_transition_episode_state_invalid_raises_error(
        self,
        episode_service,
        podcast,
        db_session
    ):
        """Test invalid state transition raises error and doesn't update database"""
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            status="pending"
        )
        db_session.add(episode)
        await db_session.commit()
        await db_session.refresh(episode)

        with pytest.raises(InvalidTransitionError):
            await episode_service.transition_state(
                episode_id=episode.episode_id,
                new_state="completed"  # Invalid: skips required states
            )

        # Verify database wasn't updated
        await db_session.refresh(episode)
        assert episode.status == "pending"

    @pytest.mark.asyncio
    async def test_transition_sets_completed_date(
        self,
        episode_service,
        podcast,
        db_session
    ):
        """Test transitioning to completed sets completed_date"""
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            status="concatenating_audio"
        )
        db_session.add(episode)
        await db_session.commit()

        updated = await episode_service.transition_state(
            episode_id=episode.episode_id,
            new_state="completed"
        )

        assert updated.completed_date is not None
        assert updated.status == "completed"

    @pytest.mark.asyncio
    async def test_select_and_associate_articles(
        self,
        episode_service,
        db_session,
        classified_articles  # From article selection fixture
    ):
        """Test article selection and association with episode"""
        # Use podcast from classified_articles fixture
        podcast = classified_articles["podcast"]

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            status="generating_content"
        )
        db_session.add(episode)
        await db_session.commit()
        await db_session.refresh(episode)

        result = await episode_service.select_and_associate_articles(
            episode_id=episode.episode_id,
            target_count=5
        )

        assert result["selected_count"] == 5
        assert len(result["article_ids"]) == 5

        # Verify association created in database
        from sqlalchemy import select
        associations = await db_session.execute(
            select(EpisodeArticle).where(
                EpisodeArticle.episode_id == episode.episode_id
            )
        )
        association_list = list(associations.scalars())
        assert len(association_list) == 5

    @pytest.mark.asyncio
    async def test_get_episode_with_articles(
        self,
        episode_service,
        db_session,
        classified_articles
    ):
        """Test retrieving episode with associated articles"""
        # Use podcast from classified_articles fixture
        podcast = classified_articles["podcast"]

        # Create episode
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            status="generating_content"
        )
        db_session.add(episode)
        await db_session.flush()

        # Associate articles
        await episode_service.select_and_associate_articles(
            episode_id=episode.episode_id,
            target_count=3
        )

        # Retrieve with articles
        result = await episode_service.get_episode_with_articles(episode.episode_id)

        assert result is not None
        assert result["episode"].episode_id == episode.episode_id
        assert result["article_count"] == 3
        assert len(result["articles"]) == 3

    @pytest.mark.asyncio
    async def test_get_episode_with_articles_not_found(
        self,
        episode_service
    ):
        """Test retrieving non-existent episode returns None"""
        result = await episode_service.get_episode_with_articles(99999)
        assert result is None
