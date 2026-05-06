"""
Unit tests for F115 RSS Source Health Dashboard API endpoint.

Tests health status computation, serialization, and endpoint behavior
with mocked dependencies.
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.api.v1.admin.rss_sources import compute_health_status


# =============================================================================
# Health Status Computation Tests
# =============================================================================


class TestComputeHealthStatus:
    """Tests for the compute_health_status function."""

    def test_healthy_all_successful(self):
        """Test healthy status when all fetches succeeded."""
        assert (
            compute_health_status(
                successful_fetches_24h=5,
                failed_fetches_24h=0,
                has_any_fetch_history=True,
            )
            == "healthy"
        )

    def test_degraded_mixed_results(self):
        """Test degraded status with some successes and some failures."""
        assert (
            compute_health_status(
                successful_fetches_24h=3,
                failed_fetches_24h=2,
                has_any_fetch_history=True,
            )
            == "degraded"
        )

    def test_failing_all_failed(self):
        """Test failing status when all fetches failed."""
        assert (
            compute_health_status(
                successful_fetches_24h=0,
                failed_fetches_24h=5,
                has_any_fetch_history=True,
            )
            == "failing"
        )

    def test_stale_no_recent_fetches(self):
        """Test stale status when no fetches in 24h but history exists."""
        assert (
            compute_health_status(
                successful_fetches_24h=0,
                failed_fetches_24h=0,
                has_any_fetch_history=True,
            )
            == "stale"
        )

    def test_unknown_no_history(self):
        """Test unknown status when no fetch history exists at all."""
        assert (
            compute_health_status(
                successful_fetches_24h=0,
                failed_fetches_24h=0,
                has_any_fetch_history=False,
            )
            == "unknown"
        )

    def test_unknown_no_history_even_with_counts(self):
        """Test unknown when no history flag is False regardless of counts."""
        # This shouldn't happen in practice, but the flag takes priority
        assert (
            compute_health_status(
                successful_fetches_24h=5,
                failed_fetches_24h=0,
                has_any_fetch_history=False,
            )
            == "unknown"
        )

    def test_healthy_single_success(self):
        """Test healthy with just one successful fetch."""
        assert (
            compute_health_status(
                successful_fetches_24h=1,
                failed_fetches_24h=0,
                has_any_fetch_history=True,
            )
            == "healthy"
        )

    def test_failing_single_failure(self):
        """Test failing with just one failed fetch and no successes."""
        assert (
            compute_health_status(
                successful_fetches_24h=0,
                failed_fetches_24h=1,
                has_any_fetch_history=True,
            )
            == "failing"
        )


# =============================================================================
# Serialization Tests
# =============================================================================


from types import SimpleNamespace


def _make_mock_rss_source(**overrides):
    """Create a mock RSSSource that works with Pydantic model_validate.

    Uses SimpleNamespace because MagicMock's .name attribute is special
    and can't be overridden, which breaks Pydantic validation.
    """
    defaults = {
        "rss_id": 1,
        "rss_name": "Test Source",
        "feed_url": "https://example.com/feed",
        "description": None,
        "category": None,
        "fetch_interval_minutes": 60,
        "is_active": True,
        "last_fetched_date": None,
        "created_date": datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
        "updated_at": datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
    }
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


class TestSerializationWithHealth:
    """Tests for RSS source serialization with health data."""

    def test_serialize_includes_health_fields(self):
        """Test that serialized source includes health data when provided."""
        from app.api.v1.admin.rss_sources import serialize_rss_source_with_both_cases

        source = _make_mock_rss_source(
            rss_name="Test Source",
            feed_url="https://example.com/feed",
            description="Test",
            category="Technology",
            last_fetched_date=datetime(2026, 2, 8, 10, 0, 0, tzinfo=timezone.utc),
        )

        health_data = {
            "health_status": "healthy",
            "last_fetch_status": "completed",
            "last_fetch_error": None,
            "last_fetch_at": datetime(2026, 2, 8, 10, 0, 0, tzinfo=timezone.utc),
            "new_articles_last_24h": 15,
            "failed_fetches_last_24h": 0,
            "successful_fetches_last_24h": 5,
        }

        result = serialize_rss_source_with_both_cases(source, health_data)

        # Check health fields are present with camelCase
        assert result["healthStatus"] == "healthy"
        assert result["lastFetchStatus"] == "completed"
        assert result["lastFetchError"] is None
        assert result["newArticlesLast24h"] == 15
        assert result["failedFetchesLast24h"] == 0
        assert result["successfulFetchesLast24h"] == 5

        # Check standard fields still present
        assert result["id"] == 1
        assert result["name"] == "Test Source"

    def test_serialize_without_health_data(self):
        """Test that serialization works without health data (backward compat)."""
        from app.api.v1.admin.rss_sources import serialize_rss_source_with_both_cases

        source = _make_mock_rss_source(rss_name="Test Source")

        result = serialize_rss_source_with_both_cases(source, None)

        # Standard fields present
        assert result["id"] == 1
        assert result["name"] == "Test Source"

        # Health fields should NOT be present
        assert "healthStatus" not in result
        assert "lastFetchStatus" not in result

    def test_serialize_with_failing_health(self):
        """Test serialization with failing health data including error."""
        from app.api.v1.admin.rss_sources import serialize_rss_source_with_both_cases

        source = _make_mock_rss_source(
            rss_id=42,
            rss_name="Broken Feed",
            feed_url="https://broken.example.com/feed",
            category="Technology",
            last_fetched_date=datetime(2026, 2, 7, 10, 0, 0, tzinfo=timezone.utc),
            updated_at=datetime(2026, 2, 7, 10, 0, 0, tzinfo=timezone.utc),
        )

        health_data = {
            "health_status": "failing",
            "last_fetch_status": "failed",
            "last_fetch_error": "403 Forbidden",
            "last_fetch_at": datetime(2026, 2, 8, 9, 0, 0, tzinfo=timezone.utc),
            "new_articles_last_24h": 0,
            "failed_fetches_last_24h": 10,
            "successful_fetches_last_24h": 0,
        }

        result = serialize_rss_source_with_both_cases(source, health_data)

        assert result["healthStatus"] == "failing"
        assert result["lastFetchError"] == "403 Forbidden"
        assert result["failedFetchesLast24h"] == 10
        assert result["newArticlesLast24h"] == 0


# =============================================================================
# Endpoint Tests (with mocked dependencies)
# =============================================================================


def _make_mock_admin_user():
    """Create a mock admin user."""
    user = MagicMock()
    user.id = 1
    user.user_id = 1
    user.email = "admin@example.com"
    user.is_active = True
    user.is_superuser = True
    user.is_verified = True
    return user


@pytest_asyncio.fixture
async def admin_client():
    """HTTP client with admin auth for endpoint testing."""
    from app.main import app
    from app.core.database import get_db
    from app.auth.permissions import require_admin

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    mock_session.refresh = AsyncMock()
    mock_session.close = AsyncMock()
    mock_session.add = MagicMock()

    async def mock_get_db():
        yield mock_session

    mock_admin = _make_mock_admin_user()

    async def mock_require_admin():
        return mock_admin

    app.dependency_overrides[get_db] = mock_get_db
    app.dependency_overrides[require_admin] = mock_require_admin

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client, mock_session

    app.dependency_overrides.clear()


@pytest.mark.asyncio
class TestHealthSummaryEndpoint:
    """Tests for the GET /api/v1/admin/rss-sources/health-summary endpoint."""

    async def test_health_summary_returns_200(self, admin_client):
        """Test that health summary endpoint returns 200."""
        client, mock_session = admin_client

        # Mock: no sources
        mock_result = MagicMock()
        mock_result.all.return_value = []
        mock_session.execute.return_value = mock_result

        response = await client.get("/api/v1/admin/rss-sources/health-summary")
        assert response.status_code == 200

        data = response.json()
        assert "totalSources" in data
        assert "activeSources" in data
        assert "healthy" in data
        assert "degraded" in data
        assert "failing" in data
        assert "stale" in data
        assert "unknown" in data
        assert "totalNewArticlesLast24h" in data
        assert "totalFailedFetchesLast24h" in data

    async def test_health_summary_empty_sources(self, admin_client):
        """Test health summary with no sources returns zeroes."""
        client, mock_session = admin_client

        mock_result = MagicMock()
        mock_result.all.return_value = []
        mock_session.execute.return_value = mock_result

        response = await client.get("/api/v1/admin/rss-sources/health-summary")
        assert response.status_code == 200

        data = response.json()
        assert data["totalSources"] == 0
        assert data["activeSources"] == 0
