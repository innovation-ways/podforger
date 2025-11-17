"""
TDD Integration Tests for Episode Service

These tests MUST fail initially - they define the expected behavior before implementation.
"""
import pytest
from app.services.episode_service import EpisodeService
from app.services.episode_state_machine import InvalidTransitionError
from app.models import Episode, Podcast, EpisodeArticle
from tests.utils.factories import TestDataFactory


class TestEpisodeServiceIntegration:
    """Integration tests for episode service with state machine"""

    @pytest.fixture
    async def episode_service(self, db_session):
        """Provide episode service instance"""
        return EpisodeService(db_session)

    @pytest.fixture
    async def podcast(self, db_session):
        """Create test podcast using TestDataFactory"""
        factory = TestDataFactory()
        podcast = await factory.create_podcast(
            db_session,
            title="Test Podcast",
            description="Test podcast for episode service tests",
            target_duration_minutes=30,
            language_code="en"
        )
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
        factory = TestDataFactory()
        episode = await factory.create_episode(
            db_session,
            podcast=podcast,
            episode_number=1,
            status="pending"
        )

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
        factory = TestDataFactory()
        episode = await factory.create_episode(
            db_session,
            podcast=podcast,
            episode_number=1,
            status="pending"
        )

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
        factory = TestDataFactory()
        episode = await factory.create_episode(
            db_session,
            podcast=podcast,
            episode_number=1,
            status="concatenating_audio"
        )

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

        # Create episode using TestDataFactory
        factory = TestDataFactory()
        episode = await factory.create_episode(
            db_session,
            podcast=podcast,
            episode_number=1,
            status="generating_content"
        )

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

        # Create episode using TestDataFactory
        factory = TestDataFactory()
        episode = await factory.create_episode(
            db_session,
            podcast=podcast,
            episode_number=1,
            status="generating_content"
        )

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


class TestF058EpisodeSegments:
    """Test F058 episode segment retrieval"""

    @pytest.fixture
    async def episode(self, db_session):
        """Create test episode using TestDataFactory"""
        factory = TestDataFactory()
        return await factory.create_episode(db_session)

    @pytest.mark.asyncio
    async def test_get_episode_segments(self, db_session, episode):
        """Should return all segments with audio paths"""
        from app.services.episode_service import EpisodeService
        from app.models.episode import EpisodeSegment

        # Create segments
        segments_data = [
            {"segment_order": 1, "segment_type": "intro", "script_text": "Intro text", "audio_file_path": "/audio/intro.mp3", "audio_duration_seconds": 30},
            {"segment_order": 2, "segment_type": "news", "script_text": "News text", "audio_file_path": "/audio/news.mp3", "audio_duration_seconds": 60},
            {"segment_order": 3, "segment_type": "outro", "script_text": "Outro text", "audio_file_path": "/audio/outro.mp3", "audio_duration_seconds": 20},
        ]

        for seg_data in segments_data:
            segment = EpisodeSegment(episode_id=episode.episode_id, **seg_data)
            db_session.add(segment)
        await db_session.commit()

        service = EpisodeService(db_session)
        segments = await service.get_episode_segments(episode.episode_id)

        assert len(segments) == 3
        assert segments[0]["segment_order"] == 1
        assert segments[0]["audio_file_path"] == "/audio/intro.mp3"
        assert segments[0]["audio_duration_seconds"] == 30

    @pytest.mark.asyncio
    async def test_get_episode_segments_empty(self, db_session, episode):
        """Should return empty list for episode with no segments"""
        from app.services.episode_service import EpisodeService

        service = EpisodeService(db_session)
        segments = await service.get_episode_segments(episode.episode_id)

        assert segments == []


class TestF058EpisodeMetadata:
    """Test F058 episode metadata update"""

    @pytest.fixture
    async def episode(self, db_session):
        """Create test episode using TestDataFactory"""
        factory = TestDataFactory()
        return await factory.create_episode(db_session)

    @pytest.mark.asyncio
    async def test_update_episode_metadata(self, db_session, episode):
        """Should update episode title and description"""
        from app.services.episode_service import EpisodeService

        service = EpisodeService(db_session)

        updated = await service.update_episode_metadata(
            episode_id=episode.episode_id,
            title="Updated Title",
            description="Updated description"
        )

        assert updated.title == "Updated Title"
        assert updated.description == "Updated description"

    @pytest.mark.asyncio
    async def test_update_episode_metadata_partial(self, db_session, episode):
        """Should allow partial updates"""
        from app.services.episode_service import EpisodeService

        episode.title = "Original Title"
        episode.description = "Original description"
        await db_session.commit()

        service = EpisodeService(db_session)

        # Update only title
        updated = await service.update_episode_metadata(
            episode_id=episode.episode_id,
            title="New Title"
        )

        assert updated.title == "New Title"
        assert updated.description == "Original description"

    @pytest.mark.asyncio
    async def test_update_episode_metadata_not_found(self, db_session):
        """Should raise error for non-existent episode"""
        from app.services.episode_service import EpisodeService

        service = EpisodeService(db_session)

        with pytest.raises(ValueError, match="Episode .* not found"):
            await service.update_episode_metadata(999999, title="New")


class TestF058EpisodeSharing:
    """Test F058 episode share token generation"""

    @pytest.fixture
    async def episode(self, db_session):
        """Create test episode using TestDataFactory"""
        factory = TestDataFactory()
        return await factory.create_episode(db_session)

    @pytest.mark.asyncio
    async def test_generate_share_token(self, db_session, episode):
        """Should generate JWT token for episode sharing"""
        from app.services.episode_service import EpisodeService

        service = EpisodeService(db_session)
        token = await service.generate_share_token(episode.episode_id)

        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 20  # JWT tokens are long

    @pytest.mark.asyncio
    async def test_generate_share_token_with_expiry(self, db_session, episode):
        """Should generate token with custom expiry"""
        from app.services.episode_service import EpisodeService

        service = EpisodeService(db_session)
        token = await service.generate_share_token(episode.episode_id, expires_hours=24)

        assert token is not None

    @pytest.mark.asyncio
    async def test_generate_share_token_not_found(self, db_session):
        """Should raise error for non-existent episode"""
        from app.services.episode_service import EpisodeService

        service = EpisodeService(db_session)

        with pytest.raises(ValueError, match="Episode .* not found"):
            await service.generate_share_token(999999)


class TestF058EpisodeSoftDelete:
    """Test F058 episode soft delete (archiving)"""

    @pytest.fixture
    async def episode(self, db_session):
        """Create test episode using TestDataFactory"""
        factory = TestDataFactory()
        return await factory.create_episode(db_session)

    @pytest.mark.asyncio
    async def test_delete_episode_soft_delete(self, db_session, episode):
        """Should soft delete episode by setting is_active=false"""
        from app.services.episode_service import EpisodeService

        service = EpisodeService(db_session)

        # Verify initially active
        assert episode.is_active is True

        # Delete
        await service.delete_episode(episode.episode_id)

        # Verify soft deleted
        await db_session.refresh(episode)
        assert episode.is_active is False
        assert episode.archived_at is not None

    @pytest.mark.asyncio
    async def test_delete_episode_not_found(self, db_session):
        """Should raise error for non-existent episode"""
        from app.services.episode_service import EpisodeService

        service = EpisodeService(db_session)

        with pytest.raises(ValueError, match="Episode .* not found"):
            await service.delete_episode(999999)
