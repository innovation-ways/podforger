"""
Integration tests for admin episodes API parameter fix.

Tests verify that the episodes endpoint accepts the correct query parameters:
- limit (not page_size)
- sort_field (not sort_by)
- sort_order (uppercase ASC/DESC)

This fixes the 422 Unprocessable Entity error when the frontend
data provider sends these parameters.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.user import User


@pytest.mark.asyncio
async def test_episodes_list_accepts_limit_parameter(
    client: AsyncClient,
    admin_headers: dict,
    session: AsyncSession,
    test_user: User,
    test_podcast: Podcast,
):
    """Test that episodes endpoint accepts 'limit' parameter (not 'page_size')"""
    # Create a test episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status="completed",
    )
    session.add(episode)
    await session.commit()

    # Make request with 'limit' parameter
    response = await client.get(
        "/api/v1/admin/episodes",
        params={
            "page": 1,
            "limit": 10,  # Should accept 'limit'
            "sort_field": "episode_number",
            "sort_order": "DESC",
        },
        headers=admin_headers,
    )

    # Should succeed (not 422)
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data


@pytest.mark.asyncio
async def test_episodes_list_accepts_sort_field_parameter(
    client: AsyncClient,
    admin_headers: dict,
    session: AsyncSession,
    test_user: User,
    test_podcast: Podcast,
):
    """Test that episodes endpoint accepts 'sort_field' parameter (not 'sort_by')"""
    # Create a test episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status="completed",
    )
    session.add(episode)
    await session.commit()

    # Make request with 'sort_field' parameter
    response = await client.get(
        "/api/v1/admin/episodes",
        params={
            "page": 1,
            "limit": 10,
            "sort_field": "episode_number",  # Should accept 'sort_field'
            "sort_order": "DESC",
        },
        headers=admin_headers,
    )

    # Should succeed (not 422)
    assert response.status_code == 200
    data = response.json()
    assert "data" in data


@pytest.mark.asyncio
async def test_episodes_list_accepts_uppercase_sort_order(
    client: AsyncClient,
    admin_headers: dict,
    session: AsyncSession,
    test_user: User,
    test_podcast: Podcast,
):
    """Test that episodes endpoint accepts uppercase 'ASC'/'DESC' sort_order"""
    # Create a test episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status="completed",
    )
    session.add(episode)
    await session.commit()

    # Test uppercase ASC
    response = await client.get(
        "/api/v1/admin/episodes",
        params={
            "page": 1,
            "limit": 10,
            "sort_field": "episode_number",
            "sort_order": "ASC",  # Uppercase should work
        },
        headers=admin_headers,
    )
    assert response.status_code == 200

    # Test uppercase DESC
    response = await client.get(
        "/api/v1/admin/episodes",
        params={
            "page": 1,
            "limit": 10,
            "sort_field": "episode_number",
            "sort_order": "DESC",  # Uppercase should work
        },
        headers=admin_headers,
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_episodes_list_rejects_lowercase_sort_order(
    client: AsyncClient,
    admin_headers: dict,
    session: AsyncSession,
    test_user: User,
    test_podcast: Podcast,
):
    """Test that episodes endpoint rejects lowercase 'asc'/'desc' sort_order"""
    # Create a test episode
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=1,
        title="Test Episode",
        status="completed",
    )
    session.add(episode)
    await session.commit()

    # Test lowercase should fail validation
    response = await client.get(
        "/api/v1/admin/episodes",
        params={
            "page": 1,
            "limit": 10,
            "sort_field": "episode_number",
            "sort_order": "desc",  # Lowercase should be rejected
        },
        headers=admin_headers,
    )

    # Should get 422 Unprocessable Entity
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_episodes_list_with_all_correct_parameters(
    client: AsyncClient,
    admin_headers: dict,
    session: AsyncSession,
    test_user: User,
    test_podcast: Podcast,
):
    """Test full episodes list request with all correct parameters"""
    # Create multiple test episodes
    for i in range(5):
        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=i + 1,
            title=f"Test Episode {i + 1}",
            status="completed",
        )
        session.add(episode)
    await session.commit()

    # Make request with all correct parameters
    response = await client.get(
        "/api/v1/admin/episodes",
        params={
            "page": 1,
            "limit": 25,
            "sort_field": "episode_number",
            "sort_order": "DESC",
            "podcast_id": test_podcast.podcast_id,  # Optional filter
        },
        headers=admin_headers,
    )

    # Should succeed
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data
    assert data["total"] == 5
    assert len(data["data"]) == 5

    # Verify descending order
    episode_numbers = [item["episodeNumber"] for item in data["data"]]
    assert episode_numbers == [5, 4, 3, 2, 1]


@pytest.mark.asyncio
async def test_episodes_list_pagination_with_limit(
    client: AsyncClient,
    admin_headers: dict,
    session: AsyncSession,
    test_user: User,
    test_podcast: Podcast,
):
    """Test that pagination works correctly with 'limit' parameter"""
    # Create 15 test episodes
    for i in range(15):
        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=i + 1,
            title=f"Test Episode {i + 1}",
            status="completed",
        )
        session.add(episode)
    await session.commit()

    # Page 1 with limit 10
    response = await client.get(
        "/api/v1/admin/episodes",
        params={
            "page": 1,
            "limit": 10,
            "sort_field": "episode_number",
            "sort_order": "ASC",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 10
    assert data["total"] == 15

    # Page 2 with limit 10
    response = await client.get(
        "/api/v1/admin/episodes",
        params={
            "page": 2,
            "limit": 10,
            "sort_field": "episode_number",
            "sort_order": "ASC",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 5  # Remaining episodes
    assert data["total"] == 15
