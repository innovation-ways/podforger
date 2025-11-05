"""
Test suite for podcast management API endpoints.

Following TDD methodology - tests written FIRST before implementation.
These tests should FAIL initially (RED phase).
"""

import pytest
from httpx import AsyncClient
from io import BytesIO
from PIL import Image
from typing import Dict


@pytest.mark.asyncio
async def test_create_podcast_with_content_areas(client: AsyncClient, test_user_token: str):
    """Should create podcast with selected content areas"""
    podcast_data = {
        "title": "Test Podcast",
        "description": "A test podcast description",
        "language": "en",
        "target_duration_minutes": 20,
        "segment_mix": {
            "include_intro": True,
            "include_news": True,
            "include_topics": True,
            "include_outro": True
        },
        "episode_frequency": "weekly",
        "publication_schedule": {
            "day_of_week": 1,
            "time_of_day": "09:00"
        },
        "host_caster_id": 1,
        "guest_caster_ids": [2],
        "content_area_ids": [1, 2, 3],  # 3 content areas
        "status": "active"
    }

    response = await client.post(
        "/api/v1/podcasts",
        json=podcast_data,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 201
    data = response.json()

    assert data['title'] == "Test Podcast"
    assert len(data['content_areas']) == 3
    assert data['status'] == "active"
    assert 'podcast_id' in data


@pytest.mark.asyncio
async def test_create_podcast_validates_content_area_limits(client: AsyncClient, test_user_token: str):
    """Should reject podcast with more than 5 content areas"""
    podcast_data = {
        "title": "Test Podcast with Too Many Areas",
        "description": "Testing content area limits",
        "language": "en",
        "target_duration_minutes": 20,
        "segment_mix": {
            "include_intro": True,
            "include_news": True,
            "include_topics": True,
            "include_outro": True
        },
        "episode_frequency": "weekly",
        "host_caster_id": 1,
        "guest_caster_ids": [],
        "content_area_ids": [1, 2, 3, 4, 5, 6],  # 6 areas (invalid)
    }

    response = await client.post(
        "/api/v1/podcasts",
        json=podcast_data,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 422
    assert "between 1 and 5 content areas" in response.json()['detail'].lower()


@pytest.mark.asyncio
async def test_upload_podcast_cover_image(client: AsyncClient, test_user_token: str):
    """Should upload cover image and return URL"""
    # Create test image file
    img = Image.new('RGB', (1400, 1400), color='red')
    img_bytes = BytesIO()
    img.save(img_bytes, format='JPEG')
    img_bytes.seek(0)

    files = {"file": ("cover.jpg", img_bytes, "image/jpeg")}

    response = await client.post(
        "/api/v1/podcasts/upload-cover",
        files=files,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()

    assert 'url' in data
    assert data['url'].startswith('http') or data['url'].startswith('/uploads')


@pytest.mark.asyncio
async def test_upload_podcast_cover_rejects_invalid_type(client: AsyncClient, test_user_token: str):
    """Should reject non-image files"""
    files = {"file": ("test.txt", b"not an image", "text/plain")}

    response = await client.post(
        "/api/v1/podcasts/upload-cover",
        files=files,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 400
    assert "JPEG, PNG, or WebP" in response.json()['detail']


@pytest.mark.asyncio
async def test_upload_podcast_cover_rejects_large_files(client: AsyncClient, test_user_token: str):
    """Should reject files larger than 5MB"""
    # Create a file larger than 5MB (using a bytes buffer)
    large_file = b"x" * (6 * 1024 * 1024)  # 6MB
    files = {"file": ("large.jpg", large_file, "image/jpeg")}

    response = await client.post(
        "/api/v1/podcasts/upload-cover",
        files=files,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 400
    assert "5MB" in response.json()['detail']


@pytest.mark.asyncio
async def test_toggle_podcast_status(client: AsyncClient, test_user_token: str, test_podcast: Dict):
    """Should toggle podcast between active and archived"""
    podcast_id = test_podcast['podcast_id']

    # Archive
    response = await client.patch(
        f"/api/v1/podcasts/{podcast_id}/status",
        json={"status": "archived"},
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    assert response.json()['status'] == "archived"
    assert response.json()['archived_at'] is not None

    # Reactivate
    response = await client.patch(
        f"/api/v1/podcasts/{podcast_id}/status",
        json={"status": "active"},
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    assert response.json()['status'] == "active"
    assert response.json()['archived_at'] is None


@pytest.mark.asyncio
async def test_get_podcasts_filters_by_status(client: AsyncClient, test_user_token: str):
    """Should filter podcasts by status"""
    # Get all podcasts
    response = await client.get(
        "/api/v1/podcasts",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 200
    all_podcasts = response.json()

    # Get only active podcasts
    response = await client.get(
        "/api/v1/podcasts?status=active",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 200
    active_podcasts = response.json()
    assert all(p['status'] == 'active' for p in active_podcasts)

    # Get only archived podcasts
    response = await client.get(
        "/api/v1/podcasts?status=archived",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 200
    archived_podcasts = response.json()
    assert all(p['status'] == 'archived' for p in archived_podcasts)


@pytest.mark.asyncio
async def test_get_podcast_details_includes_statistics(client: AsyncClient, test_user_token: str, test_podcast: Dict):
    """Should return podcast with episode statistics"""
    podcast_id = test_podcast['podcast_id']

    response = await client.get(
        f"/api/v1/podcasts/{podcast_id}",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()

    assert data['podcast_id'] == podcast_id
    assert 'episode_stats' in data
    assert 'total' in data['episode_stats']
    assert 'published' in data['episode_stats']
    assert 'draft' in data['episode_stats']
    assert 'generating' in data['episode_stats']


@pytest.mark.asyncio
async def test_update_podcast(client: AsyncClient, test_user_token: str, test_podcast: Dict):
    """Should update existing podcast"""
    podcast_id = test_podcast['podcast_id']

    update_data = {
        "title": "Updated Podcast Title",
        "description": "Updated description",
        "target_duration_minutes": 30,
        "content_area_ids": [2, 3, 4]  # Change content areas
    }

    response = await client.put(
        f"/api/v1/podcasts/{podcast_id}",
        json=update_data,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 200
    data = response.json()

    assert data['title'] == "Updated Podcast Title"
    assert data['description'] == "Updated description"
    assert data['target_duration_minutes'] == 30
    assert len(data['content_areas']) == 3


@pytest.mark.asyncio
async def test_delete_podcast(client: AsyncClient, test_user_token: str, test_podcast: Dict):
    """Should delete podcast (cascades to episodes, segments, etc.)"""
    podcast_id = test_podcast['podcast_id']

    response = await client.delete(
        f"/api/v1/podcasts/{podcast_id}",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 204

    # Verify it's deleted
    response = await client.get(
        f"/api/v1/podcasts/{podcast_id}",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_podcast_validates_unique_title(client: AsyncClient, test_user_token: str, test_podcast: Dict):
    """Should reject duplicate podcast titles for the same user"""
    podcast_data = {
        "title": test_podcast['title'],  # Use existing title
        "description": "Duplicate title test",
        "language": "en",
        "target_duration_minutes": 20,
        "segment_mix": {
            "include_intro": True,
            "include_news": True,
            "include_topics": True,
            "include_outro": True
        },
        "episode_frequency": "weekly",
        "host_caster_id": 1,
        "guest_caster_ids": [],
        "content_area_ids": [1],
    }

    response = await client.post(
        "/api/v1/podcasts",
        json=podcast_data,
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code == 422
    assert "already have a podcast with this title" in response.json()['detail'].lower()


@pytest.mark.asyncio
async def test_get_podcast_requires_ownership(client: AsyncClient, test_user_token: str, other_user_token: str, test_podcast: Dict):
    """Should only allow podcast owner to access their podcasts"""
    podcast_id = test_podcast['podcast_id']

    # Owner can access
    response = await client.get(
        f"/api/v1/podcasts/{podcast_id}",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )
    assert response.status_code == 200

    # Other user cannot access
    response = await client.get(
        f"/api/v1/podcasts/{podcast_id}",
        headers={"Authorization": f"Bearer {other_user_token}"}
    )
    assert response.status_code == 404  # Returns 404 to not reveal existence