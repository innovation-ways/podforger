"""
Admin Feedback API Routes (F080).

Admin endpoints for managing feedback submissions.
Requires admin role.

See: docs/design/DD-F080-Feedback-System.md Section 4.3
"""
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.user import User
from app.schemas.feedback import (
    AdminFeedbackListResponse,
    FeedbackDetailResponse,
    FeedbackUpdate,
)
from app.services.feedback_rate_limiter import FeedbackRateLimiter
from app.services.feedback_service import (
    FeedbackNotFoundError,
    FeedbackService,
    InvalidStatusError,
)

router = APIRouter(prefix="/api/v1/admin/feedback", tags=["admin-feedback"])

# Dependencies
feedback_service = FeedbackService(rate_limiter=FeedbackRateLimiter())


# =============================================================================
# Admin Endpoints
# =============================================================================

@router.get(
    "",
    response_model=AdminFeedbackListResponse,
    summary="List all feedback submissions",
    description="Get paginated list of all feedback submissions with filters and stats. Admin only."
)
async def list_feedback(
    session: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin),
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status_filter: str | None = Query(None, alias="status", description="Filter by status"),
    feedback_type: str | None = Query(None, alias="feedbackType", description="Filter by type")
) -> AdminFeedbackListResponse:
    """
    List all feedback submissions with filtering and pagination.

    Returns submissions along with statistics breakdown.
    """
    # Get submissions
    submissions, total = await feedback_service.get_all_submissions(
        session=session,
        limit=limit,
        offset=offset,
        status=status_filter,
        feedback_type=feedback_type
    )

    # Get stats
    stats = await feedback_service.get_stats(session=session)

    return AdminFeedbackListResponse(
        submissions=[FeedbackDetailResponse.model_validate(s) for s in submissions],
        total=total,
        offset=offset,
        limit=limit,
        stats=stats
    )


@router.get(
    "/stats",
    response_model=dict[str, Any],
    summary="Get feedback statistics",
    description="Get feedback submission statistics. Admin only."
)
async def get_feedback_stats(
    session: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin)
) -> dict[str, Any]:
    """
    Get feedback statistics.

    Returns counts by type and status.
    """
    return await feedback_service.get_stats(session=session)


@router.get(
    "/{feedback_id}",
    response_model=FeedbackDetailResponse,
    summary="Get feedback details",
    description="Get detailed view of a single feedback submission. Admin only."
)
async def get_feedback(
    feedback_id: int,
    session: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin)
) -> FeedbackDetailResponse:
    """
    Get detailed view of a feedback submission.

    Includes all fields including admin-only fields.
    """
    submission = await feedback_service.get_submission(
        session=session,
        feedback_id=feedback_id
    )

    if not submission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Feedback submission {feedback_id} not found"
        )

    return FeedbackDetailResponse.model_validate(submission)


@router.patch(
    "/{feedback_id}",
    response_model=FeedbackDetailResponse,
    summary="Update feedback",
    description="Update feedback status and/or admin notes. Admin only."
)
async def update_feedback(
    feedback_id: int,
    data: FeedbackUpdate,
    session: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin)
) -> FeedbackDetailResponse:
    """
    Update a feedback submission.

    Can update status and/or admin notes.
    """
    try:
        submission = await feedback_service.update_submission(
            session=session,
            feedback_id=feedback_id,
            status=data.status,
            admin_notes=data.admin_notes
        )

        await session.commit()

        return FeedbackDetailResponse.model_validate(submission)

    except FeedbackNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Feedback submission {feedback_id} not found"
        ) from e
    except InvalidStatusError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        ) from e
