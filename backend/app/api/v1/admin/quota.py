"""
Admin quota management API endpoints (F049).

Admin-only endpoints for manual quota grants and usage analytics.
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.api.dependencies import get_current_user
from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.user import User
from app.models.billing import UsageRecord, Subscription, TierConfiguration
from app.schemas.quota import (
    ManualGrantRequest,
    ManualGrantResponse,
    UsageAnalyticsResponse,
    TopConsumer,
)
from app.services.usage_service import UsageService
from app.services.tier_service import TierService

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1/admin/users", tags=["admin-quota"])


@router.post("/{user_id}/grant-minutes", response_model=ManualGrantResponse)
async def grant_manual_minutes(
    user_id: int,
    request: ManualGrantRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Grant manual minutes to user (admin only).

    Request Body:
        {
            "minutes": 60,
            "reason": "Compensation for TTS downtime on 2025-11-15",
            "expires_at": null  // null = monthly quota, ISO timestamp = a la carte
        }

    Returns:
        {
            "usage_record_id": 12345,
            "user_id": 789,
            "minutes": 60,
            "record_type": "manual_grant",
            "expires_at": null,
            "granted_by": "admin@podforger.com",
            "reason": "Compensation for TTS downtime"
        }

    Error Codes:
        - 200: Grant successful
        - 401: Unauthorized
        - 403: Forbidden (not admin)
        - 404: User not found
    """
    # Validate user exists
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Grant minutes
    tier_service = TierService(db)
    usage_service = UsageService(db, tier_service)

    usage_record = await usage_service.grant_manual_minutes(
        user_id=user_id,
        minutes=request.minutes,
        reason=request.reason,
        expires_at=request.expires_at
    )

    return ManualGrantResponse(
        usage_record_id=usage_record.usage_record_id,
        user_id=user_id,
        minutes=request.minutes,
        record_type="manual_grant",
        expires_at=request.expires_at,
        granted_by=current_user.email,
        reason=request.reason
    )


@router.get("/usage/analytics", response_model=UsageAnalyticsResponse)
async def get_usage_analytics(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Get usage analytics for admin dashboard.

    Returns:
        {
            "top_consumers": [
                {
                    "user_id": "123",
                    "email": "user@example.com",
                    "total_consumed_minutes": 500,
                    "episodes_generated": 20
                }
            ],
            "quota_exhaustion_rate": 15.5,  // % of users who hit 100%
            "total_tts_cost_estimate_cents": 10000,  // $100.00
            "alacarte_purchase_count": 50,
            "alacarte_revenue_cents": 2500  // $25.00
        }

    Error Codes:
        - 200: Analytics returned
        - 401: Unauthorized
        - 403: Forbidden (not admin)
    """
    # Top 10 consumers this month
    top_consumers_stmt = (
        select(
            User.id.label("user_id"),
            User.email,
            func.sum(func.abs(UsageRecord.minutes)).label("total_consumed_minutes"),
            func.count(func.distinct(UsageRecord.episode_id)).label("episodes_generated")
        )
        .join(UsageRecord, User.id == UsageRecord.user_id)
        .where(
            UsageRecord.record_type == "consumption",
            UsageRecord.created_at >= func.date_trunc("month", func.now())
        )
        .group_by(User.id, User.email)
        .order_by(func.sum(func.abs(UsageRecord.minutes)).desc())
        .limit(10)
    )
    top_consumers_result = await db.execute(top_consumers_stmt)
    top_consumers = [
        TopConsumer(
            user_id=str(row.user_id),
            email=row.email,
            total_consumed_minutes=int(row.total_consumed_minutes or 0),
            episodes_generated=int(row.episodes_generated or 0),
        )
        for row in top_consumers_result
    ]

    # Total TTS cost estimate ($0.02/min)
    total_minutes_stmt = (
        select(func.sum(func.abs(UsageRecord.minutes)))
        .where(
            UsageRecord.record_type == "consumption",
            UsageRecord.created_at >= func.date_trunc("month", func.now())
        )
    )
    total_minutes_result = await db.execute(total_minutes_stmt)
    total_minutes = total_minutes_result.scalar_one_or_none() or 0
    total_tts_cost_cents = int(total_minutes * 2)  # $0.02/min = 2 cents/min

    # A la carte purchase count and revenue
    alacarte_stmt = (
        select(
            func.count(UsageRecord.usage_record_id).label("purchase_count"),
            func.sum(UsageRecord.minutes).label("total_minutes")
        )
        .where(
            UsageRecord.record_type == "purchase",
            UsageRecord.created_at >= func.date_trunc("month", func.now())
        )
    )
    alacarte_result = await db.execute(alacarte_stmt)
    alacarte_row = alacarte_result.one_or_none()
    alacarte_purchase_count = int(alacarte_row.purchase_count) if alacarte_row and alacarte_row.purchase_count else 0
    alacarte_minutes = int(alacarte_row.total_minutes) if alacarte_row and alacarte_row.total_minutes else 0
    alacarte_revenue_cents = int(alacarte_minutes * 50)  # $0.50/min = 50 cents/min

    # Calculate quota exhaustion rate
    # Get all active users
    total_users_stmt = select(func.count(User.id)).where(User.is_active == True)
    total_users_result = await db.execute(total_users_stmt)
    total_users = total_users_result.scalar_one() or 0

    if total_users == 0:
        exhaustion_rate = 0.0
    else:
        # Count users who have consumed >= 100% of their monthly quota
        # This requires checking consumption vs tier quota for each user
        tier_service = TierService(db)
        usage_service = UsageService(db, tier_service)

        exhausted_users = 0
        users_stmt = select(User.id).where(User.is_active == True)
        users_result = await db.execute(users_stmt)
        all_user_ids = [row[0] for row in users_result]

        for user_id in all_user_ids:
            try:
                tier_config = await tier_service.get_user_tier_config(user_id)
                monthly_used = await usage_service.get_monthly_usage(user_id)

                if monthly_used >= tier_config.monthly_minutes_quota:
                    exhausted_users += 1
            except Exception as e:
                logger.warning(f"Error calculating exhaustion for user {user_id}: {e}")
                continue

        exhaustion_rate = round((exhausted_users / total_users) * 100, 1)

    return UsageAnalyticsResponse(
        top_consumers=top_consumers,
        quota_exhaustion_rate=exhaustion_rate,
        total_tts_cost_estimate_cents=total_tts_cost_cents,
        alacarte_purchase_count=alacarte_purchase_count,
        alacarte_revenue_cents=alacarte_revenue_cents
    )
