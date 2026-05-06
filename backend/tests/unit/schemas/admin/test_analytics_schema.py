"""Unit tests for Admin Analytics schemas."""

import pytest
from datetime import date
from decimal import Decimal
from pydantic import ValidationError

from app.schemas.admin.analytics import (
    DateRangeFilter,
    ProviderCostBreakdown,
    LLMCostsResponse,
    EpisodeStatusCount,
    EpisodeStatisticsResponse,
    RSSSourceHealth,
    RSSHealthResponse,
    UserGrowthDataPoint,
    UserActivityResponse,
    CSVExportRequest,
)


class TestDateRangeFilter:
    """Tests for DateRangeFilter enum."""

    def test_valid_values(self):
        """Test all valid date range values."""
        assert DateRangeFilter.TODAY.value == "today"
        assert DateRangeFilter.THREE_DAYS.value == "3days"
        assert DateRangeFilter.SEVEN_DAYS.value == "7days"
        assert DateRangeFilter.THIRTY_DAYS.value == "30days"
        assert DateRangeFilter.CUSTOM.value == "custom"


class TestProviderCostBreakdown:
    """Tests for ProviderCostBreakdown schema."""

    def test_valid_breakdown(self):
        """Test valid provider cost breakdown."""
        breakdown = ProviderCostBreakdown(
            provider="openai",
            request_count=150,
            total_input_tokens=300000,
            total_output_tokens=45000,
            total_tokens=345000,
            total_cost=Decimal("11.70"),
            average_cost_per_request=Decimal("0.078"),
        )
        assert breakdown.provider == "openai"
        assert breakdown.request_count == 150
        assert breakdown.total_cost == Decimal("11.70")

    def test_serialization_camelcase(self):
        """Test serialization uses camelCase."""
        breakdown = ProviderCostBreakdown(
            provider="ollama",
            request_count=100,
            total_input_tokens=100000,
            total_output_tokens=10000,
            total_tokens=110000,
            total_cost=Decimal("0.00"),
            average_cost_per_request=Decimal("0.00"),
        )
        data = breakdown.model_dump(by_alias=True)
        assert "requestCount" in data
        assert "totalInputTokens" in data


class TestLLMCostsResponse:
    """Tests for LLMCostsResponse schema."""

    def test_valid_response(self):
        """Test valid LLM costs response."""
        breakdown = ProviderCostBreakdown(
            provider="openai",
            request_count=100,
            total_input_tokens=200000,
            total_output_tokens=30000,
            total_tokens=230000,
            total_cost=Decimal("10.00"),
            average_cost_per_request=Decimal("0.10"),
        )
        response = LLMCostsResponse(
            costs_by_provider=[breakdown],
            total_cost=Decimal("10.00"),
            total_requests=100,
            total_tokens=230000,
            date_range="30days",
            period_start=date(2025, 10, 8),
            period_end=date(2025, 11, 7),
        )
        assert len(response.costs_by_provider) == 1
        assert response.total_cost == Decimal("10.00")

    def test_nullable_period_dates(self):
        """Test nullable period dates."""
        response = LLMCostsResponse(
            costs_by_provider=[],
            total_cost=Decimal("0.00"),
            total_requests=0,
            total_tokens=0,
            date_range="today",
            period_start=None,
            period_end=None,
        )
        assert response.period_start is None
        assert response.period_end is None


class TestEpisodeStatusCount:
    """Tests for EpisodeStatusCount schema."""

    def test_valid_count(self):
        """Test valid status count."""
        count = EpisodeStatusCount(
            status="completed",
            count=850,
            percentage=85.0,
        )
        assert count.status == "completed"
        assert count.count == 850
        assert count.percentage == 85.0


class TestEpisodeStatisticsResponse:
    """Tests for EpisodeStatisticsResponse schema."""

    def test_valid_response(self):
        """Test valid episode statistics response."""
        status_breakdown = [
            EpisodeStatusCount(status="completed", count=850, percentage=85.0),
            EpisodeStatusCount(status="failed", count=50, percentage=5.0),
        ]
        response = EpisodeStatisticsResponse(
            total_episodes=1000,
            status_breakdown=status_breakdown,
            success_rate=94.4,
            average_generation_time_minutes=12.5,
            date_range="30days",
            period_start=date(2025, 10, 8),
            period_end=date(2025, 11, 7),
        )
        assert response.total_episodes == 1000
        assert response.success_rate == 94.4


class TestRSSSourceHealth:
    """Tests for RSSSourceHealth schema."""

    def test_valid_health(self):
        """Test valid RSS source health."""
        from datetime import datetime

        now = datetime.now()
        health = RSSSourceHealth(
            source_id=1,
            source_name="Tech News",
            source_url="https://example.com/feed.xml",
            is_stale=False,
            last_fetch=now,
            total_fetch_jobs=100,
            successful_fetches=98,
            failed_fetches=2,
            fetch_success_rate=98.0,
            total_articles_fetched=980,
            average_articles_per_fetch=9.8,
        )
        assert health.source_id == 1
        assert health.is_stale is False
        assert health.fetch_success_rate == 98.0

    def test_nullable_last_fetch(self):
        """Test nullable last_fetch."""
        health = RSSSourceHealth(
            source_id=1,
            source_name="New Source",
            source_url="https://example.com/new.xml",
            is_stale=True,
            last_fetch=None,
            total_fetch_jobs=0,
            successful_fetches=0,
            failed_fetches=0,
            fetch_success_rate=0.0,
            total_articles_fetched=0,
            average_articles_per_fetch=0.0,
        )
        assert health.last_fetch is None
        assert health.is_stale is True


class TestRSSHealthResponse:
    """Tests for RSSHealthResponse schema."""

    def test_valid_response(self):
        """Test valid RSS health response."""
        response = RSSHealthResponse(
            total_sources=50,
            active_sources=48,
            stale_sources=2,
            overall_fetch_success_rate=96.5,
            source_stats=[],
            date_range="30days",
        )
        assert response.total_sources == 50
        assert response.stale_sources == 2


class TestUserGrowthDataPoint:
    """Tests for UserGrowthDataPoint schema."""

    def test_valid_data_point(self):
        """Test valid data point."""
        data_point = UserGrowthDataPoint(
            date=date(2025, 11, 7),
            count=1250,
        )
        assert data_point.count == 1250


class TestUserActivityResponse:
    """Tests for UserActivityResponse schema."""

    def test_valid_response(self):
        """Test valid user activity response."""
        growth_data = [
            UserGrowthDataPoint(date=date(2025, 11, 7), count=1250),
        ]
        response = UserActivityResponse(
            total_users=1250,
            active_users_today=87,
            active_users_7days=234,
            active_users_30days=567,
            new_users_today=12,
            new_users_7days=45,
            new_users_30days=123,
            user_growth_data=growth_data,
            date_range="30days",
        )
        assert response.total_users == 1250
        assert response.active_users_today == 87


class TestCSVExportRequest:
    """Tests for CSVExportRequest schema."""

    def test_valid_csv_export(self):
        """Test valid CSV export request."""
        request = CSVExportRequest(export="csv")
        assert request.export == "csv"

    def test_invalid_export_format(self):
        """Test invalid export format is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            CSVExportRequest(export="pdf")
        errors = exc_info.value.errors()
        assert any("csv" in str(err).lower() for err in errors)
