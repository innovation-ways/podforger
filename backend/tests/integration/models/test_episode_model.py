"""
Unit tests for Episode and EpisodeSegment models.

Tests episode lifecycle, status transitions, relationships, and constraints.
"""

import pytest
from sqlalchemy.exc import IntegrityError
from decimal import Decimal
from tests.utils.factories import TestDataFactory


@pytest.mark.asyncio
class TestEpisodeModel:
    """Test Episode model functionality."""

    @pytest.fixture
    async def factory(self):
        """Create TestDataFactory instance."""
        return TestDataFactory()

    async def test_episode_creation_with_required_fields(self, session, factory):
        """Test creating episode with required fields."""
        # Create episode with factory (auto-creates podcast + user)
        episode = await factory.create_episode(session, episode_number=1)

        assert episode.episode_id is not None
        assert episode.podcast_id is not None
        assert episode.episode_number == 1
        assert episode.status == "pending"  # Default
        assert episode.created_date is not None

    async def test_episode_status_defaults_to_pending(self, session, factory):
        """Test episode status defaults to pending."""
        episode = await factory.create_episode(session, episode_number=1)

        assert episode.status == "pending"

    async def test_episode_unique_number_per_podcast(self, session, factory):
        """Test episode_number is unique within podcast."""
        from app.models.episode import Episode

        # Create podcast first
        podcast = await factory.create_podcast(session, title="Test Podcast")

        # Create first episode
        episode1 = await factory.create_episode(session, podcast=podcast, episode_number=1)

        # Try to create duplicate episode number
        episode2 = Episode(podcast_id=podcast.podcast_id, episode_number=1)
        session.add(episode2)

        with pytest.raises(IntegrityError):
            await session.commit()

    async def test_episode_cascade_delete_with_podcast(self, session, factory):
        """Test episode is deleted when podcast is deleted."""
        from app.models.episode import Episode

        # Create podcast and episode with factory
        podcast = await factory.create_podcast(session, title="Test Podcast")
        episode = await factory.create_episode(session, podcast=podcast, episode_number=1)

        episode_id = episode.episode_id

        # Delete podcast
        await session.delete(podcast)
        await session.commit()

        # Episode should be deleted
        result = await session.get(Episode, episode_id)
        assert result is None

    async def test_episode_cost_tracking(self, session, factory):
        """Test episode cost tracking fields."""
        episode = await factory.create_episode(
            session,
            episode_number=1,
            total_cost_usd=Decimal("12.5500")
        )

        assert episode.total_cost_usd == Decimal("12.5500")

    async def test_episode_with_audio_metadata(self, session, factory):
        """Test episode with audio file metadata."""
        episode = await factory.create_episode(
            session,
            episode_number=1,
            audio_file_path="/audio/episode_1.mp3",
            audio_duration_seconds=1800,
            audio_file_size_bytes=25000000
        )

        assert episode.audio_file_path == "/audio/episode_1.mp3"
        assert episode.audio_duration_seconds == 1800
        assert episode.audio_file_size_bytes == 25000000

    async def test_episode_status_transitions(self, session, factory):
        """Test episode can transition through various statuses."""
        episode = await factory.create_episode(session, episode_number=1)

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
    async def factory(self):
        """Create TestDataFactory instance."""
        return TestDataFactory()

    async def test_segment_creation(self, session, factory):
        """Test creating episode segment."""
        # Create segment with factory (auto-creates episode + podcast + user)
        segment = await factory.create_segment(
            session,
            segment_type="intro",
            segment_order=1,
            script_text="Welcome to the show!"
        )

        assert segment.segment_id is not None
        assert segment.episode_id is not None
        assert segment.segment_type == "intro"
        assert segment.segment_order == 1
        assert segment.script_text == "Welcome to the show!"

    async def test_segment_types_validation(self, session, factory):
        """Test segment type enum validation."""
        # Create episode first
        episode = await factory.create_episode(session, episode_number=1)

        # Test valid segment types
        valid_types = ["intro", "news", "main_transition", "topic", "quick_transition", "outro"]

        for idx, seg_type in enumerate(valid_types):
            segment = await factory.create_segment(
                session,
                episode=episode,
                segment_type=seg_type,
                segment_order=idx + 1,
                script_text=f"Content for {seg_type}"
            )
            assert segment.segment_type == seg_type

    async def test_segment_cascade_delete_with_episode(self, session, factory):
        """Test segment is deleted when episode is deleted."""
        from app.models.episode import Episode, EpisodeSegment

        # Create episode and segment with factory
        episode = await factory.create_episode(session, episode_number=1)
        segment = await factory.create_segment(
            session,
            episode=episode,
            segment_type="intro",
            segment_order=1,
            script_text="Test"
        )

        segment_id = segment.segment_id

        # Delete episode
        await session.delete(episode)
        await session.commit()

        # Segment should be deleted
        result = await session.get(EpisodeSegment, segment_id)
        assert result is None
