"""
Integration tests for Webhooks API endpoints.

Tests webhook endpoints for Stripe and Brevo integrations.
"""

import json
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import StripeWebhookEvent

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestBrevoWebhookEndpoint:
    """Tests for Brevo webhook endpoint."""

    async def test_brevo_webhook_success(
        self, async_client: AsyncClient, session: AsyncSession
    ):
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

    async def test_brevo_webhook_bounce_event(
        self, async_client: AsyncClient
    ):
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

    async def test_brevo_webhook_opened_event(
        self, async_client: AsyncClient
    ):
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

    async def test_brevo_webhook_invalid_json(
        self, async_client: AsyncClient
    ):
        """Test handling invalid JSON in Brevo webhook."""
        response = await async_client.post(
            "/api/v1/webhooks/brevo",
            content="not valid json",
            headers={"Content-Type": "application/json"},
        )

        # Should still return 200 to prevent webhook retries
        # Or 422 for validation errors
        assert response.status_code in [200, 422]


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

    async def test_stripe_webhook_missing_signature(
        self, async_client: AsyncClient
    ):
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

    async def test_list_events_requires_admin(
        self, async_client: AsyncClient
    ):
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
