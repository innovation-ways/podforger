"""
Integration tests for Admin Launch Processes API (DD-F009).

Tests authentication, authorization, RSS fetch, classification, and
episode generation process launching.
"""

import pytest
from datetime import date
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.rss import RSSSource
from app.models.podcast import Podcast


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
async def rss_source(session: AsyncSession):
    """Create RSS source for testing."""
    source = RSSSource(
        rss_name="Test RSS Feed",
        feed_url="https://example.com/feed.xml",
        rss_areas=["technology"],
        is_active=True,
    )
    session.add(source)
    await session.commit()
    await session.refresh(source)
    return source


@pytest.fixture
async def inactive_rss_source(session: AsyncSession):
    """Create inactive RSS source for testing."""
    source = RSSSource(
        rss_name="Inactive RSS Feed",
        feed_url="https://example.com/inactive.xml",
        rss_areas=["news"],
        is_active=False,
    )
    session.add(source)
    await session.commit()
    await session.refresh(source)
    return source


@pytest.fixture
async def test_podcast(session: AsyncSession, regular_user: User):
    """Create active podcast for testing."""
    podcast = Podcast(
        title="Test Podcast",
        user_id=regular_user.user_id,
        description="Test podcast for launch processes",
        is_active=True,
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest.fixture
async def inactive_podcast(session: AsyncSession, regular_user: User):
    """Create inactive podcast for testing."""
    podcast = Podcast(
        title="Inactive Podcast",
        user_id=regular_user.user_id,
        description="Inactive podcast",
        is_active=False,
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


# ============================================================================
# Authentication & Authorization Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_rss_sources_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/api/v1/admin/launch-processes/rss-sources")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_rss_sources_requires_admin_role(client_user: AsyncClient):
    """Test non-admin access returns 403."""
    response = await client_user.get("/api/v1/admin/launch-processes/rss-sources")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_podcasts_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/api/v1/admin/launch-processes/podcasts")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_podcasts_requires_admin_role(client_user: AsyncClient):
    """Test non-admin access returns 403."""
    response = await client_user.get("/api/v1/admin/launch-processes/podcasts")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_launch_rss_fetch_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.post("/api/v1/admin/launch-processes/rss-fetch", json={})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_launch_rss_fetch_requires_admin_role(client_user: AsyncClient):
    """Test non-admin access returns 403."""
    response = await client_user.post("/api/v1/admin/launch-processes/rss-fetch", json={})
    assert response.status_code == 403


# ============================================================================
# List RSS Sources Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_rss_sources_success(client_admin: AsyncClient, rss_source: RSSSource):
    """Test listing active RSS sources returns results."""
    response = await client_admin.get("/api/v1/admin/launch-processes/rss-sources")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1

    # Verify source details
    source_ids = [s["rss_id"] for s in data]
    assert rss_source.rss_id in source_ids


@pytest.mark.asyncio
async def test_list_rss_sources_excludes_inactive(
    client_admin: AsyncClient, rss_source: RSSSource, inactive_rss_source: RSSSource
):
    """Test listing only includes active sources."""
    response = await client_admin.get("/api/v1/admin/launch-processes/rss-sources")
    assert response.status_code == 200

    data = response.json()
    source_ids = [s["rss_id"] for s in data]

    # Should include active source
    assert rss_source.rss_id in source_ids

    # Should exclude inactive source
    assert inactive_rss_source.rss_id not in source_ids


@pytest.mark.asyncio
async def test_list_rss_sources_empty(client_admin: AsyncClient):
    """Test listing when no active sources exist."""
    response = await client_admin.get("/api/v1/admin/launch-processes/rss-sources")
    assert response.status_code == 200
    assert response.json() == []


# ============================================================================
# List Podcasts Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_podcasts_success(client_admin: AsyncClient, test_podcast: Podcast):
    """Test listing active podcasts returns results."""
    response = await client_admin.get("/api/v1/admin/launch-processes/podcasts")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1

    # Verify podcast details
    podcast_ids = [p["podcast_id"] for p in data]
    assert test_podcast.podcast_id in podcast_ids


@pytest.mark.asyncio
async def test_list_podcasts_excludes_inactive(
    client_admin: AsyncClient, test_podcast: Podcast, inactive_podcast: Podcast
):
    """Test listing only includes active podcasts."""
    response = await client_admin.get("/api/v1/admin/launch-processes/podcasts")
    assert response.status_code == 200

    data = response.json()
    podcast_ids = [p["podcast_id"] for p in data]

    # Should include active podcast
    assert test_podcast.podcast_id in podcast_ids

    # Should exclude inactive podcast
    assert inactive_podcast.podcast_id not in podcast_ids


# ============================================================================
# Launch RSS Fetch Tests
# ============================================================================


@pytest.mark.asyncio
async def test_launch_rss_fetch_all_sources(client_admin: AsyncClient, rss_source: RSSSource):
    """Test launching RSS fetch for all active sources."""
    request_data = {"source_ids": None}

    response = await client_admin.post("/api/v1/admin/launch-processes/rss-fetch", json=request_data)
    assert response.status_code == 202  # Accepted

    data = response.json()
    assert "message" in data
    assert "task_ids" in data
    assert "source_count" in data
    assert data["source_count"] >= 1
    assert len(data["task_ids"]) == data["source_count"]


@pytest.mark.asyncio
async def test_launch_rss_fetch_specific_sources(client_admin: AsyncClient, rss_source: RSSSource):
    """Test launching RSS fetch for specific sources."""
    request_data = {"source_ids": [rss_source.rss_id]}

    response = await client_admin.post("/api/v1/admin/launch-processes/rss-fetch", json=request_data)
    assert response.status_code == 202

    data = response.json()
    assert data["source_count"] == 1
    assert len(data["task_ids"]) == 1


@pytest.mark.asyncio
async def test_launch_rss_fetch_no_active_sources(client_admin: AsyncClient):
    """Test launching RSS fetch when no active sources exist."""
    request_data = {"source_ids": None}

    response = await client_admin.post("/api/v1/admin/launch-processes/rss-fetch", json=request_data)
    assert response.status_code == 404
    assert "No active RSS sources" in response.json()["detail"]


@pytest.mark.asyncio
async def test_launch_rss_fetch_invalid_source_ids(client_admin: AsyncClient):
    """Test launching RSS fetch with invalid source IDs."""
    request_data = {"source_ids": [999999]}

    response = await client_admin.post("/api/v1/admin/launch-processes/rss-fetch", json=request_data)
    assert response.status_code == 404
    assert "No RSS sources found" in response.json()["detail"]


@pytest.mark.asyncio
async def test_launch_rss_fetch_empty_source_ids(client_admin: AsyncClient, rss_source: RSSSource):
    """Test launching RSS fetch with empty source_ids array fetches all."""
    request_data = {"source_ids": []}

    response = await client_admin.post("/api/v1/admin/launch-processes/rss-fetch", json=request_data)
    assert response.status_code == 202

    data = response.json()
    assert data["source_count"] >= 1  # Should fetch all active sources


# ============================================================================
# Launch Classification Tests
# ============================================================================


@pytest.mark.asyncio
async def test_launch_classification_success(client_admin: AsyncClient, test_podcast: Podcast):
    """Test launching classification for a podcast."""
    request_data = {"podcast_id": test_podcast.podcast_id, "limit": 100}

    response = await client_admin.post("/api/v1/admin/launch-processes/classify", json=request_data)
    assert response.status_code == 202

    data = response.json()
    assert "message" in data
    assert "task_id" in data
    assert data["podcast_id"] == test_podcast.podcast_id


@pytest.mark.asyncio
async def test_launch_classification_podcast_not_found(client_admin: AsyncClient):
    """Test launching classification for non-existent podcast returns 404."""
    request_data = {"podcast_id": 999999, "limit": 100}

    response = await client_admin.post("/api/v1/admin/launch-processes/classify", json=request_data)
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_launch_classification_inactive_podcast(client_admin: AsyncClient, inactive_podcast: Podcast):
    """Test launching classification for inactive podcast returns 400."""
    request_data = {"podcast_id": inactive_podcast.podcast_id, "limit": 100}

    response = await client_admin.post("/api/v1/admin/launch-processes/classify", json=request_data)
    assert response.status_code == 400
    assert "not active" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_launch_classification_custom_limit(client_admin: AsyncClient, test_podcast: Podcast):
    """Test launching classification with custom limit."""
    request_data = {"podcast_id": test_podcast.podcast_id, "limit": 50}

    response = await client_admin.post("/api/v1/admin/launch-processes/classify", json=request_data)
    assert response.status_code == 202


# ============================================================================
# Launch Episode Generation Tests
# ============================================================================


@pytest.mark.asyncio
async def test_launch_episode_generation_success(client_admin: AsyncClient, test_podcast: Podcast):
    """Test launching episode generation for a podcast."""
    today = date.today()
    request_data = {"podcast_id": test_podcast.podcast_id, "date": today.isoformat()}

    response = await client_admin.post(
        "/api/v1/admin/launch-processes/generate-episode", json=request_data
    )
    assert response.status_code == 202

    data = response.json()
    assert "message" in data
    assert "task_id" in data
    assert data["podcast_id"] == test_podcast.podcast_id
    assert data["date"] == today.isoformat()


@pytest.mark.asyncio
async def test_launch_episode_generation_podcast_not_found(client_admin: AsyncClient):
    """Test launching episode generation for non-existent podcast returns 404."""
    today = date.today()
    request_data = {"podcast_id": 999999, "date": today.isoformat()}

    response = await client_admin.post(
        "/api/v1/admin/launch-processes/generate-episode", json=request_data
    )
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_launch_episode_generation_inactive_podcast(
    client_admin: AsyncClient, inactive_podcast: Podcast
):
    """Test launching episode generation for inactive podcast returns 400."""
    today = date.today()
    request_data = {"podcast_id": inactive_podcast.podcast_id, "date": today.isoformat()}

    response = await client_admin.post(
        "/api/v1/admin/launch-processes/generate-episode", json=request_data
    )
    assert response.status_code == 400
    assert "not active" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_launch_episode_generation_various_dates(client_admin: AsyncClient, test_podcast: Podcast):
    """Test launching episode generation with different dates."""
    from datetime import datetime, timedelta

    # Test with past date
    past_date = (datetime.now() - timedelta(days=7)).date()
    request_data = {"podcast_id": test_podcast.podcast_id, "date": past_date.isoformat()}

    response = await client_admin.post(
        "/api/v1/admin/launch-processes/generate-episode", json=request_data
    )
    assert response.status_code == 202

    # Test with future date
    future_date = (datetime.now() + timedelta(days=7)).date()
    request_data = {"podcast_id": test_podcast.podcast_id, "date": future_date.isoformat()}

    response = await client_admin.post(
        "/api/v1/admin/launch-processes/generate-episode", json=request_data
    )
    assert response.status_code == 202


# ============================================================================
# Validation Tests
# ============================================================================


@pytest.mark.asyncio
async def test_launch_classification_validates_limit_minimum(
    client_admin: AsyncClient, test_podcast: Podcast
):
    """Test classification limit validation (minimum 1)."""
    request_data = {"podcast_id": test_podcast.podcast_id, "limit": 0}

    response = await client_admin.post("/api/v1/admin/launch-processes/classify", json=request_data)
    assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
async def test_launch_classification_validates_limit_maximum(
    client_admin: AsyncClient, test_podcast: Podcast
):
    """Test classification limit validation (maximum 1000)."""
    request_data = {"podcast_id": test_podcast.podcast_id, "limit": 1001}

    response = await client_admin.post("/api/v1/admin/launch-processes/classify", json=request_data)
    assert response.status_code == 422  # Validation error
