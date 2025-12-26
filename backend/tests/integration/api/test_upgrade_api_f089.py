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
        from datetime import datetime, timedelta, timezone

        now = datetime.now(timezone.utc)
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=pro_plan.plan_id,
            tier="pro",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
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
    async def test_checkout_allows_resubscription_after_expiration(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
        mock_stripe_session,
        mock_stripe_customer,
    ):
        """Test checkout allows re-subscribing to Pro after subscription expires.

        F089-FIX: Users with expired Pro subscriptions should be able to
        re-subscribe to Pro instead of getting "Already subscribed" error.
        """
        from datetime import datetime, timedelta, timezone

        # Arrange: Create pro plan
        pro_plan = SubscriptionPlan(
            name="pro_monthly",
            display_name="Pro Monthly",
            price_cents=1000,
            currency="USD",
            monthly_minutes=240,
            billing_interval="month",
            stripe_price_id="price_test_pro_monthly_resub",
            is_active=True,
        )
        db_session.add(pro_plan)
        await db_session.flush()

        # Create EXPIRED Pro subscription
        now = datetime.now(timezone.utc)
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=pro_plan.plan_id,
            tier="pro",  # Was on Pro tier
            status="active",  # Status still shows active
            current_period_start=now - timedelta(days=60),
            current_period_end=now - timedelta(days=30),  # Expired 30 days ago
            stripe_subscription_id="sub_expired_resub",
            stripe_customer_id="cus_expired_resub",
        )
        db_session.add(subscription)
        await db_session.commit()

        with patch("app.api.v1.billing.stripe_service") as mock_stripe:
            mock_stripe.get_or_create_customer = AsyncMock(return_value=mock_stripe_customer)
            mock_stripe.create_checkout_session = AsyncMock(return_value=mock_stripe_session)

            # Act: Try to checkout for Pro tier again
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

            # Assert: Should succeed (not 409 Conflict)
            assert response.status_code == status.HTTP_201_CREATED
            data = response.json()
            assert "checkout_url" in data
            assert "session_id" in data

    @pytest.mark.asyncio
    async def test_checkout_allows_resubscription_after_cancellation(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
        mock_stripe_session,
        mock_stripe_customer,
    ):
        """Test checkout allows re-subscribing to Pro after subscription is canceled.

        F089-FIX: Users with canceled subscriptions should be able to
        re-subscribe to the same tier.
        """
        from datetime import datetime, timedelta, timezone

        # Arrange: Create pro plan
        pro_plan = SubscriptionPlan(
            name="pro_monthly",
            display_name="Pro Monthly",
            price_cents=1000,
            currency="USD",
            monthly_minutes=240,
            billing_interval="month",
            stripe_price_id="price_test_pro_monthly_cancel",
            is_active=True,
        )
        db_session.add(pro_plan)
        await db_session.flush()

        # Create CANCELED Pro subscription (period not yet expired)
        now = datetime.now(timezone.utc)
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=pro_plan.plan_id,
            tier="pro",
            status="canceled",  # Subscription is canceled
            current_period_start=now - timedelta(days=15),
            current_period_end=now + timedelta(days=15),  # Period still valid
            stripe_subscription_id="sub_canceled_resub",
            stripe_customer_id="cus_canceled_resub",
        )
        db_session.add(subscription)
        await db_session.commit()

        with patch("app.api.v1.billing.stripe_service") as mock_stripe:
            mock_stripe.get_or_create_customer = AsyncMock(return_value=mock_stripe_customer)
            mock_stripe.create_checkout_session = AsyncMock(return_value=mock_stripe_session)

            # Act: Try to checkout for Pro tier again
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

            # Assert: Should succeed (not 409 Conflict)
            assert response.status_code == status.HTTP_201_CREATED
            data = response.json()
            assert "checkout_url" in data

    @pytest.mark.asyncio
    async def test_checkout_allows_resubscription_after_past_due(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
        mock_stripe_session,
        mock_stripe_customer,
    ):
        """Test checkout allows re-subscribing after past_due subscription.

        F089-FIX: Users with past_due subscriptions should be able to
        re-subscribe.
        """
        from datetime import datetime, timedelta, timezone

        # Arrange: Create pro plan
        pro_plan = SubscriptionPlan(
            name="pro_monthly",
            display_name="Pro Monthly",
            price_cents=1000,
            currency="USD",
            monthly_minutes=240,
            billing_interval="month",
            stripe_price_id="price_test_pro_monthly_past_due",
            is_active=True,
        )
        db_session.add(pro_plan)
        await db_session.flush()

        # Create past_due subscription
        now = datetime.now(timezone.utc)
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=pro_plan.plan_id,
            tier="pro",
            status="past_due",  # Payment failed
            current_period_start=now - timedelta(days=35),
            current_period_end=now - timedelta(days=5),
            stripe_subscription_id="sub_past_due_resub",
            stripe_customer_id="cus_past_due_resub",
        )
        db_session.add(subscription)
        await db_session.commit()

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

            # Assert: Should succeed
            assert response.status_code == status.HTTP_201_CREATED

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
        from datetime import datetime, timedelta, timezone

        now = datetime.now(timezone.utc)
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=creator_plan.plan_id,
            tier="creator",
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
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


class TestUpgradeOptionsExpiredSubscription:
    """Integration tests for F089-FIX: Expired subscription handling.

    Bug fix: Users with expired Pro subscriptions should see Pro as an upgrade option
    instead of "You're on our highest tier!" message.
    """

    @pytest.mark.asyncio
    async def test_expired_pro_subscription_shows_upgrade_options(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
    ):
        """Test that user with expired Pro subscription sees Pro as upgrade option.

        This is the core bug fix test:
        - User previously had Pro subscription (tier='pro', sort_order=2)
        - Subscription expired (current_period_end < now)
        - User should be treated as Free tier (sort_order=1)
        - Pro should appear in eligible plans
        """
        from datetime import datetime, timedelta, timezone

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

        # Create subscription plan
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
        await db_session.flush()

        # Create EXPIRED Pro subscription (current_period_end in the past)
        now = datetime.now(timezone.utc)
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=pro_monthly.plan_id,
            tier="pro",  # Was Pro tier
            status="active",  # Status is still active
            current_period_start=now - timedelta(days=60),  # Started 60 days ago
            current_period_end=now - timedelta(days=30),  # Expired 30 days ago
            stripe_subscription_id="sub_expired_pro",
            stripe_customer_id="cus_expired",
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

        # Should be treated as Free tier since subscription expired
        assert data["currentTier"] == "free"
        assert data["currentSortOrder"] == 1

        # Should see Pro as an upgrade option
        assert len(data["eligiblePlans"]) >= 1
        tier_names = [plan["tierName"] for plan in data["eligiblePlans"]]
        assert "pro" in tier_names

    @pytest.mark.asyncio
    async def test_canceled_subscription_shows_upgrade_options(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
    ):
        """Test that user with canceled subscription sees upgrade options.

        Even if current_period_end hasn't passed, status='canceled' should
        treat user as Free tier.
        """
        from datetime import datetime, timedelta, timezone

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
            sort_order=2,
            is_active=True,
        )
        db_session.add_all([free_tier, pro_tier])
        await db_session.flush()

        # Create subscription plan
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
        await db_session.flush()

        # Create CANCELED subscription (period still valid, but status canceled)
        now = datetime.now(timezone.utc)
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=pro_monthly.plan_id,
            tier="pro",
            status="canceled",  # Canceled subscription
            current_period_start=now - timedelta(days=15),
            current_period_end=now + timedelta(days=15),  # Still within period
            stripe_subscription_id="sub_canceled_pro",
            stripe_customer_id="cus_canceled",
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

        # Should be treated as Free tier since subscription is canceled
        assert data["currentTier"] == "free"
        assert len(data["eligiblePlans"]) >= 1

    @pytest.mark.asyncio
    async def test_past_due_subscription_shows_upgrade_options(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
    ):
        """Test that user with past_due subscription sees upgrade options."""
        from datetime import datetime, timedelta, timezone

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
        await db_session.flush()

        # Create past_due subscription
        now = datetime.now(timezone.utc)
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=pro_monthly.plan_id,
            tier="pro",
            status="past_due",  # Payment failed
            current_period_start=now - timedelta(days=35),
            current_period_end=now - timedelta(days=5),
            stripe_subscription_id="sub_past_due",
            stripe_customer_id="cus_past_due",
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

        # Should be treated as Free tier since subscription is past_due
        assert data["currentTier"] == "free"
        assert len(data["eligiblePlans"]) >= 1

    @pytest.mark.asyncio
    async def test_active_non_expired_subscription_keeps_tier(
        self,
        async_client: AsyncClient,
        test_user: User,
        auth_headers: dict,
        db_session,
    ):
        """Test that active, non-expired Pro subscription shows correct tier.

        This is a positive control test - active subscriptions should work correctly.
        """
        from datetime import datetime, timedelta, timezone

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
            sort_order=2,
            is_active=True,
        )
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
        db_session.add_all([free_tier, pro_tier, creator_tier])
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
        creator_monthly = SubscriptionPlan(
            name="creator_monthly",
            display_name="Creator Monthly",
            price_cents=2500,
            currency="USD",
            monthly_minutes=600,
            billing_interval="month",
            stripe_price_id="price_creator_monthly",
            is_active=True,
        )
        db_session.add_all([pro_monthly, creator_monthly])
        await db_session.flush()

        # Create ACTIVE subscription (not expired)
        now = datetime.now(timezone.utc)
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=pro_monthly.plan_id,
            tier="pro",
            status="active",  # Active
            current_period_start=now - timedelta(days=15),
            current_period_end=now + timedelta(days=15),  # 15 days remaining
            stripe_subscription_id="sub_active_pro",
            stripe_customer_id="cus_active",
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

        # Should be correctly identified as Pro tier
        assert data["currentTier"] == "pro"
        assert data["currentSortOrder"] == 2

        # Should only see Creator as upgrade option (not Pro)
        tier_names = [plan["tierName"] for plan in data["eligiblePlans"]]
        assert "pro" not in tier_names  # Already on Pro
        assert "creator" in tier_names  # Can upgrade to Creator
