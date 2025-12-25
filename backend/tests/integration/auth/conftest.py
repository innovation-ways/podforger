"""
Auth integration test fixtures.

Provides fixtures for RBAC and authentication tests.
"""
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.podcast import Podcast
from app.services.rbac_service import RBACService, Role


@pytest_asyncio.fixture
async def user_podcast(session: AsyncSession, regular_user: User, factory) -> Podcast:
    """Create a podcast owned by regular_user."""
    podcast = await factory.create_podcast(
        session,
        user=regular_user,
        title="User's Podcast"
    )
    return podcast


@pytest_asyncio.fixture
async def other_user(session: AsyncSession, factory) -> User:
    """Create another user for ownership tests."""
    return await factory.create_user(
        session,
        email="other_user@example.com",
        first_name="Other",
        last_name="User"
    )


@pytest_asyncio.fixture
async def other_user_podcast(session: AsyncSession, other_user: User, factory) -> Podcast:
    """Create a podcast owned by other_user."""
    podcast = await factory.create_podcast(
        session,
        user=other_user,
        title="Other User's Podcast"
    )
    return podcast


@pytest_asyncio.fixture
async def any_podcast(session: AsyncSession, factory) -> Podcast:
    """Create any podcast for admin to manage."""
    return await factory.create_podcast(
        session,
        title="Any Podcast"
    )


@pytest_asyncio.fixture
async def new_podcast(session: AsyncSession, factory) -> Podcast:
    """Create a new podcast without owner for role assignment tests."""
    return await factory.create_podcast(
        session,
        title="New Podcast"
    )


@pytest_asyncio.fixture
async def editor_user(session: AsyncSession, factory) -> User:
    """Create a user with editor role."""
    return await factory.create_user(
        session,
        email="editor@example.com",
        first_name="Editor",
        last_name="User"
    )


@pytest_asyncio.fixture
async def editor_podcast(
    session: AsyncSession,
    editor_user: User,
    factory
) -> Podcast:
    """Create a podcast where editor_user has editor role."""
    podcast = await factory.create_podcast(
        session,
        title="Editor's Podcast"
    )

    # Assign editor role to editor_user
    rbac = RBACService(session)
    await rbac.assign_podcast_role(editor_user.user_id, podcast.podcast_id, Role.PODCAST_EDITOR)

    return podcast


@pytest_asyncio.fixture
async def viewer_user(session: AsyncSession, factory) -> User:
    """Create a user with viewer role."""
    return await factory.create_user(
        session,
        email="viewer@example.com",
        first_name="Viewer",
        last_name="User"
    )


@pytest_asyncio.fixture
async def view_only_podcast(
    session: AsyncSession,
    viewer_user: User,
    factory
) -> Podcast:
    """Create a podcast where viewer_user has viewer role."""
    podcast = await factory.create_podcast(
        session,
        title="View Only Podcast"
    )

    # Assign viewer role to viewer_user
    rbac = RBACService(session)
    await rbac.assign_podcast_role(viewer_user.user_id, podcast.podcast_id, Role.PODCAST_VIEWER)

    return podcast
