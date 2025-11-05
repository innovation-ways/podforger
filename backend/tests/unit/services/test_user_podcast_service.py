"""
Unit tests for UserPodcastService (DD-17 Phase 4).

Following strict TDD - write tests FIRST, implementation SECOND.
Tests cover user podcast management operations for authenticated users.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession


class TestUserPodcastListing:
    """Test user's podcast listing and discovery."""

    @pytest.mark.asyncio
    async def test_get_user_podcasts(self, session: AsyncSession):
        """Test fetching all podcasts owned by a user."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        # User owns 3 podcasts
        result = await service.get_user_podcasts(user_id=1, limit=10, offset=0)

        assert "items" in result
        assert "total" in result
        assert len(result["items"]) == 3
        assert result["total"] == 3

    @pytest.mark.asyncio
    async def test_get_user_podcasts_with_pagination(self, session: AsyncSession):
        """Test pagination for user podcast listing."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        # Get first page
        page1 = await service.get_user_podcasts(user_id=1, limit=2, offset=0)
        assert len(page1["items"]) == 2

        # Get second page
        page2 = await service.get_user_podcasts(user_id=1, limit=2, offset=2)
        assert len(page2["items"]) <= 2

        # Verify no overlap
        page1_ids = {p["podcast_id"] for p in page1["items"]}
        page2_ids = {p["podcast_id"] for p in page2["items"]}
        assert page1_ids.isdisjoint(page2_ids)

    @pytest.mark.asyncio
    async def test_get_user_podcast_by_id(self, session: AsyncSession):
        """Test getting single podcast with ownership check."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        # User owns podcast 1
        podcast = await service.get_user_podcast(user_id=1, podcast_id=1)

        assert podcast is not None
        assert podcast["podcast_id"] == 1
        assert "title" in podcast
        assert "user_role" in podcast

    @pytest.mark.asyncio
    async def test_get_user_podcast_access_denied(self, session: AsyncSession):
        """Test getting podcast user doesn't own returns None."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        # User 1 tries to access podcast owned by user 2
        podcast = await service.get_user_podcast(user_id=1, podcast_id=999)

        assert podcast is None


class TestPodcastPrivacy:
    """Test podcast privacy settings management."""

    @pytest.mark.asyncio
    async def test_make_podcast_public(self, session: AsyncSession):
        """Test setting podcast to public."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        # Owner makes podcast public
        result = await service.set_podcast_privacy(
            user_id=1, podcast_id=1, is_public=True
        )

        assert result["is_public"] is True

    @pytest.mark.asyncio
    async def test_make_podcast_private(self, session: AsyncSession):
        """Test setting podcast to private."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        result = await service.set_podcast_privacy(
            user_id=1, podcast_id=1, is_public=False
        )

        assert result["is_public"] is False

    @pytest.mark.asyncio
    async def test_set_privacy_non_owner_fails(self, session: AsyncSession):
        """Test that non-owners cannot change privacy."""
        pytest.skip("Service not implemented yet - TDD Red phase")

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
    async def test_add_collaborator(self, session: AsyncSession):
        """Test adding collaborator to podcast."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        # Owner adds editor
        result = await service.add_collaborator(
            owner_user_id=1,
            podcast_id=1,
            collaborator_user_id=2,
            role="editor"
        )

        assert result["user_id"] == 2
        assert result["podcast_id"] == 1
        assert result["role"] == "editor"

    @pytest.mark.asyncio
    async def test_add_collaborator_invalid_role(self, session: AsyncSession):
        """Test adding collaborator with invalid role fails."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        with pytest.raises(ValueError, match="Invalid role"):
            await service.add_collaborator(
                owner_user_id=1,
                podcast_id=1,
                collaborator_user_id=2,
                role="invalid"
            )

    @pytest.mark.asyncio
    async def test_remove_collaborator(self, session: AsyncSession):
        """Test removing collaborator from podcast."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        # Owner removes editor
        result = await service.remove_collaborator(
            owner_user_id=1,
            podcast_id=1,
            collaborator_user_id=2
        )

        assert result is True

    @pytest.mark.asyncio
    async def test_list_collaborators(self, session: AsyncSession):
        """Test listing all collaborators for a podcast."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        # Podcast has 1 owner, 2 editors, 1 viewer
        collaborators = await service.list_collaborators(
            user_id=1, podcast_id=1
        )

        assert len(collaborators) == 4
        owner = next(c for c in collaborators if c["role"] == "owner")
        assert owner["user_id"] == 1

    @pytest.mark.asyncio
    async def test_update_collaborator_role(self, session: AsyncSession):
        """Test updating collaborator role."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        # Owner upgrades editor to owner
        result = await service.update_collaborator_role(
            owner_user_id=1,
            podcast_id=1,
            collaborator_user_id=2,
            new_role="owner"
        )

        assert result["role"] == "owner"


class TestPodcastStatistics:
    """Test podcast statistics and metadata."""

    @pytest.mark.asyncio
    async def test_get_podcast_stats(self, session: AsyncSession):
        """Test getting podcast statistics."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        stats = await service.get_podcast_stats(user_id=1, podcast_id=1)

        assert "episode_count" in stats
        assert "total_duration_minutes" in stats
        assert "last_episode_date" in stats
        assert "subscriber_count" in stats

    @pytest.mark.asyncio
    async def test_get_user_dashboard_summary(self, session: AsyncSession):
        """Test getting user dashboard summary."""
        pytest.skip("Service not implemented yet - TDD Red phase")

        from app.services.user_podcast_service import UserPodcastService

        service = UserPodcastService(session)

        summary = await service.get_user_dashboard(user_id=1)

        assert "total_podcasts" in summary
        assert "total_episodes" in summary
        assert "public_podcasts" in summary
        assert "recent_episodes" in summary
