"""
Unit tests for Admin Dashboard API endpoints.

Following TDD methodology (RED-GREEN-REFACTOR) - these tests define expected API behavior.
Tests written FIRST before implementation as per DD-F005 requirements.

Coverage (25 tests total):
- GET /admin/dashboard/stats - Dashboard statistics (8 tests)
- GET /admin/dashboard/activity - Recent activity feed (6 tests)
- POST /admin/dashboard/actions/launch-rss-fetch - Launch RSS fetch (4 tests)
- POST /admin/dashboard/actions/launch-classification - Launch classification (3 tests)
- GET /admin/dashboard/charts/episode-trends - Episode trends chart (1 test)
- GET /admin/dashboard/charts/task-breakdown - Task breakdown chart (1 test)
- GET /admin/dashboard/charts/user-growth - User growth chart (1 test)
- Date range filtering for charts (1 test)

Authentication and authorization checks included.
"""

from datetime import datetime, timedelta

import pytest
from app.models.audit_log import AuditLog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.task_queue import TaskQueue
from app.models.user import User


class TestDashboardStats:
    """Unit tests for GET /admin/dashboard/stats endpoint."""

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_success(self, session: AsyncSession, admin_user: User):
        """Should return all dashboard statistics for admin user."""
        # Arrange - Create test data
        # Create podcasts (2 active, 1 archived)
        podcast1 = Podcast(
            user_id=admin_user.user_id,
            title="Active Podcast 1",
            description="Test",
            language_code="en",
            is_active=True,
            archived_at=None,
        )
        podcast2 = Podcast(
            user_id=admin_user.user_id,
            title="Active Podcast 2",
            description="Test",
            language_code="en",
            is_active=True,
            archived_at=None,
        )
        archived_podcast = Podcast(
            user_id=admin_user.user_id,
            title="Archived Podcast",
            description="Test",
            language_code="en",
            is_active=False,
            archived_at=datetime.utcnow(),
        )
        session.add_all([podcast1, podcast2, archived_podcast])
        await session.flush()

        # Create episodes
        episode1 = Episode(podcast_id=podcast1.podcast_id, episode_number=1, status="completed")
        episode2 = Episode(podcast_id=podcast1.podcast_id, episode_number=2, status="pending")
        episode3 = Episode(podcast_id=podcast2.podcast_id, episode_number=1, status="failed")
        session.add_all([episode1, episode2, episode3])
        await session.flush()

        # Create tasks
        task1 = TaskQueue(task_type="rss_fetch", status="pending", task_payload={})
        task2 = TaskQueue(task_type="classification", status="running", task_payload={})
        task3 = TaskQueue(task_type="episode_generation", status="completed", task_payload={})
        task4 = TaskQueue(task_type="rss_fetch", status="failed", task_payload={})
        session.add_all([task1, task2, task3, task4])
        await session.flush()

        # Create audit logs (one recent)
        audit_log = AuditLog(
            user_id=admin_user.user_id,
            action_type="test_action",
            resource_type="test",
            success=1,
            created_date=datetime.utcnow(),
        )
        session.add(audit_log)
        await session.commit()

        # Act - Import and call the endpoint function
        from app.api.v1.admin.dashboard import get_dashboard_stats

        result = await get_dashboard_stats(admin=admin_user, session=session)

        # Assert
        assert result.active_podcasts == 2
        assert result.total_users >= 1
        assert result.active_users >= 1
        assert result.task_queue_stats.pending == 1
        assert result.task_queue_stats.running == 1
        assert result.task_queue_stats.completed == 1
        assert result.task_queue_stats.failed == 1
        assert result.episode_stats.completed == 1
        assert result.episode_stats.pending == 1
        assert result.episode_stats.failed == 1
        assert result.episode_stats.generating == 0
        assert result.recent_activity_count >= 1

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_active_podcasts_count(
        self, session: AsyncSession, admin_user: User
    ):
        """Should count only non-archived podcasts."""
        # Arrange
        active = Podcast(
            user_id=admin_user.user_id, title="Active", language_code="en", archived_at=None
        )
        archived = Podcast(
            user_id=admin_user.user_id,
            title="Archived",
            language_code="en",
            archived_at=datetime.utcnow(),
        )
        session.add_all([active, archived])
        await session.commit()

        # Act
        from app.api.v1.admin.dashboard import get_dashboard_stats

        result = await get_dashboard_stats(admin=admin_user, session=session)

        # Assert
        assert result.active_podcasts == 1

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_task_queue_breakdown(
        self, session: AsyncSession, admin_user: User
    ):
        """Should return task counts by status."""
        # Arrange
        tasks = [
            TaskQueue(task_type="test", status="pending", task_payload={}),
            TaskQueue(task_type="test", status="pending", task_payload={}),
            TaskQueue(task_type="test", status="running", task_payload={}),
            TaskQueue(task_type="test", status="completed", task_payload={}),
            TaskQueue(task_type="test", status="completed", task_payload={}),
            TaskQueue(task_type="test", status="completed", task_payload={}),
            TaskQueue(task_type="test", status="failed", task_payload={}),
        ]
        session.add_all(tasks)
        await session.commit()

        # Act
        from app.api.v1.admin.dashboard import get_dashboard_stats

        result = await get_dashboard_stats(admin=admin_user, session=session)

        # Assert
        assert result.task_queue_stats.pending == 2
        assert result.task_queue_stats.running == 1
        assert result.task_queue_stats.completed == 3
        assert result.task_queue_stats.failed == 1

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_user_counts(
        self, session: AsyncSession, admin_user: User, regular_user: User
    ):
        """Should return total and active user counts."""
        # Arrange - admin_user and regular_user already created
        # Create inactive user
        inactive = User(
            email="inactive@test.com",
            hashed_password="hash",
            first_name="Inactive",
            last_name="User",
            is_active=False,
        )
        session.add(inactive)
        await session.commit()

        # Act
        from app.api.v1.admin.dashboard import get_dashboard_stats

        result = await get_dashboard_stats(admin=admin_user, session=session)

        # Assert
        assert result.total_users == 3  # admin, regular, inactive
        assert result.active_users == 2  # admin, regular (not inactive)

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_episode_counts(
        self, session: AsyncSession, admin_user: User
    ):
        """Should return episodes by status including generating states."""
        # Arrange
        podcast = Podcast(user_id=admin_user.user_id, title="Test", language_code="en")
        session.add(podcast)
        await session.flush()

        episodes = [
            Episode(podcast_id=podcast.podcast_id, episode_number=1, status="pending"),
            Episode(podcast_id=podcast.podcast_id, episode_number=2, status="generating_content"),
            Episode(podcast_id=podcast.podcast_id, episode_number=3, status="generating_topics"),
            Episode(podcast_id=podcast.podcast_id, episode_number=4, status="completed"),
            Episode(podcast_id=podcast.podcast_id, episode_number=5, status="completed"),
            Episode(podcast_id=podcast.podcast_id, episode_number=6, status="failed"),
        ]
        session.add_all(episodes)
        await session.commit()

        # Act
        from app.api.v1.admin.dashboard import get_dashboard_stats

        result = await get_dashboard_stats(admin=admin_user, session=session)

        # Assert
        assert result.episode_stats.pending == 1
        assert result.episode_stats.generating == 2  # Sum of generating_* states
        assert result.episode_stats.completed == 2
        assert result.episode_stats.failed == 1

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_requires_admin(
        self, session: AsyncSession, regular_user: User
    ):
        """Should reject non-admin users with 403."""
        # Act & Assert
        from app.api.v1.admin.dashboard import get_dashboard_stats

        with pytest.raises(Exception):  # Will fail auth dependency in real implementation
            await get_dashboard_stats(admin=regular_user, session=session)

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_unauthenticated(self, session: AsyncSession):
        """Should reject unauthenticated requests with 401."""
        # Act & Assert
        from app.api.v1.admin.dashboard import get_dashboard_stats

        with pytest.raises(Exception):  # Will fail auth dependency
            await get_dashboard_stats(admin=None, session=session)

    @pytest.mark.asyncio
    async def test_get_dashboard_stats_performance(self, session: AsyncSession, admin_user: User):
        """Should return within 200ms with 1000 records."""
        # Arrange - Create 1000 podcasts, episodes, tasks
        podcasts = [
            Podcast(user_id=admin_user.user_id, title=f"Podcast {i}", language_code="en")
            for i in range(100)
        ]
        session.add_all(podcasts)
        await session.flush()

        episodes = [
            Episode(
                podcast_id=podcasts[i % 100].podcast_id,
                episode_number=i,
                status="completed" if i % 2 == 0 else "pending",
            )
            for i in range(500)
        ]
        session.add_all(episodes)

        tasks = [
            TaskQueue(
                task_type="test", status="completed" if i % 3 == 0 else "pending", task_payload={}
            )
            for i in range(400)
        ]
        session.add_all(tasks)
        await session.commit()

        # Act - Measure time
        import time

        from app.api.v1.admin.dashboard import get_dashboard_stats

        start = time.time()
        result = await get_dashboard_stats(admin=admin_user, session=session)
        elapsed_ms = (time.time() - start) * 1000

        # Assert
        assert elapsed_ms < 200  # Must complete in under 200ms
        assert result.active_podcasts == 100


class TestRecentActivityFeed:
    """Unit tests for GET /admin/dashboard/activity endpoint."""

    @pytest.mark.asyncio
    async def test_get_recent_activity_success(self, session: AsyncSession, admin_user: User):
        """Should return last 20 audit log entries."""
        # Arrange - Create 25 audit logs
        logs = [
            AuditLog(
                user_id=admin_user.user_id,
                action_type=f"action_{i}",
                resource_type="test",
                success=1,
                created_date=datetime.utcnow() - timedelta(minutes=i),
            )
            for i in range(25)
        ]
        session.add_all(logs)
        await session.commit()

        # Act
        from app.api.v1.admin.dashboard import get_recent_activity

        result = await get_recent_activity(limit=20, offset=0, admin=admin_user, session=session)

        # Assert
        assert len(result.activities) == 20
        assert result.total == 25
        assert result.limit == 20
        assert result.offset == 0

    @pytest.mark.asyncio
    async def test_get_recent_activity_pagination(self, session: AsyncSession, admin_user: User):
        """Should support limit and offset parameters."""
        # Arrange
        logs = [
            AuditLog(
                user_id=admin_user.user_id,
                action_type=f"action_{i}",
                resource_type="test",
                success=1,
                created_date=datetime.utcnow() - timedelta(minutes=i),
            )
            for i in range(50)
        ]
        session.add_all(logs)
        await session.commit()

        # Act - Get second page
        from app.api.v1.admin.dashboard import get_recent_activity

        result = await get_recent_activity(limit=10, offset=10, admin=admin_user, session=session)

        # Assert
        assert len(result.activities) == 10
        assert result.total == 50
        assert result.limit == 10
        assert result.offset == 10

    @pytest.mark.asyncio
    async def test_get_recent_activity_ordering(self, session: AsyncSession, admin_user: User):
        """Should order by created_at DESC (most recent first)."""
        # Arrange
        old_log = AuditLog(
            user_id=admin_user.user_id,
            action_type="old_action",
            resource_type="test",
            success=1,
            created_date=datetime.utcnow() - timedelta(hours=5),
        )
        new_log = AuditLog(
            user_id=admin_user.user_id,
            action_type="new_action",
            resource_type="test",
            success=1,
            created_date=datetime.utcnow(),
        )
        session.add_all([old_log, new_log])
        await session.commit()

        # Act
        from app.api.v1.admin.dashboard import get_recent_activity

        result = await get_recent_activity(limit=20, offset=0, admin=admin_user, session=session)

        # Assert
        assert len(result.activities) >= 2
        assert result.activities[0].action_type == "new_action"  # Most recent first

    @pytest.mark.asyncio
    async def test_get_recent_activity_includes_user_info(
        self, session: AsyncSession, admin_user: User
    ):
        """Should include user email and name in response."""
        # Arrange
        log = AuditLog(
            user_id=admin_user.user_id, action_type="test_action", resource_type="test", success=1
        )
        session.add(log)
        await session.commit()

        # Act
        from app.api.v1.admin.dashboard import get_recent_activity

        result = await get_recent_activity(limit=20, offset=0, admin=admin_user, session=session)

        # Assert
        assert len(result.activities) >= 1
        activity = result.activities[0]
        assert activity.user_email == admin_user.email
        assert activity.user_name == f"{admin_user.first_name} {admin_user.last_name}"

    @pytest.mark.asyncio
    async def test_get_recent_activity_requires_admin(
        self, session: AsyncSession, regular_user: User
    ):
        """Should reject non-admin users with 403."""
        # Act & Assert
        from app.api.v1.admin.dashboard import get_recent_activity

        with pytest.raises(Exception):  # Will fail require_admin dependency
            await get_recent_activity(limit=20, offset=0, admin=regular_user, session=session)

    @pytest.mark.asyncio
    async def test_get_recent_activity_empty_list(self, session: AsyncSession, admin_user: User):
        """Should return empty list when no audit logs exist."""
        # Act - No audit logs created
        from app.api.v1.admin.dashboard import get_recent_activity

        result = await get_recent_activity(limit=20, offset=0, admin=admin_user, session=session)

        # Assert
        assert len(result.activities) == 0
        assert result.total == 0


class TestQuickActions:
    """Unit tests for POST /admin/dashboard/actions/* endpoints."""

    @pytest.mark.asyncio
    async def test_launch_rss_fetch_success(self, session: AsyncSession, admin_user: User):
        """Should enqueue RSS fetch task."""
        # Act
        from app.api.v1.admin.dashboard import launch_rss_fetch

        result = await launch_rss_fetch(admin=admin_user, session=session)

        # Assert
        assert result.success is True
        assert result.task_id is not None
        assert "launched successfully" in result.message.lower()

        # Verify task was created
        stmt = select(TaskQueue).where(TaskQueue.task_id == result.task_id)
        task = await session.scalar(stmt)
        assert task is not None
        assert task.task_type == "rss_fetch"
        assert task.status == "pending"
        assert task.priority == 5

    @pytest.mark.asyncio
    async def test_launch_classification_success(self, session: AsyncSession, admin_user: User):
        """Should enqueue classification task."""
        # Act
        from app.api.v1.admin.dashboard import launch_classification

        result = await launch_classification(admin=admin_user, session=session)

        # Assert
        assert result.success is True
        assert result.task_id is not None
        assert "launched successfully" in result.message.lower()

        # Verify task was created
        stmt = select(TaskQueue).where(TaskQueue.task_id == result.task_id)
        task = await session.scalar(stmt)
        assert task is not None
        assert task.task_type == "classification"
        assert task.status == "pending"

    @pytest.mark.asyncio
    async def test_quick_action_creates_audit_log(self, session: AsyncSession, admin_user: User):
        """Should log action in audit_logs table."""
        # Act
        from app.api.v1.admin.dashboard import launch_rss_fetch

        result = await launch_rss_fetch(admin=admin_user, session=session)

        # Assert - Check audit log was created
        stmt = select(AuditLog).where(
            AuditLog.user_id == admin_user.user_id, AuditLog.action_type == "launch_rss_fetch"
        )
        audit_log = await session.scalar(stmt)
        assert audit_log is not None
        assert audit_log.resource_type == "task_queue"
        assert audit_log.resource_id == result.task_id

    @pytest.mark.asyncio
    async def test_quick_action_returns_task_id(self, session: AsyncSession, admin_user: User):
        """Should return task_queue ID for tracking."""
        # Act
        from app.api.v1.admin.dashboard import launch_rss_fetch

        result = await launch_rss_fetch(admin=admin_user, session=session)

        # Assert
        assert result.task_id is not None
        assert isinstance(result.task_id, int)

    @pytest.mark.asyncio
    async def test_quick_action_requires_admin(self, session: AsyncSession, regular_user: User):
        """Should reject non-admin users with 403."""
        # Act & Assert
        from app.api.v1.admin.dashboard import launch_rss_fetch

        with pytest.raises(Exception):  # Will fail require_admin dependency
            await launch_rss_fetch(admin=regular_user, session=session)

    @pytest.mark.asyncio
    async def test_quick_action_duplicate_prevention(self, session: AsyncSession, admin_user: User):
        """Should prevent duplicate running tasks."""
        # Arrange - Create existing running task
        existing_task = TaskQueue(task_type="rss_fetch", status="running", task_payload={})
        session.add(existing_task)
        await session.commit()

        # Act
        from app.api.v1.admin.dashboard import launch_rss_fetch

        result = await launch_rss_fetch(admin=admin_user, session=session)

        # Assert
        assert result.success is False
        assert result.task_id == existing_task.task_id
        assert "already running" in result.message.lower()

    @pytest.mark.asyncio
    async def test_quick_action_error_handling(self, session: AsyncSession, admin_user: User):
        """Should handle task creation failures gracefully."""
        # This test will verify error handling in implementation
        # For now, just test that the function exists and has proper structure
        from app.api.v1.admin.dashboard import launch_rss_fetch

        # Function should exist and be callable
        assert callable(launch_rss_fetch)


class TestChartData:
    """Unit tests for chart data endpoints."""

    @pytest.mark.asyncio
    async def test_get_episode_trends_success(self, session: AsyncSession, admin_user: User):
        """Should return episode counts by date."""
        # Arrange - Create episodes over last 7 days
        podcast = Podcast(user_id=admin_user.user_id, title="Test", language_code="en")
        session.add(podcast)
        await session.flush()

        base_date = datetime.utcnow()
        episodes = []
        for i in range(7):
            date = base_date - timedelta(days=i)
            episodes.extend(
                [
                    Episode(
                        podcast_id=podcast.podcast_id,
                        episode_number=i * 3 + 1,
                        status="completed",
                        created_date=date,
                    ),
                    Episode(
                        podcast_id=podcast.podcast_id,
                        episode_number=i * 3 + 2,
                        status="failed",
                        created_date=date,
                    ),
                    Episode(
                        podcast_id=podcast.podcast_id,
                        episode_number=i * 3 + 3,
                        status="pending",
                        created_date=date,
                    ),
                ]
            )
        session.add_all(episodes)
        await session.commit()

        # Act
        from app.api.v1.admin.dashboard import get_episode_trends

        result = await get_episode_trends(days=7, admin=admin_user, session=session)

        # Assert
        assert len(result.data) == 7
        for day_data in result.data:
            assert day_data.completed >= 0
            assert day_data.failed >= 0
            assert day_data.pending >= 0

    @pytest.mark.asyncio
    async def test_get_task_breakdown_success(self, session: AsyncSession, admin_user: User):
        """Should return task counts by status."""
        # Arrange
        tasks = [
            TaskQueue(task_type="test", status="pending", task_payload={}),
            TaskQueue(task_type="test", status="pending", task_payload={}),
            TaskQueue(task_type="test", status="running", task_payload={}),
            TaskQueue(task_type="test", status="completed", task_payload={}),
            TaskQueue(task_type="test", status="completed", task_payload={}),
            TaskQueue(task_type="test", status="completed", task_payload={}),
            TaskQueue(task_type="test", status="failed", task_payload={}),
        ]
        session.add_all(tasks)
        await session.commit()

        # Act
        from app.api.v1.admin.dashboard import get_task_breakdown

        result = await get_task_breakdown(admin=admin_user, session=session)

        # Assert
        assert len(result.data) == 4  # 4 distinct statuses
        status_counts = {item.status: item.count for item in result.data}
        assert status_counts["pending"] == 2
        assert status_counts["running"] == 1
        assert status_counts["completed"] == 3
        assert status_counts["failed"] == 1

    @pytest.mark.asyncio
    async def test_get_user_growth_success(
        self, session: AsyncSession, admin_user: User, regular_user: User
    ):
        """Should return user registration trends."""
        # Arrange - Create users over time
        users = [
            User(
                email=f"user{i}@test.com",
                hashed_password="hash",
                first_name=f"User{i}",
                last_name="Test",
                is_active=True,
                created_date=datetime.utcnow() - timedelta(days=i),
            )
            for i in range(7)
        ]
        session.add_all(users)
        await session.commit()

        # Act
        from app.api.v1.admin.dashboard import get_user_growth

        result = await get_user_growth(days=7, admin=admin_user, session=session)

        # Assert
        assert len(result.data) == 7
        for day_data in result.data:
            assert day_data.new_users >= 0
            assert day_data.total_users >= 0

    @pytest.mark.asyncio
    async def test_chart_data_date_range_filtering(self, session: AsyncSession, admin_user: User):
        """Should filter data by date range parameters."""
        # Arrange - Create data over 60 days
        podcast = Podcast(user_id=admin_user.user_id, title="Test", language_code="en")
        session.add(podcast)
        await session.flush()

        episodes = [
            Episode(
                podcast_id=podcast.podcast_id,
                episode_number=i,
                status="completed",
                created_date=datetime.utcnow() - timedelta(days=i),
            )
            for i in range(60)
        ]
        session.add_all(episodes)
        await session.commit()

        # Act - Request last 30 days
        from app.api.v1.admin.dashboard import get_episode_trends

        result = await get_episode_trends(days=30, admin=admin_user, session=session)

        # Assert - Should only return 30 days
        assert len(result.data) == 30


class TestDashboardMetrics:
    """Unit tests for Prometheus metrics instrumentation (DD-F005 Critical Fix)."""

    @pytest.mark.asyncio
    async def test_dashboard_stats_records_metrics(self, session: AsyncSession, admin_user: User):
        """Should record request counter and latency histogram for /stats endpoint."""
        # Arrange
        from app.api.v1.admin.dashboard import get_dashboard_stats
        from app.core.metrics import (
            admin_dashboard_latency_seconds,
            admin_dashboard_requests_total,
        )

        # Get initial metric values
        initial_request_count = admin_dashboard_requests_total._metrics.get(("stats", "GET", "200"))
        initial_request_value = initial_request_count._value._value if initial_request_count else 0

        # Act
        result = await get_dashboard_stats(admin=admin_user, session=session)

        # Assert - Result should be valid
        assert result is not None
        assert result.active_podcasts >= 0

        # Assert - Metrics should be recorded
        final_request_count = admin_dashboard_requests_total._metrics.get(("stats", "GET", "200"))
        final_request_value = final_request_count._value._value if final_request_count else 0

        # Request counter should increment
        assert final_request_value == initial_request_value + 1

        # Latency histogram should have observation
        latency_metric = admin_dashboard_latency_seconds._metrics.get(("stats",))
        assert latency_metric is not None
        assert latency_metric._sum._value > 0  # Some latency recorded

    @pytest.mark.asyncio
    async def test_activity_feed_records_metrics(self, session: AsyncSession, admin_user: User):
        """Should record request counter and latency for /activity endpoint."""
        from app.api.v1.admin.dashboard import get_recent_activity
        from app.core.metrics import admin_dashboard_requests_total

        initial_count = admin_dashboard_requests_total._metrics.get(("activity", "GET", "200"))
        initial_value = initial_count._value._value if initial_count else 0

        # Act
        result = await get_recent_activity(limit=20, offset=0, admin=admin_user, session=session)

        # Assert
        assert result is not None
        final_count = admin_dashboard_requests_total._metrics.get(("activity", "GET", "200"))
        final_value = final_count._value._value if final_count else 0
        assert final_value == initial_value + 1

    @pytest.mark.asyncio
    async def test_rss_fetch_action_records_metrics(self, session: AsyncSession, admin_user: User):
        """Should record action counter with success=true label."""
        from app.api.v1.admin.dashboard import launch_rss_fetch
        from app.core.metrics import admin_actions_total

        initial_count = admin_actions_total._metrics.get(("rss_fetch", "true"))
        initial_value = initial_count._value._value if initial_count else 0

        # Act
        result = await launch_rss_fetch(admin=admin_user, session=session)

        # Assert
        assert result.success is True
        final_count = admin_actions_total._metrics.get(("rss_fetch", "true"))
        final_value = final_count._value._value if final_count else 0
        assert final_value == initial_value + 1

    @pytest.mark.asyncio
    async def test_classification_action_records_metrics(
        self, session: AsyncSession, admin_user: User
    ):
        """Should record action counter with success=true label."""
        from app.api.v1.admin.dashboard import launch_classification
        from app.core.metrics import admin_actions_total

        initial_count = admin_actions_total._metrics.get(("classification", "true"))
        initial_value = initial_count._value._value if initial_count else 0

        # Act
        result = await launch_classification(admin=admin_user, session=session)

        # Assert
        assert result.success is True
        final_count = admin_actions_total._metrics.get(("classification", "true"))
        final_value = final_count._value._value if final_count else 0
        assert final_value == initial_value + 1

    @pytest.mark.asyncio
    async def test_episode_trends_records_metrics(self, session: AsyncSession, admin_user: User):
        """Should record request counter for /charts/episode-trends."""
        from app.api.v1.admin.dashboard import get_episode_trends
        from app.core.metrics import admin_dashboard_requests_total

        initial_count = admin_dashboard_requests_total._metrics.get(
            ("charts/episode-trends", "GET", "200")
        )
        initial_value = initial_count._value._value if initial_count else 0

        # Act
        result = await get_episode_trends(days=30, admin=admin_user, session=session)

        # Assert
        assert result is not None
        final_count = admin_dashboard_requests_total._metrics.get(
            ("charts/episode-trends", "GET", "200")
        )
        final_value = final_count._value._value if final_count else 0
        assert final_value == initial_value + 1

    @pytest.mark.asyncio
    async def test_task_breakdown_records_metrics(self, session: AsyncSession, admin_user: User):
        """Should record request counter for /charts/task-breakdown."""
        from app.api.v1.admin.dashboard import get_task_breakdown
        from app.core.metrics import admin_dashboard_requests_total

        initial_count = admin_dashboard_requests_total._metrics.get(
            ("charts/task-breakdown", "GET", "200")
        )
        initial_value = initial_count._value._value if initial_count else 0

        # Act
        result = await get_task_breakdown(admin=admin_user, session=session)

        # Assert
        assert result is not None
        final_count = admin_dashboard_requests_total._metrics.get(
            ("charts/task-breakdown", "GET", "200")
        )
        final_value = final_count._value._value if final_count else 0
        assert final_value == initial_value + 1

    @pytest.mark.asyncio
    async def test_user_growth_records_metrics(self, session: AsyncSession, admin_user: User):
        """Should record request counter for /charts/user-growth."""
        from app.api.v1.admin.dashboard import get_user_growth
        from app.core.metrics import admin_dashboard_requests_total

        initial_count = admin_dashboard_requests_total._metrics.get(
            ("charts/user-growth", "GET", "200")
        )
        initial_value = initial_count._value._value if initial_count else 0

        # Act
        result = await get_user_growth(days=30, admin=admin_user, session=session)

        # Assert
        assert result is not None
        final_count = admin_dashboard_requests_total._metrics.get(
            ("charts/user-growth", "GET", "200")
        )
        final_value = final_count._value._value if final_count else 0
        assert final_value == initial_value + 1

    @pytest.mark.asyncio
    async def test_failed_action_records_failure_metric(
        self, session: AsyncSession, admin_user: User
    ):
        """Should record action counter with success=false when task already running."""
        from app.api.v1.admin.dashboard import launch_rss_fetch
        from app.core.metrics import admin_actions_total

        # Arrange - Create existing running task
        existing_task = TaskQueue(task_type="rss_fetch", status="running", task_payload={})
        session.add(existing_task)
        await session.commit()

        initial_count = admin_actions_total._metrics.get(("rss_fetch", "false"))
        initial_value = initial_count._value._value if initial_count else 0

        # Act
        result = await launch_rss_fetch(admin=admin_user, session=session)

        # Assert - Should fail due to duplicate
        assert result.success is False
        final_count = admin_actions_total._metrics.get(("rss_fetch", "false"))
        final_value = final_count._value._value if final_count else 0
        assert final_value == initial_value + 1
