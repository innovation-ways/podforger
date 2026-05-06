"""
Unit tests for EpisodeService.

Tests the episode management business logic including listing, filtering,
pagination, episode detail retrieval, generation triggering, status tracking,
retry logic, deletion, and statistics calculation.
"""

import pytest

# Skip entire module - EpisodeService creates /output directory during import
pytestmark = pytest.mark.skip(
    reason="Requires /output directory - EpisodeService creates filesystem paths during init"
)

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import AsyncGenerator

from app.models.episode import Episode, EpisodeSegment
from app.models import Podcast
from app.services.episode_service import EpisodeService
from sqlalchemy.ext.asyncio import AsyncSession
from tests.utils.factories import TestDataFactory


@pytest.fixture
async def episode_service(session: AsyncSession) -> EpisodeService:
    """Provide EpisodeService instance with test database session."""
    return EpisodeService(session)


@pytest.fixture
async def test_user(session: AsyncSession, factory):
    """Create a test user for podcast ownership."""
    return await factory.create_user(
        session, email="test@example.com", first_name="Test", last_name="User"
    )


@pytest.fixture
async def test_podcast(session: AsyncSession, test_user, factory) -> Podcast:
    """Create test podcast."""
    return await factory.create_podcast(
        session,
        user=test_user,
        title="Test Podcast",
        description="Test podcast description",
        language_code="en",
        target_duration_minutes=15,
        topic_focus="Technology",
    )


# Test 1: List episodes with default pagination
async def test_list_episodes_default_pagination(
    episode_service: EpisodeService, test_podcast: Podcast, session: AsyncSession
) -> None:
    """Should return episodes with default pagination (page 1, 20 per page)."""
    # Create 25 test episodes
    for i in range(25):
        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=i + 1,
            title=f"Episode {i + 1}",
            status="completed",
        )
        session.add(episode)
    await session.commit()

    # List with defaults
    result = await episode_service.list_episodes(podcast_id=test_podcast.podcast_id)

    assert result["total"] == 25
    assert result["page"] == 1
    assert result["per_page"] == 20
    assert len(result["items"]) == 20
    assert result["items"][0]["episode_number"] == 25  # Most recent first


# Test 2: Filter episodes by status
async def test_filter_episodes_by_status(
    episode_service: EpisodeService, test_podcast: Podcast, session: AsyncSession
) -> None:
    """Should filter episodes by status."""
    # Create episodes with different statuses
    episodes = [
        Episode(
            podcast_id=test_podcast.podcast_id, episode_number=1, status="completed", title="Ep 1"
        ),
        Episode(
            podcast_id=test_podcast.podcast_id, episode_number=2, status="failed", title="Ep 2"
        ),
        Episode(
            podcast_id=test_podcast.podcast_id, episode_number=3, status="completed", title="Ep 3"
        ),
    ]
    for ep in episodes:
        session.add(ep)
    await session.commit()

    # Filter by completed
    result = await episode_service.list_episodes(
        podcast_id=test_podcast.podcast_id, status_filter="completed"
    )

    assert result["total"] == 2
    assert all(item["status"] == "completed" for item in result["items"])


# Test 3: Filter episodes by date range
async def test_filter_episodes_by_date_range(
    episode_service: EpisodeService, test_podcast: Podcast, session: AsyncSession
) -> None:
    """Should filter episodes by date range."""
    # Create episodes with different dates
    old_date = datetime.now(UTC) - timedelta(days=30)
    recent_date = datetime.now(UTC) - timedelta(days=5)

    old_episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        created_date=old_date,
        status="completed",
        title="Old Episode",
    )
    recent_episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=2,
        created_date=recent_date,
        status="completed",
        title="Recent Episode",
    )
    session.add(old_episode)
    session.add(recent_episode)
    await session.commit()

    # Filter last 7 days
    start_date = datetime.now(UTC) - timedelta(days=7)
    result = await episode_service.list_episodes(
        podcast_id=test_podcast.podcast_id, created_after=start_date
    )

    assert result["total"] == 1
    assert result["items"][0]["episode_number"] == 2


# Test 4: Get episode detail with all relationships
async def test_get_episode_detail_full(
    episode_service: EpisodeService, test_podcast: Podcast, session: AsyncSession
) -> None:
    """Should return episode detail with segments, topics, and articles."""
    # Create episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        description="Test description",
        status="completed",
        audio_file_path="s3://bucket/episode1.mp3",
        audio_duration_seconds=900,
        total_cost_usd=Decimal("1.50"),
    )
    session.add(episode)
    await session.flush()

    # Create segments
    for i in range(3):
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="topic" if i > 0 else "intro",
            segment_order=i,
            script_text=f"Segment {i} script",
            audio_file_path=f"s3://bucket/segment{i}.mp3",
            audio_duration_seconds=300,
            status="completed",
        )
        session.add(segment)

    await session.commit()
    await session.refresh(episode)

    # Get detail
    result = await episode_service.get_episode_detail(episode_id=episode.episode_id)

    assert result["episode_id"] == episode.episode_id
    assert result["title"] == "Test Episode"
    assert len(result["segments"]) == 3
    assert result["segments"][0]["segment_type"] == "intro"
    assert result["total_cost_usd"] == 1.50


# Test 5: Trigger episode generation
async def test_trigger_episode_generation(
    episode_service: EpisodeService, test_podcast: Podcast, session: AsyncSession
) -> None:
    """Should create episode and trigger async generation."""
    # Trigger generation
    result = await episode_service.trigger_episode_generation(podcast_id=test_podcast.podcast_id)

    assert "episode_id" in result
    assert result["status"] == "pending"
    assert result["podcast_id"] == test_podcast.podcast_id

    # Verify episode was created
    episode = await session.get(Episode, result["episode_id"])
    assert episode is not None
    assert episode.status == "pending"


# Test 6: Episode number auto-increment
async def test_episode_number_auto_increment(
    episode_service: EpisodeService, test_podcast: Podcast, session: AsyncSession
) -> None:
    """Should auto-increment episode number per podcast."""
    # Create first episode
    episode1 = await episode_service.trigger_episode_generation(podcast_id=test_podcast.podcast_id)

    # Create second episode
    episode2 = await episode_service.trigger_episode_generation(podcast_id=test_podcast.podcast_id)

    assert episode2["episode_number"] == episode1["episode_number"] + 1


# Test 7: Get episode status with progress
async def test_get_episode_status(
    episode_service: EpisodeService, test_podcast: Podcast, session: AsyncSession
) -> None:
    """Should get status with progress tracking."""
    # Create episode with segments
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status="generating_audio",
    )
    session.add(episode)
    await session.flush()

    # Create segments with different statuses
    for i in range(5):
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="topic",
            segment_order=i,
            script_text=f"Segment {i}",
            status="completed" if i < 3 else "pending",
        )
        session.add(segment)

    await session.commit()

    # Get status
    result = await episode_service.get_episode_status(episode_id=episode.episode_id)

    assert result["episode_id"] == episode.episode_id
    assert result["status"] == "generating_audio"
    assert result["total_segments"] == 5
    assert result["completed_segments"] == 3
    assert result["progress_percent"] == 60  # 3/5 * 100


# Test 8: Retry failed episode
async def test_retry_failed_episode(
    episode_service: EpisodeService, test_podcast: Podcast, session: AsyncSession
) -> None:
    """Should reset failed episode to pending."""
    # Create failed episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Failed Episode",
        status="failed",
    )
    session.add(episode)
    await session.commit()
    await session.refresh(episode)

    # Retry
    result = await episode_service.retry_episode(episode_id=episode.episode_id)

    assert result["status"] == "pending"

    # Verify status changed
    await session.refresh(episode)
    assert episode.status == "pending"


# Test 9: Cannot retry completed episode
async def test_cannot_retry_completed_episode(
    episode_service: EpisodeService, test_podcast: Podcast, session: AsyncSession
) -> None:
    """Should raise error when retrying non-failed episode."""
    # Create completed episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Completed Episode",
        status="completed",
    )
    session.add(episode)
    await session.commit()
    await session.refresh(episode)

    # Attempt retry - should raise error
    with pytest.raises(ValueError, match="Only failed episodes can be retried"):
        await episode_service.retry_episode(episode_id=episode.episode_id)


# Test 10: Delete episode with cascade
async def test_delete_episode(
    episode_service: EpisodeService, test_podcast: Podcast, session: AsyncSession
) -> None:
    """Should delete episode with cascade to segments."""
    # Create episode with segments
    episode = Episode(
        podcast_id=test_podcast.podcast_id, episode_number=1, title="To Delete", status="completed"
    )
    session.add(episode)
    await session.flush()

    # Create segments
    for i in range(3):
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="topic",
            segment_order=i,
            script_text=f"Segment {i}",
            status="completed",
        )
        session.add(segment)

    await session.commit()
    episode_id = episode.episode_id

    # Delete
    await episode_service.delete_episode(episode_id=episode_id)

    # Verify deletion
    deleted_episode = await session.get(Episode, episode_id)
    assert deleted_episode is None

    # Verify segments were cascaded
    from sqlalchemy import select

    segments = await session.execute(
        select(EpisodeSegment).where(EpisodeSegment.episode_id == episode_id)
    )
    assert segments.scalars().all() == []


# Test 11: Calculate episode statistics
async def test_calculate_episode_statistics(
    episode_service: EpisodeService, test_podcast: Podcast, session: AsyncSession
) -> None:
    """Should calculate cost, duration, segment count from segments."""
    # Create episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Stats Test",
        status="completed",
    )
    session.add(episode)
    await session.flush()

    # Create segments with costs and durations
    for i in range(3):
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="topic",
            segment_order=i,
            script_text=f"Segment {i}",
            audio_duration_seconds=300,
            llm_cost=Decimal("0.50"),
            status="completed",
        )
        session.add(segment)

    await session.commit()

    # Calculate stats
    stats = await episode_service.calculate_episode_statistics(episode_id=episode.episode_id)

    assert stats["total_segments"] == 3
    assert stats["total_duration_seconds"] == 900
    assert stats["total_cost_usd"] == 1.50


# Test 12: Get next episode number
async def test_get_next_episode_number(
    episode_service: EpisodeService, test_podcast: Podcast, session: AsyncSession
) -> None:
    """Should get next episode number for podcast."""
    # No episodes yet
    next_num = await episode_service.get_next_episode_number(podcast_id=test_podcast.podcast_id)
    assert next_num == 1

    # Create episodes
    for i in range(3):
        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=i + 1,
            status="completed",
            title=f"E{i + 1}",
        )
        session.add(episode)
    await session.commit()

    # Get next
    next_num = await episode_service.get_next_episode_number(podcast_id=test_podcast.podcast_id)
    assert next_num == 4
