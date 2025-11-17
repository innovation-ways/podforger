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


@pytest.fixture
async def authenticated_user(db_session: AsyncSession) -> User:
    """Create authenticated test user."""
    user = User(
        email="api-test@example.com",
        hashed_password="hashed_password",
        first_name="API Test",
        last_name="User",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def auth_headers(authenticated_user: User) -> dict:
    """Generate auth headers with JWT token."""
    # Mock JWT token generation (actual implementation in DD-02)
    token = f"Bearer test-token-{authenticated_user.user_id}"
    return {"Authorization": token}


@pytest.fixture
async def user_podcast(db_session: AsyncSession, authenticated_user: User) -> Podcast:
    """Create podcast owned by authenticated user."""
    podcast = Podcast(
        user_id=authenticated_user.user_id,
        title="API Test Podcast",
        description="Podcast for API testing",
        language_code="en",
        target_duration_minutes=15,
        is_active=True,
    )
    db_session.add(podcast)
    await db_session.flush()

    # Create ownership
    user_podcast = UserPodcast(
        user_id=authenticated_user.user_id, podcast_id=podcast.podcast_id, role="owner"
    )
    db_session.add(user_podcast)

    await db_session.commit()
    await db_session.refresh(podcast)
    return podcast


# Test 1: List episodes
async def test_list_episodes_api(
    client: AsyncClient, auth_headers: dict, user_podcast: Podcast, db_session: AsyncSession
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
        db_session.add(episode)
    await db_session.commit()

    # Request
    response = await client.get(
        f"/api/v1/podcasts/{user_podcast.podcast_id}/episodes", headers=auth_headers
    )

    # Assertions
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert len(data["items"]) == 3
    assert data["items"][0]["title"] == "Episode 3"  # Most recent first


# Test 2: Get episode detail
async def test_get_episode_detail_api(
    client: AsyncClient, auth_headers: dict, user_podcast: Podcast, db_session: AsyncSession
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
    db_session.add(episode)
    await db_session.flush()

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
        db_session.add(segment)

    await db_session.commit()
    await db_session.refresh(episode)

    # Request
    response = await client.get(f"/api/v1/episodes/{episode.episode_id}", headers=auth_headers)

    # Assertions
    assert response.status_code == 200
    data = response.json()
    assert data["episode_id"] == episode.episode_id
    assert data["title"] == "Detail Test Episode"
    assert len(data["segments"]) == 2

    # NEW ASSERTIONS (Phase 5: Test Impact Analysis)
    # Verify topics array field
    assert "topics" in data
    assert isinstance(data["topics"], list)

    # Verify articles array field
    assert "articles" in data
    assert isinstance(data["articles"], list)

    # Verify podcast_cover_url field
    assert "podcast_cover_url" in data
    assert data["podcast_cover_url"].startswith("/api/v1/podcasts/")
    assert data["podcast_cover_url"].endswith("/cover")
    assert str(episode.podcast_id) in data["podcast_cover_url"]

    # Verify audio_stream_url field
    assert "audio_stream_url" in data
    if episode.audio_file_path:
        assert data["audio_stream_url"] == f"/api/v1/episodes/{episode.episode_id}/audio"
    else:
        assert data["audio_stream_url"] is None


# Test 3: Trigger episode generation
async def test_trigger_episode_generation_api(
    client: AsyncClient, auth_headers: dict, user_podcast: Podcast
) -> None:
    """Should trigger asynchronous episode generation."""
    # Request
    response = await client.post(
        "/api/v1/episodes/generate",
        headers=auth_headers,
        json={"podcast_id": user_podcast.podcast_id},
    )

    # Assertions
    assert response.status_code == 202  # Accepted
    data = response.json()
    assert "episode_id" in data
    assert data["status"] == "pending"
    assert data["podcast_id"] == user_podcast.podcast_id


# Test 4: Get episode status
async def test_get_episode_status_api(
    client: AsyncClient, auth_headers: dict, user_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should get episode generation status."""
    # Create episode with progress
    episode = Episode(
        podcast_id=user_podcast.podcast_id,
        episode_number=1,
        title="Status Test",
        status="generating_audio",
    )
    db_session.add(episode)
    await db_session.flush()

    # Create segments
    for i in range(5):
        segment = EpisodeSegment(
            episode_id=episode.episode_id,
            segment_type="topic",
            segment_order=i,
            script_text=f"Segment {i}",
            status="completed" if i < 2 else "pending",
        )
        db_session.add(segment)

    await db_session.commit()
    await db_session.refresh(episode)

    # Request
    response = await client.get(
        f"/api/v1/episodes/{episode.episode_id}/status", headers=auth_headers
    )

    # Assertions
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "generating_audio"
    assert data["total_segments"] == 5
    assert data["completed_segments"] == 2
    assert data["progress_percent"] == 40


# Test 5: Retry failed episode
async def test_retry_episode_api(
    client: AsyncClient, auth_headers: dict, user_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should retry failed episode."""
    # Create failed episode
    episode = Episode(
        podcast_id=user_podcast.podcast_id,
        episode_number=1,
        title="Failed Episode",
        status="failed",
    )
    db_session.add(episode)
    await db_session.commit()
    await db_session.refresh(episode)

    # Request
    response = await client.post(
        f"/api/v1/episodes/{episode.episode_id}/retry", headers=auth_headers
    )

    # Assertions
    assert response.status_code == 202  # Accepted
    data = response.json()
    assert data["status"] == "pending"


# Test 6: Delete episode
async def test_delete_episode_api(
    client: AsyncClient, auth_headers: dict, user_podcast: Podcast, db_session: AsyncSession
) -> None:
    """Should delete episode with proper cleanup."""
    # Create episode
    episode = Episode(
        podcast_id=user_podcast.podcast_id, episode_number=1, title="To Delete", status="completed"
    )
    db_session.add(episode)
    await db_session.commit()
    await db_session.refresh(episode)

    episode_id = episode.episode_id

    # Request
    response = await client.delete(f"/api/v1/episodes/{episode_id}", headers=auth_headers)

    # Assertions
    assert response.status_code == 204  # No Content

    # Verify deletion
    deleted = await db_session.get(Episode, episode_id)
    assert deleted is None


# Test 7: Unauthorized access returns 401
async def test_unauthorized_access(client: AsyncClient, user_podcast: Podcast) -> None:
    """Should return 401 for requests without authentication."""
    # Request without auth headers
    response = await client.get(f"/api/v1/podcasts/{user_podcast.podcast_id}/episodes")

    # Assertions
    assert response.status_code == 401


# Test 8: Cross-podcast access denied
async def test_cross_podcast_access_denied(
    client: AsyncClient, auth_headers: dict, db_session: AsyncSession
) -> None:
    """Should deny access to episodes from unowned podcasts."""
    # Create podcast owned by different user (not auth user)
    other_podcast = Podcast(
        user_id=999,  # Different user ID
        title="Other Podcast",
        description="Not owned by auth user",
        language_code="en",
        target_duration_minutes=15,
        is_active=True,
    )
    db_session.add(other_podcast)
    await db_session.flush()

    # Create episode in other podcast
    episode = Episode(
        podcast_id=other_podcast.podcast_id,
        episode_number=1,
        title="Other Episode",
        status="completed",
    )
    db_session.add(episode)
    await db_session.commit()
    await db_session.refresh(episode)

    # Attempt access
    response = await client.get(f"/api/v1/episodes/{episode.episode_id}", headers=auth_headers)

    # Assertions
    assert response.status_code == 403  # Forbidden
