"""
Feedback API Routes (F080).

Public and user endpoints for feedback submission and retrieval.
Supports both anonymous and authenticated submissions.

See: docs/design/DD-F080-Feedback-System.md Section 4.2
"""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_optional_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.feedback import (
    FeedbackCreate,
    FeedbackListResponse,
    FeedbackRead,
    FeedbackSubmitResponse,
)
from app.services.feedback_rate_limiter import FeedbackRateLimiter
from app.services.feedback_service import (
    FeedbackService,
    RateLimitExceededError,
)

router = APIRouter(prefix="/feedback", tags=["feedback"])

# Dependencies
feedback_service = FeedbackService(rate_limiter=FeedbackRateLimiter())


def get_client_ip(request: Request) -> str:
    """
    Get client IP address from request.

    Checks X-Forwarded-For header first (for proxy/load balancer),
    then falls back to request.client.host.
    """
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # Get first IP in chain (original client)
        return forwarded_for.split(",")[0].strip()

    if request.client:
        return request.client.host

    return "unknown"


def get_user_agent(request: Request) -> str | None:
    """Get User-Agent header from request."""
    return request.headers.get("User-Agent")


# =============================================================================
# Public Endpoints
# =============================================================================

@router.post(
    "",
    response_model=FeedbackSubmitResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit feedback",
    description="Submit feedback, newsletter signup, waitlist join, or issue report. "
    "Works for both anonymous and authenticated users."
)
async def submit_feedback(
    request: Request,
    data: FeedbackCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user)
) -> FeedbackSubmitResponse:
    """
    Submit feedback.

    For anonymous users: email is required.
    For authenticated users: email from account is used if not provided.

    Rate limit: 5 submissions per hour per user/IP.
    """
    # Validate email for anonymous users
    if current_user is None and not data.email:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Email is required for anonymous submissions"
        )

    try:
        # Get request metadata
        ip_address = get_client_ip(request)
        user_agent = get_user_agent(request)

        # Create submission
        submission = await feedback_service.create_submission(
            session=session,
            data=data,
            user_id=current_user.user_id if current_user else None,
            ip_address=ip_address,
            user_agent=user_agent,
            user_email=current_user.email if current_user else None
        )

        await session.commit()

        return FeedbackSubmitResponse(
            feedback_id=submission.feedback_id,
            message="Thank you for your feedback!"
        )

    except RateLimitExceededError as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later."
        ) from e


# =============================================================================
# User Endpoints (Authentication Required)
# =============================================================================

@router.get(
    "/my",
    response_model=FeedbackListResponse,
    summary="Get my feedback submissions",
    description="Get authenticated user's own feedback submissions with pagination."
)
async def get_my_feedback(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = 10,
    offset: int = 0
) -> FeedbackListResponse:
    """
    Get user's own feedback submissions.

    Returns paginated list of user's submissions.
    """
    submissions, total = await feedback_service.get_user_submissions(
        session=session,
        user_id=current_user.user_id,
        limit=limit,
        offset=offset
    )

    return FeedbackListResponse(
        submissions=[FeedbackRead.model_validate(s) for s in submissions],
        total=total,
        offset=offset,
        limit=limit
    )
