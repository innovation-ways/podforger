"""
Unit tests for Episode and EpisodeSegment models.

Tests episode lifecycle, status transitions, relationships, and constraints.
"""

import pytest
from sqlalchemy.exc import IntegrityError
from decimal import Decimal


@pytest.mark.asyncio
class TestEpisodeModel:
    """Test Episode model functionality."""

    @pytest.fixture
    async def test_user(self, session):
        """Create a test user for podcast ownership."""
        from app.models.user import User

        user = User(
            email="test@example.com",
            hashed_password="hashed",
            first_name="Test",
            last_name="User",
            is_active=True
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    async def test_episode_creation_with_required_fields(self, session, test_user):
        """Test creating episode with required fields."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode

        # Create podcast first
        podcast = Podcast(user_id=test_user.user_id, title="Test Podcast", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        # Create episode
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1
        )
        session.add(episode)
        await session.commit()
        await session.refresh(episode)

        assert episode.episode_id is not None
        assert episode.podcast_id == podcast.podcast_id
        assert episode.episode_number == 1
        assert episode.status == "pending"  # Default
        assert episode.created_date is not None

    async def test_episode_status_defaults_to_pending(self, session, test_user):
        """Test episode status defaults to pending."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        episode = Episode(podcast_id=podcast.podcast_id, episode_number=1)
        session.add(episode)
        await session.commit()
        await session.refresh(episode)

        assert episode.status == "pending"

    async def test_episode_unique_number_per_podcast(self, session, test_user):
        """Test episode_number is unique within podcast."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        # Create first episode
        episode1 = Episode(podcast_id=podcast.podcast_id, episode_number=1)
        session.add(episode1)
        await session.commit()

        # Try to create duplicate episode number
        episode2 = Episode(podcast_id=podcast.podcast_id, episode_number=1)
        session.add(episode2)

        with pytest.raises(IntegrityError):
            await session.commit()

    async def test_episode_cascade_delete_with_podcast(self, session, test_user):
        """Test episode is deleted when podcast is deleted."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        episode = Episode(podcast_id=podcast.podcast_id, episode_number=1)
        session.add(episode)
        await session.commit()
        await session.refresh(episode)

        episode_id = episode.episode_id

        # Delete podcast
        await session.delete(podcast)
        await session.commit()

        # Episode should be deleted
        result = await session.get(Episode, episode_id)
        assert result is None

    async def test_episode_cost_tracking(self, session, test_user):
        """Test episode cost tracking fields."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            total_cost_usd=Decimal("12.5500")
        )
        session.add(episode)
        await session.commit()
        await session.refresh(episode)

        assert episode.total_cost_usd == Decimal("12.5500")

    async def test_episode_with_audio_metadata(self, session, test_user):
        """Test episode with audio file metadata."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=1,
            audio_file_path="/audio/episode_1.mp3",
            audio_duration_seconds=1800,
            audio_file_size_bytes=25000000
        )
        session.add(episode)
        await session.commit()
        await session.refresh(episode)

        assert episode.audio_file_path == "/audio/episode_1.mp3"
        assert episode.audio_duration_seconds == 1800
        assert episode.audio_file_size_bytes == 25000000

    async def test_episode_status_transitions(self, session, test_user):
        """Test episode can transition through various statuses."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        episode = Episode(podcast_id=podcast.podcast_id, episode_number=1)
        session.add(episode)
        await session.commit()

        # Test status transitions
        episode.status = "generating_content"
        await session.commit()
        assert episode.status == "generating_content"

        episode.status = "completed"
        await session.commit()
        assert episode.status == "completed"


@pytest.mark.asyncio
class TestEpisodeSegmentModel:
    """Test EpisodeSegment model functionality."""

    @pytest.fixture
    async def test_user(self, session):
        """Create a test user for podcast ownership."""
        from app.models.user import User

        user = User(
            email="segment_test@example.com",
            hashed_password="hashed",
            first_name="Segment",
            last_name="User",
            is_active=True
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    async def test_segment_creation(self, session, test_user):
        """Test creating episode segment."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode, EpisodeSegment

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        episode = Episode(podcast_id=podcast.podcast_id, episode_number=1)
        session.add(episode)
        await session.commit()
        await session.refresh(episode)

        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="intro",
            segment_order=1,
            script_text="Welcome to the show!"
        )
        session.add(segment)
        await session.commit()
        await session.refresh(segment)

        assert segment.segment_id is not None
        assert segment.episode_id == episode.episode_id
        assert segment.segment_type == "intro"
        assert segment.segment_order == 1
        assert segment.script_text == "Welcome to the show!"

    async def test_segment_types_validation(self, session, test_user):
        """Test segment type enum validation."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode, EpisodeSegment

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        episode = Episode(podcast_id=podcast.podcast_id, episode_number=1)
        session.add(episode)
        await session.commit()
        await session.refresh(episode)

        # Test valid segment types
        valid_types = ["intro", "news", "main_transition", "topic", "quick_transition", "outro"]

        for idx, seg_type in enumerate(valid_types):
            segment = EpisodeSegment(
                episode_id=episode.episode_id,
                segment_type=seg_type,
                segment_order=idx + 1,
                script_text=f"Content for {seg_type}"
            )
            session.add(segment)

        await session.commit()  # Should succeed for all valid types

    async def test_segment_cascade_delete_with_episode(self, session, test_user):
        """Test segment is deleted when episode is deleted."""
        from app.models.podcast import Podcast
        from app.models.episode import Episode, EpisodeSegment

        podcast = Podcast(user_id=test_user.user_id, title="Test", description="Test")
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        episode = Episode(podcast_id=podcast.podcast_id, episode_number=1)
        session.add(episode)
        await session.commit()
        await session.refresh(episode)

        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="intro",
            segment_order=1,
            script_text="Test"
        )
        session.add(segment)
        await session.commit()
        await session.refresh(segment)

        segment_id = segment.segment_id

        # Delete episode
        await session.delete(episode)
        await session.commit()

        # Segment should be deleted
        result = await session.get(EpisodeSegment, segment_id)
        assert result is None
