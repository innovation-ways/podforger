"""
Integration tests for Admin Episodes API endpoints.

Tests cover:
- GET /api/v1/admin/episodes - List episodes with pagination and filtering
- GET /api/v1/admin/episodes/{id} - Get single episode details
- DELETE /api/v1/admin/episodes/{id} - Delete episode

Tests follow TDD principles with RED-GREEN-REFACTOR workflow.
Tests require database access and use test database transactions.
"""

from datetime import datetime, timezone
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from fastapi import FastAPI, status
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from passlib.context import CryptContext

from backend.app.main import app
from backend.app.core.database import get_db
from backend.app.models.user import User
from backend.app.models.podcast import Podcast
from backend.app.models.episode import Episode
from backend.app.auth import current_active_user


# ============================================================================
# Test Fixtures
# ============================================================================

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


@pytest_asyncio.fixture
async def admin_user(test_db: AsyncSession) -> User:
    """Create an admin user for testing."""
    user = User(
        email="admin@test.com",
        hashed_password=pwd_context.hash("admin123"),
        first_name="Admin",
        last_name="User",
        role="admin",
        is_active=True,
        is_verified=True,
        is_superuser=True,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest_asyncio.fixture
async def regular_user(test_db: AsyncSession) -> User:
    """Create a regular user for testing."""
    user = User(
        email="user@test.com",
        hashed_password=pwd_context.hash("user123"),
        first_name="Regular",
        last_name="User",
        role="user",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_podcast(test_db: AsyncSession, admin_user: User) -> Podcast:
    """Create a test podcast for episodes."""
    podcast = Podcast(
        user_id=admin_user.user_id,
        title="Test Podcast",
        description="A test podcast for episodes",
        language="en",
    )
    test_db.add(podcast)
    await test_db.commit()
    await test_db.refresh(podcast)
    return podcast


@pytest_asyncio.fixture
async def test_episodes(test_db: AsyncSession, test_podcast: Podcast) -> list[Episode]:
    """Create multiple test episodes for testing pagination and filtering."""
    episodes = []

    for i in range(1, 6):  # Create 5 episodes
        episode = Episode(
            podcast_id=test_podcast.podcast_id,
            episode_number=i,
            title=f"Episode {i}",
            description=f"Description for episode {i}",
            status="completed" if i % 2 == 0 else "pending",
            audio_duration_seconds=300 + (i * 60),
            audio_file_size_bytes=1024000 * i,
        )
        test_db.add(episode)
        episodes.append(episode)

    await test_db.commit()
    for episode in episodes:
        await test_db.refresh(episode)

    return episodes


@pytest_asyncio.fixture
async def single_episode(test_db: AsyncSession, test_podcast: Podcast) -> Episode:
    """Create a single test episode for detail/delete tests."""
    episode = Episode(
        podcast_id=test_podcast.podcast_id,
        episode_number=10,
        title="Single Test Episode",
        description="Episode for individual testing",
        status="pending",
    )
    test_db.add(episode)
    await test_db.commit()
    await test_db.refresh(episode)
    return episode


@pytest_asyncio.fixture
async def client(test_db: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create test client with database session override."""

    async def override_get_db():
        yield test_db

    # Mock authentication
    def override_current_user():
        return None

    app.dependency_overrides[get_db] = override_get_db
    # Don't override current_active_user here - we'll test auth in tests

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


def create_auth_token_headers(user: User) -> dict:
    """Create authorization headers for testing."""
    from jose import jwt
    from backend.app.core.config import settings

    token_data = {
        "sub": str(user.user_id),
        "email": user.email,
        "exp": datetime.now(timezone.utc).timestamp() + 3600,
    }
    token = jwt.encode(token_data, settings.SECRET_KEY, algorithm="HS256")
    return {"Authorization": f"Bearer {token}"}


# ============================================================================
# Authentication Tests
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.integration
async def test_list_episodes_requires_authentication(
    client: AsyncClient,
    test_db: AsyncSession
):
    """
    🔴 RED: Test that listing episodes requires authentication.
    Should return 401 when no authentication token provided.
    """
    response = await client.get("/api/v1/admin/episodes")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio
@pytest.mark.integration
async def test_list_episodes_requires_admin_role(
    client: AsyncClient,
    test_db: AsyncSession,
    regular_user: User
):
    """
    🔴 RED: Test that listing episodes requires admin role.
    Should return 403 when user is not admin.
    """
    # Override current_active_user to return regular user
    def override_current_user():
        return regular_user

    app.dependency_overrides[current_active_user] = override_current_user

    headers = create_auth_token_headers(regular_user)
    response = await client.get("/api/v1/admin/episodes", headers=headers)

    # Clean up override
    del app.dependency_overrides[current_active_user]

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert "admin" in response.json()["detail"].lower()


@pytest.mark.asyncio
@pytest.mark.integration
async def test_get_episode_by_id_requires_authentication(
    client: AsyncClient,
    test_db: AsyncSession,
    single_episode: Episode
):
    """Test that getting episode by ID requires authentication."""
    response = await client.get(f"/api/v1/admin/episodes/{single_episode.episode_id}")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio
@pytest.mark.integration
async def test_delete_episode_requires_authentication(
    client: AsyncClient,
    test_db: AsyncSession,
    single_episode: Episode
):
    """Test that deleting episode requires authentication."""
    response = await client.delete(f"/api/v1/admin/episodes/{single_episode.episode_id}")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# List Episodes Tests
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.integration
async def test_list_episodes_empty_list(
    client: AsyncClient,
    test_db: AsyncSession,
    admin_user: User
):
    """
    🟢 GREEN: Test that listing episodes returns empty array when no episodes exist.
    """
    def override_current_user():
        return admin_user

    app.dependency_overrides[current_active_user] = override_current_user

    headers = create_auth_token_headers(admin_user)
    response = await client.get("/api/v1/admin/episodes", headers=headers)

    del app.dependency_overrides[current_active_user]

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] == 0
    assert data["items"] == []


@pytest.mark.asyncio
@pytest.mark.integration
async def test_list_episodes_returns_all_episodes(
    client: AsyncClient,
    test_db: AsyncSession,
    admin_user: User,
    test_episodes: list[Episode]
):
    """
    🟢 GREEN: Test that listing episodes returns all episodes with correct format.
    """
    def override_current_user():
        return admin_user

    app.dependency_overrides[current_active_user] = override_current_user

    headers = create_auth_token_headers(admin_user)
    response = await client.get("/api/v1/admin/episodes", headers=headers)

    del app.dependency_overrides[current_active_user]

    assert response.status_code == status.HTTP_200_OK
    data = response.json()

    assert "items" in data
    assert "total" in data
    assert data["total"] == 5
    assert len(data["items"]) == 5

    # Verify first episode has all required fields
    first_episode = data["items"][0]
    assert "id" in first_episode
    assert "episode_id" in first_episode
    assert "podcast_id" in first_episode
    assert "episode_number" in first_episode
    assert "title" in first_episode
    assert "status" in first_episode
    assert "created_at" in first_episode
    assert "updated_at" in first_episode


@pytest.mark.asyncio
@pytest.mark.integration
async def test_list_episodes_pagination_works(
    client: AsyncClient,
    test_db: AsyncSession,
    admin_user: User,
    test_episodes: list[Episode]
):
    """
    🔵 REFACTOR: Test that pagination works correctly with 1-indexed pages.
    """
    def override_current_user():
        return admin_user

    app.dependency_overrides[current_active_user] = override_current_user
    headers = create_auth_token_headers(admin_user)

    # Get first page (limit=2)
    response1 = await client.get("/api/v1/admin/episodes?page=1&limit=2", headers=headers)
    assert response1.status_code == status.HTTP_200_OK
    page1 = response1.json()
    assert len(page1["items"]) == 2
    assert page1["total"] == 5

    # Get second page
    response2 = await client.get("/api/v1/admin/episodes?page=2&limit=2", headers=headers)
    assert response2.status_code == status.HTTP_200_OK
    page2 = response2.json()
    assert len(page2["items"]) == 2
    assert page2["total"] == 5

    # Get third page (should have 1 episode)
    response3 = await client.get("/api/v1/admin/episodes?page=3&limit=2", headers=headers)
    assert response3.status_code == status.HTTP_200_OK
    page3 = response3.json()
    assert len(page3["items"]) == 1
    assert page3["total"] == 5

    # Verify pages have different episodes
    page1_ids = {item["id"] for item in page1["items"]}
    page2_ids = {item["id"] for item in page2["items"]}
    assert page1_ids.isdisjoint(page2_ids)

    del app.dependency_overrides[current_active_user]


@pytest.mark.asyncio
@pytest.mark.integration
async def test_list_episodes_filter_by_podcast(
    client: AsyncClient,
    test_db: AsyncSession,
    admin_user: User,
    test_episodes: list[Episode],
    test_podcast: Podcast
):
    """Test filtering episodes by podcast_id."""
    def override_current_user():
        return admin_user

    app.dependency_overrides[current_active_user] = override_current_user
    headers = create_auth_token_headers(admin_user)

    response = await client.get(
        f"/api/v1/admin/episodes?podcast_id={test_podcast.podcast_id}",
        headers=headers
    )

    del app.dependency_overrides[current_active_user]

    assert response.status_code == status.HTTP_200_OK
    data = response.json()

    # All returned episodes should belong to the test podcast
    for episode in data["items"]:
        assert episode["podcast_id"] == test_podcast.podcast_id


@pytest.mark.asyncio
@pytest.mark.integration
async def test_list_episodes_filter_by_status(
    client: AsyncClient,
    test_db: AsyncSession,
    admin_user: User,
    test_episodes: list[Episode]
):
    """Test filtering episodes by status."""
    def override_current_user():
        return admin_user

    app.dependency_overrides[current_active_user] = override_current_user
    headers = create_auth_token_headers(admin_user)

    response = await client.get("/api/v1/admin/episodes?status=completed", headers=headers)

    del app.dependency_overrides[current_active_user]

    assert response.status_code == status.HTTP_200_OK
    data = response.json()

    # All returned episodes should have 'completed' status
    for episode in data["items"]:
        assert episode["status"] == "completed"

    # Should have 2 completed episodes (even numbered ones)
    assert data["total"] == 2


@pytest.mark.asyncio
@pytest.mark.integration
async def test_list_episodes_sorting(
    client: AsyncClient,
    test_db: AsyncSession,
    admin_user: User,
    test_episodes: list[Episode]
):
    """Test sorting episodes by different fields."""
    def override_current_user():
        return admin_user

    app.dependency_overrides[current_active_user] = override_current_user
    headers = create_auth_token_headers(admin_user)

    # Test descending sort (default)
    response_desc = await client.get(
        "/api/v1/admin/episodes?sort_field=episode_number&sort_order=DESC",
        headers=headers
    )
    assert response_desc.status_code == status.HTTP_200_OK
    desc_data = response_desc.json()
    episode_numbers_desc = [item["episode_number"] for item in desc_data["items"]]
    assert episode_numbers_desc == sorted(episode_numbers_desc, reverse=True)

    # Test ascending sort
    response_asc = await client.get(
        "/api/v1/admin/episodes?sort_field=episode_number&sort_order=ASC",
        headers=headers
    )
    assert response_asc.status_code == status.HTTP_200_OK
    asc_data = response_asc.json()
    episode_numbers_asc = [item["episode_number"] for item in asc_data["items"]]
    assert episode_numbers_asc == sorted(episode_numbers_asc)

    del app.dependency_overrides[current_active_user]


# ============================================================================
# Get Episode by ID Tests
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.integration
async def test_get_episode_by_id_success(
    client: AsyncClient,
    test_db: AsyncSession,
    admin_user: User,
    single_episode: Episode
):
    """Test getting a single episode by ID returns complete data."""
    def override_current_user():
        return admin_user

    app.dependency_overrides[current_active_user] = override_current_user
    headers = create_auth_token_headers(admin_user)

    response = await client.get(
        f"/api/v1/admin/episodes/{single_episode.episode_id}",
        headers=headers
    )

    del app.dependency_overrides[current_active_user]

    assert response.status_code == status.HTTP_200_OK
    data = response.json()

    assert data["id"] == single_episode.episode_id
    assert data["episode_id"] == single_episode.episode_id
    assert data["episode_number"] == single_episode.episode_number
    assert data["title"] == single_episode.title
    assert data["description"] == single_episode.description
    assert data["status"] == single_episode.status


@pytest.mark.asyncio
@pytest.mark.integration
async def test_get_episode_by_id_not_found(
    client: AsyncClient,
    test_db: AsyncSession,
    admin_user: User
):
    """Test getting non-existent episode returns 404."""
    def override_current_user():
        return admin_user

    app.dependency_overrides[current_active_user] = override_current_user
    headers = create_auth_token_headers(admin_user)

    response = await client.get("/api/v1/admin/episodes/99999", headers=headers)

    del app.dependency_overrides[current_active_user]

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "not found" in response.json()["detail"].lower()


# ============================================================================
# Delete Episode Tests
# ============================================================================


@pytest.mark.asyncio
@pytest.mark.integration
async def test_delete_episode_success(
    client: AsyncClient,
    test_db: AsyncSession,
    admin_user: User,
    single_episode: Episode
):
    """Test deleting an episode removes it from database."""
    def override_current_user():
        return admin_user

    app.dependency_overrides[current_active_user] = override_current_user
    headers = create_auth_token_headers(admin_user)

    episode_id = single_episode.episode_id

    # Delete episode
    response = await client.delete(f"/api/v1/admin/episodes/{episode_id}", headers=headers)

    assert response.status_code == status.HTTP_204_NO_CONTENT

    # Verify episode is gone
    stmt = select(Episode).where(Episode.episode_id == episode_id)
    result = await test_db.execute(stmt)
    deleted_episode = result.scalar_one_or_none()

    assert deleted_episode is None

    del app.dependency_overrides[current_active_user]


@pytest.mark.asyncio
@pytest.mark.integration
async def test_delete_episode_not_found(
    client: AsyncClient,
    test_db: AsyncSession,
    admin_user: User
):
    """Test deleting non-existent episode returns 404."""
    def override_current_user():
        return admin_user

    app.dependency_overrides[current_active_user] = override_current_user
    headers = create_auth_token_headers(admin_user)

    response = await client.delete("/api/v1/admin/episodes/99999", headers=headers)

    del app.dependency_overrides[current_active_user]

    assert response.status_code == status.HTTP_404_NOT_FOUND
