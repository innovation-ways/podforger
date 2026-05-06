"""
Unit tests for F115 RSS Source Health Dashboard schemas.

Tests schema serialization, validation, and camelCase aliases.
"""

from datetime import datetime, timezone

import pytest

from app.schemas.rss_source import RssHealthSummaryResponse, RssSourceHealthData


class TestRssSourceHealthData:
    """Tests for RssSourceHealthData schema."""

    def test_health_data_serializes_with_camel_case(self):
        """Test that health data serializes with camelCase aliases."""
        health = RssSourceHealthData(
            health_status="healthy",
            last_fetch_status="completed",
            last_fetch_error=None,
            last_fetch_at=datetime(2026, 2, 8, 10, 0, 0, tzinfo=timezone.utc),
            new_articles_last_24h=15,
            failed_fetches_last_24h=0,
            successful_fetches_last_24h=5,
        )
        data = health.model_dump(by_alias=True)

        assert data["healthStatus"] == "healthy"
        assert data["lastFetchStatus"] == "completed"
        assert data["lastFetchError"] is None
        assert data["lastFetchAt"] is not None
        assert data["newArticlesLast24h"] == 15
        assert data["failedFetchesLast24h"] == 0
        assert data["successfulFetchesLast24h"] == 5

    def test_health_data_defaults(self):
        """Test that health data has proper defaults for counts."""
        health = RssSourceHealthData(health_status="unknown")
        data = health.model_dump(by_alias=True)

        assert data["healthStatus"] == "unknown"
        assert data["lastFetchStatus"] is None
        assert data["lastFetchError"] is None
        assert data["lastFetchAt"] is None
        assert data["newArticlesLast24h"] == 0
        assert data["failedFetchesLast24h"] == 0
        assert data["successfulFetchesLast24h"] == 0

    def test_health_data_with_error(self):
        """Test health data with error message."""
        health = RssSourceHealthData(
            health_status="failing",
            last_fetch_status="failed",
            last_fetch_error="403 Forbidden: Access denied",
            failed_fetches_last_24h=10,
        )
        data = health.model_dump(by_alias=True)

        assert data["healthStatus"] == "failing"
        assert data["lastFetchStatus"] == "failed"
        assert data["lastFetchError"] == "403 Forbidden: Access denied"
        assert data["failedFetchesLast24h"] == 10

    def test_health_data_populate_by_name(self):
        """Test that health data can be created with snake_case names."""
        health = RssSourceHealthData(
            health_status="degraded",
            new_articles_last_24h=5,
            failed_fetches_last_24h=2,
            successful_fetches_last_24h=3,
        )
        assert health.health_status == "degraded"
        assert health.new_articles_last_24h == 5

    def test_health_data_non_negative_counts(self):
        """Test that count fields reject negative values."""
        with pytest.raises(Exception):
            RssSourceHealthData(
                health_status="healthy",
                new_articles_last_24h=-1,
            )


class TestRssHealthSummaryResponse:
    """Tests for RssHealthSummaryResponse schema."""

    def test_summary_serializes_with_camel_case(self):
        """Test that summary response serializes with camelCase aliases."""
        summary = RssHealthSummaryResponse(
            total_sources=110,
            active_sources=95,
            healthy=60,
            degraded=10,
            failing=20,
            stale=5,
            unknown=15,
            total_new_articles_last_24h=161,
            total_failed_fetches_last_24h=850,
        )
        data = summary.model_dump(by_alias=True)

        assert data["totalSources"] == 110
        assert data["activeSources"] == 95
        assert data["healthy"] == 60
        assert data["degraded"] == 10
        assert data["failing"] == 20
        assert data["stale"] == 5
        assert data["unknown"] == 15
        assert data["totalNewArticlesLast24h"] == 161
        assert data["totalFailedFetchesLast24h"] == 850

    def test_summary_defaults(self):
        """Test that summary has proper defaults for count fields."""
        summary = RssHealthSummaryResponse(
            total_sources=0,
            active_sources=0,
        )
        data = summary.model_dump(by_alias=True)

        assert data["totalSources"] == 0
        assert data["activeSources"] == 0
        assert data["healthy"] == 0
        assert data["degraded"] == 0
        assert data["failing"] == 0
        assert data["stale"] == 0
        assert data["unknown"] == 0
        assert data["totalNewArticlesLast24h"] == 0
        assert data["totalFailedFetchesLast24h"] == 0

    def test_summary_populate_by_name(self):
        """Test that summary can be created with snake_case names."""
        summary = RssHealthSummaryResponse(
            total_sources=50,
            active_sources=40,
            healthy=30,
            total_new_articles_last_24h=100,
            total_failed_fetches_last_24h=5,
        )
        assert summary.total_sources == 50
        assert summary.active_sources == 40
        assert summary.healthy == 30
        assert summary.total_new_articles_last_24h == 100
