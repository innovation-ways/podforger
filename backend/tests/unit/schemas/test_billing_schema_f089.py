"""
Unit tests for F089 billing schemas.

Tests for subscription checkout request/response schemas (F089).
RED phase: Write tests first before implementation.
"""

import pytest
from pydantic import ValidationError


class TestSubscriptionCheckoutRequest:
    """Tests for SubscriptionCheckoutRequest schema (F089)."""

    def test_valid_request_monthly_billing(self):
        """Test valid checkout request with monthly billing."""
        from app.schemas.billing import SubscriptionCheckoutRequest

        request = SubscriptionCheckoutRequest(
            plan_id=2,
            billing_interval="month",
            success_url="http://localhost:3000/dashboard/settings/billing?success=true",
            cancel_url="http://localhost:3000/dashboard/upgrade?cancelled=true",
        )
        assert request.plan_id == 2
        assert request.billing_interval == "month"
        assert "localhost:3000" in str(request.success_url)
        assert "localhost:3000" in str(request.cancel_url)

    def test_valid_request_annual_billing(self):
        """Test valid checkout request with annual billing."""
        from app.schemas.billing import SubscriptionCheckoutRequest

        request = SubscriptionCheckoutRequest(
            plan_id=3,
            billing_interval="year",
            success_url="https://app.podforger.com/dashboard/settings/billing?success=true",
            cancel_url="https://app.podforger.com/dashboard/upgrade?cancelled=true",
        )
        assert request.plan_id == 3
        assert request.billing_interval == "year"

    def test_default_billing_interval_is_month(self):
        """Test that billing_interval defaults to 'month'."""
        from app.schemas.billing import SubscriptionCheckoutRequest

        request = SubscriptionCheckoutRequest(
            plan_id=2,
            success_url="http://localhost:3000/success",
            cancel_url="http://localhost:3000/cancel",
        )
        assert request.billing_interval == "month"

    def test_invalid_billing_interval_rejected(self):
        """Test that invalid billing interval is rejected."""
        from app.schemas.billing import SubscriptionCheckoutRequest

        with pytest.raises(ValidationError) as exc_info:
            SubscriptionCheckoutRequest(
                plan_id=2,
                billing_interval="weekly",  # Invalid
                success_url="http://localhost:3000/success",
                cancel_url="http://localhost:3000/cancel",
            )
        assert "billing_interval" in str(exc_info.value)

    def test_plan_id_must_be_positive(self):
        """Test that plan_id must be positive."""
        from app.schemas.billing import SubscriptionCheckoutRequest

        with pytest.raises(ValidationError) as exc_info:
            SubscriptionCheckoutRequest(
                plan_id=0,  # Invalid - must be > 0
                billing_interval="month",
                success_url="http://localhost:3000/success",
                cancel_url="http://localhost:3000/cancel",
            )
        assert "plan_id" in str(exc_info.value)

    def test_negative_plan_id_rejected(self):
        """Test that negative plan_id is rejected."""
        from app.schemas.billing import SubscriptionCheckoutRequest

        with pytest.raises(ValidationError) as exc_info:
            SubscriptionCheckoutRequest(
                plan_id=-1,  # Invalid - must be > 0
                billing_interval="month",
                success_url="http://localhost:3000/success",
                cancel_url="http://localhost:3000/cancel",
            )
        assert "plan_id" in str(exc_info.value)

    def test_success_url_must_be_valid(self):
        """Test that success_url must be a valid URL."""
        from app.schemas.billing import SubscriptionCheckoutRequest

        with pytest.raises(ValidationError) as exc_info:
            SubscriptionCheckoutRequest(
                plan_id=2,
                billing_interval="month",
                success_url="not-a-valid-url",  # Invalid
                cancel_url="http://localhost:3000/cancel",
            )
        assert "success_url" in str(exc_info.value)

    def test_cancel_url_must_be_valid(self):
        """Test that cancel_url must be a valid URL."""
        from app.schemas.billing import SubscriptionCheckoutRequest

        with pytest.raises(ValidationError) as exc_info:
            SubscriptionCheckoutRequest(
                plan_id=2,
                billing_interval="month",
                success_url="http://localhost:3000/success",
                cancel_url="invalid-url",  # Invalid
            )
        assert "cancel_url" in str(exc_info.value)

    def test_urls_with_query_params(self):
        """Test that URLs with query parameters are accepted."""
        from app.schemas.billing import SubscriptionCheckoutRequest

        request = SubscriptionCheckoutRequest(
            plan_id=2,
            billing_interval="month",
            success_url="http://localhost:3000/billing?success=true&session_id=123",
            cancel_url="http://localhost:3000/upgrade?cancelled=true&plan=pro",
        )
        assert "success=true" in str(request.success_url)
        assert "cancelled=true" in str(request.cancel_url)

    def test_json_serialization(self):
        """Test JSON serialization for API response."""
        from app.schemas.billing import SubscriptionCheckoutRequest

        request = SubscriptionCheckoutRequest(
            plan_id=2,
            billing_interval="month",
            success_url="http://localhost:3000/success",
            cancel_url="http://localhost:3000/cancel",
        )
        json_data = request.model_dump()
        assert json_data["plan_id"] == 2
        assert json_data["billing_interval"] == "month"


class TestSubscriptionCheckoutResponse:
    """Tests for SubscriptionCheckoutResponse schema (F089)."""

    def test_valid_response(self):
        """Test valid checkout response with Stripe URL."""
        from app.schemas.billing import SubscriptionCheckoutResponse

        response = SubscriptionCheckoutResponse(
            checkout_url="https://checkout.stripe.com/pay/cs_test_abc123",
            session_id="cs_test_abc123",
        )
        assert "stripe.com" in response.checkout_url
        assert response.session_id == "cs_test_abc123"

    def test_checkout_url_required(self):
        """Test that checkout_url is required."""
        from app.schemas.billing import SubscriptionCheckoutResponse

        with pytest.raises(ValidationError) as exc_info:
            SubscriptionCheckoutResponse(
                session_id="cs_test_abc123",
            )  # Missing checkout_url
        assert "checkout_url" in str(exc_info.value)

    def test_session_id_required(self):
        """Test that session_id is required."""
        from app.schemas.billing import SubscriptionCheckoutResponse

        with pytest.raises(ValidationError) as exc_info:
            SubscriptionCheckoutResponse(
                checkout_url="https://checkout.stripe.com/pay/cs_test",
            )  # Missing session_id
        assert "session_id" in str(exc_info.value)

    def test_json_serialization(self):
        """Test JSON serialization for API response."""
        from app.schemas.billing import SubscriptionCheckoutResponse

        response = SubscriptionCheckoutResponse(
            checkout_url="https://checkout.stripe.com/pay/cs_test_xyz",
            session_id="cs_test_xyz",
        )
        json_data = response.model_dump()
        assert json_data["checkout_url"] == "https://checkout.stripe.com/pay/cs_test_xyz"
        assert json_data["session_id"] == "cs_test_xyz"

    def test_live_mode_url(self):
        """Test with live mode Stripe URL."""
        from app.schemas.billing import SubscriptionCheckoutResponse

        response = SubscriptionCheckoutResponse(
            checkout_url="https://checkout.stripe.com/c/pay/cs_live_abc123",
            session_id="cs_live_abc123",
        )
        assert "cs_live" in response.session_id
