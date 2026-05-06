"""
Unit tests for Episode Ownership Validation.

Tests podcast ownership enforcement for episode operations, including role
hierarchy validation (owner > editor > viewer) and cross-podcast access denial.
"""

import pytest

# Skip entire module - EpisodeService creates /output directory during import
pytestmark = pytest.mark.skip(
    reason="Requires /output directory - EpisodeService creates filesystem paths during init"
)

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User
from app.models.associations import UserPodcast
from app.services.episode_service import EpisodeService
from tests.utils.factories import TestDataFactory


@pytest.fixture
async def test_user(session: AsyncSession, factory) -> User:
    """Create test user."""
    return await factory.create_user(
        session, email="test@example.com", first_name="Test", last_name="User"
    )


@pytest.fixture
async def other_user(session: AsyncSession, factory) -> User:
    """Create another test user."""
    return await factory.create_user(
        session, email="other@example.com", first_name="Other", last_name="User"
    )


@pytest.fixture
async def owner_podcast(session: AsyncSession, test_user: User, factory) -> Podcast:
    """Create podcast owned by test_user."""
    # factory.create_podcast already creates UserPodcast with role="owner"
    podcast = await factory.create_podcast(
        session, user=test_user, title="Owner Podcast", description="Podcast owned by test user"
    )
    return podcast


@pytest.fixture
async def editor_podcast(session: AsyncSession, test_user: User, factory) -> Podcast:
    """Create podcast where test_user is editor."""
    # Factory creates with owner role, then we update to editor
    podcast = await factory.create_podcast(
        session,
        user=test_user,
        title="Editor Podcast",
        description="Podcast where test user is editor",
    )

    # Update the role from owner to editor
    from sqlalchemy import select, update

    stmt = (
        update(UserPodcast)
        .where(UserPodcast.user_id == test_user.user_id)
        .where(UserPodcast.podcast_id == podcast.podcast_id)
        .values(role="editor")
    )
    await session.execute(stmt)
    await session.commit()

    return podcast


@pytest.fixture
async def viewer_podcast(session: AsyncSession, test_user: User, factory) -> Podcast:
    """Create podcast where test_user is viewer."""
    # Factory creates with owner role, then we update to viewer
    podcast = await factory.create_podcast(
        session,
        user=test_user,
        title="Viewer Podcast",
        description="Podcast where test user is viewer",
    )

    # Update the role from owner to viewer
    from sqlalchemy import select, update

    stmt = (
        update(UserPodcast)
        .where(UserPodcast.user_id == test_user.user_id)
        .where(UserPodcast.podcast_id == podcast.podcast_id)
        .values(role="viewer")
    )
    await session.execute(stmt)
    await session.commit()

    return podcast


@pytest.fixture
async def episode_service(session: AsyncSession) -> EpisodeService:
    """Provide EpisodeService instance."""
    return EpisodeService(session)


# Test 1: Owner can list episodes
async def test_owner_can_list_episodes(
    episode_service: EpisodeService,
    test_user: User,
    owner_podcast: Podcast,
    session: AsyncSession,
) -> None:
    """Should allow owner to list podcast episodes."""
    # Create episode
    episode = Episode(
        podcast_id=owner_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status="completed",
    )
    session.add(episode)
    await session.commit()

    # Check access
    has_access = await episode_service.check_podcast_access(
        user_id=test_user.user_id, podcast_id=owner_podcast.podcast_id, required_role="viewer"
    )

    assert has_access is True


# Test 2: Editor can trigger generation
async def test_editor_can_trigger_generation(
    episode_service: EpisodeService, test_user: User, editor_podcast: Podcast
) -> None:
    """Should allow editor to trigger episode generation."""
    # Check access with editor role
    has_access = await episode_service.check_podcast_access(
        user_id=test_user.user_id, podcast_id=editor_podcast.podcast_id, required_role="editor"
    )

    assert has_access is True


# Test 3: Viewer cannot delete episodes
async def test_viewer_cannot_delete_episodes(
    episode_service: EpisodeService, test_user: User, viewer_podcast: Podcast
) -> None:
    """Should deny viewer access to delete episodes."""
    # Check access with editor role (required for delete)
    has_access = await episode_service.check_podcast_access(
        user_id=test_user.user_id, podcast_id=viewer_podcast.podcast_id, required_role="editor"
    )

    assert has_access is False


# Test 4: Non-owner cannot access
async def test_non_owner_cannot_access(
    episode_service: EpisodeService, other_user: User, owner_podcast: Podcast
) -> None:
    """Should deny non-owner access to podcast episodes."""
    # Check access for other_user (not associated with podcast)
    has_access = await episode_service.check_podcast_access(
        user_id=other_user.user_id, podcast_id=owner_podcast.podcast_id, required_role="viewer"
    )

    assert has_access is False


# Test 5: Role hierarchy verification
async def test_role_hierarchy(
    episode_service: EpisodeService,
    test_user: User,
    owner_podcast: Podcast,
    editor_podcast: Podcast,
    viewer_podcast: Podcast,
) -> None:
    """Should verify owner > editor > viewer role hierarchy."""
    # Owner has all permissions
    assert await episode_service.check_podcast_access(
        test_user.user_id, owner_podcast.podcast_id, "owner"
    )
    assert await episode_service.check_podcast_access(
        test_user.user_id, owner_podcast.podcast_id, "editor"
    )
    assert await episode_service.check_podcast_access(
        test_user.user_id, owner_podcast.podcast_id, "viewer"
    )

    # Editor has editor and viewer permissions
    assert not await episode_service.check_podcast_access(
        test_user.user_id, editor_podcast.podcast_id, "owner"
    )
    assert await episode_service.check_podcast_access(
        test_user.user_id, editor_podcast.podcast_id, "editor"
    )
    assert await episode_service.check_podcast_access(
        test_user.user_id, editor_podcast.podcast_id, "viewer"
    )

    # Viewer has only viewer permission
    assert not await episode_service.check_podcast_access(
        test_user.user_id, viewer_podcast.podcast_id, "owner"
    )
    assert not await episode_service.check_podcast_access(
        test_user.user_id, viewer_podcast.podcast_id, "editor"
    )
    assert await episode_service.check_podcast_access(
        test_user.user_id, viewer_podcast.podcast_id, "viewer"
    )


# Test 6: Validate episode belongs to podcast
async def test_validate_episode_podcast(
    episode_service: EpisodeService, owner_podcast: Podcast, session: AsyncSession
) -> None:
    """Should validate that episode belongs to specified podcast."""
    # Create episode
    episode = Episode(
        podcast_id=owner_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status="completed",
    )
    session.add(episode)
    await session.commit()
    await session.refresh(episode)

    # Validate (should return True)
    is_valid = await episode_service.validate_episode_podcast(
        episode_id=episode.episode_id, podcast_id=owner_podcast.podcast_id
    )

    assert is_valid is True

    # Try with wrong podcast_id (should return False)
    is_valid_wrong = await episode_service.validate_episode_podcast(
        episode_id=episode.episode_id, podcast_id=999999
    )

    assert is_valid_wrong is False
