"""Complete RBAC tests using proper fixture system.

These tests use the session fixture which automatically:
- Sets up database schema via setup_database_schema fixture
- Provides transaction isolation with automatic rollback
- Uses Testcontainers for proper database isolation
"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.rbac_service import RBACService, Role
from tests.utils.factories import TestDataFactory


@pytest.mark.asyncio
class TestRBACPermissions:
    """Test role-based permission checks."""

    async def test_system_admin_has_all_permissions(self, session: AsyncSession):
        """System admin should have access to everything."""
        factory = TestDataFactory()
        admin_user = await factory.create_user(session, is_superuser=True)

        rbac = RBACService(session)
        has_admin = await rbac.has_role(admin_user.user_id, Role.SYSTEM_ADMIN)

        assert has_admin is True

    async def test_regular_user_not_admin(self, session: AsyncSession):
        """Regular user should not have admin role."""
        factory = TestDataFactory()
        regular_user = await factory.create_user(session, is_superuser=False)

        rbac = RBACService(session)
        has_admin = await rbac.has_role(regular_user.user_id, Role.SYSTEM_ADMIN)

        assert has_admin is False

    async def test_can_manage_own_podcast(self, session: AsyncSession):
        """User should be able to manage their own podcast."""
        factory = TestDataFactory()
        regular_user = await factory.create_user(session)
        user_podcast = await factory.create_podcast(session, user=regular_user)

        rbac = RBACService(session)
        can_manage = await rbac.can_manage_podcast(regular_user.user_id, user_podcast.podcast_id)

        assert can_manage is True

    async def test_cannot_manage_other_user_podcast(self, session: AsyncSession):
        """User should not be able to manage another user's podcast."""
        factory = TestDataFactory()
        regular_user = await factory.create_user(session, email="user1@example.com")
        other_user = await factory.create_user(session, email="user2@example.com")
        other_user_podcast = await factory.create_podcast(session, user=other_user)

        rbac = RBACService(session)
        can_manage = await rbac.can_manage_podcast(regular_user.user_id, other_user_podcast.podcast_id)

        assert can_manage is False

    async def test_admin_can_manage_any_podcast(self, session: AsyncSession):
        """Admin should be able to manage any podcast."""
        factory = TestDataFactory()
        admin_user = await factory.create_user(session, is_superuser=True)
        any_user = await factory.create_user(session, email="anyuser@example.com")
        any_podcast = await factory.create_podcast(session, user=any_user)

        rbac = RBACService(session)
        can_manage = await rbac.can_manage_podcast(admin_user.user_id, any_podcast.podcast_id)

        assert can_manage is True

    async def test_podcast_owner_role_assignment(self, session: AsyncSession):
        """Should assign owner role when user creates podcast."""
        factory = TestDataFactory()
        regular_user = await factory.create_user(session)
        new_podcast = await factory.create_podcast(session, user=regular_user)

        rbac = RBACService(session)
        await rbac.assign_podcast_role(regular_user.user_id, new_podcast.podcast_id, Role.PODCAST_OWNER)
        can_manage = await rbac.can_manage_podcast(regular_user.user_id, new_podcast.podcast_id)

        assert can_manage is True

    @pytest.mark.skip(reason="PODCAST_EDITOR role not yet implemented (Phase 1 placeholder)")
    async def test_podcast_editor_can_edit(self, session: AsyncSession):
        """Podcast editor should have edit permissions."""
        factory = TestDataFactory()
        editor_user = await factory.create_user(session, email="editor@example.com")
        owner_user = await factory.create_user(session, email="owner@example.com")
        editor_podcast = await factory.create_podcast(session, user=owner_user)

        rbac = RBACService(session)
        # This is a placeholder in Phase 1 - will be implemented later
        await rbac.assign_podcast_role(editor_user.user_id, editor_podcast.podcast_id, Role.PODCAST_EDITOR)
        can_manage = await rbac.can_manage_podcast(editor_user.user_id, editor_podcast.podcast_id)

        # This will pass when role system is fully implemented
        assert can_manage is True

    @pytest.mark.skip(reason="PODCAST_VIEWER role not yet implemented (Phase 1 placeholder)")
    async def test_podcast_viewer_cannot_edit(self, session: AsyncSession):
        """Podcast viewer should not have edit permissions."""
        factory = TestDataFactory()
        viewer_user = await factory.create_user(session, email="viewer@example.com")
        owner_user = await factory.create_user(session, email="owner@example.com")
        view_only_podcast = await factory.create_podcast(session, user=owner_user)

        rbac = RBACService(session)
        # This is a placeholder in Phase 1 - will be implemented later
        await rbac.assign_podcast_role(viewer_user.user_id, view_only_podcast.podcast_id, Role.VIEWER)
        can_manage = await rbac.can_manage_podcast(viewer_user.user_id, view_only_podcast.podcast_id)

        # This will pass when role system is fully implemented
        assert can_manage is False
