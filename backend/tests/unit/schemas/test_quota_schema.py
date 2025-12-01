"""
Unit tests for Quota API schemas (F049).

Tests validation and serialization for quota-related request/response schemas.
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.quota import (
    QuotaCheckResponse,
    BillingPeriodInfo,
    UsageSummaryResponse,
    ManualGrantRequest,
    ManualGrantResponse,
    TopConsumer,
    UsageAnalyticsResponse,
    ConsumptionHistoryRecord,
    ConsumptionHistoryResponse,
    QuotaBalanceResponse,
    ExpiringMinute,
    ExpiringMinutesResponse,
)


class TestQuotaCheckResponse:
    """Tests for QuotaCheckResponse schema."""

    def test_valid_allowed_response(self):
        """Test quota check when generation is allowed."""
        response = QuotaCheckResponse(
            allowed=True,
            will_use_alacarte=False,
            remaining_monthly_minutes=120,
            remaining_alacarte_minutes=0,
            reason=None,
        )
        assert response.allowed is True
        assert response.will_use_alacarte is False
        assert response.remaining_monthly_minutes == 120

    def test_valid_blocked_response(self):
        """Test quota check when generation is blocked."""
        response = QuotaCheckResponse(
            allowed=False,
            will_use_alacarte=False,
            remaining_monthly_minutes=0,
            remaining_alacarte_minutes=0,
            reason="Monthly quota exhausted",
        )
        assert response.allowed is False
        assert response.reason == "Monthly quota exhausted"

    def test_alacarte_fallback(self):
        """Test quota check using a la carte minutes."""
        response = QuotaCheckResponse(
            allowed=True,
            will_use_alacarte=True,
            remaining_monthly_minutes=0,
            remaining_alacarte_minutes=60,
            reason=None,
        )
        assert response.will_use_alacarte is True
        assert response.remaining_alacarte_minutes == 60

    def test_optional_reason(self):
        """Test that reason is optional."""
        response = QuotaCheckResponse(
            allowed=True,
            will_use_alacarte=False,
            remaining_monthly_minutes=100,
            remaining_alacarte_minutes=0,
        )
        assert response.reason is None


class TestBillingPeriodInfo:
    """Tests for BillingPeriodInfo schema."""

    def test_valid_billing_period(self):
        """Test creating valid billing period."""
        period = BillingPeriodInfo(
            start=datetime(2025, 11, 1, 0, 0, 0),
            end=datetime(2025, 12, 1, 0, 0, 0),
        )
        assert period.start.month == 11
        assert period.end.month == 12

    def test_required_fields(self):
        """Test that both start and end are required."""
        with pytest.raises(ValidationError):
            BillingPeriodInfo(start=datetime.now())

        with pytest.raises(ValidationError):
            BillingPeriodInfo(end=datetime.now())


class TestUsageSummaryResponse:
    """Tests for UsageSummaryResponse schema."""

    def test_valid_response(self):
        """Test creating valid usage summary."""
        period = BillingPeriodInfo(
            start=datetime(2025, 11, 1),
            end=datetime(2025, 12, 1),
        )
        response = UsageSummaryResponse(
            tier="pro",
            monthly_quota=240,
            monthly_used=120,
            monthly_remaining=120,
            alacarte_balance=60,
            total_available=180,
            billing_period=period,
            percentage_used=50.0,
        )
        assert response.tier == "pro"
        assert response.monthly_quota == 240
        assert response.percentage_used == 50.0

    def test_zero_usage(self):
        """Test with zero usage."""
        period = BillingPeriodInfo(
            start=datetime(2025, 11, 1),
            end=datetime(2025, 12, 1),
        )
        response = UsageSummaryResponse(
            tier="free",
            monthly_quota=60,
            monthly_used=0,
            monthly_remaining=60,
            alacarte_balance=0,
            total_available=60,
            billing_period=period,
            percentage_used=0.0,
        )
        assert response.monthly_used == 0
        assert response.percentage_used == 0.0

    def test_full_usage(self):
        """Test with full quota usage."""
        period = BillingPeriodInfo(
            start=datetime(2025, 11, 1),
            end=datetime(2025, 12, 1),
        )
        response = UsageSummaryResponse(
            tier="pro",
            monthly_quota=240,
            monthly_used=240,
            monthly_remaining=0,
            alacarte_balance=0,
            total_available=0,
            billing_period=period,
            percentage_used=100.0,
        )
        assert response.monthly_remaining == 0
        assert response.percentage_used == 100.0


class TestManualGrantRequest:
    """Tests for ManualGrantRequest schema."""

    def test_valid_request(self):
        """Test valid manual grant request."""
        request = ManualGrantRequest(
            minutes=60,
            reason="Compensation for TTS downtime on 2025-11-15",
            expires_at=None,
        )
        assert request.minutes == 60
        assert request.expires_at is None

    def test_with_expiration(self):
        """Test request with expiration date."""
        request = ManualGrantRequest(
            minutes=30,
            reason="Promotional bonus - valid for 30 days",
            expires_at=datetime(2025, 12, 15, 0, 0, 0),
        )
        assert request.expires_at is not None
        assert request.expires_at.month == 12

    def test_minutes_validation_min(self):
        """Test minimum minutes validation."""
        with pytest.raises(ValidationError):
            ManualGrantRequest(minutes=0, reason="Test reason 12345")

    def test_minutes_validation_max(self):
        """Test maximum minutes validation."""
        with pytest.raises(ValidationError):
            ManualGrantRequest(minutes=10001, reason="Test reason 12345")

    def test_minutes_boundary_values(self):
        """Test boundary values for minutes."""
        request_min = ManualGrantRequest(minutes=1, reason="Minimum grant test")
        assert request_min.minutes == 1

        request_max = ManualGrantRequest(minutes=10000, reason="Maximum grant test")
        assert request_max.minutes == 10000

    def test_reason_validation_min_length(self):
        """Test reason minimum length."""
        with pytest.raises(ValidationError):
            ManualGrantRequest(minutes=60, reason="Short")  # < 10 chars

    def test_reason_validation_max_length(self):
        """Test reason maximum length."""
        with pytest.raises(ValidationError):
            ManualGrantRequest(minutes=60, reason="x" * 501)

    def test_reason_required(self):
        """Test that reason is required."""
        with pytest.raises(ValidationError):
            ManualGrantRequest(minutes=60)


class TestManualGrantResponse:
    """Tests for ManualGrantResponse schema."""

    def test_valid_response(self):
        """Test valid grant response."""
        response = ManualGrantResponse(
            usage_record_id=12345,
            user_id=789,
            minutes=60,
            record_type="manual_grant",
            expires_at=None,
            granted_by="admin@podforger.com",
            reason="Compensation for downtime",
        )
        assert response.usage_record_id == 12345
        assert response.user_id == 789
        assert response.record_type == "manual_grant"

    def test_with_expiration(self):
        """Test response with expiration date."""
        response = ManualGrantResponse(
            usage_record_id=123,
            user_id=456,
            minutes=30,
            record_type="manual_grant",
            expires_at=datetime(2025, 12, 31),
            granted_by="admin@podforger.com",
            reason="Promotional bonus",
        )
        assert response.expires_at is not None


class TestTopConsumer:
    """Tests for TopConsumer schema."""

    def test_valid_consumer(self):
        """Test creating valid top consumer record."""
        consumer = TopConsumer(
            user_id="user-123",
            email="user@example.com",
            total_consumed_minutes=500,
            episodes_generated=20,
        )
        assert consumer.user_id == "user-123"
        assert consumer.email == "user@example.com"
        assert consumer.total_consumed_minutes == 500
        assert consumer.episodes_generated == 20


class TestUsageAnalyticsResponse:
    """Tests for UsageAnalyticsResponse schema."""

    def test_valid_response(self):
        """Test valid analytics response."""
        consumer = TopConsumer(
            user_id="user-123",
            email="user@example.com",
            total_consumed_minutes=500,
            episodes_generated=20,
        )
        response = UsageAnalyticsResponse(
            top_consumers=[consumer],
            quota_exhaustion_rate=15.5,
            total_tts_cost_estimate_cents=10000,
            alacarte_purchase_count=50,
            alacarte_revenue_cents=2500,
        )
        assert len(response.top_consumers) == 1
        assert response.quota_exhaustion_rate == 15.5
        assert response.total_tts_cost_estimate_cents == 10000

    def test_empty_consumers(self):
        """Test with no top consumers."""
        response = UsageAnalyticsResponse(
            top_consumers=[],
            quota_exhaustion_rate=0.0,
            total_tts_cost_estimate_cents=0,
            alacarte_purchase_count=0,
            alacarte_revenue_cents=0,
        )
        assert len(response.top_consumers) == 0


class TestConsumptionHistoryRecord:
    """Tests for ConsumptionHistoryRecord schema."""

    def test_valid_record(self):
        """Test creating valid history record."""
        record = ConsumptionHistoryRecord(
            usage_record_id=123,
            episode_id=456,
            minutes=15,
            description="Episode generation",
            created_at=datetime(2025, 11, 15, 10, 0, 0),
        )
        assert record.usage_record_id == 123
        assert record.episode_id == 456
        assert record.minutes == 15

    def test_without_episode(self):
        """Test record without episode ID (e.g., for manual grants)."""
        record = ConsumptionHistoryRecord(
            usage_record_id=123,
            episode_id=None,
            minutes=30,
            description="Manual credit",
            created_at=datetime.now(),
        )
        assert record.episode_id is None


class TestConsumptionHistoryResponse:
    """Tests for ConsumptionHistoryResponse schema."""

    def test_valid_response(self):
        """Test valid history response."""
        record = ConsumptionHistoryRecord(
            usage_record_id=123,
            episode_id=456,
            minutes=15,
            description="Episode generation",
            created_at=datetime.now(),
        )
        response = ConsumptionHistoryResponse(
            records=[record],
            total_count=100,
            offset=0,
            limit=20,
        )
        assert len(response.records) == 1
        assert response.total_count == 100

    def test_empty_response(self):
        """Test empty history response."""
        response = ConsumptionHistoryResponse(
            records=[],
            total_count=0,
            offset=0,
            limit=20,
        )
        assert len(response.records) == 0
        assert response.total_count == 0

    def test_paginated_response(self):
        """Test paginated response."""
        response = ConsumptionHistoryResponse(
            records=[],
            total_count=150,
            offset=40,
            limit=20,
        )
        assert response.offset == 40
        assert response.limit == 20


class TestQuotaBalanceResponse:
    """Tests for QuotaBalanceResponse schema."""

    def test_valid_response(self):
        """Test valid quota balance response."""
        response = QuotaBalanceResponse(
            monthly_quota=240,
            monthly_used=120,
            monthly_remaining=120,
            alacarte_balance=60,
            total_available=180,
            billing_period_start=datetime(2025, 11, 1),
            billing_period_end=datetime(2025, 12, 1),
        )
        assert response.monthly_quota == 240
        assert response.monthly_remaining == 120
        assert response.total_available == 180

    def test_exhausted_quota(self):
        """Test with exhausted monthly quota."""
        response = QuotaBalanceResponse(
            monthly_quota=240,
            monthly_used=240,
            monthly_remaining=0,
            alacarte_balance=30,
            total_available=30,
            billing_period_start=datetime(2025, 11, 1),
            billing_period_end=datetime(2025, 12, 1),
        )
        assert response.monthly_remaining == 0
        assert response.total_available == 30


class TestExpiringMinute:
    """Tests for ExpiringMinute schema."""

    def test_valid_expiring_minute(self):
        """Test creating valid expiring minute record."""
        expiring = ExpiringMinute(
            usage_record_id=123,
            minutes=60,
            expires_at=datetime(2025, 12, 1),
            days_until_expiry=5,
            description="Purchased 60 minutes",
        )
        assert expiring.usage_record_id == 123
        assert expiring.minutes == 60
        assert expiring.days_until_expiry == 5


class TestExpiringMinutesResponse:
    """Tests for ExpiringMinutesResponse schema."""

    def test_valid_response(self):
        """Test valid expiring minutes response."""
        expiring = ExpiringMinute(
            usage_record_id=123,
            minutes=60,
            expires_at=datetime(2025, 12, 1),
            days_until_expiry=5,
            description="Purchased 60 minutes",
        )
        response = ExpiringMinutesResponse(
            expiring_soon=[expiring],
            total_expiring_minutes=60,
        )
        assert len(response.expiring_soon) == 1
        assert response.total_expiring_minutes == 60

    def test_no_expiring_minutes(self):
        """Test with no expiring minutes."""
        response = ExpiringMinutesResponse(
            expiring_soon=[],
            total_expiring_minutes=0,
        )
        assert len(response.expiring_soon) == 0
        assert response.total_expiring_minutes == 0

    def test_multiple_expiring_records(self):
        """Test with multiple expiring records."""
        expiring1 = ExpiringMinute(
            usage_record_id=1,
            minutes=30,
            expires_at=datetime(2025, 12, 1),
            days_until_expiry=5,
            description="Purchase 1",
        )
        expiring2 = ExpiringMinute(
            usage_record_id=2,
            minutes=60,
            expires_at=datetime(2025, 12, 15),
            days_until_expiry=19,
            description="Purchase 2",
        )
        response = ExpiringMinutesResponse(
            expiring_soon=[expiring1, expiring2],
            total_expiring_minutes=90,
        )
        assert len(response.expiring_soon) == 2
        assert response.total_expiring_minutes == 90
