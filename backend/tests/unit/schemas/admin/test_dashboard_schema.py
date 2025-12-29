"""Unit tests for Admin Dashboard schemas."""

from datetime import datetime

from app.schemas.admin.dashboard import (
    ActivityEntry,
    DashboardStatsResponse,
    EpisodeStats,
    EpisodeTrendData,
    EpisodeTrendsResponse,
    FeedbackStats,
    QuickActionResponse,
    RecentActivityResponse,
    TaskBreakdownData,
    TaskBreakdownResponse,
    TaskQueueStats,
    UserGrowthData,
    UserGrowthResponse,
)


class TestTaskQueueStats:
    """Tests for TaskQueueStats schema."""

    def test_valid_stats(self):
        """Test valid task queue stats."""
        stats = TaskQueueStats(
            pending=10,
            running=5,
            completed=100,
            failed=2,
        )
        assert stats.pending == 10
        assert stats.running == 5
        assert stats.completed == 100
        assert stats.failed == 2

    def test_serialization_camelcase(self):
        """Test serialization uses camelCase."""
        stats = TaskQueueStats(pending=1, running=2, completed=3, failed=0)
        data = stats.model_dump(by_alias=True)
        # All field names are single words, so they remain the same
        assert "pending" in data


class TestEpisodeStats:
    """Tests for EpisodeStats schema."""

    def test_valid_stats(self):
        """Test valid episode stats."""
        stats = EpisodeStats(
            pending=5,
            generating=3,
            completed=50,
            failed=2,
        )
        assert stats.pending == 5
        assert stats.generating == 3
        assert stats.completed == 50
        assert stats.failed == 2


class TestDashboardStatsResponse:
    """Tests for DashboardStatsResponse schema."""

    def test_valid_response(self):
        """Test valid dashboard stats response."""
        task_stats = TaskQueueStats(pending=10, running=5, completed=100, failed=2)
        episode_stats = EpisodeStats(pending=5, generating=3, completed=50, failed=2)
        feedback_stats = FeedbackStats(new=3, in_review=2, total=45, actionable_count=5)
        response = DashboardStatsResponse(
            active_podcasts=25,
            total_users=150,
            active_users=100,
            task_queue_stats=task_stats,
            episode_stats=episode_stats,
            recent_activity_count=45,
            feedback_stats=feedback_stats,
        )
        assert response.active_podcasts == 25
        assert response.total_users == 150
        assert response.recent_activity_count == 45
        assert response.feedback_stats.new == 3

    def test_serialization_camelcase(self):
        """Test serialization uses camelCase."""
        task_stats = TaskQueueStats(pending=0, running=0, completed=0, failed=0)
        episode_stats = EpisodeStats(pending=0, generating=0, completed=0, failed=0)
        feedback_stats = FeedbackStats(new=0, in_review=0, total=0, actionable_count=0)
        response = DashboardStatsResponse(
            active_podcasts=0,
            total_users=0,
            active_users=0,
            task_queue_stats=task_stats,
            episode_stats=episode_stats,
            recent_activity_count=0,
            feedback_stats=feedback_stats,
        )
        data = response.model_dump(by_alias=True)
        assert "activePodcasts" in data
        assert "totalUsers" in data
        assert "taskQueueStats" in data
        assert "feedbackStats" in data


class TestActivityEntry:
    """Tests for ActivityEntry schema."""

    def test_valid_entry(self):
        """Test valid activity entry."""
        now = datetime.now()
        entry = ActivityEntry(
            id=1,
            user_email="admin@example.com",
            user_name="Admin User",
            action_type="create",
            resource_type="podcast",
            resource_id=123,
            details={"title": "New Podcast"},
            ip_address="192.168.1.1",
            created_at=now,
        )
        assert entry.id == 1
        assert entry.action_type == "create"
        assert entry.resource_id == 123

    def test_nullable_fields(self):
        """Test nullable fields."""
        now = datetime.now()
        entry = ActivityEntry(
            id=1,
            user_email="admin@example.com",
            user_name="Admin",
            action_type="view",
            resource_type=None,
            resource_id=None,
            details=None,
            ip_address=None,
            created_at=now,
        )
        assert entry.resource_type is None
        assert entry.details is None


class TestRecentActivityResponse:
    """Tests for RecentActivityResponse schema."""

    def test_valid_response(self):
        """Test valid recent activity response."""
        now = datetime.now()
        entries = [
            ActivityEntry(
                id=1,
                user_email="user@example.com",
                user_name="User",
                action_type="view",
                created_at=now,
            )
        ]
        response = RecentActivityResponse(
            activities=entries,
            total=100,
            limit=25,
            offset=0,
        )
        assert len(response.activities) == 1
        assert response.total == 100


class TestQuickActionResponse:
    """Tests for QuickActionResponse schema."""

    def test_success_response(self):
        """Test successful action response."""
        response = QuickActionResponse(
            success=True,
            task_id=42,
            message="Task queued successfully",
        )
        assert response.success is True
        assert response.task_id == 42

    def test_failure_response(self):
        """Test failed action response."""
        response = QuickActionResponse(
            success=False,
            task_id=None,
            message="Action failed",
        )
        assert response.success is False
        assert response.task_id is None


class TestEpisodeTrendData:
    """Tests for EpisodeTrendData schema."""

    def test_valid_data(self):
        """Test valid trend data."""
        data = EpisodeTrendData(
            date="2025-11-07",
            completed=10,
            failed=2,
            pending=5,
        )
        assert data.date == "2025-11-07"
        assert data.completed == 10


class TestEpisodeTrendsResponse:
    """Tests for EpisodeTrendsResponse schema."""

    def test_valid_response(self):
        """Test valid trends response."""
        trend_data = [
            EpisodeTrendData(date="2025-11-06", completed=8, failed=1, pending=3),
            EpisodeTrendData(date="2025-11-07", completed=10, failed=2, pending=5),
        ]
        response = EpisodeTrendsResponse(data=trend_data)
        assert len(response.data) == 2

    def test_empty_data(self):
        """Test empty data response."""
        response = EpisodeTrendsResponse(data=[])
        assert len(response.data) == 0


class TestTaskBreakdownData:
    """Tests for TaskBreakdownData schema."""

    def test_valid_data(self):
        """Test valid breakdown data."""
        data = TaskBreakdownData(status="pending", count=15)
        assert data.status == "pending"
        assert data.count == 15


class TestTaskBreakdownResponse:
    """Tests for TaskBreakdownResponse schema."""

    def test_valid_response(self):
        """Test valid breakdown response."""
        breakdown_data = [
            TaskBreakdownData(status="pending", count=10),
            TaskBreakdownData(status="completed", count=50),
            TaskBreakdownData(status="failed", count=5),
        ]
        response = TaskBreakdownResponse(data=breakdown_data)
        assert len(response.data) == 3


class TestUserGrowthData:
    """Tests for UserGrowthData schema."""

    def test_valid_data(self):
        """Test valid growth data."""
        data = UserGrowthData(
            date="2025-11-07",
            new_users=15,
            total_users=1250,
        )
        assert data.date == "2025-11-07"
        assert data.new_users == 15
        assert data.total_users == 1250


class TestUserGrowthResponse:
    """Tests for UserGrowthResponse schema."""

    def test_valid_response(self):
        """Test valid growth response."""
        growth_data = [
            UserGrowthData(date="2025-11-06", new_users=10, total_users=1235),
            UserGrowthData(date="2025-11-07", new_users=15, total_users=1250),
        ]
        response = UserGrowthResponse(data=growth_data)
        assert len(response.data) == 2
