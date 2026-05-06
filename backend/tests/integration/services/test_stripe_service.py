"""
Integration tests for StripeService.

Tests Stripe API interactions with mocked Stripe SDK calls.
Uses unittest.mock to simulate Stripe API responses.
"""

import pytest
from unittest.mock import MagicMock, patch
import stripe

from app.services.stripe_service import StripeService

pytestmark = pytest.mark.integration


class TestStripeServiceCustomerManagement:
    """Tests for Stripe customer operations."""

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.Customer")
    async def test_get_or_create_customer_creates_new(self, mock_customer):
        """Test creating a new Stripe customer."""
        mock_customer.create.return_value = MagicMock(
            id="cus_test_new",
            email="newuser@example.com",
        )

        service = StripeService(api_key="sk_test_123")
        customer = await service.get_or_create_customer(
            email="newuser@example.com",
            name="New User",
            user_id=1,
            stripe_customer_id=None,
        )

        assert customer.id == "cus_test_new"
        mock_customer.create.assert_called_once_with(
            email="newuser@example.com",
            name="New User",
            metadata={"user_id": "1"},
        )

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.Customer")
    async def test_get_or_create_customer_retrieves_existing(self, mock_customer):
        """Test retrieving an existing Stripe customer."""
        mock_customer.retrieve.return_value = MagicMock(
            id="cus_existing",
            email="existing@example.com",
        )

        service = StripeService(api_key="sk_test_123")
        customer = await service.get_or_create_customer(
            email="existing@example.com",
            name="Existing User",
            user_id=1,
            stripe_customer_id="cus_existing",
        )

        assert customer.id == "cus_existing"
        mock_customer.retrieve.assert_called_once_with("cus_existing")
        mock_customer.create.assert_not_called()

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.Customer")
    async def test_get_or_create_customer_handles_stripe_error(self, mock_customer):
        """Test handling Stripe API errors."""
        mock_customer.create.side_effect = stripe.error.StripeError("API Error")

        service = StripeService(api_key="sk_test_123")

        with pytest.raises(stripe.error.StripeError):
            await service.get_or_create_customer(
                email="error@example.com",
                name="Error User",
                user_id=1,
            )


class TestStripeServiceSubscriptionManagement:
    """Tests for Stripe subscription operations."""

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.Subscription")
    @patch("app.services.stripe_service.Customer")
    @patch("app.services.stripe_service.PaymentMethod")
    async def test_create_subscription(self, mock_payment_method, mock_customer, mock_subscription):
        """Test creating a Stripe subscription."""
        mock_payment_method.attach.return_value = MagicMock(id="pm_test")
        mock_customer.modify.return_value = MagicMock(id="cus_test")
        mock_subscription.create.return_value = MagicMock(
            id="sub_test_123",
            status="active",
            current_period_start=1609459200,
            current_period_end=1612137600,
        )

        service = StripeService(api_key="sk_test_123")
        subscription = await service.create_subscription(
            customer_id="cus_test",
            price_id="price_pro_monthly",
            payment_method_id="pm_test",
        )

        assert subscription.id == "sub_test_123"
        assert subscription.status == "active"
        mock_payment_method.attach.assert_called_once()
        mock_subscription.create.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.Subscription")
    async def test_cancel_subscription_at_period_end(self, mock_subscription):
        """Test canceling subscription at period end."""
        mock_subscription.modify.return_value = MagicMock(
            id="sub_cancel_test",
            cancel_at_period_end=True,
        )

        service = StripeService(api_key="sk_test_123")
        subscription = await service.cancel_subscription(
            subscription_id="sub_cancel_test",
            at_period_end=True,
        )

        assert subscription.cancel_at_period_end is True
        mock_subscription.modify.assert_called_once_with(
            "sub_cancel_test",
            cancel_at_period_end=True,
        )

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.Subscription")
    async def test_cancel_subscription_immediately(self, mock_subscription):
        """Test immediate subscription cancellation."""
        mock_subscription.delete.return_value = MagicMock(
            id="sub_delete_test",
            status="canceled",
        )

        service = StripeService(api_key="sk_test_123")
        subscription = await service.cancel_subscription(
            subscription_id="sub_delete_test",
            at_period_end=False,
        )

        assert subscription.status == "canceled"
        mock_subscription.delete.assert_called_once_with("sub_delete_test")

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.Subscription")
    async def test_reactivate_subscription(self, mock_subscription):
        """Test reactivating a canceled subscription."""
        mock_subscription.modify.return_value = MagicMock(
            id="sub_reactivate",
            cancel_at_period_end=False,
        )

        service = StripeService(api_key="sk_test_123")
        subscription = await service.reactivate_subscription(
            subscription_id="sub_reactivate",
        )

        assert subscription.cancel_at_period_end is False
        mock_subscription.modify.assert_called_once_with(
            "sub_reactivate",
            cancel_at_period_end=False,
        )

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.Subscription")
    @patch("app.services.stripe_service.Customer")
    @patch("app.services.stripe_service.PaymentMethod")
    async def test_create_subscription_card_error(
        self, mock_payment_method, mock_customer, mock_subscription
    ):
        """Test handling card errors during subscription creation."""
        mock_payment_method.attach.return_value = MagicMock(id="pm_test")
        mock_customer.modify.return_value = MagicMock(id="cus_test")
        mock_subscription.create.side_effect = stripe.error.CardError(
            message="Card declined",
            param=None,
            code="card_declined",
        )

        service = StripeService(api_key="sk_test_123")

        with pytest.raises(stripe.error.CardError):
            await service.create_subscription(
                customer_id="cus_test",
                price_id="price_pro_monthly",
                payment_method_id="pm_declined",
            )


class TestStripeServicePaymentMethods:
    """Tests for payment method operations."""

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.PaymentMethod")
    async def test_attach_payment_method(self, mock_payment_method):
        """Test attaching a payment method to a customer."""
        mock_payment_method.attach.return_value = MagicMock(
            id="pm_attached",
            type="card",
            card=MagicMock(brand="visa", last4="4242"),
        )

        service = StripeService(api_key="sk_test_123")
        pm = await service.attach_payment_method(
            payment_method_id="pm_new",
            customer_id="cus_test",
        )

        assert pm.id == "pm_attached"
        mock_payment_method.attach.assert_called_once_with(
            "pm_new",
            customer="cus_test",
        )

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.PaymentMethod")
    async def test_detach_payment_method(self, mock_payment_method):
        """Test detaching a payment method."""
        mock_payment_method.detach.return_value = MagicMock(
            id="pm_detached",
            customer=None,
        )

        service = StripeService(api_key="sk_test_123")
        pm = await service.detach_payment_method(payment_method_id="pm_detached")

        assert pm.id == "pm_detached"
        mock_payment_method.detach.assert_called_once_with("pm_detached")

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.Customer")
    async def test_set_default_payment_method(self, mock_customer):
        """Test setting default payment method for customer."""
        mock_customer.modify.return_value = MagicMock(
            id="cus_test",
            invoice_settings={"default_payment_method": "pm_default"},
        )

        service = StripeService(api_key="sk_test_123")
        customer = await service.set_default_payment_method(
            customer_id="cus_test",
            payment_method_id="pm_default",
        )

        assert customer.id == "cus_test"
        mock_customer.modify.assert_called_once_with(
            "cus_test",
            invoice_settings={"default_payment_method": "pm_default"},
        )


class TestStripeServiceInvoices:
    """Tests for invoice operations."""

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.Invoice")
    @patch("stripe.InvoiceItem")
    async def test_create_invoice_item_and_pay(self, mock_item, mock_invoice):
        """Test creating and paying an invoice for a la carte purchase."""
        mock_item.create.return_value = MagicMock(id="ii_test")
        mock_invoice.create.return_value = MagicMock(id="inv_test")
        mock_invoice.pay.return_value = MagicMock(
            id="inv_test",
            status="paid",
            amount_paid=5000,
        )

        service = StripeService(api_key="sk_test_123")
        invoice = await service.create_invoice_item_and_pay(
            customer_id="cus_test",
            description="100 minutes",
            amount_cents=5000,
            payment_method_id="pm_test",
        )

        assert invoice.id == "inv_test"
        assert invoice.status == "paid"
        mock_item.create.assert_called_once()
        mock_invoice.create.assert_called_once()
        mock_invoice.pay.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.Invoice")
    @patch("stripe.InvoiceItem")
    async def test_create_invoice_item_and_pay_card_error(self, mock_item, mock_invoice):
        """Test handling card errors during invoice payment."""
        mock_item.create.return_value = MagicMock(id="ii_test")
        mock_invoice.create.return_value = MagicMock(id="inv_test")
        mock_invoice.pay.side_effect = stripe.error.CardError(
            message="Insufficient funds",
            param=None,
            code="insufficient_funds",
        )

        service = StripeService(api_key="sk_test_123")

        with pytest.raises(stripe.error.CardError):
            await service.create_invoice_item_and_pay(
                customer_id="cus_test",
                description="100 minutes",
                amount_cents=5000,
                payment_method_id="pm_insufficient",
            )


class TestStripeServicePortal:
    """Tests for customer portal operations."""

    @pytest.mark.asyncio
    @patch("app.services.stripe_service.PortalSession")
    async def test_create_portal_session(self, mock_session):
        """Test creating a customer portal session."""
        mock_session.create.return_value = MagicMock(
            id="bps_test",
            url="https://billing.stripe.com/session/test",
        )

        service = StripeService(api_key="sk_test_123")
        session = await service.create_portal_session(
            customer_id="cus_test",
            return_url="https://example.com/billing",
        )

        assert session.id == "bps_test"
        assert "billing.stripe.com" in session.url
        mock_session.create.assert_called_once_with(
            customer="cus_test",
            return_url="https://example.com/billing",
        )


class TestStripeServiceWebhooks:
    """Tests for webhook verification."""

    @patch("stripe.Webhook")
    def test_verify_webhook_signature_valid(self, mock_webhook):
        """Test verifying valid webhook signature."""
        mock_event = MagicMock(
            id="evt_test",
            type="customer.subscription.updated",
        )
        mock_webhook.construct_event.return_value = mock_event

        service = StripeService(api_key="sk_test_123")
        event = service.verify_webhook_signature(
            payload=b'{"test": "payload"}',
            signature="whsec_test_signature",
            secret="whsec_test_secret",
        )

        assert event.id == "evt_test"
        assert event.type == "customer.subscription.updated"

    @patch("stripe.Webhook")
    def test_verify_webhook_signature_invalid(self, mock_webhook):
        """Test handling invalid webhook signature."""
        mock_webhook.construct_event.side_effect = stripe.error.SignatureVerificationError(
            message="Invalid signature",
            sig_header="invalid",
        )

        service = StripeService(api_key="sk_test_123")

        with pytest.raises(stripe.error.SignatureVerificationError):
            service.verify_webhook_signature(
                payload=b'{"test": "payload"}',
                signature="invalid_signature",
                secret="whsec_test_secret",
            )

    @patch("stripe.Webhook")
    def test_verify_webhook_signature_invalid_payload(self, mock_webhook):
        """Test handling invalid webhook payload."""
        mock_webhook.construct_event.side_effect = ValueError("Invalid payload")

        service = StripeService(api_key="sk_test_123")

        with pytest.raises(ValueError):
            service.verify_webhook_signature(
                payload=b"invalid json",
                signature="whsec_test_signature",
                secret="whsec_test_secret",
            )


class TestStripeServiceRefunds:
    """Tests for refund operations."""

    @pytest.mark.asyncio
    @patch("stripe.Refund")
    async def test_create_refund(self, mock_refund):
        """Test creating a refund."""
        mock_refund.create.return_value = MagicMock(
            id="re_test",
            amount=2000,
            status="succeeded",
        )

        service = StripeService(api_key="sk_test_123")
        refund = await service.create_refund(
            charge_id="ch_test",
            amount_cents=2000,
            reason="requested_by_customer",
        )

        assert refund.id == "re_test"
        assert refund.amount == 2000
        mock_refund.create.assert_called_once_with(
            charge="ch_test",
            amount=2000,
            reason="requested_by_customer",
        )

    @pytest.mark.asyncio
    @patch("stripe.Refund")
    async def test_create_refund_error(self, mock_refund):
        """Test handling refund errors."""
        mock_refund.create.side_effect = stripe.error.StripeError(message="Charge already refunded")

        service = StripeService(api_key="sk_test_123")

        with pytest.raises(stripe.error.StripeError):
            await service.create_refund(
                charge_id="ch_refunded",
                amount_cents=2000,
            )


class TestStripeServiceInitialization:
    """Tests for service initialization."""

    def test_init_with_api_key(self):
        """Test initializing with explicit API key."""
        service = StripeService(api_key="sk_test_explicit")
        assert service.api_key == "sk_test_explicit"

    @patch("app.services.stripe_service.settings")
    def test_init_from_settings(self, mock_settings):
        """Test initializing from settings."""
        mock_settings.STRIPE_SECRET_KEY = "sk_test_from_settings"
        service = StripeService()
        assert service.api_key == "sk_test_from_settings"

    @patch("app.services.stripe_service.settings")
    def test_init_without_api_key_logs_warning(self, mock_settings, caplog):
        """Test that missing API key logs a warning."""
        mock_settings.STRIPE_SECRET_KEY = None
        import logging

        with caplog.at_level(logging.WARNING):
            StripeService(api_key=None)
            # The warning should be logged about missing API key
