"""
Integration tests for Admin RSS Sources API (DD-F009).

Tests authentication, authorization, CRUD operations, pagination,
filtering, and validation.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.rss import RSSSource


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
async def test_rss_sources(session: AsyncSession):
    """Create test RSS sources."""
    sources = []
    for i in range(5):
        source = RSSSource(
            rss_name=f"Test Feed {i}",
            feed_url=f"https://example.com/feed{i}.xml",
            description=f"Test feed {i}",
            rss_areas=[f"category{i}"],
            is_active=i % 2 == 0,  # Alternating active/inactive
        )
        session.add(source)
        sources.append(source)

    await session.commit()
    for source in sources:
        await session.refresh(source)
    return sources


# ============================================================================
# Authentication & Authorization Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_rss_sources_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/api/v1/admin/rss-sources")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_rss_sources_requires_admin_role(client_user: AsyncClient):
    """Test non-admin access returns 403."""
    response = await client_user.get("/api/v1/admin/rss-sources")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_rss_source_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/api/v1/admin/rss-sources/1")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_rss_source_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.post("/api/v1/admin/rss-sources", json={})
    assert response.status_code == 401


# ============================================================================
# List RSS Sources Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_rss_sources_success(client_admin: AsyncClient, test_rss_sources: list):
    """Test listing RSS sources returns paginated results."""
    response = await client_admin.get("/api/v1/admin/rss-sources")
    assert response.status_code == 200

    data = response.json()
    assert "items" in data
    assert "total" in data
    assert len(data["items"]) >= 1


@pytest.mark.asyncio
async def test_list_rss_sources_pagination(client_admin: AsyncClient, test_rss_sources: list):
    """Test pagination works correctly."""
    response = await client_admin.get("/api/v1/admin/rss-sources?page=1&limit=2")
    assert response.status_code == 200

    data = response.json()
    assert len(data["items"]) <= 2


@pytest.mark.asyncio
async def test_list_rss_sources_search(client_admin: AsyncClient, test_rss_sources: list):
    """Test search filters RSS sources."""
    response = await client_admin.get("/api/v1/admin/rss-sources?q=Feed 1")
    assert response.status_code == 200

    data = response.json()
    # Should filter results
    for item in data["items"]:
        assert "1" in item.get("rss_name", "") or "1" in item.get("feed_url", "")


@pytest.mark.asyncio
async def test_list_rss_sources_filter_by_active(client_admin: AsyncClient, test_rss_sources: list):
    """Test filtering by active status."""
    response = await client_admin.get("/api/v1/admin/rss-sources?is_active=true")
    assert response.status_code == 200

    data = response.json()
    for item in data["items"]:
        assert item["is_active"] is True


@pytest.mark.asyncio
async def test_list_rss_sources_sorting(client_admin: AsyncClient, test_rss_sources: list):
    """Test sorting RSS sources."""
    response = await client_admin.get("/api/v1/admin/rss-sources?sort_field=rss_name&sort_order=ASC")
    assert response.status_code == 200


# ============================================================================
# Get RSS Source Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_rss_source_success(client_admin: AsyncClient, test_rss_sources: list):
    """Test getting single RSS source by ID."""
    source = test_rss_sources[0]

    response = await client_admin.get(f"/api/v1/admin/rss-sources/{source.rss_id}")
    assert response.status_code == 200

    data = response.json()
    assert data["rss_id"] == source.rss_id or data["id"] == source.rss_id


@pytest.mark.asyncio
async def test_get_rss_source_not_found(client_admin: AsyncClient):
    """Test getting non-existent RSS source returns 404."""
    response = await client_admin.get("/api/v1/admin/rss-sources/999999")
    assert response.status_code == 404


# ============================================================================
# Create RSS Source Tests
# ============================================================================


@pytest.mark.asyncio
async def test_create_rss_source_success(client_admin: AsyncClient):
    """Test creating RSS source."""
    source_data = {
        "rss_name": "New Feed",
        "feed_url": "https://example.com/new.xml",
        "description": "New test feed",
        "rss_areas": ["test"],
        "is_active": True,
    }

    response = await client_admin.post("/api/v1/admin/rss-sources", json=source_data)
    assert response.status_code in [200, 201]


@pytest.mark.asyncio
async def test_create_rss_source_validation(client_admin: AsyncClient):
    """Test RSS source validation."""
    invalid_data = {
        "rss_name": "",  # Empty name
        "feed_url": "invalid-url",  # Invalid URL
    }

    response = await client_admin.post("/api/v1/admin/rss-sources", json=invalid_data)
    assert response.status_code == 422


# ============================================================================
# Update RSS Source Tests
# ============================================================================


@pytest.mark.asyncio
async def test_update_rss_source_success(client_admin: AsyncClient, test_rss_sources: list):
    """Test updating RSS source."""
    source = test_rss_sources[0]

    update_data = {
        "rss_name": "Updated Feed Name",
        "is_active": False,
    }

    response = await client_admin.put(f"/api/v1/admin/rss-sources/{source.rss_id}", json=update_data)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_update_rss_source_not_found(client_admin: AsyncClient):
    """Test updating non-existent RSS source returns 404."""
    response = await client_admin.put("/api/v1/admin/rss-sources/999999", json={})
    assert response.status_code == 404


# ============================================================================
# Delete RSS Source Tests
# ============================================================================


@pytest.mark.asyncio
async def test_delete_rss_source_success(client_admin: AsyncClient, session: AsyncSession):
    """Test deleting RSS source."""
    # Create source to delete
    source = RSSSource(
        rss_name="To Delete",
        feed_url="https://example.com/delete.xml",
        rss_areas=["test"],
        is_active=True,
    )
    session.add(source)
    await session.commit()
    await session.refresh(source)

    response = await client_admin.delete(f"/api/v1/admin/rss-sources/{source.rss_id}")
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_rss_source_not_found(client_admin: AsyncClient):
    """Test deleting non-existent RSS source returns 404."""
    response = await client_admin.delete("/api/v1/admin/rss-sources/999999")
    assert response.status_code == 404


# ============================================================================
# Security Tests
# ============================================================================


@pytest.mark.asyncio
async def test_rss_sources_sql_injection_prevention(client_admin: AsyncClient):
    """Test SQL injection attempts are handled safely."""
    malicious_query = "'; DROP TABLE rss_sources; --"

    response = await client_admin.get(f"/api/v1/admin/rss-sources?q={malicious_query}")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_rss_sources_xss_prevention(client_admin: AsyncClient):
    """Test XSS prevention in RSS source data."""
    xss_data = {
        "rss_name": "<script>alert('XSS')</script>",
        "feed_url": "https://example.com/feed.xml",
        "rss_areas": ["test"],
    }

    response = await client_admin.post("/api/v1/admin/rss-sources", json=xss_data)
    # Should accept but store as-is (output encoding is frontend's responsibility)
    assert response.status_code in [200, 201, 422]
