"""
Quota management API endpoints (F049).

Public endpoints for quota checking and usage tracking.
"""

import structlog
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.quota import (
    QuotaCheckResponse,
    UsageSummaryResponse,
    BillingPeriodInfo,
    ConsumptionHistoryResponse,
    ConsumptionHistoryRecord,
    QuotaBalanceResponse,
    ExpiringMinutesResponse,
    ExpiringMinute,
)
from app.services.usage_service import UsageService
from app.services.quota_service import QuotaService
from app.services.tier_service import TierService

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1", tags=["quota"])


@router.get("/quota/check", response_model=QuotaCheckResponse)
async def check_quota(
    duration: int = Query(..., ge=1, le=120, description="Requested episode duration in minutes"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Check if user can generate episode of requested duration.

    Query Parameters:
        duration: Requested episode duration (1-120 minutes)

    Returns:
        {
            "allowed": true,
            "will_use_alacarte": false,
            "remaining_monthly_minutes": 120,
            "remaining_alacarte_minutes": 0,
            "reason": null
        }

    Error Codes:
        - 200: Quota check result (allowed or denied)
        - 401: Unauthorized
    """
    tier_service = TierService(db)
    usage_service = UsageService(db, tier_service)
    quota_service = QuotaService(db, tier_service)

    result = await quota_service.can_generate_episode(current_user.id, duration)

    return QuotaCheckResponse(**result)


@router.get("/users/me/usage", response_model=UsageSummaryResponse)
async def get_my_usage(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user's usage summary for dashboard.

    Returns:
        {
            "tier": "pro",
            "monthly_quota": 240,
            "monthly_used": 120,
            "monthly_remaining": 120,
            "alacarte_balance": 60,
            "total_available": 180,
            "billing_period": {
                "start": "2025-11-01T00:00:00Z",
                "end": "2025-12-01T00:00:00Z"
            },
            "percentage_used": 50.0
        }

    Error Codes:
        - 200: Usage summary returned
        - 401: Unauthorized
    """
    tier_service = TierService(db)
    usage_service = UsageService(db, tier_service)

    # Get tier and balance
    tier_name = await tier_service.get_user_tier(current_user.id)
    balance = await usage_service.get_quota_balance(current_user.id)

    # Calculate percentage
    percentage_used = (
        (balance["monthly_used"] / balance["monthly_quota"]) * 100
        if balance["monthly_quota"] > 0
        else 0
    )

    return UsageSummaryResponse(
        tier=tier_name,
        monthly_quota=balance["monthly_quota"],
        monthly_used=balance["monthly_used"],
        monthly_remaining=balance["monthly_remaining"],
        alacarte_balance=balance["alacarte_balance"],
        total_available=balance["total_available"],
        billing_period=BillingPeriodInfo(
            start=balance["billing_period_start"],
            end=balance["billing_period_end"],
        ),
        percentage_used=round(percentage_used, 1),
    )


@router.get("/users/me/usage/history", response_model=ConsumptionHistoryResponse)
async def get_consumption_history(
    limit: int = Query(20, ge=1, le=100, description="Number of records to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's consumption history (for usage dashboard).

    Query Parameters:
        limit: Number of records (1-100, default 20)
        offset: Offset for pagination (default 0)

    Returns:
        {
            "records": [
                {
                    "usage_record_id": 123,
                    "episode_id": 456,
                    "minutes": -30,
                    "description": "Episode generation: My Episode",
                    "created_at": "2025-11-18T10:30:00Z"
                }
            ],
            "total_count": 50,
            "offset": 0,
            "limit": 20
        }

    Error Codes:
        - 200: History returned
        - 401: Unauthorized
    """
    from sqlalchemy import select, func
    from app.models.billing import UsageRecord

    # Get total count
    count_stmt = select(func.count(UsageRecord.usage_record_id)).where(
        UsageRecord.user_id == current_user.id,
        UsageRecord.record_type == "consumption"
    )
    count_result = await db.execute(count_stmt)
    total_count = count_result.scalar_one()

    # Get records
    records_stmt = (
        select(UsageRecord)
        .where(
            UsageRecord.user_id == current_user.id,
            UsageRecord.record_type == "consumption"
        )
        .order_by(UsageRecord.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    records_result = await db.execute(records_stmt)
    records = records_result.scalars().all()

    # Convert to response
    history_records = [
        ConsumptionHistoryRecord(
            usage_record_id=r.usage_record_id,
            episode_id=r.episode_id,
            minutes=r.minutes,
            description=r.description or "",
            created_at=r.created_at
        )
        for r in records
    ]

    return ConsumptionHistoryResponse(
        records=history_records,
        total_count=total_count,
        offset=offset,
        limit=limit
    )


@router.get("/users/me/quota/balance", response_model=QuotaBalanceResponse)
async def get_quota_balance(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user's quota balance details.

    Returns:
        {
            "monthly_quota": 240,
            "monthly_used": 120,
            "monthly_remaining": 120,
            "alacarte_balance": 60,
            "total_available": 180,
            "billing_period_start": "2025-11-01T00:00:00Z",
            "billing_period_end": "2025-12-01T00:00:00Z"
        }

    Error Codes:
        - 200: Balance returned
        - 401: Unauthorized
    """
    tier_service = TierService(db)
    usage_service = UsageService(db, tier_service)

    balance = await usage_service.get_quota_balance(current_user.id)

    return QuotaBalanceResponse(
        monthly_quota=balance["monthly_quota"],
        monthly_used=balance["monthly_used"],
        monthly_remaining=balance["monthly_remaining"],
        alacarte_balance=balance["alacarte_balance"],
        total_available=balance["total_available"],
        billing_period_start=balance["billing_period_start"],
        billing_period_end=balance["billing_period_end"]
    )


@router.get("/users/me/quota/expiring", response_model=ExpiringMinutesResponse)
async def get_expiring_minutes(
    days: int = Query(30, ge=1, le=90, description="Number of days to look ahead"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a la carte minutes expiring within specified days.

    Query Parameters:
        days: Number of days to look ahead (1-90, default 30)

    Returns:
        {
            "expiring_soon": [
                {
                    "usage_record_id": 123,
                    "minutes": 60,
                    "expires_at": "2025-12-01T00:00:00Z",
                    "days_until_expiry": 5,
                    "description": "Purchased 60 minutes"
                }
            ],
            "total_expiring_minutes": 60
        }

    Error Codes:
        - 200: Expiring minutes returned
        - 401: Unauthorized
    """
    tier_service = TierService(db)
    usage_service = UsageService(db, tier_service)

    expiring_data = await usage_service.get_expiring_minutes(current_user.id, days)

    # Convert to Pydantic models
    expiring_minutes = [
        ExpiringMinute(**record)
        for record in expiring_data["expiring_soon"]
    ]

    return ExpiringMinutesResponse(
        expiring_soon=expiring_minutes,
        total_expiring_minutes=expiring_data["total_expiring_minutes"]
    )
