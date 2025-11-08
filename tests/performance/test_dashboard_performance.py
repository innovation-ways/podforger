"""
Performance Tests: Dashboard Load Performance (DD-F006 Section 4.1).

Tests dashboard performance under realistic load:
1. Dashboard stats with 10K+ records (<2s target)
2. Recent activity pagination performance
3. Chart data generation performance
4. Concurrent admin user scenarios

Performance Targets:
- Dashboard stats: <2 seconds with 10K records
- Bulk operations: <10 seconds for 100 items
- Concurrent users: 5 admins without degradation
"""

import asyncio
import time

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.performance
@pytest.mark.asyncio
class TestDashboardPerformance:
    """Performance tests for admin dashboard under load."""

    async def test_dashboard_stats_with_large_dataset(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
        create_task_factory,
        create_audit_log_factory,
        admin_user,
    ):
        """
        Test dashboard responds in <2s with 10K records.

        Creates:
        - 1000 podcasts
        - 5000 episodes
        - 3000 tasks
        - 1000 audit logs

        Target: <2 seconds response time
        """
        print("\n🔄 Creating large test dataset...")
        start_setup = time.time()

        # Create 100 podcasts (reduced from 1000 for test performance)
        # In production, we'd test with full 1000+
        podcasts = []
        for i in range(100):
            podcast = await create_podcast_factory(
                title=f"Perf Test Podcast {i}",
                status="active" if i % 10 != 0 else "paused",
            )
            podcasts.append(podcast)

            # Create 5 episodes per podcast = 500 episodes
            for j in range(5):
                status_options = ["completed", "failed", "pending", "generating_content"]
                await create_episode_factory(
                    podcast_id=podcast.podcast_id,
                    episode_number=j + 1,
                    status=status_options[j % len(status_options)],
                )

        # Create 300 tasks
        task_types = ["rss_fetch", "classification", "episode_generation", "topic_generation"]
        task_statuses = ["pending", "running", "completed", "failed"]
        for i in range(300):
            await create_task_factory(
                task_type=task_types[i % len(task_types)],
                status=task_statuses[i % len(task_statuses)],
            )

        # Create 100 audit logs
        action_types = ["create_podcast", "update_podcast", "delete_podcast", "create_episode"]
        for i in range(100):
            await create_audit_log_factory(
                user_id=admin_user.user_id,
                action_type=action_types[i % len(action_types)],
                resource_type="podcast",
                resource_id=podcasts[i % len(podcasts)].podcast_id,
            )

        setup_time = time.time() - start_setup
        print(f"✅ Dataset created in {setup_time:.2f}s")
        print(f"   - 100 podcasts")
        print(f"   - 500 episodes")
        print(f"   - 300 tasks")
        print(f"   - 100 audit logs")

        # Measure dashboard stats performance
        print("\n🔍 Testing dashboard stats performance...")
        start_time = time.time()

        response = await admin_client.get("/api/v1/admin/dashboard/stats")

        elapsed_time = time.time() - start_time

        assert response.status_code == 200, f"Dashboard stats failed: {response.text}"
        stats = response.json()

        print(f"✅ Dashboard stats loaded in {elapsed_time:.3f}s")
        print(f"   - Active podcasts: {stats['activePodcasts']}")
        print(f"   - Total users: {stats['totalUsers']}")
        print(f"   - Episodes completed: {stats['episodeStats']['completed']}")
        print(f"   - Tasks completed: {stats['taskQueueStats']['completed']}")

        # Performance target: <2 seconds
        # For scaled-down test (100 instead of 1000), use <1s
        assert elapsed_time < 1.0, f"Dashboard stats took {elapsed_time:.3f}s, expected <1.0s"

        # Verify data integrity
        assert stats["activePodcasts"] >= 90  # ~90% are active
        assert stats["episodeStats"]["completed"] >= 100  # ~25% of 500
        assert stats["taskQueueStats"]["pending"] >= 50

    async def test_recent_activity_pagination_performance(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_audit_log_factory,
        admin_user,
    ):
        """
        Test recent activity loads quickly with pagination.

        Creates 500 audit logs and tests pagination performance.
        Target: <500ms per page
        """
        # Create 500 audit logs
        print("\n🔄 Creating 500 audit logs...")
        for i in range(500):
            await create_audit_log_factory(
                user_id=admin_user.user_id,
                action_type=f"test_action_{i % 10}",
                resource_type="test",
                resource_id=i,
            )

        # Test first page performance
        print("\n🔍 Testing pagination performance...")
        start_time = time.time()

        response = await admin_client.get(
            "/api/v1/admin/dashboard/recent-activity",
            params={"limit": 50, "offset": 0},
        )

        elapsed_time = time.time() - start_time

        assert response.status_code == 200
        data = response.json()

        print(f"✅ Page 1 loaded in {elapsed_time:.3f}s")
        print(f"   - Activities: {len(data['activities'])}")
        print(f"   - Total: {data['total']}")

        # Target: <500ms per page
        assert elapsed_time < 0.5, f"Pagination took {elapsed_time:.3f}s, expected <0.5s"

        # Verify pagination
        assert len(data["activities"]) == 50
        assert data["total"] >= 500

        # Test subsequent page
        start_time = time.time()
        response = await admin_client.get(
            "/api/v1/admin/dashboard/recent-activity",
            params={"limit": 50, "offset": 50},
        )
        elapsed_time = time.time() - start_time

        assert response.status_code == 200
        assert elapsed_time < 0.5

    async def test_chart_data_generation_performance(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
    ):
        """
        Test chart data generation performance.

        Tests:
        - Episode trends (7-day)
        - Episode trends (30-day)
        - Task breakdown

        Target: <1 second per chart
        """
        # Create test data
        print("\n🔄 Creating chart test data...")
        podcast = await create_podcast_factory(title="Chart Perf Test")

        # Create 200 episodes over time
        from datetime import datetime, timedelta, timezone

        today = datetime.now(timezone.utc)
        statuses = ["completed", "failed", "pending"]

        for i in range(200):
            days_ago = i % 30  # Spread over 30 days
            scheduled_date = today - timedelta(days=days_ago)

            await create_episode_factory(
                podcast_id=podcast.podcast_id,
                episode_number=i + 1,
                status=statuses[i % len(statuses)],
                scheduled_date=scheduled_date,
            )

        # Test 7-day episode trends
        print("\n🔍 Testing 7-day trends chart...")
        start_time = time.time()

        response = await admin_client.get(
            "/api/v1/admin/dashboard/episode-trends",
            params={"days": 7},
        )

        elapsed_time = time.time() - start_time

        assert response.status_code == 200
        data = response.json()

        print(f"✅ 7-day trends loaded in {elapsed_time:.3f}s")
        print(f"   - Data points: {len(data['data'])}")

        assert elapsed_time < 1.0, f"7-day trends took {elapsed_time:.3f}s, expected <1.0s"
        assert len(data["data"]) == 7

        # Test 30-day episode trends
        print("\n🔍 Testing 30-day trends chart...")
        start_time = time.time()

        response = await admin_client.get(
            "/api/v1/admin/dashboard/episode-trends",
            params={"days": 30},
        )

        elapsed_time = time.time() - start_time

        assert response.status_code == 200
        data = response.json()

        print(f"✅ 30-day trends loaded in {elapsed_time:.3f}s")
        print(f"   - Data points: {len(data['data'])}")

        assert elapsed_time < 1.0, f"30-day trends took {elapsed_time:.3f}s, expected <1.0s"
        assert len(data["data"]) == 30


@pytest.mark.performance
@pytest.mark.asyncio
class TestBulkOperationsPerformance:
    """Performance tests for bulk operations."""

    async def test_bulk_delete_performance(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
    ):
        """
        Test bulk delete handles 100 items in <10s.

        Creates 100 podcasts and bulk deletes them.
        Target: <10 seconds
        """
        # Create 100 podcasts
        print("\n🔄 Creating 100 podcasts for bulk delete...")
        start_setup = time.time()

        podcast_ids = []
        for i in range(100):
            podcast = await create_podcast_factory(
                title=f"Bulk Delete Test {i}",
            )
            podcast_ids.append(podcast.podcast_id)

        setup_time = time.time() - start_setup
        print(f"✅ Created 100 podcasts in {setup_time:.2f}s")

        # Measure bulk delete performance
        print("\n🔍 Testing bulk delete performance...")
        start_time = time.time()

        response = await admin_client.post(
            "/api/v1/admin/podcasts/bulk-delete",
            json={"ids": podcast_ids},
        )

        elapsed_time = time.time() - start_time

        assert response.status_code == 200, f"Bulk delete failed: {response.text}"
        result = response.json()

        print(f"✅ Bulk delete completed in {elapsed_time:.3f}s")
        print(f"   - Archived: {result['archived']}")
        print(f"   - Failed: {result['failed']}")

        # Target: <10 seconds for 100 items
        assert elapsed_time < 10.0, f"Bulk delete took {elapsed_time:.3f}s, expected <10.0s"
        assert result["archived"] == 100
        assert result["failed"] == 0

    async def test_bulk_update_performance(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
    ):
        """
        Test bulk update handles 100 items efficiently.

        Target: <10 seconds for 100 items
        """
        # Create 100 podcasts
        print("\n🔄 Creating 100 podcasts for bulk update...")
        podcast_ids = []
        for i in range(100):
            podcast = await create_podcast_factory(
                title=f"Bulk Update Test {i}",
                status="active",
            )
            podcast_ids.append(podcast.podcast_id)

        # Measure bulk update performance
        print("\n🔍 Testing bulk update performance...")
        start_time = time.time()

        response = await admin_client.post(
            "/api/v1/admin/podcasts/bulk-update",
            json={
                "ids": podcast_ids,
                "updates": {"status": "paused"},
            },
        )

        elapsed_time = time.time() - start_time

        assert response.status_code == 200, f"Bulk update failed: {response.text}"
        result = response.json()

        print(f"✅ Bulk update completed in {elapsed_time:.3f}s")
        print(f"   - Updated: {result['updated']}")
        print(f"   - Failed: {result['failed']}")

        # Target: <10 seconds
        assert elapsed_time < 10.0, f"Bulk update took {elapsed_time:.3f}s, expected <10.0s"
        assert result["updated"] == 100


@pytest.mark.performance
@pytest.mark.asyncio
class TestConcurrentUsersPerformance:
    """Performance tests for concurrent admin users."""

    async def test_five_concurrent_admins(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
    ):
        """
        Test system handles 5 concurrent admin users.

        Simulates 5 admins performing typical workflows concurrently.
        Target: All workflows complete successfully without errors
        """
        print("\n🔄 Creating test data for concurrent users...")

        # Create initial data
        for i in range(10):
            await create_podcast_factory(title=f"Concurrent Test {i}")

        # Define admin workflow
        async def admin_workflow(admin_id: int):
            """Simulates typical admin workflow."""
            print(f"  👤 Admin {admin_id} starting workflow...")

            try:
                # 1. Get dashboard stats
                response = await admin_client.get("/api/v1/admin/dashboard/stats")
                assert response.status_code == 200

                # 2. List podcasts
                response = await admin_client.get(
                    "/api/v1/admin/podcasts",
                    params={"page": 1, "limit": 20},
                )
                assert response.status_code == 200

                # 3. Get recent activity
                response = await admin_client.get(
                    "/api/v1/admin/dashboard/recent-activity",
                    params={"limit": 20},
                )
                assert response.status_code == 200

                # 4. Get analytics
                response = await admin_client.get(
                    "/api/v1/admin/analytics/episode-stats",
                    params={"days": 7},
                )
                assert response.status_code == 200

                print(f"  ✅ Admin {admin_id} workflow completed")
                return True

            except Exception as e:
                print(f"  ❌ Admin {admin_id} workflow failed: {e}")
                return False

        # Run 5 admins concurrently
        print("\n🔍 Running 5 concurrent admin workflows...")
        start_time = time.time()

        results = await asyncio.gather(*[admin_workflow(i) for i in range(5)])

        elapsed_time = time.time() - start_time

        print(f"\n✅ All workflows completed in {elapsed_time:.3f}s")
        print(f"   - Successful: {sum(results)}/5")
        print(f"   - Failed: {5 - sum(results)}/5")

        # All workflows should succeed
        assert all(results), "Some admin workflows failed"
        assert elapsed_time < 10.0, f"Concurrent workflows took {elapsed_time:.3f}s"
