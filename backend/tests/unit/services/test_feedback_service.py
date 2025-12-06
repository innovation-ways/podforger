"""
Unit tests for FeedbackService (F080).

TDD RED Phase: Write failing tests first.
Tests CRUD operations for feedback submissions.
"""
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.feedback import FeedbackCreate


class TestFeedbackServiceCreate:
    """Tests for FeedbackService.create_submission method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock async session."""
        session = AsyncMock()
        session.add = MagicMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        return session

    @pytest.fixture
    def mock_rate_limiter(self):
        """Create mock rate limiter."""
        limiter = AsyncMock()
        limiter.is_rate_limited = AsyncMock(return_value=False)
        return limiter

    @pytest.fixture
    def service(self, mock_rate_limiter):
        """Create FeedbackService instance."""
        from app.services.feedback_service import FeedbackService
        return FeedbackService(rate_limiter=mock_rate_limiter)

    @pytest.mark.asyncio
    async def test_create_submission_success(self, service, mock_session):
        """Test successful submission creation."""
        data = FeedbackCreate(
            feedbackType="feedback",
            email="user@example.com",
            message="Great service!"
        )

        result = await service.create_submission(
            session=mock_session,
            data=data,
            user_id=123,
            ip_address="192.168.1.1",
            user_agent="Chrome/120.0"
        )

        # Verify submission was added
        mock_session.add.assert_called_once()
        mock_session.flush.assert_called_once()
        mock_session.refresh.assert_called_once()

        # Verify result
        assert result is not None

    @pytest.mark.asyncio
    async def test_create_submission_anonymous(self, service, mock_session):
        """Test anonymous submission (no user_id)."""
        data = FeedbackCreate(
            feedbackType="contact",
            email="anon@example.com",
            message="Question about pricing"
        )

        result = await service.create_submission(
            session=mock_session,
            data=data,
            user_id=None,
            ip_address="10.0.0.1",
            user_agent="Firefox/115.0"
        )

        assert result is not None
        mock_session.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_submission_rate_limited(self, service, mock_session, mock_rate_limiter):
        """Test submission rejected when rate limited."""
        from app.services.feedback_service import RateLimitExceededError

        mock_rate_limiter.is_rate_limited.return_value = True

        data = FeedbackCreate(
            feedbackType="feedback",
            email="spam@example.com",
            message="Spam message"
        )

        with pytest.raises(RateLimitExceededError):
            await service.create_submission(
                session=mock_session,
                data=data,
                user_id=None,
                ip_address="192.168.1.1",
                user_agent="Bot/1.0"
            )

        # Verify submission was NOT added
        mock_session.add.assert_not_called()

    @pytest.mark.asyncio
    async def test_create_submission_uses_authenticated_email(self, service, mock_session):
        """Test authenticated user's email is used from account, not request."""
        data = FeedbackCreate(
            feedbackType="feedback",
            email=None,  # Not provided
            message="Using my account email"
        )

        # Provide user_email for authenticated users
        result = await service.create_submission(
            session=mock_session,
            data=data,
            user_id=123,
            ip_address="192.168.1.1",
            user_agent="Chrome/120.0",
            user_email="account@example.com"
        )

        assert result is not None

    @pytest.mark.asyncio
    async def test_create_submission_all_fields(self, service, mock_session):
        """Test submission with all optional fields."""
        data = FeedbackCreate(
            feedbackType="waitlist",
            email="user@example.com",
            subject="Join Creator Tier",
            message="I want early access to creator features",
            productInterest="creator_tier",
            sourcePage="/pricing"
        )

        result = await service.create_submission(
            session=mock_session,
            data=data,
            user_id=456,
            ip_address="172.16.0.1",
            user_agent="Safari/17.0"
        )

        assert result is not None


class TestFeedbackServiceGet:
    """Tests for FeedbackService.get_submission method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock async session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self):
        """Create FeedbackService instance."""
        from app.services.feedback_service import FeedbackService
        return FeedbackService()

    @pytest.mark.asyncio
    async def test_get_submission_found(self, service, mock_session):
        """Test getting an existing submission."""
        from app.models.feedback_submission import FeedbackSubmission

        mock_submission = FeedbackSubmission(
            feedback_type="feedback",
            email="user@example.com",
            message="Test",
            ip_address="127.0.0.1"
        )
        mock_submission.feedback_id = 42

        mock_session.scalar = AsyncMock(return_value=mock_submission)

        result = await service.get_submission(
            session=mock_session,
            feedback_id=42
        )

        assert result is not None
        assert result.feedback_id == 42

    @pytest.mark.asyncio
    async def test_get_submission_not_found(self, service, mock_session):
        """Test getting a non-existent submission."""
        mock_session.scalar = AsyncMock(return_value=None)

        result = await service.get_submission(
            session=mock_session,
            feedback_id=999
        )

        assert result is None

    @pytest.mark.asyncio
    async def test_get_submission_for_user(self, service, mock_session):
        """Test getting submission with user_id filter."""
        from app.models.feedback_submission import FeedbackSubmission

        mock_submission = FeedbackSubmission(
            feedback_type="issue",
            email="user@example.com",
            message="Bug report",
            ip_address="127.0.0.1"
        )
        mock_submission.feedback_id = 10
        mock_submission.user_id = 123

        mock_session.scalar = AsyncMock(return_value=mock_submission)

        result = await service.get_submission(
            session=mock_session,
            feedback_id=10,
            user_id=123
        )

        assert result is not None
        assert result.user_id == 123

    @pytest.mark.asyncio
    async def test_get_submission_wrong_user(self, service, mock_session):
        """Test getting submission returns None if user_id doesn't match."""
        mock_session.scalar = AsyncMock(return_value=None)

        result = await service.get_submission(
            session=mock_session,
            feedback_id=10,
            user_id=456  # Different user
        )

        assert result is None


class TestFeedbackServiceUserSubmissions:
    """Tests for FeedbackService.get_user_submissions method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock async session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self):
        """Create FeedbackService instance."""
        from app.services.feedback_service import FeedbackService
        return FeedbackService()

    @pytest.mark.asyncio
    async def test_get_user_submissions_with_results(self, service, mock_session):
        """Test getting user's submissions with results."""
        from app.models.feedback_submission import FeedbackSubmission

        submissions = [
            FeedbackSubmission(
                feedback_type="feedback",
                email="user@example.com",
                message="First feedback",
                ip_address="127.0.0.1"
            ),
            FeedbackSubmission(
                feedback_type="issue",
                email="user@example.com",
                message="Bug report",
                ip_address="127.0.0.1"
            )
        ]

        # Mock scalars for list query
        mock_result = MagicMock()
        mock_result.all.return_value = submissions
        mock_session.scalars = AsyncMock(return_value=mock_result)

        # Mock scalar for count query
        mock_session.scalar = AsyncMock(return_value=2)

        result, total = await service.get_user_submissions(
            session=mock_session,
            user_id=123,
            limit=10,
            offset=0
        )

        assert len(result) == 2
        assert total == 2

    @pytest.mark.asyncio
    async def test_get_user_submissions_empty(self, service, mock_session):
        """Test getting user's submissions when none exist."""
        mock_result = MagicMock()
        mock_result.all.return_value = []
        mock_session.scalars = AsyncMock(return_value=mock_result)
        mock_session.scalar = AsyncMock(return_value=0)

        result, total = await service.get_user_submissions(
            session=mock_session,
            user_id=999,
            limit=10,
            offset=0
        )

        assert len(result) == 0
        assert total == 0

    @pytest.mark.asyncio
    async def test_get_user_submissions_pagination(self, service, mock_session):
        """Test pagination for user's submissions."""
        from app.models.feedback_submission import FeedbackSubmission

        submissions = [
            FeedbackSubmission(
                feedback_type="feedback",
                email="user@example.com",
                message=f"Feedback {i}",
                ip_address="127.0.0.1"
            ) for i in range(5)
        ]

        mock_result = MagicMock()
        mock_result.all.return_value = submissions
        mock_session.scalars = AsyncMock(return_value=mock_result)
        mock_session.scalar = AsyncMock(return_value=25)  # Total count

        result, total = await service.get_user_submissions(
            session=mock_session,
            user_id=123,
            limit=5,
            offset=10
        )

        assert len(result) == 5
        assert total == 25


class TestFeedbackServiceAdmin:
    """Tests for FeedbackService admin methods."""

    @pytest.fixture
    def mock_session(self):
        """Create mock async session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self):
        """Create FeedbackService instance."""
        from app.services.feedback_service import FeedbackService
        return FeedbackService()

    @pytest.mark.asyncio
    async def test_get_all_submissions_no_filters(self, service, mock_session):
        """Test getting all submissions without filters."""
        from app.models.feedback_submission import FeedbackSubmission

        submissions = [
            FeedbackSubmission(
                feedback_type="feedback",
                email="user1@example.com",
                message="Feedback 1",
                ip_address="10.0.0.1"
            ),
            FeedbackSubmission(
                feedback_type="issue",
                email="user2@example.com",
                message="Issue 1",
                ip_address="10.0.0.2"
            )
        ]

        mock_result = MagicMock()
        mock_result.all.return_value = submissions
        mock_session.scalars = AsyncMock(return_value=mock_result)
        mock_session.scalar = AsyncMock(return_value=2)

        result, total = await service.get_all_submissions(
            session=mock_session,
            limit=25,
            offset=0
        )

        assert len(result) == 2
        assert total == 2

    @pytest.mark.asyncio
    async def test_get_all_submissions_with_status_filter(self, service, mock_session):
        """Test filtering submissions by status."""
        from app.models.feedback_submission import FeedbackSubmission

        submissions = [
            FeedbackSubmission(
                feedback_type="feedback",
                email="user@example.com",
                message="New feedback",
                ip_address="10.0.0.1",
                status="new"
            )
        ]

        mock_result = MagicMock()
        mock_result.all.return_value = submissions
        mock_session.scalars = AsyncMock(return_value=mock_result)
        mock_session.scalar = AsyncMock(return_value=1)

        result, total = await service.get_all_submissions(
            session=mock_session,
            status="new",
            limit=25,
            offset=0
        )

        assert len(result) == 1
        assert total == 1

    @pytest.mark.asyncio
    async def test_get_all_submissions_with_type_filter(self, service, mock_session):
        """Test filtering submissions by type."""
        from app.models.feedback_submission import FeedbackSubmission

        submissions = [
            FeedbackSubmission(
                feedback_type="issue",
                email="user@example.com",
                message="Bug report",
                ip_address="10.0.0.1"
            )
        ]

        mock_result = MagicMock()
        mock_result.all.return_value = submissions
        mock_session.scalars = AsyncMock(return_value=mock_result)
        mock_session.scalar = AsyncMock(return_value=1)

        result, total = await service.get_all_submissions(
            session=mock_session,
            feedback_type="issue",
            limit=25,
            offset=0
        )

        assert len(result) == 1
        assert total == 1

    @pytest.mark.asyncio
    async def test_update_submission_status(self, service, mock_session):
        """Test updating submission status."""
        from app.models.feedback_submission import FeedbackSubmission

        mock_submission = FeedbackSubmission(
            feedback_type="feedback",
            email="user@example.com",
            message="Test",
            ip_address="127.0.0.1",
            status="new"
        )
        mock_submission.feedback_id = 42

        mock_session.scalar = AsyncMock(return_value=mock_submission)
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()

        result = await service.update_submission(
            session=mock_session,
            feedback_id=42,
            status="in_review"
        )

        assert result is not None
        assert result.status == "in_review"

    @pytest.mark.asyncio
    async def test_update_submission_admin_notes(self, service, mock_session):
        """Test updating admin notes."""
        from app.models.feedback_submission import FeedbackSubmission

        mock_submission = FeedbackSubmission(
            feedback_type="feedback",
            email="user@example.com",
            message="Test",
            ip_address="127.0.0.1"
        )
        mock_submission.feedback_id = 42

        mock_session.scalar = AsyncMock(return_value=mock_submission)
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()

        result = await service.update_submission(
            session=mock_session,
            feedback_id=42,
            admin_notes="Contacted user via email"
        )

        assert result is not None
        assert result.admin_notes == "Contacted user via email"

    @pytest.mark.asyncio
    async def test_update_submission_not_found(self, service, mock_session):
        """Test updating non-existent submission."""
        from app.services.feedback_service import FeedbackNotFoundError

        mock_session.scalar = AsyncMock(return_value=None)

        with pytest.raises(FeedbackNotFoundError):
            await service.update_submission(
                session=mock_session,
                feedback_id=999,
                status="in_review"
            )

    @pytest.mark.asyncio
    async def test_update_submission_invalid_status(self, service, mock_session):
        """Test updating with invalid status."""
        from app.models.feedback_submission import FeedbackSubmission
        from app.services.feedback_service import InvalidStatusError

        mock_submission = FeedbackSubmission(
            feedback_type="feedback",
            email="user@example.com",
            message="Test",
            ip_address="127.0.0.1"
        )
        mock_submission.feedback_id = 42

        mock_session.scalar = AsyncMock(return_value=mock_submission)

        with pytest.raises(InvalidStatusError):
            await service.update_submission(
                session=mock_session,
                feedback_id=42,
                status="invalid_status"
            )


class TestFeedbackServiceStats:
    """Tests for FeedbackService.get_stats method."""

    @pytest.fixture
    def mock_session(self):
        """Create mock async session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def service(self):
        """Create FeedbackService instance."""
        from app.services.feedback_service import FeedbackService
        return FeedbackService()

    @pytest.mark.asyncio
    async def test_get_stats(self, service, mock_session):
        """Test getting feedback statistics."""
        # Mock type counts
        type_counts = [
            ("feedback", 10),
            ("issue", 5),
            ("waitlist", 3),
            ("contact", 2),
            ("newsletter", 1)
        ]

        # Mock status counts
        status_counts = [
            ("new", 8),
            ("in_review", 5),
            ("responded", 4),
            ("resolved", 2),
            ("archived", 1),
            ("spam", 1)
        ]

        # Create mock result objects
        type_result = MagicMock()
        type_result.all.return_value = type_counts

        status_result = MagicMock()
        status_result.all.return_value = status_counts

        mock_session.execute = AsyncMock(side_effect=[type_result, status_result])

        result = await service.get_stats(session=mock_session)

        assert "byType" in result
        assert "byStatus" in result
        assert result["byType"]["feedback"] == 10
        assert result["byType"]["issue"] == 5
        assert result["byStatus"]["new"] == 8
        assert result["byStatus"]["resolved"] == 2

    @pytest.mark.asyncio
    async def test_get_stats_empty(self, service, mock_session):
        """Test getting stats when no submissions exist."""
        type_result = MagicMock()
        type_result.all.return_value = []

        status_result = MagicMock()
        status_result.all.return_value = []

        mock_session.execute = AsyncMock(side_effect=[type_result, status_result])

        result = await service.get_stats(session=mock_session)

        assert result["byType"] == {}
        assert result["byStatus"] == {}
