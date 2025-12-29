"""
Integration tests for F100 - Dashboard Feedback Stats endpoint.

Tests cover:
- GET /api/v1/admin/dashboard/stats with feedbackStats field
- Correct counting of feedback by status
- Zero values when no feedback exists

TDD Phase: RED - These tests should FAIL until endpoint is updated.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feedback_submission import FeedbackSubmission


@pytest_asyncio.fixture
async def test_feedback_submissions(session: AsyncSession):
    """Create test feedback submissions with various statuses."""
    submissions = [
        # 2 new
        FeedbackSubmission(
            feedback_type="feedback",
            email="test1@example.com",
            message="Test message 1",
            status="new",
            ip_address="127.0.0.1",
        ),
        FeedbackSubmission(
            feedback_type="feedback",
            email="test2@example.com",
            message="Test message 2",
            status="new",
            ip_address="127.0.0.1",
        ),
        # 1 in_review
        FeedbackSubmission(
            feedback_type="issue",
            email="test3@example.com",
            message="Test message 3",
            status="in_review",
            ip_address="127.0.0.1",
        ),
        # 1 resolved (should not count as actionable)
        FeedbackSubmission(
            feedback_type="contact",
            email="test4@example.com",
            message="Test message 4",
            status="resolved",
            ip_address="127.0.0.1",
        ),
        # 1 spam (should not count as actionable)
        FeedbackSubmission(
            feedback_type="feedback",
            email="test5@example.com",
            message="Test message 5",
            status="spam",
            ip_address="127.0.0.1",
        ),
    ]
    for sub in submissions:
        session.add(sub)
    await session.commit()
    return submissions


@pytest.mark.asyncio
class TestDashboardFeedbackStats:
    """Integration tests for dashboard feedback stats."""

    async def test_dashboard_stats_includes_feedback_stats(
        self,
        client_admin: AsyncClient,
        test_feedback_submissions,
    ):
        """Verify dashboard stats include feedbackStats field."""
        response = await client_admin.get("/api/v1/admin/dashboard/stats")

        assert response.status_code == 200
        data = response.json()

        assert "feedbackStats" in data
        assert "new" in data["feedbackStats"]
        assert "inReview" in data["feedbackStats"]
        assert "total" in data["feedbackStats"]
        assert "actionableCount" in data["feedbackStats"]

    async def test_feedback_stats_counts_correct_statuses(
        self,
        client_admin: AsyncClient,
        test_feedback_submissions,
    ):
        """Verify feedback stats count correct statuses."""
        response = await client_admin.get("/api/v1/admin/dashboard/stats")

        assert response.status_code == 200
        data = response.json()

        # Based on fixture: 2 new, 1 in_review, 1 resolved, 1 spam = 5 total
        assert data["feedbackStats"]["new"] == 2
        assert data["feedbackStats"]["inReview"] == 1
        assert data["feedbackStats"]["total"] == 5
        # actionableCount = new + inReview = 2 + 1 = 3
        assert data["feedbackStats"]["actionableCount"] == 3

    async def test_feedback_stats_empty_database(
        self,
        client_admin: AsyncClient,
    ):
        """Verify feedback stats return zeros when no feedback exists."""
        response = await client_admin.get("/api/v1/admin/dashboard/stats")

        assert response.status_code == 200
        data = response.json()

        assert data["feedbackStats"]["new"] == 0
        assert data["feedbackStats"]["inReview"] == 0
        assert data["feedbackStats"]["total"] == 0
        assert data["feedbackStats"]["actionableCount"] == 0

    async def test_feedback_stats_types_are_integers(
        self,
        client_admin: AsyncClient,
        test_feedback_submissions,
    ):
        """Verify all feedback stats are integers."""
        response = await client_admin.get("/api/v1/admin/dashboard/stats")

        assert response.status_code == 200
        data = response.json()

        assert isinstance(data["feedbackStats"]["new"], int)
        assert isinstance(data["feedbackStats"]["inReview"], int)
        assert isinstance(data["feedbackStats"]["total"], int)
        assert isinstance(data["feedbackStats"]["actionableCount"], int)


@pytest.mark.asyncio
class TestDashboardFeedbackStatsAuthentication:
    """Authentication tests for feedback stats."""

    async def test_unauthenticated_access_denied(self, client: AsyncClient):
        """Verify unauthenticated access returns 401."""
        response = await client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 401

    async def test_non_admin_access_denied(self, client_user: AsyncClient):
        """Verify non-admin access returns 403."""
        response = await client_user.get("/api/v1/admin/dashboard/stats")
        assert response.status_code == 403
