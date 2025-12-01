"""
Unit tests for BillingService.

Tests invoice management, payment methods, minute purchases, and refund calculations.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta


class TestBillingServiceInit:
    """Tests for BillingService initialization."""

    def test_init_creates_subscription_service(self):
        """Verify init creates a SubscriptionService instance."""
        from app.services.billing_service import BillingService
        from app.services.subscription_service import SubscriptionService

        service = BillingService()

        assert hasattr(service, 'subscription_service')
        assert isinstance(service.subscription_service, SubscriptionService)


class TestCreateInvoiceRecord:
    """Tests for create_invoice_record method."""

    @pytest.fixture
    def service(self):
        """Create BillingService instance."""
        from app.services.billing_service import BillingService
        return BillingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_create_invoice_record_success(self, service, mock_db):
        """Verify invoice record is created successfully."""
        # Arrange
        period_start = datetime.utcnow()
        period_end = period_start + timedelta(days=30)

        # Act
        with patch('app.services.billing_service.Invoice') as MockInvoice:
            mock_invoice = MagicMock()
            mock_invoice.invoice_id = 1
            mock_invoice.invoice_type = "subscription"
            MockInvoice.return_value = mock_invoice

            result = await service.create_invoice_record(
                db=mock_db,
                user_id=1,
                subscription_id=10,
                stripe_invoice_id="in_test123",
                invoice_type="subscription",
                amount_total_cents=1999,
                amount_subtotal_cents=1850,
                amount_tax_cents=149,
                currency="USD",
                status="paid",
                period_start=period_start,
                period_end=period_end,
                paid_at=datetime.utcnow(),
            )

        # Assert
        mock_db.add.assert_called_once()
        mock_db.flush.assert_awaited_once()
        mock_db.refresh.assert_awaited_once()
        assert result == mock_invoice

    @pytest.mark.asyncio
    async def test_create_invoice_record_a_la_carte(self, service, mock_db):
        """Verify a la carte invoice record is created successfully."""
        with patch('app.services.billing_service.Invoice') as MockInvoice:
            mock_invoice = MagicMock()
            mock_invoice.invoice_id = 2
            mock_invoice.invoice_type = "a_la_carte"
            MockInvoice.return_value = mock_invoice

            result = await service.create_invoice_record(
                db=mock_db,
                user_id=1,
                subscription_id=None,
                stripe_invoice_id="in_alacarte123",
                invoice_type="a_la_carte",
                amount_total_cents=500,
                amount_subtotal_cents=500,
                status="paid",
            )

        MockInvoice.assert_called_once()
        call_kwargs = MockInvoice.call_args.kwargs
        assert call_kwargs['invoice_type'] == "a_la_carte"
        assert call_kwargs['subscription_id'] is None

    @pytest.mark.asyncio
    async def test_create_invoice_record_defaults(self, service, mock_db):
        """Verify default values are applied."""
        with patch('app.services.billing_service.Invoice') as MockInvoice:
            mock_invoice = MagicMock()
            MockInvoice.return_value = mock_invoice

            await service.create_invoice_record(
                db=mock_db,
                user_id=1,
                subscription_id=None,
                stripe_invoice_id="in_test",
                invoice_type="subscription",
                amount_total_cents=1000,
                amount_subtotal_cents=1000,
            )

        call_kwargs = MockInvoice.call_args.kwargs
        assert call_kwargs['amount_tax_cents'] == 0
        assert call_kwargs['currency'] == "USD"
        assert call_kwargs['status'] == "open"


class TestGetInvoiceById:
    """Tests for get_invoice_by_id method."""

    @pytest.fixture
    def service(self):
        """Create BillingService instance."""
        from app.services.billing_service import BillingService
        return BillingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_invoice_by_id_found(self, service, mock_db):
        """Verify invoice is returned when found."""
        mock_invoice = MagicMock()
        mock_invoice.invoice_id = 1
        mock_db.get = AsyncMock(return_value=mock_invoice)

        result = await service.get_invoice_by_id(mock_db, 1)

        mock_db.get.assert_awaited_once()
        assert result == mock_invoice

    @pytest.mark.asyncio
    async def test_get_invoice_by_id_not_found(self, service, mock_db):
        """Verify None is returned when invoice not found."""
        mock_db.get = AsyncMock(return_value=None)

        result = await service.get_invoice_by_id(mock_db, 999)

        assert result is None


class TestGetInvoiceByStripeId:
    """Tests for get_invoice_by_stripe_id method."""

    @pytest.fixture
    def service(self):
        """Create BillingService instance."""
        from app.services.billing_service import BillingService
        return BillingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        session = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_get_invoice_by_stripe_id_found(self, service, mock_db):
        """Verify invoice is returned when found by Stripe ID."""
        mock_invoice = MagicMock()
        mock_invoice.stripe_invoice_id = "in_test123"
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_invoice
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_invoice_by_stripe_id(mock_db, "in_test123")

        mock_db.execute.assert_awaited_once()
        assert result == mock_invoice

    @pytest.mark.asyncio
    async def test_get_invoice_by_stripe_id_not_found(self, service, mock_db):
        """Verify None is returned when invoice not found by Stripe ID."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_invoice_by_stripe_id(mock_db, "in_nonexistent")

        assert result is None


class TestListUserInvoices:
    """Tests for list_user_invoices method."""

    @pytest.fixture
    def service(self):
        """Create BillingService instance."""
        from app.services.billing_service import BillingService
        return BillingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_list_user_invoices_returns_list_and_count(self, service, mock_db):
        """Verify invoices list and total count are returned."""
        mock_invoice1 = MagicMock()
        mock_invoice2 = MagicMock()

        # Mock count query
        mock_db.scalar = AsyncMock(return_value=2)

        # Mock list query
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [mock_invoice1, mock_invoice2]
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute = AsyncMock(return_value=mock_result)

        invoices, total = await service.list_user_invoices(mock_db, user_id=1)

        assert len(invoices) == 2
        assert total == 2

    @pytest.mark.asyncio
    async def test_list_user_invoices_with_status_filter(self, service, mock_db):
        """Verify status filter is applied."""
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute = AsyncMock(return_value=mock_result)
        mock_db.scalar = AsyncMock(return_value=0)

        invoices, total = await service.list_user_invoices(
            mock_db, user_id=1, status="paid"
        )

        assert total == 0
        assert len(invoices) == 0

    @pytest.mark.asyncio
    async def test_list_user_invoices_pagination(self, service, mock_db):
        """Verify pagination parameters are applied."""
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute = AsyncMock(return_value=mock_result)
        mock_db.scalar = AsyncMock(return_value=100)

        invoices, total = await service.list_user_invoices(
            mock_db, user_id=1, limit=10, offset=20
        )

        # Total is full count
        assert total == 100
        # Invoices is limited by pagination
        mock_db.execute.assert_awaited()

    @pytest.mark.asyncio
    async def test_list_user_invoices_empty_result(self, service, mock_db):
        """Verify empty result when user has no invoices."""
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute = AsyncMock(return_value=mock_result)
        mock_db.scalar = AsyncMock(return_value=0)

        invoices, total = await service.list_user_invoices(mock_db, user_id=999)

        assert total == 0
        assert invoices == []


class TestPurchaseMinutes:
    """Tests for purchase_minutes method."""

    @pytest.fixture
    def service(self):
        """Create BillingService instance."""
        from app.services.billing_service import BillingService
        return BillingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_purchase_minutes_creates_usage_record(self, service, mock_db):
        """Verify usage record is created with correct attributes."""
        with patch('app.services.billing_service.UsageRecord') as MockUsageRecord:
            mock_usage_record = MagicMock()
            MockUsageRecord.return_value = mock_usage_record

            with patch.object(service, 'create_invoice_record') as mock_create_invoice:
                mock_invoice = MagicMock()
                mock_create_invoice.return_value = mock_invoice

                usage_record, invoice = await service.purchase_minutes(
                    db=mock_db,
                    user_id=1,
                    minutes=60,
                    amount_cents=1000,
                    stripe_invoice_id="in_test",
                )

        # Verify usage record was created
        MockUsageRecord.assert_called_once()
        call_kwargs = MockUsageRecord.call_args.kwargs
        assert call_kwargs['user_id'] == 1
        assert call_kwargs['record_type'] == "purchase"
        assert call_kwargs['minutes'] == 60
        assert call_kwargs['expires_at'] is not None
        assert usage_record == mock_usage_record

    @pytest.mark.asyncio
    async def test_purchase_minutes_creates_invoice(self, service, mock_db):
        """Verify invoice is created for the purchase."""
        with patch('app.services.billing_service.UsageRecord') as MockUsageRecord:
            mock_usage_record = MagicMock()
            MockUsageRecord.return_value = mock_usage_record

            with patch.object(service, 'create_invoice_record') as mock_create_invoice:
                mock_invoice = MagicMock()
                mock_create_invoice.return_value = mock_invoice

                usage_record, invoice = await service.purchase_minutes(
                    db=mock_db,
                    user_id=1,
                    minutes=60,
                    amount_cents=1000,
                    stripe_invoice_id="in_test",
                )

        mock_create_invoice.assert_called_once()
        call_kwargs = mock_create_invoice.call_args.kwargs
        assert call_kwargs['invoice_type'] == "a_la_carte"
        assert call_kwargs['amount_total_cents'] == 1000
        assert call_kwargs['status'] == "paid"
        assert invoice == mock_invoice

    @pytest.mark.asyncio
    async def test_purchase_minutes_expiration_is_one_year(self, service, mock_db):
        """Verify purchased minutes expire in 12 months."""
        with patch('app.services.billing_service.UsageRecord') as MockUsageRecord:
            mock_usage_record = MagicMock()
            MockUsageRecord.return_value = mock_usage_record

            with patch.object(service, 'create_invoice_record') as mock_create_invoice:
                mock_invoice = MagicMock()
                mock_create_invoice.return_value = mock_invoice

                before = datetime.utcnow()
                await service.purchase_minutes(
                    db=mock_db,
                    user_id=1,
                    minutes=60,
                    amount_cents=1000,
                    stripe_invoice_id="in_test",
                )
                after = datetime.utcnow()

        call_kwargs = MockUsageRecord.call_args.kwargs
        expires_at = call_kwargs['expires_at']
        # Expiration should be ~365 days from now
        expected_min = before + timedelta(days=364)
        expected_max = after + timedelta(days=366)
        assert expected_min < expires_at < expected_max


class TestCalculateRefundAmount:
    """Tests for calculate_refund_amount method."""

    @pytest.fixture
    def service(self):
        """Create BillingService instance."""
        from app.services.billing_service import BillingService
        return BillingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.fixture
    def mock_subscription(self):
        """Create mock subscription with plan."""
        subscription = MagicMock()
        subscription.current_period_start = datetime.utcnow() - timedelta(days=15)
        subscription.current_period_end = datetime.utcnow() + timedelta(days=15)

        plan = MagicMock()
        plan.monthly_minutes = 100
        plan.price_cents = 1000
        subscription.plan = plan

        return subscription

    @pytest.mark.asyncio
    async def test_calculate_refund_full_unused(self, service, mock_db, mock_subscription):
        """Verify full refund when no minutes used."""
        # No consumption
        mock_db.scalar = AsyncMock(return_value=0)

        refund = await service.calculate_refund_amount(
            mock_db, user_id=1, subscription=mock_subscription
        )

        # Full quota unused = full price
        assert refund == 1000

    @pytest.mark.asyncio
    async def test_calculate_refund_partial_used(self, service, mock_db, mock_subscription):
        """Verify prorated refund when some minutes used."""
        # 50 minutes consumed (stored as negative)
        mock_db.scalar = AsyncMock(return_value=-50)

        refund = await service.calculate_refund_amount(
            mock_db, user_id=1, subscription=mock_subscription
        )

        # 50 minutes remaining out of 100 = 50% = $5.00
        assert refund == 500

    @pytest.mark.asyncio
    async def test_calculate_refund_all_used(self, service, mock_db, mock_subscription):
        """Verify no refund when all minutes used."""
        # All 100 minutes consumed
        mock_db.scalar = AsyncMock(return_value=-100)

        refund = await service.calculate_refund_amount(
            mock_db, user_id=1, subscription=mock_subscription
        )

        assert refund == 0

    @pytest.mark.asyncio
    async def test_calculate_refund_over_used(self, service, mock_db, mock_subscription):
        """Verify no refund when minutes overused."""
        # Over 100 minutes consumed (overage)
        mock_db.scalar = AsyncMock(return_value=-150)

        refund = await service.calculate_refund_amount(
            mock_db, user_id=1, subscription=mock_subscription
        )

        # Max 0, no negative refund
        assert refund == 0

    @pytest.mark.asyncio
    async def test_calculate_refund_no_plan_raises_error(self, service, mock_db):
        """Verify error raised when subscription plan not loaded."""
        subscription = MagicMock()
        subscription.plan = None

        with pytest.raises(ValueError, match="plan not loaded"):
            await service.calculate_refund_amount(
                mock_db, user_id=1, subscription=subscription
            )


class TestCreatePaymentMethodRecord:
    """Tests for create_payment_method_record method."""

    @pytest.fixture
    def service(self):
        """Create BillingService instance."""
        from app.services.billing_service import BillingService
        return BillingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_create_payment_method_success(self, service, mock_db):
        """Verify payment method record is created successfully."""
        with patch('app.services.billing_service.PaymentMethod') as MockPaymentMethod:
            mock_pm = MagicMock()
            mock_pm.payment_method_id = 1
            MockPaymentMethod.return_value = mock_pm

            result = await service.create_payment_method_record(
                db=mock_db,
                user_id=1,
                subscription_id=10,
                stripe_payment_method_id="pm_test123",
                payment_type="card",
                card_brand="visa",
                card_last4="4242",
                card_exp_month=12,
                card_exp_year=2025,
                is_default=True,
            )

        MockPaymentMethod.assert_called_once()
        mock_db.add.assert_called_once()
        mock_db.flush.assert_awaited_once()
        mock_db.refresh.assert_awaited_once()
        assert result == mock_pm

    @pytest.mark.asyncio
    async def test_create_payment_method_with_defaults(self, service, mock_db):
        """Verify payment method created with minimal args uses defaults."""
        with patch('app.services.billing_service.PaymentMethod') as MockPaymentMethod:
            mock_pm = MagicMock()
            MockPaymentMethod.return_value = mock_pm

            await service.create_payment_method_record(
                db=mock_db,
                user_id=1,
                subscription_id=None,
                stripe_payment_method_id="pm_test",
                payment_type="card",
            )

        call_kwargs = MockPaymentMethod.call_args.kwargs
        assert call_kwargs['is_default'] is False
        assert call_kwargs['card_brand'] is None


class TestGetPaymentMethodById:
    """Tests for get_payment_method_by_id method."""

    @pytest.fixture
    def service(self):
        """Create BillingService instance."""
        from app.services.billing_service import BillingService
        return BillingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_payment_method_by_id_found(self, service, mock_db):
        """Verify payment method is returned when found."""
        mock_pm = MagicMock()
        mock_pm.payment_method_id = 1
        mock_db.get = AsyncMock(return_value=mock_pm)

        result = await service.get_payment_method_by_id(mock_db, 1)

        assert result == mock_pm

    @pytest.mark.asyncio
    async def test_get_payment_method_by_id_not_found(self, service, mock_db):
        """Verify None is returned when payment method not found."""
        mock_db.get = AsyncMock(return_value=None)

        result = await service.get_payment_method_by_id(mock_db, 999)

        assert result is None


class TestGetPaymentMethodByStripeId:
    """Tests for get_payment_method_by_stripe_id method."""

    @pytest.fixture
    def service(self):
        """Create BillingService instance."""
        from app.services.billing_service import BillingService
        return BillingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_payment_method_by_stripe_id_found(self, service, mock_db):
        """Verify payment method is returned when found by Stripe ID."""
        mock_pm = MagicMock()
        mock_pm.stripe_payment_method_id = "pm_test123"
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_pm
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_payment_method_by_stripe_id(mock_db, "pm_test123")

        assert result == mock_pm

    @pytest.mark.asyncio
    async def test_get_payment_method_by_stripe_id_not_found(self, service, mock_db):
        """Verify None is returned when payment method not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.get_payment_method_by_stripe_id(mock_db, "pm_nonexistent")

        assert result is None


class TestListUserPaymentMethods:
    """Tests for list_user_payment_methods method."""

    @pytest.fixture
    def service(self):
        """Create BillingService instance."""
        from app.services.billing_service import BillingService
        return BillingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_list_user_payment_methods_returns_list(self, service, mock_db):
        """Verify list of payment methods is returned."""
        mock_pm1 = MagicMock()
        mock_pm2 = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [mock_pm1, mock_pm2]
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.list_user_payment_methods(mock_db, user_id=1)

        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_list_user_payment_methods_empty(self, service, mock_db):
        """Verify empty list when user has no payment methods."""
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.list_user_payment_methods(mock_db, user_id=999)

        assert result == []


class TestSetDefaultPaymentMethod:
    """Tests for set_default_payment_method method."""

    @pytest.fixture
    def service(self):
        """Create BillingService instance."""
        from app.services.billing_service import BillingService
        return BillingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        session = AsyncMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_set_default_payment_method_success(self, service, mock_db):
        """Verify default payment method is set successfully."""
        # Setup existing default
        existing_default = MagicMock()
        existing_default.is_default = True
        mock_scalars = MagicMock()
        mock_scalars.__iter__ = lambda self: iter([existing_default])
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute = AsyncMock(return_value=mock_result)

        # Target payment method
        target_pm = MagicMock()
        target_pm.user_id = 1
        target_pm.is_default = False

        with patch.object(service, 'get_payment_method_by_id', return_value=target_pm):
            result = await service.set_default_payment_method(
                mock_db, user_id=1, payment_method_id=2
            )

        # Existing default should be unset
        assert existing_default.is_default is False
        # Target should be set as default
        assert target_pm.is_default is True
        assert result == target_pm

    @pytest.mark.asyncio
    async def test_set_default_payment_method_not_found(self, service, mock_db):
        """Verify error raised when payment method not found."""
        mock_scalars = MagicMock()
        mock_scalars.__iter__ = lambda self: iter([])
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch.object(service, 'get_payment_method_by_id', return_value=None):
            with pytest.raises(ValueError, match="not found"):
                await service.set_default_payment_method(
                    mock_db, user_id=1, payment_method_id=999
                )

    @pytest.mark.asyncio
    async def test_set_default_payment_method_wrong_user(self, service, mock_db):
        """Verify error raised when payment method belongs to different user."""
        mock_scalars = MagicMock()
        mock_scalars.__iter__ = lambda self: iter([])
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_db.execute = AsyncMock(return_value=mock_result)

        # Payment method belongs to user 2
        target_pm = MagicMock()
        target_pm.user_id = 2

        with patch.object(service, 'get_payment_method_by_id', return_value=target_pm):
            with pytest.raises(ValueError, match="does not belong"):
                await service.set_default_payment_method(
                    mock_db, user_id=1, payment_method_id=1
                )


class TestDeletePaymentMethod:
    """Tests for delete_payment_method method."""

    @pytest.fixture
    def service(self):
        """Create BillingService instance."""
        from app.services.billing_service import BillingService
        return BillingService()

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        session = AsyncMock()
        session.delete = AsyncMock()
        session.flush = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_delete_payment_method_success(self, service, mock_db):
        """Verify payment method is deleted successfully."""
        target_pm = MagicMock()
        target_pm.user_id = 1

        with patch.object(service, 'get_payment_method_by_id', return_value=target_pm):
            await service.delete_payment_method(
                mock_db, payment_method_id=1, user_id=1
            )

        mock_db.delete.assert_called_once_with(target_pm)
        mock_db.flush.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_payment_method_not_found(self, service, mock_db):
        """Verify error raised when payment method not found."""
        with patch.object(service, 'get_payment_method_by_id', return_value=None):
            with pytest.raises(ValueError, match="not found"):
                await service.delete_payment_method(
                    mock_db, payment_method_id=999, user_id=1
                )

    @pytest.mark.asyncio
    async def test_delete_payment_method_wrong_user(self, service, mock_db):
        """Verify error raised when payment method belongs to different user."""
        target_pm = MagicMock()
        target_pm.user_id = 2

        with patch.object(service, 'get_payment_method_by_id', return_value=target_pm):
            with pytest.raises(ValueError, match="does not belong"):
                await service.delete_payment_method(
                    mock_db, payment_method_id=1, user_id=1
                )
