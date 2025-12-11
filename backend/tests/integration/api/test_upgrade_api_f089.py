"""
Integration tests for F089 Unified Upgrade Flow endpoints.

Tests:
- POST /api/v1/billing/subscriptions/checkout
- GET /api/v1/pricing/upgrade-options
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import AsyncClient
from fastapi import status

from app.models.billing import Subscription, SubscriptionPlan, TierConfiguration
from app.models.user import User


class TestSubscriptionCheckoutEndpoint:
    """Integration tests for POST /api/v1/billing/subscriptions/checkout."""

    @pytest.fixture
    def mock_stripe_session(self):
        """Create mock Stripe checkout session."""
        session = MagicMock()
        session.url = "https://checkout.stripe.com/pay/cs_test_integration123"
        session.id = "cs_test_integration123"
        return session

    @pytest.fixture
    def mock_stripe_customer(self):
        """Create mock Stripe customer."""
        customer = MagicMock()
        customer.id = "cus_integration123"
        return customer

    @pytest.mark.asyncio
    async def test_checkout_endpoint_success_free_to_pro(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
        mock_stripe_session,
        mock_stripe_customer,
    ):
        """Test checkout creates session for free user upgrading to pro."""
        # Arrange: Create pro plan
        pro_plan = SubscriptionPlan(
            name="pro_monthly",
            display_name="Pro Monthly",
            price_cents=1000,
            currency="USD",
            monthly_minutes=240,
            billing_interval="month",
            stripe_price_id="price_test_pro_monthly",
            is_active=True,
        )
        db_session.add(pro_plan)
        await db_session.commit()
        await db_session.refresh(pro_plan)

        with patch("app.api.v1.billing.stripe_service") as mock_stripe:
            mock_stripe.get_or_create_customer = AsyncMock(return_value=mock_stripe_customer)
            mock_stripe.create_checkout_session = AsyncMock(return_value=mock_stripe_session)

            # Act
            response = await async_client.post(
                "/api/v1/billing/subscriptions/checkout",
                json={
                    "plan_id": pro_plan.plan_id,
                    "billing_interval": "month",
                    "success_url": "http://localhost:3000/success",
                    "cancel_url": "http://localhost:3000/cancel",
                },
                headers=auth_headers,
            )

            # Assert
            assert response.status_code == status.HTTP_201_CREATED
            data = response.json()
            assert "checkout_url" in data
            assert "session_id" in data
            assert data["checkout_url"] == mock_stripe_session.url
            assert data["session_id"] == mock_stripe_session.id

    @pytest.mark.asyncio
    async def test_checkout_rejects_invalid_plan_id(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
    ):
        """Test checkout returns 400 for invalid plan ID."""
        response = await async_client.post(
            "/api/v1/billing/subscriptions/checkout",
            json={
                "plan_id": 99999,  # Non-existent
                "billing_interval": "month",
                "success_url": "http://localhost:3000/success",
                "cancel_url": "http://localhost:3000/cancel",
            },
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "Invalid plan ID" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_checkout_rejects_already_subscribed_tier(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
    ):
        """Test checkout returns 409 if already on target tier."""
        # Arrange: Create pro plan and subscription
        pro_plan = SubscriptionPlan(
            name="pro_monthly",
            display_name="Pro Monthly",
            price_cents=1000,
            currency="USD",
            monthly_minutes=240,
            billing_interval="month",
            stripe_price_id="price_test_pro",
            is_active=True,
        )
        db_session.add(pro_plan)
        await db_session.flush()

        # Create subscription on pro tier
        from datetime import datetime, timedelta

        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=pro_plan.plan_id,
            tier="pro",
            status="active",
            current_period_start=datetime.utcnow(),
            current_period_end=datetime.utcnow() + timedelta(days=30),
            stripe_subscription_id="sub_test123",
            stripe_customer_id="cus_test123",
        )
        db_session.add(subscription)
        await db_session.commit()

        # Act
        response = await async_client.post(
            "/api/v1/billing/subscriptions/checkout",
            json={
                "plan_id": pro_plan.plan_id,
                "billing_interval": "month",
                "success_url": "http://localhost:3000/success",
                "cancel_url": "http://localhost:3000/cancel",
            },
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == status.HTTP_409_CONFLICT
        assert "Already subscribed" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_checkout_requires_authentication(
        self,
        async_client: AsyncClient,
    ):
        """Test checkout returns 401 without authentication."""
        response = await async_client.post(
            "/api/v1/billing/subscriptions/checkout",
            json={
                "plan_id": 2,
                "billing_interval": "month",
                "success_url": "http://localhost:3000/success",
                "cancel_url": "http://localhost:3000/cancel",
            },
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    async def test_checkout_validates_url_format(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
    ):
        """Test checkout validates URL format in request."""
        response = await async_client.post(
            "/api/v1/billing/subscriptions/checkout",
            json={
                "plan_id": 2,
                "billing_interval": "month",
                "success_url": "not-a-valid-url",
                "cancel_url": "http://localhost:3000/cancel",
            },
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    @pytest.mark.asyncio
    async def test_checkout_validates_billing_interval(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
    ):
        """Test checkout validates billing interval."""
        response = await async_client.post(
            "/api/v1/billing/subscriptions/checkout",
            json={
                "plan_id": 2,
                "billing_interval": "weekly",  # Invalid
                "success_url": "http://localhost:3000/success",
                "cancel_url": "http://localhost:3000/cancel",
            },
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestUpgradeOptionsEndpoint:
    """Integration tests for GET /api/v1/pricing/upgrade-options."""

    @pytest.mark.asyncio
    async def test_upgrade_options_returns_eligible_plans(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
    ):
        """Test upgrade options returns plans for free user."""
        # Arrange: Create tier configurations
        free_tier = TierConfiguration(
            tier_name="free",
            display_name="Free Tier",
            monthly_minutes_quota=30,
            max_podcasts=1,
            max_episode_duration_minutes=15,
            retention_days=30,
            sort_order=1,
            is_active=True,
        )
        pro_tier = TierConfiguration(
            tier_name="pro",
            display_name="Pro Tier",
            monthly_minutes_quota=240,
            max_podcasts=None,
            max_episode_duration_minutes=60,
            retention_days=365,
            can_publish_publicly=True,
            has_analytics=True,
            sort_order=2,
            is_active=True,
        )
        db_session.add_all([free_tier, pro_tier])
        await db_session.flush()

        # Create subscription plans
        pro_monthly = SubscriptionPlan(
            name="pro_monthly",
            display_name="Pro Monthly",
            price_cents=1000,
            currency="USD",
            monthly_minutes=240,
            billing_interval="month",
            stripe_price_id="price_pro_monthly",
            plan_group_id=1,
            is_active=True,
        )
        pro_annual = SubscriptionPlan(
            name="pro_annual",
            display_name="Pro Annual",
            price_cents=10000,
            currency="USD",
            monthly_minutes=240,
            billing_interval="year",
            stripe_price_id="price_pro_annual",
            plan_group_id=1,
            is_active=True,
        )
        db_session.add_all([pro_monthly, pro_annual])
        await db_session.commit()

        # Act
        response = await async_client.get(
            "/api/v1/pricing/upgrade-options",
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["currentTier"] == "free"
        assert data["currentSortOrder"] == 1
        assert len(data["eligiblePlans"]) == 1
        assert data["eligiblePlans"][0]["tierName"] == "pro"

    @pytest.mark.asyncio
    async def test_upgrade_options_includes_pricing(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
    ):
        """Test upgrade options includes monthly and annual pricing."""
        # Arrange: Create tier config
        free_tier = TierConfiguration(
            tier_name="free",
            display_name="Free Tier",
            monthly_minutes_quota=30,
            max_podcasts=1,
            max_episode_duration_minutes=15,
            retention_days=30,
            sort_order=1,
            is_active=True,
        )
        pro_tier = TierConfiguration(
            tier_name="pro",
            display_name="Pro Tier",
            monthly_minutes_quota=240,
            max_podcasts=None,
            max_episode_duration_minutes=60,
            retention_days=365,
            sort_order=2,
            is_active=True,
        )
        db_session.add_all([free_tier, pro_tier])
        await db_session.flush()

        # Create subscription plans
        pro_monthly = SubscriptionPlan(
            name="pro_monthly",
            display_name="Pro Monthly",
            price_cents=1000,
            currency="USD",
            monthly_minutes=240,
            billing_interval="month",
            stripe_price_id="price_pro_monthly",
            plan_group_id=1,
            is_active=True,
        )
        pro_annual = SubscriptionPlan(
            name="pro_annual",
            display_name="Pro Annual",
            price_cents=10000,
            currency="USD",
            monthly_minutes=240,
            billing_interval="year",
            stripe_price_id="price_pro_annual",
            plan_group_id=1,
            is_active=True,
        )
        db_session.add_all([pro_monthly, pro_annual])
        await db_session.commit()

        # Act
        response = await async_client.get(
            "/api/v1/pricing/upgrade-options",
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        plan = data["eligiblePlans"][0]

        # Check monthly pricing
        assert plan["monthlyPricing"]["priceCents"] == 1000
        assert plan["monthlyPricing"]["billingInterval"] == "month"

        # Check annual pricing with savings
        assert plan["annualPricing"]["priceCents"] == 10000
        assert plan["annualPricing"]["billingInterval"] == "year"
        assert plan["annualPricing"]["monthlyCostCents"] == 833
        assert plan["annualPricing"]["savingsPercent"] == 16

    @pytest.mark.asyncio
    async def test_upgrade_options_includes_features(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
    ):
        """Test upgrade options includes tier features."""
        # Arrange
        free_tier = TierConfiguration(
            tier_name="free",
            display_name="Free Tier",
            monthly_minutes_quota=30,
            max_podcasts=1,
            max_episode_duration_minutes=15,
            retention_days=30,
            sort_order=1,
            is_active=True,
        )
        pro_tier = TierConfiguration(
            tier_name="pro",
            display_name="Pro Tier",
            monthly_minutes_quota=240,
            max_podcasts=None,
            max_episode_duration_minutes=60,
            retention_days=365,
            can_publish_publicly=True,
            has_analytics=True,
            sort_order=2,
            is_active=True,
        )
        db_session.add_all([free_tier, pro_tier])
        await db_session.flush()

        pro_monthly = SubscriptionPlan(
            name="pro_monthly",
            display_name="Pro Monthly",
            price_cents=1000,
            currency="USD",
            monthly_minutes=240,
            billing_interval="month",
            stripe_price_id="price_pro_monthly",
            is_active=True,
        )
        db_session.add(pro_monthly)
        await db_session.commit()

        # Act
        response = await async_client.get(
            "/api/v1/pricing/upgrade-options",
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        features = data["eligiblePlans"][0]["features"]
        assert features["monthlyMinutesQuota"] == 240
        assert features["maxPodcasts"] is None  # Unlimited
        assert features["canPublishPublicly"] is True
        assert features["hasAnalytics"] is True

    @pytest.mark.asyncio
    async def test_upgrade_options_empty_for_top_tier(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
    ):
        """Test upgrade options returns empty for highest tier user."""
        # Arrange: Create creator tier config
        creator_tier = TierConfiguration(
            tier_name="creator",
            display_name="Creator Tier",
            monthly_minutes_quota=600,
            max_podcasts=None,
            max_episode_duration_minutes=120,
            retention_days=365,
            sort_order=3,
            is_active=True,
        )
        db_session.add(creator_tier)
        await db_session.flush()

        # Create creator plan
        creator_plan = SubscriptionPlan(
            name="creator_monthly",
            display_name="Creator Monthly",
            price_cents=2500,
            currency="USD",
            monthly_minutes=600,
            billing_interval="month",
            stripe_price_id="price_creator_monthly",
            is_active=True,
        )
        db_session.add(creator_plan)
        await db_session.flush()

        # Create subscription on creator tier
        from datetime import datetime, timedelta

        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=creator_plan.plan_id,
            tier="creator",
            status="active",
            current_period_start=datetime.utcnow(),
            current_period_end=datetime.utcnow() + timedelta(days=30),
            stripe_subscription_id="sub_creator",
            stripe_customer_id="cus_creator",
        )
        db_session.add(subscription)
        await db_session.commit()

        # Act
        response = await async_client.get(
            "/api/v1/pricing/upgrade-options",
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["currentTier"] == "creator"
        assert data["currentSortOrder"] == 3
        assert len(data["eligiblePlans"]) == 0

    @pytest.mark.asyncio
    async def test_upgrade_options_requires_authentication(
        self,
        async_client: AsyncClient,
    ):
        """Test upgrade options returns 401 without authentication."""
        response = await async_client.get("/api/v1/pricing/upgrade-options")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
