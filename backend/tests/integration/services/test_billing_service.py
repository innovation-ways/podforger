"""
Integration tests for BillingService.

Tests invoice management, payment method operations, and refund calculations
using real database operations.
"""

import pytest
from datetime import datetime, timedelta, timezone

from app.models.billing import Invoice, PaymentMethod, Subscription, SubscriptionPlan, UsageRecord
from app.models.user import User
from app.services.billing_service import BillingService

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestBillingServiceInvoices:
    """Tests for invoice management in BillingService."""

    async def test_create_invoice_record(self, db_session, test_user):
        """Test creating an invoice record."""
        service = BillingService()

        invoice = await service.create_invoice_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_invoice_id="inv_test_12345",
            invoice_type="a_la_carte",
            amount_total_cents=1500,
            amount_subtotal_cents=1500,
            amount_tax_cents=0,
            currency="USD",
            status="paid",
            paid_at=datetime.now(timezone.utc),
        )

        assert invoice is not None
        assert invoice.invoice_id is not None
        assert invoice.user_id == test_user.user_id
        assert invoice.stripe_invoice_id == "inv_test_12345"
        assert invoice.invoice_type == "a_la_carte"
        assert invoice.amount_total_cents == 1500
        assert invoice.status == "paid"

    async def test_create_subscription_invoice(self, db_session, test_user):
        """Test creating a subscription invoice with billing period."""
        service = BillingService()
        now = datetime.now(timezone.utc)
        period_start = now
        period_end = now + timedelta(days=30)

        invoice = await service.create_invoice_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_invoice_id="inv_sub_12345",
            invoice_type="subscription",
            amount_total_cents=2999,
            amount_subtotal_cents=2999,
            amount_tax_cents=0,
            currency="USD",
            status="paid",
            period_start=period_start,
            period_end=period_end,
            paid_at=now,
        )

        assert invoice.invoice_type == "subscription"
        assert invoice.period_start == period_start
        assert invoice.period_end == period_end

    async def test_get_invoice_by_id(self, db_session, test_user):
        """Test retrieving an invoice by ID."""
        service = BillingService()

        # Create invoice first
        created = await service.create_invoice_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_invoice_id="inv_get_test",
            invoice_type="a_la_carte",
            amount_total_cents=1000,
            amount_subtotal_cents=1000,
            status="paid",
        )

        # Retrieve it
        retrieved = await service.get_invoice_by_id(db_session, created.invoice_id)

        assert retrieved is not None
        assert retrieved.invoice_id == created.invoice_id
        assert retrieved.stripe_invoice_id == "inv_get_test"

    async def test_get_invoice_by_id_not_found(self, db_session):
        """Test retrieving non-existent invoice returns None."""
        service = BillingService()

        result = await service.get_invoice_by_id(db_session, 99999)

        assert result is None

    async def test_get_invoice_by_stripe_id(self, db_session, test_user):
        """Test retrieving invoice by Stripe ID."""
        service = BillingService()

        await service.create_invoice_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_invoice_id="inv_stripe_lookup",
            invoice_type="a_la_carte",
            amount_total_cents=2500,
            amount_subtotal_cents=2500,
            status="paid",
        )

        retrieved = await service.get_invoice_by_stripe_id(db_session, "inv_stripe_lookup")

        assert retrieved is not None
        assert retrieved.stripe_invoice_id == "inv_stripe_lookup"

    async def test_list_user_invoices(self, db_session, test_user):
        """Test listing user's invoices with pagination."""
        service = BillingService()

        # Create multiple invoices
        for i in range(5):
            await service.create_invoice_record(
                db=db_session,
                user_id=test_user.user_id,
                subscription_id=None,
                stripe_invoice_id=f"inv_list_{i}",
                invoice_type="a_la_carte",
                amount_total_cents=1000 + (i * 100),
                amount_subtotal_cents=1000 + (i * 100),
                status="paid",
            )

        invoices, total = await service.list_user_invoices(
            db=db_session,
            user_id=test_user.user_id,
            limit=3,
            offset=0,
        )

        assert len(invoices) == 3
        assert total == 5

    async def test_list_user_invoices_filter_by_status(self, db_session, test_user):
        """Test listing invoices filtered by status."""
        service = BillingService()

        # Create invoices with different statuses
        await service.create_invoice_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_invoice_id="inv_paid_1",
            invoice_type="a_la_carte",
            amount_total_cents=1000,
            amount_subtotal_cents=1000,
            status="paid",
        )
        await service.create_invoice_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_invoice_id="inv_open_1",
            invoice_type="a_la_carte",
            amount_total_cents=1000,
            amount_subtotal_cents=1000,
            status="open",
        )

        paid_invoices, paid_total = await service.list_user_invoices(
            db=db_session,
            user_id=test_user.user_id,
            status="paid",
        )

        assert paid_total == 1
        assert all(inv.status == "paid" for inv in paid_invoices)


class TestBillingServiceMinutePurchases:
    """Tests for minute purchase operations."""

    async def test_purchase_minutes(self, db_session, test_user):
        """Test purchasing minutes creates usage record and invoice."""
        service = BillingService()

        usage_record, invoice = await service.purchase_minutes(
            db=db_session,
            user_id=test_user.user_id,
            minutes=100,
            amount_cents=5000,
            stripe_invoice_id="inv_purchase_123",
        )

        # Verify usage record
        assert usage_record is not None
        assert usage_record.user_id == test_user.user_id
        assert usage_record.minutes == 100
        assert usage_record.record_type == "purchase"
        assert usage_record.expires_at is not None

        # Verify expiration is approximately 1 year
        expected_expiry = datetime.utcnow() + timedelta(days=365)
        assert abs((usage_record.expires_at - expected_expiry).days) <= 1

        # Verify invoice
        assert invoice is not None
        assert invoice.invoice_type == "a_la_carte"
        assert invoice.amount_total_cents == 5000
        assert invoice.status == "paid"

    async def test_purchase_minutes_creates_proper_description(self, db_session, test_user):
        """Test that purchase creates proper description."""
        service = BillingService()

        usage_record, _ = await service.purchase_minutes(
            db=db_session,
            user_id=test_user.user_id,
            minutes=50,
            amount_cents=2500,
            stripe_invoice_id="inv_desc_test",
        )

        assert "50 minutes" in usage_record.description


class TestBillingServicePaymentMethods:
    """Tests for payment method management."""

    async def test_create_payment_method_record(self, db_session, test_user):
        """Test creating a payment method record."""
        service = BillingService()

        payment_method = await service.create_payment_method_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_payment_method_id="pm_test_12345",
            payment_type="card",
            card_brand="Visa",
            card_last4="4242",
            card_exp_month=12,
            card_exp_year=2025,
            is_default=True,
        )

        assert payment_method is not None
        assert payment_method.payment_method_id is not None
        assert payment_method.stripe_payment_method_id == "pm_test_12345"
        assert payment_method.card_brand == "Visa"
        assert payment_method.card_last4 == "4242"
        assert payment_method.is_default is True

    async def test_get_payment_method_by_id(self, db_session, test_user):
        """Test retrieving payment method by ID."""
        service = BillingService()

        created = await service.create_payment_method_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_payment_method_id="pm_get_test",
            payment_type="card",
        )

        retrieved = await service.get_payment_method_by_id(db_session, created.payment_method_id)

        assert retrieved is not None
        assert retrieved.payment_method_id == created.payment_method_id

    async def test_get_payment_method_by_stripe_id(self, db_session, test_user):
        """Test retrieving payment method by Stripe ID."""
        service = BillingService()

        await service.create_payment_method_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_payment_method_id="pm_stripe_lookup",
            payment_type="card",
        )

        retrieved = await service.get_payment_method_by_stripe_id(
            db_session, "pm_stripe_lookup"
        )

        assert retrieved is not None
        assert retrieved.stripe_payment_method_id == "pm_stripe_lookup"

    async def test_list_user_payment_methods(self, db_session, test_user):
        """Test listing user's payment methods."""
        service = BillingService()

        # Create multiple payment methods
        await service.create_payment_method_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_payment_method_id="pm_list_1",
            payment_type="card",
            card_brand="Visa",
            is_default=False,
        )
        await service.create_payment_method_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_payment_method_id="pm_list_2",
            payment_type="card",
            card_brand="Mastercard",
            is_default=True,
        )

        payment_methods = await service.list_user_payment_methods(
            db_session, test_user.user_id
        )

        assert len(payment_methods) == 2
        # Default should be first (ordered by is_default desc)
        assert payment_methods[0].is_default is True

    async def test_set_default_payment_method(self, db_session, test_user):
        """Test setting a payment method as default."""
        service = BillingService()

        # Create two payment methods
        pm1 = await service.create_payment_method_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_payment_method_id="pm_default_1",
            payment_type="card",
            is_default=True,
        )
        pm2 = await service.create_payment_method_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_payment_method_id="pm_default_2",
            payment_type="card",
            is_default=False,
        )

        # Set pm2 as default
        updated = await service.set_default_payment_method(
            db=db_session,
            user_id=test_user.user_id,
            payment_method_id=pm2.payment_method_id,
        )

        assert updated.is_default is True

        # Verify pm1 is no longer default
        await db_session.refresh(pm1)
        assert pm1.is_default is False

    async def test_set_default_payment_method_not_found(self, db_session, test_user):
        """Test setting non-existent payment method as default raises error."""
        service = BillingService()

        with pytest.raises(ValueError, match="Payment method not found"):
            await service.set_default_payment_method(
                db=db_session,
                user_id=test_user.user_id,
                payment_method_id=99999,
            )

    async def test_set_default_payment_method_wrong_user(self, db_session, test_user, other_user):
        """Test setting another user's payment method as default raises error."""
        service = BillingService()

        # Create payment method for other_user
        pm = await service.create_payment_method_record(
            db=db_session,
            user_id=other_user.user_id,
            subscription_id=None,
            stripe_payment_method_id="pm_other_user",
            payment_type="card",
        )

        with pytest.raises(ValueError, match="does not belong to user"):
            await service.set_default_payment_method(
                db=db_session,
                user_id=test_user.user_id,
                payment_method_id=pm.payment_method_id,
            )

    async def test_delete_payment_method(self, db_session, test_user):
        """Test deleting a payment method."""
        service = BillingService()

        pm = await service.create_payment_method_record(
            db=db_session,
            user_id=test_user.user_id,
            subscription_id=None,
            stripe_payment_method_id="pm_delete_test",
            payment_type="card",
        )
        pm_id = pm.payment_method_id

        await service.delete_payment_method(
            db=db_session,
            payment_method_id=pm_id,
            user_id=test_user.user_id,
        )

        # Verify deleted
        result = await service.get_payment_method_by_id(db_session, pm_id)
        assert result is None

    async def test_delete_payment_method_wrong_user(self, db_session, test_user, other_user):
        """Test deleting another user's payment method raises error."""
        service = BillingService()

        pm = await service.create_payment_method_record(
            db=db_session,
            user_id=other_user.user_id,
            subscription_id=None,
            stripe_payment_method_id="pm_delete_wrong",
            payment_type="card",
        )

        with pytest.raises(ValueError, match="does not belong to user"):
            await service.delete_payment_method(
                db=db_session,
                payment_method_id=pm.payment_method_id,
                user_id=test_user.user_id,
            )


class TestBillingServiceRefundCalculation:
    """Tests for refund amount calculation."""

    async def test_calculate_refund_amount_no_usage(self, db_session, test_user):
        """Test refund calculation when no minutes used."""
        service = BillingService()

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
        now = datetime.utcnow()
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=plan.plan_id,
            stripe_subscription_id="sub_refund_test",
            stripe_customer_id="cus_test_123",
            status="active",
            tier="pro",
            current_period_start=now - timedelta(days=15),
            current_period_end=now + timedelta(days=15),
        )
        db_session.add(subscription)
        await db_session.flush()
        await db_session.refresh(subscription)

        # Load plan relationship
        subscription.plan = plan

        refund = await service.calculate_refund_amount(
            db=db_session,
            user_id=test_user.user_id,
            subscription=subscription,
        )

        # No usage, full refund proportional to remaining minutes
        # 300 minutes * ($29.99 / 300 minutes) = ~$29.99
        assert refund == 2999

    async def test_calculate_refund_amount_partial_usage(self, db_session, test_user):
        """Test refund calculation with partial minute usage."""
        service = BillingService()

        # Create subscription plan
        plan = SubscriptionPlan(
            name="pro_partial",
            display_name="Pro Partial",
            price_cents=3000,  # $30.00 for easy math
            monthly_minutes=300,  # $0.10 per minute
            is_active=True,
            billing_interval="month",
        )
        db_session.add(plan)
        await db_session.flush()

        now = datetime.utcnow()
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=plan.plan_id,
            stripe_subscription_id="sub_partial_test",
            stripe_customer_id="cus_test_456",
            status="active",
            tier="pro",
            current_period_start=now - timedelta(days=15),
            current_period_end=now + timedelta(days=15),
        )
        db_session.add(subscription)
        await db_session.flush()

        # Add consumption (100 minutes used)
        consumption = UsageRecord(
            user_id=test_user.user_id,
            record_type="consumption",
            minutes=-100,  # Negative for consumption
            description="Episode generation",
            created_at=now - timedelta(days=5),
        )
        db_session.add(consumption)
        await db_session.flush()
        await db_session.refresh(subscription)

        subscription.plan = plan

        refund = await service.calculate_refund_amount(
            db=db_session,
            user_id=test_user.user_id,
            subscription=subscription,
        )

        # 200 minutes remaining * $0.10 = $20.00 = 2000 cents
        assert refund == 2000

    async def test_calculate_refund_amount_full_usage(self, db_session, test_user):
        """Test refund calculation when all minutes used."""
        service = BillingService()

        plan = SubscriptionPlan(
            name="pro_full_use",
            display_name="Pro Full",
            price_cents=3000,
            monthly_minutes=100,
            is_active=True,
            billing_interval="month",
        )
        db_session.add(plan)
        await db_session.flush()

        now = datetime.utcnow()
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=plan.plan_id,
            stripe_subscription_id="sub_full_test",
            stripe_customer_id="cus_test_789",
            status="active",
            tier="pro",
            current_period_start=now - timedelta(days=15),
            current_period_end=now + timedelta(days=15),
        )
        db_session.add(subscription)
        await db_session.flush()

        # Use all minutes
        consumption = UsageRecord(
            user_id=test_user.user_id,
            record_type="consumption",
            minutes=-100,
            description="Full usage",
            created_at=now - timedelta(days=5),
        )
        db_session.add(consumption)
        await db_session.flush()
        await db_session.refresh(subscription)

        subscription.plan = plan

        refund = await service.calculate_refund_amount(
            db=db_session,
            user_id=test_user.user_id,
            subscription=subscription,
        )

        # 0 minutes remaining = 0 refund
        assert refund == 0

    async def test_calculate_refund_amount_no_plan_raises_error(self, db_session, test_user):
        """Test refund calculation without plan raises ValueError."""
        service = BillingService()

        # Create minimal subscription without plan loaded
        subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=1,  # Non-existent plan
            stripe_subscription_id="sub_no_plan",
            stripe_customer_id="cus_test_no_plan",
            status="active",
            tier="pro",
            current_period_start=datetime.utcnow() - timedelta(days=15),
            current_period_end=datetime.utcnow() + timedelta(days=15),
        )
        # Don't add to session, just test the validation
        subscription.plan = None

        with pytest.raises(ValueError, match="plan not loaded"):
            await service.calculate_refund_amount(
                db=db_session,
                user_id=test_user.user_id,
                subscription=subscription,
            )
