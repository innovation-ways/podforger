"""Complete RBAC tests with direct database connection.

These tests bypass the complex fixture system to avoid hanging issues.
"""
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
import os

from app.services.rbac_service import RBACService, Role
from tests.utils.factories import TestDataFactory


TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"
)


@pytest.mark.asyncio
class TestRBACPermissions:
    """Test role-based permission checks."""

    async def test_system_admin_has_all_permissions(self):
        """System admin should have access to everything."""
        engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
        async_session_maker = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )

        async with async_session_maker() as session:
            factory = TestDataFactory()
            admin_user = await factory.create_user(session, is_superuser=True)

            rbac = RBACService(session)
            has_admin = await rbac.has_role(admin_user.user_id, Role.SYSTEM_ADMIN)

            assert has_admin is True

        await engine.dispose()

    async def test_regular_user_not_admin(self):
        """Regular user should not have admin role."""
        engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
        async_session_maker = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )

        async with async_session_maker() as session:
            factory = TestDataFactory()
            regular_user = await factory.create_user(session, is_superuser=False)

            rbac = RBACService(session)
            has_admin = await rbac.has_role(regular_user.user_id, Role.SYSTEM_ADMIN)

            assert has_admin is False

        await engine.dispose()

    async def test_can_manage_own_podcast(self):
        """User should be able to manage their own podcast."""
        engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
        async_session_maker = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )

        async with async_session_maker() as session:
            factory = TestDataFactory()
            regular_user = await factory.create_user(session)
            user_podcast = await factory.create_podcast(session, user=regular_user)

            rbac = RBACService(session)
            can_manage = await rbac.can_manage_podcast(regular_user.user_id, user_podcast.podcast_id)

            assert can_manage is True

        await engine.dispose()

    async def test_cannot_manage_other_user_podcast(self):
        """User should not be able to manage another user's podcast."""
        engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
        async_session_maker = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )

        async with async_session_maker() as session:
            factory = TestDataFactory()
            regular_user = await factory.create_user(session, email="user1@example.com")
            other_user = await factory.create_user(session, email="user2@example.com")
            other_user_podcast = await factory.create_podcast(session, user=other_user)

            rbac = RBACService(session)
            can_manage = await rbac.can_manage_podcast(regular_user.user_id, other_user_podcast.podcast_id)

            assert can_manage is False

        await engine.dispose()

    async def test_admin_can_manage_any_podcast(self):
        """Admin should be able to manage any podcast."""
        engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
        async_session_maker = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )

        async with async_session_maker() as session:
            factory = TestDataFactory()
            admin_user = await factory.create_user(session, is_superuser=True)
            any_user = await factory.create_user(session, email="anyuser@example.com")
            any_podcast = await factory.create_podcast(session, user=any_user)

            rbac = RBACService(session)
            can_manage = await rbac.can_manage_podcast(admin_user.user_id, any_podcast.podcast_id)

            assert can_manage is True

        await engine.dispose()

    async def test_podcast_owner_role_assignment(self):
        """Should assign owner role when user creates podcast."""
        engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
        async_session_maker = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )

        async with async_session_maker() as session:
            factory = TestDataFactory()
            regular_user = await factory.create_user(session)
            new_podcast = await factory.create_podcast(session, user=regular_user)

            rbac = RBACService(session)
            await rbac.assign_podcast_role(regular_user.user_id, new_podcast.podcast_id, Role.PODCAST_OWNER)
            can_manage = await rbac.can_manage_podcast(regular_user.user_id, new_podcast.podcast_id)

            assert can_manage is True

        await engine.dispose()

    @pytest.mark.skip(reason="PODCAST_EDITOR role not yet implemented (Phase 1 placeholder)")
    async def test_podcast_editor_can_edit(self):
        """Podcast editor should have edit permissions."""
        engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
        async_session_maker = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )

        async with async_session_maker() as session:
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

        await engine.dispose()

    @pytest.mark.skip(reason="PODCAST_VIEWER role not yet implemented (Phase 1 placeholder)")
    async def test_podcast_viewer_cannot_edit(self):
        """Podcast viewer should not have edit permissions."""
        engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
        async_session_maker = sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )

        async with async_session_maker() as session:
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

        await engine.dispose()
