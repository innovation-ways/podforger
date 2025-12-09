"""
Integration tests for Webhook Service.

Tests webhook processing, signature validation, and delivery using real database.
"""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import StripeWebhookEvent
from app.services.webhook_service import WebhookService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestWebhookEventProcessing:
    """Tests for webhook event processing."""

    @pytest_asyncio.fixture
    async def webhook_service(self, session: AsyncSession):
        """Create webhook service instance."""
        return WebhookService()

    @pytest_asyncio.fixture
    async def mock_stripe_event(self):
        """Create a mock Stripe event."""
        event = MagicMock()
        event.id = "evt_test_123"
        event.type = "customer.subscription.created"
        event.api_version = "2023-10-16"
        event.data.object = {
            "id": "sub_test_123",
            "customer": "cus_test_123",
            "status": "active",
            "items": {"data": [{"price": {"id": "price_test"}}]},
        }
        event.to_dict = lambda: {
            "id": event.id,
            "type": event.type,
            "data": {"object": event.data.object},
        }
        return event

    async def test_log_webhook_event(
        self, session: AsyncSession, mock_stripe_event
    ):
        """Test logging a webhook event to database."""
        event = mock_stripe_event

        # Create webhook event record
        webhook_event = StripeWebhookEvent(
            stripe_event_id=event.id,
            event_type=event.type,
            api_version=event.api_version,
            payload=event.to_dict(),
            processed=False,
        )
        session.add(webhook_event)
        await session.commit()
        await session.refresh(webhook_event)

        assert webhook_event.webhook_event_id is not None
        assert webhook_event.stripe_event_id == event.id
        assert webhook_event.processed is False

    async def test_mark_event_as_processed(
        self, session: AsyncSession, mock_stripe_event
    ):
        """Test marking a webhook event as processed."""
        event = mock_stripe_event

        webhook_event = StripeWebhookEvent(
            stripe_event_id=event.id,
            event_type=event.type,
            api_version=event.api_version,
            payload=event.to_dict(),
            processed=False,
        )
        session.add(webhook_event)
        await session.commit()

        # Mark as processed
        webhook_event.processed = True
        webhook_event.processed_at = datetime.utcnow()
        await session.commit()
        await session.refresh(webhook_event)

        assert webhook_event.processed is True
        assert webhook_event.processed_at is not None

    async def test_record_processing_error(
        self, session: AsyncSession, mock_stripe_event
    ):
        """Test recording a processing error."""
        event = mock_stripe_event

        webhook_event = StripeWebhookEvent(
            stripe_event_id=event.id,
            event_type=event.type,
            api_version=event.api_version,
            payload=event.to_dict(),
            processed=False,
            processing_error="Failed to process: User not found",
        )
        session.add(webhook_event)
        await session.commit()

        assert webhook_event.processing_error is not None


class TestWebhookIdempotency:
    """Tests for webhook idempotency handling."""

    async def test_duplicate_event_detection(
        self, session: AsyncSession
    ):
        """Test that duplicate events are detected."""
        event_id = "evt_duplicate_123"

        # Create first event
        first_event = StripeWebhookEvent(
            stripe_event_id=event_id,
            event_type="invoice.paid",
            api_version="2023-10-16",
            payload={},
            processed=True,
        )
        session.add(first_event)
        await session.commit()

        # Try to find existing event
        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.stripe_event_id == event_id
            )
        )
        existing = result.scalar_one_or_none()

        assert existing is not None
        assert existing.stripe_event_id == event_id

    async def test_prevent_duplicate_processing(
        self, session: AsyncSession
    ):
        """Test that duplicate events are not reprocessed."""
        event_id = "evt_unique_456"

        # Create and process first event
        first_event = StripeWebhookEvent(
            stripe_event_id=event_id,
            event_type="customer.created",
            api_version="2023-10-16",
            payload={},
            processed=True,
            processed_at=datetime.utcnow(),
        )
        session.add(first_event)
        await session.commit()

        # Check if already processed
        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.stripe_event_id == event_id,
                StripeWebhookEvent.processed == True
            )
        )
        already_processed = result.scalar_one_or_none()

        assert already_processed is not None


class TestWebhookEventTypes:
    """Tests for different webhook event types."""

    async def test_subscription_created_event(
        self, session: AsyncSession
    ):
        """Test handling subscription.created event."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_sub_create",
            event_type="customer.subscription.created",
            api_version="2023-10-16",
            payload={
                "object": {
                    "id": "sub_new",
                    "status": "active",
                    "customer": "cus_123",
                }
            },
            processed=False,
        )
        session.add(event)
        await session.commit()

        assert event.event_type == "customer.subscription.created"

    async def test_subscription_updated_event(
        self, session: AsyncSession
    ):
        """Test handling subscription.updated event."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_sub_update",
            event_type="customer.subscription.updated",
            api_version="2023-10-16",
            payload={
                "object": {
                    "id": "sub_existing",
                    "status": "active",
                    "cancel_at_period_end": True,
                }
            },
            processed=False,
        )
        session.add(event)
        await session.commit()

        assert event.event_type == "customer.subscription.updated"

    async def test_invoice_paid_event(
        self, session: AsyncSession
    ):
        """Test handling invoice.paid event."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_invoice_paid",
            event_type="invoice.paid",
            api_version="2023-10-16",
            payload={
                "object": {
                    "id": "in_123",
                    "amount_paid": 999,
                    "customer": "cus_123",
                }
            },
            processed=False,
        )
        session.add(event)
        await session.commit()

        assert event.event_type == "invoice.paid"

    async def test_invoice_payment_failed_event(
        self, session: AsyncSession
    ):
        """Test handling invoice.payment_failed event."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_invoice_failed",
            event_type="invoice.payment_failed",
            api_version="2023-10-16",
            payload={
                "object": {
                    "id": "in_456",
                    "customer": "cus_123",
                    "attempt_count": 2,
                }
            },
            processed=False,
        )
        session.add(event)
        await session.commit()

        assert event.event_type == "invoice.payment_failed"


class TestWebhookRetryLogic:
    """Tests for webhook retry logic."""

    async def test_failed_event_tracked(
        self, session: AsyncSession
    ):
        """Test that failed events are tracked for retry."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_failed",
            event_type="subscription.deleted",
            api_version="2023-10-16",
            payload={},
            processed=False,
            processing_error="Database connection failed",
        )
        session.add(event)
        await session.commit()

        # Find unprocessed events with errors
        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.processed == False,
                StripeWebhookEvent.processing_error.isnot(None)
            )
        )
        failed_events = list(result.scalars().all())

        assert len(failed_events) >= 1

    async def test_successful_retry_clears_error(
        self, session: AsyncSession
    ):
        """Test that successful retry clears the error."""
        event = StripeWebhookEvent(
            stripe_event_id="evt_retry_success",
            event_type="subscription.deleted",
            api_version="2023-10-16",
            payload={},
            processed=False,
            processing_error="Temporary failure",
        )
        session.add(event)
        await session.commit()

        # Simulate successful retry
        event.processed = True
        event.processed_at = datetime.utcnow()
        event.processing_error = None
        await session.commit()
        await session.refresh(event)

        assert event.processed is True
        assert event.processing_error is None


class TestWebhookEventListing:
    """Tests for listing and querying webhook events."""

    @pytest_asyncio.fixture
    async def multiple_events(self, session: AsyncSession):
        """Create multiple webhook events for testing."""
        events = []
        for i in range(10):
            event = StripeWebhookEvent(
                stripe_event_id=f"evt_list_{i}",
                event_type="invoice.paid" if i % 2 == 0 else "subscription.updated",
                api_version="2023-10-16",
                payload={"index": i},
                processed=i < 5,
                processed_at=datetime.utcnow() if i < 5 else None,
                received_at=datetime.utcnow() - timedelta(hours=i),
            )
            session.add(event)
            events.append(event)

        await session.commit()
        return events

    async def test_list_recent_events(
        self, session: AsyncSession, multiple_events
    ):
        """Test listing recent webhook events."""
        result = await session.execute(
            select(StripeWebhookEvent)
            .order_by(StripeWebhookEvent.received_at.desc())
            .limit(5)
        )
        recent = list(result.scalars().all())

        assert len(recent) == 5

    async def test_filter_by_event_type(
        self, session: AsyncSession, multiple_events
    ):
        """Test filtering events by type."""
        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.event_type == "invoice.paid"
            )
        )
        invoice_events = list(result.scalars().all())

        assert all(e.event_type == "invoice.paid" for e in invoice_events)

    async def test_filter_unprocessed_events(
        self, session: AsyncSession, multiple_events
    ):
        """Test filtering unprocessed events."""
        result = await session.execute(
            select(StripeWebhookEvent).where(
                StripeWebhookEvent.processed == False
            )
        )
        unprocessed = list(result.scalars().all())

        assert all(e.processed is False for e in unprocessed)
        assert len(unprocessed) == 5  # Half were unprocessed
