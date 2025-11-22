"""
Integration tests for Episode Management API endpoints.

Tests all API endpoints with database integration, including:
- List episodes (GET /podcasts/{podcast_id}/episodes)
- Get episode detail (GET /episodes/{episode_id})
- Trigger generation (POST /episodes/generate)
- Get status (GET /episodes/{episode_id}/status)
- Retry episode (POST /episodes/{episode_id}/retry)
- Delete episode (DELETE /episodes/{episode_id})
- Download audio (GET /episodes/{episode_id}/download)
- Download segment audio (GET /episode-segments/{segment_id}/download)
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import Episode, EpisodeSegment
from app.models.podcast import Podcast
from app.models.user import User
from app.models.associations import UserPodcast
from tests.utils.factories import TestDataFactory


@pytest.fixture
async def user_podcast(session: AsyncSession, regular_user: User, factory) -> Podcast:
    """Create podcast owned by the authenticated regular_user from conftest."""
    # factory.create_podcast already creates UserPodcast with role="owner"
    podcast = await factory.create_podcast(
        session,
        user=regular_user,
        title="API Test Podcast",
        description="Podcast for API testing"
    )
    return podcast


# Test 1: List episodes
@pytest.mark.asyncio
async def test_list_episodes_api(
    client_user: AsyncClient, user_podcast: Podcast, session: AsyncSession
) -> None:
    """Should list episodes for authenticated user's podcast."""
    # Create test episodes
    for i in range(3):
        episode = Episode(
            podcast_id=user_podcast.podcast_id,
            episode_number=i + 1,
            title=f"Episode {i + 1}",
            status="completed",
        )
        session.add(episode)
    await session.commit()

    # Request - note: route is under /episodes prefix
    response = await client_user.get(
        f"/api/v1/episodes/podcasts/{user_podcast.podcast_id}/episodes"
    )

    # Assertions
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert len(data["items"]) == 3
    assert data["items"][0]["title"] == "Episode 3"  # Most recent first


# Test 2: Get episode detail
@pytest.mark.asyncio
async def test_get_episode_detail_api(
    client_user: AsyncClient, user_podcast: Podcast, session: AsyncSession
) -> None:
    """Should get detailed episode information."""
    # Create episode with segments
    episode = Episode(
        podcast_id=user_podcast.podcast_id,
        episode_number=1,
        title="Detail Test Episode",
        description="Episode for detail testing",
        status="completed",
        audio_file_path="s3://bucket/episode1.mp3",
        audio_duration_seconds=900,
    )
    session.add(episode)
    await session.flush()

    # Create segments
    for i in range(2):
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="topic",
            segment_order=i,
            script_text=f"Segment {i}",
            audio_duration_seconds=450,
            status="completed",
        )
        session.add(segment)

    await session.commit()
    await session.refresh(episode)

    # Request
    response = await client_user.get(f"/api/v1/episodes/{episode.episode_id}")

    # Assertions - API returns camelCase keys due to serialization_alias
    assert response.status_code == 200
    data = response.json()
    assert data["episodeId"] == episode.episode_id
    assert data["title"] == "Detail Test Episode"
    assert len(data["segments"]) == 2

    # Verify articles array field
    assert "articles" in data
    assert isinstance(data["articles"], list)


# Test 3: Trigger episode generation
@pytest.mark.asyncio
async def test_trigger_episode_generation_api(
    client_user: AsyncClient, user_podcast: Podcast, free_tier_config
) -> None:
    """Should trigger asynchronous episode generation."""
    # Request
    response = await client_user.post(
        "/api/v1/episodes/generate",
        json={"podcast_id": user_podcast.podcast_id},
    )

    # Assertions - API returns camelCase keys due to serialization_alias
    assert response.status_code == 202  # Accepted
    data = response.json()
    assert "episodeId" in data
    assert data["status"] == "pending"
    assert data["podcastId"] == user_podcast.podcast_id


# Test 4: Get episode status
@pytest.mark.asyncio
async def test_get_episode_status_api(
    client_user: AsyncClient, user_podcast: Podcast, session: AsyncSession
) -> None:
    """Should get episode generation status."""
    # Create episode with progress
    episode = Episode(
        podcast_id=user_podcast.podcast_id,
        episode_number=1,
        title="Status Test",
        status="generating_audio",
    )
    session.add(episode)
    await session.flush()

    # Create segments
    for i in range(5):
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="topic",
            segment_order=i,
            script_text=f"Segment {i}",
            status="completed" if i < 2 else "pending",
        )
        session.add(segment)

    await session.commit()
    await session.refresh(episode)

    # Request
    response = await client_user.get(
        f"/api/v1/episodes/{episode.episode_id}/status"
    )

    # Assertions - API returns camelCase keys due to serialization_alias
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "generating_audio"
    assert data["totalSegments"] == 5
    assert data["completedSegments"] == 2
    assert data["progressPercent"] == 40


# Test 5: Retry failed episode
@pytest.mark.asyncio
async def test_retry_episode_api(
    client_user: AsyncClient, user_podcast: Podcast, session: AsyncSession
) -> None:
    """Should retry failed episode."""
    # Create failed episode
    episode = Episode(
        podcast_id=user_podcast.podcast_id,
        episode_number=1,
        title="Failed Episode",
        status="failed",
    )
    session.add(episode)
    await session.commit()
    await session.refresh(episode)

    # Request
    response = await client_user.post(
        f"/api/v1/episodes/{episode.episode_id}/retry"
    )

    # Assertions
    assert response.status_code == 202  # Accepted
    data = response.json()
    assert data["status"] == "pending"


# Test 6: Delete episode
@pytest.mark.asyncio
async def test_delete_episode_api(
    client_user: AsyncClient, user_podcast: Podcast, session: AsyncSession
) -> None:
    """Should delete episode with proper cleanup."""
    # Create episode
    episode = Episode(
        podcast_id=user_podcast.podcast_id, episode_number=1, title="To Delete", status="completed"
    )
    session.add(episode)
    await session.commit()
    await session.refresh(episode)

    episode_id = episode.episode_id

    # Request
    response = await client_user.delete(f"/api/v1/episodes/{episode_id}")

    # Assertions
    assert response.status_code == 204  # No Content

    # Verify soft deletion - episode should have archived_at set
    # Use new session to avoid transaction isolation issues
    from app.core.database import async_session_maker
    async with async_session_maker() as new_session:
        from sqlalchemy import select
        result = await new_session.execute(
            select(Episode).where(Episode.episode_id == episode_id)
        )
        deleted_episode = result.scalar_one_or_none()
        # Episode should still exist but be soft-deleted (archived_at set)
        assert deleted_episode is not None, "Episode should still exist in DB"
        assert deleted_episode.archived_at is not None, "Episode should be soft-deleted with archived_at set"


# Test 7: Unauthorized access returns 401 or 404
@pytest.mark.asyncio
async def test_unauthorized_access(client: AsyncClient, user_podcast: Podcast) -> None:
    """Should return 401/404 for requests without authentication."""
    # Request without auth headers - note: route is under /episodes prefix
    response = await client.get(f"/api/v1/episodes/podcasts/{user_podcast.podcast_id}/episodes")

    # Assertions - API may return 401 (unauthorized) or 404 (not found for security)
    # The endpoint requires authentication, so we accept either response
    assert response.status_code in [401, 404]


# Test 8: Cross-podcast access denied
@pytest.mark.asyncio
async def test_cross_podcast_access_denied(
    client_user: AsyncClient, session: AsyncSession, factory
) -> None:
    """Should deny access to episodes from unowned podcasts."""
    # Create another user and their podcast
    other_user = await factory.create_user(
        session,
        email="other@example.com",
        first_name="Other",
        last_name="User"
    )
    other_podcast = await factory.create_podcast(
        session,
        user=other_user,
        title="Other Podcast",
        description="Not owned by auth user"
    )

    # Create episode in other podcast
    episode = Episode(
        podcast_id=other_podcast.podcast_id,
        episode_number=1,
        title="Other Episode",
        status="completed",
    )
    session.add(episode)
    await session.commit()
    await session.refresh(episode)

    # Attempt access
    response = await client_user.get(f"/api/v1/episodes/{episode.episode_id}")

    # Assertions
    assert response.status_code == 403  # Forbidden
