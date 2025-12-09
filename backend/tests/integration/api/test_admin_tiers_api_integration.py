"""
Integration tests for Admin Tier Management API endpoints.

Tests admin-level tier management with RBAC protection.
"""

from datetime import datetime, timedelta

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import Subscription, SubscriptionPlan
from app.models.user import User

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestGrantProAccess:
    """Tests for granting Pro access to users."""

    @pytest_asyncio.fixture
    async def target_user(self, session: AsyncSession, factory):
        """Create a target user for tier operations."""
        user = await factory.create_user(session, email="target@example.com")
        return user

    @pytest_asyncio.fixture
    async def pro_plan(self, session: AsyncSession):
        """Ensure Pro plan exists in database."""
        result = await session.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.name == "pro")
        )
        plan = result.scalar_one_or_none()

        if not plan:
            plan = SubscriptionPlan(
                name="pro",
                display_name="Pro Plan",
                tier="pro",
                price_monthly=999,
                price_yearly=9990,
                minutes_per_month=500,
                features={"premium": True},
            )
            session.add(plan)
            await session.commit()
            await session.refresh(plan)

        return plan

    async def test_grant_pro_access_as_admin(
        self,
        async_client: AsyncClient,
        admin_token: str,
        target_user: User,
        pro_plan: SubscriptionPlan,
    ):
        """Test granting Pro access as admin."""
        request_data = {
            "duration_months": 3,
            "reason": "Beta tester reward",
        }

        response = await async_client.post(
            f"/api/v1/admin/users/{target_user.id}/grant-pro",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["tier"] == "pro"
        assert data["user_id"] == target_user.id
        assert data["reason"] == "Beta tester reward"
        assert "subscription_id" in data
        assert "granted_until" in data

    async def test_grant_pro_as_regular_user(
        self,
        async_client: AsyncClient,
        user_token: str,
        target_user: User,
    ):
        """Test that regular users cannot grant Pro access."""
        request_data = {
            "duration_months": 3,
            "reason": "Unauthorized attempt",
        }

        response = await async_client.post(
            f"/api/v1/admin/users/{target_user.id}/grant-pro",
            json=request_data,
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code in [401, 403]

    async def test_grant_pro_unauthenticated(
        self,
        async_client: AsyncClient,
        target_user: User,
    ):
        """Test that unauthenticated users cannot grant Pro access."""
        request_data = {
            "duration_months": 3,
            "reason": "No auth",
        }

        response = await async_client.post(
            f"/api/v1/admin/users/{target_user.id}/grant-pro",
            json=request_data,
        )

        assert response.status_code == 401

    async def test_grant_pro_to_nonexistent_user(
        self,
        async_client: AsyncClient,
        admin_token: str,
        pro_plan: SubscriptionPlan,
    ):
        """Test granting Pro to a nonexistent user."""
        request_data = {
            "duration_months": 3,
            "reason": "User doesn't exist",
        }

        response = await async_client.post(
            "/api/v1/admin/users/999999/grant-pro",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 404

    async def test_grant_pro_minimum_duration(
        self,
        async_client: AsyncClient,
        admin_token: str,
        target_user: User,
        pro_plan: SubscriptionPlan,
    ):
        """Test granting Pro with minimum duration (1 month)."""
        request_data = {
            "duration_months": 1,
            "reason": "Short trial",
        }

        response = await async_client.post(
            f"/api/v1/admin/users/{target_user.id}/grant-pro",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()

        # Verify granted_until is approximately 30 days from now
        granted_until = datetime.fromisoformat(data["granted_until"].replace("Z", "+00:00"))
        expected = datetime.utcnow().replace(tzinfo=granted_until.tzinfo) + timedelta(days=30)

        # Allow 1 minute variance for test execution time
        assert abs((granted_until - expected).total_seconds()) < 60

    async def test_grant_pro_maximum_duration(
        self,
        async_client: AsyncClient,
        admin_token: str,
        target_user: User,
        pro_plan: SubscriptionPlan,
    ):
        """Test granting Pro with maximum duration (12 months)."""
        request_data = {
            "duration_months": 12,
            "reason": "VIP customer",
        }

        response = await async_client.post(
            f"/api/v1/admin/users/{target_user.id}/grant-pro",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()

        # Verify granted_until is approximately 360 days from now
        granted_until = datetime.fromisoformat(data["granted_until"].replace("Z", "+00:00"))
        expected = datetime.utcnow().replace(tzinfo=granted_until.tzinfo) + timedelta(days=360)

        # Allow 1 minute variance
        assert abs((granted_until - expected).total_seconds()) < 60


class TestGrantProWithExistingSubscription:
    """Tests for granting Pro to users with existing subscriptions."""

    @pytest_asyncio.fixture
    async def user_with_subscription(self, session: AsyncSession, factory):
        """Create a user with an existing subscription."""
        user = await factory.create_user(session, email="subscribed@example.com")

        # Get or create free plan
        result = await session.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.name == "free")
        )
        free_plan = result.scalar_one_or_none()

        if not free_plan:
            free_plan = SubscriptionPlan(
                name="free",
                display_name="Free Plan",
                tier="free",
                price_monthly=0,
                price_yearly=0,
                minutes_per_month=30,
                features={},
            )
            session.add(free_plan)
            await session.commit()
            await session.refresh(free_plan)

        # Create existing subscription
        subscription = Subscription(
            user_id=user.id,
            plan_id=free_plan.plan_id,
            tier="free",
            status="active",
            current_period_start=datetime.utcnow(),
            current_period_end=datetime.utcnow() + timedelta(days=30),
        )
        session.add(subscription)
        await session.commit()

        return user

    @pytest_asyncio.fixture
    async def pro_plan(self, session: AsyncSession):
        """Ensure Pro plan exists."""
        result = await session.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.name == "pro")
        )
        plan = result.scalar_one_or_none()

        if not plan:
            plan = SubscriptionPlan(
                name="pro",
                display_name="Pro Plan",
                tier="pro",
                price_monthly=999,
                price_yearly=9990,
                minutes_per_month=500,
                features={"premium": True},
            )
            session.add(plan)
            await session.commit()
            await session.refresh(plan)

        return plan

    async def test_upgrade_existing_subscription_to_pro(
        self,
        async_client: AsyncClient,
        admin_token: str,
        user_with_subscription: User,
        pro_plan: SubscriptionPlan,
        session: AsyncSession,
    ):
        """Test upgrading an existing subscription to Pro."""
        request_data = {
            "duration_months": 6,
            "reason": "Upgrade from free tier",
        }

        response = await async_client.post(
            f"/api/v1/admin/users/{user_with_subscription.id}/grant-pro",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["tier"] == "pro"

        # Verify existing subscription was updated (not creating new one)
        result = await session.execute(
            select(Subscription).where(Subscription.user_id == user_with_subscription.id)
        )
        subscriptions = list(result.scalars().all())

        # Should have only one subscription after upgrade
        assert len(subscriptions) == 1
        assert subscriptions[0].tier == "pro"
        assert subscriptions[0].status == "active"


class TestExtendSubscription:
    """Tests for extending subscription periods."""

    @pytest_asyncio.fixture
    async def user_with_active_subscription(self, session: AsyncSession, factory):
        """Create a user with an active subscription."""
        user = await factory.create_user(session, email="active_sub@example.com")

        # Get or create pro plan
        result = await session.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.name == "pro")
        )
        pro_plan = result.scalar_one_or_none()

        if not pro_plan:
            pro_plan = SubscriptionPlan(
                name="pro",
                display_name="Pro Plan",
                tier="pro",
                price_monthly=999,
                price_yearly=9990,
                minutes_per_month=500,
                features={},
            )
            session.add(pro_plan)
            await session.commit()
            await session.refresh(pro_plan)

        # Create active subscription
        now = datetime.utcnow()
        subscription = Subscription(
            user_id=user.id,
            plan_id=pro_plan.plan_id,
            tier="pro",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )
        session.add(subscription)
        await session.commit()
        await session.refresh(subscription)

        return user, subscription

    async def test_extend_subscription_as_admin(
        self,
        async_client: AsyncClient,
        admin_token: str,
        user_with_active_subscription,
    ):
        """Test extending a subscription as admin."""
        user, subscription = user_with_active_subscription
        original_end = subscription.current_period_end

        request_data = {
            "extend_months": 2,
        }

        response = await async_client.post(
            f"/api/v1/admin/users/{user.id}/extend-subscription",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["subscription_id"] == subscription.subscription_id
        assert data["extended_months"] == 2

        # Verify new_period_end is approximately 60 days after original
        new_end = datetime.fromisoformat(data["new_period_end"].replace("Z", "+00:00"))
        expected_end = original_end.replace(tzinfo=new_end.tzinfo) + timedelta(days=60)

        # Allow small variance for processing time
        assert abs((new_end - expected_end).total_seconds()) < 60

    async def test_extend_subscription_as_regular_user(
        self,
        async_client: AsyncClient,
        user_token: str,
        user_with_active_subscription,
    ):
        """Test that regular users cannot extend subscriptions."""
        user, _ = user_with_active_subscription

        request_data = {
            "extend_months": 1,
        }

        response = await async_client.post(
            f"/api/v1/admin/users/{user.id}/extend-subscription",
            json=request_data,
            headers={"Authorization": f"Bearer {user_token}"},
        )

        assert response.status_code in [401, 403]

    async def test_extend_subscription_unauthenticated(
        self,
        async_client: AsyncClient,
        user_with_active_subscription,
    ):
        """Test that unauthenticated users cannot extend subscriptions."""
        user, _ = user_with_active_subscription

        request_data = {
            "extend_months": 1,
        }

        response = await async_client.post(
            f"/api/v1/admin/users/{user.id}/extend-subscription",
            json=request_data,
        )

        assert response.status_code == 401


class TestExtendSubscriptionNoActive:
    """Tests for extending when no active subscription exists."""

    @pytest_asyncio.fixture
    async def user_without_subscription(self, session: AsyncSession, factory):
        """Create a user without any subscription."""
        user = await factory.create_user(session, email="no_sub@example.com")
        return user

    async def test_extend_nonexistent_subscription(
        self,
        async_client: AsyncClient,
        admin_token: str,
        user_without_subscription: User,
    ):
        """Test extending subscription for user with no active subscription."""
        request_data = {
            "extend_months": 1,
        }

        response = await async_client.post(
            f"/api/v1/admin/users/{user_without_subscription.id}/extend-subscription",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 404
        assert "No active subscription" in response.json()["detail"]

    async def test_extend_subscription_for_nonexistent_user(
        self,
        async_client: AsyncClient,
        admin_token: str,
    ):
        """Test extending subscription for nonexistent user."""
        request_data = {
            "extend_months": 1,
        }

        response = await async_client.post(
            "/api/v1/admin/users/999999/extend-subscription",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 404


class TestExtendWithCanceledSubscription:
    """Tests for extending canceled subscriptions."""

    @pytest_asyncio.fixture
    async def user_with_canceled_subscription(self, session: AsyncSession, factory):
        """Create a user with a canceled subscription."""
        user = await factory.create_user(session, email="canceled_sub@example.com")

        # Get or create pro plan
        result = await session.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.name == "pro")
        )
        pro_plan = result.scalar_one_or_none()

        if not pro_plan:
            pro_plan = SubscriptionPlan(
                name="pro",
                display_name="Pro Plan",
                tier="pro",
                price_monthly=999,
                price_yearly=9990,
                minutes_per_month=500,
                features={},
            )
            session.add(pro_plan)
            await session.commit()
            await session.refresh(pro_plan)

        # Create canceled subscription
        subscription = Subscription(
            user_id=user.id,
            plan_id=pro_plan.plan_id,
            tier="pro",
            status="canceled",  # Not active
            current_period_start=datetime.utcnow() - timedelta(days=30),
            current_period_end=datetime.utcnow(),
            canceled_at=datetime.utcnow(),
        )
        session.add(subscription)
        await session.commit()

        return user

    async def test_extend_canceled_subscription_fails(
        self,
        async_client: AsyncClient,
        admin_token: str,
        user_with_canceled_subscription: User,
    ):
        """Test that extending a canceled subscription fails."""
        request_data = {
            "extend_months": 1,
        }

        response = await async_client.post(
            f"/api/v1/admin/users/{user_with_canceled_subscription.id}/extend-subscription",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        # Should fail because subscription is not active
        assert response.status_code == 404
        assert "No active subscription" in response.json()["detail"]


class TestTierDatabaseIntegrity:
    """Tests for database integrity during tier operations."""

    @pytest_asyncio.fixture
    async def target_user(self, session: AsyncSession, factory):
        """Create a target user."""
        return await factory.create_user(session, email="db_test@example.com")

    @pytest_asyncio.fixture
    async def pro_plan(self, session: AsyncSession):
        """Ensure Pro plan exists."""
        result = await session.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.name == "pro")
        )
        plan = result.scalar_one_or_none()

        if not plan:
            plan = SubscriptionPlan(
                name="pro",
                display_name="Pro Plan",
                tier="pro",
                price_monthly=999,
                price_yearly=9990,
                minutes_per_month=500,
                features={},
            )
            session.add(plan)
            await session.commit()
            await session.refresh(plan)

        return plan

    async def test_subscription_created_with_correct_fields(
        self,
        async_client: AsyncClient,
        admin_token: str,
        target_user: User,
        pro_plan: SubscriptionPlan,
        session: AsyncSession,
    ):
        """Test that subscription is created with all required fields."""
        request_data = {
            "duration_months": 3,
            "reason": "Database integrity test",
        }

        response = await async_client.post(
            f"/api/v1/admin/users/{target_user.id}/grant-pro",
            json=request_data,
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()

        # Verify in database
        result = await session.execute(
            select(Subscription).where(Subscription.subscription_id == data["subscription_id"])
        )
        subscription = result.scalar_one()

        assert subscription.user_id == target_user.id
        assert subscription.tier == "pro"
        assert subscription.status == "active"
        assert subscription.plan_id == pro_plan.plan_id
        assert subscription.current_period_start is not None
        assert subscription.current_period_end is not None
        assert subscription.cancel_at_period_end is False
        assert subscription.canceled_at is None

    async def test_multiple_grant_operations_update_same_subscription(
        self,
        async_client: AsyncClient,
        admin_token: str,
        target_user: User,
        pro_plan: SubscriptionPlan,
        session: AsyncSession,
    ):
        """Test that multiple grant operations update the same subscription."""
        # First grant
        response1 = await async_client.post(
            f"/api/v1/admin/users/{target_user.id}/grant-pro",
            json={"duration_months": 1, "reason": "First grant"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response1.status_code == 200
        subscription_id_1 = response1.json()["subscription_id"]

        # Second grant (should update, not create new)
        response2 = await async_client.post(
            f"/api/v1/admin/users/{target_user.id}/grant-pro",
            json={"duration_months": 3, "reason": "Second grant"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response2.status_code == 200
        subscription_id_2 = response2.json()["subscription_id"]

        # Should be the same subscription
        assert subscription_id_1 == subscription_id_2

        # Verify only one subscription exists for user
        result = await session.execute(
            select(Subscription).where(Subscription.user_id == target_user.id)
        )
        subscriptions = list(result.scalars().all())
        assert len(subscriptions) == 1
