"""
Unit tests for Episode Ownership Validation.

Tests podcast ownership enforcement for episode operations, including role
hierarchy validation (owner > editor > viewer) and cross-podcast access denial.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User
from app.models.associations import UserPodcast
from app.services.episode_service import EpisodeService


@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Create test user."""
    user = User(
        email="test@example.com",
        hashed_password="hashed_password",
        first_name="Test",
        last_name="User",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def other_user(db_session: AsyncSession) -> User:
    """Create another test user."""
    user = User(
        email="other@example.com",
        hashed_password="hashed_password",
        first_name="Other",
        last_name="User",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def owner_podcast(db_session: AsyncSession, test_user: User) -> Podcast:
    """Create podcast owned by test_user."""
    podcast = Podcast(
        user_id=test_user.user_id,
        title="Owner Podcast",
        description="Podcast owned by test user",
        language_code="en",
        target_duration_minutes=15,
        is_active=True,
    )
    db_session.add(podcast)
    await db_session.flush()

    # Create ownership relationship
    user_podcast = UserPodcast(user_id=test_user.user_id, podcast_id=podcast.podcast_id, role="owner")
    db_session.add(user_podcast)

    await db_session.commit()
    await db_session.refresh(podcast)
    return podcast


@pytest.fixture
async def editor_podcast(db_session: AsyncSession, test_user: User) -> Podcast:
    """Create podcast where test_user is editor."""
    podcast = Podcast(
        user_id=test_user.user_id,
        title="Editor Podcast",
        description="Podcast where test user is editor",
        language_code="en",
        target_duration_minutes=15,
        is_active=True,
    )
    db_session.add(podcast)
    await db_session.flush()

    # Create editor relationship
    user_podcast = UserPodcast(user_id=test_user.user_id, podcast_id=podcast.podcast_id, role="editor")
    db_session.add(user_podcast)

    await db_session.commit()
    await db_session.refresh(podcast)
    return podcast


@pytest.fixture
async def viewer_podcast(db_session: AsyncSession, test_user: User) -> Podcast:
    """Create podcast where test_user is viewer."""
    podcast = Podcast(
        user_id=test_user.user_id,
        title="Viewer Podcast",
        description="Podcast where test user is viewer",
        language_code="en",
        target_duration_minutes=15,
        is_active=True,
    )
    db_session.add(podcast)
    await db_session.flush()

    # Create viewer relationship
    user_podcast = UserPodcast(user_id=test_user.user_id, podcast_id=podcast.podcast_id, role="viewer")
    db_session.add(user_podcast)

    await db_session.commit()
    await db_session.refresh(podcast)
    return podcast


@pytest.fixture
async def episode_service(db_session: AsyncSession) -> EpisodeService:
    """Provide EpisodeService instance."""
    return EpisodeService(db_session)


# Test 1: Owner can list episodes
async def test_owner_can_list_episodes(
    episode_service: EpisodeService,
    test_user: User,
    owner_podcast: Podcast,
    db_session: AsyncSession,
) -> None:
    """Should allow owner to list podcast episodes."""
    # Create episode
    episode = Episode(
        podcast_id=owner_podcast.podcast_id, episode_number=1, title="Test Episode", status="completed"
    )
    db_session.add(episode)
    await db_session.commit()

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
    episode_service: EpisodeService, test_user: User, owner_podcast: Podcast, editor_podcast: Podcast, viewer_podcast: Podcast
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
    episode_service: EpisodeService, owner_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should validate that episode belongs to specified podcast."""
    # Create episode
    episode = Episode(
        podcast_id=owner_podcast.podcast_id, episode_number=1, title="Test Episode", status="completed"
    )
    db_session.add(episode)
    await db_session.commit()
    await db_session.refresh(episode)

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
