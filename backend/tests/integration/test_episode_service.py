"""
Unit tests for EpisodeService.

Tests the episode management business logic including listing, filtering,
pagination, episode detail retrieval, generation triggering, status tracking,
retry logic, deletion, and statistics calculation.
"""

import pytest
from datetime import datetime, timedelta
from decimal import Decimal
from typing import AsyncGenerator

from app.models.episode import Episode, EpisodeSegment
from app.models import Podcast
from app.services.episode_service import EpisodeService
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
async def episode_service(db_session: AsyncSession) -> EpisodeService:
    """Provide EpisodeService instance with test database session."""
    return EpisodeService(db_session)


@pytest.fixture
async def test_user(db_session: AsyncSession):
    """Create a test user for podcast ownership."""
    from app.models.user import User

    user = User(
        email="test@example.com",
        hashed_password="hashed",
        first_name="Test",
        last_name="User",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def test_podcast(db_session: AsyncSession, test_user) -> Podcast:
    """Create test podcast."""
    podcast = Podcast(
        user_id=test_user.user_id,
        title="Test Podcast",
        description="Test podcast description",
        language_code="en",
        target_duration_minutes=15,
        topic_focus="Technology",
        is_active=True,
    )
    db_session.add(podcast)
    await db_session.commit()
    await db_session.refresh(podcast)
    return podcast


# Test 1: List episodes with default pagination
async def test_list_episodes_default_pagination(
    episode_service: EpisodeService, test_podcast: Podcast, db_session: AsyncSession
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
        db_session.add(episode)
    await db_session.commit()

    # List with defaults
    result = await episode_service.list_episodes(podcast_id=test_podcast.podcast_id)

    assert result["total"] == 25
    assert result["page"] == 1
    assert result["per_page"] == 20
    assert len(result["items"]) == 20
    assert result["items"][0]["episode_number"] == 25  # Most recent first


# Test 2: Filter episodes by status
async def test_filter_episodes_by_status(
    episode_service: EpisodeService, test_podcast: Podcast, db_session: AsyncSession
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
        db_session.add(ep)
    await db_session.commit()

    # Filter by completed
    result = await episode_service.list_episodes(
        podcast_id=test_podcast.podcast_id, status_filter="completed"
    )

    assert result["total"] == 2
    assert all(item["status"] == "completed" for item in result["items"])


# Test 3: Filter episodes by date range
async def test_filter_episodes_by_date_range(
    episode_service: EpisodeService, test_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should filter episodes by date range."""
    # Create episodes with different dates
    old_date = datetime.utcnow() - timedelta(days=30)
    recent_date = datetime.utcnow() - timedelta(days=5)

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
    db_session.add(old_episode)
    db_session.add(recent_episode)
    await db_session.commit()

    # Filter last 7 days
    start_date = datetime.utcnow() - timedelta(days=7)
    result = await episode_service.list_episodes(
        podcast_id=test_podcast.podcast_id, created_after=start_date
    )

    assert result["total"] == 1
    assert result["items"][0]["episode_number"] == 2


# Test 4: Get episode detail with all relationships
async def test_get_episode_detail_full(
    episode_service: EpisodeService, test_podcast: Podcast, db_session: AsyncSession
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
    db_session.add(episode)
    await db_session.flush()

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
        db_session.add(segment)

    await db_session.commit()
    await db_session.refresh(episode)

    # Get detail
    result = await episode_service.get_episode_detail(episode_id=episode.episode_id)

    assert result["episode_id"] == episode.episode_id
    assert result["title"] == "Test Episode"
    assert len(result["segments"]) == 3
    assert result["segments"][0]["segment_type"] == "intro"
    assert result["total_cost_usd"] == 1.50


# Test 5: Trigger episode generation
async def test_trigger_episode_generation(
    episode_service: EpisodeService, test_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should create episode and trigger async generation."""
    # Trigger generation
    result = await episode_service.trigger_episode_generation(
        podcast_id=test_podcast.podcast_id
    )

    assert "episode_id" in result
    assert result["status"] == "pending"
    assert result["podcast_id"] == test_podcast.podcast_id

    # Verify episode was created
    episode = await db_session.get(Episode, result["episode_id"])
    assert episode is not None
    assert episode.status == "pending"


# Test 6: Episode number auto-increment
async def test_episode_number_auto_increment(
    episode_service: EpisodeService, test_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should auto-increment episode number per podcast."""
    # Create first episode
    episode1 = await episode_service.trigger_episode_generation(podcast_id=test_podcast.podcast_id)

    # Create second episode
    episode2 = await episode_service.trigger_episode_generation(podcast_id=test_podcast.podcast_id)

    assert episode2["episode_number"] == episode1["episode_number"] + 1


# Test 7: Get episode status with progress
async def test_get_episode_status(
    episode_service: EpisodeService, test_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should get status with progress tracking."""
    # Create episode with segments
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status="generating_audio",
    )
    db_session.add(episode)
    await db_session.flush()

    # Create segments with different statuses
    for i in range(5):
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="topic",
            segment_order=i,
            script_text=f"Segment {i}",
            status="completed" if i < 3 else "pending",
        )
        db_session.add(segment)

    await db_session.commit()

    # Get status
    result = await episode_service.get_episode_status(episode_id=episode.episode_id)

    assert result["episode_id"] == episode.episode_id
    assert result["status"] == "generating_audio"
    assert result["total_segments"] == 5
    assert result["completed_segments"] == 3
    assert result["progress_percent"] == 60  # 3/5 * 100


# Test 8: Retry failed episode
async def test_retry_failed_episode(
    episode_service: EpisodeService, test_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should reset failed episode to pending."""
    # Create failed episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Failed Episode",
        status="failed",
    )
    db_session.add(episode)
    await db_session.commit()
    await db_session.refresh(episode)

    # Retry
    result = await episode_service.retry_episode(episode_id=episode.episode_id)

    assert result["status"] == "pending"

    # Verify status changed
    await db_session.refresh(episode)
    assert episode.status == "pending"


# Test 9: Cannot retry completed episode
async def test_cannot_retry_completed_episode(
    episode_service: EpisodeService, test_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should raise error when retrying non-failed episode."""
    # Create completed episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Completed Episode",
        status="completed",
    )
    db_session.add(episode)
    await db_session.commit()
    await db_session.refresh(episode)

    # Attempt retry - should raise error
    with pytest.raises(ValueError, match="Only failed episodes can be retried"):
        await episode_service.retry_episode(episode_id=episode.episode_id)


# Test 10: Delete episode with cascade
async def test_delete_episode(
    episode_service: EpisodeService, test_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should delete episode with cascade to segments."""
    # Create episode with segments
    episode = Episode(
        podcast_id=test_podcast.podcast_id, episode_number=1, title="To Delete", status="completed"
    )
    db_session.add(episode)
    await db_session.flush()

    # Create segments
    for i in range(3):
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="topic",
            segment_order=i,
            script_text=f"Segment {i}",
            status="completed",
        )
        db_session.add(segment)

    await db_session.commit()
    episode_id = episode.episode_id

    # Delete
    await episode_service.delete_episode(episode_id=episode_id)

    # Verify deletion
    deleted_episode = await db_session.get(Episode, episode_id)
    assert deleted_episode is None

    # Verify segments were cascaded
    from sqlalchemy import select

    segments = await db_session.execute(
        select(EpisodeSegment).where(EpisodeSegment.episode_id == episode_id)
    )
    assert segments.scalars().all() == []


# Test 11: Calculate episode statistics
async def test_calculate_episode_statistics(
    episode_service: EpisodeService, test_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should calculate cost, duration, segment count from segments."""
    # Create episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Stats Test",
        status="completed",
    )
    db_session.add(episode)
    await db_session.flush()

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
        db_session.add(segment)

    await db_session.commit()

    # Calculate stats
    stats = await episode_service.calculate_episode_statistics(episode_id=episode.episode_id)

    assert stats["total_segments"] == 3
    assert stats["total_duration_seconds"] == 900
    assert stats["total_cost_usd"] == 1.50


# Test 12: Get next episode number
async def test_get_next_episode_number(
    episode_service: EpisodeService, test_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should get next episode number for podcast."""
    # No episodes yet
    next_num = await episode_service.get_next_episode_number(podcast_id=test_podcast.podcast_id)
    assert next_num == 1

    # Create episodes
    for i in range(3):
        episode = Episode(
            podcast_id=test_podcast.podcast_id, episode_number=i + 1, status="completed", title=f"E{i+1}"
        )
        db_session.add(episode)
    await db_session.commit()

    # Get next
    next_num = await episode_service.get_next_episode_number(podcast_id=test_podcast.podcast_id)
    assert next_num == 4
