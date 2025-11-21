"""
Unit tests for UserPodcastService (DD-17 Phase 4).

Following strict TDD - write tests FIRST, implementation SECOND.
Tests cover user podcast management operations for authenticated users.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from tests.utils.factories import TestDataFactory


class TestUserPodcastListing:
    """Test user's podcast listing and discovery."""

    @pytest.mark.asyncio
    async def test_get_user_podcasts(self, session: AsyncSession, test_user):
        """Test fetching all podcasts owned by a user."""
        from app.services.user_podcast_service import UserPodcastService
        from app.models.podcast import Podcast

        # Create 3 podcasts for the user using TestDataFactory
        factory = TestDataFactory()
        for i in range(3):
            await factory.create_podcast(
                session,
                user=test_user,
                title=f"Test Podcast {i+1}",
                description=f"Description {i+1}",
                is_active=True
            )

        service = UserPodcastService(session)

        # User owns 3 podcasts
        result = await service.get_user_podcasts(user_id=test_user.user_id, limit=10, offset=0)

        assert "items" in result
        assert "total" in result
        assert len(result["items"]) == 3
        assert result["total"] == 3

    @pytest.mark.asyncio
    async def test_get_user_podcasts_with_pagination(self, session: AsyncSession, test_user):
        """Test pagination for user podcast listing."""
        from app.services.user_podcast_service import UserPodcastService

        # Create 5 podcasts for pagination testing
        factory = TestDataFactory()
        for i in range(5):
            await factory.create_podcast(
                session,
                user=test_user,
                title=f"Pagination Podcast {i+1}",
                description=f"Podcast {i+1} for pagination",
                is_active=True
            )

        service = UserPodcastService(session)

        # Get first page
        page1 = await service.get_user_podcasts(user_id=test_user.user_id, limit=2, offset=0)
        assert len(page1["items"]) == 2

        # Get second page
        page2 = await service.get_user_podcasts(user_id=test_user.user_id, limit=2, offset=2)
        assert len(page2["items"]) <= 2

        # Verify no overlap
        page1_ids = {p["podcast_id"] for p in page1["items"]}
        page2_ids = {p["podcast_id"] for p in page2["items"]}
        assert page1_ids.isdisjoint(page2_ids)

    @pytest.mark.asyncio
    async def test_get_user_podcast_by_id(self, session: AsyncSession, test_user):
        """Test getting single podcast with ownership check."""
        from app.services.user_podcast_service import UserPodcastService

        # Create a podcast for the test user
        factory = TestDataFactory()
        created_podcast = await factory.create_podcast(
            session,
            user=test_user,
            title="Test Podcast",
            description="Test podcast description",
            is_active=True
        )

        service = UserPodcastService(session)

        # User owns the podcast
        podcast = await service.get_user_podcast(
            user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id
        )

        assert podcast is not None
        assert podcast["podcast_id"] == created_podcast.podcast_id
        assert "title" in podcast
        assert "user_role" in podcast
        assert podcast["user_role"] == "owner"

    @pytest.mark.asyncio
    async def test_get_user_podcast_access_denied(self, session: AsyncSession, test_user):
        """Test getting podcast user doesn't own returns None."""
        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        # User 1 tries to access podcast owned by user 2
        podcast = await service.get_user_podcast(user_id=test_user.user_id, podcast_id=999)

        assert podcast is None


class TestPodcastPrivacy:
    """Test podcast privacy settings management."""

    @pytest.mark.asyncio
    async def test_make_podcast_public(self, session: AsyncSession, test_user):
        """Test setting podcast to public."""
        from app.services.user_podcast_service import UserPodcastService

        # Create a podcast for the test user
        factory = TestDataFactory()
        created_podcast = await factory.create_podcast(
            session,
            user=test_user,
            title="Privacy Test Podcast",
            is_active=True,
            is_public=False  # Start as private
        )

        service = UserPodcastService(session)

        # Owner makes podcast public
        result = await service.set_podcast_privacy(
            user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id,
            is_public=True
        )

        assert result["is_public"] is True

    @pytest.mark.asyncio
    async def test_make_podcast_private(self, session: AsyncSession, test_user):
        """Test setting podcast to private."""
        from app.services.user_podcast_service import UserPodcastService

        # Create a podcast for the test user
        factory = TestDataFactory()
        created_podcast = await factory.create_podcast(
            session,
            user=test_user,
            title="Public Podcast",
            is_active=True,
            is_public=True  # Start as public
        )

        service = UserPodcastService(session)

        result = await service.set_podcast_privacy(
            user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id,
            is_public=False
        )

        assert result["is_public"] is False

    @pytest.mark.asyncio
    async def test_set_privacy_non_owner_fails(self, session: AsyncSession, test_user):
        """Test that non-owners cannot change privacy."""
        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        # User 2 tries to change privacy of podcast owned by user 1
        with pytest.raises(ValueError, match="owner permission required"):
            await service.set_podcast_privacy(
                user_id=2, podcast_id=1, is_public=True
            )


class TestCollaboratorManagement:
    """Test podcast collaborator operations."""

    @pytest.mark.asyncio
    async def test_add_collaborator(self, session: AsyncSession, test_user):
        """Test adding collaborator to podcast."""
        from app.services.user_podcast_service import UserPodcastService

        # Create a podcast owned by test_user
        factory = TestDataFactory()
        created_podcast = await factory.create_podcast(
            session,
            user=test_user,
            title="Collaboration Test Podcast",
            is_active=True
        )

        # Create another user to add as collaborator
        collaborator = await factory.create_user(
            session,
            email="collaborator@example.com"
        )

        service = UserPodcastService(session)

        # Owner adds editor
        result = await service.add_collaborator(
            owner_user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id,
            collaborator_user_id=collaborator.user_id,
            role="editor"
        )

        assert result["user_id"] == collaborator.user_id
        assert result["podcast_id"] == created_podcast.podcast_id
        assert result["role"] == "editor"

    @pytest.mark.asyncio
    async def test_add_collaborator_invalid_role(self, session: AsyncSession, test_user):
        """Test adding collaborator with invalid role fails."""
        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        with pytest.raises(ValueError, match="Invalid role"):
            await service.add_collaborator(
                owner_user_id=test_user.user_id,
                podcast_id=1,
                collaborator_user_id=2,
                role="invalid"
            )

    @pytest.mark.asyncio
    async def test_remove_collaborator(self, session: AsyncSession, test_user):
        """Test removing collaborator from podcast."""
        from app.services.user_podcast_service import UserPodcastService

        # Create a podcast owned by test_user
        factory = TestDataFactory()
        created_podcast = await factory.create_podcast(
            session,
            user=test_user,
            title="Remove Collaborator Test",
            is_active=True
        )

        # Create another user as collaborator
        collaborator = await factory.create_user(
            session,
            email="to_remove@example.com"
        )

        service = UserPodcastService(session)

        # First add the collaborator
        await service.add_collaborator(
            owner_user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id,
            collaborator_user_id=collaborator.user_id,
            role="editor"
        )

        # Owner removes editor
        result = await service.remove_collaborator(
            owner_user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id,
            collaborator_user_id=collaborator.user_id
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_list_collaborators(self, session: AsyncSession, test_user):
        """Test listing all collaborators for a podcast."""
        from app.services.user_podcast_service import UserPodcastService

        # Create a podcast owned by test_user
        factory = TestDataFactory()
        created_podcast = await factory.create_podcast(
            session,
            user=test_user,
            title="List Collaborators Test",
            is_active=True
        )

        # Create additional users as collaborators
        editor1 = await factory.create_user(session, email="editor1@example.com")
        editor2 = await factory.create_user(session, email="editor2@example.com")
        viewer = await factory.create_user(session, email="viewer@example.com")

        service = UserPodcastService(session)

        # Add collaborators: 2 editors, 1 viewer (plus test_user as owner = 4 total)
        await service.add_collaborator(
            owner_user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id,
            collaborator_user_id=editor1.user_id,
            role="editor"
        )
        await service.add_collaborator(
            owner_user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id,
            collaborator_user_id=editor2.user_id,
            role="editor"
        )
        await service.add_collaborator(
            owner_user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id,
            collaborator_user_id=viewer.user_id,
            role="viewer"
        )

        # Podcast has 1 owner, 2 editors, 1 viewer
        collaborators = await service.list_collaborators(
            user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id
        )

        assert len(collaborators) == 4
        owner = next(c for c in collaborators if c["role"] == "owner")
        assert owner["user_id"] == test_user.user_id

    @pytest.mark.asyncio
    async def test_update_collaborator_role(self, session: AsyncSession, test_user):
        """Test updating collaborator role."""
        from app.services.user_podcast_service import UserPodcastService

        # Create a podcast owned by test_user
        factory = TestDataFactory()
        created_podcast = await factory.create_podcast(
            session,
            user=test_user,
            title="Update Role Test",
            is_active=True
        )

        # Create another user as collaborator
        collaborator = await factory.create_user(
            session,
            email="role_update@example.com"
        )

        service = UserPodcastService(session)

        # First add the collaborator as editor
        await service.add_collaborator(
            owner_user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id,
            collaborator_user_id=collaborator.user_id,
            role="editor"
        )

        # Owner upgrades editor to owner
        result = await service.update_collaborator_role(
            owner_user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id,
            collaborator_user_id=collaborator.user_id,
            new_role="owner"
        )

        assert result["role"] == "owner"


class TestPodcastStatistics:
    """Test podcast statistics and metadata."""

    @pytest.mark.asyncio
    async def test_get_podcast_stats(self, session: AsyncSession, test_user):
        """Test getting podcast statistics."""
        from app.services.user_podcast_service import UserPodcastService

        # Create a podcast owned by test_user
        factory = TestDataFactory()
        created_podcast = await factory.create_podcast(
            session,
            user=test_user,
            title="Stats Test Podcast",
            is_active=True
        )

        service = UserPodcastService(session)

        stats = await service.get_podcast_stats(
            user_id=test_user.user_id,
            podcast_id=created_podcast.podcast_id
        )

        assert "episode_count" in stats
        assert "total_duration_minutes" in stats
        assert "last_episode_date" in stats
        assert "subscriber_count" in stats

    @pytest.mark.asyncio
    async def test_get_user_dashboard_summary(self, session: AsyncSession, test_user):
        """Test getting user dashboard summary."""
        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        summary = await service.get_user_dashboard(user_id=test_user.user_id)

        assert "total_podcasts" in summary
        assert "total_episodes" in summary
        assert "public_podcasts" in summary
        assert "recent_episodes" in summary
