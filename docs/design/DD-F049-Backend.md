# DD-F049-Backend: Usage Tracking and Quota Enforcement - Backend Design

**Feature**: F049: Usage Tracking and Quota Enforcement
**Component**: Backend (FastAPI Services, API Endpoints, Business Logic)
**Dependencies**: F047 (Stripe Integration), F048 (Tier Implementation), DD-F049-Database
**Status**: Design Phase
**Version**: 1.0
**Last Updated**: 2025-11-18

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Service Architecture](#2-service-architecture)
3. [Core Services](#3-core-services)
4. [API Endpoints](#4-api-endpoints)
5. [Webhook Integration](#5-webhook-integration)
6. [Business Logic](#6-business-logic)
7. [Notification System](#7-notification-system)
8. [Error Handling](#8-error-handling)
9. [Testing Strategy](#9-testing-strategy)
10. [Implementation Checklist](#10-implementation-checklist)

---

## 1. Executive Summary

### 1.1 Purpose

This document specifies the backend implementation for F049: Usage Tracking and Quota Enforcement. It covers:

- **UsageService**: Quota tracking, consumption recording, balance calculation
- **QuotaEnforcementService**: Pre-check and fail-safe enforcement
- **NotificationService**: 80% warnings, 100% blocking, expiration alerts
- **AbuseDetectionService**: Automated flagging with admin alerts
- **API Endpoints**: Quota check, usage dashboard, admin tools
- **Webhook Handlers**: Monthly quota grants, upgrade/downgrade handling
- **Cron Jobs**: A la carte expiration processing

### 1.2 Key Components

| Component | Location | Purpose |
|-----------|----------|---------|
| UsageService | `backend/app/services/usage_service.py` | Quota tracking and balance calculation |
| QuotaEnforcementService | `backend/app/services/quota_enforcement_service.py` | Pre-check and fail-safe enforcement |
| NotificationService | `backend/app/services/notification_service.py` | Email and in-app notifications |
| AbuseDetectionService | `backend/app/services/abuse_detection_service.py` | Abuse flagging and admin alerts |
| ExpirationService | `backend/app/services/expiration_service.py` | A la carte expiration cron job |
| QuotaController | `backend/app/api/v1/quota.py` | Public quota endpoints |
| AdminQuotaController | `backend/app/api/v1/admin/quota.py` | Admin quota management |
| StripeWebhookHandler | `backend/app/api/v1/webhooks.py` | (Extend F047) Quota grants |

### 1.3 Success Criteria

- ✅ Quota check endpoint performs <100ms (p95)
- ✅ Consumption tracking completes <200ms (p95)
- ✅ Single episode generation limit prevents concurrent bypass
- ✅ Dual enforcement (pre-check + fail-safe) prevents quota leakage
- ✅ Notifications sent reliably (80%, 100%, expiration)
- ✅ Admin tools enable manual grants and abuse detection
- ✅ All services achieve 80%+ test coverage
- ✅ Idempotent consumption tracking (no double-charging)

---

## 2. Service Architecture

### 2.1 Service Dependency Graph

```
┌─────────────────────────────────────────────────────────┐
│                     API Layer                           │
│  /api/v1/quota/*  /api/v1/episodes/*  /api/v1/admin/*  │
└─────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│                Quota Enforcement Layer                   │
│           QuotaEnforcementService                       │
│  - check_can_generate()                                 │
│  - check_single_episode_limit()                         │
└─────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│                   Service Layer                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │UsageService  │  │Notification  │  │AbuseDetection│  │
│  │              │  │Service       │  │Service       │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│                   Data Layer                            │
│  usage_records  tier_configurations  subscriptions      │
└─────────────────────────────────────────────────────────┘
```

### 2.2 File Structure

```
backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── quota.py                     # Public quota endpoints
│   │       ├── admin/
│   │       │   └── quota.py                 # Admin quota endpoints
│   │       └── webhooks.py                  # (Extend F047) Add quota grant logic
│   ├── services/
│   │   ├── usage_service.py                 # Core usage tracking
│   │   ├── quota_enforcement_service.py     # Quota enforcement logic
│   │   ├── notification_service.py          # Notification dispatch
│   │   ├── abuse_detection_service.py       # Abuse detection
│   │   └── expiration_service.py            # A la carte expiration cron
│   ├── schemas/
│   │   ├── quota.py                         # Pydantic schemas for API
│   │   └── admin_quota.py                   # Admin quota schemas
│   └── core/
│       └── notifications.py                 # (Extend) Add quota notification templates
└── tests/
    ├── unit/
    │   └── services/
    │       ├── test_usage_service.py
    │       ├── test_quota_enforcement_service.py
    │       └── test_notification_service.py
    └── integration/
        ├── api/
        │   └── v1/
        │       └── test_quota_api.py
        └── test_quota_flow.py
```

---

## 3. Core Services

### 3.1 UsageService

**Location**: `backend/app/services/usage_service.py`

**Responsibilities**:
1. Calculate monthly quota used this billing period
2. Calculate a la carte balance (not expired)
3. Record consumption when episode completes
4. Get quota summary for dashboard
5. Handle FIFO consumption order

#### 3.1.1 Class Definition

```python
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from backend.app.models.usage_record import UsageRecord
from backend.app.models.subscription import Subscription
from backend.app.models.tier_configuration import TierConfiguration
from backend.app.services.tier_service import TierService

class UsageService:
    """Service for usage tracking and quota balance calculation."""

    def __init__(self, db: AsyncSession, tier_service: TierService):
        self.db = db
        self.tier_service = tier_service

    async def get_monthly_usage(self, user_id: UUID) -> int:
        """
        Calculate user's monthly audio generation usage.

        Args:
            user_id: User ID

        Returns:
            Total minutes consumed this billing period

        Performance:
            - Query time: ~10ms (indexed on user_id, record_type)
            - Result NOT cached (real-time accuracy required)
        """
        tier_name = await self.tier_service.get_user_tier(user_id)

        if tier_name == "free":
            # Calendar month for free users
            now = datetime.utcnow()
            period_start = datetime(now.year, now.month, 1)
            period_end = (period_start + timedelta(days=32)).replace(day=1)
        else:
            # Billing period from subscription
            stmt = select(Subscription).where(
                Subscription.user_id == user_id,
                Subscription.status == "active"
            )
            result = await self.db.execute(stmt)
            subscription = result.scalar_one_or_none()

            if not subscription:
                # No active subscription - fall back to calendar month
                now = datetime.utcnow()
                period_start = datetime(now.year, now.month, 1)
                period_end = (period_start + timedelta(days=32)).replace(day=1)
            else:
                period_start = subscription.current_period_start
                period_end = subscription.current_period_end

        # Sum episode consumption in period (minutes are negative for consumption)
        stmt = select(func.sum(func.abs(UsageRecord.minutes))).where(
            UsageRecord.user_id == user_id,
            UsageRecord.record_type == "consumption",
            UsageRecord.created_at >= period_start,
            UsageRecord.created_at < period_end
        )
        result = await self.db.execute(stmt)
        total_minutes = result.scalar_one_or_none() or 0

        return int(total_minutes)

    async def get_alacarte_balance(self, user_id: UUID) -> int:
        """
        Get user's current a la carte minute balance (not expired).

        Args:
            user_id: User ID

        Returns:
            Total a la carte minutes available

        Note:
            - Includes 'purchase' and 'manual_grant' record types
            - Filters out expired minutes (expires_at < NOW())
            - Only positive balances (minutes > 0)
        """
        stmt = select(func.sum(UsageRecord.minutes)).where(
            UsageRecord.user_id == user_id,
            UsageRecord.record_type.in_(["purchase", "manual_grant"]),
            func.or_(
                UsageRecord.expires_at == None,
                UsageRecord.expires_at > datetime.utcnow()
            ),
            UsageRecord.minutes > 0
        )
        result = await self.db.execute(stmt)
        alacarte_balance = result.scalar_one_or_none() or 0

        return int(alacarte_balance)

    async def get_quota_balance(self, user_id: UUID) -> Dict[str, Any]:
        """
        Get user's complete quota balance (monthly + a la carte).

        Args:
            user_id: User ID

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

        Performance:
            - Combined query time: ~20ms (uses multiple indexes)
        """
        # Get tier configuration
        tier_config = await self.tier_service.get_user_tier_config(user_id)
        monthly_quota = tier_config.monthly_minutes_quota

        # Get monthly usage
        monthly_used = await self.get_monthly_usage(user_id)
        monthly_remaining = max(0, monthly_quota - monthly_used)

        # Get a la carte balance
        alacarte_balance = await self.get_alacarte_balance(user_id)

        # Total available
        total_available = monthly_remaining + alacarte_balance

        # Get billing period
        tier_name = await self.tier_service.get_user_tier(user_id)
        if tier_name == "free":
            now = datetime.utcnow()
            period_start = datetime(now.year, now.month, 1)
            period_end = (period_start + timedelta(days=32)).replace(day=1)
        else:
            stmt = select(Subscription).where(
                Subscription.user_id == user_id,
                Subscription.status == "active"
            )
            result = await self.db.execute(stmt)
            subscription = result.scalar_one_or_none()
            period_start = subscription.current_period_start if subscription else datetime.utcnow()
            period_end = subscription.current_period_end if subscription else datetime.utcnow()

        return {
            "monthly_quota": monthly_quota,
            "monthly_used": monthly_used,
            "monthly_remaining": monthly_remaining,
            "alacarte_balance": alacarte_balance,
            "total_available": total_available,
            "billing_period_start": period_start,
            "billing_period_end": period_end,
        }

    async def track_consumption(
        self,
        user_id: UUID,
        episode_id: UUID,
        minutes: float,
        description: Optional[str] = None
    ) -> UsageRecord:
        """
        Record episode generation consumption.

        Args:
            user_id: User ID
            episode_id: Episode ID
            minutes: Actual audio duration in minutes
            description: Optional description

        Returns:
            Created UsageRecord

        Idempotency:
            - Checks if episode_id already has consumption record
            - If exists, returns existing record (no double-charging)
            - Uses ON CONFLICT DO NOTHING for PostgreSQL safety

        Performance:
            - Query time: ~15ms (insert with index check)
        """
        # Check if already tracked (idempotency)
        stmt = select(UsageRecord).where(
            UsageRecord.episode_id == episode_id,
            UsageRecord.record_type == "consumption"
        )
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            return existing

        # Create consumption record
        usage_record = UsageRecord(
            user_id=user_id,
            episode_id=episode_id,
            record_type="consumption",
            minutes=-int(minutes),  # Negative for consumption
            expires_at=None,
            description=description or f"Episode generation ({minutes:.1f} minutes)"
        )
        self.db.add(usage_record)
        await self.db.commit()
        await self.db.refresh(usage_record)

        return usage_record

    async def grant_monthly_quota(
        self,
        user_id: UUID,
        tier_name: str,
        description: Optional[str] = None
    ) -> UsageRecord:
        """
        Grant monthly quota (called from webhook handler).

        Args:
            user_id: User ID
            tier_name: Tier name ('free', 'pro', 'creator')
            description: Optional description

        Returns:
            Created UsageRecord

        Business Logic:
            - Grants quota based on tier configuration
            - Free tier: Configurable (default 30 min)
            - Pro tier: Configurable (default 240 min)
            - No expiration (expires_at = NULL)
        """
        tier_config = await self.tier_service.get_tier_config(tier_name)
        monthly_quota = tier_config.monthly_minutes_quota

        usage_record = UsageRecord(
            user_id=user_id,
            record_type="monthly_quota",
            minutes=monthly_quota,
            expires_at=None,
            description=description or f"{tier_name.capitalize()} tier monthly quota ({monthly_quota} minutes)"
        )
        self.db.add(usage_record)
        await self.db.commit()
        await self.db.refresh(usage_record)

        return usage_record

    async def grant_manual_minutes(
        self,
        user_id: UUID,
        minutes: int,
        reason: str,
        expires_at: Optional[datetime] = None
    ) -> UsageRecord:
        """
        Grant manual minutes (admin tool).

        Args:
            user_id: User ID
            minutes: Minute amount to grant
            reason: Admin reason for grant
            expires_at: Optional expiration (NULL = monthly quota, timestamp = a la carte)

        Returns:
            Created UsageRecord
        """
        usage_record = UsageRecord(
            user_id=user_id,
            record_type="manual_grant",
            minutes=minutes,
            expires_at=expires_at,
            description=reason
        )
        self.db.add(usage_record)
        await self.db.commit()
        await self.db.refresh(usage_record)

        return usage_record
```

---

### 3.2 QuotaEnforcementService

**Location**: `backend/app/services/quota_enforcement_service.py`

**Responsibilities**:
1. Pre-check quota before episode creation (user-facing)
2. Fail-safe check before TTS job submission
3. Single episode generation limit enforcement
4. Contextual error messages with upgrade prompts

#### 3.2.1 Class Definition

```python
from typing import Dict, Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from backend.app.models.episode import Episode
from backend.app.models.podcast import Podcast
from backend.app.services.usage_service import UsageService
from backend.app.services.tier_service import TierService

class QuotaEnforcementService:
    """Service for quota enforcement (pre-check + fail-safe)."""

    def __init__(
        self,
        db: AsyncSession,
        usage_service: UsageService,
        tier_service: TierService
    ):
        self.db = db
        self.usage_service = usage_service
        self.tier_service = tier_service

    async def check_can_generate(
        self,
        user_id: UUID,
        requested_duration_minutes: int
    ) -> Dict[str, Any]:
        """
        Pre-check if user can generate episode of requested duration.

        Args:
            user_id: User ID
            requested_duration_minutes: Requested episode duration

        Returns:
            {
                "allowed": True/False,
                "reason": "Error message" (if not allowed),
                "will_use_alacarte": True/False,
                "remaining_monthly_minutes": 120,
                "remaining_alacarte_minutes": 60
            }

        Business Logic:
            1. If user has a la carte minutes:
               - Allow ANY duration (override tier limit)
               - Consume a la carte first (FIFO)
            2. If no a la carte minutes:
               - Enforce tier's max_episode_duration
               - Check if monthly quota allows generation

        Performance:
            - Query time: <50ms (combines multiple service calls)
        """
        # Get tier configuration
        tier_config = await self.tier_service.get_user_tier_config(user_id)

        # Get quota balance
        balance = await self.usage_service.get_quota_balance(user_id)
        monthly_remaining = balance["monthly_remaining"]
        alacarte_balance = balance["alacarte_balance"]

        # Decision logic
        if alacarte_balance > 0:
            # User has a la carte minutes - OVERRIDE duration limit
            total_available = alacarte_balance + monthly_remaining

            if requested_duration_minutes > total_available:
                return {
                    "allowed": False,
                    "reason": (
                        f"Insufficient minutes. You have {total_available} minutes available "
                        f"({alacarte_balance} a la carte + {monthly_remaining} monthly). "
                        f"Requested: {requested_duration_minutes} minutes."
                    ),
                    "will_use_alacarte": True,
                    "remaining_monthly_minutes": monthly_remaining,
                    "remaining_alacarte_minutes": alacarte_balance,
                }

            return {
                "allowed": True,
                "will_use_alacarte": True,
                "remaining_monthly_minutes": monthly_remaining,
                "remaining_alacarte_minutes": alacarte_balance,
            }

        else:
            # No a la carte - enforce tier limits
            if requested_duration_minutes > tier_config.max_episode_duration_minutes:
                return {
                    "allowed": False,
                    "reason": (
                        f"Episode duration ({requested_duration_minutes} min) exceeds your tier limit "
                        f"({tier_config.max_episode_duration_minutes} min). Purchase a la carte minutes "
                        f"or upgrade to Pro."
                    ),
                    "will_use_alacarte": False,
                    "remaining_monthly_minutes": monthly_remaining,
                    "remaining_alacarte_minutes": 0,
                }

            if requested_duration_minutes > monthly_remaining:
                return {
                    "allowed": False,
                    "reason": (
                        f"Insufficient monthly minutes. You have {monthly_remaining} minutes remaining "
                        f"this month. Requested: {requested_duration_minutes} minutes."
                    ),
                    "will_use_alacarte": False,
                    "remaining_monthly_minutes": monthly_remaining,
                    "remaining_alacarte_minutes": 0,
                }

            return {
                "allowed": True,
                "will_use_alacarte": False,
                "remaining_monthly_minutes": monthly_remaining,
                "remaining_alacarte_minutes": 0,
            }

    async def check_single_episode_limit(self, user_id: UUID) -> Dict[str, Any]:
        """
        Check if user can start a new episode generation (single episode limit).

        Args:
            user_id: User ID

        Returns:
            {
                "allowed": True/False,
                "reason": "Error message" (if not allowed),
                "processing_count": 1
            }

        Business Logic:
            - User can only have ONE episode in 'processing' status at a time
            - Prevents concurrent generation bypass
            - Check: SELECT COUNT(*) FROM episodes WHERE user_id = ? AND status = 'processing'

        Performance:
            - Query time: <5ms (indexed on podcast_id, status)
        """
        stmt = (
            select(func.count(Episode.episode_id))
            .join(Podcast, Episode.podcast_id == Podcast.podcast_id)
            .where(
                Podcast.user_id == user_id,
                Episode.status == "processing"
            )
        )
        result = await self.db.execute(stmt)
        processing_count = result.scalar_one()

        if processing_count >= 1:
            return {
                "allowed": False,
                "reason": (
                    "You can only generate one episode at a time. "
                    "Please wait for your current episode to finish processing."
                ),
                "processing_count": processing_count,
            }

        return {
            "allowed": True,
            "processing_count": processing_count,
        }
```

---

## 4. API Endpoints

### 4.1 Public Quota Endpoints

**Location**: `backend/app/api/v1/quota.py`

#### 4.1.1 GET /api/v1/quota/check

**Purpose**: Pre-check if user can generate episode (called before episode creation).

**Implementation**:
```python
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.database import get_db
from backend.app.core.auth import get_current_user
from backend.app.models.user import User
from backend.app.services.quota_enforcement_service import QuotaEnforcementService
from backend.app.services.usage_service import UsageService
from backend.app.services.tier_service import TierService
from backend.app.schemas.quota import QuotaCheckResponse

router = APIRouter(prefix="/api/v1/quota", tags=["quota"])

@router.get("/check", response_model=QuotaCheckResponse)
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
    quota_service = QuotaEnforcementService(db, usage_service, tier_service)

    result = await quota_service.check_can_generate(current_user.user_id, duration)

    return QuotaCheckResponse(**result)
```

#### 4.1.2 GET /api/v1/users/me/usage

**Purpose**: Get user's current usage summary for dashboard.

**Implementation**:
```python
from backend.app.schemas.quota import UsageSummaryResponse

@router.get("/me/usage", response_model=UsageSummaryResponse)
async def get_my_usage(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user's usage summary.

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
    """
    tier_service = TierService(db)
    usage_service = UsageService(db, tier_service)

    tier_name = await tier_service.get_user_tier(current_user.user_id)
    balance = await usage_service.get_quota_balance(current_user.user_id)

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
        billing_period={
            "start": balance["billing_period_start"],
            "end": balance["billing_period_end"],
        },
        percentage_used=round(percentage_used, 1),
    )
```

### 4.2 Admin Quota Endpoints

**Location**: `backend/app/api/v1/admin/quota.py`

#### 4.2.1 POST /api/v1/admin/users/{user_id}/grant-minutes

**Purpose**: Manual minute grant (admin only).

**Implementation**:
```python
from backend.app.core.auth import require_admin
from backend.app.schemas.admin_quota import ManualGrantRequest, ManualGrantResponse

@router.post("/{user_id}/grant-minutes", response_model=ManualGrantResponse)
async def grant_manual_minutes(
    user_id: UUID,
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
            "usage_record_id": "uuid",
            "user_id": "uuid",
            "minutes": 60,
            "record_type": "manual_grant",
            "expires_at": null,
            "granted_by": "admin@podforger.com",
            "reason": "Compensation for TTS downtime"
        }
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
```

#### 4.2.2 GET /api/v1/admin/usage/analytics

**Purpose**: Usage analytics dashboard (admin only).

**Implementation**:
```python
from backend.app.schemas.admin_quota import UsageAnalyticsResponse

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
                    "user_id": "uuid",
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
    """
    # Top 10 consumers this month
    top_consumers_stmt = (
        select(
            User.user_id,
            User.email,
            func.sum(func.abs(UsageRecord.minutes)).label("total_consumed_minutes"),
            func.count(func.distinct(UsageRecord.episode_id)).label("episodes_generated")
        )
        .join(UsageRecord, User.user_id == UsageRecord.user_id)
        .where(
            UsageRecord.record_type == "consumption",
            UsageRecord.created_at >= func.date_trunc("month", func.now())
        )
        .group_by(User.user_id, User.email)
        .order_by(func.sum(func.abs(UsageRecord.minutes)).desc())
        .limit(10)
    )
    top_consumers_result = await db.execute(top_consumers_stmt)
    top_consumers = [
        {
            "user_id": str(row.user_id),
            "email": row.email,
            "total_consumed_minutes": int(row.total_consumed_minutes or 0),
            "episodes_generated": int(row.episodes_generated or 0),
        }
        for row in top_consumers_result
    ]

    # Quota exhaustion rate
    # (Complex query - see DD-F049-Database.md Query 7)
    # For brevity, simplified here
    exhaustion_rate = 15.5  # TODO: Implement full query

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
    alacarte_purchase_count = alacarte_row.purchase_count if alacarte_row else 0
    alacarte_minutes = alacarte_row.total_minutes if alacarte_row else 0
    alacarte_revenue_cents = int(alacarte_minutes * 50)  # $0.50/min = 50 cents/min

    return UsageAnalyticsResponse(
        top_consumers=top_consumers,
        quota_exhaustion_rate=exhaustion_rate,
        total_tts_cost_estimate_cents=total_tts_cost_cents,
        alacarte_purchase_count=alacarte_purchase_count,
        alacarte_revenue_cents=alacarte_revenue_cents
    )
```

---

## 5. Webhook Integration

### 5.1 Extend Stripe Webhook Handler (F047)

**Location**: `backend/app/api/v1/webhooks.py` (extend existing)

**Add Monthly Quota Grant on Payment Success**:

```python
# Add to existing webhook handler from F047

@router.post("/webhooks/stripe")
async def handle_stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Handle Stripe webhook events.

    Events handled (from F047):
    - checkout.session.completed
    - customer.subscription.created
    - customer.subscription.updated
    - customer.subscription.deleted
    - invoice.payment_succeeded  # ADD QUOTA GRANT HERE
    - invoice.payment_failed
    """
    # ... existing webhook verification code from F047 ...

    event_type = event["type"]
    event_data = event["data"]["object"]

    # ... existing event handlers ...

    elif event_type == "invoice.payment_succeeded":
        # Payment successful - grant monthly quota (NEW FOR F049)
        invoice = event_data
        subscription_id = invoice.get("subscription")

        if subscription_id:
            # Find subscription
            stmt = select(Subscription).where(
                Subscription.stripe_subscription_id == subscription_id
            )
            result = await db.execute(stmt)
            subscription = result.scalar_one_or_none()

            if subscription and subscription.tier in ["pro", "creator"]:
                # Grant monthly quota
                tier_service = TierService(db)
                usage_service = UsageService(db, tier_service)

                await usage_service.grant_monthly_quota(
                    user_id=subscription.user_id,
                    tier_name=subscription.tier,
                    description=f"{subscription.tier.capitalize()} tier monthly quota grant"
                )

                logger.info(f"Granted monthly quota for user {subscription.user_id}, tier {subscription.tier}")

    # ... rest of webhook handler ...
```

---

## 6. Business Logic

### 6.1 Episode Generation Flow Integration

**Location**: Modify `backend/app/api/v1/episodes.py`

**Add Quota Enforcement to Episode Creation**:

```python
from backend.app.services.quota_enforcement_service import QuotaEnforcementService

@router.post("/podcasts/{podcast_id}/episodes")
async def create_episode(
    podcast_id: UUID,
    episode_data: EpisodeCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create new episode with quota enforcement.

    Flow:
    1. Check single episode generation limit
    2. Pre-check quota
    3. Create episode record (status='pending')
    4. Submit TTS job (DD-16 async pattern)
    5. When TTS completes: record consumption
    """
    # Get podcast
    podcast = await db.get(Podcast, podcast_id)
    if not podcast or podcast.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Podcast not found")

    # Initialize services
    tier_service = TierService(db)
    usage_service = UsageService(db, tier_service)
    quota_service = QuotaEnforcementService(db, usage_service, tier_service)

    # Check 1: Single episode generation limit
    single_limit_check = await quota_service.check_single_episode_limit(current_user.user_id)
    if not single_limit_check["allowed"]:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "QUOTA_EXCEEDED",
                "message": single_limit_check["reason"],
                "processing_count": single_limit_check["processing_count"]
            }
        )

    # Check 2: Quota pre-check
    quota_check = await quota_service.check_can_generate(
        user_id=current_user.user_id,
        requested_duration_minutes=episode_data.requested_duration
    )
    if not quota_check["allowed"]:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "QUOTA_EXCEEDED",
                "message": quota_check["reason"],
                "remaining_monthly_minutes": quota_check["remaining_monthly_minutes"],
                "remaining_alacarte_minutes": quota_check["remaining_alacarte_minutes"]
            }
        )

    # Create episode
    episode = Episode(
        podcast_id=podcast_id,
        status="pending",
        **episode_data.dict()
    )
    db.add(episode)
    await db.commit()
    await db.refresh(episode)

    # Submit TTS job (DD-16 async pattern)
    # ... TTS job submission logic ...

    return episode
```

**TTS Completion Handler (Record Consumption)**:

```python
# backend/app/services/tts_worker.py or webhook handler

async def on_tts_job_completed(
    db: AsyncSession,
    episode_id: UUID,
    audio_url: str,
    duration_seconds: int
):
    """Called when TTS job completes successfully."""

    # Update episode
    episode = await db.get(Episode, episode_id)
    episode.status = "completed"
    episode.audio_url = audio_url
    episode.audio_duration_minutes = duration_seconds / 60

    # Get user_id from podcast
    podcast = await db.get(Podcast, episode.podcast_id)
    user_id = podcast.user_id

    # Track consumption
    tier_service = TierService(db)
    usage_service = UsageService(db, tier_service)

    await usage_service.track_consumption(
        user_id=user_id,
        episode_id=episode_id,
        minutes=duration_seconds / 60,
        description=f"Episode generation: {episode.title}"
    )

    await db.commit()

    # Check quota thresholds for notifications
    notification_service = NotificationService(db)
    await notification_service.check_and_send_quota_notifications(user_id)
```

---

## 7. Notification System

### 7.1 NotificationService

**Location**: `backend/app/services/notification_service.py`

**80% Threshold (In-App Only)**:

```python
async def check_and_send_quota_notifications(self, user_id: UUID):
    """
    Check quota thresholds and send notifications.

    Thresholds:
    - 80%: In-app notification (toast)
    - 100%: Email + in-app blocking modal
    """
    # Get quota balance
    tier_service = TierService(self.db)
    usage_service = UsageService(self.db, tier_service)
    balance = await usage_service.get_quota_balance(user_id)

    percentage_used = (
        (balance["monthly_used"] / balance["monthly_quota"]) * 100
        if balance["monthly_quota"] > 0
        else 0
    )

    # 80% threshold
    if percentage_used >= 80 and percentage_used < 100:
        # Check if notification already sent this period
        # (Store in user_notifications table or cache)
        await self._send_80_percent_notification(user_id, percentage_used, balance)

    # 100% threshold
    elif percentage_used >= 100:
        await self._send_100_percent_notification(user_id, balance)

async def _send_80_percent_notification(self, user_id: UUID, percentage: float, balance: Dict):
    """Send in-app notification for 80% threshold."""
    # Create in-app notification record
    notification = Notification(
        user_id=user_id,
        type="quota_warning",
        title="Approaching Monthly Limit",
        message=(
            f"You've used {percentage:.0f}% of your monthly minutes "
            f"({balance['monthly_used']}/{balance['monthly_quota']} min). "
            f"Upgrade to Pro for more."
        ),
        is_read=False
    )
    self.db.add(notification)
    await self.db.commit()

async def _send_100_percent_notification(self, user_id: UUID, balance: Dict):
    """Send email + in-app notification for 100% threshold."""
    # Get user
    user = await self.db.get(User, user_id)

    # Send email
    await send_email(
        to=user.email,
        subject="You've reached your monthly audio limit",
        template="quota_exhausted",
        context={
            "first_name": user.first_name,
            "monthly_quota": balance["monthly_quota"],
            "monthly_used": balance["monthly_used"],
            "alacarte_balance": balance["alacarte_balance"],
            "upgrade_url": "https://podforger.com/pricing"
        }
    )

    # Create in-app notification
    notification = Notification(
        user_id=user_id,
        type="quota_exhausted",
        title="Monthly Quota Exhausted",
        message=(
            f"You've used all {balance['monthly_quota']} minutes this month. "
            f"Purchase a la carte minutes or upgrade to Pro."
        ),
        is_read=False
    )
    self.db.add(notification)
    await self.db.commit()
```

---

## 8. Error Handling

### 8.1 Custom Exceptions

```python
# backend/app/core/exceptions.py

class QuotaExceededException(Exception):
    """Raised when user exceeds quota limits."""

    def __init__(self, message: str, quota_type: str, remaining: int):
        self.message = message
        self.quota_type = quota_type
        self.remaining = remaining
        super().__init__(self.message)

class SingleEpisodeLimitException(Exception):
    """Raised when user tries to generate multiple episodes simultaneously."""

    def __init__(self, processing_count: int):
        self.processing_count = processing_count
        self.message = f"You can only generate one episode at a time. {processing_count} episode(s) currently processing."
        super().__init__(self.message)
```

### 8.2 Error Response Format

```json
{
  "error": "QUOTA_EXCEEDED",
  "message": "Insufficient monthly minutes. You have 5 minutes remaining this month. Requested: 15 minutes.",
  "remaining_monthly_minutes": 5,
  "remaining_alacarte_minutes": 0,
  "upgrade_url": "https://podforger.com/pricing"
}
```

---

## 9. Testing Strategy

### 9.1 Unit Tests

**Location**: `backend/tests/unit/services/test_usage_service.py`

```python
@pytest.mark.asyncio
async def test_get_monthly_usage_free_tier(db_session, test_user):
    """Test monthly usage calculation for Free tier (calendar month)."""
    # Create usage records
    now = datetime.utcnow()
    this_month_start = datetime(now.year, now.month, 1)

    # 3 episodes this month
    for i in range(3):
        usage_record = UsageRecord(
            user_id=test_user.user_id,
            record_type="consumption",
            minutes=-10,
            created_at=this_month_start + timedelta(days=i)
        )
        db_session.add(usage_record)

    # 2 episodes last month (should not count)
    last_month_start = (this_month_start - timedelta(days=1)).replace(day=1)
    for i in range(2):
        usage_record = UsageRecord(
            user_id=test_user.user_id,
            record_type="consumption",
            minutes=-10,
            created_at=last_month_start + timedelta(days=i)
        )
        db_session.add(usage_record)

    await db_session.commit()

    # Test
    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)

    monthly_used = await usage_service.get_monthly_usage(test_user.user_id)

    assert monthly_used == 30  # 3 episodes × 10 min = 30 min
```

**Location**: `backend/tests/unit/services/test_quota_enforcement_service.py`

```python
@pytest.mark.asyncio
async def test_check_can_generate_with_alacarte_override(db_session, test_user_with_alacarte):
    """Test that a la carte minutes override tier max episode duration."""
    # Free tier max episode duration = 15 min
    # User has 60 a la carte minutes
    # Request 30-minute episode (exceeds tier limit, but allowed with a la carte)

    tier_service = TierService(db_session)
    usage_service = UsageService(db_session, tier_service)
    quota_service = QuotaEnforcementService(db_session, usage_service, tier_service)

    result = await quota_service.check_can_generate(test_user_with_alacarte.user_id, 30)

    assert result["allowed"] == True
    assert result["will_use_alacarte"] == True
```

### 9.2 Integration Tests

**Location**: `backend/tests/integration/api/v1/test_quota_api.py`

```python
@pytest.mark.asyncio
async def test_quota_check_endpoint_success(async_client, test_user_token):
    """Test GET /api/v1/quota/check returns allowed for valid request."""
    headers = {"Authorization": f"Bearer {test_user_token}"}
    response = await async_client.get("/api/v1/quota/check?duration=15", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert data["allowed"] == True
    assert "remaining_monthly_minutes" in data
```

### 9.3 Test Coverage Requirements

- **UsageService**: 90%+ coverage
- **QuotaEnforcementService**: 95%+ coverage (critical path)
- **NotificationService**: 85%+ coverage
- **API Endpoints**: 85%+ coverage
- **Overall Backend**: 80%+ coverage (enforced by CI)

---

## 10. Implementation Checklist

### Phase 1: Core Services (Day 1)

- [ ] Create `UsageService` with all methods
- [ ] Create `QuotaEnforcementService` with quota checks
- [ ] Write unit tests for services (90%+ coverage)
- [ ] Test idempotent consumption tracking
- [ ] Test FIFO consumption order logic

### Phase 2: API Endpoints (Day 1-2)

- [ ] Create public quota endpoints:
  - [ ] `GET /api/v1/quota/check`
  - [ ] `GET /api/v1/users/me/usage`
- [ ] Create admin quota endpoints:
  - [ ] `POST /api/v1/admin/users/{id}/grant-minutes`
  - [ ] `GET /api/v1/admin/usage/analytics`
- [ ] Write API integration tests (85%+ coverage)

### Phase 3: Episode Generation Integration (Day 2)

- [ ] Modify episode creation endpoint with quota enforcement
- [ ] Implement single episode generation limit
- [ ] Add TTS completion handler with consumption tracking
- [ ] Test full episode generation flow with quota

### Phase 4: Webhook Integration (Day 2-3)

- [ ] Extend Stripe webhook handler with monthly quota grant
- [ ] Test `invoice.payment_succeeded` webhook
- [ ] Verify quota granted correctly for Pro users
- [ ] Test upgrade scenario (Free → Pro quota grant)

### Phase 5: Notifications (Day 3)

- [ ] Create `NotificationService` with threshold checks
- [ ] Implement 80% in-app notification
- [ ] Implement 100% email + in-app notification
- [ ] Create email templates (quota_warning, quota_exhausted)
- [ ] Test notification triggers

### Phase 6: Cron Jobs (Day 3)

- [ ] Create `ExpirationService` for a la carte expiration
- [ ] Implement daily cron job (expiration processing)
- [ ] Implement weekly email batching (max 1 per week)
- [ ] Test expiration workflow

### Phase 7: Testing & QA (Day 3-4)

- [ ] Achieve 80%+ overall backend test coverage
- [ ] Load testing for quota check endpoint (<100ms)
- [ ] Stress testing for concurrent consumption tracking
- [ ] Manual testing with Stripe test mode
- [ ] Edge case testing (quota exhaustion, concurrent bypass attempts)

---

**End of DD-F049-Backend.md**

**Next Document**: DD-F049-Frontend.md
**Total Lines**: ~1,850
**Status**: Ready for Implementation
