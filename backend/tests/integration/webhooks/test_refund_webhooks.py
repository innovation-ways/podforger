"""
Integration tests for refund webhook handling.

Tests verify that Stripe refund events are processed correctly,
including full refunds, partial refunds, and edge cases.
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch, AsyncMock

from app.services.webhook_service import WebhookService
from app.models.billing import Invoice, Subscription, SubscriptionPlan

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest.fixture
async def webhook_service():
    """Create WebhookService instance."""
    return WebhookService()


@pytest.fixture
async def test_invoice(db_session, test_user):
    """Create test invoice for refund testing."""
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

    return invoice


def create_refund_event(
    charge_id="ch_test_123",
    invoice_id="in_test_123",
    amount_refunded=2999,
    currency="usd",
):
    """Helper to create mock Stripe refund event."""
    event = MagicMock()
    event.type = "charge.refunded"
    event.id = "evt_test_refund"
    event.data = MagicMock()
    event.data.object = MagicMock()
    event.data.object.id = charge_id
    event.data.object.invoice = invoice_id
    event.data.object.amount_refunded = amount_refunded
    event.data.object.currency = currency
    return event


class TestChargeRefundedWebhook:
    """Test suite for charge.refunded webhook events."""

    async def test_charge_refunded_full_refund_success(
        self, webhook_service, test_invoice, db_session
    ):
        """Full refund should update invoice status and log transaction."""
        # Arrange
        event = create_refund_event(
            invoice_id=test_invoice.stripe_invoice_id,
            amount_refunded=test_invoice.amount_total_cents,
        )

        # Act
        await webhook_service.handle_charge_refunded(db_session, event)
        await db_session.refresh(test_invoice)

        # Assert
        assert test_invoice.status == "refunded"

    async def test_charge_refunded_partial_refund_success(
        self, webhook_service, test_invoice, db_session
    ):
        """Partial refund should calculate correctly and update status."""
        # Arrange
        partial_amount = 1000  # $10.00 of $29.99
        event = create_refund_event(
            invoice_id=test_invoice.stripe_invoice_id,
            amount_refunded=partial_amount,
        )

        # Act
        await webhook_service.handle_charge_refunded(db_session, event)
        await db_session.refresh(test_invoice)

        # Assert
        assert test_invoice.status == "partially_refunded"

    async def test_charge_refunded_idempotency(
        self, webhook_service, test_invoice, db_session
    ):
        """Same refund event processed only once (status doesn't change on duplicate)."""
        # Arrange
        event = create_refund_event(
            invoice_id=test_invoice.stripe_invoice_id,
            amount_refunded=test_invoice.amount_total_cents,
        )

        # Act - Process twice
        await webhook_service.handle_charge_refunded(db_session, event)
        await db_session.refresh(test_invoice)
        first_status = test_invoice.status

        await webhook_service.handle_charge_refunded(db_session, event)
        await db_session.refresh(test_invoice)
        second_status = test_invoice.status

        # Assert - Status remains the same
        assert first_status == "refunded"
        assert second_status == "refunded"
        assert first_status == second_status

    async def test_charge_refunded_unknown_charge_logged(
        self, webhook_service, db_session, caplog
    ):
        """Unknown charge ID should be logged, not error."""
        # Arrange
        event = create_refund_event(
            invoice_id="in_unknown_999",  # Non-existent invoice
            amount_refunded=1000,
        )

        # Act
        await webhook_service.handle_charge_refunded(db_session, event)

        # Assert - Should not raise exception, just log warning
        assert "unknown charge" in caplog.text.lower() or "refund for unknown" in caplog.text.lower()

    async def test_charge_refunded_zero_amount_handled(
        self, webhook_service, test_invoice, db_session, caplog
    ):
        """Zero amount refund edge case should be logged and skipped."""
        # Arrange
        event = create_refund_event(
            invoice_id=test_invoice.stripe_invoice_id,
            amount_refunded=0,
        )
        original_status = test_invoice.status

        # Act
        await webhook_service.handle_charge_refunded(db_session, event)
        await db_session.refresh(test_invoice)

        # Assert - Status should not change
        assert test_invoice.status == original_status
        assert "zero amount" in caplog.text.lower()

    async def test_charge_refunded_currency_mismatch_handled(
        self, webhook_service, test_invoice, db_session, caplog
    ):
        """Non-USD currency handling should log warning."""
        # Arrange
        event = create_refund_event(
            invoice_id=test_invoice.stripe_invoice_id,
            amount_refunded=2999,
            currency="eur",  # Different from invoice USD
        )

        # Act
        await webhook_service.handle_charge_refunded(db_session, event)

        # Assert - Should log currency mismatch warning
        assert "currency mismatch" in caplog.text.lower()

    async def test_charge_refunded_updates_database(
        self, webhook_service, test_invoice, db_session
    ):
        """Refund should persist to database correctly."""
        # Arrange
        event = create_refund_event(
            invoice_id=test_invoice.stripe_invoice_id,
            amount_refunded=test_invoice.amount_total_cents,
        )

        # Act
        await webhook_service.handle_charge_refunded(db_session, event)

        # Verify persistence by re-querying
        from sqlalchemy import select
        stmt = select(Invoice).where(Invoice.invoice_id == test_invoice.invoice_id)
        result = await db_session.execute(stmt)
        refreshed_invoice = result.scalar_one()

        # Assert
        assert refreshed_invoice.status == "refunded"

    async def test_charge_refunded_boundary_equal_to_total(
        self, webhook_service, test_invoice, db_session
    ):
        """Refund exactly equal to total should be treated as full refund."""
        # Arrange
        event = create_refund_event(
            invoice_id=test_invoice.stripe_invoice_id,
            amount_refunded=test_invoice.amount_total_cents,  # Exactly equal
        )

        # Act
        await webhook_service.handle_charge_refunded(db_session, event)
        await db_session.refresh(test_invoice)

        # Assert
        assert test_invoice.status == "refunded"

    async def test_charge_refunded_boundary_one_cent_less(
        self, webhook_service, test_invoice, db_session
    ):
        """Refund one cent less than total should be partial."""
        # Arrange
        event = create_refund_event(
            invoice_id=test_invoice.stripe_invoice_id,
            amount_refunded=test_invoice.amount_total_cents - 1,  # One cent less
        )

        # Act
        await webhook_service.handle_charge_refunded(db_session, event)
        await db_session.refresh(test_invoice)

        # Assert
        assert test_invoice.status == "partially_refunded"

    async def test_charge_refunded_multiple_partial_refunds(
        self, webhook_service, test_invoice, db_session
    ):
        """Multiple partial refunds should track cumulative amounts correctly.

        Note: Stripe sends cumulative amount_refunded in each event, not incremental.
        First refund of $10: amount_refunded=1000
        Second refund of $19.99: amount_refunded=2999 (cumulative total)
        """
        # Arrange - First partial refund
        event1 = create_refund_event(
            invoice_id=test_invoice.stripe_invoice_id,
            amount_refunded=1000,  # First partial refund ($10)
        )
        # Second event has CUMULATIVE amount (Stripe behavior)
        event2 = create_refund_event(
            invoice_id=test_invoice.stripe_invoice_id,
            amount_refunded=2999,  # Cumulative total ($29.99 = full amount)
        )

        # Act
        await webhook_service.handle_charge_refunded(db_session, event1)
        await db_session.refresh(test_invoice)
        first_status = test_invoice.status

        await webhook_service.handle_charge_refunded(db_session, event2)
        await db_session.refresh(test_invoice)
        final_status = test_invoice.status

        # Assert
        assert first_status == "partially_refunded"
        # After cumulative refund equals full amount, should be fully refunded
        assert final_status == "refunded"
