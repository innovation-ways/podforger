"""
Unit tests for F100 - Dashboard Feedback Stats schema.

Tests cover:
- FeedbackStats schema serialization with camelCase aliases
- FeedbackStats validation and field types
- DashboardStatsResponse with feedbackStats field

TDD Phase: RED - These tests should FAIL until implementation is complete.
"""

import pytest
from pydantic import ValidationError


class TestFeedbackStatsSchema:
    """Tests for FeedbackStats schema."""

    def test_feedback_stats_serialization(self):
        """Test FeedbackStats serializes with camelCase aliases."""
        from app.schemas.admin.dashboard import FeedbackStats

        stats = FeedbackStats(
            new=3,
            in_review=2,
            total=45,
            actionable_count=5,
        )
        data = stats.model_dump(by_alias=True)

        assert data["new"] == 3
        assert data["inReview"] == 2
        assert data["total"] == 45
        assert data["actionableCount"] == 5

    def test_feedback_stats_from_snake_case(self):
        """Test FeedbackStats accepts snake_case input."""
        from app.schemas.admin.dashboard import FeedbackStats

        stats = FeedbackStats(
            new=1,
            in_review=2,
            total=10,
            actionable_count=3,
        )
        assert stats.new == 1
        assert stats.in_review == 2
        assert stats.total == 10
        assert stats.actionable_count == 3

    def test_feedback_stats_from_camel_case(self):
        """Test FeedbackStats accepts camelCase input via alias."""
        from app.schemas.admin.dashboard import FeedbackStats

        stats = FeedbackStats.model_validate(
            {
                "new": 5,
                "inReview": 3,
                "total": 20,
                "actionableCount": 8,
            }
        )
        assert stats.new == 5
        assert stats.in_review == 3
        assert stats.total == 20
        assert stats.actionable_count == 8

    def test_feedback_stats_zero_values(self):
        """Test FeedbackStats handles zero values correctly."""
        from app.schemas.admin.dashboard import FeedbackStats

        stats = FeedbackStats(
            new=0,
            in_review=0,
            total=0,
            actionable_count=0,
        )
        assert stats.new == 0
        assert stats.in_review == 0
        assert stats.total == 0
        assert stats.actionable_count == 0

    def test_feedback_stats_requires_all_fields(self):
        """Test FeedbackStats requires all fields."""
        from app.schemas.admin.dashboard import FeedbackStats

        with pytest.raises(ValidationError):
            FeedbackStats(new=1)  # Missing required fields

    def test_feedback_stats_int_validation(self):
        """Test FeedbackStats validates integer types."""
        from app.schemas.admin.dashboard import FeedbackStats

        # Should coerce string to int
        stats = FeedbackStats(
            new="5",  # type: ignore
            in_review="3",  # type: ignore
            total="20",  # type: ignore
            actionable_count="8",  # type: ignore
        )
        assert stats.new == 5
        assert isinstance(stats.new, int)


class TestDashboardStatsResponseWithFeedback:
    """Tests for DashboardStatsResponse with feedbackStats field."""

    def test_dashboard_response_includes_feedback_stats(self):
        """Test DashboardStatsResponse includes feedbackStats field."""
        from app.schemas.admin.dashboard import (
            DashboardStatsResponse,
            EpisodeStats,
            FeedbackStats,
            TaskQueueStats,
        )

        task_stats = TaskQueueStats(pending=0, running=0, completed=0, failed=0)
        episode_stats = EpisodeStats(pending=0, generating=0, completed=0, failed=0)
        feedback_stats = FeedbackStats(new=3, in_review=2, total=45, actionable_count=5)

        response = DashboardStatsResponse(
            active_podcasts=5,
            total_users=100,
            active_users=42,
            task_queue_stats=task_stats,
            episode_stats=episode_stats,
            recent_activity_count=25,
            feedback_stats=feedback_stats,
        )

        assert response.feedback_stats is not None
        assert response.feedback_stats.new == 3
        assert response.feedback_stats.in_review == 2
        assert response.feedback_stats.actionable_count == 5

    def test_dashboard_response_serialization_with_feedback(self):
        """Test DashboardStatsResponse serializes feedbackStats with camelCase."""
        from app.schemas.admin.dashboard import (
            DashboardStatsResponse,
            EpisodeStats,
            FeedbackStats,
            TaskQueueStats,
        )

        task_stats = TaskQueueStats(pending=0, running=0, completed=0, failed=0)
        episode_stats = EpisodeStats(pending=0, generating=0, completed=0, failed=0)
        feedback_stats = FeedbackStats(new=3, in_review=2, total=45, actionable_count=5)

        response = DashboardStatsResponse(
            active_podcasts=5,
            total_users=100,
            active_users=42,
            task_queue_stats=task_stats,
            episode_stats=episode_stats,
            recent_activity_count=25,
            feedback_stats=feedback_stats,
        )

        data = response.model_dump(by_alias=True)

        assert "feedbackStats" in data
        assert data["feedbackStats"]["new"] == 3
        assert data["feedbackStats"]["inReview"] == 2
        assert data["feedbackStats"]["actionableCount"] == 5

    def test_dashboard_response_requires_feedback_stats(self):
        """Test DashboardStatsResponse requires feedbackStats field."""
        from app.schemas.admin.dashboard import (
            DashboardStatsResponse,
            EpisodeStats,
            TaskQueueStats,
        )

        task_stats = TaskQueueStats(pending=0, running=0, completed=0, failed=0)
        episode_stats = EpisodeStats(pending=0, generating=0, completed=0, failed=0)

        with pytest.raises(ValidationError):
            DashboardStatsResponse(
                active_podcasts=5,
                total_users=100,
                active_users=42,
                task_queue_stats=task_stats,
                episode_stats=episode_stats,
                recent_activity_count=25,
                # Missing feedback_stats - should fail
            )
