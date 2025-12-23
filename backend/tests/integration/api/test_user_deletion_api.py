"""
Integration tests for User Deletion API (F092).

Tests complete HTTP workflows for user account deletion.
"""
import json
import pytest
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta

from app.models.podcast import Podcast
from app.models.episode import Episode
from app.models.user import User, UserStatus
from app.models.user_podcast_subscription import UserPodcastSubscription


async def delete_with_body(client: AsyncClient, url: str, headers: dict, body: dict):
    """Helper to make DELETE request with JSON body."""
    return await client.request(
        "DELETE",
        url,
        headers={**headers, "Content-Type": "application/json"},
        content=json.dumps(body)
    )


class TestUserDeletionAPI:
    """Test user deletion via HTTP API."""

    @pytest.mark.asyncio
    async def test_delete_account_success(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Test successful account deletion."""
        # Create user with known password
        from app.auth.password import hash_password

        user = await factory.create_user(
            session,
            email="deletetest@example.com",
            hashed_password=hash_password("SecurePass123!")
        )

        # Create a token for this user
        from app.auth.jwt_manager import JWTManager
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.user_id)

        response = await delete_with_body(
            client,
            "/api/v1/users/me/account",
            {"Authorization": f"Bearer {token}"},
            {"password": "SecurePass123!"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "deleted" in data["message"].lower()
        # API uses camelCase
        assert "deletedAt" in data

    @pytest.mark.asyncio
    async def test_delete_account_wrong_password(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Test account deletion fails with wrong password."""
        from app.auth.password import hash_password

        user = await factory.create_user(
            session,
            email="wrongpass@example.com",
            hashed_password=hash_password("CorrectPass123!")
        )

        from app.auth.jwt_manager import JWTManager
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.user_id)

        response = await delete_with_body(
            client,
            "/api/v1/users/me/account",
            {"Authorization": f"Bearer {token}"},
            {"password": "WrongPass123!"}
        )

        assert response.status_code == 403
        assert "invalid password" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_delete_account_requires_auth(self, client: AsyncClient):
        """Test that account deletion requires authentication."""
        response = await delete_with_body(
            client,
            "/api/v1/users/me/account",
            {},
            {"password": "anypassword"}
        )

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_delete_account_cascades_to_podcasts(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Test that deletion cascades to user's podcasts."""
        from app.auth.password import hash_password

        user = await factory.create_user(
            session,
            email="cascade@example.com",
            hashed_password=hash_password("CascadePass123!")
        )

        podcast = await factory.create_podcast(
            session,
            user=user,
            title="My Podcast",
            status="active"
        )
        podcast_id = podcast.podcast_id

        from app.auth.jwt_manager import JWTManager
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.user_id)

        response = await delete_with_body(
            client,
            "/api/v1/users/me/account",
            {"Authorization": f"Bearer {token}"},
            {"password": "CascadePass123!"}
        )

        assert response.status_code == 200

        # Verify podcast is marked as deleted
        await session.refresh(podcast)
        result = await session.execute(
            select(Podcast).where(Podcast.podcast_id == podcast_id)
        )
        deleted_podcast = result.scalar_one_or_none()
        assert deleted_podcast is not None
        assert deleted_podcast.status == "deleted"

    @pytest.mark.asyncio
    async def test_delete_account_email_modified(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Test that email is modified with _delYYMMDD suffix."""
        from app.auth.password import hash_password

        user = await factory.create_user(
            session,
            email="emailmod@example.com",
            hashed_password=hash_password("EmailMod123!")
        )
        user_id = user.user_id

        from app.auth.jwt_manager import JWTManager
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.user_id)

        response = await delete_with_body(
            client,
            "/api/v1/users/me/account",
            {"Authorization": f"Bearer {token}"},
            {"password": "EmailMod123!"}
        )

        assert response.status_code == 200

        # Verify email is modified - need fresh query after commit in API
        # expire_all is synchronous in SQLAlchemy
        session.expire_all()
        result = await session.execute(
            select(User).where(User.id == user_id)
        )
        deleted_user = result.scalar_one_or_none()
        assert deleted_user is not None
        today = datetime.utcnow().strftime("%y%m%d")
        assert f"_del{today}" in deleted_user.email

    @pytest.mark.asyncio
    async def test_delete_account_blocked_with_active_subscription(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Test that deletion is blocked if user has active Stripe subscription."""
        from app.auth.password import hash_password
        from app.models.billing import Subscription, SubscriptionPlan

        user = await factory.create_user(
            session,
            email="activesub@example.com",
            hashed_password=hash_password("ActiveSub123!")
        )

        # Create a plan first
        plan = SubscriptionPlan(
            name="pro_monthly_test",
            display_name="Pro Monthly",
            price_cents=999,
            monthly_minutes=100,
            billing_interval="month",
        )
        session.add(plan)
        await session.flush()

        # Create active subscription
        now = datetime.utcnow()
        subscription = Subscription(
            user_id=user.user_id,
            plan_id=plan.plan_id,
            stripe_subscription_id="sub_test123",
            stripe_customer_id="cus_test123",
            status="active",
            tier="pro",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )
        session.add(subscription)
        await session.commit()

        from app.auth.jwt_manager import JWTManager
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.user_id)

        response = await delete_with_body(
            client,
            "/api/v1/users/me/account",
            {"Authorization": f"Bearer {token}"},
            {"password": "ActiveSub123!"}
        )

        assert response.status_code == 400
        assert "cancel your subscription" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_deleted_user_cannot_login(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Test that a deleted user cannot authenticate."""
        from app.auth.password import hash_password

        user = await factory.create_user(
            session,
            email="nologin@example.com",
            hashed_password=hash_password("NoLogin123!")
        )

        # Commit so API can see the data
        await session.commit()

        from app.auth.jwt_manager import JWTManager
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.user_id)

        # Delete the account
        await delete_with_body(
            client,
            "/api/v1/users/me/account",
            {"Authorization": f"Bearer {token}"},
            {"password": "NoLogin123!"}
        )

        # Try to use the token after deletion (should fail)
        response = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"}
        )

        # Token should be rejected for deleted users
        # 403 Forbidden is returned for deleted users (user exists but is disabled)
        assert response.status_code == 403


class TestDeletedUserContentExclusion:
    """Test that deleted users' content is excluded from public APIs."""

    @pytest.mark.asyncio
    async def test_public_podcasts_exclude_deleted_users(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
    ):
        """Test that public podcast list excludes deleted user's content."""
        from app.auth.password import hash_password

        # Create an active user with a public podcast
        active_user = await factory.create_user(
            session,
            email="active@example.com",
        )
        active_podcast = await factory.create_podcast(
            session,
            user=active_user,
            title="Active Podcast",
            is_public=True,
            status="active"
        )

        # Commit so API can see the data
        await session.commit()

        # Create a user who will be deleted with a public podcast
        deleted_user = await factory.create_user(
            session,
            email="willbedeleted@example.com",
            hashed_password=hash_password("Delete123!")
        )

        # Commit so API can see the data
        await session.commit()
        deleted_podcast = await factory.create_podcast(
            session,
            user=deleted_user,
            title="Deleted User Podcast",
            is_public=True,
            status="active"
        )

        # Commit so API can see the data
        await session.commit()

        # Delete the second user
        from app.auth.jwt_manager import JWTManager
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=deleted_user.user_id)

        await delete_with_body(
            client,
            "/api/v1/users/me/account",
            {"Authorization": f"Bearer {token}"},
            {"password": "Delete123!"}
        )

        # Fetch public podcasts
        response = await client.get("/api/v1/podcasts/public")

        assert response.status_code == 200
        data = response.json()

        # Should only see the active user's podcast
        podcast_titles = [p["title"] for p in data.get("podcasts", [])]
        assert "Active Podcast" in podcast_titles or len(data.get("podcasts", [])) == 0
        assert "Deleted User Podcast" not in podcast_titles


class TestAdminDeletionStatusAPI:
    """Test admin endpoint for viewing deletion status."""

    @pytest.mark.asyncio
    async def test_admin_get_deletion_status(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
        admin_user,
        admin_token,
    ):
        """Test admin can view deletion status."""
        from app.auth.password import hash_password

        # Create and delete a user
        user = await factory.create_user(
            session,
            email="statuscheck@example.com",
            hashed_password=hash_password("Status123!")
        )

        # Commit so API can see the data
        await session.commit()
        user_id = user.user_id

        from app.auth.jwt_manager import JWTManager
        jwt_manager = JWTManager()
        token = jwt_manager.create_access_token(user_id=user.user_id)

        # Delete the user
        await delete_with_body(
            client,
            "/api/v1/users/me/account",
            {"Authorization": f"Bearer {token}"},
            {"password": "Status123!"}
        )

        # Admin checks deletion status
        response = await client.get(
            f"/api/v1/admin/users/{user_id}/deletion-status",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        # Check for either snake_case or camelCase based on API format
        assert data.get("user_id") == user_id or data.get("userId") == user_id
        assert data.get("status") == "deleted"
        assert "deleted_at" in data or "deletedAt" in data
        assert data.get("is_recoverable") is True or data.get("isRecoverable") is True

    @pytest.mark.asyncio
    async def test_admin_deletion_status_requires_admin(
        self,
        client: AsyncClient,
        session: AsyncSession,
        factory,
        user_token,
    ):
        """Test that non-admin cannot access deletion status endpoint."""
        response = await client.get(
            "/api/v1/admin/users/123/deletion-status",
            headers={"Authorization": f"Bearer {user_token}"}
        )

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_admin_deletion_status_user_not_found(
        self,
        client: AsyncClient,
        admin_token,
    ):
        """Test deletion status for non-existent user."""
        response = await client.get(
            "/api/v1/admin/users/99999/deletion-status",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        assert response.status_code == 404
