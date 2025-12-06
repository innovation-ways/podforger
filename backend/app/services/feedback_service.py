"""
FeedbackService (F080).

Service for managing feedback submissions including CRUD operations,
rate limiting integration, and statistics.

See: docs/design/DD-F080-Feedback-System.md Section 5.1
"""
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feedback_submission import FeedbackSubmission
from app.schemas.feedback import FeedbackCreate
from app.services.feedback_rate_limiter import FeedbackRateLimiter

# =============================================================================
# Custom Exceptions
# =============================================================================

class FeedbackServiceError(Exception):
    """Base exception for FeedbackService errors."""
    pass


class RateLimitExceededError(FeedbackServiceError):
    """Raised when rate limit is exceeded."""
    def __init__(self, message: str = "Rate limit exceeded. Please try again later."):
        self.message = message
        super().__init__(self.message)


class FeedbackNotFoundError(FeedbackServiceError):
    """Raised when feedback submission is not found."""
    def __init__(self, feedback_id: int):
        self.feedback_id = feedback_id
        self.message = f"Feedback submission {feedback_id} not found"
        super().__init__(self.message)


class InvalidStatusError(FeedbackServiceError):
    """Raised when an invalid status is provided."""
    def __init__(self, status: str):
        self.status = status
        self.message = f"Invalid status: {status}. Valid statuses: {FeedbackSubmission.VALID_STATUSES}"
        super().__init__(self.message)


# =============================================================================
# FeedbackService
# =============================================================================

class FeedbackService:
    """
    Service for managing feedback submissions.

    Provides CRUD operations with rate limiting and statistics.
    """

    def __init__(self, rate_limiter: FeedbackRateLimiter | None = None):
        """
        Initialize FeedbackService.

        Args:
            rate_limiter: Optional rate limiter instance. If None, creates new one.
        """
        self.rate_limiter = rate_limiter or FeedbackRateLimiter()

    async def create_submission(
        self,
        session: AsyncSession,
        data: FeedbackCreate,
        user_id: int | None,
        ip_address: str,
        user_agent: str | None = None,
        user_email: str | None = None
    ) -> FeedbackSubmission:
        """
        Create a new feedback submission.

        Args:
            session: Database session
            data: Feedback data from request
            user_id: User ID if authenticated, None if anonymous
            ip_address: Client IP address
            user_agent: Browser user agent string
            user_email: User's email from account (for authenticated users)

        Returns:
            Created FeedbackSubmission instance

        Raises:
            RateLimitExceededError: If rate limit is exceeded
        """
        # Check rate limit
        is_limited = await self.rate_limiter.is_rate_limited(
            session=session,
            user_id=user_id,
            ip_address=ip_address
        )
        if is_limited:
            raise RateLimitExceededError()

        # Determine email: use account email for auth users, or request email
        email = user_email if user_email else data.email
        if not email:
            # This shouldn't happen if validation is correct, but provide fallback
            email = "anonymous@unknown.local"

        # Create submission
        submission = FeedbackSubmission(
            feedback_type=data.feedback_type,
            email=email,
            subject=data.subject,
            message=data.message,
            product_interest=data.product_interest,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            source_page=data.source_page
        )

        session.add(submission)
        await session.flush()
        await session.refresh(submission)

        return submission

    async def get_submission(
        self,
        session: AsyncSession,
        feedback_id: int,
        user_id: int | None = None
    ) -> FeedbackSubmission | None:
        """
        Get a feedback submission by ID.

        Args:
            session: Database session
            feedback_id: Feedback ID to retrieve
            user_id: If provided, only return if submission belongs to this user

        Returns:
            FeedbackSubmission if found, None otherwise
        """
        query = select(FeedbackSubmission).where(
            FeedbackSubmission.feedback_id == feedback_id
        )

        # If user_id provided, add filter
        if user_id is not None:
            query = query.where(FeedbackSubmission.user_id == user_id)

        return await session.scalar(query)

    async def get_user_submissions(
        self,
        session: AsyncSession,
        user_id: int,
        limit: int = 10,
        offset: int = 0
    ) -> tuple[list[FeedbackSubmission], int]:
        """
        Get submissions for a specific user.

        Args:
            session: Database session
            user_id: User ID to get submissions for
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            Tuple of (list of submissions, total count)
        """
        # Query for submissions
        query = (
            select(FeedbackSubmission)
            .where(FeedbackSubmission.user_id == user_id)
            .order_by(FeedbackSubmission.created_date.desc())
            .limit(limit)
            .offset(offset)
        )

        result = await session.scalars(query)
        submissions = result.all()

        # Count total
        count_query = select(func.count(FeedbackSubmission.feedback_id)).where(
            FeedbackSubmission.user_id == user_id
        )
        total = await session.scalar(count_query) or 0

        return list(submissions), total

    async def get_all_submissions(
        self,
        session: AsyncSession,
        limit: int = 25,
        offset: int = 0,
        status: str | None = None,
        feedback_type: str | None = None
    ) -> tuple[list[FeedbackSubmission], int]:
        """
        Get all submissions with optional filters (admin only).

        Args:
            session: Database session
            limit: Maximum number of results
            offset: Number of results to skip
            status: Filter by status (optional)
            feedback_type: Filter by feedback type (optional)

        Returns:
            Tuple of (list of submissions, total count)
        """
        # Build base query
        query = select(FeedbackSubmission)
        count_query = select(func.count(FeedbackSubmission.feedback_id))

        # Apply filters
        if status:
            query = query.where(FeedbackSubmission.status == status)
            count_query = count_query.where(FeedbackSubmission.status == status)

        if feedback_type:
            query = query.where(FeedbackSubmission.feedback_type == feedback_type)
            count_query = count_query.where(FeedbackSubmission.feedback_type == feedback_type)

        # Order and paginate
        query = (
            query
            .order_by(FeedbackSubmission.created_date.desc())
            .limit(limit)
            .offset(offset)
        )

        result = await session.scalars(query)
        submissions = result.all()

        # Get total count
        total = await session.scalar(count_query) or 0

        return list(submissions), total

    async def update_submission(
        self,
        session: AsyncSession,
        feedback_id: int,
        status: str | None = None,
        admin_notes: str | None = None
    ) -> FeedbackSubmission:
        """
        Update a feedback submission (admin only).

        Args:
            session: Database session
            feedback_id: Feedback ID to update
            status: New status (optional)
            admin_notes: Admin notes to set (optional)

        Returns:
            Updated FeedbackSubmission instance

        Raises:
            FeedbackNotFoundError: If submission not found
            InvalidStatusError: If invalid status provided
        """
        # Get submission
        submission = await session.scalar(
            select(FeedbackSubmission).where(
                FeedbackSubmission.feedback_id == feedback_id
            )
        )

        if not submission:
            raise FeedbackNotFoundError(feedback_id)

        # Validate status if provided
        if status is not None:
            if status not in FeedbackSubmission.VALID_STATUSES:
                raise InvalidStatusError(status)
            submission.status = status

        # Update admin notes if provided
        if admin_notes is not None:
            submission.admin_notes = admin_notes

        await session.flush()
        await session.refresh(submission)

        return submission

    async def get_stats(
        self,
        session: AsyncSession
    ) -> dict[str, Any]:
        """
        Get feedback statistics for admin dashboard.

        Returns:
            Dictionary with:
            - byType: Count per feedback type
            - byStatus: Count per status
        """
        # Get counts by type
        type_query = (
            select(
                FeedbackSubmission.feedback_type,
                func.count(FeedbackSubmission.feedback_id)
            )
            .group_by(FeedbackSubmission.feedback_type)
        )
        type_result = await session.execute(type_query)
        type_counts = dict(type_result.all())

        # Get counts by status
        status_query = (
            select(
                FeedbackSubmission.status,
                func.count(FeedbackSubmission.feedback_id)
            )
            .group_by(FeedbackSubmission.status)
        )
        status_result = await session.execute(status_query)
        status_counts = dict(status_result.all())

        return {
            "byType": type_counts,
            "byStatus": status_counts
        }
