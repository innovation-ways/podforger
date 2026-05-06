"""
Test suite for content areas API endpoints.

Following TDD methodology - tests written FIRST before implementation.
These tests should FAIL initially (RED phase).
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_content_areas_returns_active_areas(client: AsyncClient):
    """Should return only active content areas ordered by display_order"""
    response = await client.get("/api/v1/content-areas")

    assert response.status_code == 200
    data = response.json()

    assert len(data) > 0
    assert all(area["is_active"] for area in data)
    # Verify ordering by display_order
    if len(data) > 1:
        assert data[0]["display_order"] <= data[1]["display_order"]


@pytest.mark.asyncio
async def test_get_content_area_by_id(client: AsyncClient):
    """Should return single content area by ID"""
    response = await client.get("/api/v1/content-areas/1")

    assert response.status_code == 200
    data = response.json()

    assert data["content_area_id"] == 1
    assert "name" in data
    assert "slug" in data
    assert "description" in data
    assert "icon_name" in data
    assert "display_order" in data
    assert "is_active" in data


@pytest.mark.asyncio
async def test_get_content_area_not_found(client: AsyncClient):
    """Should return 404 for non-existent content area"""
    response = await client.get("/api/v1/content-areas/999999")

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()
