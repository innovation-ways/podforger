"""
Unit tests for SubscriptionService.

Tests subscription management, plan queries, usage tracking, and quota calculations.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta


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

        period_start = datetime.utcnow()
        period_end = period_start + timedelta(days=30)

        with patch.object(service, 'get_plan_by_id', return_value=mock_plan):
            with patch('app.services.subscription_service.Subscription') as MockSub:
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
        assert call_kwargs['tier'] == "pro"
        mock_db.add.assert_called_once()
        mock_db.flush.assert_awaited_once()
        assert result == mock_subscription

    @pytest.mark.asyncio
    async def test_create_subscription_plan_not_found(self, service, mock_db):
        """Verify error raised when plan not found."""
        with patch.object(service, 'get_plan_by_id', return_value=None):
            with pytest.raises(ValueError, match="Plan not found"):
                await service.create_subscription(
                    db=mock_db,
                    user_id=1,
                    plan_id=999,
                    stripe_subscription_id="sub_test",
                    stripe_customer_id="cus_test",
                    status="active",
                    current_period_start=datetime.utcnow(),
                    current_period_end=datetime.utcnow() + timedelta(days=30),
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
        period_start = datetime.utcnow()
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
            current_period_start=datetime.utcnow(),
            current_period_end=datetime.utcnow() + timedelta(days=30),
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

        with patch.object(service, 'get_plan_by_name', return_value=mock_free_plan):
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

        with patch.object(service, 'get_plan_by_name', return_value=None):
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
        current_period_end = datetime.utcnow() + timedelta(days=15)

        result = await service.calculate_proration(
            current_period_end=current_period_end,
            new_plan_price_cents=1000,
        )

        # About 50% of period remaining = ~$5.00
        assert 400 < result < 600

    @pytest.mark.asyncio
    async def test_calculate_proration_full_period(self, service):
        """Verify proration for full period remaining."""
        current_period_end = datetime.utcnow() + timedelta(days=30)

        result = await service.calculate_proration(
            current_period_end=current_period_end,
            new_plan_price_cents=1000,
        )

        # About 100% of period remaining = ~$10.00
        assert 900 < result < 1100

    @pytest.mark.asyncio
    async def test_calculate_proration_almost_expired(self, service):
        """Verify proration for period almost expired."""
        current_period_end = datetime.utcnow() + timedelta(days=1)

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

        with patch.object(service, 'get_user_subscription', return_value=mock_subscription):
            mock_db.execute = AsyncMock(return_value=mock_result)

            result = await service.get_user_available_minutes(mock_db, user_id=1)

        assert result == 50

    @pytest.mark.asyncio
    async def test_get_user_available_minutes_no_subscription(self, service, mock_db):
        """Verify 0 returned when user has no subscription."""
        with patch.object(service, 'get_user_subscription', return_value=None):
            result = await service.get_user_available_minutes(mock_db, user_id=1)

        assert result == 0

    @pytest.mark.asyncio
    async def test_get_user_available_minutes_null_sum(self, service, mock_db):
        """Verify 0 returned when no usage records exist."""
        mock_subscription = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = None

        with patch.object(service, 'get_user_subscription', return_value=mock_subscription):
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
        with patch('app.services.subscription_service.UsageRecord') as MockUsageRecord:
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
        assert call_kwargs['user_id'] == 1
        assert call_kwargs['record_type'] == "monthly_quota"
        assert call_kwargs['minutes'] == 100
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
        with patch('app.services.subscription_service.UsageRecord') as MockUsageRecord:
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
        assert call_kwargs['user_id'] == 1
        assert call_kwargs['record_type'] == "consumption"
        assert call_kwargs['minutes'] == -15  # Negative for consumption
        mock_db.add.assert_called_once()
        assert result == mock_record

    @pytest.mark.asyncio
    async def test_record_consumption_ensures_negative(self, service, mock_db):
        """Verify minutes are stored as negative even if positive passed."""
        with patch('app.services.subscription_service.UsageRecord') as MockUsageRecord:
            mock_record = MagicMock()
            MockUsageRecord.return_value = mock_record

            await service.record_consumption(
                db=mock_db,
                user_id=1,
                minutes=15,  # Positive input
                description="Episode generation",
            )

        call_kwargs = MockUsageRecord.call_args.kwargs
        assert call_kwargs['minutes'] < 0  # Should be negative

    @pytest.mark.asyncio
    async def test_record_consumption_negative_input_stays_negative(self, service, mock_db):
        """Verify negative input stays negative."""
        with patch('app.services.subscription_service.UsageRecord') as MockUsageRecord:
            mock_record = MagicMock()
            MockUsageRecord.return_value = mock_record

            await service.record_consumption(
                db=mock_db,
                user_id=1,
                minutes=-15,  # Already negative
                description="Episode generation",
            )

        call_kwargs = MockUsageRecord.call_args.kwargs
        assert call_kwargs['minutes'] == -15
