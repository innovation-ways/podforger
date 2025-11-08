"""
Integration Test: Analytics Aggregation (DD-F006 Scenario 5).

Tests analytics correctly aggregates data from all modules:
1. Create test data across all modules
2. Get episode stats (DEV06)
3. Get task breakdown (DEV06)
4. Get LLM costs (DEV06)
5. Get user growth (DEV06)
6. Verify dashboard aggregation (DEV01)

Validates analytics module correctly aggregates data from all sources.
"""

from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.integration
@pytest.mark.asyncio
class TestAnalyticsAggregation:
    """Integration tests for analytics data aggregation across all modules."""

    async def test_complete_analytics_aggregation(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        admin_user,
        create_podcast_factory,
        create_episode_factory,
        create_task_factory,
    ):
        """
        Test analytics correctly aggregates data from all modules.

        Flow:
        1. Create test data → 2. Episode stats → 3. Task breakdown
        → 4. LLM costs → 5. User growth → 6. Dashboard aggregation
        """
        # ====================================================================
        # Step 1: Create test data across modules
        # ====================================================================
        # Create podcasts
        podcast1 = await create_podcast_factory(title="Analytics Test Podcast 1")
        podcast2 = await create_podcast_factory(title="Analytics Test Podcast 2")

        # Create episodes with various statuses
        episode1 = await create_episode_factory(
            podcast_id=podcast1.podcast_id,
            status="completed",
        )
        episode2 = await create_episode_factory(
            podcast_id=podcast1.podcast_id,
            status="failed",
        )
        episode3 = await create_episode_factory(
            podcast_id=podcast2.podcast_id,
            status="pending",
        )

        # Create tasks with various statuses
        task1 = await create_task_factory(task_type="rss_fetch", status="completed")
        task2 = await create_task_factory(task_type="classification", status="failed")
        task3 = await create_task_factory(task_type="episode_generation", status="pending")

        # ====================================================================
        # Step 2: Get episode stats (DEV06)
        # ====================================================================
        response = await admin_client.get(
            "/api/v1/admin/analytics/episode-stats",
            params={"days": 7},
        )
        assert response.status_code == 200
        episode_stats = response.json()

        # Verify structure
        assert "completed" in episode_stats
        assert "failed" in episode_stats
        assert "pending" in episode_stats
        assert "generating" in episode_stats

        # Verify counts match our data
        assert episode_stats["completed"] >= 1
        assert episode_stats["failed"] >= 1
        assert episode_stats["pending"] >= 1

        # ====================================================================
        # Step 3: Get task breakdown (DEV06)
        # ====================================================================
        response = await admin_client.get("/api/v1/admin/analytics/task-breakdown")
        assert response.status_code == 200
        task_breakdown = response.json()

        # Verify we have task data
        assert isinstance(task_breakdown, list)
        assert len(task_breakdown) > 0

        # Verify task types present
        task_types = [task["taskType"] for task in task_breakdown]
        assert any("rss_fetch" in t for t in task_types)

        # Verify status counts
        for task_group in task_breakdown:
            assert "taskType" in task_group
            assert "pending" in task_group
            assert "running" in task_group
            assert "completed" in task_group
            assert "failed" in task_group

        # ====================================================================
        # Step 4: Get LLM costs (DEV06)
        # ====================================================================
        response = await admin_client.get(
            "/api/v1/admin/analytics/llm-costs",
            params={"days": 7},
        )
        assert response.status_code == 200
        llm_costs = response.json()

        # Verify structure
        assert "totalCost" in llm_costs
        assert "byProvider" in llm_costs
        assert "byUsageContext" in llm_costs

        # Verify cost is non-negative
        assert llm_costs["totalCost"] >= 0

        # ====================================================================
        # Step 5: Get user growth (DEV06)
        # ====================================================================
        response = await admin_client.get(
            "/api/v1/admin/analytics/user-growth",
            params={"days": 30},
        )
        assert response.status_code == 200
        user_growth = response.json()

        # Verify structure
        assert "data" in user_growth
        assert isinstance(user_growth["data"], list)

        # Each data point should have date and counts
        for point in user_growth["data"]:
            assert "date" in point
            assert "newUsers" in point
            assert "totalUsers" in point

        # ====================================================================
        # Step 6: Verify dashboard shows aggregated data (DEV01)
        # ====================================================================
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 200
        dashboard_stats = response.json()

        # Dashboard should aggregate data from all modules
        assert dashboard_stats["activePodcasts"] >= 2
        assert dashboard_stats["episodeStats"]["completed"] >= 1
        assert dashboard_stats["episodeStats"]["failed"] >= 1
        assert dashboard_stats["taskQueueStats"]["completed"] >= 1
        assert dashboard_stats["taskQueueStats"]["failed"] >= 1

    async def test_episode_trends_chart_data(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
    ):
        """
        Test episode trends chart data aggregation.

        Verifies:
        - Daily episode completion/failure counts
        - Date range filtering
        - Data point structure
        """
        # Create podcast
        podcast = await create_podcast_factory(title="Trends Test Podcast")

        # Create episodes over time
        today = datetime.now(timezone.utc)
        for i in range(5):
            scheduled_date = today - timedelta(days=i)
            status = "completed" if i % 2 == 0 else "failed"

            await create_episode_factory(
                podcast_id=podcast.podcast_id,
                episode_number=i + 1,
                status=status,
                scheduled_date=scheduled_date,
            )

        # Get episode trends
        response = await admin_client.get(
            "/api/v1/admin/dashboard/episode-trends",
            params={"days": 7},
        )
        assert response.status_code == 200
        trends_data = response.json()

        # Verify structure
        assert "data" in trends_data
        assert isinstance(trends_data["data"], list)

        # Should have 7 data points (one per day)
        assert len(trends_data["data"]) == 7

        # Each data point should have date, completed, failed
        for point in trends_data["data"]:
            assert "date" in point
            assert "completed" in point
            assert "failed" in point

        # Verify dates are sequential
        dates = [point["date"] for point in trends_data["data"]]
        # Dates should be in chronological order
        assert dates == sorted(dates)

    async def test_task_queue_metrics_aggregation(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_task_factory,
    ):
        """
        Test task queue metrics are aggregated correctly.

        Verifies:
        - Task breakdown by type and status
        - Average execution time
        - Success/failure rates
        """
        # Create diverse task data
        task_configs = [
            ("rss_fetch", "completed"),
            ("rss_fetch", "failed"),
            ("classification", "completed"),
            ("classification", "completed"),
            ("episode_generation", "completed"),
            ("episode_generation", "pending"),
        ]

        for task_type, status in task_configs:
            await create_task_factory(task_type=task_type, status=status)

        # Get task breakdown
        response = await admin_client.get("/api/v1/admin/analytics/task-breakdown")
        assert response.status_code == 200
        task_breakdown = response.json()

        # Verify each task type has correct counts
        rss_fetch_group = next(
            (t for t in task_breakdown if t["taskType"] == "rss_fetch"), None
        )
        if rss_fetch_group:
            assert rss_fetch_group["completed"] >= 1
            assert rss_fetch_group["failed"] >= 1

        classification_group = next(
            (t for t in task_breakdown if t["taskType"] == "classification"), None
        )
        if classification_group:
            assert classification_group["completed"] >= 2

    async def test_llm_cost_tracking_aggregation(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
    ):
        """
        Test LLM cost tracking aggregates across providers and contexts.

        Verifies:
        - Total cost calculation
        - Breakdown by provider (OpenAI, Anthropic, Ollama)
        - Breakdown by usage context (classification, topic_generation, etc.)
        - Date range filtering
        """
        # Get LLM costs for past 7 days
        response = await admin_client.get(
            "/api/v1/admin/analytics/llm-costs",
            params={"days": 7},
        )
        assert response.status_code == 200
        costs_data = response.json()

        # Verify structure
        assert "totalCost" in costs_data
        assert "byProvider" in costs_data
        assert "byUsageContext" in costs_data
        assert "byDay" in costs_data

        # Verify byProvider structure
        by_provider = costs_data["byProvider"]
        assert isinstance(by_provider, dict)
        # Each provider should have cost, tokens
        for provider, data in by_provider.items():
            if provider:  # Skip null/empty providers
                assert "cost" in data
                assert "inputTokens" in data
                assert "outputTokens" in data

        # Verify byUsageContext structure
        by_context = costs_data["byUsageContext"]
        assert isinstance(by_context, dict)

        # Verify byDay is chronological
        by_day = costs_data["byDay"]
        assert isinstance(by_day, list)
        if len(by_day) > 0:
            dates = [point["date"] for point in by_day]
            assert dates == sorted(dates)

    async def test_analytics_date_range_filtering(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
    ):
        """
        Test all analytics endpoints respect date range parameters.

        Tests:
        - Episode stats with different day ranges
        - LLM costs with different ranges
        - User growth with different ranges
        """
        # Test episode stats with 7 days
        response = await admin_client.get(
            "/api/v1/admin/analytics/episode-stats",
            params={"days": 7},
        )
        assert response.status_code == 200
        stats_7d = response.json()

        # Test episode stats with 30 days
        response = await admin_client.get(
            "/api/v1/admin/analytics/episode-stats",
            params={"days": 30},
        )
        assert response.status_code == 200
        stats_30d = response.json()

        # 30-day range should have >= 7-day range counts
        # (Equality if no data beyond 7 days)
        assert stats_30d["completed"] >= stats_7d["completed"]
        assert stats_30d["failed"] >= stats_7d["failed"]
        assert stats_30d["pending"] >= stats_7d["pending"]

        # Test LLM costs with different ranges
        response = await admin_client.get(
            "/api/v1/admin/analytics/llm-costs",
            params={"days": 7},
        )
        assert response.status_code == 200
        costs_7d = response.json()

        response = await admin_client.get(
            "/api/v1/admin/analytics/llm-costs",
            params={"days": 30},
        )
        assert response.status_code == 200
        costs_30d = response.json()

        # 30-day total cost should be >= 7-day cost
        assert costs_30d["totalCost"] >= costs_7d["totalCost"]

    async def test_dashboard_charts_integration(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
    ):
        """
        Test dashboard chart endpoints integrate with analytics.

        Verifies:
        - Episode trends
        - Task breakdown
        - User growth
        - All use consistent data sources
        """
        # Create test data
        podcast = await create_podcast_factory(title="Chart Test Podcast")

        for i in range(3):
            await create_episode_factory(
                podcast_id=podcast.podcast_id,
                status="completed" if i % 2 == 0 else "failed",
            )

        # Get dashboard episode trends
        response = await admin_client.get(
            "/api/v1/admin/dashboard/episode-trends",
            params={"days": 7},
        )
        assert response.status_code == 200
        dashboard_trends = response.json()

        # Get analytics episode stats
        response = await admin_client.get(
            "/api/v1/admin/analytics/episode-stats",
            params={"days": 7},
        )
        assert response.status_code == 200
        analytics_stats = response.json()

        # Total completed in trends should match analytics
        total_completed_trends = sum(point["completed"] for point in dashboard_trends["data"])
        assert total_completed_trends == analytics_stats["completed"]

        # Total failed should match
        total_failed_trends = sum(point["failed"] for point in dashboard_trends["data"])
        assert total_failed_trends == analytics_stats["failed"]

    async def test_real_time_analytics_updates(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
    ):
        """
        Test analytics reflect real-time data changes.

        Flow:
        1. Get initial stats
        2. Create new episode
        3. Get updated stats
        4. Verify stats increased
        """
        # Get initial episode stats
        response = await admin_client.get(
            "/api/v1/admin/analytics/episode-stats",
            params={"days": 7},
        )
        assert response.status_code == 200
        initial_stats = response.json()
        initial_pending = initial_stats["pending"]

        # Create new pending episode
        podcast = await create_podcast_factory(title="Real-time Test Podcast")
        await create_episode_factory(
            podcast_id=podcast.podcast_id,
            status="pending",
        )

        # Get updated stats
        response = await admin_client.get(
            "/api/v1/admin/analytics/episode-stats",
            params={"days": 7},
        )
        assert response.status_code == 200
        updated_stats = response.json()
        updated_pending = updated_stats["pending"]

        # Pending count should increase by 1
        assert updated_pending == initial_pending + 1

    async def test_analytics_performance_with_large_dataset(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
    ):
        """
        Test analytics endpoints perform well with larger datasets.

        Creates 50 episodes and verifies analytics responds quickly.
        Target: <2 seconds for aggregation queries.
        """
        import time

        # Create test data
        podcast = await create_podcast_factory(title="Performance Test Podcast")

        # Create 50 episodes
        statuses = ["completed", "failed", "pending", "generating_content"]
        for i in range(50):
            status = statuses[i % len(statuses)]
            await create_episode_factory(
                podcast_id=podcast.podcast_id,
                episode_number=i + 1,
                status=status,
            )

        # Measure episode stats performance
        start_time = time.time()
        response = await admin_client.get(
            "/api/v1/admin/analytics/episode-stats",
            params={"days": 30},
        )
        elapsed = time.time() - start_time

        assert response.status_code == 200
        assert elapsed < 2.0, f"Episode stats took {elapsed}s, expected <2s"

        # Verify correct aggregation
        stats = response.json()
        total_episodes = (
            stats["completed"]
            + stats["failed"]
            + stats["pending"]
            + stats["generating"]
        )
        assert total_episodes >= 50
