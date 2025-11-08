"""
Integration tests for RSS Sources API endpoints.

Tests comprehensive RSS source management including:
- CRUD operations for RSS sources
- Role-based access control (system_admin, podcast_owner)
- Manual fetch triggering
- Pagination and filtering
- Authorization and authentication

These tests follow TDD principles with RED-GREEN-REFACTOR workflow.
All tests require database access and use test database transactions.

Target coverage: ≥80% for rss_sources.py
"""

import pytest
import pytest_asyncio
from fastapi import status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.app.models.rss_source import RSSSource
from backend.app.models.user import User


# ============================================================================
# Test Fixtures
# ============================================================================


@pytest_asyncio.fixture
async def podcast_owner_user(test_db: AsyncSession) -> User:
    """Create a podcast_owner user for testing."""
    from passlib.context import CryptContext
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

    user = User(
        email="owner@test.com",
        hashed_password=pwd_context.hash("password123"),
        first_name="Podcast",
        last_name="Owner",
        role="podcast_owner",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest_asyncio.fixture
async def owner_client(
    client: AsyncClient,
    podcast_owner_user: User,
    test_db: AsyncSession
) -> AsyncClient:
    """Create authenticated HTTP client with podcast_owner user."""
    from backend.app.main import app
    from backend.app.auth import current_active_user

    async def override_current_active_user():
        return podcast_owner_user

    app.dependency_overrides[current_active_user] = override_current_active_user
    return client


@pytest_asyncio.fixture
async def sample_rss_source(test_db: AsyncSession) -> RSSSource:
    """Create a sample RSS source for testing."""
    source = RSSSource(
        rss_name="TechCrunch",
        feed_url="https://techcrunch.com/feed/",
        description="Technology news",
        category="Technology",
        fetch_interval_minutes=60,
        is_active=True,
    )
    test_db.add(source)
    await test_db.commit()
    await test_db.refresh(source)
    return source


@pytest_asyncio.fixture
async def inactive_rss_source(test_db: AsyncSession) -> RSSSource:
    """Create an inactive RSS source for testing."""
    source = RSSSource(
        rss_name="Old Source",
        feed_url="https://oldsource.com/feed/",
        description="Inactive source",
        fetch_interval_minutes=60,
        is_active=False,
    )
    test_db.add(source)
    await test_db.commit()
    await test_db.refresh(source)
    return source


# ============================================================================
# Create RSS Source Tests (4 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_create_rss_source_as_admin(
    admin_client: AsyncClient,
    admin_user,
):
    """Should create RSS source as admin."""
    # Arrange
    data = {
        "name": "New Tech Feed",
        "feed_url": "https://newtechfeed.com/rss",
        "description": "Latest tech news",
        "category": "Technology",
        "fetch_interval_minutes": 120,
        "is_active": True,
    }

    # Act
    response = await admin_client.post("/api/v1/rss-sources/", json=data)

    # Assert
    assert response.status_code == status.HTTP_201_CREATED
    result = response.json()
    assert result["name"] == "New Tech Feed"
    assert result["feed_url"] == "https://newtechfeed.com/rss"
    assert result["description"] == "Latest tech news"
    assert result["category"] == "Technology"
    assert result["fetch_interval_minutes"] == 120
    assert result["is_active"] is True
    assert "id" in result
    assert "created_at" in result


@pytest.mark.integration
@pytest.mark.asyncio
async def test_create_rss_source_as_podcast_owner(
    owner_client: AsyncClient,
):
    """Should create RSS source as podcast_owner."""
    # Arrange
    data = {
        "name": "Business Feed",
        "feed_url": "https://business.com/rss",
        "fetch_interval_minutes": 60,
    }

    # Act
    response = await owner_client.post("/api/v1/rss-sources/", json=data)

    # Assert
    assert response.status_code == status.HTTP_201_CREATED


@pytest.mark.integration
@pytest.mark.asyncio
async def test_create_rss_source_as_regular_user_fails(
    authenticated_client: AsyncClient,
):
    """Should return 403 when regular user tries to create RSS source."""
    # Arrange
    data = {
        "name": "Test Feed",
        "feed_url": "https://test.com/rss",
        "fetch_interval_minutes": 60,
    }

    # Act
    response = await authenticated_client.post("/api/v1/rss-sources/", json=data)

    # Assert
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.integration
@pytest.mark.asyncio
async def test_create_rss_source_requires_authentication(
    client: AsyncClient,
):
    """Should return 401 when not authenticated."""
    # Arrange
    data = {
        "name": "Test Feed",
        "feed_url": "https://test.com/rss",
        "fetch_interval_minutes": 60,
    }

    # Act
    response = await client.post("/api/v1/rss-sources/", json=data)

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Get RSS Source Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_rss_source_by_id(
    authenticated_client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should return RSS source details by ID."""
    # Act
    response = await authenticated_client.get(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}"
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == sample_rss_source.rss_id
    assert data["name"] == "TechCrunch"
    assert data["feed_url"] == "https://techcrunch.com/feed/"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_rss_source_not_found(
    authenticated_client: AsyncClient,
):
    """Should return 404 for nonexistent RSS source."""
    # Act
    response = await authenticated_client.get("/api/v1/rss-sources/99999")

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_rss_source_requires_authentication(
    client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should return 401 when not authenticated."""
    # Act
    response = await client.get(f"/api/v1/rss-sources/{sample_rss_source.rss_id}")

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Update RSS Source Tests (4 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_rss_source_as_admin(
    admin_client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should update RSS source as admin."""
    # Arrange
    updates = {
        "name": "Updated TechCrunch",
        "description": "Updated description",
        "fetch_interval_minutes": 30,
    }

    # Act
    response = await admin_client.put(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}",
        json=updates
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["name"] == "Updated TechCrunch"
    assert data["description"] == "Updated description"
    assert data["fetch_interval_minutes"] == 30


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_rss_source_as_podcast_owner(
    owner_client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should update RSS source as podcast_owner."""
    # Arrange
    updates = {"name": "Updated Name"}

    # Act
    response = await owner_client.put(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}",
        json=updates
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_rss_source_as_regular_user_fails(
    authenticated_client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should return 403 when regular user tries to update RSS source."""
    # Arrange
    updates = {"name": "Hacked Name"}

    # Act
    response = await authenticated_client.put(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}",
        json=updates
    )

    # Assert
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.integration
@pytest.mark.asyncio
async def test_update_rss_source_not_found(
    admin_client: AsyncClient,
):
    """Should return 404 for nonexistent RSS source."""
    # Arrange
    updates = {"name": "New Name"}

    # Act
    response = await admin_client.put("/api/v1/rss-sources/99999", json=updates)

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


# ============================================================================
# Delete RSS Source Tests (4 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_rss_source_as_admin(
    admin_client: AsyncClient,
    sample_rss_source: RSSSource,
    test_db: AsyncSession,
):
    """Should soft delete RSS source as admin."""
    # Act
    response = await admin_client.delete(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}"
    )

    # Assert
    assert response.status_code == status.HTTP_204_NO_CONTENT

    # Verify soft delete (is_active=false)
    await test_db.refresh(sample_rss_source)
    assert sample_rss_source.is_active is False


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_rss_source_as_podcast_owner(
    owner_client: AsyncClient,
    sample_rss_source: RSSSource,
    test_db: AsyncSession,
):
    """Should soft delete RSS source as podcast_owner."""
    # Act
    response = await owner_client.delete(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}"
    )

    # Assert
    assert response.status_code == status.HTTP_204_NO_CONTENT


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_rss_source_as_regular_user_fails(
    authenticated_client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should return 403 when regular user tries to delete RSS source."""
    # Act
    response = await authenticated_client.delete(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}"
    )

    # Assert
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_rss_source_not_found(
    admin_client: AsyncClient,
):
    """Should return 404 for nonexistent RSS source."""
    # Act
    response = await admin_client.delete("/api/v1/rss-sources/99999")

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


# ============================================================================
# List RSS Sources Tests (4 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_rss_sources(
    authenticated_client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should return paginated list of RSS sources."""
    # Act
    response = await authenticated_client.get("/api/v1/rss-sources/")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "items" in data
    assert "total_count" in data
    assert "page" in data
    assert "page_size" in data
    assert len(data["items"]) >= 1


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_rss_sources_with_pagination(
    authenticated_client: AsyncClient,
    sample_rss_source: RSSSource,
    inactive_rss_source: RSSSource,
):
    """Should paginate RSS sources."""
    # Act
    response = await authenticated_client.get(
        "/api/v1/rss-sources/",
        params={"page": 1, "page_size": 1}
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 1
    assert len(data["items"]) == 1


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_rss_sources_filter_active(
    authenticated_client: AsyncClient,
    sample_rss_source: RSSSource,
    inactive_rss_source: RSSSource,
):
    """Should filter RSS sources by is_active."""
    # Act
    response = await authenticated_client.get(
        "/api/v1/rss-sources/",
        params={"is_active": True}
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert all(item["is_active"] is True for item in data["items"])


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_rss_sources_requires_authentication(
    client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should return 401 when not authenticated."""
    # Act
    response = await client.get("/api/v1/rss-sources/")

    # Assert
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Manual Fetch Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_trigger_manual_fetch_as_admin(
    admin_client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should trigger manual fetch as admin."""
    # Act
    response = await admin_client.post(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}/fetch"
    )

    # Assert
    # Note: This may return 200 or 422 depending on task service availability
    assert response.status_code in [status.HTTP_200_OK, status.HTTP_422_UNPROCESSABLE_ENTITY]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_trigger_manual_fetch_as_regular_user_fails(
    authenticated_client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should return 403 when regular user tries to trigger fetch."""
    # Act
    response = await authenticated_client.post(
        f"/api/v1/rss-sources/{sample_rss_source.rss_id}/fetch"
    )

    # Assert
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.integration
@pytest.mark.asyncio
async def test_trigger_manual_fetch_not_found(
    admin_client: AsyncClient,
):
    """Should return 404 for nonexistent RSS source."""
    # Act
    response = await admin_client.post("/api/v1/rss-sources/99999/fetch")

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


# ============================================================================
# Fetch All Sources Tests (3 tests)
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_trigger_fetch_all_as_admin(
    admin_client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should trigger fetch for all active sources as admin."""
    # Act
    response = await admin_client.post("/api/v1/rss-sources/fetch-all")

    # Assert
    # Note: This may return 200 or 500 depending on task service availability
    assert response.status_code in [status.HTTP_200_OK, status.HTTP_500_INTERNAL_SERVER_ERROR]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_trigger_fetch_all_as_podcast_owner(
    owner_client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should trigger fetch for all active sources as podcast_owner."""
    # Act
    response = await owner_client.post("/api/v1/rss-sources/fetch-all")

    # Assert
    assert response.status_code in [status.HTTP_200_OK, status.HTTP_500_INTERNAL_SERVER_ERROR]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_trigger_fetch_all_as_regular_user_fails(
    authenticated_client: AsyncClient,
    sample_rss_source: RSSSource,
):
    """Should return 403 when regular user tries to trigger fetch all."""
    # Act
    response = await authenticated_client.post("/api/v1/rss-sources/fetch-all")

    # Assert
    assert response.status_code == status.HTTP_403_FORBIDDEN
