"""
Integration tests for Admin Analytics API (DD-F009).

Tests authentication, authorization, LLM costs, episode stats,
RSS health, user activity, and CSV exports.
"""

import pytest
from datetime import date, datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncClient import AsyncSession

from app.models.user import User
from app.models.episode import Episode
from app.models.llm_extended import LLMUsageLog
from app.models.rss import RSSSource, RSSFetchJob
from app.models.podcast import Podcast


# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
async def test_llm_usage(session: AsyncSession):
    """Create test LLM usage logs."""
    logs = []
    providers = ["ollama", "openai", "anthropic"]

    for i in range(9):
        log = LLMUsageLog(
            provider=providers[i % 3],
            model_name="test-model",
            usage_context="test",
            input_tokens=100 + i * 10,
            output_tokens=50 + i * 5,
            total_tokens=150 + i * 15,
            cost_usd=0.01 * i if providers[i % 3] != "ollama" else 0.0,
        )
        session.add(log)
        logs.append(log)

    await session.commit()
    for log in logs:
        await session.refresh(log)
    return logs


@pytest.fixture
async def test_episodes_for_stats(session: AsyncSession, regular_user: User):
    """Create test episodes with different statuses."""
    podcast = Podcast(
        title="Test Podcast",
        user_id=regular_user.user_id,
        description="Test",
        is_active=True,
    )
    session.add(podcast)
    await session.flush()

    episodes = []
    statuses = ["completed", "failed", "pending"] * 3

    for i, status in enumerate(statuses):
        episode = Episode(
            podcast_id=podcast.podcast_id,
            episode_number=i + 1,
            title=f"Episode {i+1}",
            description="Test episode",
            status=status,
            completed_date=datetime.utcnow() if status == "completed" else None,
        )
        session.add(episode)
        episodes.append(episode)

    await session.commit()
    for ep in episodes:
        await session.refresh(ep)
    return episodes


@pytest.fixture
async def test_rss_sources_for_health(session: AsyncSession):
    """Create test RSS sources with fetch jobs."""
    sources = []

    # Create active source with recent fetch
    source1 = RSSSource(
        rss_name="Active Feed",
        feed_url="https://example.com/feed1.xml",
        rss_areas=["tech"],
        is_active=True,
        last_fetched_date=datetime.utcnow(),
    )
    session.add(source1)
    await session.flush()

    # Create successful fetch job
    job1 = RSSFetchJob(
        source_id=source1.rss_id,
        status="completed",
        articles_fetched=10,
        started_at=datetime.utcnow() - timedelta(hours=1),
        completed_at=datetime.utcnow(),
    )
    session.add(job1)
    sources.append(source1)

    # Create stale source
    source2 = RSSSource(
        rss_name="Stale Feed",
        feed_url="https://example.com/feed2.xml",
        rss_areas=["news"],
        is_active=True,
        last_fetched_date=datetime.utcnow() - timedelta(days=3),
    )
    session.add(source2)
    sources.append(source2)

    await session.commit()
    for source in sources:
        await session.refresh(source)
    return sources


# ============================================================================
# Authentication & Authorization Tests
# ============================================================================


@pytest.mark.asyncio
async def test_llm_costs_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/admin/analytics/llm-costs")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_llm_costs_requires_admin_role(client_user: AsyncClient):
    """Test non-admin access returns 403."""
    response = await client_user.get("/admin/analytics/llm-costs")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_episode_stats_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/admin/analytics/episode-stats")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_rss_health_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/admin/analytics/rss-health")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_user_activity_requires_authentication(client: AsyncClient):
    """Test unauthenticated access returns 401."""
    response = await client.get("/admin/analytics/user-activity")
    assert response.status_code == 401


# ============================================================================
# LLM Costs Analytics Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_llm_costs_success(client_admin: AsyncClient, test_llm_usage: list):
    """Test getting LLM costs returns breakdown by provider."""
    response = await client_admin.get("/admin/analytics/llm-costs?date_range=30days")
    assert response.status_code == 200

    data = response.json()
    assert "costs_by_provider" in data
    assert "total_cost" in data
    assert "total_requests" in data
    assert "total_tokens" in data
    assert "date_range" in data


@pytest.mark.asyncio
async def test_get_llm_costs_various_date_ranges(client_admin: AsyncClient, test_llm_usage: list):
    """Test LLM costs with different date ranges."""
    date_ranges = ["today", "3days", "7days", "30days"]

    for date_range in date_ranges:
        response = await client_admin.get(f"/admin/analytics/llm-costs?date_range={date_range}")
        assert response.status_code == 200
        data = response.json()
        assert data["date_range"] == date_range


@pytest.mark.asyncio
async def test_get_llm_costs_custom_date_range(client_admin: AsyncClient, test_llm_usage: list):
    """Test LLM costs with custom date range."""
    start = date.today() - timedelta(days=7)
    end = date.today()

    response = await client_admin.get(
        f"/admin/analytics/llm-costs?date_range=custom&start_date={start.isoformat()}&end_date={end.isoformat()}"
    )
    assert response.status_code == 200

    data = response.json()
    assert data["period_start"] == start.isoformat()
    assert data["period_end"] == end.isoformat()


@pytest.mark.asyncio
async def test_get_llm_costs_csv_export(client_admin: AsyncClient, test_llm_usage: list):
    """Test exporting LLM costs as CSV."""
    response = await client_admin.get("/admin/analytics/llm-costs?export=csv")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]


@pytest.mark.asyncio
async def test_get_llm_costs_custom_without_dates_fails(client_admin: AsyncClient):
    """Test custom date range without dates returns 400."""
    response = await client_admin.get("/admin/analytics/llm-costs?date_range=custom")
    assert response.status_code == 400


# ============================================================================
# Episode Stats Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_episode_stats_success(client_admin: AsyncClient, test_episodes_for_stats: list):
    """Test getting episode statistics."""
    response = await client_admin.get("/admin/analytics/episode-stats?date_range=30days")
    assert response.status_code == 200

    data = response.json()
    assert "total_episodes" in data
    assert "status_breakdown" in data
    assert "success_rate" in data
    assert "average_generation_time_minutes" in data


@pytest.mark.asyncio
async def test_get_episode_stats_calculates_success_rate(
    client_admin: AsyncClient, test_episodes_for_stats: list
):
    """Test episode stats calculates success rate correctly."""
    response = await client_admin.get("/admin/analytics/episode-stats?date_range=30days")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data["success_rate"], (int, float))
    assert 0 <= data["success_rate"] <= 100


@pytest.mark.asyncio
async def test_get_episode_stats_csv_export(client_admin: AsyncClient, test_episodes_for_stats: list):
    """Test exporting episode stats as CSV."""
    response = await client_admin.get("/admin/analytics/episode-stats?export=csv")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]


# ============================================================================
# RSS Health Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_rss_health_success(client_admin: AsyncClient, test_rss_sources_for_health: list):
    """Test getting RSS feed health metrics."""
    response = await client_admin.get("/admin/analytics/rss-health?date_range=30days")
    assert response.status_code == 200

    data = response.json()
    assert "total_sources" in data
    assert "active_sources" in data
    assert "stale_sources" in data
    assert "overall_fetch_success_rate" in data
    assert "source_stats" in data


@pytest.mark.asyncio
async def test_get_rss_health_identifies_stale_sources(
    client_admin: AsyncClient, test_rss_sources_for_health: list
):
    """Test RSS health identifies stale sources (>48h)."""
    response = await client_admin.get("/admin/analytics/rss-health?date_range=30days")
    assert response.status_code == 200

    data = response.json()
    # Should have at least one stale source
    assert data["stale_sources"] >= 1


@pytest.mark.asyncio
async def test_get_rss_health_csv_export(client_admin: AsyncClient, test_rss_sources_for_health: list):
    """Test exporting RSS health as CSV."""
    response = await client_admin.get("/admin/analytics/rss-health?export=csv")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]


# ============================================================================
# User Activity Tests
# ============================================================================


@pytest.mark.asyncio
async def test_get_user_activity_success(client_admin: AsyncClient, admin_user: User, regular_user: User):
    """Test getting user activity analytics."""
    response = await client_admin.get("/admin/analytics/user-activity?date_range=30days")
    assert response.status_code == 200

    data = response.json()
    assert "total_users" in data
    assert "active_users_today" in data
    assert "active_users_7days" in data
    assert "active_users_30days" in data
    assert "new_users_today" in data
    assert "new_users_7days" in data
    assert "new_users_30days" in data
    assert "user_growth_data" in data


@pytest.mark.asyncio
async def test_get_user_activity_growth_data(client_admin: AsyncClient):
    """Test user growth data structure."""
    response = await client_admin.get("/admin/analytics/user-activity?date_range=7days")
    assert response.status_code == 200

    data = response.json()
    if data["user_growth_data"]:
        point = data["user_growth_data"][0]
        assert "date" in point
        assert "count" in point


@pytest.mark.asyncio
async def test_get_user_activity_csv_export(client_admin: AsyncClient):
    """Test exporting user activity as CSV."""
    response = await client_admin.get("/admin/analytics/user-activity?export=csv")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]


# ============================================================================
# Validation & Error Tests
# ============================================================================


@pytest.mark.asyncio
async def test_analytics_invalid_date_range(client_admin: AsyncClient):
    """Test invalid date range parameter."""
    response = await client_admin.get("/admin/analytics/llm-costs?date_range=invalid")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_analytics_handles_empty_data(client_admin: AsyncClient):
    """Test analytics endpoints handle empty data gracefully."""
    # Test with no LLM usage logs
    response = await client_admin.get("/admin/analytics/llm-costs?date_range=today")
    assert response.status_code == 200
    data = response.json()
    assert data["total_cost"] == 0 or data["total_cost"] == "0.00"


# ============================================================================
# Performance Tests
# ============================================================================


@pytest.mark.asyncio
async def test_analytics_endpoints_respond_quickly(
    client_admin: AsyncClient, test_llm_usage: list, test_episodes_for_stats: list
):
    """Test analytics endpoints respond within reasonable time."""
    import time

    endpoints = [
        "/admin/analytics/llm-costs?date_range=7days",
        "/admin/analytics/episode-stats?date_range=7days",
        "/admin/analytics/user-activity?date_range=7days",
    ]

    for endpoint in endpoints:
        start = time.time()
        response = await client_admin.get(endpoint)
        duration = time.time() - start

        assert response.status_code == 200
        # Should respond within 5 seconds (lenient for test environment)
        assert duration < 5.0
