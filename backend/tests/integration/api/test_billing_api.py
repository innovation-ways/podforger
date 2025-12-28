"""
Integration tests for Billing API endpoints.

Tests all billing-related endpoints with authentication and database operations.
"""

import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock
from httpx import AsyncClient
import stripe

from app.models.billing import (
    Invoice,
    PaymentMethod,
    Subscription,
    SubscriptionPlan,
)

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest.fixture
async def subscription_plans(db_session):
    """Create subscription plans for testing.

    Uses unique names (free_test, pro_test, pro_annual_test) to avoid
    conflicts with seeded plans from tier_config_seed.
    """
    free = SubscriptionPlan(
        name="free_test",
        display_name="Free Tier Test",
        price_cents=0,
        monthly_minutes=60,
        is_active=True,
        billing_interval="month",
    )
    pro = SubscriptionPlan(
        name="pro_test",
        display_name="Pro Tier Test",
        price_cents=2999,
        monthly_minutes=300,
        stripe_price_id="price_pro_test",
        is_active=True,
        billing_interval="month",
        plan_group_id=1,
    )
    pro_annual = SubscriptionPlan(
        name="pro_annual_test",
        display_name="Pro Annual Test",
        price_cents=29990,
        monthly_minutes=300,
        stripe_price_id="price_pro_annual_test",
        is_active=True,
        billing_interval="year",
        plan_group_id=1,
    )

    db_session.add_all([free, pro, pro_annual])
    await db_session.commit()

    for plan in [free, pro, pro_annual]:
        await db_session.refresh(plan)

    return {"free": free, "pro": pro, "pro_annual": pro_annual}


@pytest.fixture
async def user_subscription(db_session, test_user, subscription_plans):
    """Create a subscription for the test user."""
    now = datetime.now(timezone.utc)
    subscription = Subscription(
        user_id=test_user.user_id,
        plan_id=subscription_plans["pro"].plan_id,
        stripe_subscription_id="sub_test_123",
        stripe_customer_id="cus_test_123",
        status="active",
        tier="pro",
        current_period_start=now,
        current_period_end=now + timedelta(days=30),
    )
    db_session.add(subscription)
    await db_session.commit()
    await db_session.refresh(subscription)
    return subscription


class TestListPlansEndpoint:
    """Tests for GET /api/v1/billing/plans endpoint."""

    async def test_list_plans_success(
        self, async_client: AsyncClient, db_session, subscription_plans
    ):
        """Test listing subscription plans."""
        response = await async_client.get("/api/v1/billing/plans")

        assert response.status_code == 200
        data = response.json()
        assert "plans" in data
        assert len(data["plans"]) >= 2

    async def test_list_plans_no_auth_required(
        self, async_client: AsyncClient, db_session, subscription_plans
    ):
        """Test that plans endpoint is public."""
        response = await async_client.get("/api/v1/billing/plans")

        assert response.status_code == 200

    async def test_list_plans_contains_required_fields(
        self, async_client: AsyncClient, db_session, subscription_plans
    ):
        """Test that plans contain all required fields."""
        response = await async_client.get("/api/v1/billing/plans")

        assert response.status_code == 200
        data = response.json()

        for plan in data["plans"]:
            assert "plan_id" in plan or "name" in plan
            assert "display_name" in plan
            assert "price_cents" in plan
            assert "monthly_minutes" in plan
            # billing_interval may or may not be present depending on plan schema


class TestGetCurrentSubscriptionEndpoint:
    """Tests for GET /api/v1/billing/subscriptions/current endpoint."""

    async def test_get_current_subscription_success(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test getting current subscription."""
        response = await async_client.get(
            "/api/v1/billing/subscriptions/current",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["subscription_id"] == user_subscription.subscription_id
        assert data["tier"] == "pro"
        assert data["status"] == "active"

    async def test_get_current_subscription_requires_auth(
        self, async_client: AsyncClient, db_session
    ):
        """Test that endpoint requires authentication."""
        response = await async_client.get("/api/v1/billing/subscriptions/current")

        assert response.status_code == 401

    async def test_get_current_subscription_not_found(
        self, async_client: AsyncClient, db_session, auth_headers
    ):
        """Test when user has no subscription."""
        response = await async_client.get(
            "/api/v1/billing/subscriptions/current",
            headers=auth_headers,
        )

        assert response.status_code == 404


class TestCreateSubscriptionEndpoint:
    """Tests for POST /api/v1/billing/subscriptions/create endpoint."""

    @patch("app.services.stripe_service.StripeService.get_or_create_customer")
    @patch("app.services.stripe_service.StripeService.create_subscription")
    async def test_create_subscription_success(
        self,
        mock_create_sub,
        mock_get_customer,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        subscription_plans,
    ):
        """Test creating a new subscription."""
        mock_get_customer.return_value = MagicMock(id="cus_new_123")
        mock_create_sub.return_value = MagicMock(
            id="sub_new_123",
            status="active",
            current_period_start=1609459200,
            current_period_end=1612137600,
        )

        response = await async_client.post(
            "/api/v1/billing/subscriptions/create",
            json={
                "plan_id": subscription_plans["pro"].plan_id,
                "payment_method_id": "pm_test_123",
            },
            headers=auth_headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "active"
        assert data["stripe_subscription_id"] == "sub_new_123"

    async def test_create_subscription_requires_auth(
        self, async_client: AsyncClient, db_session
    ):
        """Test that endpoint requires authentication."""
        response = await async_client.post(
            "/api/v1/billing/subscriptions/create",
            json={"plan_id": 1, "payment_method_id": "pm_test"},
        )

        assert response.status_code == 401

    async def test_create_subscription_invalid_plan(
        self, async_client: AsyncClient, db_session, auth_headers
    ):
        """Test creating subscription with invalid plan."""
        response = await async_client.post(
            "/api/v1/billing/subscriptions/create",
            json={"plan_id": 99999, "payment_method_id": "pm_test"},
            headers=auth_headers,
        )

        assert response.status_code == 400


class TestCancelSubscriptionEndpoint:
    """Tests for POST /api/v1/billing/subscriptions/cancel endpoint."""

    @patch("app.services.stripe_service.StripeService.cancel_subscription")
    async def test_cancel_subscription_success(
        self,
        mock_cancel,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test canceling a subscription."""
        mock_cancel.return_value = MagicMock(
            id=user_subscription.stripe_subscription_id,
            cancel_at_period_end=True,
        )

        response = await async_client.post(
            "/api/v1/billing/subscriptions/cancel",
            json={},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["cancel_at_period_end"] is True

    async def test_cancel_subscription_no_active_subscription(
        self, async_client: AsyncClient, db_session, auth_headers
    ):
        """Test canceling when no active subscription."""
        response = await async_client.post(
            "/api/v1/billing/subscriptions/cancel",
            json={},
            headers=auth_headers,
        )

        assert response.status_code == 400


class TestReactivateSubscriptionEndpoint:
    """Tests for POST /api/v1/billing/subscriptions/reactivate endpoint."""

    @patch("app.services.stripe_service.StripeService.reactivate_subscription")
    async def test_reactivate_subscription_success(
        self,
        mock_reactivate,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test reactivating a canceled subscription."""
        # First mark as canceled
        user_subscription.cancel_at_period_end = True
        user_subscription.canceled_at = datetime.utcnow()
        await db_session.commit()

        mock_reactivate.return_value = MagicMock(
            id=user_subscription.stripe_subscription_id,
            cancel_at_period_end=False,
        )

        response = await async_client.post(
            "/api/v1/billing/subscriptions/reactivate",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["cancel_at_period_end"] is False

    async def test_reactivate_subscription_not_canceled(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test reactivating when subscription not canceled."""
        response = await async_client.post(
            "/api/v1/billing/subscriptions/reactivate",
            headers=auth_headers,
        )

        assert response.status_code == 400


class TestSwitchBillingIntervalEndpoint:
    """Tests for POST /api/v1/billing/subscriptions/switch-interval endpoint."""

    @patch("app.services.subscription_service.SubscriptionService.switch_billing_interval")
    async def test_switch_to_annual_success(
        self,
        mock_switch,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test switching from monthly to annual."""
        mock_switch.return_value = {
            "success": True,
            "message": "Switched to annual billing",
            "effective_date": datetime.now(timezone.utc),
            "prorated_amount_cents": -1000,
            "new_price_cents": 29990,
            "new_interval": "year",
        }

        response = await async_client.post(
            "/api/v1/billing/subscriptions/switch-interval",
            json={"target_interval": "year"},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["new_interval"] == "year"

    async def test_switch_interval_invalid_target(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test switching to invalid interval."""
        response = await async_client.post(
            "/api/v1/billing/subscriptions/switch-interval",
            json={"target_interval": "weekly"},
            headers=auth_headers,
        )

        assert response.status_code == 422

    @patch("app.services.subscription_service.SubscriptionService.switch_billing_interval")
    async def test_switch_to_monthly_success(
        self,
        mock_switch,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test switching from annual to monthly (scheduled)."""
        mock_switch.return_value = {
            "success": True,
            "message": "Switch to monthly scheduled for period end",
            "effective_date": datetime.now(timezone.utc) + timedelta(days=200),
            "prorated_amount_cents": 0,
            "new_price_cents": 999,
            "new_interval": "month",
        }

        response = await async_client.post(
            "/api/v1/billing/subscriptions/switch-interval",
            json={"target_interval": "month"},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["new_interval"] == "month"

    async def test_switch_interval_unauthenticated(
        self,
        async_client: AsyncClient,
    ):
        """Test switching interval without authentication returns 401."""
        response = await async_client.post(
            "/api/v1/billing/subscriptions/switch-interval",
            json={"target_interval": "year"},
        )

        assert response.status_code == 401

    @patch("app.services.subscription_service.SubscriptionService.switch_billing_interval")
    async def test_switch_interval_service_error(
        self,
        mock_switch,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test switching interval when service raises ValueError."""
        mock_switch.side_effect = ValueError("Free tier cannot switch billing intervals")

        response = await async_client.post(
            "/api/v1/billing/subscriptions/switch-interval",
            json={"target_interval": "year"},
            headers=auth_headers,
        )

        assert response.status_code == 400
        data = response.json()
        assert "detail" in data

    @patch("app.services.subscription_service.SubscriptionService.switch_billing_interval")
    async def test_switch_interval_already_on_target(
        self,
        mock_switch,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test switching when already on target interval."""
        mock_switch.side_effect = ValueError("Already on monthly billing")

        response = await async_client.post(
            "/api/v1/billing/subscriptions/switch-interval",
            json={"target_interval": "month"},
            headers=auth_headers,
        )

        assert response.status_code == 400


class TestPaymentMethodsEndpoints:
    """Tests for payment method management endpoints."""

    async def test_list_payment_methods_empty(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test listing payment methods when none exist."""
        response = await async_client.get(
            "/api/v1/billing/payment-methods",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["payment_methods"] == []

    async def test_list_payment_methods_with_data(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        test_user,
        user_subscription,
    ):
        """Test listing payment methods."""
        # Create payment method
        pm = PaymentMethod(
            user_id=test_user.user_id,
            subscription_id=user_subscription.subscription_id,
            stripe_payment_method_id="pm_test_list",
            payment_type="card",
            card_brand="visa",
            card_last4="4242",
            is_default=True,
        )
        db_session.add(pm)
        await db_session.commit()

        response = await async_client.get(
            "/api/v1/billing/payment-methods",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["payment_methods"]) == 1
        assert data["payment_methods"][0]["card_last4"] == "4242"

    @patch("app.services.stripe_service.StripeService.attach_payment_method")
    async def test_add_payment_method_success(
        self,
        mock_attach,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test adding a payment method."""
        mock_attach.return_value = MagicMock(
            id="pm_attached",
            type="card",
            card=MagicMock(brand="mastercard", last4="5555", exp_month=12, exp_year=2025),
        )

        response = await async_client.post(
            "/api/v1/billing/payment-methods",
            json={"stripe_payment_method_id": "pm_new_test"},
            headers=auth_headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["card_brand"] == "mastercard"
        assert data["card_last4"] == "5555"

    @patch("app.services.stripe_service.StripeService.detach_payment_method")
    async def test_remove_payment_method_success(
        self,
        mock_detach,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        test_user,
        user_subscription,
    ):
        """Test removing a payment method."""
        pm = PaymentMethod(
            user_id=test_user.user_id,
            subscription_id=user_subscription.subscription_id,
            stripe_payment_method_id="pm_remove_test",
            payment_type="card",
        )
        db_session.add(pm)
        await db_session.commit()
        await db_session.refresh(pm)

        mock_detach.return_value = MagicMock(id="pm_remove_test")

        response = await async_client.delete(
            f"/api/v1/billing/payment-methods/{pm.payment_method_id}",
            headers=auth_headers,
        )

        assert response.status_code == 204

    async def test_remove_payment_method_not_found(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test removing non-existent payment method."""
        response = await async_client.delete(
            "/api/v1/billing/payment-methods/99999",
            headers=auth_headers,
        )

        assert response.status_code == 404

    @patch("app.services.stripe_service.StripeService.set_default_payment_method")
    async def test_set_default_payment_method_success(
        self,
        mock_set_default,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        test_user,
        user_subscription,
    ):
        """Test setting default payment method."""
        pm = PaymentMethod(
            user_id=test_user.user_id,
            subscription_id=user_subscription.subscription_id,
            stripe_payment_method_id="pm_default_test",
            payment_type="card",
            is_default=False,
        )
        db_session.add(pm)
        await db_session.commit()
        await db_session.refresh(pm)

        mock_set_default.return_value = MagicMock(id="cus_test")

        response = await async_client.post(
            f"/api/v1/billing/payment-methods/{pm.payment_method_id}/default",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["is_default"] is True


class TestInvoicesEndpoints:
    """Tests for invoice-related endpoints."""

    async def test_list_invoices_empty(
        self, async_client: AsyncClient, db_session, auth_headers
    ):
        """Test listing invoices when none exist."""
        response = await async_client.get(
            "/api/v1/billing/invoices",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["invoices"] == []
        assert data["total"] == 0

    async def test_list_invoices_with_data(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        test_user,
        user_subscription,
    ):
        """Test listing invoices."""
        invoice = Invoice(
            user_id=test_user.user_id,
            subscription_id=user_subscription.subscription_id,
            stripe_invoice_id="inv_list_test",
            invoice_type="subscription",
            amount_total_cents=2999,
            amount_subtotal_cents=2999,
            status="paid",
        )
        db_session.add(invoice)
        await db_session.commit()

        response = await async_client.get(
            "/api/v1/billing/invoices",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["invoices"]) == 1
        assert data["total"] == 1

    async def test_list_invoices_pagination(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        test_user,
        user_subscription,
    ):
        """Test invoice pagination."""
        # Create multiple invoices
        for i in range(5):
            invoice = Invoice(
                user_id=test_user.user_id,
                subscription_id=user_subscription.subscription_id,
                stripe_invoice_id=f"inv_page_{i}",
                invoice_type="subscription",
                amount_total_cents=2999,
                amount_subtotal_cents=2999,
                status="paid",
            )
            db_session.add(invoice)
        await db_session.commit()

        response = await async_client.get(
            "/api/v1/billing/invoices",
            params={"limit": 2, "offset": 0},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["invoices"]) == 2
        assert data["total"] == 5

    async def test_list_invoices_filter_by_status(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        test_user,
        user_subscription,
    ):
        """Test filtering invoices by status."""
        # Create paid invoice
        paid = Invoice(
            user_id=test_user.user_id,
            subscription_id=user_subscription.subscription_id,
            stripe_invoice_id="inv_paid_filter",
            invoice_type="subscription",
            amount_total_cents=2999,
            amount_subtotal_cents=2999,
            status="paid",
        )
        # Create open invoice
        open_inv = Invoice(
            user_id=test_user.user_id,
            subscription_id=user_subscription.subscription_id,
            stripe_invoice_id="inv_open_filter",
            invoice_type="subscription",
            amount_total_cents=2999,
            amount_subtotal_cents=2999,
            status="open",
        )
        db_session.add_all([paid, open_inv])
        await db_session.commit()

        response = await async_client.get(
            "/api/v1/billing/invoices",
            params={"status": "paid"},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert all(inv["status"] == "paid" for inv in data["invoices"])

    async def test_get_invoice_by_id(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        test_user,
        user_subscription,
    ):
        """Test getting specific invoice."""
        invoice = Invoice(
            user_id=test_user.user_id,
            subscription_id=user_subscription.subscription_id,
            stripe_invoice_id="inv_get_test",
            invoice_type="subscription",
            amount_total_cents=2999,
            amount_subtotal_cents=2999,
            status="paid",
        )
        db_session.add(invoice)
        await db_session.commit()
        await db_session.refresh(invoice)

        response = await async_client.get(
            f"/api/v1/billing/invoices/{invoice.invoice_id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["invoice_id"] == invoice.invoice_id

    async def test_get_invoice_not_found(
        self, async_client: AsyncClient, db_session, auth_headers
    ):
        """Test getting non-existent invoice."""
        response = await async_client.get(
            "/api/v1/billing/invoices/99999",
            headers=auth_headers,
        )

        assert response.status_code == 404


class TestPortalSessionEndpoint:
    """Tests for POST /api/v1/billing/portal-session endpoint."""

    @patch("app.services.stripe_service.StripeService.create_portal_session")
    async def test_create_portal_session_success(
        self,
        mock_portal,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Test creating customer portal session."""
        mock_portal.return_value = MagicMock(
            url="https://billing.stripe.com/session/test"
        )

        response = await async_client.post(
            "/api/v1/billing/portal-session",
            json={"return_url": "https://example.com/billing"},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "url" in data
        assert "stripe.com" in data["url"]

    async def test_create_portal_session_no_subscription(
        self, async_client: AsyncClient, db_session, auth_headers
    ):
        """Test portal session when no subscription exists."""
        response = await async_client.post(
            "/api/v1/billing/portal-session",
            json={"return_url": "https://example.com/billing"},
            headers=auth_headers,
        )

        assert response.status_code == 400


class TestCancelSubscriptionEndpoint:
    """Tests for POST /api/v1/billing/subscriptions/cancel endpoint (F098)."""

    @patch("app.services.stripe_service.StripeService.cancel_subscription")
    async def test_cancel_subscription_success(
        self,
        mock_cancel,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Active subscription should be cancelled successfully."""
        # Arrange
        mock_cancel.return_value = MagicMock()

        # Act
        response = await async_client.post(
            "/api/v1/billing/subscriptions/cancel",
            json={},  # Empty body, no additional parameters
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["cancel_at_period_end"] is True
        assert "canceled_at" in data
        assert "access_until" in data

        # Verify Stripe was called
        mock_cancel.assert_called_once()

    @patch("app.services.stripe_service.StripeService.cancel_subscription")
    async def test_cancel_subscription_already_cancelled(
        self,
        mock_cancel,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Already cancelled subscription should return error."""
        # Arrange - Mark subscription as already cancelled
        user_subscription.cancel_at_period_end = True
        user_subscription.canceled_at = datetime.now(timezone.utc)
        await db_session.commit()

        # Act - Try to cancel again
        response = await async_client.post(
            "/api/v1/billing/subscriptions/cancel",
            json={},
            headers=auth_headers,
        )

        # Assert - Should still work (idempotent), but might return current state
        assert response.status_code in [200, 400]  # Either OK or already cancelled

    async def test_cancel_subscription_not_found(
        self, async_client: AsyncClient, db_session, auth_headers, test_user
    ):
        """User without subscription should get 400 error."""
        # Note: test_user fixture exists but no subscription created

        # Act
        response = await async_client.post(
            "/api/v1/billing/subscriptions/cancel",
            json={},
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        assert "no active" in data["detail"].lower() or "not found" in data["detail"].lower()

    async def test_cancel_subscription_unauthorized(
        self, async_client: AsyncClient, db_session
    ):
        """Unauthenticated request should return 401."""
        # Act - No auth headers
        response = await async_client.post(
            "/api/v1/billing/subscriptions/cancel",
            json={},
        )

        # Assert
        assert response.status_code == 401

    @patch("app.services.stripe_service.StripeService.cancel_subscription")
    async def test_cancel_subscription_stripe_error_handled(
        self,
        mock_cancel,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Stripe API failure should be handled gracefully."""
        import stripe

        # Arrange
        mock_cancel.side_effect = stripe.error.StripeError("API Error")

        # Act
        response = await async_client.post(
            "/api/v1/billing/subscriptions/cancel",
            json={},
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 502  # Bad Gateway for Stripe errors
        data = response.json()
        assert "detail" in data

    @patch("app.services.stripe_service.StripeService.cancel_subscription")
    async def test_cancel_subscription_updates_database(
        self,
        mock_cancel,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Cancellation should persist to database."""
        # Arrange
        mock_cancel.return_value = MagicMock()
        original_status = user_subscription.status

        # Act
        response = await async_client.post(
            "/api/v1/billing/subscriptions/cancel",
            json={},
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 200

        # Refresh from database
        await db_session.refresh(user_subscription)
        assert user_subscription.cancel_at_period_end is True
        assert user_subscription.canceled_at is not None
        # Status should remain active until period end
        assert user_subscription.status == "active"

    async def test_cancel_subscription_free_tier(
        self,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        test_user,
        subscription_plans,
    ):
        """Free tier subscription should return error."""
        # Arrange - Create free subscription
        free_subscription = Subscription(
            user_id=test_user.user_id,
            plan_id=subscription_plans["free"].plan_id,
            stripe_subscription_id=None,
            stripe_customer_id="cus_free_test",
            status="active",
            tier="free",
            current_period_start=datetime.now(timezone.utc),
            current_period_end=datetime.now(timezone.utc) + timedelta(days=365),
        )
        db_session.add(free_subscription)
        await db_session.commit()

        # Act
        response = await async_client.post(
            "/api/v1/billing/subscriptions/cancel",
            json={},
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 400
        data = response.json()
        assert "no active pro subscription" in data["detail"].lower()

    @patch("app.services.stripe_service.StripeService.cancel_subscription")
    async def test_cancel_subscription_access_until_correct(
        self,
        mock_cancel,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """access_until should be current_period_end."""
        # Arrange
        mock_cancel.return_value = MagicMock()

        # Act
        response = await async_client.post(
            "/api/v1/billing/subscriptions/cancel",
            json={},
            headers=auth_headers,
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert "access_until" in data

        # Verify access_until matches period_end
        from datetime import datetime
        access_until = datetime.fromisoformat(data["access_until"].replace("Z", "+00:00"))
        period_end = user_subscription.current_period_end

        # Should be the same (allowing for timezone/formatting differences)
        assert abs((access_until - period_end).total_seconds()) < 2

    @patch("app.services.stripe_service.StripeService.cancel_subscription")
    async def test_cancel_subscription_idempotency(
        self,
        mock_cancel,
        async_client: AsyncClient,
        db_session,
        auth_headers,
        user_subscription,
    ):
        """Multiple cancellation requests should be idempotent."""
        # Arrange
        mock_cancel.return_value = MagicMock()

        # Act - Cancel twice
        response1 = await async_client.post(
            "/api/v1/billing/subscriptions/cancel",
            json={},
            headers=auth_headers,
        )

        response2 = await async_client.post(
            "/api/v1/billing/subscriptions/cancel",
            json={},
            headers=auth_headers,
        )

        # Assert - Both should succeed (or second returns current state)
        assert response1.status_code == 200
        assert response2.status_code in [200, 400]  # Either OK or "already cancelled"
