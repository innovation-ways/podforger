"""Unit tests for Admin __init__ schemas (Grant Pro, Extend Subscription)."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.admin import (
    GrantProRequest,
    GrantProResponse,
    ExtendSubscriptionRequest,
    ExtendSubscriptionResponse,
)


class TestGrantProRequest:
    """Tests for GrantProRequest schema."""

    def test_valid_request(self):
        """Test valid grant pro request."""
        request = GrantProRequest(
            duration_months=3,
            reason="Early adopter reward",
        )
        assert request.duration_months == 3
        assert request.reason == "Early adopter reward"

    def test_duration_minimum(self):
        """Test duration minimum is 1."""
        with pytest.raises(ValidationError):
            GrantProRequest(duration_months=0, reason="Test")

    def test_duration_maximum(self):
        """Test duration maximum is 12."""
        with pytest.raises(ValidationError):
            GrantProRequest(duration_months=13, reason="Test")

    def test_valid_duration_range(self):
        """Test valid duration values."""
        for months in [1, 6, 12]:
            request = GrantProRequest(duration_months=months, reason="Test")
            assert request.duration_months == months

    def test_reason_required(self):
        """Test reason is required."""
        with pytest.raises(ValidationError):
            GrantProRequest(duration_months=1)

    def test_reason_min_length(self):
        """Test reason minimum length."""
        with pytest.raises(ValidationError):
            GrantProRequest(duration_months=1, reason="")

    def test_reason_max_length(self):
        """Test reason maximum length."""
        with pytest.raises(ValidationError):
            GrantProRequest(duration_months=1, reason="A" * 501)


class TestGrantProResponse:
    """Tests for GrantProResponse schema."""

    def test_valid_response(self):
        """Test valid grant pro response."""
        now = datetime.now()
        response = GrantProResponse(
            subscription_id=1,
            user_id=42,
            tier="pro",
            granted_until=now,
            reason="Early adopter reward",
        )
        assert response.subscription_id == 1
        assert response.user_id == 42
        assert response.tier == "pro"
        assert response.granted_until == now


class TestExtendSubscriptionRequest:
    """Tests for ExtendSubscriptionRequest schema."""

    def test_valid_request(self):
        """Test valid extend subscription request."""
        request = ExtendSubscriptionRequest(extend_months=6)
        assert request.extend_months == 6

    def test_extend_months_minimum(self):
        """Test extend_months minimum is 1."""
        with pytest.raises(ValidationError):
            ExtendSubscriptionRequest(extend_months=0)

    def test_extend_months_maximum(self):
        """Test extend_months maximum is 12."""
        with pytest.raises(ValidationError):
            ExtendSubscriptionRequest(extend_months=13)

    def test_valid_extension_range(self):
        """Test valid extension values."""
        for months in [1, 6, 12]:
            request = ExtendSubscriptionRequest(extend_months=months)
            assert request.extend_months == months


class TestExtendSubscriptionResponse:
    """Tests for ExtendSubscriptionResponse schema."""

    def test_valid_response(self):
        """Test valid extend subscription response."""
        now = datetime.now()
        response = ExtendSubscriptionResponse(
            subscription_id=1,
            new_period_end=now,
            extended_months=3,
        )
        assert response.subscription_id == 1
        assert response.new_period_end == now
        assert response.extended_months == 3
