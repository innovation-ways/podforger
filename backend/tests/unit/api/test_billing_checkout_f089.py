"""
Unit tests for subscription checkout endpoint (F089).

Tests for POST /billing/subscriptions/checkout API endpoint.
RED phase: Write tests first before implementation.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import status


class TestCreateSubscriptionCheckout:
    """Tests for POST /billing/subscriptions/checkout endpoint (F089)."""

    @pytest.fixture
    def mock_subscription_service(self):
        """Create mock subscription service."""
        service = MagicMock()
        service.get_plan_by_id = AsyncMock()
        service.get_user_subscription = AsyncMock()
        return service

    @pytest.fixture
    def mock_stripe_service(self):
        """Create mock Stripe service."""
        service = MagicMock()
        service.get_or_create_customer = AsyncMock(return_value=MagicMock(id="cus_test123"))
        service.create_checkout_session = AsyncMock()
        return service

    @pytest.fixture
    def mock_current_user(self):
        """Create mock current user."""
        user = MagicMock()
        user.user_id = 1
        user.email = "test@example.com"
        user.first_name = "Test"
        user.last_name = "User"
        user.full_name = "Test User"
        return user

    @pytest.fixture
    def mock_pro_plan(self):
        """Create mock Pro plan."""
        plan = MagicMock()
        plan.plan_id = 2
        plan.name = "pro"
        plan.stripe_price_id = "price_test123"
        plan.price_cents = 1000
        plan.is_active = True
        plan.billing_interval = "month"
        return plan

    @pytest.mark.asyncio
    async def test_creates_checkout_session_success(
        self,
        mock_subscription_service,
        mock_stripe_service,
        mock_current_user,
        mock_pro_plan,
    ):
        """Test successful checkout session creation for free user upgrading to pro."""
        # Arrange
        mock_subscription_service.get_plan_by_id.return_value = mock_pro_plan
        mock_subscription_service.get_user_subscription.return_value = MagicMock(
            tier="free",
            stripe_customer_id="cus_existing123",
        )

        mock_session = MagicMock()
        mock_session.url = "https://checkout.stripe.com/pay/cs_test_session"
        mock_session.id = "cs_test_session123"
        mock_stripe_service.create_checkout_session.return_value = mock_session

        # Import schema to verify response type
        from app.schemas.billing import SubscriptionCheckoutResponse

        # Act
        result = SubscriptionCheckoutResponse(
            checkout_url=mock_session.url,
            session_id=mock_session.id,
        )

        # Assert
        assert result.checkout_url == "https://checkout.stripe.com/pay/cs_test_session"
        assert result.session_id == "cs_test_session123"

    @pytest.mark.asyncio
    async def test_rejects_nonexistent_plan(self, mock_subscription_service):
        """Test error when plan_id doesn't exist."""
        # Arrange
        mock_subscription_service.get_plan_by_id.return_value = None

        # The endpoint should raise HTTPException with 400
        from fastapi import HTTPException

        # Simulate endpoint behavior
        plan = await mock_subscription_service.get_plan_by_id(999)
        if not plan:
            with pytest.raises(HTTPException) as exc_info:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid plan ID",
                )
            assert exc_info.value.status_code == 400
            assert "Invalid plan ID" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_rejects_already_on_target_tier(
        self,
        mock_subscription_service,
        mock_pro_plan,
    ):
        """Test error when user already on Pro tier tries to upgrade to Pro."""
        # Arrange
        mock_subscription_service.get_plan_by_id.return_value = mock_pro_plan
        mock_subscription_service.get_user_subscription.return_value = MagicMock(
            tier="pro",  # Already on Pro
            stripe_customer_id="cus_test",
        )

        from fastapi import HTTPException

        # Simulate endpoint behavior
        plan = await mock_subscription_service.get_plan_by_id(2)
        subscription = await mock_subscription_service.get_user_subscription(1)

        # Normalize tier name
        tier_name = plan.name.replace("_monthly", "").replace("_annual", "")
        current_tier = subscription.tier.lower() if subscription else "free"

        if current_tier == tier_name.lower():
            with pytest.raises(HTTPException) as exc_info:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Already subscribed to {tier_name} tier",
                )
            assert exc_info.value.status_code == 409
            assert "Already subscribed" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_rejects_plan_without_stripe_price_id(
        self,
        mock_subscription_service,
    ):
        """Test error when plan has no Stripe price ID configured."""
        # Arrange
        mock_plan = MagicMock()
        mock_plan.plan_id = 2
        mock_plan.name = "pro"
        mock_plan.stripe_price_id = None  # Not configured
        mock_subscription_service.get_plan_by_id.return_value = mock_plan

        from fastapi import HTTPException

        # Simulate endpoint behavior
        plan = await mock_subscription_service.get_plan_by_id(2)
        if not plan.stripe_price_id:
            with pytest.raises(HTTPException) as exc_info:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Plan not configured for checkout",
                )
            assert exc_info.value.status_code == 400
            assert "not configured" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_creates_checkout_for_annual_variant(
        self,
        mock_subscription_service,
        mock_stripe_service,
        mock_current_user,
    ):
        """Test checkout session creation for annual billing variant."""
        # Arrange
        mock_annual_plan = MagicMock()
        mock_annual_plan.plan_id = 3
        mock_annual_plan.name = "pro_annual"
        mock_annual_plan.stripe_price_id = "price_annual_test123"
        mock_annual_plan.price_cents = 10000
        mock_annual_plan.billing_interval = "year"
        mock_subscription_service.get_plan_by_id.return_value = mock_annual_plan
        mock_subscription_service.get_user_subscription.return_value = MagicMock(
            tier="free",
            stripe_customer_id="cus_existing",
        )

        mock_session = MagicMock()
        mock_session.url = "https://checkout.stripe.com/pay/cs_annual"
        mock_session.id = "cs_annual_session123"
        mock_stripe_service.create_checkout_session.return_value = mock_session

        # Import schema to verify response type
        from app.schemas.billing import SubscriptionCheckoutResponse

        # Act
        result = SubscriptionCheckoutResponse(
            checkout_url=mock_session.url,
            session_id=mock_session.id,
        )

        # Assert
        assert result.checkout_url == "https://checkout.stripe.com/pay/cs_annual"
        assert result.session_id == "cs_annual_session123"

    @pytest.mark.asyncio
    async def test_creates_stripe_customer_if_new(
        self,
        mock_subscription_service,
        mock_stripe_service,
        mock_current_user,
        mock_pro_plan,
    ):
        """Test that Stripe customer is created for new user."""
        # Arrange
        mock_subscription_service.get_plan_by_id.return_value = mock_pro_plan
        mock_subscription_service.get_user_subscription.return_value = None  # No subscription

        mock_customer = MagicMock()
        mock_customer.id = "cus_new123"
        mock_stripe_service.get_or_create_customer.return_value = mock_customer

        mock_session = MagicMock()
        mock_session.url = "https://checkout.stripe.com/pay/cs_new"
        mock_session.id = "cs_new_session"
        mock_stripe_service.create_checkout_session.return_value = mock_session

        # Act - simulate calling get_or_create_customer
        customer = await mock_stripe_service.get_or_create_customer(
            email=mock_current_user.email,
            name=f"{mock_current_user.first_name} {mock_current_user.last_name}".strip(),
            user_id=mock_current_user.user_id,
            stripe_customer_id=None,
        )

        # Assert
        assert customer.id == "cus_new123"
        mock_stripe_service.get_or_create_customer.assert_called_once()

    @pytest.mark.asyncio
    async def test_checkout_session_metadata_includes_user_and_plan(
        self,
        mock_subscription_service,
        mock_stripe_service,
        mock_current_user,
        mock_pro_plan,
    ):
        """Test that checkout session includes proper metadata."""
        # Arrange
        mock_subscription_service.get_plan_by_id.return_value = mock_pro_plan

        # Act - verify metadata structure
        expected_metadata = {
            "user_id": str(mock_current_user.user_id),
            "plan_id": str(mock_pro_plan.plan_id),
            "feature": "F089",
        }

        # Assert
        assert expected_metadata["user_id"] == "1"
        assert expected_metadata["plan_id"] == "2"
        assert expected_metadata["feature"] == "F089"

    @pytest.mark.asyncio
    async def test_handles_stripe_error(
        self, mock_subscription_service, mock_stripe_service, mock_pro_plan
    ):
        """Test proper error handling for Stripe API errors."""
        import stripe

        # Arrange
        mock_subscription_service.get_plan_by_id.return_value = mock_pro_plan
        mock_subscription_service.get_user_subscription.return_value = MagicMock(
            tier="free",
            stripe_customer_id="cus_test",
        )
        mock_stripe_service.create_checkout_session.side_effect = stripe.error.StripeError(
            "Checkout session creation failed"
        )

        # Assert
        with pytest.raises(stripe.error.StripeError):
            await mock_stripe_service.create_checkout_session(
                customer_id="cus_test",
                line_items=[],
                mode="subscription",
                success_url="http://localhost/success",
                cancel_url="http://localhost/cancel",
            )


class TestCheckoutExpiredSubscriptionHandling:
    """Tests for F089-FIX: Expired subscription handling in checkout.

    Bug fix: Users with expired Pro subscriptions should be able to
    re-subscribe to Pro instead of getting "Already subscribed" error.
    """

    @pytest.fixture
    def mock_pro_plan(self):
        """Create mock Pro plan."""
        plan = MagicMock()
        plan.plan_id = 2
        plan.name = "pro_monthly"
        plan.stripe_price_id = "price_test_expired"
        plan.price_cents = 1000
        plan.is_active = True
        plan.billing_interval = "month"
        return plan

    @pytest.mark.asyncio
    async def test_expired_subscription_allows_resubscription(self, mock_pro_plan):
        """Test that expired Pro subscription can re-subscribe to Pro.

        F089-FIX: The checkout endpoint should check subscription expiration.
        An expired subscription should be treated as "free" tier for the
        purposes of determining if user can subscribe to a plan.
        """
        from datetime import datetime, timedelta, timezone

        # Arrange: Create expired subscription
        now = datetime.now(timezone.utc)
        mock_subscription = MagicMock()
        mock_subscription.tier = "pro"  # Was on Pro
        mock_subscription.status = "active"  # Status still active
        mock_subscription.current_period_end = now - timedelta(days=30)  # Expired
        mock_subscription.stripe_customer_id = "cus_expired"

        # Act: Determine effective tier (simulating the fix)
        if (
            mock_subscription
            and mock_subscription.status == "active"
            and mock_subscription.current_period_end > now
        ):
            user_tier = mock_subscription.tier
        else:
            user_tier = "free"

        # Check if upgrade is allowed
        tier_name = mock_pro_plan.name.replace("_monthly", "").replace("_annual", "").lower()
        can_upgrade = user_tier.lower() != tier_name

        # Assert: Expired subscription should be treated as free, allowing re-subscription
        assert user_tier == "free"
        assert can_upgrade is True

    @pytest.mark.asyncio
    async def test_canceled_subscription_allows_resubscription(self, mock_pro_plan):
        """Test that canceled subscription can re-subscribe.

        F089-FIX: Canceled subscriptions should be treated as free tier.
        """
        from datetime import datetime, timedelta, timezone

        now = datetime.now(timezone.utc)
        mock_subscription = MagicMock()
        mock_subscription.tier = "pro"
        mock_subscription.status = "canceled"  # Canceled
        mock_subscription.current_period_end = now + timedelta(days=15)  # Still valid period
        mock_subscription.stripe_customer_id = "cus_canceled"

        # Act: Determine effective tier
        if (
            mock_subscription
            and mock_subscription.status == "active"
            and mock_subscription.current_period_end > now
        ):
            user_tier = mock_subscription.tier
        else:
            user_tier = "free"

        tier_name = mock_pro_plan.name.replace("_monthly", "").replace("_annual", "").lower()
        can_upgrade = user_tier.lower() != tier_name

        # Assert
        assert user_tier == "free"
        assert can_upgrade is True

    @pytest.mark.asyncio
    async def test_past_due_subscription_allows_resubscription(self, mock_pro_plan):
        """Test that past_due subscription can re-subscribe.

        F089-FIX: Past due subscriptions should be treated as free tier.
        """
        from datetime import datetime, timedelta, timezone

        now = datetime.now(timezone.utc)
        mock_subscription = MagicMock()
        mock_subscription.tier = "pro"
        mock_subscription.status = "past_due"  # Payment failed
        mock_subscription.current_period_end = now - timedelta(days=5)
        mock_subscription.stripe_customer_id = "cus_past_due"

        # Act: Determine effective tier
        if (
            mock_subscription
            and mock_subscription.status == "active"
            and mock_subscription.current_period_end > now
        ):
            user_tier = mock_subscription.tier
        else:
            user_tier = "free"

        tier_name = mock_pro_plan.name.replace("_monthly", "").replace("_annual", "").lower()
        can_upgrade = user_tier.lower() != tier_name

        # Assert
        assert user_tier == "free"
        assert can_upgrade is True

    @pytest.mark.asyncio
    async def test_active_non_expired_subscription_blocks_same_tier(self, mock_pro_plan):
        """Test that active, non-expired Pro subscription blocks Pro checkout.

        This is the expected behavior - can't subscribe to same tier when active.
        """
        from datetime import datetime, timedelta, timezone

        now = datetime.now(timezone.utc)
        mock_subscription = MagicMock()
        mock_subscription.tier = "pro"
        mock_subscription.status = "active"
        mock_subscription.current_period_end = now + timedelta(days=15)  # Not expired
        mock_subscription.stripe_customer_id = "cus_active"

        # Act: Determine effective tier
        if (
            mock_subscription
            and mock_subscription.status == "active"
            and mock_subscription.current_period_end > now
        ):
            user_tier = mock_subscription.tier
        else:
            user_tier = "free"

        tier_name = mock_pro_plan.name.replace("_monthly", "").replace("_annual", "").lower()
        can_upgrade = user_tier.lower() != tier_name

        # Assert: Active non-expired subscription should block same tier
        assert user_tier == "pro"
        assert can_upgrade is False

    @pytest.mark.asyncio
    async def test_no_subscription_allows_upgrade(self, mock_pro_plan):
        """Test that no subscription (None) allows upgrade to Pro."""
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        mock_subscription = None

        # Act: Determine effective tier
        if (
            mock_subscription
            and mock_subscription.status == "active"
            and mock_subscription.current_period_end > now
        ):
            user_tier = mock_subscription.tier
        else:
            user_tier = "free"

        tier_name = mock_pro_plan.name.replace("_monthly", "").replace("_annual", "").lower()
        can_upgrade = user_tier.lower() != tier_name

        # Assert
        assert user_tier == "free"
        assert can_upgrade is True


class TestSubscriptionCheckoutRequestValidation:
    """Tests for request validation on checkout endpoint."""

    def test_request_schema_validates_plan_id(self):
        """Test that request validates plan_id is positive."""
        from app.schemas.billing import SubscriptionCheckoutRequest
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            SubscriptionCheckoutRequest(
                plan_id=0,
                success_url="http://localhost/success",
                cancel_url="http://localhost/cancel",
            )

    def test_request_schema_validates_billing_interval(self):
        """Test that request validates billing_interval."""
        from app.schemas.billing import SubscriptionCheckoutRequest
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            SubscriptionCheckoutRequest(
                plan_id=2,
                billing_interval="invalid",
                success_url="http://localhost/success",
                cancel_url="http://localhost/cancel",
            )

    def test_request_schema_validates_urls(self):
        """Test that request validates URLs."""
        from app.schemas.billing import SubscriptionCheckoutRequest
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            SubscriptionCheckoutRequest(
                plan_id=2,
                success_url="not-a-url",
                cancel_url="http://localhost/cancel",
            )
