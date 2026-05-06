"""
Integration tests for F115 RSS Source Health Dashboard endpoints.

Tests health data enrichment on the admin RSS sources list endpoint
and the health-summary endpoint with real database operations.
"""

from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rss import RSSFetchJob, RSSSource

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


# =============================================================================
# Fixtures
# =============================================================================


@pytest_asyncio.fixture
async def healthy_source(session: AsyncSession):
    """Create an RSS source with successful fetch jobs."""
    source = RSSSource(
        rss_name="Healthy Source",
        feed_url="https://healthy.example.com/feed",
        rss_areas=["technology"],
        is_active=True,
    )
    session.add(source)
    await session.flush()
    await session.refresh(source)

    # Add successful fetch jobs in last 24h
    now = datetime.now(timezone.utc)
    for i in range(3):
        job = RSSFetchJob(
            source_id=source.rss_id,
            status="completed",
            started_at=now - timedelta(hours=i + 1),
            completed_at=now - timedelta(hours=i + 1, minutes=-5),
            articles_fetched=10,
            articles_new=5,
            articles_duplicate=5,
            articles_error=0,
        )
        session.add(job)

    await session.flush()
    return source


@pytest_asyncio.fixture
async def failing_source(session: AsyncSession):
    """Create an RSS source with all failed fetch jobs."""
    source = RSSSource(
        rss_name="Failing Source",
        feed_url="https://failing.example.com/feed",
        rss_areas=["business"],
        is_active=True,
    )
    session.add(source)
    await session.flush()
    await session.refresh(source)

    now = datetime.now(timezone.utc)
    for i in range(3):
        job = RSSFetchJob(
            source_id=source.rss_id,
            status="failed",
            started_at=now - timedelta(hours=i + 1),
            completed_at=now - timedelta(hours=i + 1, minutes=-1),
            articles_fetched=0,
            articles_new=0,
            articles_duplicate=0,
            articles_error=0,
            error_message="403 Forbidden: Access denied",
        )
        session.add(job)

    await session.flush()
    return source


@pytest_asyncio.fixture
async def degraded_source(session: AsyncSession):
    """Create an RSS source with mixed success/failure fetch jobs."""
    source = RSSSource(
        rss_name="Degraded Source",
        feed_url="https://degraded.example.com/feed",
        rss_areas=["science"],
        is_active=True,
    )
    session.add(source)
    await session.flush()
    await session.refresh(source)

    now = datetime.now(timezone.utc)
    # One success, two failures
    session.add(
        RSSFetchJob(
            source_id=source.rss_id,
            status="completed",
            started_at=now - timedelta(hours=1),
            completed_at=now - timedelta(hours=1, minutes=-5),
            articles_fetched=5,
            articles_new=3,
            articles_duplicate=2,
            articles_error=0,
        )
    )
    session.add(
        RSSFetchJob(
            source_id=source.rss_id,
            status="failed",
            started_at=now - timedelta(hours=2),
            completed_at=now - timedelta(hours=2, minutes=-1),
            articles_fetched=0,
            articles_new=0,
            articles_duplicate=0,
            articles_error=0,
            error_message="Connection timeout",
        )
    )

    await session.flush()
    return source


@pytest_asyncio.fixture
async def stale_source(session: AsyncSession):
    """Create an RSS source with old fetch jobs (>24h)."""
    source = RSSSource(
        rss_name="Stale Source",
        feed_url="https://stale.example.com/feed",
        rss_areas=["technology"],
        is_active=True,
    )
    session.add(source)
    await session.flush()
    await session.refresh(source)

    # Add fetch job from 48 hours ago
    old_time = datetime.now(timezone.utc) - timedelta(hours=48)
    session.add(
        RSSFetchJob(
            source_id=source.rss_id,
            status="completed",
            started_at=old_time,
            completed_at=old_time + timedelta(minutes=5),
            articles_fetched=10,
            articles_new=5,
            articles_duplicate=5,
            articles_error=0,
        )
    )

    await session.flush()
    return source


@pytest_asyncio.fixture
async def unknown_source(session: AsyncSession):
    """Create an RSS source with no fetch jobs."""
    source = RSSSource(
        rss_name="Unknown Source",
        feed_url="https://unknown.example.com/feed",
        rss_areas=["technology"],
        is_active=True,
    )
    session.add(source)
    await session.flush()
    await session.refresh(source)
    return source


@pytest_asyncio.fixture
async def inactive_source(session: AsyncSession):
    """Create an inactive RSS source."""
    source = RSSSource(
        rss_name="Inactive Source",
        feed_url="https://inactive.example.com/feed",
        rss_areas=["technology"],
        is_active=False,
    )
    session.add(source)
    await session.flush()
    await session.refresh(source)
    return source


# =============================================================================
# List Endpoint Tests (Health Enrichment)
# =============================================================================


class TestListEndpointHealthEnrichment:
    """Tests for health data enrichment on list endpoint."""

    async def test_list_includes_health_fields(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
    ):
        """Test that list response includes health data fields."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        data = response.json()
        items = data["items"]
        assert len(items) > 0

        # Find the healthy source
        source_item = next((item for item in items if item["id"] == healthy_source.rss_id), None)
        assert source_item is not None

        # Verify health fields are present
        assert "healthStatus" in source_item
        assert source_item["healthStatus"] == "healthy"
        assert "lastFetchStatus" in source_item
        assert "newArticlesLast24h" in source_item
        assert "failedFetchesLast24h" in source_item
        assert "successfulFetchesLast24h" in source_item

    async def test_list_shows_failing_health(
        self,
        async_client: AsyncClient,
        admin_token: str,
        failing_source: RSSSource,
    ):
        """Test that failing sources show correct health data."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        items = response.json()["items"]
        source_item = next((item for item in items if item["id"] == failing_source.rss_id), None)
        assert source_item is not None
        assert source_item["healthStatus"] == "failing"
        assert source_item["lastFetchError"] == "403 Forbidden: Access denied"
        assert source_item["failedFetchesLast24h"] == 3

    async def test_list_shows_unknown_health(
        self,
        async_client: AsyncClient,
        admin_token: str,
        unknown_source: RSSSource,
    ):
        """Test that sources with no fetch jobs show unknown health."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        items = response.json()["items"]
        source_item = next((item for item in items if item["id"] == unknown_source.rss_id), None)
        assert source_item is not None
        assert source_item["healthStatus"] == "unknown"
        assert source_item["lastFetchStatus"] is None
        assert source_item["lastFetchError"] is None

    async def test_list_mixed_health_statuses(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
        failing_source: RSSSource,
        degraded_source: RSSSource,
        stale_source: RSSSource,
        unknown_source: RSSSource,
    ):
        """Test list with all health status types."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        items = response.json()["items"]
        statuses = {item["id"]: item["healthStatus"] for item in items}

        assert statuses[healthy_source.rss_id] == "healthy"
        assert statuses[failing_source.rss_id] == "failing"
        assert statuses[degraded_source.rss_id] == "degraded"
        assert statuses[stale_source.rss_id] == "stale"
        assert statuses[unknown_source.rss_id] == "unknown"


# =============================================================================
# Health Status Filter Tests
# =============================================================================


class TestHealthStatusFilter:
    """Tests for filtering by health status (single and multi-value)."""

    async def test_filter_by_healthy(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
        failing_source: RSSSource,
    ):
        """Test filtering to show only healthy sources."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"healthStatus": "healthy", "limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        items = response.json()["items"]
        assert all(item["healthStatus"] == "healthy" for item in items)
        assert any(item["id"] == healthy_source.rss_id for item in items)
        assert not any(item["id"] == failing_source.rss_id for item in items)

    async def test_filter_by_failing(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
        failing_source: RSSSource,
    ):
        """Test filtering to show only failing sources."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"healthStatus": "failing", "limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        items = response.json()["items"]
        assert all(item["healthStatus"] == "failing" for item in items)
        assert any(item["id"] == failing_source.rss_id for item in items)

    async def test_filter_by_nonexistent_status_returns_empty(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
    ):
        """Test filtering by invalid health status returns empty list."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"healthStatus": "nonexistent", "limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        assert response.json()["items"] == []
        assert response.json()["total"] == 0

    async def test_filter_correct_total_count(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
        failing_source: RSSSource,
        degraded_source: RSSSource,
    ):
        """Test that total count reflects filtered results."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"healthStatus": "failing", "limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == len(data["items"])

    async def test_multi_value_health_filter(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
        failing_source: RSSSource,
        degraded_source: RSSSource,
        stale_source: RSSSource,
    ):
        """Test filtering by multiple health statuses (comma-separated)."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"healthStatus": "failing,degraded", "limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        items = response.json()["items"]
        statuses = {item["healthStatus"] for item in items}
        # Should only contain failing and degraded
        assert statuses <= {"failing", "degraded"}
        # Both sources should be present
        item_ids = {item["id"] for item in items}
        assert failing_source.rss_id in item_ids
        assert degraded_source.rss_id in item_ids
        # Healthy and stale should NOT be present
        assert healthy_source.rss_id not in item_ids
        assert stale_source.rss_id not in item_ids

    async def test_multi_value_filter_total_count(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
        failing_source: RSSSource,
        degraded_source: RSSSource,
    ):
        """Test that total count is correct for multi-value filter."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"healthStatus": "healthy,degraded", "limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == len(data["items"])
        # Should include healthy and degraded but not failing
        item_ids = {item["id"] for item in data["items"]}
        assert healthy_source.rss_id in item_ids
        assert degraded_source.rss_id in item_ids
        assert failing_source.rss_id not in item_ids


# =============================================================================
# Sort Parameter Tests
# =============================================================================


class TestSortParameters:
    """Tests for sort_field and sort_order parameters."""

    async def test_sort_by_name_asc(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
        failing_source: RSSSource,
        degraded_source: RSSSource,
    ):
        """Test sorting by name ascending works (not silently defaulting)."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"sort_field": "name", "sort_order": "ASC", "limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        items = response.json()["items"]
        names = [item["name"] for item in items]
        assert names == sorted(names)

    async def test_sort_by_name_desc(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
        failing_source: RSSSource,
        degraded_source: RSSSource,
    ):
        """Test sorting by name descending."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"sort_field": "name", "sort_order": "DESC", "limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        items = response.json()["items"]
        names = [item["name"] for item in items]
        assert names == sorted(names, reverse=True)

    async def test_sort_by_health_status(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
        failing_source: RSSSource,
        degraded_source: RSSSource,
    ):
        """Test sorting by healthStatus field triggers health pre-compute."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"sort_field": "healthStatus", "sort_order": "ASC", "limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        items = response.json()["items"]
        assert len(items) >= 3
        # All items should have health data
        assert all("healthStatus" in item for item in items)

    async def test_sort_by_failed_fetches(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
        failing_source: RSSSource,
    ):
        """Test sorting by failedFetchesLast24h field."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            params={"sort_field": "failedFetchesLast24h", "sort_order": "DESC", "limit": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        items = response.json()["items"]
        assert len(items) >= 2
        # First item should have most failures (failing_source has 3 failures)
        assert items[0]["failedFetchesLast24h"] >= items[-1]["failedFetchesLast24h"]


# =============================================================================
# Health Summary Endpoint Tests
# =============================================================================


class TestHealthSummaryEndpoint:
    """Tests for the health-summary endpoint."""

    async def test_health_summary_returns_correct_aggregates(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
        failing_source: RSSSource,
        degraded_source: RSSSource,
        stale_source: RSSSource,
        unknown_source: RSSSource,
        inactive_source: RSSSource,
    ):
        """Test health summary with mixed health statuses."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources/health-summary",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["totalSources"] == 6  # 5 active + 1 inactive
        assert data["activeSources"] == 5
        assert data["healthy"] >= 1
        assert data["failing"] >= 1
        assert data["degraded"] >= 1
        assert data["stale"] >= 1
        assert data["unknown"] >= 1
        assert data["totalNewArticlesLast24h"] >= 0
        assert data["totalFailedFetchesLast24h"] >= 0

    async def test_health_summary_empty_database(
        self,
        async_client: AsyncClient,
        admin_token: str,
    ):
        """Test health summary with no sources returns zeroes."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources/health-summary",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        data = response.json()
        assert data["totalSources"] == 0
        assert data["activeSources"] == 0
        assert data["healthy"] == 0

    async def test_health_summary_article_count_accuracy(
        self,
        async_client: AsyncClient,
        admin_token: str,
        healthy_source: RSSSource,
    ):
        """Test that article counts are accurate."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources/health-summary",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200

        data = response.json()
        # healthy_source has 3 jobs with 5 new articles each = 15
        assert data["totalNewArticlesLast24h"] == 15


# =============================================================================
# Access Control Tests
# =============================================================================


class TestAccessControl:
    """Tests for admin-only access."""

    async def test_health_summary_requires_admin(
        self,
        async_client: AsyncClient,
        user_token: str,
    ):
        """Test that regular users cannot access health summary."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources/health-summary",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code in [401, 403]

    async def test_health_summary_requires_auth(
        self,
        async_client: AsyncClient,
    ):
        """Test that unauthenticated requests are rejected."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources/health-summary",
        )
        assert response.status_code == 401

    async def test_list_with_health_requires_admin(
        self,
        async_client: AsyncClient,
        user_token: str,
    ):
        """Test that enriched list also requires admin."""
        response = await async_client.get(
            "/api/v1/admin/rss-sources",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert response.status_code in [401, 403]
