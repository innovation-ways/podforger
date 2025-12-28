"""
Unit tests for StripeService.

Tests Stripe API interactions including customer, subscription, payment method,
invoice, and webhook operations. All Stripe API calls are mocked.
"""

import pytest
from unittest.mock import MagicMock, patch


class TestStripeServiceInit:
    """Tests for StripeService initialization."""

    def test_init_with_provided_api_key(self):
        """Verify init uses provided API key."""
        with patch('app.services.stripe_service.stripe') as mock_stripe:
            from app.services.stripe_service import StripeService

            service = StripeService(api_key="sk_test_provided")

            assert service.api_key == "sk_test_provided"
            assert mock_stripe.api_key == "sk_test_provided"

    def test_init_with_settings_api_key(self):
        """Verify init uses settings API key when not provided."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test_settings"
            with patch('app.services.stripe_service.stripe') as mock_stripe:
                from app.services.stripe_service import StripeService

                service = StripeService()

                assert service.api_key == "sk_test_settings"

    def test_init_without_api_key_logs_warning(self):
        """Verify warning is logged when no API key configured."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = None
            with patch('app.services.stripe_service.logger') as mock_logger:
                from app.services.stripe_service import StripeService

                StripeService()

                mock_logger.warning.assert_called_once()


class TestGetOrCreateCustomer:
    """Tests for get_or_create_customer method."""

    @pytest.fixture
    def service(self):
        """Create StripeService instance with mocked API key."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test"
            from app.services.stripe_service import StripeService
            return StripeService()

    @pytest.mark.asyncio
    async def test_get_existing_customer(self, service):
        """Verify existing customer is retrieved when ID provided."""
        mock_customer = MagicMock()
        mock_customer.id = "cus_existing"

        with patch('app.services.stripe_service.Customer') as MockCustomer:
            MockCustomer.retrieve.return_value = mock_customer

            result = await service.get_or_create_customer(
                email="test@example.com",
                name="Test User",
                user_id=1,
                stripe_customer_id="cus_existing",
            )

            MockCustomer.retrieve.assert_called_once_with("cus_existing")
            assert result == mock_customer

    @pytest.mark.asyncio
    async def test_create_new_customer(self, service):
        """Verify new customer is created when no ID provided."""
        mock_customer = MagicMock()
        mock_customer.id = "cus_new"

        with patch('app.services.stripe_service.Customer') as MockCustomer:
            MockCustomer.create.return_value = mock_customer

            result = await service.get_or_create_customer(
                email="test@example.com",
                name="Test User",
                user_id=1,
            )

            MockCustomer.create.assert_called_once_with(
                email="test@example.com",
                name="Test User",
                metadata={"user_id": "1"},
            )
            assert result == mock_customer

    @pytest.mark.asyncio
    async def test_get_or_create_customer_raises_stripe_error(self, service):
        """Verify Stripe errors are propagated."""
        import stripe

        with patch('app.services.stripe_service.Customer') as MockCustomer:
            MockCustomer.create.side_effect = stripe.error.StripeError("Test error")

            with pytest.raises(stripe.error.StripeError):
                await service.get_or_create_customer(
                    email="test@example.com",
                    name="Test User",
                    user_id=1,
                )


class TestCreateSubscription:
    """Tests for create_subscription method."""

    @pytest.fixture
    def service(self):
        """Create StripeService instance."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test"
            from app.services.stripe_service import StripeService
            return StripeService()

    @pytest.mark.asyncio
    async def test_create_subscription_success(self, service):
        """Verify subscription is created with payment method."""
        mock_subscription = MagicMock()
        mock_subscription.id = "sub_test"

        with patch('app.services.stripe_service.PaymentMethod') as MockPM:
            with patch('app.services.stripe_service.Customer') as MockCustomer:
                with patch('app.services.stripe_service.Subscription') as MockSub:
                    MockSub.create.return_value = mock_subscription

                    result = await service.create_subscription(
                        customer_id="cus_test",
                        price_id="price_test",
                        payment_method_id="pm_test",
                    )

        # Payment method attached
        MockPM.attach.assert_called_once_with("pm_test", customer="cus_test")
        # Customer updated with default payment method
        MockCustomer.modify.assert_called_once()
        # Subscription created
        MockSub.create.assert_called_once_with(
            customer="cus_test",
            items=[{"price": "price_test"}],
            default_payment_method="pm_test",
            expand=["latest_invoice.payment_intent"],
        )
        assert result == mock_subscription

    @pytest.mark.asyncio
    async def test_create_subscription_card_error(self, service):
        """Verify card errors are propagated."""
        import stripe

        with patch('app.services.stripe_service.PaymentMethod') as MockPM:
            MockPM.attach.side_effect = stripe.error.CardError(
                message="Card declined",
                param="card",
                code="card_declined",
            )

            with pytest.raises(stripe.error.CardError):
                await service.create_subscription(
                    customer_id="cus_test",
                    price_id="price_test",
                    payment_method_id="pm_test",
                )

    @pytest.mark.asyncio
    async def test_create_subscription_stripe_error(self, service):
        """Verify general Stripe errors are propagated."""
        import stripe

        with patch('app.services.stripe_service.PaymentMethod') as MockPM:
            with patch('app.services.stripe_service.Customer') as MockCustomer:
                with patch('app.services.stripe_service.Subscription') as MockSub:
                    # Raise a general StripeError (not CardError) from subscription create
                    MockSub.create.side_effect = stripe.error.StripeError("API error")

                    with pytest.raises(stripe.error.StripeError):
                        await service.create_subscription(
                            customer_id="cus_test",
                            price_id="price_test",
                            payment_method_id="pm_test",
                        )


class TestCancelSubscription:
    """Tests for cancel_subscription method."""

    @pytest.fixture
    def service(self):
        """Create StripeService instance."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test"
            from app.services.stripe_service import StripeService
            return StripeService()

    @pytest.mark.asyncio
    async def test_cancel_subscription_at_period_end(self, service):
        """Verify subscription is canceled at period end."""
        mock_subscription = MagicMock()
        mock_subscription.id = "sub_test"
        mock_subscription.cancel_at_period_end = True

        with patch('app.services.stripe_service.Subscription') as MockSub:
            MockSub.modify.return_value = mock_subscription

            result = await service.cancel_subscription(
                subscription_id="sub_test",
                at_period_end=True,
            )

        MockSub.modify.assert_called_once_with(
            "sub_test",
            cancel_at_period_end=True,
        )
        assert result == mock_subscription

    @pytest.mark.asyncio
    async def test_cancel_subscription_immediately(self, service):
        """Verify subscription is canceled immediately."""
        mock_subscription = MagicMock()
        mock_subscription.id = "sub_test"

        with patch('app.services.stripe_service.Subscription') as MockSub:
            MockSub.delete.return_value = mock_subscription

            result = await service.cancel_subscription(
                subscription_id="sub_test",
                at_period_end=False,
            )

        MockSub.delete.assert_called_once_with("sub_test")
        assert result == mock_subscription

    @pytest.mark.asyncio
    async def test_cancel_subscription_stripe_error(self, service):
        """Verify Stripe errors are propagated."""
        import stripe

        with patch('app.services.stripe_service.Subscription') as MockSub:
            MockSub.modify.side_effect = stripe.error.StripeError("Test error")

            with pytest.raises(stripe.error.StripeError):
                await service.cancel_subscription(
                    subscription_id="sub_test",
                    at_period_end=True,
                )


class TestReactivateSubscription:
    """Tests for reactivate_subscription method."""

    @pytest.fixture
    def service(self):
        """Create StripeService instance."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test"
            from app.services.stripe_service import StripeService
            return StripeService()

    @pytest.mark.asyncio
    async def test_reactivate_subscription_success(self, service):
        """Verify subscription is reactivated."""
        mock_subscription = MagicMock()
        mock_subscription.id = "sub_test"
        mock_subscription.cancel_at_period_end = False

        with patch('app.services.stripe_service.Subscription') as MockSub:
            MockSub.modify.return_value = mock_subscription

            result = await service.reactivate_subscription(
                subscription_id="sub_test",
            )

        MockSub.modify.assert_called_once_with(
            "sub_test",
            cancel_at_period_end=False,
        )
        assert result == mock_subscription

    @pytest.mark.asyncio
    async def test_reactivate_subscription_stripe_error(self, service):
        """Verify Stripe errors are propagated."""
        import stripe

        with patch('app.services.stripe_service.Subscription') as MockSub:
            MockSub.modify.side_effect = stripe.error.StripeError("API error")

            with pytest.raises(stripe.error.StripeError):
                await service.reactivate_subscription(subscription_id="sub_test")


class TestAttachPaymentMethod:
    """Tests for attach_payment_method method."""

    @pytest.fixture
    def service(self):
        """Create StripeService instance."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test"
            from app.services.stripe_service import StripeService
            return StripeService()

    @pytest.mark.asyncio
    async def test_attach_payment_method_success(self, service):
        """Verify payment method is attached to customer."""
        mock_pm = MagicMock()
        mock_pm.id = "pm_test"

        with patch('app.services.stripe_service.PaymentMethod') as MockPM:
            MockPM.attach.return_value = mock_pm

            result = await service.attach_payment_method(
                payment_method_id="pm_test",
                customer_id="cus_test",
            )

        MockPM.attach.assert_called_once_with(
            "pm_test",
            customer="cus_test",
        )
        assert result == mock_pm

    @pytest.mark.asyncio
    async def test_attach_payment_method_stripe_error(self, service):
        """Verify Stripe errors are propagated."""
        import stripe

        with patch('app.services.stripe_service.PaymentMethod') as MockPM:
            MockPM.attach.side_effect = stripe.error.StripeError("API error")

            with pytest.raises(stripe.error.StripeError):
                await service.attach_payment_method(
                    payment_method_id="pm_test",
                    customer_id="cus_test",
                )


class TestDetachPaymentMethod:
    """Tests for detach_payment_method method."""

    @pytest.fixture
    def service(self):
        """Create StripeService instance."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test"
            from app.services.stripe_service import StripeService
            return StripeService()

    @pytest.mark.asyncio
    async def test_detach_payment_method_success(self, service):
        """Verify payment method is detached."""
        mock_pm = MagicMock()
        mock_pm.id = "pm_test"

        with patch('app.services.stripe_service.PaymentMethod') as MockPM:
            MockPM.detach.return_value = mock_pm

            result = await service.detach_payment_method(
                payment_method_id="pm_test",
            )

        MockPM.detach.assert_called_once_with("pm_test")
        assert result == mock_pm

    @pytest.mark.asyncio
    async def test_detach_payment_method_stripe_error(self, service):
        """Verify Stripe errors are propagated."""
        import stripe

        with patch('app.services.stripe_service.PaymentMethod') as MockPM:
            MockPM.detach.side_effect = stripe.error.StripeError("API error")

            with pytest.raises(stripe.error.StripeError):
                await service.detach_payment_method(payment_method_id="pm_test")


class TestSetDefaultPaymentMethod:
    """Tests for set_default_payment_method method."""

    @pytest.fixture
    def service(self):
        """Create StripeService instance."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test"
            from app.services.stripe_service import StripeService
            return StripeService()

    @pytest.mark.asyncio
    async def test_set_default_payment_method_success(self, service):
        """Verify default payment method is set for customer."""
        mock_customer = MagicMock()
        mock_customer.id = "cus_test"

        with patch('app.services.stripe_service.Customer') as MockCustomer:
            MockCustomer.modify.return_value = mock_customer

            result = await service.set_default_payment_method(
                customer_id="cus_test",
                payment_method_id="pm_test",
            )

        MockCustomer.modify.assert_called_once_with(
            "cus_test",
            invoice_settings={"default_payment_method": "pm_test"},
        )
        assert result == mock_customer

    @pytest.mark.asyncio
    async def test_set_default_payment_method_stripe_error(self, service):
        """Verify Stripe errors are propagated."""
        import stripe

        with patch('app.services.stripe_service.Customer') as MockCustomer:
            MockCustomer.modify.side_effect = stripe.error.StripeError("API error")

            with pytest.raises(stripe.error.StripeError):
                await service.set_default_payment_method(
                    customer_id="cus_test",
                    payment_method_id="pm_test",
                )


class TestCreateInvoiceItemAndPay:
    """Tests for create_invoice_item_and_pay method."""

    @pytest.fixture
    def service(self):
        """Create StripeService instance."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test"
            from app.services.stripe_service import StripeService
            return StripeService()

    @pytest.mark.asyncio
    async def test_create_invoice_item_and_pay_success(self, service):
        """Verify invoice item is created and paid."""
        mock_invoice = MagicMock()
        mock_invoice.id = "in_test"

        with patch('app.services.stripe_service.stripe') as mock_stripe:
            with patch('app.services.stripe_service.Invoice') as MockInvoice:
                MockInvoice.create.return_value = mock_invoice
                MockInvoice.pay.return_value = mock_invoice

                result = await service.create_invoice_item_and_pay(
                    customer_id="cus_test",
                    description="60 minutes",
                    amount_cents=1000,
                    payment_method_id="pm_test",
                )

        # Invoice item created
        mock_stripe.InvoiceItem.create.assert_called_once_with(
            customer="cus_test",
            amount=1000,
            currency="usd",
            description="60 minutes",
        )
        # Invoice created and paid
        MockInvoice.create.assert_called_once()
        MockInvoice.pay.assert_called_once()
        assert result == mock_invoice

    @pytest.mark.asyncio
    async def test_create_invoice_item_and_pay_card_error(self, service):
        """Verify card errors are propagated."""
        import stripe

        with patch('app.services.stripe_service.stripe.InvoiceItem') as MockInvoiceItem:
            MockInvoiceItem.create.side_effect = stripe.error.CardError(
                message="Card declined",
                param="card",
                code="card_declined",
            )

            with pytest.raises(stripe.error.CardError):
                await service.create_invoice_item_and_pay(
                    customer_id="cus_test",
                    description="60 minutes",
                    amount_cents=1000,
                    payment_method_id="pm_test",
                )

    @pytest.mark.asyncio
    async def test_create_invoice_item_and_pay_stripe_error(self, service):
        """Verify general Stripe errors are propagated."""
        import stripe

        with patch('app.services.stripe_service.stripe.InvoiceItem') as MockInvoiceItem:
            with patch('app.services.stripe_service.Invoice') as MockInvoice:
                mock_invoice = MagicMock()
                mock_invoice.id = "in_test"
                MockInvoice.create.return_value = mock_invoice
                # StripeError on pay (not CardError)
                MockInvoice.pay.side_effect = stripe.error.StripeError("API error")

                with pytest.raises(stripe.error.StripeError):
                    await service.create_invoice_item_and_pay(
                        customer_id="cus_test",
                        description="60 minutes",
                        amount_cents=1000,
                        payment_method_id="pm_test",
                    )


class TestCreatePortalSession:
    """Tests for create_portal_session method."""

    @pytest.fixture
    def service(self):
        """Create StripeService instance."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test"
            from app.services.stripe_service import StripeService
            return StripeService()

    @pytest.mark.asyncio
    async def test_create_portal_session_success(self, service):
        """Verify portal session is created."""
        mock_session = MagicMock()
        mock_session.id = "bps_test"
        mock_session.url = "https://billing.stripe.com/session/test"

        with patch('app.services.stripe_service.PortalSession') as MockPortalSession:
            MockPortalSession.create.return_value = mock_session

            result = await service.create_portal_session(
                customer_id="cus_test",
                return_url="https://example.com/settings",
            )

        MockPortalSession.create.assert_called_once_with(
            customer="cus_test",
            return_url="https://example.com/settings",
        )
        assert result == mock_session

    @pytest.mark.asyncio
    async def test_create_portal_session_stripe_error(self, service):
        """Verify Stripe errors are propagated."""
        import stripe

        with patch('app.services.stripe_service.PortalSession') as MockPortalSession:
            MockPortalSession.create.side_effect = stripe.error.StripeError("API error")

            with pytest.raises(stripe.error.StripeError):
                await service.create_portal_session(
                    customer_id="cus_test",
                    return_url="https://example.com/settings",
                )


class TestVerifyWebhookSignature:
    """Tests for verify_webhook_signature method."""

    @pytest.fixture
    def service(self):
        """Create StripeService instance."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test"
            from app.services.stripe_service import StripeService
            return StripeService()

    def test_verify_webhook_signature_success(self, service):
        """Verify webhook signature is verified successfully."""
        mock_event = MagicMock()
        mock_event.type = "customer.subscription.updated"
        mock_event.id = "evt_test"

        with patch('app.services.stripe_service.stripe') as mock_stripe:
            mock_stripe.Webhook.construct_event.return_value = mock_event

            result = service.verify_webhook_signature(
                payload=b'{"type": "test"}',
                signature="test_signature",
                secret="whsec_test",
            )

        mock_stripe.Webhook.construct_event.assert_called_once_with(
            b'{"type": "test"}',
            "test_signature",
            "whsec_test",
        )
        assert result == mock_event

    def test_verify_webhook_signature_invalid_payload(self, service):
        """Verify ValueError raised for invalid payload."""
        with patch('app.services.stripe_service.stripe') as mock_stripe:
            mock_stripe.Webhook.construct_event.side_effect = ValueError("Invalid payload")

            with pytest.raises(ValueError):
                service.verify_webhook_signature(
                    payload=b'invalid',
                    signature="test_signature",
                    secret="whsec_test",
                )

    def test_verify_webhook_signature_invalid_signature(self, service):
        """Verify SignatureVerificationError raised for invalid signature."""
        import stripe

        with patch('app.services.stripe_service.stripe') as mock_stripe:
            mock_stripe.Webhook.construct_event.side_effect = (
                stripe.error.SignatureVerificationError("Invalid signature", "sig_header")
            )
            mock_stripe.error.SignatureVerificationError = stripe.error.SignatureVerificationError

            with pytest.raises(stripe.error.SignatureVerificationError):
                service.verify_webhook_signature(
                    payload=b'{"type": "test"}',
                    signature="invalid_signature",
                    secret="whsec_test",
                )


class TestCreateRefund:
    """Tests for create_refund method."""

    @pytest.fixture
    def service(self):
        """Create StripeService instance."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test"
            from app.services.stripe_service import StripeService
            return StripeService()

    @pytest.mark.asyncio
    async def test_create_refund_success(self, service):
        """Verify refund is created successfully."""
        mock_refund = MagicMock()
        mock_refund.id = "re_test"
        mock_refund.amount = 500

        with patch('app.services.stripe_service.stripe') as mock_stripe:
            mock_stripe.Refund.create.return_value = mock_refund

            result = await service.create_refund(
                charge_id="ch_test",
                amount_cents=500,
                reason="requested_by_customer",
            )

        mock_stripe.Refund.create.assert_called_once_with(
            charge="ch_test",
            amount=500,
            reason="requested_by_customer",
        )
        assert result == mock_refund

    @pytest.mark.asyncio
    async def test_create_refund_default_reason(self, service):
        """Verify default reason is used when not specified."""
        mock_refund = MagicMock()
        mock_refund.id = "re_test"

        with patch('app.services.stripe_service.stripe') as mock_stripe:
            mock_stripe.Refund.create.return_value = mock_refund

            await service.create_refund(
                charge_id="ch_test",
                amount_cents=500,
            )

        call_kwargs = mock_stripe.Refund.create.call_args.kwargs
        assert call_kwargs['reason'] == "requested_by_customer"

    @pytest.mark.asyncio
    async def test_create_refund_stripe_error(self, service):
        """Verify Stripe errors are propagated."""
        import stripe

        with patch('app.services.stripe_service.stripe') as mock_stripe:
            mock_stripe.Refund.create.side_effect = stripe.error.StripeError("Test error")
            mock_stripe.error.StripeError = stripe.error.StripeError

            with pytest.raises(stripe.error.StripeError):
                await service.create_refund(
                    charge_id="ch_test",
                    amount_cents=500,
                )


class TestStripeErrorHandling:
    """Test suite for Stripe error scenarios (F098)."""

    @pytest.fixture
    def service(self):
        """Create StripeService instance."""
        with patch('app.services.stripe_service.settings') as mock_settings:
            mock_settings.STRIPE_SECRET_KEY = "sk_test"
            from app.services.stripe_service import StripeService
            return StripeService()

    @pytest.mark.asyncio
    async def test_stripe_timeout_handled(self, service):
        """Network timeout should raise appropriate error."""
        import stripe
        import requests

        with patch('app.services.stripe_service.Customer') as MockCustomer:
            # Simulate network timeout
            MockCustomer.retrieve.side_effect = stripe.error.APIConnectionError(
                "Connection timeout"
            )

            with pytest.raises(stripe.error.APIConnectionError) as exc_info:
                await service.get_or_create_customer(
                    email="test@example.com",
                    name="Test",
                    user_id=1,
                    stripe_customer_id="cus_timeout",
                )

            assert "timeout" in str(exc_info.value).lower() or "connection" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_stripe_rate_limited_429(self, service):
        """Rate limit (429) should be handled gracefully."""
        import stripe

        with patch('app.services.stripe_service.Customer') as MockCustomer:
            # Simulate rate limit error
            MockCustomer.create.side_effect = stripe.error.RateLimitError(
                "Too many requests"
            )

            with pytest.raises(stripe.error.RateLimitError):
                await service.get_or_create_customer(
                    email="test@example.com",
                    name="Test",
                    user_id=1,
                )

    @pytest.mark.asyncio
    async def test_stripe_auth_failure_401(self, service):
        """Invalid API key should be handled."""
        import stripe

        with patch('app.services.stripe_service.Customer') as MockCustomer:
            # Simulate authentication failure
            MockCustomer.create.side_effect = stripe.error.AuthenticationError(
                "Invalid API key"
            )

            with pytest.raises(stripe.error.AuthenticationError) as exc_info:
                await service.get_or_create_customer(
                    email="test@example.com",
                    name="Test",
                    user_id=1,
                )

            assert "api key" in str(exc_info.value).lower() or "authentication" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_stripe_server_error_500(self, service):
        """Stripe outage should be handled."""
        import stripe

        with patch('app.services.stripe_service.Subscription') as MockSub:
            # Simulate server error
            MockSub.modify.side_effect = stripe.error.APIError(
                "Internal server error"
            )

            with pytest.raises(stripe.error.APIError):
                await service.cancel_subscription(
                    subscription_id="sub_test",
                    at_period_end=True,
                )

    @pytest.mark.asyncio
    async def test_stripe_invalid_request_400(self, service):
        """Bad request should be logged with details."""
        import stripe

        with patch('app.services.stripe_service.PaymentMethod') as MockPayment, \
             patch('app.services.stripe_service.Customer') as MockCustomer, \
             patch('app.services.stripe_service.Subscription') as MockSub:
            # Mock successful payment method attach and customer modify
            MockPayment.attach.return_value = MagicMock()
            MockCustomer.modify.return_value = MagicMock()

            # Simulate invalid request error on subscription creation
            error = stripe.error.InvalidRequestError(
                message="Invalid price_id",
                param="price_id",
            )
            MockSub.create.side_effect = error

            with pytest.raises(stripe.error.InvalidRequestError) as exc_info:
                await service.create_subscription(
                    customer_id="cus_test",
                    price_id="invalid_price",
                    payment_method_id="pm_test",
                )

            assert exc_info.value.param == "price_id"

    @pytest.mark.asyncio
    async def test_stripe_card_error_handled(self, service):
        """Card errors should be handled with user-friendly message."""
        import stripe

        with patch('app.services.stripe_service.PaymentMethod') as MockPayment, \
             patch('app.services.stripe_service.Customer') as MockCustomer, \
             patch('app.services.stripe_service.Subscription') as MockSub:
            # Mock successful payment method attach and customer modify
            MockPayment.attach.return_value = MagicMock()
            MockCustomer.modify.return_value = MagicMock()

            # Simulate card declined error on subscription creation
            error = stripe.error.CardError(
                message="Your card was declined",
                param="card",
                code="card_declined",
            )
            MockSub.create.side_effect = error

            with pytest.raises(stripe.error.CardError) as exc_info:
                await service.create_subscription(
                    customer_id="cus_test",
                    price_id="price_test",
                    payment_method_id="pm_test",
                )

            assert exc_info.value.code == "card_declined"

    @pytest.mark.asyncio
    async def test_stripe_idempotency_error(self, service):
        """Idempotency key conflicts should be handled."""
        import stripe

        with patch('app.services.stripe_service.Customer') as MockCustomer:
            # Simulate idempotency error
            MockCustomer.create.side_effect = stripe.error.IdempotencyError(
                "Idempotency key already used"
            )

            with pytest.raises(stripe.error.IdempotencyError):
                await service.get_or_create_customer(
                    email="test@example.com",
                    name="Test",
                    user_id=1,
                )

    @pytest.mark.asyncio
    async def test_stripe_permission_error(self, service):
        """Permission errors should be raised for restricted resources."""
        import stripe

        with patch('app.services.stripe_service.Customer') as MockCustomer:
            # Simulate permission error
            MockCustomer.retrieve.side_effect = stripe.error.PermissionError(
                "Access forbidden"
            )

            with pytest.raises(stripe.error.PermissionError):
                await service.get_or_create_customer(
                    email="test@example.com",
                    name="Test",
                    user_id=1,
                    stripe_customer_id="cus_restricted",
                )

    @pytest.mark.asyncio
    async def test_stripe_generic_error(self, service):
        """Generic Stripe errors should propagate."""
        import stripe

        with patch('app.services.stripe_service.Subscription') as MockSub:
            # Simulate generic Stripe error
            MockSub.modify.side_effect = stripe.error.StripeError(
                "Unknown error occurred"
            )

            with pytest.raises(stripe.error.StripeError):
                await service.reactivate_subscription(
                    subscription_id="sub_test"
                )

    @pytest.mark.asyncio
    async def test_stripe_error_preserves_details(self, service):
        """Error details should be preserved for debugging."""
        import stripe

        with patch('app.services.stripe_service.Customer') as MockCustomer:
            # Create error with specific details
            error = stripe.error.InvalidRequestError(
                message="Missing required parameter: email",
                param="email",
            )
            error.http_status = 400
            MockCustomer.create.side_effect = error

            with pytest.raises(stripe.error.InvalidRequestError) as exc_info:
                await service.get_or_create_customer(
                    email=None,  # Missing email
                    name="Test",
                    user_id=1,
                )

            # Verify error details are preserved
            assert exc_info.value.param == "email"
            assert exc_info.value.http_status == 400
