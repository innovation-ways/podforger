"""
Integration tests for FeedbackService (F080).

Tests feedback submission, retrieval, status updates, and statistics.
Uses real database with factory fixtures.
"""

import pytest
from datetime import datetime, timezone

from app.models.feedback_submission import FeedbackSubmission
from app.schemas.feedback import FeedbackCreate
from app.services.feedback_service import (
    FeedbackService,
    FeedbackNotFoundError,
    InvalidStatusError,
    RateLimitExceededError,
)
from app.services.feedback_rate_limiter import FeedbackRateLimiter

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestFeedbackSubmission:
    """Tests for feedback submission creation."""

    async def test_create_submission_authenticated(self, session, test_user):
        """Test creating feedback submission for authenticated user."""
        service = FeedbackService()
        data = FeedbackCreate(
            feedback_type="feedback",
            message="This is great feedback!",
            email=None  # Will use user_email
        )

        submission = await service.create_submission(
            session=session,
            data=data,
            user_id=test_user.user_id,
            ip_address="192.168.1.1",
            user_agent="TestAgent/1.0",
            user_email=test_user.email
        )

        assert submission.feedback_id is not None
        assert submission.user_id == test_user.user_id
        assert submission.feedback_type == "feedback"
        assert submission.message == "This is great feedback!"
        assert submission.email == test_user.email
        assert submission.ip_address == "192.168.1.1"
        assert submission.user_agent == "TestAgent/1.0"
        assert submission.status == "new"

    async def test_create_submission_anonymous(self, session):
        """Test creating feedback submission for anonymous user."""
        service = FeedbackService()
        data = FeedbackCreate(
            feedback_type="newsletter",
            message="Sign me up!",
            email="anonymous@example.com"
        )

        submission = await service.create_submission(
            session=session,
            data=data,
            user_id=None,
            ip_address="10.0.0.1",
            user_agent="Mozilla/5.0"
        )

        assert submission.feedback_id is not None
        assert submission.user_id is None
        assert submission.feedback_type == "newsletter"
        assert submission.email == "anonymous@example.com"

    async def test_create_submission_with_optional_fields(self, session, test_user):
        """Test creating feedback with all optional fields."""
        service = FeedbackService()
        data = FeedbackCreate(
            feedback_type="waitlist",
            message="I want to join the waitlist",
            email=None,
            subject="Waitlist Request",
            product_interest="pro_tier",
            source_page="/pricing"
        )

        submission = await service.create_submission(
            session=session,
            data=data,
            user_id=test_user.user_id,
            ip_address="192.168.1.1",
            user_agent="TestAgent/1.0",
            user_email=test_user.email
        )

        assert submission.subject == "Waitlist Request"
        assert submission.product_interest == "pro_tier"
        assert submission.source_page == "/pricing"

    async def test_create_submission_different_types(self, session):
        """Test creating feedback of different types."""
        service = FeedbackService()
        types = ["feedback", "newsletter", "waitlist", "contact", "issue"]

        for feedback_type in types:
            data = FeedbackCreate(
                feedback_type=feedback_type,
                message=f"Test message for {feedback_type}",
                email=f"{feedback_type}@example.com"
            )

            submission = await service.create_submission(
                session=session,
                data=data,
                user_id=None,
                ip_address=f"10.0.0.{types.index(feedback_type) + 1}"
            )

            assert submission.feedback_type == feedback_type


class TestFeedbackRetrieval:
    """Tests for feedback retrieval methods."""

    async def test_get_submission_by_id(self, session, test_user):
        """Test retrieving a single submission by ID."""
        service = FeedbackService()
        data = FeedbackCreate(
            feedback_type="feedback",
            message="Test message",
            email=test_user.email
        )

        created = await service.create_submission(
            session=session,
            data=data,
            user_id=test_user.user_id,
            ip_address="192.168.1.1",
            user_email=test_user.email
        )

        retrieved = await service.get_submission(
            session=session,
            feedback_id=created.feedback_id
        )

        assert retrieved is not None
        assert retrieved.feedback_id == created.feedback_id
        assert retrieved.message == "Test message"

    async def test_get_submission_not_found(self, session):
        """Test retrieving non-existent submission returns None."""
        service = FeedbackService()

        result = await service.get_submission(
            session=session,
            feedback_id=99999
        )

        assert result is None

    async def test_get_submission_with_user_filter(self, session, test_user):
        """Test retrieving submission with user_id filter."""
        service = FeedbackService()
        data = FeedbackCreate(
            feedback_type="feedback",
            message="User's feedback",
            email=test_user.email
        )

        created = await service.create_submission(
            session=session,
            data=data,
            user_id=test_user.user_id,
            ip_address="192.168.1.1",
            user_email=test_user.email
        )

        # Should find when user_id matches
        found = await service.get_submission(
            session=session,
            feedback_id=created.feedback_id,
            user_id=test_user.user_id
        )
        assert found is not None

        # Should not find when user_id doesn't match
        not_found = await service.get_submission(
            session=session,
            feedback_id=created.feedback_id,
            user_id=99999
        )
        assert not_found is None

    async def test_get_user_submissions(self, session, test_user):
        """Test retrieving user's submissions with pagination."""
        service = FeedbackService()

        # Create multiple submissions
        for i in range(5):
            data = FeedbackCreate(
                feedback_type="feedback",
                message=f"Feedback {i}",
                email=test_user.email
            )
            await service.create_submission(
                session=session,
                data=data,
                user_id=test_user.user_id,
                ip_address="192.168.1.1",
                user_email=test_user.email
            )

        # Get first page
        submissions, total = await service.get_user_submissions(
            session=session,
            user_id=test_user.user_id,
            limit=3,
            offset=0
        )

        assert len(submissions) == 3
        assert total == 5

        # Get second page
        submissions_p2, total_p2 = await service.get_user_submissions(
            session=session,
            user_id=test_user.user_id,
            limit=3,
            offset=3
        )

        assert len(submissions_p2) == 2
        assert total_p2 == 5

    async def test_get_user_submissions_ordered_by_date(self, session, test_user):
        """Test that user submissions are ordered by created_date desc."""
        service = FeedbackService()

        for i in range(3):
            data = FeedbackCreate(
                feedback_type="feedback",
                message=f"Feedback {i}",
                email=test_user.email
            )
            await service.create_submission(
                session=session,
                data=data,
                user_id=test_user.user_id,
                ip_address="192.168.1.1",
                user_email=test_user.email
            )

        submissions, _ = await service.get_user_submissions(
            session=session,
            user_id=test_user.user_id
        )

        # Verify descending order
        for i in range(len(submissions) - 1):
            assert submissions[i].created_date >= submissions[i + 1].created_date


class TestFeedbackAdminOperations:
    """Tests for admin-only feedback operations."""

    async def test_get_all_submissions(self, session, test_user):
        """Test admin retrieval of all submissions."""
        service = FeedbackService()

        # Create submissions with different statuses and types
        for status in ["new", "in_review", "resolved"]:
            data = FeedbackCreate(
                feedback_type="feedback",
                message=f"Status: {status}",
                email=test_user.email
            )
            submission = await service.create_submission(
                session=session,
                data=data,
                user_id=test_user.user_id,
                ip_address="192.168.1.1",
                user_email=test_user.email
            )
            # Update status
            await service.update_submission(
                session=session,
                feedback_id=submission.feedback_id,
                status=status
            )

        submissions, total = await service.get_all_submissions(
            session=session,
            limit=25,
            offset=0
        )

        assert total == 3
        assert len(submissions) == 3

    async def test_get_all_submissions_filter_by_status(self, session, test_user):
        """Test filtering submissions by status."""
        service = FeedbackService()

        # Create submissions and update status
        for i, status in enumerate(["new", "new", "in_review"]):
            data = FeedbackCreate(
                feedback_type="feedback",
                message=f"Submission {i}",
                email=test_user.email
            )
            submission = await service.create_submission(
                session=session,
                data=data,
                user_id=test_user.user_id,
                ip_address=f"192.168.1.{i}",
                user_email=test_user.email
            )
            if status != "new":
                await service.update_submission(
                    session=session,
                    feedback_id=submission.feedback_id,
                    status=status
                )

        # Filter by status
        new_submissions, new_total = await service.get_all_submissions(
            session=session,
            status="new"
        )

        assert new_total == 2
        for sub in new_submissions:
            assert sub.status == "new"

    async def test_get_all_submissions_filter_by_type(self, session, test_user):
        """Test filtering submissions by feedback type."""
        service = FeedbackService()

        for feedback_type in ["feedback", "feedback", "newsletter"]:
            data = FeedbackCreate(
                feedback_type=feedback_type,
                message="Test",
                email=test_user.email
            )
            await service.create_submission(
                session=session,
                data=data,
                user_id=test_user.user_id,
                ip_address="192.168.1.1",
                user_email=test_user.email
            )

        feedback_only, total = await service.get_all_submissions(
            session=session,
            feedback_type="feedback"
        )

        assert total == 2
        for sub in feedback_only:
            assert sub.feedback_type == "feedback"

    async def test_update_submission_status(self, session, test_user):
        """Test updating submission status."""
        service = FeedbackService()
        data = FeedbackCreate(
            feedback_type="feedback",
            message="Update test",
            email=test_user.email
        )

        created = await service.create_submission(
            session=session,
            data=data,
            user_id=test_user.user_id,
            ip_address="192.168.1.1",
            user_email=test_user.email
        )

        assert created.status == "new"

        # Update status
        updated = await service.update_submission(
            session=session,
            feedback_id=created.feedback_id,
            status="in_review"
        )

        assert updated.status == "in_review"

    async def test_update_submission_admin_notes(self, session, test_user):
        """Test updating admin notes."""
        service = FeedbackService()
        data = FeedbackCreate(
            feedback_type="issue",
            message="Bug report",
            email=test_user.email
        )

        created = await service.create_submission(
            session=session,
            data=data,
            user_id=test_user.user_id,
            ip_address="192.168.1.1",
            user_email=test_user.email
        )

        updated = await service.update_submission(
            session=session,
            feedback_id=created.feedback_id,
            admin_notes="Investigating this issue"
        )

        assert updated.admin_notes == "Investigating this issue"

    async def test_update_submission_not_found(self, session):
        """Test updating non-existent submission raises error."""
        service = FeedbackService()

        with pytest.raises(FeedbackNotFoundError) as exc_info:
            await service.update_submission(
                session=session,
                feedback_id=99999,
                status="resolved"
            )

        assert exc_info.value.feedback_id == 99999

    async def test_update_submission_invalid_status(self, session, test_user):
        """Test updating with invalid status raises error."""
        service = FeedbackService()
        data = FeedbackCreate(
            feedback_type="feedback",
            message="Test",
            email=test_user.email
        )

        created = await service.create_submission(
            session=session,
            data=data,
            user_id=test_user.user_id,
            ip_address="192.168.1.1",
            user_email=test_user.email
        )

        with pytest.raises(InvalidStatusError) as exc_info:
            await service.update_submission(
                session=session,
                feedback_id=created.feedback_id,
                status="invalid_status"
            )

        assert exc_info.value.status == "invalid_status"


class TestFeedbackStatistics:
    """Tests for feedback statistics."""

    async def test_get_stats_empty(self, session):
        """Test stats with no submissions."""
        service = FeedbackService()

        stats = await service.get_stats(session)

        assert stats["byType"] == {}
        assert stats["byStatus"] == {}

    async def test_get_stats_with_data(self, session, test_user):
        """Test stats with various submissions."""
        service = FeedbackService()

        # Create submissions with different types and statuses
        submissions_data = [
            ("feedback", "new"),
            ("feedback", "resolved"),
            ("newsletter", "new"),
            ("issue", "in_review"),
            ("issue", "in_review"),
        ]

        for feedback_type, status in submissions_data:
            data = FeedbackCreate(
                feedback_type=feedback_type,
                message="Test",
                email=test_user.email
            )
            submission = await service.create_submission(
                session=session,
                data=data,
                user_id=test_user.user_id,
                ip_address="192.168.1.1",
                user_email=test_user.email
            )
            if status != "new":
                await service.update_submission(
                    session=session,
                    feedback_id=submission.feedback_id,
                    status=status
                )

        stats = await service.get_stats(session)

        # Verify type counts
        assert stats["byType"]["feedback"] == 2
        assert stats["byType"]["newsletter"] == 1
        assert stats["byType"]["issue"] == 2

        # Verify status counts
        assert stats["byStatus"]["new"] == 2
        assert stats["byStatus"]["resolved"] == 1
        assert stats["byStatus"]["in_review"] == 2


class TestFeedbackRateLimiting:
    """Tests for rate limiting integration."""

    async def test_rate_limit_not_triggered_first_submission(self, session, test_user):
        """Test first submission is not rate limited."""
        rate_limiter = FeedbackRateLimiter()
        service = FeedbackService(rate_limiter=rate_limiter)

        data = FeedbackCreate(
            feedback_type="feedback",
            message="First submission",
            email=test_user.email
        )

        # Should not raise
        submission = await service.create_submission(
            session=session,
            data=data,
            user_id=test_user.user_id,
            ip_address="192.168.1.100",
            user_email=test_user.email
        )

        assert submission is not None
