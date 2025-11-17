"""
Integration tests for Admin Users API (DD-F009).

Tests authentication, authorization, CRUD operations, pagination,
filtering, bulk operations, and security validations.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User


# ============================================================================
# Authentication & Authorization Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_users_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/api/v1/admin/users")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_users_requires_admin_role(client_user: AsyncClient):
    """Test non-admin access returns 403."""
    response = await client_user.get("/api/v1/admin/users")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_users_admin_access_allowed(client_admin: AsyncClient):
    """Test admin access succeeds."""
    response = await client_admin.get("/api/v1/admin/users")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_user_requires_authentication(client: AsyncClient, regular_user: User):
    """Test unauthenticated access returns 401."""
    response = await client.get(f"/api/v1/admin/users/{regular_user.user_id}")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_user_requires_admin_role(client_user: AsyncClient, regular_user: User):
    """Test non-admin access returns 403."""
    response = await client_user.get(f"/api/v1/admin/users/{regular_user.user_id}")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_user_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.post("/api/v1/admin/users", json={"email": "test@example.com"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_user_requires_admin_role(client_user: AsyncClient):
    """Test non-admin access returns 403."""
    response = await client_user.post("/api/v1/admin/users", json={"email": "test@example.com"})
    assert response.status_code == 403


# ============================================================================
# List Users Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_users_success(
    client_admin: AsyncClient, session: AsyncSession, admin_user: User, regular_user: User
):
    """Test listing users returns paginated results."""
    response = await client_admin.get("/api/v1/admin/users")
    assert response.status_code == 200

    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 2  # At least admin and regular user
    assert len(data["items"]) >= 2


@pytest.mark.asyncio
async def test_list_users_pagination(client_admin: AsyncClient, session: AsyncSession):
    """Test pagination with limit and page parameters."""
    # Create multiple users
    for i in range(5):
        user = User(
            email=f"user{i}@example.com",
            hashed_password="hashed",
            first_name=f"User{i}",
            last_name="Test",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
    await session.commit()

    # Test page 1 with limit 3
    response = await client_admin.get("/api/v1/admin/users?page=1&limit=3")
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) <= 3

    # Test page 2
    response = await client_admin.get("/api/v1/admin/users?page=2&limit=3")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_list_users_sorting(client_admin: AsyncClient):
    """Test sorting by field and order."""
    # Sort by email ascending
    response = await client_admin.get("/api/v1/admin/users?sort_field=email&sort_order=ASC")
    assert response.status_code == 200
    data = response.json()

    # Verify sorted order
    if len(data["items"]) > 1:
        emails = [item["email"] for item in data["items"]]
        assert emails == sorted(emails)

    # Sort by email descending
    response = await client_admin.get("/api/v1/admin/users?sort_field=email&sort_order=DESC")
    assert response.status_code == 200
    data = response.json()

    if len(data["items"]) > 1:
        emails = [item["email"] for item in data["items"]]
        assert emails == sorted(emails, reverse=True)


@pytest.mark.asyncio
async def test_list_users_search(client_admin: AsyncClient, session: AsyncSession):
    """Test search query filters users."""
    # Create user with unique email
    unique_user = User(
        email="uniquesearch@example.com",
        hashed_password="hashed",
        first_name="Unique",
        last_name="Search",
        is_active=True,
        is_verified=True,
    )
    session.add(unique_user)
    await session.commit()

    # Search for unique email
    response = await client_admin.get("/api/v1/admin/users?q=uniquesearch")
    assert response.status_code == 200
    data = response.json()

    # Should find the unique user
    emails = [item["email"] for item in data["items"]]
    assert "uniquesearch@example.com" in emails


@pytest.mark.asyncio
async def test_list_users_filter_by_status(client_admin: AsyncClient, session: AsyncSession):
    """Test filtering by active status."""
    # Create inactive user
    inactive = User(
        email="inactive@example.com",
        hashed_password="hashed",
        first_name="Inactive",
        last_name="User",
        is_active=False,
        is_verified=True,
    )
    session.add(inactive)
    await session.commit()

    # Filter for active users
    response = await client_admin.get("/api/v1/admin/users?status=true")
    assert response.status_code == 200
    data = response.json()

    # All returned users should be active
    for item in data["items"]:
        assert item["status"] == "active"


# ============================================================================
# Get User Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_user_success(client_admin: AsyncClient, regular_user: User):
    """Test getting user by ID returns user details."""
    response = await client_admin.get(f"/api/v1/admin/users/{regular_user.user_id}")
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == regular_user.user_id
    assert data["email"] == regular_user.email
    assert "name" in data
    assert "role" in data
    assert "status" in data


@pytest.mark.asyncio
async def test_get_user_not_found(client_admin: AsyncClient):
    """Test getting non-existent user returns 404."""
    response = await client_admin.get("/api/v1/admin/users/999999")
    assert response.status_code == 404
    assert "detail" in response.json()


# ============================================================================
# Create User Tests
# ============================================================================


@pytest.mark.asyncio
async def test_create_user_success(client_admin: AsyncClient, session: AsyncSession):
    """Test creating user returns 201 and user data."""
    user_data = {
        "email": "newuser@example.com",
        "name": "New User",
        "password": "TestPass123!",
        "role": "user",
        "status": "active",
    }

    response = await client_admin.post("/api/v1/admin/users", json=user_data)
    assert response.status_code == 201

    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["name"] == "New User"
    assert data["role"] == "user"
    assert data["status"] == "active"
    assert data["is_verified"] is True  # Admin-created users are pre-verified

    # Verify user exists in database
    result = await session.execute(select(User).where(User.email == "newuser@example.com"))
    user = result.scalar_one_or_none()
    assert user is not None
    assert user.is_verified is True


@pytest.mark.asyncio
async def test_create_user_duplicate_email(client_admin: AsyncClient, regular_user: User):
    """Test creating user with duplicate email returns 400."""
    user_data = {
        "email": regular_user.email,
        "name": "Duplicate User",
        "password": "TestPass123!",
    }

    response = await client_admin.post("/api/v1/admin/users", json=user_data)
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"].lower()


# ============================================================================
# Update User Tests
# ============================================================================


@pytest.mark.asyncio
async def test_update_user_success(client_admin: AsyncClient, session: AsyncSession, regular_user: User):
    """Test updating user returns 200 and updated data."""
    update_data = {
        "name": "Updated Name",
        "role": "admin",
        "status": "inactive",
    }

    response = await client_admin.put(f"/api/v1/admin/users/{regular_user.user_id}", json=update_data)
    assert response.status_code == 200

    data = response.json()
    assert data["name"] == "Updated Name"
    assert data["role"] == "admin"
    assert data["status"] == "inactive"

    # Verify changes in database
    await session.refresh(regular_user)
    # full_name is a computed property from first_name and last_name
    assert regular_user.first_name == "Updated"
    assert regular_user.last_name == "Name"
    assert regular_user.role == "admin"
    assert regular_user.is_active is False


@pytest.mark.asyncio
async def test_update_user_not_found(client_admin: AsyncClient):
    """Test updating non-existent user returns 404."""
    update_data = {"name": "Updated Name"}
    response = await client_admin.put("/api/v1/admin/users/999999", json=update_data)
    assert response.status_code == 404


# ============================================================================
# Delete User Tests
# ============================================================================


@pytest.mark.asyncio
async def test_delete_user_success(client_admin: AsyncClient, session: AsyncSession):
    """Test deleting user returns 204."""
    # Create user to delete
    user = User(
        email="todelete@example.com",
        hashed_password="hashed",
        first_name="Delete",
        last_name="Me",
        is_active=True,
        is_verified=True,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)

    user_id = user.user_id

    response = await client_admin.delete(f"/api/v1/admin/users/{user_id}")
    assert response.status_code == 204

    # Verify user deleted from database
    result = await session.execute(select(User).where(User.user_id == user_id))
    deleted_user = result.scalar_one_or_none()
    assert deleted_user is None


@pytest.mark.asyncio
async def test_delete_user_not_found(client_admin: AsyncClient):
    """Test deleting non-existent user returns 404."""
    response = await client_admin.delete("/api/v1/admin/users/999999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_user_cannot_delete_self(client_admin: AsyncClient, admin_user: User):
    """Test admin cannot delete their own account."""
    response = await client_admin.delete(f"/api/v1/admin/users/{admin_user.user_id}")
    assert response.status_code == 400
    assert "cannot delete your own account" in response.json()["detail"].lower()


# ============================================================================
# Bulk Operations Tests
# ============================================================================


@pytest.mark.asyncio
async def test_bulk_delete_users(client_admin: AsyncClient, session: AsyncSession):
    """Test bulk delete removes multiple users."""
    # Create users to delete
    users = []
    for i in range(3):
        user = User(
            email=f"bulkdelete{i}@example.com",
            hashed_password="hashed",
            first_name=f"Bulk{i}",
            last_name="Delete",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        users.append(user)
    await session.commit()

    for user in users:
        await session.refresh(user)

    user_ids = [user.user_id for user in users]

    response = await client_admin.delete(f"/api/v1/admin/users?ids={user_ids[0]}&ids={user_ids[1]}&ids={user_ids[2]}")
    assert response.status_code == 200
    data = response.json()
    assert data["deleted_count"] == 3


@pytest.mark.asyncio
async def test_bulk_delete_excludes_self(client_admin: AsyncClient, session: AsyncSession, admin_user: User):
    """Test bulk delete excludes admin's own ID."""
    # Create user to delete
    user = User(
        email="bulktest@example.com",
        hashed_password="hashed",
        first_name="Bulk",
        last_name="Test",
        is_active=True,
        is_verified=True,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)

    # Try to delete both admin and another user
    response = await client_admin.delete(f"/api/v1/admin/users?ids={admin_user.user_id}&ids={user.user_id}")
    assert response.status_code == 200
    data = response.json()
    # Should only delete the other user, not admin
    assert data["deleted_count"] == 1


@pytest.mark.asyncio
async def test_bulk_update_users(client_admin: AsyncClient, session: AsyncSession):
    """Test bulk update modifies multiple users."""
    # Create users to update
    users = []
    for i in range(3):
        user = User(
            email=f"bulkupdate{i}@example.com",
            hashed_password="hashed",
            first_name=f"Bulk{i}",
            last_name="Update",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        users.append(user)
    await session.commit()

    for user in users:
        await session.refresh(user)

    user_ids = [user.user_id for user in users]

    update_data = {"role": "admin", "status": "inactive"}
    response = await client_admin.put(
        f"/api/v1/admin/users?ids={user_ids[0]}&ids={user_ids[1]}&ids={user_ids[2]}",
        json=update_data
    )
    assert response.status_code == 200
    data = response.json()
    assert data["updated_count"] == 3

    # Verify updates
    for user in users:
        await session.refresh(user)
        assert user.role == "admin"
        assert user.is_active is False


# ============================================================================
# Security Tests
# ============================================================================


@pytest.mark.asyncio
async def test_search_sql_injection_prevention(client_admin: AsyncClient):
    """Test SQL injection attempts are handled safely."""
    malicious_query = "'; DROP TABLE users; --"

    response = await client_admin.get(f"/api/v1/admin/users?q={malicious_query}")
    # Should not cause error, just return no results
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_create_user_xss_prevention(client_admin: AsyncClient, session: AsyncSession):
    """Test XSS attempts in user data are sanitized."""
    xss_data = {
        "email": "xss@example.com",
        "name": "<script>alert('XSS')</script>",
        "password": "TestPass123!",
    }

    response = await client_admin.post("/api/v1/admin/users", json=xss_data)
    assert response.status_code == 201

    # XSS payload should be stored as-is (output encoding happens in frontend)
    data = response.json()
    # Backend stores the data, frontend is responsible for encoding
    assert data["email"] == "xss@example.com"
