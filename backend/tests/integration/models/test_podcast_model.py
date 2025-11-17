"""
Unit tests for Podcast model.

Tests podcast creation, validation, defaults, and relationships.
"""

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from tests.utils.factories import TestDataFactory


@pytest.mark.asyncio
class TestPodcastModel:
    """Test Podcast model functionality."""

    @pytest.fixture
    async def factory(self):
        """Create TestDataFactory instance."""
        return TestDataFactory()

    async def test_podcast_creation_with_required_fields(self, session, factory):
        """Test creating podcast with only required fields."""
        # Create podcast with factory (auto-creates user)
        podcast = await factory.create_podcast(
            session,
            title="Tech Daily",
            description="Daily tech news"
        )

        assert podcast.podcast_id is not None
        assert podcast.title == "Tech Daily"
        assert podcast.description == "Daily tech news"
        assert podcast.is_active is True  # Default value
        assert podcast.created_date is not None
        assert podcast.language_code == "en"  # Default
        assert podcast.target_duration_minutes == 15  # Default

    async def test_podcast_title_required(self, session, factory):
        """Test that podcast title is required."""
        from app.models.podcast import Podcast

        # Create user first
        user = await TestDataFactory.create_user(session, email="titletest@example.com")

        # Try to create podcast without title (should fail)
        podcast = Podcast(user_id=user.id, description="Test")

        with pytest.raises(IntegrityError):
            session.add(podcast)
            await session.commit()

    async def test_podcast_with_custom_duration(self, session, factory):
        """Test podcast with custom target duration."""
        podcast = await factory.create_podcast(
            session,
            title="Long Form Podcast",
            description="Long episodes",
            target_duration_minutes=60
        )

        assert podcast.target_duration_minutes == 60

    async def test_podcast_with_caster_arrays(self, session, factory):
        """Test podcast with eligible casters configured."""
        podcast = await factory.create_podcast(
            session,
            title="Multi-Host Show",
            description="Multiple hosts",
            eligible_host_casters=[1, 2, 3],
            eligible_guest_casters=[4, 5, 6]
        )

        assert podcast.eligible_host_casters == [1, 2, 3]
        assert podcast.eligible_guest_casters == [4, 5, 6]

    async def test_podcast_inactive_status(self, session, factory):
        """Test setting podcast as inactive."""
        podcast = await factory.create_podcast(
            session,
            title="Inactive Show",
            description="Not active",
            is_active=False
        )

        assert podcast.is_active is False

    async def test_podcast_with_topic_focus(self, session, factory):
        """Test podcast with specific topic focus."""
        podcast = await factory.create_podcast(
            session,
            title="AI Focus",
            description="AI news",
            topic_focus="Artificial Intelligence, Machine Learning, Neural Networks"
        )

        assert "Artificial Intelligence" in podcast.topic_focus
