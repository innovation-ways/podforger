"""
Usage API endpoints for F094 Usage History.

Provides REST API for:
- Viewing paginated usage history with running balance
- Filtering by event type and date range
- Summary of current month activity
- Expiring minutes notifications
"""

import logging
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_tier_service
from app.core.database import get_db
from app.models.user import User
from app.schemas.usage import UsageHistoryResponse
from app.services.tier_service import TierService
from app.services.usage_history_service import UsageHistoryService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/usage", tags=["usage"])


@router.get("/history", response_model=UsageHistoryResponse)
async def get_usage_history(
    types: list[str] | None = Query(
        None,
        description="Filter by event types: monthly_quota, purchase, consumption, expired, manual_grant",
    ),
    from_date: datetime | None = Query(
        None, description="Start date filter (ISO format)"
    ),
    to_date: datetime | None = Query(
        None, description="End date filter (ISO format)"
    ),
    cursor: str | None = Query(
        None, description="Pagination cursor (usage_record_id from previous page)"
    ),
    limit: int = Query(
        50, ge=1, le=100, description="Items per page (default: 50, max: 100)"
    ),
    current_user: User = Depends(get_current_user),
    tier_service: TierService = Depends(get_tier_service),
    db: AsyncSession = Depends(get_db),
) -> UsageHistoryResponse:
    """
    Get paginated usage history for the current user.

    Returns all usage events (purchases, consumption, grants, expirations) with:
    - Running balance after each event (historical, not current)
    - Summary of this month's activity (episodes generated, minutes used)
    - Info about expiring minutes (packages expiring within 30 days)
    - Cursor-based pagination for infinite scroll

    **Query Parameters:**
    - `types`: Filter by event types (can specify multiple)
    - `from_date`: Only show events on or after this date
    - `to_date`: Only show events on or before this date
    - `cursor`: Pagination cursor from previous response
    - `limit`: Number of events per page (1-100, default 50)

    **Response:**
    - `events`: List of usage events in descending chronological order
    - `summary`: This month stats and expiring soon warning
    - `pagination`: has_more flag and next_cursor for infinite scroll

    **Event Types:**
    - `monthly_quota`: Monthly subscription credit grant (+minutes)
    - `purchase`: A la carte package purchase (+minutes)
    - `consumption`: Episode generation (-minutes)
    - `expired`: Unused minutes expired (-minutes)
    - `manual_grant`: Admin-granted credits (+minutes)
    """
    logger.debug(
        f"get_usage_history called for user_id={current_user.user_id}, "
        f"types={types}, from_date={from_date}, to_date={to_date}, "
        f"cursor={cursor}, limit={limit}"
    )

    service = UsageHistoryService(db, tier_service)
    return await service.get_usage_history(
        user_id=current_user.user_id,
        types=types,
        from_date=from_date,
        to_date=to_date,
        cursor=cursor,
        limit=limit,
    )
