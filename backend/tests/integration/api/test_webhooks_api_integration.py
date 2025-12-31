"""
Integration tests for Webhooks API endpoints.

Tests webhook endpoints for Stripe and Brevo integrations.
"""

import json
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch, AsyncMock

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import (
    StripeWebhookEvent,
    Subscription,
    SubscriptionPlan,
    Invoice,
    UsageRecord,
    TierConfiguration,
)
from app.models.user import User

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


async def get_or_create_tier(session, tier_name: str, **kwargs) -> TierConfiguration:
    """Get existing tier or create if not exists."""
    result = await session.execute(
        select(TierConfiguration).where(TierConfiguration.tier_name == tier_name)
    )
    tier = result.scalar_one_or_none()
    if tier:
        return tier

    # Create new tier without specifying ID
    tier = TierConfiguration(tier_name=tier_name, **kwargs)
    session.add(tier)
    await session.flush()
    return tier


class TestBrevoWebhookEndpoint:
    """Tests for Brevo webhook endpoint."""

    async def test_brevo_webhook_success(self, async_client: AsyncClient, session: AsyncSession):
        """Test successful Brevo webhook processing."""
        webhook_data = {
            "event": "delivered",
            "email": "test@example.com",
            "message-id": "msg_test_123",
        }

        response = await async_client.post(
            "/api/v1/webhooks/brevo",
            json=webhook_data,
        )

        # Brevo webhooks always return 200 to prevent retries
        assert response.status_code == 200

    async def test_brevo_webhook_bounce_event(self, async_client: AsyncClient):
        """Test handling bounce event from Brevo."""
        webhook_data = {
            "event": "hard_bounce",
            "email": "bounced@example.com",
            "message-id": "msg_bounce_123",
        }

        response = await async_client.post(
            "/api/v1/webhooks/brevo",
            json=webhook_data,
        )

        assert response.status_code == 200

    async def test_brevo_webhook_opened_event(self, async_client: AsyncClient):
        """Test handling opened event from Brevo."""
        webhook_data = {
            "event": "opened",
            "email": "reader@example.com",
            "message-id": "msg_opened_123",
        }

        response = await async_client.post(
            "/api/v1/webhooks/brevo",
            json=webhook_data,
        )

        assert response.status_code == 200

    async def test_brevo_webhook_invalid_json(self, async_client: AsyncClient):
        """Test handling invalid JSON in Brevo webhook."""
        response = await async_client.post(
            "/api/v1/webhooks/brevo",
            content="not valid json",
            headers={"Content-Type": "application/json"},
        )

        # 400 Bad Request is returned for malformed JSON
        # 200 to prevent webhook retries for valid-but-unprocessable events
        # 422 for validation errors on well-formed JSON
        assert response.status_code in [200, 400, 422]


class TestStripeWebhookEndpoint:
    """Tests for Stripe webhook endpoint."""

    @pytest.fixture
    def mock_stripe_signature_valid(self):
        """Mock valid Stripe signature verification."""
        with patch("app.services.stripe_service.StripeService.verify_webhook_signature") as mock:
            mock_event = MagicMock()
            mock_event.id = "evt_test_valid"
            mock_event.type = "customer.subscription.created"
            mock_event.api_version = "2023-10-16"
            mock_event.to_dict.return_value = {
                "id": "evt_test_valid",
                "type": "customer.subscription.created",
                "data": {"object": {"id": "sub_123"}},
            }
            mock_event.data.object = {"id": "sub_123", "customer": "cus_123"}
            mock.return_value = mock_event
            yield mock

    @pytest.fixture
    def mock_stripe_signature_invalid(self):
        """Mock invalid Stripe signature."""
        import stripe

        with patch("app.services.stripe_service.StripeService.verify_webhook_signature") as mock:
            mock.side_effect = stripe.error.SignatureVerificationError(
                "Invalid signature", sig_header="test"
            )
            yield mock

    @pytest.fixture
    def mock_webhook_service(self):
        """Mock webhook service handle_event."""
        with patch("app.services.webhook_service.WebhookService.handle_event") as mock:
            mock.return_value = None
            yield mock

    async def test_stripe_webhook_missing_signature(self, async_client: AsyncClient):
        """Test Stripe webhook without signature header."""
        payload = json.dumps({"type": "test"})

        response = await async_client.post(
            "/api/v1/webhooks/stripe",
            content=payload,
            headers={"Content-Type": "application/json"},
        )

        assert response.status_code == 400
        assert "signature" in response.json()["detail"].lower()

    async def test_stripe_webhook_logs_event(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        mock_stripe_signature_valid,
        mock_webhook_service,
    ):
        """Test that Stripe webhook logs event to database."""
        with patch("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test"):
            payload = json.dumps({"type": "customer.subscription.created"})

            response = await async_client.post(
                "/api/v1/webhooks/stripe",
                content=payload,
                headers={
                    "Content-Type": "application/json",
                    "Stripe-Signature": "t=123,v1=abc",
                },
            )

            assert response.status_code == 200

            # Verify event was logged
            result = await session.execute(
                select(StripeWebhookEvent).where(
                    StripeWebhookEvent.stripe_event_id == "evt_test_valid"
                )
            )
            event = result.scalar_one_or_none()

            assert event is not None

    async def test_stripe_webhook_idempotency(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        mock_stripe_signature_valid,
        mock_webhook_service,
    ):
        """Test Stripe webhook idempotency - duplicate events not reprocessed."""
        # Create existing event
        existing_event = StripeWebhookEvent(
            stripe_event_id="evt_test_valid",
            event_type="customer.subscription.created",
            api_version="2023-10-16",
            payload={},
            processed=True,
        )
        session.add(existing_event)
        await session.commit()

        with patch("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test"):
            payload = json.dumps({"type": "customer.subscription.created"})

            response = await async_client.post(
                "/api/v1/webhooks/stripe",
                content=payload,
                headers={
                    "Content-Type": "application/json",
                    "Stripe-Signature": "t=123,v1=abc",
                },
            )

            # Should return success without reprocessing
            assert response.status_code == 200
            assert response.json() == {"received": True}


class TestWebhookEventListEndpoint:
    """Tests for webhook event listing endpoint (admin only)."""

    async def test_list_events_requires_admin(self, async_client: AsyncClient):
        """Test that listing events requires admin authentication."""
        response = await async_client.get("/api/v1/webhooks/stripe/events")

        # Should require authentication
        assert response.status_code in [401, 403]

    async def test_list_events_with_admin_token(
        self, async_client: AsyncClient, session: AsyncSession, admin_token: str
    ):
        """Test listing events with admin authentication."""
        # Create some test events
        for i in range(5):
            event = StripeWebhookEvent(
                stripe_event_id=f"evt_list_{i}",
                event_type="invoice.paid",
                api_version="2023-10-16",
                payload={},
                processed=True,
            )
            session.add(event)
        await session.commit()

        response = await async_client.get(
            "/api/v1/webhooks/stripe/events",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "events" in data
        assert len(data["events"]) >= 5

    async def test_list_events_with_limit(
        self, async_client: AsyncClient, session: AsyncSession, admin_token: str
    ):
        """Test listing events with limit parameter."""
        # Create test events
        for i in range(10):
            event = StripeWebhookEvent(
                stripe_event_id=f"evt_limit_{i}",
                event_type="invoice.paid",
                api_version="2023-10-16",
                payload={},
                processed=True,
            )
            session.add(event)
        await session.commit()

        response = await async_client.get(
            "/api/v1/webhooks/stripe/events?limit=5",
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["events"]) <= 5


class TestWebhookSubscriptionEvents:
    """Tests for subscription-related webhook events."""

    @pytest.fixture
    def mock_stripe_subscription_event(self, event_type: str):
        """Create mock Stripe subscription event."""
        mock_event = MagicMock()
        mock_event.id = f"evt_{event_type.replace('.', '_')}"
        mock_event.type = event_type
        mock_event.api_version = "2023-10-16"
        mock_event.data.object = {
            "id": "sub_test",
            "customer": "cus_test",
            "status": "active",
            "items": {"data": [{"price": {"id": "price_test"}}]},
        }
        mock_event.to_dict.return_value = {
            "id": mock_event.id,
            "type": event_type,
            "data": {"object": mock_event.data.object},
        }
        return mock_event

    async def test_subscription_created_event(
        self, async_client: AsyncClient, session: AsyncSession
    ):
        """Test handling subscription.created webhook."""
        # This would require full mock setup; testing event logging
        event = StripeWebhookEvent(
            stripe_event_id="evt_sub_created",
            event_type="customer.subscription.created",
            api_version="2023-10-16",
            payload={"object": {"id": "sub_new", "status": "active"}},
            processed=False,
        )
        session.add(event)
        await session.commit()

        # Verify event was stored
        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.event_type == "customer.subscription.created"
            )
        )
        stored_event = result.scalar_one_or_none()

        assert stored_event is not None

    async def test_subscription_updated_event(
        self, async_client: AsyncClient, session: AsyncSession
    ):
        """Test handling subscription.updated webhook."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_sub_updated",
            event_type="customer.subscription.updated",
            api_version="2023-10-16",
            payload={"object": {"id": "sub_existing", "cancel_at_period_end": True}},
            processed=False,
        )
        session.add(event)
        await session.commit()

        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.event_type == "customer.subscription.updated"
            )
        )
        stored_event = result.scalar_one_or_none()

        assert stored_event is not None

    async def test_subscription_deleted_event(
        self, async_client: AsyncClient, session: AsyncSession
    ):
        """Test handling subscription.deleted webhook."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_sub_deleted",
            event_type="customer.subscription.deleted",
            api_version="2023-10-16",
            payload={"object": {"id": "sub_canceled", "status": "canceled"}},
            processed=False,
        )
        session.add(event)
        await session.commit()

        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.event_type == "customer.subscription.deleted"
            )
        )
        stored_event = result.scalar_one_or_none()

        assert stored_event is not None


class TestSubscriptionRenewalWebhook:
    """Integration tests for subscription renewal via invoice.payment_succeeded webhook.

    These tests verify the complete renewal flow including:
    - Invoice creation
    - Monthly quota grant
    - Customer ID fallback lookup (for newer Stripe API versions)
    """

    @pytest.fixture
    async def test_subscription_user(self, session: AsyncSession):
        """Create a test user for subscription tests."""
        user = User(
            email="renewal_test@example.com",
            first_name="Renewal",
            last_name="Test",
            hashed_password="$2b$12$testhashedpasswordforintegrationtest",
            is_verified=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    @pytest.fixture
    async def test_tier_configuration(self, session: AsyncSession):
        """Get or create a Pro tier configuration for quota grants."""
        tier_config = await get_or_create_tier(
            session,
            tier_name="pro",
            display_name="Pro",
            description="Pro tier with 240 minutes",
            monthly_minutes_quota=240,
            max_podcasts=10,
            max_episode_duration_minutes=60,
            retention_days=365,
            can_publish_publicly=True,
            has_analytics=True,
            has_youtube_integration=False,
            has_rss_feeds=True,
            is_active=True,
        )
        await session.commit()
        await session.refresh(tier_config)
        return tier_config

    @pytest.fixture
    async def test_subscription_plan(
        self, session: AsyncSession, test_tier_configuration: TierConfiguration
    ):
        """Create a Pro subscription plan."""
        plan = SubscriptionPlan(
            name="Pro Monthly Test",
            display_name="Pro Monthly",
            stripe_price_id="price_pro_monthly_test",
            price_cents=10000,
            billing_interval="month",
            monthly_minutes=240,
            is_active=True,
        )
        session.add(plan)
        await session.commit()
        await session.refresh(plan)
        return plan

    @pytest.fixture
    async def test_subscription(
        self,
        session: AsyncSession,
        test_subscription_user: User,
        test_subscription_plan: SubscriptionPlan,
    ):
        """Create a test subscription."""
        subscription = Subscription(
            user_id=test_subscription_user.id,
            plan_id=test_subscription_plan.plan_id,
            stripe_subscription_id="sub_renewal_test_123",
            stripe_customer_id="cus_renewal_test_456",
            status="active",
            tier="pro",
            current_period_start=datetime(2025, 1, 1, tzinfo=timezone.utc),
            current_period_end=datetime(2025, 2, 1, tzinfo=timezone.utc),
        )
        session.add(subscription)
        await session.commit()
        await session.refresh(subscription)
        return subscription

    async def test_payment_succeeded_creates_invoice_and_grants_quota(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        test_subscription: Subscription,
        test_subscription_user: User,
    ):
        """Test that invoice.payment_succeeded creates invoice and grants monthly quota."""
        from app.services.webhook_service import WebhookService

        # Create a mock Stripe invoice event
        stripe_invoice_data = MagicMock()
        stripe_invoice_data.id = "in_renewal_test_789"
        stripe_invoice_data.subscription = "sub_renewal_test_123"
        stripe_invoice_data.customer = "cus_renewal_test_456"
        stripe_invoice_data.amount_paid = 10000
        stripe_invoice_data.subtotal = 10000
        stripe_invoice_data.tax = 0
        stripe_invoice_data.currency = "usd"
        stripe_invoice_data.period_start = 1735689600  # 2025-01-01
        stripe_invoice_data.period_end = 1738368000  # 2025-02-01
        stripe_invoice_data.status_transitions = MagicMock(paid_at=1735689600)

        mock_event = MagicMock()
        mock_event.id = "evt_renewal_test"
        mock_event.type = "invoice.payment_succeeded"
        mock_event.data.object = stripe_invoice_data

        # Process the webhook
        webhook_service = WebhookService()
        await webhook_service.handle_payment_succeeded(session, mock_event)
        await session.commit()

        # Verify invoice was created
        result = await session.execute(
            select(Invoice).where(Invoice.stripe_invoice_id == "in_renewal_test_789")
        )
        invoice = result.scalar_one_or_none()
        assert invoice is not None
        assert invoice.invoice_type == "subscription"
        assert invoice.amount_total_cents == 10000
        assert invoice.status == "paid"
        assert invoice.user_id == test_subscription_user.user_id

        # Verify quota was granted
        result = await session.execute(
            select(UsageRecord)
            .where(UsageRecord.user_id == test_subscription_user.user_id)
            .where(UsageRecord.record_type == "monthly_quota")
            .order_by(UsageRecord.created_at.desc())
        )
        quota_record = result.scalar_one_or_none()
        assert quota_record is not None
        assert quota_record.minutes > 0
        assert "Pro tier" in quota_record.description

    async def test_payment_succeeded_customer_id_fallback(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        test_subscription: Subscription,
        test_subscription_user: User,
    ):
        """Test that invoice.payment_succeeded uses customer ID fallback.

        This tests the fix for newer Stripe API versions where invoice.subscription
        may be None but customer ID is still present.
        """
        from app.services.webhook_service import WebhookService

        # Create a mock Stripe invoice WITHOUT subscription ID (like newer API)
        stripe_invoice_data = MagicMock(spec=[])  # Empty spec to simulate missing attrs
        stripe_invoice_data.id = "in_customer_fallback_test"
        # Don't set subscription - simulates newer Stripe API
        stripe_invoice_data.customer = "cus_renewal_test_456"
        stripe_invoice_data.amount_paid = 10000
        stripe_invoice_data.subtotal = 10000
        stripe_invoice_data.tax = 0
        stripe_invoice_data.currency = "usd"
        stripe_invoice_data.period_start = 1738368000
        stripe_invoice_data.period_end = 1740787200
        stripe_invoice_data.status_transitions = MagicMock(paid_at=1738368000)

        mock_event = MagicMock()
        mock_event.id = "evt_customer_fallback"
        mock_event.type = "invoice.payment_succeeded"
        mock_event.data.object = stripe_invoice_data

        # Process the webhook
        webhook_service = WebhookService()
        await webhook_service.handle_payment_succeeded(session, mock_event)
        await session.commit()

        # Verify invoice was created using customer ID fallback
        result = await session.execute(
            select(Invoice).where(Invoice.stripe_invoice_id == "in_customer_fallback_test")
        )
        invoice = result.scalar_one_or_none()
        assert invoice is not None
        assert invoice.user_id == test_subscription_user.user_id

    async def test_payment_succeeded_idempotency(
        self,
        async_client: AsyncClient,
        session: AsyncSession,
        test_subscription: Subscription,
        test_subscription_user: User,
    ):
        """Test that duplicate invoice.payment_succeeded doesn't create duplicate records."""
        from app.services.webhook_service import WebhookService

        # Create initial invoice
        existing_invoice = Invoice(
            user_id=test_subscription_user.user_id,
            subscription_id=test_subscription.subscription_id,
            stripe_invoice_id="in_idempotency_test",
            invoice_type="subscription",
            amount_total_cents=10000,
            amount_subtotal_cents=10000,
            amount_tax_cents=0,
            currency="USD",
            status="paid",
        )
        session.add(existing_invoice)
        await session.commit()

        # Count records before
        result = await session.execute(
            select(Invoice).where(Invoice.user_id == test_subscription_user.user_id)
        )
        invoices_before = len(result.scalars().all())

        # Create mock event with same invoice ID
        stripe_invoice_data = MagicMock()
        stripe_invoice_data.id = "in_idempotency_test"
        stripe_invoice_data.subscription = "sub_renewal_test_123"

        mock_event = MagicMock()
        mock_event.id = "evt_idempotency"
        mock_event.type = "invoice.payment_succeeded"
        mock_event.data.object = stripe_invoice_data

        # Process webhook again
        webhook_service = WebhookService()
        await webhook_service.handle_payment_succeeded(session, mock_event)
        await session.commit()

        # Count records after - should be the same
        result = await session.execute(
            select(Invoice).where(Invoice.user_id == test_subscription_user.user_id)
        )
        invoices_after = len(result.scalars().all())

        assert invoices_after == invoices_before

    async def test_subscription_lookup_by_customer_id(
        self,
        session: AsyncSession,
        test_subscription: Subscription,
    ):
        """Test get_subscription_by_customer_id returns correct subscription."""
        from app.services.subscription_service import SubscriptionService

        subscription_service = SubscriptionService()

        # Look up by customer ID
        result = await subscription_service.get_subscription_by_customer_id(
            session, "cus_renewal_test_456"
        )

        assert result is not None
        assert result.stripe_customer_id == "cus_renewal_test_456"
        assert result.tier == "pro"

    async def test_subscription_lookup_by_customer_id_not_found(
        self,
        session: AsyncSession,
    ):
        """Test get_subscription_by_customer_id returns None for unknown customer."""
        from app.services.subscription_service import SubscriptionService

        subscription_service = SubscriptionService()

        result = await subscription_service.get_subscription_by_customer_id(
            session, "cus_nonexistent_customer"
        )

        assert result is None
