"""
FeedbackRateLimiter Service (F080).

Rate limiter for feedback submissions.
Enforces 5 submissions per hour per user_id (authenticated) or IP (anonymous).

See: docs/design/DD-F080-Feedback-System.md Section 5.3
"""
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feedback_submission import FeedbackSubmission


class FeedbackRateLimiter:
    """
    Rate limiter for feedback submissions.

    Rate limit: 5 submissions per hour per:
    - user_id (for authenticated users)
    - ip_address (for anonymous users)
    """

    MAX_SUBMISSIONS_PER_HOUR = 5

    async def is_rate_limited(
        self,
        session: AsyncSession,
        user_id: int | None,
        ip_address: str
    ) -> bool:
        """
        Check if user/IP is rate limited.

        Args:
            session: Database session
            user_id: User ID if authenticated, None if anonymous
            ip_address: Client IP address

        Returns:
            True if rate limited (should reject), False if allowed
        """
        count = await self._get_submission_count(session, user_id, ip_address)
        return count >= self.MAX_SUBMISSIONS_PER_HOUR

    async def get_remaining_submissions(
        self,
        session: AsyncSession,
        user_id: int | None,
        ip_address: str
    ) -> int:
        """
        Get number of remaining submissions before rate limit.

        Args:
            session: Database session
            user_id: User ID if authenticated, None if anonymous
            ip_address: Client IP address

        Returns:
            Number of submissions remaining (0 if rate limited)
        """
        count = await self._get_submission_count(session, user_id, ip_address)
        remaining = self.MAX_SUBMISSIONS_PER_HOUR - count
        return max(0, remaining)  # Never negative

    async def _get_submission_count(
        self,
        session: AsyncSession,
        user_id: int | None,
        ip_address: str
    ) -> int:
        """
        Get count of submissions in the last hour.

        For authenticated users, count by user_id.
        For anonymous users, count by IP address.

        Args:
            session: Database session
            user_id: User ID if authenticated, None if anonymous
            ip_address: Client IP address

        Returns:
            Number of submissions in the last hour
        """
        one_hour_ago = datetime.now(UTC) - timedelta(hours=1)

        if user_id:
            # Authenticated users: limit by user_id
            query = select(func.count(FeedbackSubmission.feedback_id)).where(
                FeedbackSubmission.user_id == user_id,
                FeedbackSubmission.created_date >= one_hour_ago
            )
        else:
            # Anonymous users: limit by IP address
            query = select(func.count(FeedbackSubmission.feedback_id)).where(
                FeedbackSubmission.ip_address == ip_address,
                FeedbackSubmission.created_date >= one_hour_ago
            )

        count = await session.scalar(query)
        return count or 0
