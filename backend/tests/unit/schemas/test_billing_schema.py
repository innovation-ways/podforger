"""
Unit tests for billing Pydantic schemas.

Tests validation, serialization, and field constraints for F047 Stripe integration.
"""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas.billing import (
    SubscriptionPlanResponse,
    SubscriptionPlanListResponse,
    TierConfigurationBase,
    TierConfigurationCreate,
    TierConfigurationUpdate,
    TierConfigurationResponse,
    TierConfigurationListResponse,
    UserTierResponse,
    UserTierFeaturesResponse,
    SubscriptionResponse,
    SubscriptionCreateRequest,
    SubscriptionCreateResponse,
    SubscriptionCancelRequest,
    SubscriptionCancelResponse,
    SubscriptionReactivateResponse,
    PaymentMethodResponse,
    PaymentMethodListResponse,
    PaymentMethodAddRequest,
    PaymentMethodAddResponse,
    PaymentMethodSetDefaultResponse,
    InvoiceResponse,
    InvoiceListResponse,
    MinutePurchaseRequest,
    MinutePurchaseResponse,
    UsageRecordResponse,
    UsageSummaryResponse,
    PortalSessionRequest,
    PortalSessionResponse,
    StripeWebhookEventResponse,
    RefundRequest,
    RefundResponse,
    SubscriptionAdjustmentRequest,
    SubscriptionAdjustmentResponse,
    StripeErrorResponse,
    # F084: Minute Package schemas
    MinutePackageResponse,
    MinutePackageListResponse,
    PackageCheckoutRequest,
    PackageCheckoutResponse,
)


class TestSubscriptionPlanResponse:
    """Tests for SubscriptionPlanResponse schema."""

    def test_valid_plan_response(self):
        """Test creating subscription plan response with valid data."""
        plan = SubscriptionPlanResponse(
            plan_id=1,
            name="pro",
            display_name="Pro Plan",
            description="Professional tier with more features",
            price_cents=1000,
            currency="USD",
            monthly_minutes=240,
            is_active=True,
        )

        assert plan.plan_id == 1
        assert plan.name == "pro"
        assert plan.display_name == "Pro Plan"
        assert plan.price_cents == 1000
        assert plan.currency == "USD"
        assert plan.monthly_minutes == 240
        assert plan.is_active is True

    def test_plan_response_nullable_description(self):
        """Test subscription plan with null description."""
        plan = SubscriptionPlanResponse(
            plan_id=1,
            name="free",
            display_name="Free Plan",
            description=None,
            price_cents=0,
            currency="USD",
            monthly_minutes=30,
            is_active=True,
        )

        assert plan.description is None

    def test_plan_response_from_attributes(self):
        """Test creating plan response from ORM model attributes."""

        class MockPlan:
            plan_id = 1
            name = "pro"
            display_name = "Pro Plan"
            description = "Test"
            price_cents = 1000
            currency = "USD"
            monthly_minutes = 240
            is_active = True

        plan = SubscriptionPlanResponse.model_validate(MockPlan())
        assert plan.plan_id == 1


class TestSubscriptionPlanListResponse:
    """Tests for SubscriptionPlanListResponse schema."""

    def test_plan_list_response(self):
        """Test creating plan list response."""
        plan = SubscriptionPlanResponse(
            plan_id=1,
            name="pro",
            display_name="Pro",
            description=None,
            price_cents=1000,
            currency="USD",
            monthly_minutes=240,
            is_active=True,
        )

        response = SubscriptionPlanListResponse(plans=[plan])
        assert len(response.plans) == 1
        assert response.plans[0].name == "pro"

    def test_empty_plan_list(self):
        """Test empty plan list."""
        response = SubscriptionPlanListResponse(plans=[])
        assert len(response.plans) == 0


class TestTierConfigurationBase:
    """Tests for TierConfigurationBase schema."""

    def test_valid_tier_configuration(self):
        """Test creating tier configuration with valid data."""
        tier = TierConfigurationBase(
            tier_name="PRO",  # Should be lowercased by validator
            display_name="Pro Tier",
            description="Professional tier",
            monthly_minutes_quota=240,
            max_podcasts=None,
            max_episode_duration_minutes=60,
            retention_days=90,
            can_publish_publicly=True,
            has_analytics=True,
            has_youtube_integration=False,
            has_rss_feeds=False,
            is_active=True,
            sort_order=1,
        )

        assert tier.tier_name == "pro"  # Lowercased
        assert tier.display_name == "Pro Tier"
        assert tier.monthly_minutes_quota == 240
        assert tier.max_podcasts is None  # Unlimited

    def test_tier_name_lowercased(self):
        """Test that tier_name is automatically lowercased."""
        tier = TierConfigurationBase(
            tier_name="PREMIUM",
            display_name="Premium",
            monthly_minutes_quota=500,
            max_episode_duration_minutes=120,
            retention_days=180,
        )

        assert tier.tier_name == "premium"

    def test_tier_name_validation_min_length(self):
        """Test tier_name minimum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            TierConfigurationBase(
                tier_name="",
                display_name="Test",
                monthly_minutes_quota=30,
                max_episode_duration_minutes=10,
                retention_days=30,
            )

        errors = exc_info.value.errors()
        assert any("tier_name" in str(err["loc"]) for err in errors)

    def test_tier_name_validation_max_length(self):
        """Test tier_name maximum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            TierConfigurationBase(
                tier_name="a" * 51,
                display_name="Test",
                monthly_minutes_quota=30,
                max_episode_duration_minutes=10,
                retention_days=30,
            )

        errors = exc_info.value.errors()
        assert any("tier_name" in str(err["loc"]) for err in errors)

    def test_monthly_minutes_quota_minimum(self):
        """Test monthly_minutes_quota cannot be negative."""
        with pytest.raises(ValidationError) as exc_info:
            TierConfigurationBase(
                tier_name="test",
                display_name="Test",
                monthly_minutes_quota=-1,
                max_episode_duration_minutes=10,
                retention_days=30,
            )

        errors = exc_info.value.errors()
        assert any("monthly_minutes_quota" in str(err["loc"]) for err in errors)

    def test_max_podcasts_minimum(self):
        """Test max_podcasts must be at least 1 if provided."""
        with pytest.raises(ValidationError) as exc_info:
            TierConfigurationBase(
                tier_name="test",
                display_name="Test",
                monthly_minutes_quota=30,
                max_podcasts=0,
                max_episode_duration_minutes=10,
                retention_days=30,
            )

        errors = exc_info.value.errors()
        assert any("max_podcasts" in str(err["loc"]) for err in errors)

    def test_retention_days_minimum(self):
        """Test retention_days must be at least 1."""
        with pytest.raises(ValidationError) as exc_info:
            TierConfigurationBase(
                tier_name="test",
                display_name="Test",
                monthly_minutes_quota=30,
                max_episode_duration_minutes=10,
                retention_days=0,
            )

        errors = exc_info.value.errors()
        assert any("retention_days" in str(err["loc"]) for err in errors)

    def test_default_values(self):
        """Test default values for optional fields."""
        tier = TierConfigurationBase(
            tier_name="test",
            display_name="Test",
            monthly_minutes_quota=30,
            max_episode_duration_minutes=10,
            retention_days=30,
        )

        assert tier.can_publish_publicly is False
        assert tier.has_analytics is False
        assert tier.has_youtube_integration is False
        assert tier.has_rss_feeds is False
        assert tier.is_active is True
        assert tier.sort_order == 0


class TestTierConfigurationCreate:
    """Tests for TierConfigurationCreate schema."""

    def test_tier_create_inherits_base(self):
        """Test that TierConfigurationCreate inherits from base."""
        tier = TierConfigurationCreate(
            tier_name="pro",
            display_name="Pro",
            monthly_minutes_quota=240,
            max_episode_duration_minutes=60,
            retention_days=90,
        )

        assert tier.tier_name == "pro"


class TestTierConfigurationUpdate:
    """Tests for TierConfigurationUpdate schema."""

    def test_update_all_fields_optional(self):
        """Test that all fields are optional for update."""
        update = TierConfigurationUpdate()

        assert update.tier_name is None
        assert update.display_name is None
        assert update.monthly_minutes_quota is None

    def test_update_partial_fields(self):
        """Test partial update with some fields."""
        update = TierConfigurationUpdate(
            tier_name="PREMIUM",  # Should be lowercased
            monthly_minutes_quota=500,
        )

        assert update.tier_name == "premium"
        assert update.monthly_minutes_quota == 500
        assert update.display_name is None

    def test_update_tier_name_lowercased(self):
        """Test that tier_name is lowercased on update."""
        update = TierConfigurationUpdate(tier_name="ENTERPRISE")
        assert update.tier_name == "enterprise"

    def test_update_tier_name_none_allowed(self):
        """Test that None tier_name is allowed."""
        update = TierConfigurationUpdate(tier_name=None)
        assert update.tier_name is None


class TestTierConfigurationResponse:
    """Tests for TierConfigurationResponse schema."""

    def test_response_with_all_fields(self):
        """Test tier response with all fields."""
        now = datetime.now(timezone.utc)
        response = TierConfigurationResponse(
            id=1,
            tier_name="pro",
            display_name="Pro",
            monthly_minutes_quota=240,
            max_episode_duration_minutes=60,
            retention_days=90,
            created_at=now,
            updated_at=now,
        )

        assert response.id == 1
        assert response.tier_name == "pro"
        assert response.created_at == now


class TestUserTierResponse:
    """Tests for UserTierResponse schema."""

    def test_user_tier_response(self):
        """Test user tier response schema."""
        response = UserTierResponse(
            tier_name="pro",
            display_name="Pro",
            monthly_minutes_quota=240,
            max_podcasts=None,
            max_episode_duration_minutes=60,
            retention_days=90,
            can_publish_publicly=True,
            has_analytics=True,
            has_youtube_integration=False,
            has_rss_feeds=False,
        )

        assert response.tier_name == "pro"
        assert response.max_podcasts is None


class TestUserTierFeaturesResponse:
    """Tests for UserTierFeaturesResponse schema."""

    def test_user_tier_features_response(self):
        """Test user tier features response."""
        response = UserTierFeaturesResponse(
            tier="pro",
            features={
                "can_publish_publicly": True,
                "has_analytics": True,
            },
            quotas={
                "monthly_minutes": 240,
                "max_podcasts": None,
            },
        )

        assert response.tier == "pro"
        assert response.features["can_publish_publicly"] is True
        assert response.quotas["max_podcasts"] is None


class TestSubscriptionCreateRequest:
    """Tests for SubscriptionCreateRequest schema."""

    def test_valid_subscription_create(self):
        """Test creating subscription with valid data."""
        request = SubscriptionCreateRequest(
            plan_id=1,
            payment_method_id="pm_1234567890abcdef",
        )

        assert request.plan_id == 1
        assert request.payment_method_id == "pm_1234567890abcdef"

    def test_invalid_payment_method_id_format(self):
        """Test that invalid payment method ID format is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            SubscriptionCreateRequest(
                plan_id=1,
                payment_method_id="invalid_pm_id",
            )

        errors = exc_info.value.errors()
        assert any("payment_method_id" in str(err["loc"]) for err in errors)

    def test_payment_method_must_start_with_pm(self):
        """Test payment method ID must start with 'pm_'."""
        with pytest.raises(ValidationError) as exc_info:
            SubscriptionCreateRequest(
                plan_id=1,
                payment_method_id="card_1234567890",
            )

        errors = exc_info.value.errors()
        assert len(errors) > 0


class TestSubscriptionResponse:
    """Tests for SubscriptionResponse schema."""

    def test_subscription_response_full(self):
        """Test full subscription response."""
        now = datetime.now(timezone.utc)
        plan = SubscriptionPlanResponse(
            plan_id=1,
            name="pro",
            display_name="Pro",
            price_cents=1000,
            currency="USD",
            monthly_minutes=240,
            is_active=True,
        )

        response = SubscriptionResponse(
            subscription_id=1,
            user_id=100,
            plan=plan,
            status="active",
            tier="pro",
            current_period_start=now,
            current_period_end=now,
            cancel_at_period_end=False,
            canceled_at=None,
            effective_price_cents=1000,
            stripe_subscription_id="sub_1234567890",
            created_at=now,
        )

        assert response.subscription_id == 1
        assert response.plan.name == "pro"
        assert response.status == "active"


class TestSubscriptionCancelRequest:
    """Tests for SubscriptionCancelRequest schema."""

    def test_cancel_with_reason(self):
        """Test cancellation with reason."""
        request = SubscriptionCancelRequest(reason="Too expensive")
        assert request.reason == "Too expensive"

    def test_cancel_without_reason(self):
        """Test cancellation without reason."""
        request = SubscriptionCancelRequest()
        assert request.reason is None


class TestSubscriptionCancelResponse:
    """Tests for SubscriptionCancelResponse schema."""

    def test_cancel_response(self):
        """Test cancel response schema."""
        now = datetime.now(timezone.utc)
        response = SubscriptionCancelResponse(
            subscription_id=1,
            status="canceled",
            cancel_at_period_end=True,
            canceled_at=now,
            access_until=now,
        )

        assert response.subscription_id == 1
        assert response.cancel_at_period_end is True


class TestPaymentMethodAddRequest:
    """Tests for PaymentMethodAddRequest schema."""

    def test_valid_payment_method_add(self):
        """Test adding valid payment method."""
        request = PaymentMethodAddRequest(
            stripe_payment_method_id="pm_1234567890abcdef",
        )

        assert request.stripe_payment_method_id == "pm_1234567890abcdef"

    def test_invalid_payment_method_format(self):
        """Test invalid payment method format rejected."""
        with pytest.raises(ValidationError) as exc_info:
            PaymentMethodAddRequest(
                stripe_payment_method_id="invalid_id",
            )

        errors = exc_info.value.errors()
        assert len(errors) > 0


class TestPaymentMethodResponse:
    """Tests for PaymentMethodResponse schema."""

    def test_payment_method_response(self):
        """Test payment method response."""
        now = datetime.now(timezone.utc)
        response = PaymentMethodResponse(
            payment_method_id=1,
            payment_type="card",
            card_brand="visa",
            card_last4="4242",
            card_exp_month=12,
            card_exp_year=2025,
            is_default=True,
            created_at=now,
        )

        assert response.payment_method_id == 1
        assert response.card_brand == "visa"
        assert response.card_last4 == "4242"


class TestInvoiceResponse:
    """Tests for InvoiceResponse schema."""

    def test_invoice_response(self):
        """Test invoice response schema."""
        now = datetime.now(timezone.utc)
        response = InvoiceResponse(
            invoice_id=1,
            stripe_invoice_id="in_1234567890",
            invoice_type="subscription",
            amount_total_cents=1000,
            amount_subtotal_cents=900,
            amount_tax_cents=100,
            currency="USD",
            status="paid",
            period_start=now,
            period_end=now,
            paid_at=now,
            created_at=now,
        )

        assert response.invoice_id == 1
        assert response.amount_total_cents == 1000


class TestInvoiceListResponse:
    """Tests for InvoiceListResponse schema."""

    def test_invoice_list_response(self):
        """Test invoice list response."""
        response = InvoiceListResponse(
            invoices=[],
            total=0,
            limit=20,
            offset=0,
        )

        assert response.total == 0
        assert response.limit == 20


class TestMinutePurchaseRequest:
    """Tests for MinutePurchaseRequest schema."""

    def test_valid_minute_purchase(self):
        """Test valid minute purchase request."""
        request = MinutePurchaseRequest(
            minutes=30,
            payment_method_id="pm_1234567890",
        )

        assert request.minutes == 30

    def test_minutes_minimum_10(self):
        """Test that minutes must be at least 10."""
        with pytest.raises(ValidationError) as exc_info:
            MinutePurchaseRequest(
                minutes=5,
                payment_method_id="pm_1234567890",
            )

        errors = exc_info.value.errors()
        assert any("minutes" in str(err["loc"]) for err in errors)

    def test_payment_method_validation(self):
        """Test payment method format validation."""
        with pytest.raises(ValidationError):
            MinutePurchaseRequest(
                minutes=30,
                payment_method_id="invalid",
            )


class TestMinutePurchaseResponse:
    """Tests for MinutePurchaseResponse schema."""

    def test_minute_purchase_response(self):
        """Test minute purchase response."""
        now = datetime.now(timezone.utc)
        response = MinutePurchaseResponse(
            usage_record_id=1,
            minutes=30,
            amount_cents=500,
            expires_at=now,
            invoice_id=1,
            stripe_invoice_id="in_1234567890",
        )

        assert response.minutes == 30
        assert response.amount_cents == 500


class TestUsageRecordResponse:
    """Tests for UsageRecordResponse schema."""

    def test_usage_record_response(self):
        """Test usage record response."""
        now = datetime.now(timezone.utc)
        response = UsageRecordResponse(
            usage_record_id=1,
            record_type="purchase",
            minutes=30,
            description="A la carte purchase",
            expires_at=now,
            created_at=now,
        )

        assert response.record_type == "purchase"
        assert response.minutes == 30


class TestUsageSummaryResponse:
    """Tests for UsageSummaryResponse schema."""

    def test_usage_summary_response(self):
        """Test usage summary response."""
        now = datetime.now(timezone.utc)
        response = UsageSummaryResponse(
            monthly_quota_minutes=240,
            purchased_minutes=30,
            consumed_minutes=100,
            total_available_minutes=170,
            current_period_start=now,
            current_period_end=now,
        )

        assert response.monthly_quota_minutes == 240
        assert response.total_available_minutes == 170


class TestPortalSessionRequest:
    """Tests for PortalSessionRequest schema."""

    def test_portal_session_request(self):
        """Test portal session request."""
        request = PortalSessionRequest(
            return_url="https://example.com/settings",
        )

        assert request.return_url == "https://example.com/settings"


class TestPortalSessionResponse:
    """Tests for PortalSessionResponse schema."""

    def test_portal_session_response(self):
        """Test portal session response."""
        response = PortalSessionResponse(
            url="https://billing.stripe.com/session/xyz",
        )

        assert response.url.startswith("https://")


class TestStripeWebhookEventResponse:
    """Tests for StripeWebhookEventResponse schema."""

    def test_webhook_event_response(self):
        """Test webhook event response."""
        now = datetime.now(timezone.utc)
        response = StripeWebhookEventResponse(
            webhook_event_id=1,
            stripe_event_id="evt_1234567890",
            event_type="invoice.paid",
            api_version="2023-10-16",
            processed=True,
            processing_error=None,
            processed_at=now,
            received_at=now,
        )

        assert response.event_type == "invoice.paid"
        assert response.processed is True


class TestRefundRequest:
    """Tests for RefundRequest schema."""

    def test_refund_request(self):
        """Test refund request."""
        request = RefundRequest(
            user_id=1,
            invoice_id=1,
            reason="Customer complaint",
        )

        assert request.user_id == 1
        assert request.reason == "Customer complaint"


class TestRefundResponse:
    """Tests for RefundResponse schema."""

    def test_refund_response(self):
        """Test refund response."""
        response = RefundResponse(
            refund_id="re_1234567890",
            amount_cents=1000,
            status="succeeded",
        )

        assert response.refund_id == "re_1234567890"


class TestSubscriptionAdjustmentRequest:
    """Tests for SubscriptionAdjustmentRequest schema."""

    def test_subscription_adjustment_request(self):
        """Test subscription adjustment request."""
        request = SubscriptionAdjustmentRequest(
            user_id=1,
            action="upgrade",
            plan_id=2,
            reason="Customer requested upgrade",
        )

        assert request.action == "upgrade"
        assert request.plan_id == 2


class TestSubscriptionAdjustmentResponse:
    """Tests for SubscriptionAdjustmentResponse schema."""

    def test_subscription_adjustment_response(self):
        """Test subscription adjustment response."""
        response = SubscriptionAdjustmentResponse(
            subscription_id=1,
            status="active",
            tier="pro",
            message="Subscription upgraded successfully",
        )

        assert response.tier == "pro"


class TestStripeErrorResponse:
    """Tests for StripeErrorResponse schema."""

    def test_stripe_error_response(self):
        """Test stripe error response."""
        response = StripeErrorResponse(
            detail="Payment failed",
            error_code="card_declined",
            stripe_error={"type": "card_error"},
        )

        assert response.detail == "Payment failed"
        assert response.error_code == "card_declined"

    def test_stripe_error_minimal(self):
        """Test stripe error with minimal fields."""
        response = StripeErrorResponse(detail="An error occurred")

        assert response.detail == "An error occurred"
        assert response.error_code is None
        assert response.stripe_error is None


# ===================================================================
# F084: Minute Package Schema Tests
# ===================================================================


class TestMinutePackageResponse:
    """Tests for MinutePackageResponse schema (F084)."""

    def test_valid_minute_package_response(self):
        """Test creating minute package response with valid data."""
        response = MinutePackageResponse(
            package_id=1,
            name="starter",
            display_name="30 Minutes",
            description="Try it out",
            minutes=30,
            price_cents=1500,
            price_display="$15.00",
            currency="usd",
            savings_percent=None,
            is_popular=False,
            expires_months=12,
            sort_order=1,
        )

        assert response.package_id == 1
        assert response.name == "starter"
        assert response.display_name == "30 Minutes"
        assert response.minutes == 30
        assert response.price_cents == 1500
        assert response.price_display == "$15.00"

    def test_minute_package_with_savings(self):
        """Test minute package with savings percent."""
        response = MinutePackageResponse(
            package_id=2,
            name="standard",
            display_name="100 Minutes",
            description="Most popular",
            minutes=100,
            price_cents=4000,
            price_display="$40.00",
            currency="usd",
            savings_percent=20,
            is_popular=True,
            expires_months=12,
            sort_order=2,
        )

        assert response.savings_percent == 20
        assert response.is_popular is True

    def test_minute_package_nullable_description(self):
        """Test minute package with null description."""
        response = MinutePackageResponse(
            package_id=1,
            name="starter",
            display_name="30 Minutes",
            description=None,
            minutes=30,
            price_cents=1500,
            price_display="$15.00",
            currency="usd",
            savings_percent=None,
            is_popular=False,
            expires_months=12,
            sort_order=1,
        )

        assert response.description is None

    def test_minute_package_from_attributes(self):
        """Test creating response from ORM model attributes."""

        class MockPackage:
            package_id = 1
            name = "starter"
            display_name = "30 Minutes"
            description = None
            minutes = 30
            price_cents = 1500
            price_display = "$15.00"
            currency = "usd"
            savings_percent = None
            is_popular = False
            expires_months = 12
            sort_order = 1

        response = MinutePackageResponse.model_validate(MockPackage())
        assert response.package_id == 1
        assert response.name == "starter"

    def test_minute_package_bulk(self):
        """Test bulk package with high savings."""
        response = MinutePackageResponse(
            package_id=3,
            name="bulk",
            display_name="250 Minutes",
            description="Best value",
            minutes=250,
            price_cents=8750,
            price_display="$87.50",
            currency="usd",
            savings_percent=30,
            is_popular=False,
            expires_months=12,
            sort_order=3,
        )

        assert response.minutes == 250
        assert response.savings_percent == 30


class TestMinutePackageListResponse:
    """Tests for MinutePackageListResponse schema (F084)."""

    def test_minute_package_list_response(self):
        """Test creating package list response."""
        package = MinutePackageResponse(
            package_id=1,
            name="starter",
            display_name="30 Minutes",
            description=None,
            minutes=30,
            price_cents=1500,
            price_display="$15.00",
            currency="usd",
            savings_percent=None,
            is_popular=False,
            expires_months=12,
            sort_order=1,
        )

        response = MinutePackageListResponse(packages=[package])
        assert len(response.packages) == 1
        assert response.packages[0].name == "starter"

    def test_empty_package_list(self):
        """Test empty package list."""
        response = MinutePackageListResponse(packages=[])
        assert len(response.packages) == 0

    def test_multiple_packages(self):
        """Test list with multiple packages."""
        packages = [
            MinutePackageResponse(
                package_id=i,
                name=f"pkg_{i}",
                display_name=f"Package {i}",
                description=None,
                minutes=i * 10,
                price_cents=i * 500,
                price_display=f"${i * 5}.00",
                currency="usd",
                savings_percent=None,
                is_popular=False,
                expires_months=12,
                sort_order=i,
            )
            for i in range(1, 4)
        ]

        response = MinutePackageListResponse(packages=packages)
        assert len(response.packages) == 3


class TestPackageCheckoutRequest:
    """Tests for PackageCheckoutRequest schema (F084)."""

    def test_valid_checkout_request(self):
        """Test valid checkout request."""
        request = PackageCheckoutRequest(
            success_url="https://example.com/success",
            cancel_url="https://example.com/cancel",
        )

        assert request.success_url == "https://example.com/success"
        assert request.cancel_url == "https://example.com/cancel"

    def test_checkout_request_with_query_params(self):
        """Test checkout request URLs with query parameters."""
        request = PackageCheckoutRequest(
            success_url="https://example.com/success?session_id={CHECKOUT_SESSION_ID}",
            cancel_url="https://example.com/cancel?reason=user_cancelled",
        )

        assert "session_id" in request.success_url
        assert "reason" in request.cancel_url

    def test_checkout_request_missing_success_url(self):
        """Test checkout request requires success_url."""
        with pytest.raises(ValidationError) as exc_info:
            PackageCheckoutRequest(
                cancel_url="https://example.com/cancel",
            )

        errors = exc_info.value.errors()
        assert any("success_url" in str(err["loc"]) for err in errors)

    def test_checkout_request_missing_cancel_url(self):
        """Test checkout request requires cancel_url."""
        with pytest.raises(ValidationError) as exc_info:
            PackageCheckoutRequest(
                success_url="https://example.com/success",
            )

        errors = exc_info.value.errors()
        assert any("cancel_url" in str(err["loc"]) for err in errors)


class TestPackageCheckoutResponse:
    """Tests for PackageCheckoutResponse schema (F084)."""

    def test_valid_checkout_response(self):
        """Test valid checkout response."""
        response = PackageCheckoutResponse(
            checkout_url="https://checkout.stripe.com/c/pay/cs_test_123",
            session_id="cs_test_123abc456",
        )

        assert response.checkout_url.startswith("https://")
        assert response.session_id.startswith("cs_")

    def test_checkout_response_session_id(self):
        """Test checkout response session ID format."""
        response = PackageCheckoutResponse(
            checkout_url="https://checkout.stripe.com/session/xyz",
            session_id="cs_live_abc123def456",
        )

        assert response.session_id == "cs_live_abc123def456"

    def test_checkout_response_missing_url(self):
        """Test checkout response requires checkout_url."""
        with pytest.raises(ValidationError) as exc_info:
            PackageCheckoutResponse(
                session_id="cs_test_123",
            )

        errors = exc_info.value.errors()
        assert any("checkout_url" in str(err["loc"]) for err in errors)

    def test_checkout_response_missing_session_id(self):
        """Test checkout response requires session_id."""
        with pytest.raises(ValidationError) as exc_info:
            PackageCheckoutResponse(
                checkout_url="https://checkout.stripe.com/c/pay/cs_test_123",
            )

        errors = exc_info.value.errors()
        assert any("session_id" in str(err["loc"]) for err in errors)
