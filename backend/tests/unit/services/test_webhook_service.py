"""
Unit tests for WebhookService.

Tests Stripe webhook event processing for subscriptions, payments, and billing.
"""

import pytest
import stripe
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.webhook_service import WebhookService


class TestWebhookServiceInit:
    """Tests for WebhookService initialization."""

    def test_init_creates_subscription_service(self):
        """Test that __init__ creates SubscriptionService."""
        with patch("app.services.webhook_service.SubscriptionService") as MockSub:
            with patch("app.services.webhook_service.BillingService"):
                service = WebhookService()

                MockSub.assert_called_once()
                assert service.subscription_service is not None

    def test_init_creates_billing_service(self):
        """Test that __init__ creates BillingService."""
        with patch("app.services.webhook_service.SubscriptionService"):
            with patch("app.services.webhook_service.BillingService") as MockBilling:
                service = WebhookService()

                MockBilling.assert_called_once()
                assert service.billing_service is not None


class TestHandleEvent:
    """Tests for WebhookService.handle_event method."""

    @pytest.fixture
    def service(self):
        """Create WebhookService with mocked dependencies."""
        with patch("app.services.webhook_service.SubscriptionService"):
            with patch("app.services.webhook_service.BillingService"):
                return WebhookService()

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        return AsyncMock()

    def _create_mock_event(self, event_type, event_id="evt_123", data_object=None):
        """Helper to create mock Stripe event."""
        event = MagicMock()
        event.type = event_type
        event.id = event_id
        event.data = MagicMock()
        event.data.object = data_object or MagicMock()
        return event

    @pytest.mark.asyncio
    async def test_handle_subscription_created(self, service, mock_db):
        """Test routing customer.subscription.created event."""
        event = self._create_mock_event("customer.subscription.created")

        with patch.object(
            service, "handle_subscription_created", new_callable=AsyncMock
        ) as mock_handler:
            await service.handle_event(mock_db, event)

            mock_handler.assert_called_once_with(mock_db, event)

    @pytest.mark.asyncio
    async def test_handle_subscription_updated(self, service, mock_db):
        """Test routing customer.subscription.updated event."""
        event = self._create_mock_event("customer.subscription.updated")

        with patch.object(
            service, "handle_subscription_updated", new_callable=AsyncMock
        ) as mock_handler:
            await service.handle_event(mock_db, event)

            mock_handler.assert_called_once_with(mock_db, event)

    @pytest.mark.asyncio
    async def test_handle_subscription_deleted(self, service, mock_db):
        """Test routing customer.subscription.deleted event."""
        event = self._create_mock_event("customer.subscription.deleted")

        with patch.object(
            service, "handle_subscription_deleted", new_callable=AsyncMock
        ) as mock_handler:
            await service.handle_event(mock_db, event)

            mock_handler.assert_called_once_with(mock_db, event)

    @pytest.mark.asyncio
    async def test_handle_payment_succeeded(self, service, mock_db):
        """Test routing invoice.payment_succeeded event."""
        event = self._create_mock_event("invoice.payment_succeeded")

        with patch.object(
            service, "handle_payment_succeeded", new_callable=AsyncMock
        ) as mock_handler:
            await service.handle_event(mock_db, event)

            mock_handler.assert_called_once_with(mock_db, event)

    @pytest.mark.asyncio
    async def test_handle_payment_failed(self, service, mock_db):
        """Test routing invoice.payment_failed event."""
        event = self._create_mock_event("invoice.payment_failed")

        with patch.object(
            service, "handle_payment_failed", new_callable=AsyncMock
        ) as mock_handler:
            await service.handle_event(mock_db, event)

            mock_handler.assert_called_once_with(mock_db, event)

    @pytest.mark.asyncio
    async def test_handle_trial_ending(self, service, mock_db):
        """Test routing customer.subscription.trial_will_end event."""
        event = self._create_mock_event("customer.subscription.trial_will_end")

        with patch.object(
            service, "handle_trial_ending", new_callable=AsyncMock
        ) as mock_handler:
            await service.handle_event(mock_db, event)

            mock_handler.assert_called_once_with(mock_db, event)

    @pytest.mark.asyncio
    async def test_handle_payment_method_attached(self, service, mock_db):
        """Test routing payment_method.attached event."""
        event = self._create_mock_event("payment_method.attached")

        with patch.object(
            service, "handle_payment_method_attached", new_callable=AsyncMock
        ) as mock_handler:
            await service.handle_event(mock_db, event)

            mock_handler.assert_called_once_with(mock_db, event)

    @pytest.mark.asyncio
    async def test_handle_payment_method_detached(self, service, mock_db):
        """Test routing payment_method.detached event."""
        event = self._create_mock_event("payment_method.detached")

        with patch.object(
            service, "handle_payment_method_detached", new_callable=AsyncMock
        ) as mock_handler:
            await service.handle_event(mock_db, event)

            mock_handler.assert_called_once_with(mock_db, event)

    @pytest.mark.asyncio
    async def test_handle_unknown_event(self, service, mock_db):
        """Test that unknown events are logged but not processed."""
        event = self._create_mock_event("unknown.event.type")

        # Should not raise, should just log
        await service.handle_event(mock_db, event)


class TestHandleSubscriptionCreated:
    """Tests for WebhookService.handle_subscription_created method."""

    @pytest.fixture
    def service(self):
        """Create WebhookService with mocked dependencies."""
        with patch("app.services.webhook_service.SubscriptionService") as MockSub:
            with patch("app.services.webhook_service.BillingService"):
                svc = WebhookService()
                svc.subscription_service = AsyncMock()
                return svc

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.commit = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_subscription_created_existing(self, service, mock_db):
        """Test subscription created updates existing subscription."""
        mock_stripe_sub = MagicMock()
        mock_stripe_sub.id = "sub_123"
        mock_stripe_sub.status = "active"
        mock_stripe_sub.current_period_start = 1704067200  # 2024-01-01
        mock_stripe_sub.current_period_end = 1706745600  # 2024-02-01
        mock_stripe_sub.cancel_at_period_end = False

        event = MagicMock()
        event.data.object = mock_stripe_sub

        existing_sub = MagicMock()
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=existing_sub
        )

        await service.handle_subscription_created(mock_db, event)

        service.subscription_service.update_subscription_from_stripe.assert_called_once()
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_subscription_created_not_found(self, service, mock_db):
        """Test subscription created when not found in DB."""
        mock_stripe_sub = MagicMock()
        mock_stripe_sub.id = "sub_new"

        event = MagicMock()
        event.data.object = mock_stripe_sub

        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=None
        )

        await service.handle_subscription_created(mock_db, event)

        # Should log warning but not fail
        mock_db.commit.assert_called_once()


class TestHandleSubscriptionUpdated:
    """Tests for WebhookService.handle_subscription_updated method."""

    @pytest.fixture
    def service(self):
        """Create WebhookService with mocked dependencies."""
        with patch("app.services.webhook_service.SubscriptionService"):
            with patch("app.services.webhook_service.BillingService"):
                svc = WebhookService()
                svc.subscription_service = AsyncMock()
                return svc

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.commit = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_subscription_updated_found(self, service, mock_db):
        """Test subscription updated when found in DB."""
        mock_stripe_sub = MagicMock()
        mock_stripe_sub.id = "sub_123"
        mock_stripe_sub.status = "active"
        mock_stripe_sub.current_period_start = 1704067200
        mock_stripe_sub.current_period_end = 1706745600
        mock_stripe_sub.cancel_at_period_end = True
        mock_stripe_sub.items = MagicMock()
        mock_stripe_sub.items.data = [MagicMock(price=MagicMock(id="price_123"))]

        event = MagicMock()
        event.data.object = mock_stripe_sub

        existing_sub = MagicMock()
        existing_sub.tier = "pro"
        existing_sub.plan_id = 1
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=existing_sub
        )
        service.subscription_service.get_plan_by_stripe_price_id = AsyncMock(
            return_value=MagicMock(name="creator", plan_id=2)
        )

        await service.handle_subscription_updated(mock_db, event)

        service.subscription_service.update_subscription_from_stripe.assert_called_once()
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_subscription_updated_not_found(self, service, mock_db):
        """Test subscription updated when not found in DB."""
        mock_stripe_sub = MagicMock()
        mock_stripe_sub.id = "sub_missing"

        event = MagicMock()
        event.data.object = mock_stripe_sub

        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=None
        )

        await service.handle_subscription_updated(mock_db, event)

        # Should return early without error
        service.subscription_service.update_subscription_from_stripe.assert_not_called()


class TestHandleSubscriptionDeleted:
    """Tests for WebhookService.handle_subscription_deleted method."""

    @pytest.fixture
    def service(self):
        """Create WebhookService with mocked dependencies."""
        with patch("app.services.webhook_service.SubscriptionService"):
            with patch("app.services.webhook_service.BillingService"):
                svc = WebhookService()
                svc.subscription_service = AsyncMock()
                return svc

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.commit = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_subscription_deleted_downgrades_to_free(self, service, mock_db):
        """Test subscription deleted downgrades user to free tier."""
        mock_stripe_sub = MagicMock()
        mock_stripe_sub.id = "sub_123"

        event = MagicMock()
        event.data.object = mock_stripe_sub

        existing_sub = MagicMock()
        existing_sub.tier = "pro"
        existing_sub.user_id = 42
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=existing_sub
        )

        with patch("app.services.tier_service.TierService") as MockTier:
            with patch("app.services.downgrade_service.DowngradeService") as MockDowngrade:
                mock_downgrade = AsyncMock()
                mock_downgrade.execute_downgrade = AsyncMock(
                    return_value={"marked_readonly": 0, "unpublished": 0}
                )
                MockDowngrade.return_value = mock_downgrade

                await service.handle_subscription_deleted(mock_db, event)

        service.subscription_service.downgrade_to_free.assert_called_once()
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_subscription_deleted_not_found(self, service, mock_db):
        """Test subscription deleted when not found in DB."""
        mock_stripe_sub = MagicMock()
        mock_stripe_sub.id = "sub_missing"

        event = MagicMock()
        event.data.object = mock_stripe_sub

        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=None
        )

        await service.handle_subscription_deleted(mock_db, event)

        service.subscription_service.downgrade_to_free.assert_not_called()


class TestHandlePaymentSucceeded:
    """Tests for WebhookService.handle_payment_succeeded method."""

    @pytest.fixture
    def service(self):
        """Create WebhookService with mocked dependencies."""
        with patch("app.services.webhook_service.SubscriptionService"):
            with patch("app.services.webhook_service.BillingService"):
                svc = WebhookService()
                svc.subscription_service = AsyncMock()
                svc.billing_service = AsyncMock()
                return svc

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.commit = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_payment_succeeded_creates_invoice(self, service, mock_db):
        """Test payment succeeded creates invoice record."""
        mock_invoice = MagicMock()
        mock_invoice.id = "in_123"
        mock_invoice.subscription = "sub_123"
        mock_invoice.amount_paid = 1000
        mock_invoice.subtotal = 1000
        mock_invoice.tax = 0
        mock_invoice.currency = "usd"
        mock_invoice.period_start = 1704067200
        mock_invoice.period_end = 1706745600
        mock_invoice.status_transitions = MagicMock(paid_at=1704070800)

        event = MagicMock()
        event.data.object = mock_invoice

        service.billing_service.get_invoice_by_stripe_id = AsyncMock(return_value=None)

        existing_sub = MagicMock()
        existing_sub.user_id = 42
        existing_sub.subscription_id = 1
        existing_sub.tier = "pro"
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=existing_sub
        )

        with patch("app.services.tier_service.TierService"):
            with patch("app.services.usage_service.UsageService") as MockUsage:
                mock_usage = AsyncMock()
                MockUsage.return_value = mock_usage

                await service.handle_payment_succeeded(mock_db, event)

        service.billing_service.create_invoice_record.assert_called_once()
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_payment_succeeded_already_processed(self, service, mock_db):
        """Test payment succeeded skips if already processed."""
        mock_invoice = MagicMock()
        mock_invoice.id = "in_existing"

        event = MagicMock()
        event.data.object = mock_invoice

        service.billing_service.get_invoice_by_stripe_id = AsyncMock(
            return_value=MagicMock()  # Already exists
        )

        await service.handle_payment_succeeded(mock_db, event)

        service.billing_service.create_invoice_record.assert_not_called()

    @pytest.mark.asyncio
    async def test_payment_succeeded_no_subscription(self, service, mock_db):
        """Test payment succeeded when subscription not found by either ID or customer."""
        mock_invoice = MagicMock()
        mock_invoice.id = "in_orphan"
        mock_invoice.subscription = "sub_missing"
        mock_invoice.customer = "cus_unknown"

        event = MagicMock()
        event.data.object = mock_invoice

        service.billing_service.get_invoice_by_stripe_id = AsyncMock(return_value=None)
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=None
        )
        # Also mock customer ID lookup to return None
        service.subscription_service.get_subscription_by_customer_id = AsyncMock(
            return_value=None
        )

        await service.handle_payment_succeeded(mock_db, event)

        service.billing_service.create_invoice_record.assert_not_called()

    @pytest.mark.asyncio
    async def test_payment_succeeded_customer_id_fallback(self, service, mock_db):
        """Test payment succeeded uses customer ID fallback when subscription ID is missing.

        This tests the fix for newer Stripe API versions (2025-11-17.clover) where
        invoice.subscription may be None but customer ID is still present.
        """
        # Create mock invoice WITHOUT subscription ID but WITH customer ID
        mock_invoice = MagicMock()
        mock_invoice.id = "in_no_sub_id"
        # Simulate newer Stripe API: subscription attribute raises AttributeError or is None
        del mock_invoice.subscription  # Force getattr to return default
        mock_invoice.customer = "cus_test_customer"
        mock_invoice.amount_paid = 10000
        mock_invoice.subtotal = 10000
        mock_invoice.tax = 0
        mock_invoice.currency = "usd"
        mock_invoice.period_start = 1704067200
        mock_invoice.period_end = 1706745600
        mock_invoice.status_transitions = MagicMock(paid_at=1704070800)

        event = MagicMock()
        event.data.object = mock_invoice

        service.billing_service.get_invoice_by_stripe_id = AsyncMock(return_value=None)

        # subscription_by_stripe_id should return None (since subscription ID is missing)
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=None
        )

        # Customer ID lookup should succeed
        existing_sub = MagicMock()
        existing_sub.user_id = 42
        existing_sub.subscription_id = 1
        existing_sub.tier = "pro"
        service.subscription_service.get_subscription_by_customer_id = AsyncMock(
            return_value=existing_sub
        )

        with patch("app.services.tier_service.TierService"):
            with patch("app.services.usage_service.UsageService") as MockUsage:
                mock_usage = AsyncMock()
                MockUsage.return_value = mock_usage

                await service.handle_payment_succeeded(mock_db, event)

        # Should have looked up by customer ID as fallback
        service.subscription_service.get_subscription_by_customer_id.assert_called_once_with(
            mock_db, "cus_test_customer"
        )
        # Should have created invoice
        service.billing_service.create_invoice_record.assert_called_once()
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_payment_succeeded_no_subscription_or_customer(self, service, mock_db):
        """Test payment succeeded when both subscription ID and customer ID lookups fail."""
        mock_invoice = MagicMock()
        mock_invoice.id = "in_orphan_complete"
        del mock_invoice.subscription  # No subscription ID
        mock_invoice.customer = "cus_unknown"

        event = MagicMock()
        event.data.object = mock_invoice

        service.billing_service.get_invoice_by_stripe_id = AsyncMock(return_value=None)
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=None
        )
        service.subscription_service.get_subscription_by_customer_id = AsyncMock(
            return_value=None
        )

        await service.handle_payment_succeeded(mock_db, event)

        # Should not create invoice since subscription not found
        service.billing_service.create_invoice_record.assert_not_called()

    @pytest.mark.asyncio
    async def test_payment_succeeded_grants_quota_pro_tier(self, service, mock_db):
        """Test payment succeeded grants monthly quota for pro tier."""
        mock_invoice = MagicMock()
        mock_invoice.id = "in_pro_quota"
        mock_invoice.subscription = "sub_pro"
        mock_invoice.customer = "cus_pro"
        mock_invoice.amount_paid = 10000
        mock_invoice.subtotal = 10000
        mock_invoice.tax = 0
        mock_invoice.currency = "usd"
        mock_invoice.period_start = 1704067200
        mock_invoice.period_end = 1706745600
        mock_invoice.status_transitions = MagicMock(paid_at=1704070800)

        event = MagicMock()
        event.data.object = mock_invoice

        service.billing_service.get_invoice_by_stripe_id = AsyncMock(return_value=None)

        existing_sub = MagicMock()
        existing_sub.user_id = 42
        existing_sub.subscription_id = 1
        existing_sub.tier = "pro"
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=existing_sub
        )

        with patch("app.services.tier_service.TierService") as MockTier:
            with patch("app.services.usage_service.UsageService") as MockUsage:
                mock_usage_instance = AsyncMock()
                MockUsage.return_value = mock_usage_instance

                await service.handle_payment_succeeded(mock_db, event)

                # Verify quota was granted
                mock_usage_instance.grant_monthly_quota.assert_called_once_with(
                    user_id=42,
                    tier_name="pro",
                    description="Pro tier monthly quota grant"
                )

    @pytest.mark.asyncio
    async def test_payment_succeeded_grants_quota_creator_tier(self, service, mock_db):
        """Test payment succeeded grants monthly quota for creator tier."""
        mock_invoice = MagicMock()
        mock_invoice.id = "in_creator_quota"
        mock_invoice.subscription = "sub_creator"
        mock_invoice.customer = "cus_creator"
        mock_invoice.amount_paid = 20000
        mock_invoice.subtotal = 20000
        mock_invoice.tax = 0
        mock_invoice.currency = "usd"
        mock_invoice.period_start = 1704067200
        mock_invoice.period_end = 1706745600
        mock_invoice.status_transitions = MagicMock(paid_at=1704070800)

        event = MagicMock()
        event.data.object = mock_invoice

        service.billing_service.get_invoice_by_stripe_id = AsyncMock(return_value=None)

        existing_sub = MagicMock()
        existing_sub.user_id = 99
        existing_sub.subscription_id = 2
        existing_sub.tier = "creator"
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=existing_sub
        )

        with patch("app.services.tier_service.TierService") as MockTier:
            with patch("app.services.usage_service.UsageService") as MockUsage:
                mock_usage_instance = AsyncMock()
                MockUsage.return_value = mock_usage_instance

                await service.handle_payment_succeeded(mock_db, event)

                # Verify quota was granted with creator tier
                mock_usage_instance.grant_monthly_quota.assert_called_once_with(
                    user_id=99,
                    tier_name="creator",
                    description="Creator tier monthly quota grant"
                )

    @pytest.mark.asyncio
    async def test_payment_succeeded_no_quota_free_tier(self, service, mock_db):
        """Test payment succeeded does NOT grant quota for free tier."""
        mock_invoice = MagicMock()
        mock_invoice.id = "in_free_no_quota"
        mock_invoice.subscription = "sub_free"
        mock_invoice.customer = "cus_free"
        mock_invoice.amount_paid = 0
        mock_invoice.subtotal = 0
        mock_invoice.tax = 0
        mock_invoice.currency = "usd"
        mock_invoice.period_start = 1704067200
        mock_invoice.period_end = 1706745600
        mock_invoice.status_transitions = MagicMock(paid_at=1704070800)

        event = MagicMock()
        event.data.object = mock_invoice

        service.billing_service.get_invoice_by_stripe_id = AsyncMock(return_value=None)

        existing_sub = MagicMock()
        existing_sub.user_id = 1
        existing_sub.subscription_id = 3
        existing_sub.tier = "free"
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=existing_sub
        )

        with patch("app.services.tier_service.TierService") as MockTier:
            with patch("app.services.usage_service.UsageService") as MockUsage:
                mock_usage_instance = AsyncMock()
                MockUsage.return_value = mock_usage_instance

                await service.handle_payment_succeeded(mock_db, event)

                # Verify quota was NOT granted for free tier
                mock_usage_instance.grant_monthly_quota.assert_not_called()

    @pytest.mark.asyncio
    async def test_payment_succeeded_safe_attribute_access(self, service, mock_db):
        """Test payment succeeded handles missing Stripe object attributes gracefully.

        Tests that getattr() is used correctly for safe access to Stripe invoice fields.
        """
        # Create minimal mock invoice missing optional fields
        mock_invoice = MagicMock(spec=[])  # Empty spec = no attributes defined
        mock_invoice.id = "in_minimal"
        # Only set required fields, leave others to test getattr defaults
        mock_invoice.customer = "cus_minimal"

        event = MagicMock()
        event.data.object = mock_invoice

        service.billing_service.get_invoice_by_stripe_id = AsyncMock(return_value=None)

        existing_sub = MagicMock()
        existing_sub.user_id = 42
        existing_sub.subscription_id = 1
        existing_sub.tier = "pro"
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=None
        )
        service.subscription_service.get_subscription_by_customer_id = AsyncMock(
            return_value=existing_sub
        )

        with patch("app.services.tier_service.TierService"):
            with patch("app.services.usage_service.UsageService") as MockUsage:
                mock_usage_instance = AsyncMock()
                MockUsage.return_value = mock_usage_instance

                # Should not raise AttributeError
                await service.handle_payment_succeeded(mock_db, event)

        # Invoice should be created with default values
        service.billing_service.create_invoice_record.assert_called_once()
        call_kwargs = service.billing_service.create_invoice_record.call_args[1]
        # Verify defaults are used
        assert call_kwargs["amount_total_cents"] == 0
        assert call_kwargs["currency"] == "USD"

    @pytest.mark.asyncio
    async def test_payment_succeeded_quota_grant_failure_doesnt_fail_webhook(
        self, service, mock_db
    ):
        """Test that quota grant failure doesn't cause webhook to fail.

        The webhook should still succeed even if quota granting fails,
        to prevent Stripe from retrying the webhook.
        """
        mock_invoice = MagicMock()
        mock_invoice.id = "in_quota_fail"
        mock_invoice.subscription = "sub_quota_fail"
        mock_invoice.customer = "cus_quota_fail"
        mock_invoice.amount_paid = 10000
        mock_invoice.subtotal = 10000
        mock_invoice.tax = 0
        mock_invoice.currency = "usd"
        mock_invoice.period_start = 1704067200
        mock_invoice.period_end = 1706745600
        mock_invoice.status_transitions = MagicMock(paid_at=1704070800)

        event = MagicMock()
        event.data.object = mock_invoice

        service.billing_service.get_invoice_by_stripe_id = AsyncMock(return_value=None)

        existing_sub = MagicMock()
        existing_sub.user_id = 42
        existing_sub.subscription_id = 1
        existing_sub.tier = "pro"
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=existing_sub
        )

        with patch("app.services.tier_service.TierService"):
            with patch("app.services.usage_service.UsageService") as MockUsage:
                mock_usage_instance = AsyncMock()
                # Make quota grant fail
                mock_usage_instance.grant_monthly_quota.side_effect = Exception(
                    "Database error"
                )
                MockUsage.return_value = mock_usage_instance

                # Should NOT raise exception
                await service.handle_payment_succeeded(mock_db, event)

        # Invoice should still be created
        service.billing_service.create_invoice_record.assert_called_once()
        # DB should still be committed
        mock_db.commit.assert_called()


class TestHandlePaymentFailed:
    """Tests for WebhookService.handle_payment_failed method."""

    @pytest.fixture
    def service(self):
        """Create WebhookService with mocked dependencies."""
        with patch("app.services.webhook_service.SubscriptionService"):
            with patch("app.services.webhook_service.BillingService"):
                svc = WebhookService()
                svc.subscription_service = AsyncMock()
                return svc

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.commit = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_payment_failed_updates_status(self, service, mock_db):
        """Test payment failed updates subscription status to past_due."""
        mock_invoice = MagicMock()
        mock_invoice.id = "in_failed"
        mock_invoice.subscription = "sub_123"

        event = MagicMock()
        event.data.object = mock_invoice

        existing_sub = MagicMock()
        existing_sub.status = "active"
        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=existing_sub
        )

        await service.handle_payment_failed(mock_db, event)

        assert existing_sub.status == "past_due"
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_payment_failed_no_subscription(self, service, mock_db):
        """Test payment failed when no subscription on invoice."""
        mock_invoice = MagicMock()
        mock_invoice.id = "in_no_sub"
        mock_invoice.subscription = None

        event = MagicMock()
        event.data.object = mock_invoice

        await service.handle_payment_failed(mock_db, event)

        # Should return early without error
        service.subscription_service.get_subscription_by_stripe_id.assert_not_called()


class TestHandleTrialEnding:
    """Tests for WebhookService.handle_trial_ending method."""

    @pytest.fixture
    def service(self):
        """Create WebhookService with mocked dependencies."""
        with patch("app.services.webhook_service.SubscriptionService"):
            with patch("app.services.webhook_service.BillingService"):
                svc = WebhookService()
                svc.subscription_service = AsyncMock()
                return svc

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_trial_ending_found(self, service, mock_db):
        """Test trial ending logs when subscription found."""
        mock_stripe_sub = MagicMock()
        mock_stripe_sub.id = "sub_trial"

        event = MagicMock()
        event.data.object = mock_stripe_sub

        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=MagicMock()
        )

        await service.handle_trial_ending(mock_db, event)

        service.subscription_service.get_subscription_by_stripe_id.assert_called_once()

    @pytest.mark.asyncio
    async def test_trial_ending_not_found(self, service, mock_db):
        """Test trial ending when subscription not found."""
        mock_stripe_sub = MagicMock()
        mock_stripe_sub.id = "sub_missing"

        event = MagicMock()
        event.data.object = mock_stripe_sub

        service.subscription_service.get_subscription_by_stripe_id = AsyncMock(
            return_value=None
        )

        await service.handle_trial_ending(mock_db, event)


class TestHandlePaymentMethodAttached:
    """Tests for WebhookService.handle_payment_method_attached method."""

    @pytest.fixture
    def service(self):
        """Create WebhookService with mocked dependencies."""
        with patch("app.services.webhook_service.SubscriptionService"):
            with patch("app.services.webhook_service.BillingService"):
                svc = WebhookService()
                svc.billing_service = AsyncMock()
                return svc

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_payment_method_attached_creates_record(self, service, mock_db):
        """Test payment method attached creates record."""
        mock_pm = MagicMock()
        mock_pm.id = "pm_123"
        mock_pm.customer = "cus_123"
        mock_pm.type = "card"
        mock_pm.card = MagicMock(
            brand="visa", last4="4242", exp_month=12, exp_year=2025
        )

        event = MagicMock()
        event.data.object = mock_pm

        service.billing_service.get_payment_method_by_stripe_id = AsyncMock(
            return_value=None
        )

        # Mock finding subscription by customer
        mock_sub = MagicMock()
        mock_sub.user_id = 42
        mock_sub.subscription_id = 1
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_sub
        mock_db.execute.return_value = mock_result

        await service.handle_payment_method_attached(mock_db, event)

        service.billing_service.create_payment_method_record.assert_called_once()
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_payment_method_attached_already_exists(self, service, mock_db):
        """Test payment method attached skips if already exists."""
        mock_pm = MagicMock()
        mock_pm.id = "pm_existing"

        event = MagicMock()
        event.data.object = mock_pm

        service.billing_service.get_payment_method_by_stripe_id = AsyncMock(
            return_value=MagicMock()  # Already exists
        )

        await service.handle_payment_method_attached(mock_db, event)

        service.billing_service.create_payment_method_record.assert_not_called()

    @pytest.mark.asyncio
    async def test_payment_method_attached_no_customer(self, service, mock_db):
        """Test payment method attached when not attached to customer."""
        mock_pm = MagicMock()
        mock_pm.id = "pm_orphan"
        mock_pm.customer = None

        event = MagicMock()
        event.data.object = mock_pm

        service.billing_service.get_payment_method_by_stripe_id = AsyncMock(
            return_value=None
        )

        await service.handle_payment_method_attached(mock_db, event)

        service.billing_service.create_payment_method_record.assert_not_called()


class TestHandlePaymentMethodDetached:
    """Tests for WebhookService.handle_payment_method_detached method."""

    @pytest.fixture
    def service(self):
        """Create WebhookService with mocked dependencies."""
        with patch("app.services.webhook_service.SubscriptionService"):
            with patch("app.services.webhook_service.BillingService"):
                svc = WebhookService()
                svc.billing_service = AsyncMock()
                return svc

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.delete = AsyncMock()
        db.commit = AsyncMock()
        return db

    @pytest.mark.asyncio
    async def test_payment_method_detached_deletes_record(self, service, mock_db):
        """Test payment method detached deletes record."""
        mock_pm = MagicMock()
        mock_pm.id = "pm_123"

        event = MagicMock()
        event.data.object = mock_pm

        existing_pm = MagicMock()
        service.billing_service.get_payment_method_by_stripe_id = AsyncMock(
            return_value=existing_pm
        )

        await service.handle_payment_method_detached(mock_db, event)

        mock_db.delete.assert_called_once_with(existing_pm)
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_payment_method_detached_not_found(self, service, mock_db):
        """Test payment method detached when not found in DB."""
        mock_pm = MagicMock()
        mock_pm.id = "pm_missing"

        event = MagicMock()
        event.data.object = mock_pm

        service.billing_service.get_payment_method_by_stripe_id = AsyncMock(
            return_value=None
        )

        await service.handle_payment_method_detached(mock_db, event)

        mock_db.delete.assert_not_called()


class TestHandleCheckoutSessionCompleted:
    """Tests for WebhookService.handle_checkout_session_completed method (F084)."""

    @pytest.fixture
    def service(self):
        """Create WebhookService with mocked dependencies."""
        with patch("app.services.webhook_service.SubscriptionService"):
            with patch("app.services.webhook_service.BillingService"):
                svc = WebhookService()
                svc.billing_service = AsyncMock()
                return svc

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.commit = AsyncMock()
        return db

    def _create_checkout_session(
        self,
        session_id="cs_test_123",
        mode="payment",
        payment_status="paid",
        metadata=None,
    ):
        """Helper to create mock Stripe checkout session."""
        session = MagicMock()
        session.id = session_id
        session.mode = mode
        session.payment_status = payment_status
        session.metadata = metadata or {}
        session.amount_total = 1500
        session.currency = "usd"
        return session

    @pytest.mark.asyncio
    async def test_checkout_completed_routes_to_handler(self, service, mock_db):
        """Test that checkout.session.completed routes to handler."""
        event = MagicMock()
        event.type = "checkout.session.completed"
        event.id = "evt_checkout_123"
        event.data = MagicMock()
        event.data.object = self._create_checkout_session()

        with patch.object(
            service, "handle_checkout_session_completed", new_callable=AsyncMock
        ) as mock_handler:
            await service.handle_event(mock_db, event)

            mock_handler.assert_called_once_with(mock_db, event)

    @pytest.mark.asyncio
    async def test_checkout_completed_processes_minute_package(self, service, mock_db):
        """Test successful minute package purchase processing."""
        session = self._create_checkout_session(
            metadata={"package_id": "5", "user_id": "42", "purchase_type": "minute_package"}
        )

        event = MagicMock()
        event.data.object = session

        with patch("app.services.minute_package_service.MinutePackageService") as MockPkgSvc:
            mock_pkg_service = AsyncMock()

            # Mock get_package_by_id to return a package
            mock_package = MagicMock()
            mock_package.package_id = 5
            mock_package.minutes = 30
            mock_pkg_service.get_package_by_id = AsyncMock(return_value=mock_package)

            # Mock process_purchase to return (usage_record, invoice) tuple
            mock_usage_record = MagicMock(usage_record_id=1, minutes=30)
            mock_invoice = MagicMock(invoice_id=10)
            mock_pkg_service.process_purchase = AsyncMock(
                return_value=(mock_usage_record, mock_invoice)
            )
            MockPkgSvc.return_value = mock_pkg_service

            await service.handle_checkout_session_completed(mock_db, event)

            # Verify get_package_by_id was called first
            mock_pkg_service.get_package_by_id.assert_called_once_with(mock_db, 5)

            # Verify process_purchase was called with correct args
            mock_pkg_service.process_purchase.assert_called_once_with(
                db=mock_db,
                user_id=42,
                package=mock_package,
                stripe_session_id="cs_test_123",
            )
            mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_checkout_completed_routes_subscription_to_handler(self, service, mock_db):
        """Test that subscription checkouts are routed to _handle_subscription_checkout (F089)."""
        session = self._create_checkout_session(
            mode="subscription",
            metadata={"user_id": "42", "plan_id": "2"},
        )
        session.subscription = "sub_123"
        session.customer = "cus_123"

        event = MagicMock()
        event.data.object = session

        with patch.object(
            service, "_handle_subscription_checkout", new_callable=AsyncMock
        ) as mock_handler:
            await service.handle_checkout_session_completed(mock_db, event)

            # Should route to _handle_subscription_checkout, not minute package handler
            mock_handler.assert_called_once_with(mock_db, session)

    @pytest.mark.asyncio
    async def test_checkout_completed_skips_unpaid_sessions(self, service, mock_db):
        """Test that unpaid sessions are skipped."""
        session = self._create_checkout_session(
            payment_status="unpaid",
            metadata={"package_id": "5", "user_id": "42", "purchase_type": "minute_package"},
        )

        event = MagicMock()
        event.data.object = session

        with patch("app.services.minute_package_service.MinutePackageService") as MockPkgSvc:
            await service.handle_checkout_session_completed(mock_db, event)

            MockPkgSvc.assert_not_called()

    @pytest.mark.asyncio
    async def test_checkout_completed_handles_missing_metadata(self, service, mock_db):
        """Test graceful handling of missing metadata."""
        session = self._create_checkout_session(
            metadata={},  # No package_id or user_id
        )

        event = MagicMock()
        event.data.object = session

        with patch("app.services.minute_package_service.MinutePackageService") as MockPkgSvc:
            # Should not raise, just log warning
            await service.handle_checkout_session_completed(mock_db, event)

            MockPkgSvc.assert_not_called()

    @pytest.mark.asyncio
    async def test_checkout_completed_handles_invalid_package_id(self, service, mock_db):
        """Test graceful handling of invalid package_id in metadata."""
        session = self._create_checkout_session(
            metadata={"package_id": "invalid", "user_id": "42", "purchase_type": "minute_package"},
        )

        event = MagicMock()
        event.data.object = session

        with patch("app.services.minute_package_service.MinutePackageService") as MockPkgSvc:
            # Should not raise, just log error
            await service.handle_checkout_session_completed(mock_db, event)

            MockPkgSvc.assert_not_called()

    @pytest.mark.asyncio
    async def test_checkout_completed_handles_service_error(self, service, mock_db):
        """Test that service errors don't crash the webhook handler."""
        session = self._create_checkout_session(
            metadata={"package_id": "5", "user_id": "42", "purchase_type": "minute_package"}
        )

        event = MagicMock()
        event.data.object = session

        with patch("app.services.minute_package_service.MinutePackageService") as MockPkgSvc:
            mock_pkg_service = AsyncMock()
            mock_pkg_service.process_purchase = AsyncMock(
                side_effect=ValueError("Package not found")
            )
            MockPkgSvc.return_value = mock_pkg_service

            # Should not raise, should log error
            await service.handle_checkout_session_completed(mock_db, event)

            # commit should not be called on error
            mock_db.commit.assert_not_called()


class TestHandleSubscriptionCheckout:
    """Tests for WebhookService._handle_subscription_checkout method (F089)."""

    @pytest.fixture
    def service(self):
        """Create WebhookService with mocked dependencies."""
        with patch("app.services.webhook_service.SubscriptionService"):
            with patch("app.services.webhook_service.BillingService"):
                svc = WebhookService()
                svc.subscription_service = AsyncMock()
                return svc

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.commit = AsyncMock()
        db.flush = AsyncMock()
        return db

    def _create_subscription_checkout_session(
        self,
        session_id="cs_sub_123",
        payment_status="paid",
        subscription_id="sub_pro_123",
        customer_id="cus_123",
        metadata=None,
    ):
        """Helper to create mock subscription checkout session."""
        session = MagicMock()
        session.id = session_id
        session.mode = "subscription"
        session.payment_status = payment_status
        session.subscription = subscription_id
        session.customer = customer_id
        session.metadata = metadata or {"user_id": "42", "plan_id": "2"}
        return session

    @pytest.mark.asyncio
    async def test_subscription_checkout_creates_new_subscription(self, service, mock_db):
        """Test successful subscription creation from checkout (F089)."""
        session = self._create_subscription_checkout_session()

        # Mock Stripe subscription retrieval
        mock_stripe_sub = MagicMock()
        mock_stripe_sub.status = "active"
        mock_stripe_sub.current_period_start = 1704067200  # 2024-01-01
        mock_stripe_sub.current_period_end = 1706745600  # 2024-02-01
        mock_stripe_sub.items = MagicMock()
        mock_stripe_sub.items.data = [MagicMock(price=MagicMock(id="price_pro_monthly"))]

        # Mock plan lookup
        mock_plan = MagicMock()
        mock_plan.plan_id = 2
        mock_plan.name = "pro_monthly"
        service.subscription_service.get_plan_by_id = AsyncMock(return_value=mock_plan)
        service.subscription_service.get_user_subscription = AsyncMock(return_value=None)
        service.subscription_service.create_subscription = AsyncMock()

        with patch("app.services.webhook_service.stripe.Subscription.retrieve", return_value=mock_stripe_sub):
            with patch("app.services.tier_service.TierService"):
                with patch("app.services.usage_service.UsageService") as MockUsage:
                    mock_usage = AsyncMock()
                    MockUsage.return_value = mock_usage

                    await service._handle_subscription_checkout(mock_db, session)

        service.subscription_service.create_subscription.assert_called_once()
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_subscription_checkout_updates_existing_free_subscription(self, service, mock_db):
        """Test upgrading existing free subscription to pro (F089)."""
        session = self._create_subscription_checkout_session()

        # Mock Stripe subscription retrieval
        mock_stripe_sub = MagicMock()
        mock_stripe_sub.status = "active"
        mock_stripe_sub.current_period_start = 1704067200
        mock_stripe_sub.current_period_end = 1706745600
        mock_stripe_sub.items = MagicMock()
        mock_stripe_sub.items.data = [MagicMock(price=MagicMock(id="price_pro_monthly"))]

        # Mock plan lookup
        mock_plan = MagicMock()
        mock_plan.plan_id = 2
        mock_plan.name = "pro_monthly"
        service.subscription_service.get_plan_by_id = AsyncMock(return_value=mock_plan)

        # Mock existing free subscription
        existing_sub = MagicMock()
        existing_sub.subscription_id = 1
        existing_sub.tier = "free"
        service.subscription_service.get_user_subscription = AsyncMock(return_value=existing_sub)

        with patch("app.services.webhook_service.stripe.Subscription.retrieve", return_value=mock_stripe_sub):
            with patch("app.services.tier_service.TierService"):
                with patch("app.services.usage_service.UsageService") as MockUsage:
                    mock_usage = AsyncMock()
                    MockUsage.return_value = mock_usage

                    await service._handle_subscription_checkout(mock_db, session)

        # Should update existing subscription, not create new one
        service.subscription_service.create_subscription.assert_not_called()
        assert existing_sub.tier == "pro"
        assert existing_sub.stripe_subscription_id == "sub_pro_123"
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_subscription_checkout_skips_unpaid_session(self, service, mock_db):
        """Test that unpaid subscription sessions are skipped."""
        session = self._create_subscription_checkout_session(payment_status="unpaid")

        await service._handle_subscription_checkout(mock_db, session)

        service.subscription_service.get_plan_by_id.assert_not_called()
        mock_db.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_subscription_checkout_skips_missing_subscription_id(self, service, mock_db):
        """Test that sessions without subscription ID are skipped."""
        session = self._create_subscription_checkout_session(subscription_id=None)

        await service._handle_subscription_checkout(mock_db, session)

        service.subscription_service.get_plan_by_id.assert_not_called()
        mock_db.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_subscription_checkout_skips_missing_user_id(self, service, mock_db):
        """Test that sessions without user_id in metadata are skipped."""
        session = self._create_subscription_checkout_session(
            metadata={"plan_id": "2"}  # No user_id
        )

        await service._handle_subscription_checkout(mock_db, session)

        mock_db.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_subscription_checkout_handles_stripe_error(self, service, mock_db):
        """Test graceful handling of Stripe API errors."""
        session = self._create_subscription_checkout_session()

        with patch(
            "app.services.webhook_service.stripe.Subscription.retrieve",
            side_effect=stripe.error.StripeError("Stripe API error")
        ):
            # Should not raise, should log error and return early
            await service._handle_subscription_checkout(mock_db, session)

        mock_db.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_subscription_checkout_grants_monthly_quota_for_pro(self, service, mock_db):
        """Test that monthly quota is granted for pro tier subscriptions."""
        session = self._create_subscription_checkout_session()

        mock_stripe_sub = MagicMock()
        mock_stripe_sub.status = "active"
        mock_stripe_sub.current_period_start = 1704067200
        mock_stripe_sub.current_period_end = 1706745600
        mock_stripe_sub.items = MagicMock()
        mock_stripe_sub.items.data = [MagicMock(price=MagicMock(id="price_pro_monthly"))]

        mock_plan = MagicMock()
        mock_plan.plan_id = 2
        mock_plan.name = "pro_monthly"
        service.subscription_service.get_plan_by_id = AsyncMock(return_value=mock_plan)
        service.subscription_service.get_user_subscription = AsyncMock(return_value=None)
        service.subscription_service.create_subscription = AsyncMock()

        with patch("app.services.webhook_service.stripe.Subscription.retrieve", return_value=mock_stripe_sub):
            with patch("app.services.tier_service.TierService") as MockTier:
                with patch("app.services.usage_service.UsageService") as MockUsage:
                    mock_usage = AsyncMock()
                    MockUsage.return_value = mock_usage

                    await service._handle_subscription_checkout(mock_db, session)

                    # Verify UsageService was instantiated and grant_monthly_quota called
                    MockUsage.assert_called_once()
                    mock_usage.grant_monthly_quota.assert_called_once_with(
                        user_id=42,
                        tier_name="pro",
                        description="Pro tier initial quota grant (checkout)"
                    )

    @pytest.mark.asyncio
    async def test_subscription_checkout_finds_plan_by_stripe_price_id(self, service, mock_db):
        """Test plan lookup by Stripe price ID when plan_id not in metadata."""
        session = self._create_subscription_checkout_session(
            metadata={"user_id": "42"}  # No plan_id in metadata
        )

        # Create mock that supports both dict-style and attribute access
        mock_price = MagicMock()
        mock_price.id = "price_pro_monthly"
        mock_price.get = MagicMock(side_effect=lambda k: "price_pro_monthly" if k == "id" else None)

        mock_item = MagicMock()
        mock_item.price = mock_price
        mock_item.get = MagicMock(side_effect=lambda k: mock_price if k == "price" else None)

        mock_items_data = [mock_item]

        mock_items = MagicMock()
        mock_items.data = mock_items_data
        mock_items.get = MagicMock(side_effect=lambda k: mock_items_data if k == "data" else None)

        mock_stripe_sub = MagicMock()
        mock_stripe_sub.status = "active"
        mock_stripe_sub.current_period_start = 1704067200
        mock_stripe_sub.current_period_end = 1706745600
        mock_stripe_sub.items = mock_items
        mock_stripe_sub.get = MagicMock(side_effect=lambda k: mock_items if k == "items" else None)

        mock_plan = MagicMock()
        mock_plan.plan_id = 2
        mock_plan.name = "pro_monthly"

        # Plan not found by ID
        service.subscription_service.get_plan_by_id = AsyncMock(return_value=None)
        # But found by Stripe price ID
        service.subscription_service.get_plan_by_stripe_price_id = AsyncMock(return_value=mock_plan)
        service.subscription_service.get_user_subscription = AsyncMock(return_value=None)
        service.subscription_service.create_subscription = AsyncMock()

        with patch("app.services.webhook_service.stripe.Subscription.retrieve", return_value=mock_stripe_sub):
            with patch("app.services.tier_service.TierService"):
                with patch("app.services.usage_service.UsageService") as MockUsage:
                    mock_usage = AsyncMock()
                    MockUsage.return_value = mock_usage

                    await service._handle_subscription_checkout(mock_db, session)

        service.subscription_service.get_plan_by_stripe_price_id.assert_called_once_with(
            mock_db, "price_pro_monthly"
        )
        service.subscription_service.create_subscription.assert_called_once()

    @pytest.mark.asyncio
    async def test_subscription_checkout_skips_if_plan_not_found(self, service, mock_db):
        """Test that checkout is skipped if plan cannot be determined."""
        session = self._create_subscription_checkout_session(
            metadata={"user_id": "42"}  # No plan_id
        )

        mock_stripe_sub = MagicMock()
        mock_stripe_sub.status = "active"
        mock_stripe_sub.current_period_start = 1704067200
        mock_stripe_sub.current_period_end = 1706745600
        mock_stripe_sub.items = MagicMock()
        mock_stripe_sub.items.data = []  # No price items

        # Plan not found by any method
        service.subscription_service.get_plan_by_id = AsyncMock(return_value=None)
        service.subscription_service.get_plan_by_stripe_price_id = AsyncMock(return_value=None)

        with patch("app.services.webhook_service.stripe.Subscription.retrieve", return_value=mock_stripe_sub):
            await service._handle_subscription_checkout(mock_db, session)

        service.subscription_service.create_subscription.assert_not_called()
        mock_db.commit.assert_not_called()
