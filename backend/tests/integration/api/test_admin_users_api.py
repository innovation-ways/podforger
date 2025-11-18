"""
Integration tests for Admin Users API (React-Admin CRUD).

Tests complete admin workflows for user management including:
- List with pagination, sorting, and filtering
- Get single user
- Create user
- Update user (all fields)
- Delete user (single and bulk)
- Update users (bulk)
- Podcast count aggregation
- Last login tracking
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User
from app.models.podcast import Podcast
from app.models.associations import UserPodcast
from datetime import datetime, timedelta
from tests.utils.factories import TestDataFactory


class TestAdminUsersListEndpoint:
    """Test admin users listing with pagination and filtering."""

    @pytest.mark.asyncio
    async def test_list_users_default_pagination(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test listing users with default pagination."""
        # Create test users
        for i in range(5):
            user = User(
                email=f"test{i}@example.com",
                hashed_password="hashed_password_here",
                first_name="Test",
                last_name=f"User{i}",
                role="user",
                is_active=True,
                is_verified=True,
            )
            session.add(user)
        await session.commit()

        # List users
        response = await client.get(
            "/api/v1/admin/users",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] >= 5  # At least our 5 test users
        assert len(data["items"]) >= 5

    @pytest.mark.asyncio
    async def test_list_users_includes_podcast_count(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test that user list includes podcast_count field."""
        # Create test user
        user = User(
            email="podcaster@example.com",
            hashed_password="hashed_password_here",
            first_name="Podcaster",
            last_name="User",
            role="user",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # Create podcasts for user
        for i in range(3):
            podcast = Podcast(
                user_id=user.id,
                title=f"Podcast {i}",
                description="Test podcast",
                language="en",
            )
            session.add(podcast)
        await session.commit()

        # List users
        response = await client.get(
            "/api/v1/admin/users?q=podcaster",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # Find our test user in results
        test_user = next((u for u in data["items"] if u["email"] == "podcaster@example.com"), None)
        assert test_user is not None
        assert "podcast_count" in test_user
        assert test_user["podcast_count"] == 3

    @pytest.mark.asyncio
    async def test_list_users_filter_by_role(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test filtering users by role."""
        # Create users with different roles
        for i in range(3):
            user = User(
                email=f"roletest{i}@example.com",
                hashed_password="hashed_password_here",
                first_name="Role",
                last_name=f"TestUser{i}",
                role="admin" if i == 0 else "user",
                is_active=True,
                is_verified=True,
            )
            session.add(user)
        await session.commit()

        # List only admin users
        response = await client.get(
            "/api/v1/admin/users?role=admin",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert all(item["role"] == "admin" for item in data["items"])

    @pytest.mark.asyncio
    async def test_list_users_filter_by_status(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test filtering users by active status."""
        # Create active and inactive users
        for i in range(3):
            user = User(
                email=f"statustest{i}@example.com",
                hashed_password="hashed_password_here",
                first_name="Status",
                last_name=f"TestUser{i}",
                role="user",
                is_active=i < 2,  # Only first 2 are active
                is_verified=True,
            )
            session.add(user)
        await session.commit()

        # List only active users
        response = await client.get(
            "/api/v1/admin/users?status=active",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        # Filter to only our test users
        test_users = [u for u in data["items"] if "statustest" in u["email"]]
        assert all(u["status"] == "active" for u in test_users)

    @pytest.mark.asyncio
    async def test_list_users_search(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test searching users by email or name."""
        # Create test user with unique identifier
        user = User(
            email="searchable.user@example.com",
            hashed_password="hashed_password_here",
            first_name="Searchable",
            last_name="UserName",
            role="user",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.commit()

        # Search by email
        response = await client.get(
            "/api/v1/admin/users?q=searchable.user",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert any("searchable.user@example.com" in item["email"] for item in data["items"])

    @pytest.mark.asyncio
    async def test_list_users_requires_admin(
        self,
        client: AsyncClient,
        user_token: str
    ):
        """Test that non-admin users cannot access admin endpoint."""
        response = await client.get(
            "/api/v1/admin/users",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 403


class TestAdminUsersGetEndpoint:
    """Test admin get single user endpoint."""

    @pytest.mark.asyncio
    async def test_get_user_success(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test retrieving single user by ID."""
        # Create test user with last login
        last_login = datetime.utcnow() - timedelta(hours=2)
        user = User(
            email="gettest@example.com",
            hashed_password="hashed_password_here",
            first_name="Get",
            last_name="TestUser",
            role="user",
            is_active=True,
            is_verified=True,
            last_login=last_login,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # Get user
        response = await client.get(
            f"/api/v1/admin/users/{user.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == user.id
        assert data["email"] == "gettest@example.com"
        assert data["name"] == "Get Test User"
        assert data["role"] == "user"
        assert data["status"] == "active"
        assert data["is_verified"] is True
        assert data["last_login_at"] is not None

    @pytest.mark.asyncio
    async def test_get_user_not_found(
        self,
        client: AsyncClient,
        admin_token: str
    ):
        """Test getting non-existent user returns 404."""
        response = await client.get(
            "/api/v1/admin/users/999999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404


class TestAdminUsersCreateEndpoint:
    """Test admin user creation endpoint."""

    @pytest.mark.asyncio
    async def test_create_user_success(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test creating new user."""
        create_data = {
            "email": "newuser@example.com",
            "name": "New User",
            "role": "user",
            "status": "active",
            "password": "TestPassword123",
        }

        response = await client.post(
            "/api/v1/admin/users",
            json=create_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["name"] == "New User"
        assert data["role"] == "user"
        assert data["status"] == "active"
        assert data["is_verified"] is True  # Admin-created users are pre-verified

    @pytest.mark.asyncio
    async def test_create_user_duplicate_email(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test creating user with duplicate email returns 400."""
        # Create first user
        user = User(
            email="duplicate@example.com",
            hashed_password="hashed_password_here",
            first_name="First",
            last_name="User",
            role="user",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.commit()

        # Try to create user with same email
        create_data = {
            "email": "duplicate@example.com",
            "name": "Duplicate User",
            "role": "user",
            "status": "active",
        }

        response = await client.post(
            "/api/v1/admin/users",
            json=create_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 400


class TestAdminUsersUpdateEndpoint:
    """Test admin user update endpoint."""

    @pytest.mark.asyncio
    async def test_update_user_name(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test updating user name."""
        # Create test user
        user = User(
            email="updatetest@example.com",
            hashed_password="hashed_password_here",
            first_name="Original",
            last_name="Name",
            role="user",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # Update name
        response = await client.put(
            f"/api/v1/admin/users/{user.id}",
            json={"name": "Updated Name"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Name"

        # Verify in database
        await session.refresh(user)
        assert user.first_name == "Updated"
        assert user.last_name == "Name"

    @pytest.mark.asyncio
    async def test_update_user_role(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test updating user role from user to admin."""
        # Create test user
        user = User(
            email="roleupdate@example.com",
            hashed_password="hashed_password_here",
            first_name="Role",
            last_name="UpdateUser",
            role="user",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # Update role to admin
        response = await client.put(
            f"/api/v1/admin/users/{user.id}",
            json={"role": "admin"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "admin"

        # Verify in database
        await session.refresh(user)
        assert user.role == "admin"

    @pytest.mark.asyncio
    async def test_update_user_status(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test updating user status from active to inactive."""
        # Create test user
        user = User(
            email="statusupdate@example.com",
            hashed_password="hashed_password_here",
            first_name="Status",
            last_name="UpdateUser",
            role="user",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # Update status to inactive
        response = await client.put(
            f"/api/v1/admin/users/{user.id}",
            json={"status": "inactive"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "inactive"

        # Verify in database
        await session.refresh(user)
        assert user.is_active is False

    @pytest.mark.asyncio
    async def test_update_user_not_found(
        self,
        client: AsyncClient,
        admin_token: str
    ):
        """Test updating non-existent user returns 404."""
        response = await client.put(
            "/api/v1/admin/users/999999",
            json={"name": "Updated"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404


class TestAdminUsersDeleteEndpoint:
    """Test admin user deletion endpoint (single)."""

    @pytest.mark.asyncio
    async def test_delete_user_success(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test deleting single user."""
        # Create test user
        user = User(
            email="deletetest@example.com",
            hashed_password="hashed_password_here",
            first_name="Delete",
            last_name="TestUser",
            role="user",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        user_id = user.id

        # Delete user
        response = await client.delete(
            f"/api/v1/admin/users/{user_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 204

        # Verify user is deleted
        result = await session.execute(
            select(User).where(User.id == user_id)
        )
        deleted_user = result.scalar_one_or_none()
        assert deleted_user is None

    @pytest.mark.asyncio
    async def test_delete_user_cannot_delete_self(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_user: User,
        admin_token: str,
    ):
        """Test that admin cannot delete their own account."""
        response = await client.delete(
            f"/api/v1/admin/users/{admin_user.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 400
        assert "Cannot delete your own account" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_delete_user_not_found(
        self,
        client: AsyncClient,
        admin_token: str
    ):
        """Test deleting non-existent user returns 404."""
        response = await client.delete(
            "/api/v1/admin/users/999999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404


class TestAdminUsersBulkDeleteEndpoint:
    """Test admin user bulk deletion endpoint."""

    @pytest.mark.asyncio
    async def test_delete_many_users_success(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test deleting multiple users at once."""
        # Create test users
        user_ids = []
        for i in range(3):
            user = User(
                email=f"bulkdelete{i}@example.com",
                hashed_password="hashed_password_here",
                first_name="Bulk",
                last_name=f"DeleteUser{i}",
                role="user",
                is_active=True,
                is_verified=True,
            )
            session.add(user)
            await session.flush()
            user_ids.append(user.id)
        await session.commit()

        # Delete multiple users
        response = await client.delete(
            f"/api/v1/admin/users?ids={user_ids[0]}&ids={user_ids[1]}&ids={user_ids[2]}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "deleted_count" in data
        assert data["deleted_count"] == 3

        # Verify users are deleted
        for user_id in user_ids:
            result = await session.execute(
                select(User).where(User.id == user_id)
            )
            deleted_user = result.scalar_one_or_none()
            assert deleted_user is None

    @pytest.mark.asyncio
    async def test_delete_many_users_excludes_self(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_user: User,
        admin_token: str,
    ):
        """Test that bulk delete excludes the admin's own account."""
        # Create test user
        user = User(
            email="bulkdelete.other@example.com",
            hashed_password="hashed_password_here",
            first_name="Other",
            last_name="User",
            role="user",
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # Try to delete both admin and other user
        response = await client.delete(
            f"/api/v1/admin/users?ids={admin_user.id}&ids={user.id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        # Should only delete 1 user (the other user), not the admin
        assert data["deleted_count"] == 1

        # Verify admin still exists
        result = await session.execute(
            select(User).where(User.id == admin_user.id)
        )
        admin_still_exists = result.scalar_one_or_none()
        assert admin_still_exists is not None


class TestAdminUsersBulkUpdateEndpoint:
    """Test admin user bulk update endpoint."""

    @pytest.mark.asyncio
    async def test_update_many_users_activate(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test bulk activating multiple users."""
        # Create inactive users
        user_ids = []
        for i in range(3):
            user = User(
                email=f"bulkactivate{i}@example.com",
                hashed_password="hashed_password_here",
                first_name="Bulk",
                last_name=f"ActivateUser{i}",
                role="user",
                is_active=False,  # Start as inactive
                is_verified=True,
            )
            session.add(user)
            await session.flush()
            user_ids.append(user.id)
        await session.commit()

        # Activate multiple users
        response = await client.put(
            f"/api/v1/admin/users?ids={user_ids[0]}&ids={user_ids[1]}&ids={user_ids[2]}",
            json={"status": "active"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "updated_count" in data
        assert data["updated_count"] == 3

        # Verify users are activated
        for user_id in user_ids:
            result = await session.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one()
            assert user.is_active is True

    @pytest.mark.asyncio
    async def test_update_many_users_deactivate(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test bulk deactivating multiple users."""
        # Create active users
        user_ids = []
        for i in range(3):
            user = User(
                email=f"bulkdeactivate{i}@example.com",
                hashed_password="hashed_password_here",
                first_name="Bulk",
                last_name=f"DeactivateUser{i}",
                role="user",
                is_active=True,  # Start as active
                is_verified=True,
            )
            session.add(user)
            await session.flush()
            user_ids.append(user.id)
        await session.commit()

        # Deactivate multiple users
        response = await client.put(
            f"/api/v1/admin/users?ids={user_ids[0]}&ids={user_ids[1]}&ids={user_ids[2]}",
            json={"status": "inactive"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["updated_count"] == 3

        # Verify users are deactivated
        for user_id in user_ids:
            result = await session.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one()
            assert user.is_active is False

    @pytest.mark.asyncio
    async def test_update_many_users_change_role(
        self,
        client: AsyncClient,
        session: AsyncSession,
        admin_token: str,
    ):
        """Test bulk changing role for multiple users."""
        # Create users with user role
        user_ids = []
        for i in range(2):
            user = User(
                email=f"bulkrole{i}@example.com",
                hashed_password="hashed_password_here",
                first_name="Bulk",
                last_name=f"RoleUser{i}",
                role="user",
                is_active=True,
                is_verified=True,
            )
            session.add(user)
            await session.flush()
            user_ids.append(user.id)
        await session.commit()

        # Change role to admin
        response = await client.put(
            f"/api/v1/admin/users?ids={user_ids[0]}&ids={user_ids[1]}",
            json={"role": "admin"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["updated_count"] == 2

        # Verify users have admin role
        for user_id in user_ids:
            result = await session.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one()
            assert user.role == "admin"
