"""
Unit tests for Podcast model.

Tests podcast creation, validation, defaults, and relationships.
"""

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError


@pytest.mark.asyncio
class TestPodcastModel:
    """Test Podcast model functionality."""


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

    async def test_podcast_creation_with_required_fields(self, session, test_user):
        """Test creating podcast with only required fields."""
        from app.models.podcast import Podcast

        podcast = Podcast(
            user_id=test_user.user_id,
            title="Tech Daily",
            description="Daily tech news"
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        assert podcast.podcast_id is not None
        assert podcast.title == "Tech Daily"
        assert podcast.description == "Daily tech news"
        assert podcast.is_active is True  # Default value
        assert podcast.created_date is not None
        assert podcast.language_code == "en"  # Default
        assert podcast.target_duration_minutes == 15  # Default

    async def test_podcast_title_required(self, session, test_user):
        """Test that podcast title is required."""
        from app.models.podcast import Podcast

        podcast = Podcast(user_id=test_user.user_id, description="Test")

        with pytest.raises(IntegrityError):
            session.add(podcast)
            await session.commit()

    async def test_podcast_with_custom_duration(self, session, test_user):
        """Test podcast with custom target duration."""
        from app.models.podcast import Podcast

        podcast = Podcast(
            user_id=test_user.user_id,
            title="Long Form Podcast",
            description="Long episodes",
            target_duration_minutes=60
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        assert podcast.target_duration_minutes == 60

    async def test_podcast_with_caster_arrays(self, session, test_user):
        """Test podcast with eligible casters configured."""
        from app.models.podcast import Podcast

        podcast = Podcast(
            user_id=test_user.user_id,
            title="Multi-Host Show",
            description="Multiple hosts",
            eligible_host_casters=[1, 2, 3],
            eligible_guest_casters=[4, 5, 6]
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        assert podcast.eligible_host_casters == [1, 2, 3]
        assert podcast.eligible_guest_casters == [4, 5, 6]

    async def test_podcast_inactive_status(self, session, test_user):
        """Test setting podcast as inactive."""
        from app.models.podcast import Podcast

        podcast = Podcast(
            user_id=test_user.user_id,
            title="Inactive Show",
            description="Not active",
            is_active=False
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        assert podcast.is_active is False

    async def test_podcast_with_topic_focus(self, session, test_user):
        """Test podcast with specific topic focus."""
        from app.models.podcast import Podcast

        podcast = Podcast(
            user_id=test_user.user_id,
            title="AI Focus",
            description="AI news",
            topic_focus="Artificial Intelligence, Machine Learning, Neural Networks"
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)

        assert "Artificial Intelligence" in podcast.topic_focus
