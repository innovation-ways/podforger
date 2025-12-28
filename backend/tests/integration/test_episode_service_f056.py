"""
Unit tests for EpisodeService F056 methods (Recent Episodes Module).

Following TDD RED-GREEN-REFACTOR:
- RED: Tests written first (they will fail)
- GREEN: Implement minimal code to pass
- REFACTOR: Improve implementation while keeping tests green
"""

import pytest
import pytest_asyncio
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal

from app.models import Episode, Podcast, User, EpisodeStatusMapping
from app.services.episode_service import EpisodeService


@pytest_asyncio.fixture
async def sample_user(session: AsyncSession):
    """Create a sample user for testing."""
    user = User(
        email="testuser@example.com",
        hashed_password="hashedpassword",
        first_name="Test",
        last_name="User",
        is_active=True,
        is_verified=True,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def sample_podcast(session: AsyncSession, sample_user):
    """Create a sample podcast for testing."""
    podcast = Podcast(
        user_id=sample_user.user_id,
        title="Test Podcast",
        description="A test podcast",
        language_code="en",
        target_duration_minutes=15,
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def sample_episodes(session: AsyncSession, sample_podcast):
    """Create sample episodes for testing."""
    episodes = []
    for i in range(10):
        episode = Episode(
            podcast_id=sample_podcast.podcast_id,
            episode_number=i + 1,
            title=f"Episode {i + 1}",
            description=f"Description for episode {i + 1}",
            status="completed" if i < 5 else "pending",
            total_cost_usd=Decimal("2.50"),
            created_date=datetime.now(timezone.utc),
        )
        episodes.append(episode)
        session.add(episode)

    await session.commit()
    for episode in episodes:
        await session.refresh(episode)

    return episodes


@pytest_asyncio.fixture
async def status_mappings(session: AsyncSession):
    """Create episode status mappings for testing."""
    mappings_data = [
        ("pending", "Pending", "Clock", "#6B7280"),
        ("completed", "Completed", "CheckCircle", "#10B981"),
        ("failed", "Failed", "AlertCircle", "#EF4444"),
    ]

    mappings = []
    for db_status, display_status, icon, color in mappings_data:
        mapping = EpisodeStatusMapping(
            db_status=db_status,
            display_status=display_status,
            icon=icon,
            color=color,
        )
        mappings.append(mapping)
        session.add(mapping)

    await session.commit()
    for mapping in mappings:
        await session.refresh(mapping)

    return mappings


# TDD RED PHASE: Write failing tests first


@pytest.mark.asyncio
async def test_get_recent_episodes_returns_user_episodes(
    session: AsyncSession, sample_user, sample_podcast, sample_episodes, status_mappings
):
    """Test that recent episodes returns only user's episodes with podcast info."""
    # Arrange
    service = EpisodeService(session)
    user_id = sample_user.user_id

    # Act
    result = await service.get_recent_episodes(user_id, limit=5)

    # Assert
    assert isinstance(result, dict)
    assert "total" in result
    assert "items" in result
    assert result["total"] > 0
    assert len(result["items"]) <= 5

    # Check first episode has required fields
    if result["items"]:
        episode = result["items"][0]
        assert "episode_id" in episode
        assert "podcast_id" in episode
        assert "podcast_title" in episode
        assert "podcast_cover_url" in episode
        assert "display_status" in episode
        assert "status_icon" in episode
        assert "status_color" in episode


@pytest.mark.asyncio
async def test_get_recent_episodes_respects_limit(
    session: AsyncSession, sample_user, sample_podcast, sample_episodes, status_mappings
):
    """Test that limit parameter correctly limits results."""
    # Arrange
    service = EpisodeService(session)
    user_id = sample_user.user_id

    # Act
    result = await service.get_recent_episodes(user_id, limit=3)

    # Assert
    assert len(result["items"]) <= 3


@pytest.mark.asyncio
async def test_get_recent_episodes_orders_by_created_date_desc(
    session: AsyncSession, sample_user, sample_podcast, sample_episodes, status_mappings
):
    """Test that episodes are ordered by created_date descending (newest first)."""
    # Arrange
    service = EpisodeService(session)
    user_id = sample_user.user_id

    # Act
    result = await service.get_recent_episodes(user_id, limit=10)

    # Assert
    assert len(result["items"]) > 1
    # Check that episodes are in descending order by created_date
    for i in range(len(result["items"]) - 1):
        current_date = datetime.fromisoformat(result["items"][i]["created_date"])
        next_date = datetime.fromisoformat(result["items"][i + 1]["created_date"])
        assert current_date >= next_date


@pytest.mark.asyncio
async def test_get_recent_episodes_returns_empty_when_no_episodes(
    session: AsyncSession, sample_user, sample_podcast, status_mappings
):
    """Test that empty result is returned when user has no episodes."""
    # Arrange - sample_podcast exists but no episodes
    service = EpisodeService(session)
    user_id = sample_user.user_id

    # Act
    result = await service.get_recent_episodes(user_id, limit=5)

    # Assert
    assert result["total"] == 0
    assert result["items"] == []


@pytest.mark.asyncio
async def test_get_recent_episodes_includes_podcast_cover_url(
    session: AsyncSession, sample_user, sample_podcast, sample_episodes, status_mappings
):
    """Test that podcast_cover_url is generated when cover_image exists."""
    # Arrange
    # Add cover image to podcast
    sample_podcast.cover_image = b"fake_image_data"
    session.add(sample_podcast)
    await session.commit()

    service = EpisodeService(session)
    user_id = sample_user.user_id

    # Act
    result = await service.get_recent_episodes(user_id, limit=1)

    # Assert
    assert len(result["items"]) > 0
    episode = result["items"][0]
    assert episode["podcast_cover_url"] is not None
    assert "/api/v1/podcasts/" in episode["podcast_cover_url"]
    assert "/cover" in episode["podcast_cover_url"]


@pytest.mark.asyncio
async def test_get_recent_episodes_maps_status_correctly(
    session: AsyncSession, sample_user, sample_podcast, sample_episodes, status_mappings
):
    """Test that episode status is mapped to display values."""
    # Arrange
    service = EpisodeService(session)
    user_id = sample_user.user_id

    # Act
    result = await service.get_recent_episodes(user_id, limit=10)

    # Assert
    assert len(result["items"]) > 0

    # Find a completed episode
    completed_episode = next((e for e in result["items"] if e["status"] == "completed"), None)
    if completed_episode:
        assert completed_episode["display_status"] == "Completed"
        assert completed_episode["status_icon"] == "CheckCircle"
        assert completed_episode["status_color"] == "#10B981"


@pytest.mark.asyncio
async def test_get_recent_episodes_handles_missing_status_mapping(
    session: AsyncSession, sample_user, sample_podcast, status_mappings
):
    """Test that episodes with unmapped status still work (fallback to db_status)."""
    # Arrange
    # Create episode with status that has no mapping
    episode = Episode(
        podcast_id=sample_podcast.podcast_id,
        episode_number=100,
        title="Unmapped Status Episode",
        status="generating_content",  # No mapping for this in our fixture
        total_cost_usd=Decimal("1.00"),
        created_date=datetime.now(timezone.utc),
    )
    session.add(episode)
    await session.commit()

    service = EpisodeService(session)
    user_id = sample_user.user_id

    # Act
    result = await service.get_recent_episodes(user_id, limit=10)

    # Assert
    unmapped_episode = next(
        (e for e in result["items"] if e["status"] == "generating_content"), None
    )
    assert unmapped_episode is not None
    # Should fallback to db_status when no mapping
    assert unmapped_episode["display_status"] == "generating_content"


@pytest.mark.asyncio
async def test_get_recent_episodes_counts_total_correctly(
    session: AsyncSession, sample_user, sample_podcast, sample_episodes, status_mappings
):
    """Test that total count includes all episodes, not just returned items."""
    # Arrange
    service = EpisodeService(session)
    user_id = sample_user.user_id

    # Act
    result = await service.get_recent_episodes(user_id, limit=3)

    # Assert
    assert result["total"] == 10  # We created 10 episodes
    assert len(result["items"]) == 3  # But only 3 returned


@pytest.mark.asyncio
async def test_get_recent_episodes_only_returns_user_episodes(
    session: AsyncSession, sample_user, sample_podcast, sample_episodes, status_mappings
):
    """Test that user only sees their own episodes, not other users'."""
    # Arrange
    # Create another user with their own podcast and episodes
    other_user = User(
        email="otheruser@example.com",
        hashed_password="hashed",
        first_name="Other",
        last_name="User",
        is_active=True,
        is_verified=True,
    )
    session.add(other_user)
    await session.flush()

    other_podcast = Podcast(
        user_id=other_user.user_id,
        title="Other Podcast",
        language_code="en",
    )
    session.add(other_podcast)
    await session.flush()

    other_episode = Episode(
        podcast_id=other_podcast.podcast_id,
        episode_number=1,
        title="Other Episode",
        status="completed",
        total_cost_usd=Decimal("1.00"),
        created_date=datetime.now(timezone.utc),
    )
    session.add(other_episode)
    await session.commit()

    service = EpisodeService(session)

    # Act
    result = await service.get_recent_episodes(sample_user.user_id, limit=20)

    # Assert
    # Should only see the 10 episodes from sample_podcast, not other_episode
    assert result["total"] == 10
    assert all(e["podcast_id"] == sample_podcast.podcast_id for e in result["items"])
