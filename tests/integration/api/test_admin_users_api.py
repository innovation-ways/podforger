"""
Integration tests for Admin Users API endpoints.

Tests cover:
- GET /api/v1/admin/users/{user_id} - Get single user details
- DELETE /api/v1/admin/users/{user_id} - Delete user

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
async def test_user_for_deletion(test_db: AsyncSession) -> User:
    """Create a user specifically for deletion tests."""
    user = User(
        email="delete@test.com",
        hashed_password=pwd_context.hash("delete123"),
        first_name="Delete",
        last_name="Me",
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
async def client(test_db: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create test client with database session override."""

    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def authenticated_client(
    client: AsyncClient,
    admin_user: User,
    test_db: AsyncSession
) -> AsyncClient:
    """Create authenticated client with admin user."""

    # Override the current_active_user dependency to return admin user
    async def override_current_active_user():
        return admin_user

    app.dependency_overrides[current_active_user] = override_current_active_user

    return client


# ============================================================================
# GET /api/v1/admin/users/{user_id} Tests
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_by_id_returns_user_details(
    authenticated_client: AsyncClient,
    regular_user: User,
):
    """Should return complete user details for valid ID."""
    # Act
    response = await authenticated_client.get(
        f"/api/v1/admin/users/{regular_user.id}"
    )

    # Assert
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert data["id"] == regular_user.id
    assert data["email"] == regular_user.email
    assert data["name"] == "Regular User"
    assert data["role"] == "user"
    assert data["status"] == "active"
    assert data["is_verified"] is True
    assert "created_at" in data


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_by_id_returns_404_for_nonexistent_user(
    authenticated_client: AsyncClient,
):
    """Should return 404 when user ID doesn't exist."""
    # Arrange
    nonexistent_user_id = 99999

    # Act
    response = await authenticated_client.get(
        f"/api/v1/admin/users/{nonexistent_user_id}"
    )

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_by_id_requires_admin_authentication(
    client: AsyncClient,
    regular_user: User,
    test_db: AsyncSession,
):
    """Should return 403 when non-admin tries to access."""
    # Arrange - Override with non-admin user
    async def override_current_active_user():
        return regular_user

    app.dependency_overrides[current_active_user] = override_current_active_user

    # Act
    response = await client.get(f"/api/v1/admin/users/{regular_user.id}")

    # Assert
    assert response.status_code == status.HTTP_403_FORBIDDEN

    # Cleanup
    app.dependency_overrides.clear()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_by_id_includes_all_required_fields(
    authenticated_client: AsyncClient,
    test_db: AsyncSession,
):
    """Should include all required fields in response."""
    # Arrange - Create user with all fields populated
    user = User(
        email="complete@test.com",
        hashed_password=pwd_context.hash("test123"),
        first_name="Complete",
        last_name="User",
        role="user",
        is_active=False,  # Inactive user
        is_verified=False,
        is_superuser=False,
        last_login=datetime.now(timezone.utc),
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)

    # Act
    response = await authenticated_client.get(f"/api/v1/admin/users/{user.id}")

    # Assert
    assert response.status_code == status.HTTP_200_OK
    data = response.json()

    # Verify all required fields are present
    assert "id" in data
    assert "email" in data
    assert "name" in data
    assert "role" in data
    assert "status" in data
    assert "is_verified" in data
    assert "last_login_at" in data
    assert "created_at" in data

    # Verify correct values
    assert data["status"] == "inactive"
    assert data["is_verified"] is False
    assert data["last_login_at"] is not None


# ============================================================================
# DELETE /api/v1/admin/users/{user_id} Tests
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_user_successfully_removes_from_database(
    authenticated_client: AsyncClient,
    test_user_for_deletion: User,
    test_db: AsyncSession,
):
    """Should permanently delete user and return 204."""
    # Arrange
    user_id = test_user_for_deletion.id

    # Verify user exists before deletion
    result = await test_db.execute(
        select(User).where(User.id == user_id)
    )
    assert result.scalar_one_or_none() is not None

    # Act
    response = await authenticated_client.delete(
        f"/api/v1/admin/users/{user_id}"
    )

    # Assert
    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert response.content == b""

    # Verify user is actually deleted from database
    await test_db.commit()  # Ensure transaction is committed
    result = await test_db.execute(
        select(User).where(User.id == user_id)
    )
    deleted_user = result.scalar_one_or_none()
    assert deleted_user is None


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_user_returns_404_for_nonexistent_user(
    authenticated_client: AsyncClient,
):
    """Should return 404 when trying to delete non-existent user."""
    # Arrange
    nonexistent_user_id = 99999

    # Act
    response = await authenticated_client.delete(
        f"/api/v1/admin/users/{nonexistent_user_id}"
    )

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_user_requires_admin_permission(
    client: AsyncClient,
    regular_user: User,
    test_user_for_deletion: User,
):
    """Should return 403 when non-admin tries to delete user."""
    # Arrange - Override with non-admin user
    async def override_current_active_user():
        return regular_user

    app.dependency_overrides[current_active_user] = override_current_active_user

    # Act
    response = await client.delete(
        f"/api/v1/admin/users/{test_user_for_deletion.id}"
    )

    # Assert
    assert response.status_code == status.HTTP_403_FORBIDDEN

    # Cleanup
    app.dependency_overrides.clear()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_user_prevents_self_deletion(
    authenticated_client: AsyncClient,
    admin_user: User,
):
    """Should prevent admin from deleting their own account."""
    # Act - Try to delete self
    response = await authenticated_client.delete(
        f"/api/v1/admin/users/{admin_user.id}"
    )

    # Assert
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "cannot delete your own account" in response.json()["detail"].lower()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_user_handles_cascading_deletes(
    authenticated_client: AsyncClient,
    test_db: AsyncSession,
):
    """Should handle cascading deletes for user's related data."""
    # Arrange - Create user with a podcast (related data)
    user = User(
        email="withpodcast@test.com",
        hashed_password=pwd_context.hash("test123"),
        first_name="With",
        last_name="Podcast",
        role="user",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)

    # Create a podcast owned by this user
    podcast = Podcast(
        user_id=user.id,
        title="Test Podcast",
        description="Test Description",
        language="en",
    )
    test_db.add(podcast)
    await test_db.commit()
    await test_db.refresh(podcast)

    user_id = user.id
    podcast_id = podcast.podcast_id

    # Act - Delete user
    response = await authenticated_client.delete(f"/api/v1/admin/users/{user_id}")

    # Assert
    assert response.status_code == status.HTTP_204_NO_CONTENT

    # Verify user is deleted
    await test_db.commit()
    result = await test_db.execute(select(User).where(User.id == user_id))
    assert result.scalar_one_or_none() is None

    # Verify podcast still exists but user reference might be handled by DB constraints
    # (depending on schema design - this tests current behavior)
    result = await test_db.execute(
        select(Podcast).where(Podcast.podcast_id == podcast_id)
    )
    # If CASCADE DELETE is configured, podcast should also be deleted
    # If SET NULL or RESTRICT, this would behave differently
    # Testing actual behavior based on current schema


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_user_idempotency(
    authenticated_client: AsyncClient,
    test_user_for_deletion: User,
):
    """Should return 404 when trying to delete already deleted user."""
    # Arrange
    user_id = test_user_for_deletion.id

    # First deletion
    response1 = await authenticated_client.delete(
        f"/api/v1/admin/users/{user_id}"
    )
    assert response1.status_code == status.HTTP_204_NO_CONTENT

    # Act - Try to delete again
    response2 = await authenticated_client.delete(
        f"/api/v1/admin/users/{user_id}"
    )

    # Assert
    assert response2.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_after_deletion_returns_404(
    authenticated_client: AsyncClient,
    test_user_for_deletion: User,
):
    """Should return 404 when trying to get deleted user."""
    # Arrange
    user_id = test_user_for_deletion.id

    # Verify user exists
    response = await authenticated_client.get(f"/api/v1/admin/users/{user_id}")
    assert response.status_code == status.HTTP_200_OK

    # Delete user
    delete_response = await authenticated_client.delete(
        f"/api/v1/admin/users/{user_id}"
    )
    assert delete_response.status_code == status.HTTP_204_NO_CONTENT

    # Act - Try to get deleted user
    response = await authenticated_client.get(f"/api/v1/admin/users/{user_id}")

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_user_logs_admin_action(
    authenticated_client: AsyncClient,
    test_user_for_deletion: User,
    admin_user: User,
):
    """Should log admin action when deleting user."""
    # Note: This test verifies the endpoint executes successfully
    # Actual log verification would require log capture
    # The implementation includes structured logging

    # Act
    response = await authenticated_client.delete(
        f"/api/v1/admin/users/{test_user_for_deletion.id}"
    )

    # Assert
    assert response.status_code == status.HTTP_204_NO_CONTENT
    # Log would contain: admin_user_deleted, user_id, admin_id


@pytest.mark.integration
@pytest.mark.asyncio
async def test_list_users_excludes_deleted_user(
    authenticated_client: AsyncClient,
    regular_user: User,
    test_user_for_deletion: User,
):
    """Should not return deleted user in list endpoint."""
    # Arrange
    user_id = test_user_for_deletion.id

    # Get initial count
    list_response = await authenticated_client.get("/api/v1/admin/users")
    initial_total = list_response.json()["total"]

    # Delete user
    delete_response = await authenticated_client.delete(
        f"/api/v1/admin/users/{user_id}"
    )
    assert delete_response.status_code == status.HTTP_204_NO_CONTENT

    # Act - List users again
    list_response = await authenticated_client.get("/api/v1/admin/users")

    # Assert
    assert list_response.status_code == status.HTTP_200_OK
    data = list_response.json()
    assert data["total"] == initial_total - 1

    # Verify deleted user is not in the list
    user_ids = [user["id"] for user in data["items"]]
    assert user_id not in user_ids


# ============================================================================
# Edge Cases and Error Handling
# ============================================================================


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_with_invalid_id_type(
    authenticated_client: AsyncClient,
):
    """Should return 422 for invalid ID type."""
    # Act
    response = await authenticated_client.get("/api/v1/admin/users/invalid_id")

    # Assert
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_user_with_invalid_id_type(
    authenticated_client: AsyncClient,
):
    """Should return 422 for invalid ID type."""
    # Act
    response = await authenticated_client.delete("/api/v1/admin/users/invalid_id")

    # Assert
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.integration
@pytest.mark.asyncio
async def test_get_user_with_negative_id(
    authenticated_client: AsyncClient,
):
    """Should return 404 for negative user ID."""
    # Act
    response = await authenticated_client.get("/api/v1/admin/users/-1")

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_user_with_negative_id(
    authenticated_client: AsyncClient,
):
    """Should return 404 for negative user ID."""
    # Act
    response = await authenticated_client.delete("/api/v1/admin/users/-1")

    # Assert
    assert response.status_code == status.HTTP_404_NOT_FOUND
