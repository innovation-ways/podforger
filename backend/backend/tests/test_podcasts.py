"""Tests for podcasts API endpoints"""
import pytest
from httpx import AsyncClient
from app.models.user import User


@pytest.mark.asyncio
async def test_create_podcast_success(
    client: AsyncClient,
    test_user: User,
    test_user_token: str
):
    """Should create a new podcast with valid data"""
    payload = {
        "title": "My Tech Podcast",
        "description": "A podcast about technology",
        "language": "en",
        "target_duration_minutes": 30,
        "episode_frequency": "weekly",
        "host_caster_id": 1,
        "guest_caster_ids": [],
        "content_area_ids": [1, 2],  # Tech & AI, Gardening
        "segment_mix": {
            "include_intro": True,
            "include_news": True,
            "include_topics": True,
            "include_outro": True
        }
    }

    response = await client.post(
        "/api/podcasts",
        json=payload,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == payload["title"]
    assert data["user_id"] == test_user.user_id
    assert data["status"] == "active"
    assert "podcast_id" in data
    assert len(data["content_areas"]) == 2


@pytest.mark.asyncio
async def test_create_podcast_requires_auth(client: AsyncClient):
    """Should reject podcast creation without authentication"""
    payload = {
        "title": "My Podcast",
        "description": "Test podcast",
        "language": "en",
        "target_duration_minutes": 30,
        "episode_frequency": "weekly",
        "host_caster_id": 1,
        "content_area_ids": [1]
    }

    response = await client.post("/api/podcasts", json=payload)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_podcast_validates_required_fields(
    client: AsyncClient,
    test_user_token: str
):
    """Should validate required fields"""
    payload = {
        "title": "My Podcast"
        # Missing required fields
    }

    response = await client.post(
        "/api/podcasts",
        json=payload,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_podcasts_for_user(
    client: AsyncClient,
    test_user_token: str,
    test_podcast
):
    """Should list all podcasts for authenticated user"""
    response = await client.get(
        "/api/podcasts",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["title"] == "Test Podcast"


@pytest.mark.asyncio
async def test_get_podcast_by_id(
    client: AsyncClient,
    test_user_token: str,
    test_podcast
):
    """Should retrieve specific podcast by ID"""
    response = await client.get(
        f"/api/podcasts/{test_podcast.podcast_id}",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["podcast_id"] == test_podcast.podcast_id
    assert data["title"] == "Test Podcast"
    assert "content_areas" in data


@pytest.mark.asyncio
async def test_update_podcast_success(
    client: AsyncClient,
    test_user_token: str,
    test_podcast
):
    """Should update podcast details"""
    payload = {
        "title": "Updated Podcast Title",
        "description": "Updated description",
        "target_duration_minutes": 25
    }

    response = await client.patch(
        f"/api/podcasts/{test_podcast.podcast_id}",
        json=payload,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Podcast Title"
    assert data["target_duration_minutes"] == 25


@pytest.mark.asyncio
async def test_archive_podcast(
    client: AsyncClient,
    test_user_token: str,
    test_podcast
):
    """Should archive podcast"""
    response = await client.post(
        f"/api/podcasts/{test_podcast.podcast_id}/archive",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "archived"
    assert data["archived_at"] is not None


@pytest.mark.asyncio
async def test_delete_podcast(
    client: AsyncClient,
    test_user_token: str,
    test_podcast
):
    """Should delete podcast"""
    response = await client.delete(
        f"/api/podcasts/{test_podcast.podcast_id}",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 204

    # Verify deletion
    get_response = await client.get(
        f"/api/podcasts/{test_podcast.podcast_id}",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert get_response.status_code == 404
