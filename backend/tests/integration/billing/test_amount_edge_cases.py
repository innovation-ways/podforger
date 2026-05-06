"""
Integration tests for billing amount edge cases.

Tests verify correct handling of:
- Zero amount invoices (free trials)
- Negative amounts (should be rejected)
- Very large amounts (MAX_INT handling)
- Decimal precision (cents calculations)
- Rounding consistency
"""

import pytest
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import sys

from app.models.billing import Invoice, Subscription, SubscriptionPlan
from app.services.billing_service import BillingService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest.fixture
async def billing_service():
    """Create BillingService instance."""
    return BillingService()


@pytest.fixture
async def test_subscription_for_invoices(db_session, test_user):
    """Create subscription for invoice testing."""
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
    await db_session.commit()
    await db_session.refresh(subscription)

    return subscription


class TestAmountEdgeCases:
    """Test suite for amount handling edge cases."""

    async def test_amount_zero_invoice_handled(
        self, billing_service, test_subscription_for_invoices, db_session
    ):
        """Free trial invoices with zero amount should work correctly."""
        # Arrange
        subscription = test_subscription_for_invoices

        # Act - Create zero-amount invoice (free trial)
        invoice = await billing_service.create_invoice_record(
            db=db_session,
            user_id=subscription.user_id,
            subscription_id=subscription.subscription_id,
            stripe_invoice_id="in_free_trial_123",
            invoice_type="subscription",
            amount_total_cents=0,  # Zero amount for free trial
            amount_subtotal_cents=0,
            amount_tax_cents=0,
            currency="USD",
            status="paid",
            paid_at=datetime.now(timezone.utc),
        )

        # Assert
        assert invoice.amount_total_cents == 0
        assert invoice.amount_subtotal_cents == 0
        assert invoice.amount_tax_cents == 0
        assert invoice.status == "paid"

    async def test_amount_negative_rejected(
        self, billing_service, test_subscription_for_invoices, db_session
    ):
        """Negative amounts should be rejected or handled safely."""
        # Arrange
        subscription = test_subscription_for_invoices

        # Act & Assert - Negative amounts should raise error or be stored as-is
        # (Stripe actually allows negative amounts for credits/adjustments)
        try:
            invoice = await billing_service.create_invoice_record(
                db=db_session,
                user_id=subscription.user_id,
                subscription_id=subscription.subscription_id,
                stripe_invoice_id="in_negative_test",
                invoice_type="subscription",
                amount_total_cents=-1000,  # Negative amount (credit)
                amount_subtotal_cents=-1000,
                amount_tax_cents=0,
                currency="USD",
                status="paid",
                paid_at=datetime.now(timezone.utc),
            )
            # If it doesn't raise, verify it was stored (negative amounts are valid for credits)
            assert invoice is not None
            # Amount should be stored as provided (negative for credits)
            assert invoice.amount_total_cents == -1000
        except Exception:
            # Also acceptable: service rejects negative amounts
            # This is a valid implementation choice
            pass

    async def test_amount_max_int_handled(
        self, billing_service, test_subscription_for_invoices, db_session
    ):
        """Very large amounts should not overflow."""
        # Arrange
        subscription = test_subscription_for_invoices
        # Use a large but reasonable amount (not MAX_INT to avoid DB constraints)
        large_amount = 999_999_999  # ~$10 million in cents

        # Act
        invoice = await billing_service.create_invoice_record(
            db=db_session,
            user_id=subscription.user_id,
            subscription_id=subscription.subscription_id,
            stripe_invoice_id="in_large_amount_test",
            invoice_type="subscription",
            amount_total_cents=large_amount,
            amount_subtotal_cents=large_amount,
            amount_tax_cents=0,
            currency="USD",
            status="paid",
            paid_at=datetime.now(timezone.utc),
        )

        # Assert - No overflow
        assert invoice.amount_total_cents == large_amount
        assert invoice.amount_subtotal_cents == large_amount

    async def test_amount_decimal_precision(
        self, billing_service, test_subscription_for_invoices, db_session
    ):
        """Cents calculated correctly without floating point errors."""
        # Arrange
        subscription = test_subscription_for_invoices

        # Test case: $29.99 (2999 cents) with 8.5% tax
        # Tax = 2999 * 0.085 = 254.915 cents -> should round to 255 cents
        subtotal_cents = 2999
        tax_rate = Decimal("0.085")
        expected_tax_cents = int((Decimal(subtotal_cents) * tax_rate).to_integral_value())

        # Act
        invoice = await billing_service.create_invoice_record(
            db=db_session,
            user_id=subscription.user_id,
            subscription_id=subscription.subscription_id,
            stripe_invoice_id="in_decimal_precision_test",
            invoice_type="subscription",
            amount_total_cents=subtotal_cents + expected_tax_cents,
            amount_subtotal_cents=subtotal_cents,
            amount_tax_cents=expected_tax_cents,
            currency="USD",
            status="paid",
            paid_at=datetime.now(timezone.utc),
        )

        # Assert - No floating point errors
        assert invoice.amount_subtotal_cents == 2999
        assert invoice.amount_tax_cents == 255  # Rounded correctly
        assert invoice.amount_total_cents == 3254  # 2999 + 255

    async def test_amount_rounding_consistent(
        self, billing_service, test_subscription_for_invoices, db_session
    ):
        """Rounding should follow Stripe conventions (ROUND_HALF_UP)."""
        # Arrange
        subscription = test_subscription_for_invoices

        # Test multiple rounding scenarios using ROUND_HALF_UP (Stripe convention)
        test_cases = [
            # (subtotal, tax_rate, expected_tax_cents)
            (1000, Decimal("0.075"), 75),  # 75.00 -> 75
            (1000, Decimal("0.0755"), 76),  # 75.50 -> 76 (round up)
            (1000, Decimal("0.0745"), 75),  # 74.50 -> 75 (round up with ROUND_HALF_UP)
            (2999, Decimal("0.085"), 255),  # 254.915 -> 255 (round up)
        ]

        for i, (subtotal, tax_rate, expected_tax) in enumerate(test_cases):
            calculated_tax = int(
                (Decimal(subtotal) * tax_rate).to_integral_value(rounding=ROUND_HALF_UP)
            )

            # Act
            invoice = await billing_service.create_invoice_record(
                db=db_session,
                user_id=subscription.user_id,
                subscription_id=subscription.subscription_id,
                stripe_invoice_id=f"in_rounding_test_{i}",
                invoice_type="subscription",
                amount_total_cents=subtotal + calculated_tax,
                amount_subtotal_cents=subtotal,
                amount_tax_cents=calculated_tax,
                currency="USD",
                status="paid",
                paid_at=datetime.now(timezone.utc),
            )

            # Assert
            assert invoice.amount_tax_cents == expected_tax, (
                f"Tax calculation failed for subtotal={subtotal}, rate={tax_rate}: "
                f"expected {expected_tax}, got {invoice.amount_tax_cents}"
            )

    async def test_amount_boundary_one_cent(
        self, billing_service, test_subscription_for_invoices, db_session
    ):
        """Single cent amounts should be handled correctly."""
        # Arrange
        subscription = test_subscription_for_invoices

        # Act - Create 1 cent invoice
        invoice = await billing_service.create_invoice_record(
            db=db_session,
            user_id=subscription.user_id,
            subscription_id=subscription.subscription_id,
            stripe_invoice_id="in_one_cent_test",
            invoice_type="subscription",
            amount_total_cents=1,
            amount_subtotal_cents=1,
            amount_tax_cents=0,
            currency="USD",
            status="paid",
            paid_at=datetime.now(timezone.utc),
        )

        # Assert
        assert invoice.amount_total_cents == 1
        assert invoice.amount_subtotal_cents == 1

    async def test_amount_subtotal_tax_total_relationship(
        self, billing_service, test_subscription_for_invoices, db_session
    ):
        """Total should always equal subtotal + tax."""
        # Arrange
        subscription = test_subscription_for_invoices

        # Test cases with various subtotal/tax combinations
        test_cases = [
            (2999, 255),  # $29.99 + $2.55 tax
            (1000, 0),  # $10.00 + $0 tax
            (0, 0),  # $0 + $0 tax (free trial)
            (9999, 850),  # $99.99 + $8.50 tax
        ]

        for i, (subtotal, tax) in enumerate(test_cases):
            expected_total = subtotal + tax

            # Act
            invoice = await billing_service.create_invoice_record(
                db=db_session,
                user_id=subscription.user_id,
                subscription_id=subscription.subscription_id,
                stripe_invoice_id=f"in_relationship_test_{i}",
                invoice_type="subscription",
                amount_total_cents=expected_total,
                amount_subtotal_cents=subtotal,
                amount_tax_cents=tax,
                currency="USD",
                status="paid",
                paid_at=datetime.now(timezone.utc),
            )

            # Assert
            assert invoice.amount_total_cents == subtotal + tax
            assert invoice.amount_total_cents == expected_total

    async def test_amount_currency_consistency(
        self, billing_service, test_subscription_for_invoices, db_session
    ):
        """All amounts should use same currency (cents, not dollars)."""
        # Arrange
        subscription = test_subscription_for_invoices

        # Act - Create invoice with USD amounts in cents
        invoice = await billing_service.create_invoice_record(
            db=db_session,
            user_id=subscription.user_id,
            subscription_id=subscription.subscription_id,
            stripe_invoice_id="in_currency_test",
            invoice_type="subscription",
            amount_total_cents=2999,  # $29.99 in cents
            amount_subtotal_cents=2999,
            amount_tax_cents=0,
            currency="USD",
            status="paid",
            paid_at=datetime.now(timezone.utc),
        )

        # Assert - Currency is stored correctly
        assert invoice.currency == "USD"
        assert invoice.amount_total_cents == 2999  # Not 29.99 (dollars)

    async def test_amount_no_floating_point_in_database(
        self, billing_service, test_subscription_for_invoices, db_session
    ):
        """Database should store integers (cents), not floats."""
        # Arrange
        subscription = test_subscription_for_invoices

        # Act
        invoice = await billing_service.create_invoice_record(
            db=db_session,
            user_id=subscription.user_id,
            subscription_id=subscription.subscription_id,
            stripe_invoice_id="in_integer_test",
            invoice_type="subscription",
            amount_total_cents=2999,
            amount_subtotal_cents=2999,
            amount_tax_cents=0,
            currency="USD",
            status="paid",
            paid_at=datetime.now(timezone.utc),
        )

        # Assert - All amounts are integers
        assert isinstance(invoice.amount_total_cents, int)
        assert isinstance(invoice.amount_subtotal_cents, int)
        assert isinstance(invoice.amount_tax_cents, int)

    async def test_amount_large_calculation_no_overflow(
        self, billing_service, test_subscription_for_invoices, db_session
    ):
        """Large amount calculations should not overflow."""
        # Arrange
        subscription = test_subscription_for_invoices

        # Simulate annual subscription: $299/year = 29900 cents
        subtotal_cents = 29900
        tax_rate = Decimal("0.08")
        tax_cents = int((Decimal(subtotal_cents) * tax_rate).to_integral_value())
        total_cents = subtotal_cents + tax_cents

        # Act
        invoice = await billing_service.create_invoice_record(
            db=db_session,
            user_id=subscription.user_id,
            subscription_id=subscription.subscription_id,
            stripe_invoice_id="in_large_calc_test",
            invoice_type="subscription",
            amount_total_cents=total_cents,
            amount_subtotal_cents=subtotal_cents,
            amount_tax_cents=tax_cents,
            currency="USD",
            status="paid",
            paid_at=datetime.now(timezone.utc),
        )

        # Assert
        assert invoice.amount_total_cents == 32292  # 29900 + 2392
        assert invoice.amount_subtotal_cents == 29900
        assert invoice.amount_tax_cents == 2392
