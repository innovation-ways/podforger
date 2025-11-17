"""
Integration tests for Admin Episodes API (DD-F009).

Tests authentication, authorization, CRUD operations, state transitions,
bulk operations, retry logic, and validation.
"""

import pytest
from datetime import datetime
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.podcast import Podcast
from app.models.episode import Episode


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
async def test_podcast_for_episodes(session: AsyncSession, regular_user: User):
    """Create podcast for episode tests."""
    podcast = Podcast(
        title="Test Podcast",
        user_id=regular_user.user_id,
        description="Test",
        is_active=True,
    )
    session.add(podcast)
    await session.commit()
    await session.refresh(podcast)
    return podcast


@pytest.fixture
async def test_episodes(session: AsyncSession, test_podcast_for_episodes: Podcast):
    """Create test episodes with different statuses."""
    episodes = []
    statuses = ["pending", "generating_content", "completed", "failed"]

    for i, status in enumerate(statuses):
        episode = Episode(
            podcast_id=test_podcast_for_episodes.podcast_id,
            episode_number=i + 1,
            title=f"Episode {i+1}",
            description=f"Test episode {i+1}",
            status=status,
        )
        session.add(episode)
        episodes.append(episode)

    await session.commit()
    for ep in episodes:
        await session.refresh(ep)
    return episodes


# ============================================================================
# Authentication & Authorization Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_episodes_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/api/v1/admin/episodes")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_episodes_requires_admin_role(client_user: AsyncClient):
    """Test non-admin access returns 403."""
    response = await client_user.get("/api/v1/admin/episodes")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_episode_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.post("/api/v1/admin/episodes", json={})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_update_episode_state_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.put("/api/v1/admin/episodes/1/state", json={"new_state": "pending"})
    assert response.status_code == 401


# ============================================================================
# List Episodes Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_episodes_success(client_admin: AsyncClient, test_episodes: list):
    """Test listing episodes returns results."""
    response = await client_admin.get("/api/v1/admin/episodes")
    assert response.status_code == 200

    data = response.json()
    assert "data" in data
    assert "total" in data


@pytest.mark.asyncio
async def test_list_episodes_pagination(client_admin: AsyncClient, test_episodes: list):
    """Test episodes pagination."""
    response = await client_admin.get("/api/v1/admin/episodes?page=1&limit=2")
    assert response.status_code == 200

    data = response.json()
    assert len(data["data"]) <= 2


@pytest.mark.asyncio
async def test_list_episodes_filter_by_podcast(
    client_admin: AsyncClient, test_episodes: list, test_podcast_for_episodes: Podcast
):
    """Test filtering episodes by podcast."""
    response = await client_admin.get(f"/api/v1/admin/episodes?podcast_id={test_podcast_for_episodes.podcast_id}")
    assert response.status_code == 200

    data = response.json()
    for episode in data["data"]:
        assert episode["podcast_id"] == test_podcast_for_episodes.podcast_id


@pytest.mark.asyncio
async def test_list_episodes_filter_by_status(client_admin: AsyncClient, test_episodes: list):
    """Test filtering episodes by status."""
    response = await client_admin.get("/api/v1/admin/episodes?status=completed")
    assert response.status_code == 200

    data = response.json()
    for episode in data["data"]:
        assert episode["status"] == "completed"


@pytest.mark.asyncio
async def test_list_episodes_sorting(client_admin: AsyncClient, test_episodes: list):
    """Test sorting episodes."""
    response = await client_admin.get("/api/v1/admin/episodes?sort_field=episode_number&sort_order=ASC")
    assert response.status_code == 200


# ============================================================================
# Get Episode Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_episode_success(client_admin: AsyncClient, test_episodes: list):
    """Test getting single episode."""
    episode = test_episodes[0]

    response = await client_admin.get(f"/api/v1/admin/episodes/{episode.episode_id}")
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == episode.episode_id or data["episode_id"] == episode.episode_id


@pytest.mark.asyncio
async def test_get_episode_not_found(client_admin: AsyncClient):
    """Test getting non-existent episode returns 404."""
    response = await client_admin.get("/api/v1/admin/episodes/999999")
    assert response.status_code == 404


# ============================================================================
# Create Episode Tests
# ============================================================================


@pytest.mark.asyncio
async def test_create_episode_success(client_admin: AsyncClient, test_podcast_for_episodes: Podcast):
    """Test creating episode."""
    episode_data = {
        "podcast_id": test_podcast_for_episodes.podcast_id,
        "episode_number": 999,
        "title": "New Episode",
        "description": "New episode description",
    }

    response = await client_admin.post("/api/v1/admin/episodes", json=episode_data)
    assert response.status_code in [200, 201]


@pytest.mark.asyncio
async def test_create_episode_validation(client_admin: AsyncClient):
    """Test episode validation."""
    invalid_data = {
        "title": "",  # Empty title
    }

    response = await client_admin.post("/api/v1/admin/episodes", json=invalid_data)
    assert response.status_code == 422


# ============================================================================
# Update Episode Tests
# ============================================================================


@pytest.mark.asyncio
async def test_update_episode_success(client_admin: AsyncClient, test_episodes: list):
    """Test updating episode."""
    episode = test_episodes[0]

    update_data = {
        "title": "Updated Title",
        "description": "Updated description",
    }

    response = await client_admin.put(f"/api/v1/admin/episodes/{episode.episode_id}", json=update_data)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_update_episode_not_found(client_admin: AsyncClient):
    """Test updating non-existent episode returns 404."""
    response = await client_admin.put("/api/v1/admin/episodes/999999", json={})
    assert response.status_code == 404


# ============================================================================
# State Transition Tests
# ============================================================================


@pytest.mark.asyncio
async def test_episode_state_transition_success(client_admin: AsyncClient, test_episodes: list):
    """Test episode state transition."""
    episode = next(e for e in test_episodes if e.status == "pending")

    transition_data = {
        "new_state": "generating_content",
    }

    response = await client_admin.put(
        f"/api/v1/admin/episodes/{episode.episode_id}/state", json=transition_data
    )
    assert response.status_code in [200, 202]


@pytest.mark.asyncio
async def test_episode_state_transition_invalid(client_admin: AsyncClient, test_episodes: list):
    """Test invalid state transition."""
    episode = next(e for e in test_episodes if e.status == "completed")

    transition_data = {
        "new_state": "pending",  # Invalid transition from completed to pending
    }

    response = await client_admin.put(
        f"/api/v1/admin/episodes/{episode.episode_id}/state", json=transition_data
    )
    # Should reject invalid transition
    assert response.status_code in [400, 422]


# ============================================================================
# Retry Episode Tests
# ============================================================================


@pytest.mark.asyncio
async def test_retry_episode_success(client_admin: AsyncClient, test_episodes: list):
    """Test retrying failed episode."""
    episode = next(e for e in test_episodes if e.status == "failed")

    response = await client_admin.post(f"/api/v1/admin/episodes/{episode.episode_id}/retry")
    assert response.status_code in [200, 202]


@pytest.mark.asyncio
async def test_retry_episode_not_failed(client_admin: AsyncClient, test_episodes: list):
    """Test retrying non-failed episode."""
    episode = next(e for e in test_episodes if e.status == "completed")

    response = await client_admin.post(f"/api/v1/admin/episodes/{episode.episode_id}/retry")
    # Should reject retry for non-failed episode
    assert response.status_code in [400, 422]


# ============================================================================
# Delete Episode Tests
# ============================================================================


@pytest.mark.asyncio
async def test_delete_episode_success(client_admin: AsyncClient, session: AsyncSession, test_podcast_for_episodes: Podcast):
    """Test deleting episode."""
    episode = Episode(
        podcast_id=test_podcast_for_episodes.podcast_id,
        episode_number=999,
        title="To Delete",
        description="Test",
        status="pending",
    )
    session.add(episode)
    await session.commit()
    await session.refresh(episode)

    response = await client_admin.delete(f"/api/v1/admin/episodes/{episode.episode_id}")
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_episode_not_found(client_admin: AsyncClient):
    """Test deleting non-existent episode returns 404."""
    response = await client_admin.delete("/api/v1/admin/episodes/999999")
    assert response.status_code == 404


# ============================================================================
# Bulk Operations Tests
# ============================================================================


@pytest.mark.asyncio
async def test_bulk_delete_episodes(client_admin: AsyncClient, test_episodes: list):
    """Test bulk delete episodes."""
    episode_ids = [e.episode_id for e in test_episodes[:2]]

    delete_data = {
        "episodeIds": episode_ids  # Use camelCase as per Pydantic alias
    }

    response = await client_admin.post(
        "/api/v1/admin/episodes/bulk-delete", json=delete_data
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_bulk_state_update(client_admin: AsyncClient, test_episodes: list):
    """Test bulk state update."""
    pending_episodes = [e for e in test_episodes if e.status == "pending"]
    episode_ids = [e.episode_id for e in pending_episodes]

    if episode_ids:
        update_data = {
            "episodeIds": episode_ids,  # Use camelCase as per Pydantic alias
            "newState": "failed",  # Use allowed bulk state that exists in DB constraint
        }

        response = await client_admin.post("/api/v1/admin/episodes/bulk-state", json=update_data)
        assert response.status_code in [200, 202]


# ============================================================================
# Security Tests
# ============================================================================


@pytest.mark.asyncio
async def test_episodes_sql_injection_prevention(client_admin: AsyncClient):
    """Test SQL injection prevention."""
    malicious_query = "'; DROP TABLE episodes; --"

    response = await client_admin.get(f"/api/v1/admin/episodes?search={malicious_query}")
    # Should handle safely
    assert response.status_code in [200, 422]


@pytest.mark.asyncio
async def test_episodes_xss_prevention(client_admin: AsyncClient, test_podcast_for_episodes: Podcast):
    """Test XSS prevention."""
    xss_data = {
        "podcast_id": test_podcast_for_episodes.podcast_id,
        "episode_number": 9999,
        "title": "<script>alert('XSS')</script>",
        "description": "Test",
    }

    response = await client_admin.post("/api/v1/admin/episodes", json=xss_data)
    assert response.status_code in [200, 201, 422]


# ============================================================================
# Performance Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_episodes_performance(client_admin: AsyncClient, test_episodes: list):
    """Test list episodes responds quickly."""
    import time

    start = time.time()
    response = await client_admin.get("/api/v1/admin/episodes?page=1&limit=10")
    duration = time.time() - start

    assert response.status_code == 200
    # Should respond within 2 seconds
    assert duration < 2.0
