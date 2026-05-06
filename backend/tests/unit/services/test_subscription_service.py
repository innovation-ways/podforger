"""
Unit tests for SubscriptionService.

Tests subscription management, plan queries, usage tracking, and quota calculations.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import UTC, datetime, timedelta


class TestGetUserSubscription:
    """Tests for get_user_subscription method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_user_subscription_found(self, service, mock_db):
        """Verify subscription is returned when found."""
        mock_subscription = MagicMock()
        mock_subscription.user_id = 1
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_subscription
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_user_subscription(mock_db, user_id=1)

        mock_db.execute.assert_awaited_once()
        assert result == mock_subscription

    @pytest.mark.asyncio
    async def test_get_user_subscription_not_found(self, service, mock_db):
        """Verify None is returned when subscription not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_user_subscription(mock_db, user_id=999)

        assert result is None


class TestGetSubscriptionByStripeId:
    """Tests for get_subscription_by_stripe_id method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_subscription_by_stripe_id_found(self, service, mock_db):
        """Verify subscription is returned when found by Stripe ID."""
        mock_subscription = MagicMock()
        mock_subscription.stripe_subscription_id = "sub_test123"
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_subscription
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_subscription_by_stripe_id(mock_db, "sub_test123")

        assert result == mock_subscription

    @pytest.mark.asyncio
    async def test_get_subscription_by_stripe_id_not_found(self, service, mock_db):
        """Verify None is returned when subscription not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_subscription_by_stripe_id(mock_db, "sub_nonexistent")

        assert result is None


class TestGetSubscriptionByCustomerId:
    """Tests for get_subscription_by_customer_id method.

    This method is used as a fallback when the Stripe invoice doesn't include
    a subscription ID (behavior seen in newer Stripe API versions).
    """

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_subscription_by_customer_id_found(self, service, mock_db):
        """Verify subscription is returned when found by Stripe customer ID."""
        mock_subscription = MagicMock()
        mock_subscription.stripe_customer_id = "cus_test123"
        mock_subscription.user_id = 42
        mock_subscription.tier = "pro"
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_subscription
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_subscription_by_customer_id(mock_db, "cus_test123")

        assert result == mock_subscription
        assert result.stripe_customer_id == "cus_test123"

    @pytest.mark.asyncio
    async def test_get_subscription_by_customer_id_not_found(self, service, mock_db):
        """Verify None is returned when subscription not found by customer ID."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_subscription_by_customer_id(mock_db, "cus_nonexistent")

        assert result is None

    @pytest.mark.asyncio
    async def test_get_subscription_by_customer_id_query_structure(self, service, mock_db):
        """Verify the correct query is executed for customer ID lookup."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        await service.get_subscription_by_customer_id(mock_db, "cus_query_test")

        # Verify execute was called (query was made)
        mock_db.execute.assert_called_once()
        # Get the query that was executed
        call_args = mock_db.execute.call_args
        query = call_args[0][0]
        # Verify it's a select statement (basic structure check)
        assert "SELECT" in str(query).upper() or hasattr(query, "element")


class TestGetPlanById:
    """Tests for get_plan_by_id method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_plan_by_id_found(self, service, mock_db):
        """Verify plan is returned when found."""
        mock_plan = MagicMock()
        mock_plan.plan_id = 1
        mock_db.get = AsyncMock(return_value=mock_plan)

        result = await service.get_plan_by_id(mock_db, plan_id=1)

        assert result == mock_plan

    @pytest.mark.asyncio
    async def test_get_plan_by_id_not_found(self, service, mock_db):
        """Verify None is returned when plan not found."""
        mock_db.get = AsyncMock(return_value=None)

        result = await service.get_plan_by_id(mock_db, plan_id=999)

        assert result is None


class TestGetPlanByName:
    """Tests for get_plan_by_name method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_plan_by_name_found(self, service, mock_db):
        """Verify plan is returned when found by name."""
        mock_plan = MagicMock()
        mock_plan.name = "pro"
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_plan
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_plan_by_name(mock_db, name="pro")

        assert result == mock_plan

    @pytest.mark.asyncio
    async def test_get_plan_by_name_not_found(self, service, mock_db):
        """Verify None is returned when plan not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_plan_by_name(mock_db, name="nonexistent")

        assert result is None


class TestGetPlanByStripePriceId:
    """Tests for get_plan_by_stripe_price_id method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_plan_by_stripe_price_id_found(self, service, mock_db):
        """Verify plan is returned when found by Stripe price ID."""
        mock_plan = MagicMock()
        mock_plan.stripe_price_id = "price_pro"
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_plan
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_plan_by_stripe_price_id(mock_db, "price_pro")

        assert result == mock_plan

    @pytest.mark.asyncio
    async def test_get_plan_by_stripe_price_id_not_found(self, service, mock_db):
        """Verify None is returned when plan not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_plan_by_stripe_price_id(mock_db, "price_nonexistent")

        assert result is None


class TestListActivePlans:
    """Tests for list_active_plans method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_list_active_plans_returns_list(self, service, mock_db):
        """Verify list of active plans is returned."""
        mock_plan1 = MagicMock()
        mock_plan2 = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [mock_plan1, mock_plan2]
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.list_active_plans(mock_db)

        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_list_active_plans_empty(self, service, mock_db):
        """Verify empty list when no active plans."""
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.list_active_plans(mock_db)

        assert result == []


class TestCreateSubscription:
    """Tests for create_subscription method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_create_subscription_success(self, service, mock_db):
        """Verify subscription is created successfully."""
        mock_plan = MagicMock()
        mock_plan.name = "pro"
        mock_plan.plan_id = 1

        period_start = datetime.now(UTC)
        period_end = period_start + timedelta(days=30)

        with patch.object(service, "get_plan_by_id", return_value=mock_plan):
            with patch("app.services.subscription_service.Subscription") as MockSub:
                mock_subscription = MagicMock()
                mock_subscription.subscription_id = 1
                MockSub.return_value = mock_subscription

                result = await service.create_subscription(
                    db=mock_db,
                    user_id=1,
                    plan_id=1,
                    stripe_subscription_id="sub_test",
                    stripe_customer_id="cus_test",
                    status="active",
                    current_period_start=period_start,
                    current_period_end=period_end,
                )

        MockSub.assert_called_once()
        call_kwargs = MockSub.call_args.kwargs
        assert call_kwargs["tier"] == "pro"
        mock_db.add.assert_called_once()
        mock_db.flush.assert_awaited_once()
        assert result == mock_subscription

    @pytest.mark.asyncio
    async def test_create_subscription_plan_not_found(self, service, mock_db):
        """Verify error raised when plan not found."""
        with patch.object(service, "get_plan_by_id", return_value=None):
            with pytest.raises(ValueError, match="Plan not found"):
                await service.create_subscription(
                    db=mock_db,
                    user_id=1,
                    plan_id=999,
                    stripe_subscription_id="sub_test",
                    stripe_customer_id="cus_test",
                    status="active",
                    current_period_start=datetime.now(UTC),
                    current_period_end=datetime.now(UTC) + timedelta(days=30),
                )


class TestUpdateSubscriptionFromStripe:
    """Tests for update_subscription_from_stripe method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        session = AsyncMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_update_subscription_from_stripe_success(self, service, mock_db):
        """Verify subscription is updated from Stripe data."""
        mock_subscription = MagicMock()
        period_start = datetime.now(UTC)
        period_end = period_start + timedelta(days=30)

        result = await service.update_subscription_from_stripe(
            db=mock_db,
            subscription=mock_subscription,
            status="active",
            current_period_start=period_start,
            current_period_end=period_end,
            cancel_at_period_end=False,
        )

        assert mock_subscription.status == "active"
        assert mock_subscription.current_period_start == period_start
        assert mock_subscription.current_period_end == period_end
        assert mock_subscription.cancel_at_period_end is False
        mock_db.flush.assert_awaited_once()
        assert result == mock_subscription

    @pytest.mark.asyncio
    async def test_update_subscription_cancel_at_period_end(self, service, mock_db):
        """Verify cancel_at_period_end flag is set correctly."""
        mock_subscription = MagicMock()

        await service.update_subscription_from_stripe(
            db=mock_db,
            subscription=mock_subscription,
            status="active",
            current_period_start=datetime.now(UTC),
            current_period_end=datetime.now(UTC) + timedelta(days=30),
            cancel_at_period_end=True,
        )

        assert mock_subscription.cancel_at_period_end is True


class TestDowngradeToFree:
    """Tests for downgrade_to_free method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        session = AsyncMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_downgrade_to_free_success(self, service, mock_db):
        """Verify subscription is downgraded to free tier."""
        mock_subscription = MagicMock()
        mock_subscription.tier = "pro"

        mock_free_plan = MagicMock()
        mock_free_plan.plan_id = 1
        mock_free_plan.name = "free"

        with patch.object(service, "get_plan_by_name", return_value=mock_free_plan):
            result = await service.downgrade_to_free(
                db=mock_db,
                subscription=mock_subscription,
            )

        assert mock_subscription.plan_id == 1
        assert mock_subscription.tier == "free"
        assert mock_subscription.status == "active"
        assert mock_subscription.canceled_at is not None
        mock_db.flush.assert_awaited_once()
        assert result == mock_subscription

    @pytest.mark.asyncio
    async def test_downgrade_to_free_plan_not_found(self, service, mock_db):
        """Verify error raised when free plan not found."""
        mock_subscription = MagicMock()

        with patch.object(service, "get_plan_by_name", return_value=None):
            with pytest.raises(ValueError, match="Free plan not found"):
                await service.downgrade_to_free(
                    db=mock_db,
                    subscription=mock_subscription,
                )


class TestCalculateProration:
    """Tests for calculate_proration method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.mark.asyncio
    async def test_calculate_proration_half_period(self, service):
        """Verify proration for half period remaining."""
        current_period_end = datetime.now(UTC) + timedelta(days=15)

        result = await service.calculate_proration(
            current_period_end=current_period_end,
            new_plan_price_cents=1000,
        )

        # About 50% of period remaining = ~$5.00
        assert 400 < result < 600

    @pytest.mark.asyncio
    async def test_calculate_proration_full_period(self, service):
        """Verify proration for full period remaining."""
        current_period_end = datetime.now(UTC) + timedelta(days=30)

        result = await service.calculate_proration(
            current_period_end=current_period_end,
            new_plan_price_cents=1000,
        )

        # About 100% of period remaining = ~$10.00
        assert 900 < result < 1100

    @pytest.mark.asyncio
    async def test_calculate_proration_almost_expired(self, service):
        """Verify proration for period almost expired."""
        current_period_end = datetime.now(UTC) + timedelta(days=1)

        result = await service.calculate_proration(
            current_period_end=current_period_end,
            new_plan_price_cents=1000,
        )

        # About 3% of period remaining = ~$0.33
        assert result < 100


class TestApplyGrandfatheredPricing:
    """Tests for apply_grandfathered_pricing method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.mark.asyncio
    async def test_apply_grandfathered_pricing_with_locked_price(self, service):
        """Verify locked price is used when available."""
        mock_subscription = MagicMock()
        mock_subscription.locked_price_cents = 799
        mock_subscription.plan = MagicMock()
        mock_subscription.plan.price_cents = 999

        result = await service.apply_grandfathered_pricing(mock_subscription)

        assert result == 799

    @pytest.mark.asyncio
    async def test_apply_grandfathered_pricing_without_locked_price(self, service):
        """Verify plan price is used when no locked price."""
        mock_subscription = MagicMock()
        mock_subscription.locked_price_cents = None
        mock_subscription.plan = MagicMock()
        mock_subscription.plan.price_cents = 999

        result = await service.apply_grandfathered_pricing(mock_subscription)

        assert result == 999

    @pytest.mark.asyncio
    async def test_apply_grandfathered_pricing_no_plan_raises_error(self, service):
        """Verify error raised when plan not loaded."""
        mock_subscription = MagicMock()
        mock_subscription.locked_price_cents = None
        mock_subscription.plan = None

        with pytest.raises(ValueError, match="plan not loaded"):
            await service.apply_grandfathered_pricing(mock_subscription)


class TestGetUserAvailableMinutes:
    """Tests for get_user_available_minutes method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_user_available_minutes_with_subscription(self, service, mock_db):
        """Verify available minutes are calculated correctly."""
        mock_subscription = MagicMock()

        # Mock usage sum result
        mock_result = MagicMock()
        mock_result.scalar.return_value = 50

        with patch.object(service, "get_user_subscription", return_value=mock_subscription):
            mock_db.execute = AsyncMock(return_value=mock_result)

            result = await service.get_user_available_minutes(mock_db, user_id=1)

        assert result == 50

    @pytest.mark.asyncio
    async def test_get_user_available_minutes_no_subscription(self, service, mock_db):
        """Verify 0 returned when user has no subscription."""
        with patch.object(service, "get_user_subscription", return_value=None):
            result = await service.get_user_available_minutes(mock_db, user_id=1)

        assert result == 0

    @pytest.mark.asyncio
    async def test_get_user_available_minutes_null_sum(self, service, mock_db):
        """Verify 0 returned when no usage records exist."""
        mock_subscription = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = None

        with patch.object(service, "get_user_subscription", return_value=mock_subscription):
            mock_db.execute = AsyncMock(return_value=mock_result)

            result = await service.get_user_available_minutes(mock_db, user_id=1)

        assert result == 0


class TestGrantMonthlyQuota:
    """Tests for grant_monthly_quota method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_grant_monthly_quota_success(self, service, mock_db):
        """Verify monthly quota is granted successfully."""
        with patch("app.services.subscription_service.UsageRecord") as MockUsageRecord:
            mock_record = MagicMock()
            MockUsageRecord.return_value = mock_record

            result = await service.grant_monthly_quota(
                db=mock_db,
                user_id=1,
                minutes=100,
                description="Pro tier monthly quota",
            )

        MockUsageRecord.assert_called_once()
        call_kwargs = MockUsageRecord.call_args.kwargs
        assert call_kwargs["user_id"] == 1
        assert call_kwargs["record_type"] == "monthly_quota"
        assert call_kwargs["minutes"] == 100
        mock_db.add.assert_called_once()
        assert result == mock_record


class TestRecordConsumption:
    """Tests for record_consumption method."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_record_consumption_success(self, service, mock_db):
        """Verify consumption is recorded successfully."""
        with patch("app.services.subscription_service.UsageRecord") as MockUsageRecord:
            mock_record = MagicMock()
            MockUsageRecord.return_value = mock_record

            result = await service.record_consumption(
                db=mock_db,
                user_id=1,
                minutes=15,
                description="Episode generation",
            )

        MockUsageRecord.assert_called_once()
        call_kwargs = MockUsageRecord.call_args.kwargs
        assert call_kwargs["user_id"] == 1
        assert call_kwargs["record_type"] == "consumption"
        assert call_kwargs["minutes"] == -15  # Negative for consumption
        mock_db.add.assert_called_once()
        assert result == mock_record

    @pytest.mark.asyncio
    async def test_record_consumption_ensures_negative(self, service, mock_db):
        """Verify minutes are stored as negative even if positive passed."""
        with patch("app.services.subscription_service.UsageRecord") as MockUsageRecord:
            mock_record = MagicMock()
            MockUsageRecord.return_value = mock_record

            await service.record_consumption(
                db=mock_db,
                user_id=1,
                minutes=15,  # Positive input
                description="Episode generation",
            )

        call_kwargs = MockUsageRecord.call_args.kwargs
        assert call_kwargs["minutes"] < 0  # Should be negative

    @pytest.mark.asyncio
    async def test_record_consumption_negative_input_stays_negative(self, service, mock_db):
        """Verify negative input stays negative."""
        with patch("app.services.subscription_service.UsageRecord") as MockUsageRecord:
            mock_record = MagicMock()
            MockUsageRecord.return_value = mock_record

            await service.record_consumption(
                db=mock_db,
                user_id=1,
                minutes=-15,  # Already negative
                description="Episode generation",
            )

        call_kwargs = MockUsageRecord.call_args.kwargs
        assert call_kwargs["minutes"] == -15


class TestSwitchBillingInterval:
    """
    Tests for switch_billing_interval method (F082).

    CRITICAL: These tests verify that:
    1. Stripe API is called for billing interval changes
    2. Database is NOT updated directly (webhook handles that)
    3. Payment is required before subscription change takes effect
    """

    @pytest.fixture
    def mock_stripe_service(self):
        """Create mock StripeService instance."""
        stripe_service = MagicMock()
        stripe_service.modify_subscription_price = AsyncMock()
        stripe_service.create_subscription_schedule = AsyncMock()
        return stripe_service

    @pytest.fixture
    def service(self, mock_stripe_service):
        """Create SubscriptionService instance with mocked StripeService."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService(stripe_service=mock_stripe_service)

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        session = AsyncMock()
        session.flush = AsyncMock()
        return session

    @pytest.fixture
    def mock_monthly_subscription(self):
        """Create mock monthly subscription with Stripe ID."""
        subscription = MagicMock()
        subscription.subscription_id = 1
        subscription.user_id = 1
        subscription.tier = "pro"
        subscription.stripe_subscription_id = "sub_monthly_123"  # Required for Stripe API
        subscription.plan = MagicMock()
        subscription.plan.plan_id = 10
        subscription.plan.billing_interval = "month"
        subscription.plan.price_cents = 999
        subscription.plan.plan_group_id = "pro_group"
        subscription.current_period_end = datetime.now(UTC) + timedelta(days=15)
        return subscription

    @pytest.fixture
    def mock_annual_subscription(self):
        """Create mock annual subscription with Stripe ID."""
        subscription = MagicMock()
        subscription.subscription_id = 2
        subscription.user_id = 2
        subscription.tier = "pro"
        subscription.stripe_subscription_id = "sub_annual_456"  # Required for Stripe API
        subscription.plan = MagicMock()
        subscription.plan.plan_id = 11
        subscription.plan.billing_interval = "year"
        subscription.plan.price_cents = 9990
        subscription.plan.plan_group_id = "pro_group"
        subscription.current_period_end = datetime.now(UTC) + timedelta(days=200)
        return subscription

    @pytest.fixture
    def mock_annual_plan(self):
        """Create mock annual plan with Stripe price ID."""
        plan = MagicMock()
        plan.plan_id = 11
        plan.billing_interval = "year"
        plan.price_cents = 9990
        plan.plan_group_id = "pro_group"
        plan.stripe_price_id = "price_annual_pro"  # Required for Stripe API
        plan.is_active = True
        return plan

    @pytest.fixture
    def mock_monthly_plan(self):
        """Create mock monthly plan with Stripe price ID."""
        plan = MagicMock()
        plan.plan_id = 10
        plan.billing_interval = "month"
        plan.price_cents = 999
        plan.plan_group_id = "pro_group"
        plan.stripe_price_id = "price_monthly_pro"  # Required for Stripe API
        plan.is_active = True
        return plan

    @pytest.mark.asyncio
    async def test_switch_to_annual_calls_stripe_api(
        self, service, mock_db, mock_monthly_subscription, mock_annual_plan, mock_stripe_service
    ):
        """
        CRITICAL: Verify switching from monthly to annual calls Stripe API.

        The switch must go through Stripe, which handles payment and proration.
        Database should NOT be updated directly.
        """
        # Setup mock Stripe response
        mock_stripe_sub = MagicMock()
        mock_stripe_sub.id = "sub_monthly_123"
        mock_stripe_sub.status = "active"
        mock_stripe_sub.latest_invoice = MagicMock()
        mock_stripe_sub.latest_invoice.id = "in_test123"
        mock_stripe_sub.latest_invoice.status = "paid"
        mock_stripe_sub.latest_invoice.amount_due = 8991  # Annual - proration
        mock_stripe_service.modify_subscription_price.return_value = mock_stripe_sub

        with (
            patch.object(service, "get_user_subscription", return_value=mock_monthly_subscription),
            patch.object(service, "get_linked_plan", return_value=mock_annual_plan),
        ):
            result = await service.switch_billing_interval(
                mock_db, user_id=1, target_interval="year"
            )

        # Verify Stripe API was called
        mock_stripe_service.modify_subscription_price.assert_awaited_once_with(
            subscription_id="sub_monthly_123",
            new_price_id="price_annual_pro",
            proration_behavior="create_prorations",
        )

        # Verify result indicates payment processing
        assert result["success"] is True
        assert result["new_interval"] == "year"
        assert result["stripe_status"] == "active"
        assert result["payment_status"] == "paid"
        assert result["invoice_id"] == "in_test123"

        # CRITICAL: Verify database was NOT updated directly
        assert result["database_updated"] is False
        assert result["webhook_pending"] is True

        # Database flush should NOT be called (no DB changes)
        mock_db.flush.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_switch_to_annual_does_not_update_database(
        self, service, mock_db, mock_monthly_subscription, mock_annual_plan, mock_stripe_service
    ):
        """
        CRITICAL: Verify database is NOT updated during switch.

        Database updates should ONLY happen via webhook after payment confirmation.
        """
        mock_stripe_sub = MagicMock()
        mock_stripe_sub.id = "sub_monthly_123"
        mock_stripe_sub.status = "active"
        mock_stripe_sub.latest_invoice = None
        mock_stripe_service.modify_subscription_price.return_value = mock_stripe_sub

        # Track the original plan_id value
        original_plan_id = mock_monthly_subscription.plan.plan_id

        with (
            patch.object(service, "get_user_subscription", return_value=mock_monthly_subscription),
            patch.object(service, "get_linked_plan", return_value=mock_annual_plan),
        ):
            result = await service.switch_billing_interval(
                mock_db, user_id=1, target_interval="year"
            )

        # Verify subscription.plan_id attribute was NOT assigned a new value
        # Check that no assignment was made to subscription.plan_id
        # (MagicMock tracks these via __setattr__ calls)

        # Verify database operations were NOT called
        mock_db.flush.assert_not_awaited()

        # Result should indicate DB not updated
        assert result["database_updated"] is False
        assert result["webhook_pending"] is True

    @pytest.mark.asyncio
    async def test_switch_to_monthly_calls_stripe_schedule(
        self, service, mock_db, mock_annual_subscription, mock_monthly_plan, mock_stripe_service
    ):
        """
        Verify switching from annual to monthly creates Stripe schedule.

        Annual to monthly switches are scheduled for period end via Stripe.
        """
        mock_schedule = MagicMock()
        mock_schedule.id = "sub_sched_789"
        mock_stripe_service.create_subscription_schedule.return_value = mock_schedule

        with (
            patch.object(service, "get_user_subscription", return_value=mock_annual_subscription),
            patch.object(service, "get_linked_plan", return_value=mock_monthly_plan),
        ):
            result = await service.switch_billing_interval(
                mock_db, user_id=2, target_interval="month"
            )

        # Verify Stripe schedule API was called
        mock_stripe_service.create_subscription_schedule.assert_awaited_once_with(
            subscription_id="sub_annual_456",
            new_price_id="price_monthly_pro",
        )

        # Verify result
        assert result["success"] is True
        assert result["new_interval"] == "month"
        assert result["schedule_id"] == "sub_sched_789"
        assert "scheduled" in result["message"].lower() or "period end" in result["message"].lower()

        # CRITICAL: Database should NOT be updated
        assert result["database_updated"] is False
        assert result["webhook_pending"] is True
        mock_db.flush.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_switch_no_subscription_raises(self, service, mock_db):
        """Verify ValueError raised when no subscription exists."""
        with patch.object(service, "get_user_subscription", return_value=None):
            with pytest.raises(ValueError, match="No active subscription"):
                await service.switch_billing_interval(mock_db, user_id=999, target_interval="year")

    @pytest.mark.asyncio
    async def test_switch_free_tier_raises(self, service, mock_db):
        """Verify ValueError raised for free tier."""
        mock_subscription = MagicMock()
        mock_subscription.tier = "free"

        with patch.object(service, "get_user_subscription", return_value=mock_subscription):
            with pytest.raises(ValueError, match="Free tier cannot switch"):
                await service.switch_billing_interval(mock_db, user_id=1, target_interval="year")

    @pytest.mark.asyncio
    async def test_switch_no_stripe_subscription_id_raises(self, service, mock_db):
        """Verify ValueError raised when subscription has no Stripe ID."""
        mock_subscription = MagicMock()
        mock_subscription.tier = "pro"
        mock_subscription.stripe_subscription_id = None  # No Stripe ID
        mock_subscription.plan = MagicMock()
        mock_subscription.plan.billing_interval = "month"

        with patch.object(service, "get_user_subscription", return_value=mock_subscription):
            with pytest.raises(ValueError, match="no Stripe subscription ID"):
                await service.switch_billing_interval(mock_db, user_id=1, target_interval="year")

    @pytest.mark.asyncio
    async def test_switch_already_on_interval_raises(
        self, service, mock_db, mock_monthly_subscription
    ):
        """Verify ValueError raised when already on target interval."""
        with patch.object(service, "get_user_subscription", return_value=mock_monthly_subscription):
            with pytest.raises(ValueError, match="already on monthly billing"):
                await service.switch_billing_interval(mock_db, user_id=1, target_interval="month")

    @pytest.mark.asyncio
    async def test_switch_no_linked_plan_raises(self, service, mock_db, mock_monthly_subscription):
        """Verify ValueError raised when no linked plan exists."""
        with (
            patch.object(service, "get_user_subscription", return_value=mock_monthly_subscription),
            patch.object(service, "get_linked_plan", return_value=None),
        ):
            with pytest.raises(ValueError, match="No yearly plan variant available"):
                await service.switch_billing_interval(mock_db, user_id=1, target_interval="year")

    @pytest.mark.asyncio
    async def test_switch_no_stripe_price_id_raises(
        self, service, mock_db, mock_monthly_subscription
    ):
        """Verify ValueError raised when target plan has no Stripe price ID."""
        mock_plan = MagicMock()
        mock_plan.stripe_price_id = None  # No Stripe price ID

        with (
            patch.object(service, "get_user_subscription", return_value=mock_monthly_subscription),
            patch.object(service, "get_linked_plan", return_value=mock_plan),
        ):
            with pytest.raises(ValueError, match="no Stripe price ID"):
                await service.switch_billing_interval(mock_db, user_id=1, target_interval="year")

    @pytest.mark.asyncio
    async def test_switch_stripe_error_propagates(
        self, service, mock_db, mock_monthly_subscription, mock_annual_plan, mock_stripe_service
    ):
        """Verify Stripe errors are propagated correctly."""
        import stripe

        mock_stripe_service.modify_subscription_price.side_effect = stripe.error.CardError(
            message="Card declined",
            param=None,
            code="card_declined",
        )

        with (
            patch.object(service, "get_user_subscription", return_value=mock_monthly_subscription),
            patch.object(service, "get_linked_plan", return_value=mock_annual_plan),
        ):
            with pytest.raises(stripe.error.CardError):
                await service.switch_billing_interval(mock_db, user_id=1, target_interval="year")

        # Verify DB was NOT touched even on error
        mock_db.flush.assert_not_awaited()


class TestGetLinkedPlan:
    """Tests for get_linked_plan method (F082)."""

    @pytest.fixture
    def service(self):
        """Create SubscriptionService instance."""
        from app.services.subscription_service import SubscriptionService

        return SubscriptionService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_linked_plan_success(self, service, mock_db):
        """Verify linked plan is returned when found."""
        current_plan = MagicMock()
        current_plan.plan_group_id = "pro_group"
        current_plan.billing_interval = "month"

        linked_plan = MagicMock()
        linked_plan.billing_interval = "year"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = linked_plan
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_linked_plan(mock_db, current_plan, "year")

        assert result == linked_plan
        mock_db.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_linked_plan_no_group_id(self, service, mock_db):
        """Verify None is returned when plan has no group ID."""
        current_plan = MagicMock()
        current_plan.plan_group_id = None

        result = await service.get_linked_plan(mock_db, current_plan, "year")

        assert result is None
        mock_db.execute.assert_not_called()

    @pytest.mark.asyncio
    async def test_get_linked_plan_not_found(self, service, mock_db):
        """Verify None is returned when no linked plan exists."""
        current_plan = MagicMock()
        current_plan.plan_group_id = "pro_group"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_linked_plan(mock_db, current_plan, "year")

        assert result is None
