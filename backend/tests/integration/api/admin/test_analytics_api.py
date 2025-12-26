"""
Integration tests for Admin Analytics API endpoints.

Tests cover:
- GET /api/v1/admin/analytics/llm-costs - LLM cost analytics
- GET /api/v1/admin/analytics/episode-stats - Episode statistics
- GET /api/v1/admin/analytics/rss-health - RSS feed health
- GET /api/v1/admin/analytics/user-activity - User activity analytics

Tests follow TDD principles with comprehensive security testing.
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from app.models.llm_extended import LLMUsageLog
from app.models.episode import Episode
from app.models.rss import RSSSource, RSSFetchJob
from app.models.user import User


@pytest.mark.asyncio
class TestAuthentication:
    """Authentication tests - 401 when not authenticated."""

    async def test_llm_costs_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/analytics/llm-costs")
        assert response.status_code == 401

    async def test_episode_stats_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/analytics/episode-stats")
        assert response.status_code == 401

    async def test_rss_health_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/analytics/rss-health")
        assert response.status_code == 401

    async def test_user_activity_requires_auth(self, client: AsyncClient):
        """Should return 401 when not authenticated."""
        response = await client.get("/api/v1/admin/analytics/user-activity")
        assert response.status_code == 401


@pytest.mark.asyncio
class TestAuthorization:
    """Authorization tests - 403 when not admin."""

    async def test_llm_costs_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/analytics/llm-costs")
        assert response.status_code == 403

    async def test_episode_stats_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/analytics/episode-stats")
        assert response.status_code == 403

    async def test_rss_health_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/analytics/rss-health")
        assert response.status_code == 403

    async def test_user_activity_requires_admin(self, client_user: AsyncClient):
        """Should return 403 for non-admin users."""
        response = await client_user.get("/api/v1/admin/analytics/user-activity")
        assert response.status_code == 403


@pytest.mark.asyncio
class TestSecurityValidation:
    """Security validation tests - SQL injection, XSS."""

    async def test_sql_injection_in_date_range(self, client_admin: AsyncClient):
        """Should handle SQL injection attempts safely."""
        malicious = "'; DROP TABLE users; --"
        response = await client_admin.get(
            "/api/v1/admin/analytics/llm-costs",
            params={"date_range": malicious}
        )
        # Should either reject (400/422) or handle safely (200)
        assert response.status_code in [200, 400, 422]


@pytest.mark.asyncio
class TestLLMCostsEndpoint:
    """Tests for LLM costs analytics endpoint."""

    async def test_llm_costs_default_range(self, client_admin: AsyncClient, session: AsyncSession):
        """Should return LLM costs for default 30-day range."""
        # Create test LLM usage logs
        now = datetime.utcnow()
        for i in range(3):
            log = LLMUsageLog(
                provider="ollama",
                model_used="llama3.1",
                operation_type="classification",
                input_tokens=100,
                output_tokens=50,
                total_tokens=150,
                cost_usd=0.0,  # Ollama is self-hosted
                created_date=now - timedelta(days=i)
            )
            session.add(log)
        await session.commit()

        response = await client_admin.get("/api/v1/admin/analytics/llm-costs")

        assert response.status_code == 200
        data = response.json()
        assert "costsByProvider" in data
        assert "totalCost" in data
        assert "totalRequests" in data
        assert "totalTokens" in data
        assert data["dateRange"] == "30days"

    async def test_llm_costs_custom_date_range(self, client_admin: AsyncClient):
        """Should return LLM costs for custom date range."""
        start_date = (datetime.utcnow() - timedelta(days=7)).date().isoformat()
        end_date = datetime.utcnow().date().isoformat()

        response = await client_admin.get(
            "/api/v1/admin/analytics/llm-costs",
            params={
                "date_range": "custom",
                "start_date": start_date,
                "end_date": end_date
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["dateRange"] == "custom"
        assert data["periodStart"] == start_date
        assert data["periodEnd"] == end_date

    async def test_llm_costs_csv_export(self, client_admin: AsyncClient, session: AsyncSession):
        """Should export LLM costs as CSV."""
        # Create test data
        log = LLMUsageLog(
            provider="ollama",
            model_used="llama3.1",
            operation_type="classification",
            input_tokens=100,
            output_tokens=50,
            total_tokens=150,
            cost_usd=0.0
        )
        session.add(log)
        await session.commit()

        response = await client_admin.get(
            "/api/v1/admin/analytics/llm-costs",
            params={"export": "csv"}
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"
        assert "Content-Disposition" in response.headers
        assert "llm_costs" in response.headers["Content-Disposition"]

    async def test_llm_costs_invalid_date_range(self, client_admin: AsyncClient):
        """Should return 400 for invalid date range."""
        response = await client_admin.get(
            "/api/v1/admin/analytics/llm-costs",
            params={"date_range": "invalid_range"}
        )

        assert response.status_code == 400


@pytest.mark.asyncio
class TestEpisodeStatsEndpoint:
    """Tests for episode statistics endpoint."""

    async def test_episode_stats_success(self, client_admin: AsyncClient, session: AsyncSession, sample_podcast):
        """Should return episode statistics."""
        # Create test episodes
        for i, status in enumerate(["completed", "completed", "failed", "pending"]):
            episode = Episode(
                podcast_id=sample_podcast.podcast_id,
                episode_number=i + 1,
                title=f"Episode {i+1}",
                status=status,
                created_date=datetime.utcnow() - timedelta(days=i)
            )
            session.add(episode)
        await session.commit()

        response = await client_admin.get("/api/v1/admin/analytics/episode-stats")

        assert response.status_code == 200
        data = response.json()
        assert "totalEpisodes" in data
        assert "statusBreakdown" in data
        assert "successRate" in data
        assert "averageGenerationTimeMinutes" in data
        assert data["totalEpisodes"] >= 4

    async def test_episode_stats_csv_export(self, client_admin: AsyncClient):
        """Should export episode stats as CSV."""
        response = await client_admin.get(
            "/api/v1/admin/analytics/episode-stats",
            params={"export": "csv"}
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"


@pytest.mark.asyncio
class TestRSSHealthEndpoint:
    """Tests for RSS health monitoring endpoint."""

    async def test_rss_health_success(self, client_admin: AsyncClient, session: AsyncSession):
        """Should return RSS health metrics."""
        # Create test RSS source
        from datetime import timezone

        now = datetime.now(timezone.utc)
        source = RSSSource(
            rss_name="Test Feed",
            feed_url="https://example.com/feed",
            is_active=True,
            last_fetched_date=now
        )
        session.add(source)
        await session.flush()

        # Create fetch job
        job = RSSFetchJob(
            source_id=source.rss_id,
            status="completed",
            articles_fetched=10,
            started_at=now,
            completed_at=now
        )
        session.add(job)
        await session.commit()

        response = await client_admin.get("/api/v1/admin/analytics/rss-health")

        assert response.status_code == 200
        data = response.json()
        assert "totalSources" in data
        assert "activeSources" in data
        assert "staleSources" in data
        assert "overallFetchSuccessRate" in data
        assert "sourceStats" in data

    async def test_rss_health_csv_export(self, client_admin: AsyncClient):
        """Should export RSS health as CSV."""
        response = await client_admin.get(
            "/api/v1/admin/analytics/rss-health",
            params={"export": "csv"}
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"


@pytest.mark.asyncio
class TestUserActivityEndpoint:
    """Tests for user activity analytics endpoint."""

    async def test_user_activity_success(self, client_admin: AsyncClient, session: AsyncSession):
        """Should return user activity metrics."""
        response = await client_admin.get("/api/v1/admin/analytics/user-activity")

        assert response.status_code == 200
        data = response.json()
        assert "totalUsers" in data
        assert "activeUsersToday" in data
        assert "activeUsers7Days" in data
        assert "activeUsers30Days" in data
        assert "newUsersToday" in data
        assert "newUsers7Days" in data
        assert "newUsers30Days" in data
        assert "userGrowthData" in data

    async def test_user_activity_csv_export(self, client_admin: AsyncClient):
        """Should export user activity as CSV."""
        response = await client_admin.get(
            "/api/v1/admin/analytics/user-activity",
            params={"export": "csv"}
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"
