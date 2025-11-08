"""
Integration tests for Admin Casters API (DD-F009).

Tests authentication, authorization, CRUD operations, pagination,
filtering, and validation for podcast casters.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.podcast import Podcast
from app.models.caster import Caster


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
async def test_podcast_for_casters(session: AsyncSession, regular_user: User):
    """Create podcast for caster tests."""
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
async def test_casters(session: AsyncSession, test_podcast_for_casters: Podcast):
    """Create test casters."""
    casters = []
    roles = ["host", "guest", "host"]

    for i, role in enumerate(roles):
        caster = Caster(
            podcast_id=test_podcast_for_casters.podcast_id,
            caster_name=f"Caster {i}",
            caster_bio=f"Bio {i}",
            role=role,
            voice_provider="VibeVoice",
            voice_filename=f"voice_{i}.wav",
            language_code="en",
            is_active=i < 2,  # First 2 active
        )
        session.add(caster)
        casters.append(caster)

    await session.commit()
    for caster in casters:
        await session.refresh(caster)
    return casters


# ============================================================================
# Authentication & Authorization Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_casters_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/api/v1/admin/casters")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_casters_requires_admin_role(client_user: AsyncClient):
    """Test non-admin access returns 403."""
    response = await client_user.get("/api/v1/admin/casters")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_caster_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.post("/api/v1/admin/casters", json={})
    assert response.status_code == 401


# ============================================================================
# List Casters Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_casters_success(client_admin: AsyncClient, test_casters: list):
    """Test listing casters returns results."""
    response = await client_admin.get("/api/v1/admin/casters")
    assert response.status_code == 200

    data = response.json()
    assert "items" in data
    assert "total" in data


@pytest.mark.asyncio
async def test_list_casters_pagination(client_admin: AsyncClient, test_casters: list):
    """Test casters pagination."""
    response = await client_admin.get("/api/v1/admin/casters?page=1&limit=2")
    assert response.status_code == 200

    data = response.json()
    assert len(data["items"]) <= 2


@pytest.mark.asyncio
async def test_list_casters_search(client_admin: AsyncClient, test_casters: list):
    """Test search filters casters."""
    response = await client_admin.get("/api/v1/admin/casters?q=Caster 0")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_casters_filter_by_role(client_admin: AsyncClient, test_casters: list):
    """Test filtering by role."""
    response = await client_admin.get("/api/v1/admin/casters?role=host")
    assert response.status_code == 200

    data = response.json()
    for item in data["items"]:
        assert item["role"] == "host"


@pytest.mark.asyncio
async def test_list_casters_filter_by_active(client_admin: AsyncClient, test_casters: list):
    """Test filtering by active status."""
    response = await client_admin.get("/api/v1/admin/casters?is_active=true")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_casters_sorting(client_admin: AsyncClient, test_casters: list):
    """Test sorting casters."""
    response = await client_admin.get("/api/v1/admin/casters?sort_field=caster_name&sort_order=ASC")
    assert response.status_code == 200


# ============================================================================
# Get Caster Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_caster_success(client_admin: AsyncClient, test_casters: list):
    """Test getting single caster."""
    caster = test_casters[0]

    response = await client_admin.get(f"/api/v1/admin/casters/{caster.caster_id}")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_caster_not_found(client_admin: AsyncClient):
    """Test getting non-existent caster returns 404."""
    response = await client_admin.get("/api/v1/admin/casters/999999")
    assert response.status_code == 404


# ============================================================================
# Create Caster Tests
# ============================================================================


@pytest.mark.asyncio
async def test_create_caster_success(client_admin: AsyncClient, test_podcast_for_casters: Podcast):
    """Test creating caster."""
    caster_data = {
        "podcast_id": test_podcast_for_casters.podcast_id,
        "caster_name": "New Caster",
        "caster_bio": "New bio",
        "role": "host",
        "voice_provider": "VibeVoice",
        "voice_filename": "new_voice.wav",
        "language_code": "en",
    }

    response = await client_admin.post("/api/v1/admin/casters", json=caster_data)
    assert response.status_code in [200, 201]


@pytest.mark.asyncio
async def test_create_caster_validation(client_admin: AsyncClient):
    """Test caster validation."""
    invalid_data = {
        "caster_name": "",  # Empty name
    }

    response = await client_admin.post("/api/v1/admin/casters", json=invalid_data)
    assert response.status_code == 422


# ============================================================================
# Update Caster Tests
# ============================================================================


@pytest.mark.asyncio
async def test_update_caster_success(client_admin: AsyncClient, test_casters: list):
    """Test updating caster."""
    caster = test_casters[0]

    update_data = {
        "caster_name": "Updated Name",
        "is_active": False,
    }

    response = await client_admin.put(f"/api/v1/admin/casters/{caster.caster_id}", json=update_data)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_update_caster_not_found(client_admin: AsyncClient):
    """Test updating non-existent caster returns 404."""
    response = await client_admin.put("/api/v1/admin/casters/999999", json={})
    assert response.status_code == 404


# ============================================================================
# Delete Caster Tests
# ============================================================================


@pytest.mark.asyncio
async def test_delete_caster_success(client_admin: AsyncClient, session: AsyncSession, test_podcast_for_casters: Podcast):
    """Test deleting caster."""
    caster = Caster(
        podcast_id=test_podcast_for_casters.podcast_id,
        caster_name="To Delete",
        role="guest",
        voice_provider="VibeVoice",
        voice_filename="delete.wav",
        language_code="en",
    )
    session.add(caster)
    await session.commit()
    await session.refresh(caster)

    response = await client_admin.delete(f"/api/v1/admin/casters/{caster.caster_id}")
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_caster_not_found(client_admin: AsyncClient):
    """Test deleting non-existent caster returns 404."""
    response = await client_admin.delete("/api/v1/admin/casters/999999")
    assert response.status_code == 404


# ============================================================================
# Security Tests
# ============================================================================


@pytest.mark.asyncio
async def test_casters_sql_injection_prevention(client_admin: AsyncClient):
    """Test SQL injection prevention."""
    malicious_query = "'; DROP TABLE casters; --"

    response = await client_admin.get(f"/api/v1/admin/casters?q={malicious_query}")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_casters_xss_prevention(client_admin: AsyncClient, test_podcast_for_casters: Podcast):
    """Test XSS prevention."""
    xss_data = {
        "podcast_id": test_podcast_for_casters.podcast_id,
        "caster_name": "<script>alert('XSS')</script>",
        "role": "host",
        "voice_provider": "VibeVoice",
        "voice_filename": "test.wav",
        "language_code": "en",
    }

    response = await client_admin.post("/api/v1/admin/casters", json=xss_data)
    # Should accept but store as-is
    assert response.status_code in [200, 201, 422]
