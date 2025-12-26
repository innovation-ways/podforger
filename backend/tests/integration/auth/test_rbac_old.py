"""Unit tests for RBAC (Role-Based Access Control).

TDD: Write tests FIRST - these will fail until implementation.
"""
import pytest
from app.services.rbac_service import RBACService, Role


@pytest.mark.asyncio
class TestRBACPermissions:
    """Test role-based permission checks."""

    async def test_system_admin_has_all_permissions(self, db_session, admin_user):
        """System admin should have access to everything."""
        rbac = RBACService(db_session)

        has_admin = await rbac.has_role(admin_user.user_id, Role.SYSTEM_ADMIN)

        assert has_admin is True

    async def test_regular_user_not_admin(self, db_session, regular_user):
        """Regular user should not have admin role."""
        rbac = RBACService(db_session)

        has_admin = await rbac.has_role(regular_user.user_id, Role.SYSTEM_ADMIN)

        assert has_admin is False

    async def test_can_manage_own_podcast(self, db_session, regular_user, user_podcast):
        """User should be able to manage their own podcast."""
        rbac = RBACService(db_session)

        can_manage = await rbac.can_manage_podcast(regular_user.user_id, user_podcast.podcast_id)

        assert can_manage is True

    async def test_cannot_manage_other_user_podcast(self, db_session, regular_user, other_user_podcast):
        """User should not be able to manage another user's podcast."""
        rbac = RBACService(db_session)

        can_manage = await rbac.can_manage_podcast(regular_user.user_id, other_user_podcast.podcast_id)

        assert can_manage is False

    async def test_admin_can_manage_any_podcast(self, db_session, admin_user, any_podcast):
        """Admin should be able to manage any podcast."""
        rbac = RBACService(db_session)

        can_manage = await rbac.can_manage_podcast(admin_user.user_id, any_podcast.podcast_id)

        assert can_manage is True

    async def test_podcast_owner_role_assignment(self, db_session, regular_user, new_podcast):
        """Should assign owner role when user creates podcast."""
        rbac = RBACService(db_session)

        await rbac.assign_podcast_role(regular_user.user_id, new_podcast.podcast_id, Role.PODCAST_OWNER)
        can_manage = await rbac.can_manage_podcast(regular_user.user_id, new_podcast.podcast_id)

        assert can_manage is True

    @pytest.mark.skip(reason="Podcast-level roles not implemented - requires podcast_users junction table (Phase 2+)")
    async def test_podcast_editor_can_edit(self, db_session, editor_user, editor_podcast):
        """Podcast editor should have edit permissions."""
        rbac = RBACService(db_session)

        can_manage = await rbac.can_manage_podcast(editor_user.user_id, editor_podcast.podcast_id)

        assert can_manage is True

    @pytest.mark.skip(reason="Podcast-level roles not implemented - requires podcast_users junction table (Phase 2+)")
    async def test_podcast_viewer_cannot_edit(self, db_session, viewer_user, view_only_podcast):
        """Podcast viewer should not have edit permissions."""
        rbac = RBACService(db_session)

        can_manage = await rbac.can_manage_podcast(viewer_user.user_id, view_only_podcast.podcast_id)

        assert can_manage is False
