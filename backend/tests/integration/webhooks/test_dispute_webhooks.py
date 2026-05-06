"""
Integration tests for dispute webhook handling.

Tests verify that Stripe dispute events are processed correctly,
including dispute creation, resolution (won/lost), and fraud detection.
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch, AsyncMock
import stripe

from app.services.webhook_service import WebhookService
from app.models.billing import Invoice, Subscription, SubscriptionPlan

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest.fixture
async def webhook_service():
    """Create WebhookService instance."""
    return WebhookService()


@pytest.fixture
async def test_subscription_with_invoice(db_session, test_user):
    """Create test subscription and invoice for dispute testing."""
    # Create subscription plan
    plan = SubscriptionPlan(
        name="pro_test",
        display_name="Pro Test",
        price_cents=2999,
        monthly_minutes=300,
        is_active=True,
        billing_interval="month",
    )
    db_session.add(plan)
    await db_session.flush()

    # Create subscription
    subscription = Subscription(
        user_id=test_user.user_id,
        plan_id=plan.plan_id,
        stripe_subscription_id="sub_test_123",
        stripe_customer_id="cus_test_123",
        status="active",
        tier="pro",
        current_period_start=datetime.now(timezone.utc),
        current_period_end=datetime.now(timezone.utc),
    )
    db_session.add(subscription)
    await db_session.flush()

    # Create invoice
    invoice = Invoice(
        user_id=test_user.user_id,
        subscription_id=subscription.subscription_id,
        stripe_invoice_id="in_test_123",
        invoice_type="subscription",
        amount_total_cents=2999,
        amount_subtotal_cents=2999,
        amount_tax_cents=0,
        currency="USD",
        status="paid",
        paid_at=datetime.now(timezone.utc),
    )
    db_session.add(invoice)
    await db_session.commit()
    await db_session.refresh(invoice)
    await db_session.refresh(subscription)

    return subscription, invoice


def create_dispute_created_event(
    dispute_id="dp_test_123",
    charge_id="ch_test_123",
    amount=2999,
    reason="fraudulent",
    status="needs_response",
):
    """Helper to create mock Stripe dispute.created event."""
    event = MagicMock()
    event.type = "charge.dispute.created"
    event.id = "evt_test_dispute_created"
    event.data = MagicMock()
    event.data.object = MagicMock()
    event.data.object.id = dispute_id
    event.data.object.charge = charge_id
    event.data.object.amount = amount
    event.data.object.reason = reason
    event.data.object.status = status
    return event


def create_dispute_closed_event(
    dispute_id="dp_test_123",
    charge_id="ch_test_123",
    status="won",  # or "lost"
):
    """Helper to create mock Stripe dispute.closed event."""
    event = MagicMock()
    event.type = "charge.dispute.closed"
    event.id = "evt_test_dispute_closed"
    event.data = MagicMock()
    event.data.object = MagicMock()
    event.data.object.id = dispute_id
    event.data.object.charge = charge_id
    event.data.object.status = status
    return event


class TestDisputeCreatedWebhook:
    """Test suite for charge.dispute.created webhook events."""

    @patch("stripe.Charge.retrieve")
    async def test_dispute_created_logged_and_alerted(
        self,
        mock_charge_retrieve,
        webhook_service,
        test_subscription_with_invoice,
        db_session,
        caplog,
    ):
        """Dispute creation should log warning and alert."""
        # Arrange
        subscription, invoice = test_subscription_with_invoice
        event = create_dispute_created_event(charge_id="ch_test_123")

        # Mock Stripe charge retrieval
        mock_charge = MagicMock()
        mock_charge.invoice = invoice.stripe_invoice_id
        mock_charge_retrieve.return_value = mock_charge

        # Act
        await webhook_service.handle_dispute_created(db_session, event)

        # Assert
        assert "DISPUTE CREATED" in caplog.text
        assert "dp_test_123" in caplog.text  # dispute ID
        mock_charge_retrieve.assert_called_once()

    @patch("stripe.Charge.retrieve")
    async def test_dispute_created_subscription_flagged(
        self,
        mock_charge_retrieve,
        webhook_service,
        test_subscription_with_invoice,
        db_session,
        caplog,
    ):
        """Dispute should flag associated subscription for review."""
        # Arrange
        subscription, invoice = test_subscription_with_invoice
        event = create_dispute_created_event(charge_id="ch_test_123")

        # Mock Stripe charge retrieval
        mock_charge = MagicMock()
        mock_charge.invoice = invoice.stripe_invoice_id
        mock_charge_retrieve.return_value = mock_charge

        # Act
        await webhook_service.handle_dispute_created(db_session, event)

        # Assert
        assert "flagged for dispute review" in caplog.text
        assert str(subscription.subscription_id) in caplog.text

    @patch("stripe.Charge.retrieve")
    async def test_dispute_created_idempotency(
        self, mock_charge_retrieve, webhook_service, test_subscription_with_invoice, db_session
    ):
        """Same dispute event should be processed idempotently."""
        # Arrange
        subscription, invoice = test_subscription_with_invoice
        event = create_dispute_created_event(charge_id="ch_test_123")

        # Mock Stripe charge retrieval
        mock_charge = MagicMock()
        mock_charge.invoice = invoice.stripe_invoice_id
        mock_charge_retrieve.return_value = mock_charge

        # Act - Process twice
        await webhook_service.handle_dispute_created(db_session, event)
        await webhook_service.handle_dispute_created(db_session, event)

        # Assert - Should not raise exception, should be idempotent
        assert mock_charge_retrieve.call_count == 2  # Called twice but no errors

    @patch("stripe.Charge.retrieve")
    async def test_dispute_created_unknown_charge(
        self, mock_charge_retrieve, webhook_service, db_session, caplog
    ):
        """Dispute for unknown charge should be logged."""
        # Arrange
        event = create_dispute_created_event(charge_id="ch_unknown_999")

        # Mock Stripe charge retrieval with no invoice
        mock_charge = MagicMock()
        mock_charge.invoice = None  # No invoice linked
        mock_charge_retrieve.return_value = mock_charge

        # Act
        await webhook_service.handle_dispute_created(db_session, event)

        # Assert
        assert "DISPUTE CREATED" in caplog.text
        # Should still log even if no invoice found

    @patch("stripe.Charge.retrieve")
    async def test_dispute_created_stripe_error_handled(
        self, mock_charge_retrieve, webhook_service, db_session, caplog
    ):
        """Stripe API error during charge retrieval should be handled gracefully."""
        # Arrange
        event = create_dispute_created_event(charge_id="ch_test_123")

        # Mock Stripe error
        mock_charge_retrieve.side_effect = stripe.error.StripeError("API Error")

        # Act
        await webhook_service.handle_dispute_created(db_session, event)

        # Assert - Should not raise, just log error
        assert "Failed to retrieve charge" in caplog.text or "API Error" in caplog.text


class TestDisputeClosedWebhook:
    """Test suite for charge.dispute.closed webhook events."""

    @patch("stripe.Charge.retrieve")
    async def test_dispute_closed_won_subscription_restored(
        self,
        mock_charge_retrieve,
        webhook_service,
        test_subscription_with_invoice,
        db_session,
        caplog,
    ):
        """Won dispute should clear flag and restore subscription."""
        # Arrange
        subscription, invoice = test_subscription_with_invoice
        event = create_dispute_closed_event(charge_id="ch_test_123", status="won")

        # Mock Stripe charge retrieval
        mock_charge = MagicMock()
        mock_charge.invoice = invoice.stripe_invoice_id
        mock_charge_retrieve.return_value = mock_charge

        # Act
        await webhook_service.handle_dispute_closed(db_session, event)

        # Assert
        assert "Dispute WON" in caplog.text
        assert "subscription restored" in caplog.text

    @patch("stripe.Charge.retrieve")
    async def test_dispute_closed_lost_subscription_cancelled(
        self,
        mock_charge_retrieve,
        webhook_service,
        test_subscription_with_invoice,
        db_session,
        caplog,
    ):
        """Lost dispute should cancel subscription and update invoice."""
        # Arrange
        subscription, invoice = test_subscription_with_invoice
        event = create_dispute_closed_event(charge_id="ch_test_123", status="lost")

        # Mock Stripe charge retrieval
        mock_charge = MagicMock()
        mock_charge.invoice = invoice.stripe_invoice_id
        mock_charge_retrieve.return_value = mock_charge

        # Act
        await webhook_service.handle_dispute_closed(db_session, event)
        await db_session.refresh(invoice)
        await db_session.refresh(subscription)

        # Assert
        assert "Dispute LOST" in caplog.text
        assert invoice.status == "disputed_lost"
        # Subscription should be downgraded
        assert subscription.tier == "free"

    @patch("stripe.Charge.retrieve")
    async def test_dispute_closed_idempotency(
        self, mock_charge_retrieve, webhook_service, test_subscription_with_invoice, db_session
    ):
        """Same dispute closed event should be processed idempotently."""
        # Arrange
        subscription, invoice = test_subscription_with_invoice
        event = create_dispute_closed_event(charge_id="ch_test_123", status="won")

        # Mock Stripe charge retrieval
        mock_charge = MagicMock()
        mock_charge.invoice = invoice.stripe_invoice_id
        mock_charge_retrieve.return_value = mock_charge

        # Act - Process twice
        await webhook_service.handle_dispute_closed(db_session, event)
        await webhook_service.handle_dispute_closed(db_session, event)

        # Assert - Should not raise exception
        assert mock_charge_retrieve.call_count == 2

    @patch("stripe.Charge.retrieve")
    async def test_dispute_closed_unknown_charge(
        self, mock_charge_retrieve, webhook_service, db_session, caplog
    ):
        """Dispute closed for unknown charge should be logged and return early."""
        # Arrange
        event = create_dispute_closed_event(charge_id="ch_unknown_999", status="won")

        # Mock Stripe charge retrieval with no invoice
        mock_charge = MagicMock()
        mock_charge.invoice = None  # No invoice
        mock_charge_retrieve.return_value = mock_charge

        # Act
        await webhook_service.handle_dispute_closed(db_session, event)

        # Assert
        assert "unknown charge" in caplog.text.lower()

    @patch("stripe.Charge.retrieve")
    async def test_dispute_closed_other_status(
        self,
        mock_charge_retrieve,
        webhook_service,
        test_subscription_with_invoice,
        db_session,
        caplog,
    ):
        """Dispute with other status (not won/lost) should be logged."""
        # Arrange
        subscription, invoice = test_subscription_with_invoice
        event = create_dispute_closed_event(
            charge_id="ch_test_123", status="warning_needs_response"
        )

        # Mock Stripe charge retrieval
        mock_charge = MagicMock()
        mock_charge.invoice = invoice.stripe_invoice_id
        mock_charge_retrieve.return_value = mock_charge

        # Act
        await webhook_service.handle_dispute_closed(db_session, event)

        # Assert
        assert "warning_needs_response" in caplog.text

    @patch("stripe.Charge.retrieve")
    async def test_dispute_closed_lost_updates_database(
        self, mock_charge_retrieve, webhook_service, test_subscription_with_invoice, db_session
    ):
        """Lost dispute should persist changes to database."""
        # Arrange
        subscription, invoice = test_subscription_with_invoice
        event = create_dispute_closed_event(charge_id="ch_test_123", status="lost")

        # Mock Stripe charge retrieval
        mock_charge = MagicMock()
        mock_charge.invoice = invoice.stripe_invoice_id
        mock_charge_retrieve.return_value = mock_charge

        # Act
        await webhook_service.handle_dispute_closed(db_session, event)

        # Verify persistence by re-querying
        from sqlalchemy import select

        stmt = select(Invoice).where(Invoice.invoice_id == invoice.invoice_id)
        result = await db_session.execute(stmt)
        refreshed_invoice = result.scalar_one()

        # Assert
        assert refreshed_invoice.status == "disputed_lost"

    @patch("stripe.Charge.retrieve")
    async def test_dispute_closed_lost_inactive_subscription(
        self, mock_charge_retrieve, webhook_service, test_subscription_with_invoice, db_session
    ):
        """Lost dispute on inactive subscription should not double-cancel."""
        # Arrange
        subscription, invoice = test_subscription_with_invoice
        subscription.status = "canceled"  # Already cancelled
        await db_session.commit()

        event = create_dispute_closed_event(charge_id="ch_test_123", status="lost")

        # Mock Stripe charge retrieval
        mock_charge = MagicMock()
        mock_charge.invoice = invoice.stripe_invoice_id
        mock_charge_retrieve.return_value = mock_charge

        # Act
        await webhook_service.handle_dispute_closed(db_session, event)
        await db_session.refresh(subscription)

        # Assert - Should remain canceled, tier should still be free
        assert subscription.tier == "free"
