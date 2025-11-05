"""Tests for content areas API endpoints"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_content_areas_success(client: AsyncClient):
    """Should return list of all content areas"""
    response = await client.get("/api/content-areas")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 6  # From seed data

    # Verify first content area structure
    first_area = data[0]
    assert "content_area_id" in first_area
    assert "name" in first_area
    assert "slug" in first_area
    assert "description" in first_area
    assert "icon_name" in first_area
    assert first_area["is_active"] is True


@pytest.mark.asyncio
async def test_list_content_areas_filters_inactive(client: AsyncClient):
    """Should only return active content areas by default"""
    response = await client.get("/api/content-areas")

    assert response.status_code == 200
    data = response.json()
    assert all(area["is_active"] is True for area in data)
