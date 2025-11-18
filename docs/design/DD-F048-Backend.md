# DD-F048-Backend: Subscription Tier Implementation - Backend Design

**Feature**: F048: Subscription Tier Implementation
**Component**: Backend (FastAPI Services, API Endpoints, Business Logic)
**Dependencies**: F047 (Stripe Integration), DD-F048-Database
**Status**: Design Phase
**Version**: 1.0
**Last Updated**: 2025-11-18

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Service Architecture](#2-service-architecture)
3. [Core Services](#3-core-services)
4. [API Endpoints](#4-api-endpoints)
5. [Feature Gate System](#5-feature-gate-system)
6. [Webhook Integration](#6-webhook-integration)
7. [Business Logic](#7-business-logic)
8. [Error Handling](#8-error-handling)
9. [Testing Strategy](#9-testing-strategy)
10. [Implementation Checklist](#10-implementation-checklist)

---

## 1. Executive Summary

### 1.1 Purpose

This document specifies the backend implementation for F048: Subscription Tier Implementation. It covers:

- **TierService**: Centralized tier determination and feature gate checking
- **DowngradeService**: Handles side effects when users downgrade tiers
- **QuotaService**: Enforces consumption limits (minutes, podcasts, episode duration)
- **Feature Gate Decorators**: Protect endpoints with tier/feature requirements
- **API Endpoints**: Public and admin tier management endpoints
- **Webhook Integration**: React to Stripe subscription lifecycle events

### 1.2 Key Components

| Component | Location | Purpose |
|-----------|----------|---------|
| TierService | `backend/app/services/tier_service.py` | Tier determination, feature access checking |
| DowngradeService | `backend/app/services/downgrade_service.py` | Execute downgrade side effects |
| QuotaService | `backend/app/services/quota_service.py` | Enforce minute/podcast/duration limits |
| TierController | `backend/app/api/v1/tiers.py` | Public tier endpoints |
| AdminTierController | `backend/app/api/v1/admin/tiers.py` | Admin tier management |
| FeatureGateDecorators | `backend/app/core/feature_gates.py` | Endpoint protection decorators |
| WebhookHandler | `backend/app/api/v1/stripe_webhooks.py` | (Extend F047) Handle subscription events |

### 1.3 Success Criteria

- ✅ Tier determination performs &lt;50ms with request-level caching
- ✅ Feature gates correctly block unauthorized access (403 responses)
- ✅ Downgrade side effects execute within 5 seconds of webhook
- ✅ Quota enforcement prevents over-consumption (validated in tests)
- ✅ Admin can grant free Pro access and extend subscriptions
- ✅ All services achieve 80%+ test coverage
- ✅ Mock Stripe responses enable local development without account

---

## 2. Service Architecture

### 2.1 Service Dependency Graph

```
┌─────────────────────────────────────────────────────────┐
│                     API Layer                           │
│  /api/v1/tiers/*  /api/v1/podcasts/*  /api/v1/admin/*  │
└─────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│                  Feature Gate Layer                     │
│      @require_tier()  @require_feature()                │
└─────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│                   Service Layer                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ TierService  │  │QuotaService  │  │Downgrade     │  │
│  │              │  │              │  │Service       │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│                   Data Layer                            │
│  tier_configurations  subscriptions  podcasts  episodes │
└─────────────────────────────────────────────────────────┘
```

### 2.2 Request-Level Caching Strategy

**Problem**: Tier determination requires DB queries, but may be called multiple times per request (feature gates + quota checks).

**Solution**: Use FastAPI dependency injection with `@lru_cache` scoped to request lifecycle.

```python
from functools import lru_cache
from fastapi import Request

@lru_cache(maxsize=1)
def get_tier_service() -> TierService:
    """Singleton TierService instance."""
    return TierService()

async def get_cached_user_tier(
    request: Request,
    user_id: int,
    tier_service: TierService = Depends(get_tier_service)
) -> str:
    """
    Get user tier with request-level caching.

    Cache key: request.state.user_tier_{user_id}
    Invalidation: Automatic at end of request
    """
    cache_key = f"user_tier_{user_id}"

    if hasattr(request.state, cache_key):
        return getattr(request.state, cache_key)

    tier = await tier_service.get_user_tier(user_id)
    setattr(request.state, cache_key, tier)

    return tier
```

---

## 3. Core Services

### 3.1 TierService

**Location**: `backend/app/services/tier_service.py`

**Responsibilities**:
1. Determine user's current tier from active subscription
2. Fetch tier configuration (limits and feature gates)
3. Check feature access for specific features
4. Provide tier comparison data for pricing page

#### 3.1.1 Class Definition

```python
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.app.models.subscription import Subscription
from backend.app.models.tier_configuration import TierConfiguration
from backend.app.core.database import get_db

class TierService:
    """Service for tier determination and feature access checking."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_tier(self, user_id: int) -> str:
        """
        Determine user's current tier based on active subscription.

        Logic:
        1. Query subscriptions for user_id
        2. Find subscription with status='active' AND current_period_end > now()
        3. Return subscription.tier if found, else 'free'

        Args:
            user_id: User ID to check

        Returns:
            Tier name: 'free', 'pro', or 'creator'

        Performance:
            - Query time: ~10ms (indexed on user_id + status)
            - Result cached at request level
        """
        stmt = (
            select(Subscription)
            .where(
                Subscription.user_id == user_id,
                Subscription.status == "active",
                Subscription.current_period_end > datetime.utcnow()
            )
            .limit(1)
        )

        result = await self.db.execute(stmt)
        subscription = result.scalar_one_or_none()

        if subscription:
            return subscription.tier  # 'pro' or 'creator'
        else:
            return "free"  # Default tier

    async def get_tier_config(self, tier_name: str) -> Optional[TierConfiguration]:
        """
        Fetch tier configuration for a given tier.

        Args:
            tier_name: Tier name ('free', 'pro', 'creator')

        Returns:
            TierConfiguration object or None if not found
        """
        stmt = (
            select(TierConfiguration)
            .where(
                TierConfiguration.tier_name == tier_name,
                TierConfiguration.is_active == True
            )
        )

        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_tier_config(self, user_id: int) -> TierConfiguration:
        """
        Get user's current tier configuration.

        Args:
            user_id: User ID

        Returns:
            TierConfiguration object

        Raises:
            ValueError: If tier configuration not found (should never happen)
        """
        tier_name = await self.get_user_tier(user_id)
        tier_config = await self.get_tier_config(tier_name)

        if not tier_config:
            raise ValueError(f"Tier configuration not found for tier: {tier_name}")

        return tier_config

    async def check_feature_access(
        self,
        user_id: int,
        feature: str
    ) -> bool:
        """
        Check if user has access to a specific feature.

        Args:
            user_id: User ID
            feature: Feature name (e.g., 'can_publish_publicly', 'has_analytics')

        Returns:
            True if user has access, False otherwise

        Example:
            has_access = await tier_service.check_feature_access(
                user_id=123,
                feature='can_publish_publicly'
            )
        """
        tier_config = await self.get_user_tier_config(user_id)
        return getattr(tier_config, feature, False)

    async def get_all_tiers(self) -> list[TierConfiguration]:
        """
        Get all active tier configurations for pricing page.

        Returns:
            List of TierConfiguration objects ordered by sort_order
        """
        stmt = (
            select(TierConfiguration)
            .where(TierConfiguration.is_active == True)
            .order_by(TierConfiguration.sort_order)
        )

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_tier_comparison(self) -> Dict[str, Any]:
        """
        Get tier comparison data for pricing page.

        Returns:
            Dictionary with tier details and feature matrix

        Example Response:
        {
            "tiers": [
                {
                    "tier_name": "free",
                    "display_name": "Free Tier",
                    "monthly_minutes_quota": 30,
                    "features": {
                        "can_publish_publicly": false,
                        "has_analytics": false
                    }
                },
                ...
            ]
        }
        """
        tiers = await self.get_all_tiers()

        tier_data = []
        for tier in tiers:
            tier_data.append({
                "tier_name": tier.tier_name,
                "display_name": tier.display_name,
                "description": tier.description,
                "monthly_minutes_quota": tier.monthly_minutes_quota,
                "max_podcasts": tier.max_podcasts,
                "max_episode_duration_minutes": tier.max_episode_duration_minutes,
                "retention_days": tier.retention_days,
                "features": {
                    "can_publish_publicly": tier.can_publish_publicly,
                    "has_analytics": tier.has_analytics,
                    "has_youtube_integration": tier.has_youtube_integration,
                    "has_rss_feeds": tier.has_rss_feeds,
                }
            })

        return {"tiers": tier_data}
```

---

### 3.2 QuotaService

**Location**: `backend/app/services/quota_service.py`

**Responsibilities**:
1. Check if user can create new podcast (max_podcasts limit)
2. Check if user can generate episode (monthly minutes, episode duration)
3. Calculate remaining quota (minutes, podcasts)
4. Handle a la carte minute consumption override

#### 3.2.1 Class Definition

```python
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from backend.app.models.podcast import Podcast
from backend.app.models.episode import Episode
from backend.app.models.subscription import Subscription
from backend.app.models.tier_configuration import TierConfiguration
from backend.app.services.tier_service import TierService

class QuotaService:
    """Service for quota enforcement and consumption tracking."""

    def __init__(self, db: AsyncSession, tier_service: TierService):
        self.db = db
        self.tier_service = tier_service

    async def can_create_podcast(self, user_id: int) -> Dict[str, Any]:
        """
        Check if user can create a new podcast.

        Logic:
        1. Get user's tier configuration (max_podcasts)
        2. Count user's existing podcasts
        3. Allow if max_podcasts is NULL (unlimited) or count < max_podcasts

        Args:
            user_id: User ID

        Returns:
            {
                "allowed": bool,
                "reason": str,  # If not allowed
                "current_count": int,
                "max_allowed": int | None
            }
        """
        tier_config = await self.tier_service.get_user_tier_config(user_id)

        # Count existing podcasts
        stmt = select(func.count(Podcast.id)).where(Podcast.user_id == user_id)
        result = await self.db.execute(stmt)
        current_count = result.scalar_one()

        # Check limit
        if tier_config.max_podcasts is None:
            # Unlimited
            return {
                "allowed": True,
                "current_count": current_count,
                "max_allowed": None
            }

        if current_count >= tier_config.max_podcasts:
            return {
                "allowed": False,
                "reason": f"You have reached the maximum of {tier_config.max_podcasts} podcasts for your tier. Upgrade to Pro for unlimited podcasts.",
                "current_count": current_count,
                "max_allowed": tier_config.max_podcasts
            }

        return {
            "allowed": True,
            "current_count": current_count,
            "max_allowed": tier_config.max_podcasts
        }

    async def can_generate_episode(
        self,
        user_id: int,
        requested_duration_minutes: int
    ) -> Dict[str, Any]:
        """
        Check if user can generate an episode of requested duration.

        Logic:
        1. Get user's tier configuration (max_episode_duration, monthly_minutes_quota)
        2. Check a la carte minutes balance
        3. If user has a la carte minutes:
           - Allow ANY duration (override tier limit)
           - Consume a la carte first, then monthly quota
        4. If no a la carte minutes:
           - Enforce tier's max_episode_duration
           - Check if monthly quota allows generation

        Args:
            user_id: User ID
            requested_duration_minutes: Requested episode duration

        Returns:
            {
                "allowed": bool,
                "reason": str,  # If not allowed
                "will_use_alacarte": bool,
                "remaining_monthly_minutes": int,
                "remaining_alacarte_minutes": int
            }
        """
        tier_config = await self.tier_service.get_user_tier_config(user_id)

        # Get a la carte balance
        alacarte_minutes = await self._get_alacarte_balance(user_id)

        # Get monthly usage
        monthly_used = await self._get_monthly_usage(user_id)
        monthly_remaining = tier_config.monthly_minutes_quota - monthly_used

        # Decision logic
        if alacarte_minutes > 0:
            # User has a la carte minutes - OVERRIDE duration limit
            total_available = alacarte_minutes + monthly_remaining

            if requested_duration_minutes > total_available:
                return {
                    "allowed": False,
                    "reason": f"Insufficient minutes. You have {total_available} minutes available ({alacarte_minutes} a la carte + {monthly_remaining} monthly). Requested: {requested_duration_minutes} minutes.",
                    "will_use_alacarte": True,
                    "remaining_monthly_minutes": monthly_remaining,
                    "remaining_alacarte_minutes": alacarte_minutes
                }

            return {
                "allowed": True,
                "will_use_alacarte": True,
                "remaining_monthly_minutes": monthly_remaining,
                "remaining_alacarte_minutes": alacarte_minutes
            }

        else:
            # No a la carte - enforce tier limits
            if requested_duration_minutes > tier_config.max_episode_duration_minutes:
                return {
                    "allowed": False,
                    "reason": f"Episode duration ({requested_duration_minutes} min) exceeds your tier limit ({tier_config.max_episode_duration_minutes} min). Purchase a la carte minutes or upgrade to Pro.",
                    "will_use_alacarte": False,
                    "remaining_monthly_minutes": monthly_remaining,
                    "remaining_alacarte_minutes": 0
                }

            if requested_duration_minutes > monthly_remaining:
                return {
                    "allowed": False,
                    "reason": f"Insufficient monthly minutes. You have {monthly_remaining} minutes remaining this month. Requested: {requested_duration_minutes} minutes.",
                    "will_use_alacarte": False,
                    "remaining_monthly_minutes": monthly_remaining,
                    "remaining_alacarte_minutes": 0
                }

            return {
                "allowed": True,
                "will_use_alacarte": False,
                "remaining_monthly_minutes": monthly_remaining,
                "remaining_alacarte_minutes": 0
            }

    async def _get_alacarte_balance(self, user_id: int) -> int:
        """
        Get user's current a la carte minute balance.

        NOTE: This queries the alacarte_minutes table from F047.
        Returns 0 if no active balance found.
        """
        # TODO: Implement when F047's alacarte_minutes table is available
        # For now, return 0 (no a la carte minutes)
        return 0

    async def _get_monthly_usage(self, user_id: int) -> int:
        """
        Calculate user's monthly audio generation usage.

        Logic:
        1. Get user's current billing period (from subscription)
        2. Sum episode.audio_duration_minutes where:
           - episode.created_at BETWEEN current_period_start AND current_period_end
           - episode.status = 'completed'
        3. Return total minutes consumed

        For Free users (no subscription):
        - Use calendar month (first day to last day of current month)
        """
        tier_name = await self.tier_service.get_user_tier(user_id)

        if tier_name == "free":
            # Calendar month for free users
            now = datetime.utcnow()
            period_start = datetime(now.year, now.month, 1)
            period_end = (period_start + timedelta(days=32)).replace(day=1)  # First day of next month
        else:
            # Billing period from subscription
            stmt = (
                select(Subscription)
                .where(
                    Subscription.user_id == user_id,
                    Subscription.status == "active"
                )
            )
            result = await self.db.execute(stmt)
            subscription = result.scalar_one_or_none()

            if not subscription:
                # No active subscription - shouldn't happen for Pro users
                # Fall back to calendar month
                now = datetime.utcnow()
                period_start = datetime(now.year, now.month, 1)
                period_end = (period_start + timedelta(days=32)).replace(day=1)
            else:
                period_start = subscription.current_period_start
                period_end = subscription.current_period_end

        # Sum episode durations in period
        stmt = (
            select(func.sum(Episode.audio_duration_minutes))
            .join(Podcast, Episode.podcast_id == Podcast.id)
            .where(
                Podcast.user_id == user_id,
                Episode.status == "completed",
                Episode.created_at >= period_start,
                Episode.created_at < period_end
            )
        )

        result = await self.db.execute(stmt)
        total_minutes = result.scalar_one_or_none() or 0

        return total_minutes

    async def get_quota_summary(self, user_id: int) -> Dict[str, Any]:
        """
        Get user's current quota usage summary.

        Returns:
            {
                "tier": str,
                "podcasts": {
                    "current": int,
                    "max": int | None
                },
                "monthly_minutes": {
                    "used": int,
                    "quota": int,
                    "remaining": int,
                    "percentage_used": float
                },
                "alacarte_minutes": int,
                "billing_period": {
                    "start": datetime,
                    "end": datetime
                }
            }
        """
        tier_name = await self.tier_service.get_user_tier(user_id)
        tier_config = await self.tier_service.get_user_tier_config(user_id)

        # Podcast count
        podcast_check = await self.can_create_podcast(user_id)

        # Monthly usage
        monthly_used = await self._get_monthly_usage(user_id)
        monthly_remaining = tier_config.monthly_minutes_quota - monthly_used
        percentage_used = (monthly_used / tier_config.monthly_minutes_quota) * 100 if tier_config.monthly_minutes_quota > 0 else 0

        # A la carte balance
        alacarte_minutes = await self._get_alacarte_balance(user_id)

        # Billing period
        if tier_name == "free":
            now = datetime.utcnow()
            period_start = datetime(now.year, now.month, 1)
            period_end = (period_start + timedelta(days=32)).replace(day=1)
        else:
            stmt = (
                select(Subscription)
                .where(
                    Subscription.user_id == user_id,
                    Subscription.status == "active"
                )
            )
            result = await self.db.execute(stmt)
            subscription = result.scalar_one_or_none()
            period_start = subscription.current_period_start if subscription else datetime.utcnow()
            period_end = subscription.current_period_end if subscription else datetime.utcnow()

        return {
            "tier": tier_name,
            "podcasts": {
                "current": podcast_check["current_count"],
                "max": podcast_check["max_allowed"]
            },
            "monthly_minutes": {
                "used": monthly_used,
                "quota": tier_config.monthly_minutes_quota,
                "remaining": monthly_remaining,
                "percentage_used": round(percentage_used, 1)
            },
            "alacarte_minutes": alacarte_minutes,
            "billing_period": {
                "start": period_start,
                "end": period_end
            }
        }
```

---

### 3.3 DowngradeService

**Location**: `backend/app/services/downgrade_service.py`

**Responsibilities**:
1. Execute side effects when user downgrades from Pro to Free
2. Mark excess podcasts as read-only (oldest first)
3. Auto-unpublish excess public podcasts
4. Send notification to user about downgrade consequences

#### 3.3.1 Class Definition

```python
from datetime import datetime
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func
from backend.app.models.podcast import Podcast
from backend.app.models.tier_configuration import TierConfiguration
from backend.app.services.tier_service import TierService
from backend.app.services.notification_service import NotificationService

class DowngradeService:
    """Service for handling tier downgrade side effects."""

    def __init__(
        self,
        db: AsyncSession,
        tier_service: TierService,
        notification_service: NotificationService
    ):
        self.db = db
        self.tier_service = tier_service
        self.notification_service = notification_service

    async def execute_downgrade(self, user_id: int, from_tier: str, to_tier: str) -> Dict[str, Any]:
        """
        Execute downgrade side effects when user moves from higher to lower tier.

        Side Effects:
        1. Mark excess podcasts as read-only (oldest first)
        2. Auto-unpublish excess public podcasts
        3. Send notification to user

        Args:
            user_id: User ID
            from_tier: Previous tier (e.g., 'pro')
            to_tier: New tier (e.g., 'free')

        Returns:
            {
                "marked_readonly": int,  # Number of podcasts marked read-only
                "unpublished": int,      # Number of podcasts unpublished
                "affected_podcasts": List[int]  # Podcast IDs
            }
        """
        # Get new tier configuration
        tier_config = await self.tier_service.get_tier_config(to_tier)

        if not tier_config:
            raise ValueError(f"Tier configuration not found for tier: {to_tier}")

        # If new tier has unlimited podcasts, no action needed
        if tier_config.max_podcasts is None:
            return {
                "marked_readonly": 0,
                "unpublished": 0,
                "affected_podcasts": []
            }

        # Get user's podcasts ordered by creation date (oldest first)
        stmt = (
            select(Podcast)
            .where(Podcast.user_id == user_id)
            .order_by(Podcast.created_at.asc())
        )
        result = await self.db.execute(stmt)
        all_podcasts = list(result.scalars().all())

        total_podcasts = len(all_podcasts)

        # If within limit, no action needed
        if total_podcasts <= tier_config.max_podcasts:
            return {
                "marked_readonly": 0,
                "unpublished": 0,
                "affected_podcasts": []
            }

        # Calculate excess
        excess_count = total_podcasts - tier_config.max_podcasts
        excess_podcasts = all_podcasts[:excess_count]  # Oldest N podcasts

        # Mark as read-only and unpublish if public
        affected_ids = []
        unpublished_count = 0

        for podcast in excess_podcasts:
            podcast.read_only = True

            if podcast.is_public:
                podcast.is_public = False
                unpublished_count += 1

            affected_ids.append(podcast.id)

        await self.db.commit()

        # Send notification
        await self.notification_service.send_downgrade_notification(
            user_id=user_id,
            from_tier=from_tier,
            to_tier=to_tier,
            affected_podcast_count=excess_count,
            unpublished_count=unpublished_count
        )

        return {
            "marked_readonly": excess_count,
            "unpublished": unpublished_count,
            "affected_podcasts": affected_ids
        }

    async def get_affected_podcasts_preview(
        self,
        user_id: int,
        target_tier: str
    ) -> List[Dict[str, Any]]:
        """
        Preview which podcasts would be affected by downgrade.

        Used for downgrade confirmation dialog in frontend.

        Args:
            user_id: User ID
            target_tier: Tier user would downgrade to

        Returns:
            List of podcast summaries that would be affected:
            [
                {
                    "id": int,
                    "name": str,
                    "created_at": datetime,
                    "is_public": bool,
                    "will_be_readonly": True,
                    "will_be_unpublished": bool
                },
                ...
            ]
        """
        tier_config = await self.tier_service.get_tier_config(target_tier)

        if not tier_config or tier_config.max_podcasts is None:
            return []

        stmt = (
            select(Podcast)
            .where(Podcast.user_id == user_id)
            .order_by(Podcast.created_at.asc())
        )
        result = await self.db.execute(stmt)
        all_podcasts = list(result.scalars().all())

        total_podcasts = len(all_podcasts)

        if total_podcasts <= tier_config.max_podcasts:
            return []

        excess_count = total_podcasts - tier_config.max_podcasts
        excess_podcasts = all_podcasts[:excess_count]

        preview = []
        for podcast in excess_podcasts:
            preview.append({
                "id": podcast.id,
                "name": podcast.name,
                "created_at": podcast.created_at,
                "is_public": podcast.is_public,
                "will_be_readonly": True,
                "will_be_unpublished": podcast.is_public
            })

        return preview
```

---

## 4. API Endpoints

### 4.1 Public Tier Endpoints

**Location**: `backend/app/api/v1/tiers.py`

#### 4.1.1 GET /api/v1/tiers

Get all available tier configurations for pricing page.

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.database import get_db
from backend.app.services.tier_service import TierService
from backend.app.schemas.tier import TierComparisonResponse

router = APIRouter(prefix="/api/v1/tiers", tags=["tiers"])

@router.get("/", response_model=TierComparisonResponse)
async def get_tiers(
    db: AsyncSession = Depends(get_db)
):
    """
    Get all active tier configurations for pricing page.

    Returns tier comparison data with features and quotas.

    Response:
    {
        "tiers": [
            {
                "tier_name": "free",
                "display_name": "Free Tier",
                "description": "...",
                "monthly_minutes_quota": 30,
                "max_podcasts": 3,
                "max_episode_duration_minutes": 15,
                "retention_days": 60,
                "features": {
                    "can_publish_publicly": false,
                    "has_analytics": false,
                    "has_youtube_integration": false,
                    "has_rss_feeds": false
                }
            },
            ...
        ]
    }
    """
    tier_service = TierService(db)
    comparison = await tier_service.get_tier_comparison()
    return comparison
```

#### 4.1.2 GET /api/v1/users/me/tier

Get current user's tier and quota summary.

```python
from backend.app.core.auth import get_current_user
from backend.app.models.user import User
from backend.app.services.quota_service import QuotaService
from backend.app.schemas.tier import UserTierResponse

@router.get("/me/tier", response_model=UserTierResponse)
async def get_my_tier(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user's tier configuration and quota usage.

    Returns:
    {
        "tier": "pro",
        "tier_display_name": "Pro Tier",
        "podcasts": {
            "current": 5,
            "max": null  # unlimited
        },
        "monthly_minutes": {
            "used": 120,
            "quota": 240,
            "remaining": 120,
            "percentage_used": 50.0
        },
        "alacarte_minutes": 0,
        "billing_period": {
            "start": "2025-11-01T00:00:00Z",
            "end": "2025-12-01T00:00:00Z"
        },
        "features": {
            "can_publish_publicly": true,
            "has_analytics": true,
            "has_youtube_integration": true,
            "has_rss_feeds": true
        }
    }
    """
    tier_service = TierService(db)
    quota_service = QuotaService(db, tier_service)

    # Get quota summary
    quota_summary = await quota_service.get_quota_summary(current_user.id)

    # Get tier config for features
    tier_config = await tier_service.get_user_tier_config(current_user.id)

    return {
        "tier": quota_summary["tier"],
        "tier_display_name": tier_config.display_name,
        "podcasts": quota_summary["podcasts"],
        "monthly_minutes": quota_summary["monthly_minutes"],
        "alacarte_minutes": quota_summary["alacarte_minutes"],
        "billing_period": quota_summary["billing_period"],
        "features": {
            "can_publish_publicly": tier_config.can_publish_publicly,
            "has_analytics": tier_config.has_analytics,
            "has_youtube_integration": tier_config.has_youtube_integration,
            "has_rss_feeds": tier_config.has_rss_feeds,
        }
    }
```

#### 4.1.3 GET /api/v1/users/me/downgrade-preview

Preview downgrade consequences.

```python
from backend.app.schemas.tier import DowngradePreviewResponse

@router.get("/me/downgrade-preview", response_model=DowngradePreviewResponse)
async def preview_downgrade(
    target_tier: str,  # Query parameter: ?target_tier=free
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Preview which podcasts would be affected by downgrade.

    Query Parameters:
        target_tier: Tier to downgrade to (e.g., 'free')

    Returns:
    {
        "current_tier": "pro",
        "target_tier": "free",
        "affected_podcasts": [
            {
                "id": 1,
                "name": "My Podcast",
                "created_at": "2025-01-01T00:00:00Z",
                "is_public": true,
                "will_be_readonly": true,
                "will_be_unpublished": true
            },
            ...
        ],
        "total_affected": 2
    }
    """
    tier_service = TierService(db)
    downgrade_service = DowngradeService(db, tier_service, notification_service)

    current_tier = await tier_service.get_user_tier(current_user.id)
    affected = await downgrade_service.get_affected_podcasts_preview(
        user_id=current_user.id,
        target_tier=target_tier
    )

    return {
        "current_tier": current_tier,
        "target_tier": target_tier,
        "affected_podcasts": affected,
        "total_affected": len(affected)
    }
```

---

### 4.2 Admin Tier Endpoints

**Location**: `backend/app/api/v1/admin/tiers.py`

#### 4.2.1 POST /api/v1/admin/users/{user_id}/grant-pro

Grant free Pro access to a user (admin only).

```python
from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime, timedelta
from backend.app.core.auth import require_admin
from backend.app.models.subscription import Subscription
from backend.app.schemas.admin import GrantProRequest, GrantProResponse

router = APIRouter(prefix="/api/v1/admin/users", tags=["admin"])

@router.post("/{user_id}/grant-pro", response_model=GrantProResponse)
async def grant_free_pro_access(
    user_id: int,
    request: GrantProRequest,  # { "duration_months": 1, "reason": "Beta tester" }
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Grant free Pro access to a user (admin only).

    Creates a subscription with:
    - status: 'active'
    - tier: 'pro'
    - stripe_subscription_id: NULL (no Stripe subscription)
    - current_period_end: now + duration_months
    - metadata: { "granted_by_admin": true, "reason": "..." }

    Request Body:
    {
        "duration_months": 1,  # 1-12 months
        "reason": "Beta tester reward"
    }
    """
    # Validate duration
    if not 1 <= request.duration_months <= 12:
        raise HTTPException(status_code=400, detail="Duration must be 1-12 months")

    # Check if user exists
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Check if user already has active subscription
    existing = await db.execute(
        select(Subscription).where(
            Subscription.user_id == user_id,
            Subscription.status == "active"
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="User already has active subscription")

    # Create subscription
    now = datetime.utcnow()
    period_end = now + timedelta(days=30 * request.duration_months)

    subscription = Subscription(
        user_id=user_id,
        tier="pro",
        status="active",
        stripe_subscription_id=None,  # No Stripe subscription
        current_period_start=now,
        current_period_end=period_end,
        metadata={
            "granted_by_admin": True,
            "granted_by_user_id": current_user.id,
            "reason": request.reason,
            "granted_at": now.isoformat()
        }
    )

    db.add(subscription)
    await db.commit()
    await db.refresh(subscription)

    return {
        "subscription_id": subscription.id,
        "user_id": user_id,
        "tier": "pro",
        "granted_until": period_end,
        "reason": request.reason
    }
```

#### 4.2.2 POST /api/v1/admin/users/{user_id}/extend-subscription

Extend user's subscription (admin only).

```python
from backend.app.schemas.admin import ExtendSubscriptionRequest

@router.post("/{user_id}/extend-subscription")
async def extend_subscription(
    user_id: int,
    request: ExtendSubscriptionRequest,  # { "extend_months": 1 }
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Extend user's existing subscription by N months (admin only).

    Updates current_period_end to current_period_end + extend_months.
    Works for both Stripe and admin-granted subscriptions.
    """
    # Get active subscription
    stmt = select(Subscription).where(
        Subscription.user_id == user_id,
        Subscription.status == "active"
    )
    result = await db.execute(stmt)
    subscription = result.scalar_one_or_none()

    if not subscription:
        raise HTTPException(status_code=404, detail="No active subscription found")

    # Extend period
    extension_days = 30 * request.extend_months
    subscription.current_period_end += timedelta(days=extension_days)

    # Add metadata
    if not subscription.metadata:
        subscription.metadata = {}

    subscription.metadata["extended_by_admin"] = True
    subscription.metadata["extended_at"] = datetime.utcnow().isoformat()
    subscription.metadata["extended_by_user_id"] = current_user.id
    subscription.metadata["extension_months"] = request.extend_months

    await db.commit()

    return {
        "subscription_id": subscription.id,
        "new_period_end": subscription.current_period_end,
        "extended_months": request.extend_months
    }
```

---

## 5. Feature Gate System

### 5.1 Feature Gate Decorators

**Location**: `backend/app/core/feature_gates.py`

**Purpose**: Protect API endpoints with tier/feature requirements using decorators.

```python
from functools import wraps
from typing import Callable
from fastapi import HTTPException, Depends, Request
from backend.app.core.auth import get_current_user
from backend.app.models.user import User
from backend.app.services.tier_service import TierService
from backend.app.core.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession

def require_tier(minimum_tier: str):
    """
    Decorator to require minimum tier for endpoint access.

    Tier hierarchy: free < pro < creator

    Usage:
        @router.post("/podcasts/{id}/publish")
        @require_tier("pro")
        async def publish_podcast(...):
            ...

    Returns 403 if user's tier is below minimum.
    """
    tier_hierarchy = {"free": 0, "pro": 1, "creator": 2}

    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(
            *args,
            current_user: User = Depends(get_current_user),
            db: AsyncSession = Depends(get_db),
            **kwargs
        ):
            tier_service = TierService(db)
            user_tier = await tier_service.get_user_tier(current_user.id)

            user_tier_level = tier_hierarchy.get(user_tier, 0)
            required_tier_level = tier_hierarchy.get(minimum_tier, 0)

            if user_tier_level < required_tier_level:
                raise HTTPException(
                    status_code=403,
                    detail={
                        "error": "TIER_UPGRADE_REQUIRED",
                        "message": f"This feature requires {minimum_tier.capitalize()} tier or higher.",
                        "current_tier": user_tier,
                        "required_tier": minimum_tier
                    }
                )

            return await func(*args, current_user=current_user, db=db, **kwargs)

        return wrapper

    return decorator


def require_feature(feature_name: str):
    """
    Decorator to require specific feature access for endpoint.

    Usage:
        @router.get("/podcasts/{id}/analytics")
        @require_feature("has_analytics")
        async def get_analytics(...):
            ...

    Returns 403 if user doesn't have feature access.
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(
            *args,
            current_user: User = Depends(get_current_user),
            db: AsyncSession = Depends(get_db),
            **kwargs
        ):
            tier_service = TierService(db)
            has_access = await tier_service.check_feature_access(
                user_id=current_user.id,
                feature=feature_name
            )

            if not has_access:
                user_tier = await tier_service.get_user_tier(current_user.id)
                raise HTTPException(
                    status_code=403,
                    detail={
                        "error": "FEATURE_NOT_AVAILABLE",
                        "message": f"This feature is not available on your current tier ({user_tier}).",
                        "feature": feature_name,
                        "current_tier": user_tier,
                        "upgrade_required": True
                    }
                )

            return await func(*args, current_user=current_user, db=db, **kwargs)

        return wrapper

    return decorator


def check_quota(quota_type: str):
    """
    Decorator to check quota before allowing operation.

    Usage:
        @router.post("/podcasts")
        @check_quota("podcast_creation")
        async def create_podcast(...):
            ...

    Returns 403 if quota exceeded.
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(
            *args,
            current_user: User = Depends(get_current_user),
            db: AsyncSession = Depends(get_db),
            **kwargs
        ):
            tier_service = TierService(db)
            quota_service = QuotaService(db, tier_service)

            if quota_type == "podcast_creation":
                quota_check = await quota_service.can_create_podcast(current_user.id)

                if not quota_check["allowed"]:
                    raise HTTPException(
                        status_code=403,
                        detail={
                            "error": "QUOTA_EXCEEDED",
                            "message": quota_check["reason"],
                            "quota_type": "podcasts",
                            "current": quota_check["current_count"],
                            "max": quota_check["max_allowed"]
                        }
                    )

            # Add other quota types as needed

            return await func(*args, current_user=current_user, db=db, **kwargs)

        return wrapper

    return decorator
```

### 5.2 Usage Examples

#### Example 1: Protect Public Publishing

```python
# backend/app/api/v1/podcasts.py

@router.patch("/{podcast_id}/publish")
@require_feature("can_publish_publicly")
async def publish_podcast(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Publish podcast publicly (Pro-only feature)."""
    # Implementation...
```

#### Example 2: Protect Analytics Endpoint

```python
@router.get("/{podcast_id}/analytics")
@require_feature("has_analytics")
async def get_podcast_analytics(
    podcast_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get podcast analytics (Pro-only feature)."""
    # Implementation...
```

#### Example 3: Enforce Podcast Quota

```python
@router.post("/")
@check_quota("podcast_creation")
async def create_podcast(
    podcast_data: PodcastCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create new podcast (enforces max_podcasts quota)."""
    # Implementation...
```

---

## 6. Webhook Integration

### 6.1 Extend Stripe Webhook Handler (F047)

**Location**: `backend/app/api/v1/stripe_webhooks.py`

Add tier downgrade handling to existing webhook endpoint.

```python
# Add to existing webhook handler from F047

from backend.app.services.downgrade_service import DowngradeService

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
    - customer.subscription.deleted  # ADD DOWNGRADE LOGIC HERE
    - invoice.payment_succeeded
    - invoice.payment_failed
    """
    # ... existing webhook verification code from F047 ...

    event_type = event["type"]
    event_data = event["data"]["object"]

    # ... existing event handlers ...

    elif event_type == "customer.subscription.deleted":
        # User cancelled subscription or trial ended
        subscription_id = event_data["id"]

        # Get subscription from DB
        stmt = select(Subscription).where(
            Subscription.stripe_subscription_id == subscription_id
        )
        result = await db.execute(stmt)
        subscription = result.scalar_one_or_none()

        if subscription:
            # Store previous tier before updating
            previous_tier = subscription.tier

            # Update subscription status
            subscription.status = "canceled"
            subscription.canceled_at = datetime.fromtimestamp(event_data["canceled_at"])

            await db.commit()

            # Execute downgrade side effects
            tier_service = TierService(db)
            notification_service = NotificationService(db)
            downgrade_service = DowngradeService(db, tier_service, notification_service)

            downgrade_result = await downgrade_service.execute_downgrade(
                user_id=subscription.user_id,
                from_tier=previous_tier,
                to_tier="free"  # Downgrade to free tier
            )

            logger.info(
                f"Downgrade executed for user {subscription.user_id}: "
                f"{downgrade_result['marked_readonly']} podcasts marked read-only, "
                f"{downgrade_result['unpublished']} podcasts unpublished"
            )

    # ... rest of webhook handler ...
```

---

## 7. Business Logic

### 7.1 Episode Generation Flow with Quota Enforcement

**Location**: Modify `backend/app/api/v1/episodes.py`

Add quota check before episode generation.

```python
from backend.app.services.quota_service import QuotaService

@router.post("/podcasts/{podcast_id}/episodes")
async def create_episode(
    podcast_id: int,
    episode_data: EpisodeCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create new episode (with quota enforcement).

    Checks:
    1. User has quota for requested duration
    2. Enforces max_episode_duration unless user has a la carte minutes
    3. Consumes a la carte first, then monthly quota
    """
    # Get podcast
    podcast = await db.get(Podcast, podcast_id)
    if not podcast or podcast.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Podcast not found")

    # Check quota
    tier_service = TierService(db)
    quota_service = QuotaService(db, tier_service)

    quota_check = await quota_service.can_generate_episode(
        user_id=current_user.id,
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
        **episode_data.dict()
    )

    db.add(episode)
    await db.commit()
    await db.refresh(episode)

    return episode
```

### 7.2 Podcast Read-Only Enforcement

**Location**: Modify `backend/app/api/v1/podcasts.py`

Prevent modifications to read-only podcasts.

```python
@router.patch("/{podcast_id}")
async def update_podcast(
    podcast_id: int,
    podcast_data: PodcastUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update podcast (respects read-only flag)."""
    podcast = await db.get(Podcast, podcast_id)

    if not podcast or podcast.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Podcast not found")

    # Check read-only
    if podcast.read_only:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "PODCAST_READONLY",
                "message": "This podcast is read-only. Upgrade to Pro to unlock editing.",
                "podcast_id": podcast_id,
                "upgrade_required": True
            }
        )

    # Update podcast
    for key, value in podcast_data.dict(exclude_unset=True).items():
        setattr(podcast, key, value)

    await db.commit()
    await db.refresh(podcast)

    return podcast
```

---

## 8. Error Handling

### 8.1 Custom Exceptions

**Location**: `backend/app/core/exceptions.py`

```python
class TierException(Exception):
    """Base exception for tier-related errors."""
    pass

class QuotaExceededException(TierException):
    """Raised when user exceeds quota limits."""

    def __init__(self, message: str, quota_type: str, current: int, max: int):
        self.message = message
        self.quota_type = quota_type
        self.current = current
        self.max = max
        super().__init__(self.message)

class FeatureNotAvailableException(TierException):
    """Raised when user tries to access feature not available on their tier."""

    def __init__(self, feature: str, current_tier: str, required_tier: str):
        self.feature = feature
        self.current_tier = current_tier
        self.required_tier = required_tier
        self.message = f"Feature '{feature}' requires {required_tier} tier (current: {current_tier})"
        super().__init__(self.message)

class PodcastReadOnlyException(TierException):
    """Raised when user tries to modify read-only podcast."""

    def __init__(self, podcast_id: int):
        self.podcast_id = podcast_id
        self.message = f"Podcast {podcast_id} is read-only. Upgrade to unlock editing."
        super().__init__(self.message)
```

### 8.2 Error Response Format

All tier-related errors return consistent JSON format:

```json
{
  "error": "QUOTA_EXCEEDED" | "FEATURE_NOT_AVAILABLE" | "TIER_UPGRADE_REQUIRED" | "PODCAST_READONLY",
  "message": "Human-readable error message",
  "current_tier": "free",
  "required_tier": "pro",  // If applicable
  "upgrade_required": true,  // If applicable
  "quota_details": {  // If quota error
    "quota_type": "podcasts",
    "current": 3,
    "max": 3
  }
}
```

---

## 9. Testing Strategy

### 9.1 Unit Tests

**Location**: `backend/tests/unit/services/test_tier_service.py`

```python
import pytest
from datetime import datetime, timedelta
from backend.app.services.tier_service import TierService
from backend.app.models.subscription import Subscription
from backend.app.models.tier_configuration import TierConfiguration

@pytest.mark.asyncio
async def test_get_user_tier_active_subscription(db_session, test_user):
    """Test tier determination with active Pro subscription."""
    # Create active Pro subscription
    subscription = Subscription(
        user_id=test_user.id,
        tier="pro",
        status="active",
        current_period_start=datetime.utcnow(),
        current_period_end=datetime.utcnow() + timedelta(days=30)
    )
    db_session.add(subscription)
    await db_session.commit()

    # Get tier
    tier_service = TierService(db_session)
    tier = await tier_service.get_user_tier(test_user.id)

    assert tier == "pro"

@pytest.mark.asyncio
async def test_get_user_tier_expired_subscription(db_session, test_user):
    """Test tier determination with expired subscription."""
    # Create expired subscription
    subscription = Subscription(
        user_id=test_user.id,
        tier="pro",
        status="active",
        current_period_start=datetime.utcnow() - timedelta(days=60),
        current_period_end=datetime.utcnow() - timedelta(days=30)  # Expired
    )
    db_session.add(subscription)
    await db_session.commit()

    # Get tier
    tier_service = TierService(db_session)
    tier = await tier_service.get_user_tier(test_user.id)

    assert tier == "free"  # Default to free for expired

@pytest.mark.asyncio
async def test_check_feature_access_pro_user(db_session, test_user, pro_tier_config):
    """Test feature access check for Pro user."""
    # Create active Pro subscription
    subscription = Subscription(
        user_id=test_user.id,
        tier="pro",
        status="active",
        current_period_start=datetime.utcnow(),
        current_period_end=datetime.utcnow() + timedelta(days=30)
    )
    db_session.add(subscription)
    await db_session.commit()

    # Check feature access
    tier_service = TierService(db_session)
    has_access = await tier_service.check_feature_access(
        user_id=test_user.id,
        feature="can_publish_publicly"
    )

    assert has_access == True

@pytest.mark.asyncio
async def test_check_feature_access_free_user(db_session, test_user, free_tier_config):
    """Test feature access check for Free user."""
    # No subscription = free tier

    # Check feature access
    tier_service = TierService(db_session)
    has_access = await tier_service.check_feature_access(
        user_id=test_user.id,
        feature="can_publish_publicly"
    )

    assert has_access == False
```

**Location**: `backend/tests/unit/services/test_quota_service.py`

```python
@pytest.mark.asyncio
async def test_can_create_podcast_within_limit(db_session, test_user, free_tier_config):
    """Test podcast creation allowed when within limit."""
    # Create 2 podcasts (Free tier limit is 3)
    podcast1 = Podcast(user_id=test_user.id, name="Podcast 1")
    podcast2 = Podcast(user_id=test_user.id, name="Podcast 2")
    db_session.add_all([podcast1, podcast2])
    await db_session.commit()

    # Check quota
    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_create_podcast(test_user.id)

    assert result["allowed"] == True
    assert result["current_count"] == 2
    assert result["max_allowed"] == 3

@pytest.mark.asyncio
async def test_can_create_podcast_at_limit(db_session, test_user, free_tier_config):
    """Test podcast creation blocked when at limit."""
    # Create 3 podcasts (Free tier limit)
    podcasts = [Podcast(user_id=test_user.id, name=f"Podcast {i}") for i in range(3)]
    db_session.add_all(podcasts)
    await db_session.commit()

    # Check quota
    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_create_podcast(test_user.id)

    assert result["allowed"] == False
    assert "maximum of 3 podcasts" in result["reason"]
    assert result["current_count"] == 3

@pytest.mark.asyncio
async def test_can_generate_episode_with_alacarte(db_session, test_user, free_tier_config, mocker):
    """Test episode generation with a la carte minutes overrides duration limit."""
    # Mock a la carte balance (60 minutes)
    mocker.patch.object(
        QuotaService,
        '_get_alacarte_balance',
        return_value=60
    )

    # Mock monthly usage (0 minutes used)
    mocker.patch.object(
        QuotaService,
        '_get_monthly_usage',
        return_value=0
    )

    # Request 30-minute episode (exceeds Free tier 15-min limit, but allowed with a la carte)
    tier_service = TierService(db_session)
    quota_service = QuotaService(db_session, tier_service)

    result = await quota_service.can_generate_episode(
        user_id=test_user.id,
        requested_duration_minutes=30
    )

    assert result["allowed"] == True
    assert result["will_use_alacarte"] == True
```

**Location**: `backend/tests/unit/services/test_downgrade_service.py`

```python
@pytest.mark.asyncio
async def test_execute_downgrade_marks_excess_readonly(db_session, test_user, free_tier_config):
    """Test downgrade marks oldest podcasts as read-only."""
    # Create 5 podcasts (Free tier limit is 3)
    podcasts = []
    for i in range(5):
        podcast = Podcast(
            user_id=test_user.id,
            name=f"Podcast {i}",
            created_at=datetime.utcnow() - timedelta(days=5-i)  # Oldest first
        )
        podcasts.append(podcast)

    db_session.add_all(podcasts)
    await db_session.commit()

    # Execute downgrade
    tier_service = TierService(db_session)
    notification_service = NotificationService(db_session)
    downgrade_service = DowngradeService(db_session, tier_service, notification_service)

    result = await downgrade_service.execute_downgrade(
        user_id=test_user.id,
        from_tier="pro",
        to_tier="free"
    )

    assert result["marked_readonly"] == 2  # 5 - 3 = 2 excess
    assert len(result["affected_podcasts"]) == 2

    # Verify oldest 2 are read-only
    await db_session.refresh(podcasts[0])
    await db_session.refresh(podcasts[1])
    await db_session.refresh(podcasts[2])

    assert podcasts[0].read_only == True  # Oldest
    assert podcasts[1].read_only == True
    assert podcasts[2].read_only == False  # Within limit
```

### 9.2 Integration Tests

**Location**: `backend/tests/integration/api/test_tiers_api.py`

```python
@pytest.mark.asyncio
async def test_get_tiers_endpoint(async_client):
    """Test GET /api/v1/tiers returns tier comparison."""
    response = await async_client.get("/api/v1/tiers")

    assert response.status_code == 200
    data = response.json()

    assert "tiers" in data
    assert len(data["tiers"]) >= 2  # At least Free and Pro

    # Verify Free tier
    free_tier = next(t for t in data["tiers"] if t["tier_name"] == "free")
    assert free_tier["monthly_minutes_quota"] == 30
    assert free_tier["max_podcasts"] == 3
    assert free_tier["features"]["can_publish_publicly"] == False

@pytest.mark.asyncio
async def test_get_my_tier_free_user(async_client, test_user_token):
    """Test GET /api/v1/users/me/tier for Free user."""
    headers = {"Authorization": f"Bearer {test_user_token}"}
    response = await async_client.get("/api/v1/users/me/tier", headers=headers)

    assert response.status_code == 200
    data = response.json()

    assert data["tier"] == "free"
    assert data["podcasts"]["max"] == 3
    assert data["monthly_minutes"]["quota"] == 30
    assert data["features"]["can_publish_publicly"] == False

@pytest.mark.asyncio
async def test_feature_gate_blocks_free_user(async_client, test_user_token, test_podcast):
    """Test feature gate blocks Free user from publishing publicly."""
    headers = {"Authorization": f"Bearer {test_user_token}"}
    response = await async_client.patch(
        f"/api/v1/podcasts/{test_podcast.id}/publish",
        headers=headers
    )

    assert response.status_code == 403
    data = response.json()

    assert data["error"] == "FEATURE_NOT_AVAILABLE"
    assert "can_publish_publicly" in data["detail"]

@pytest.mark.asyncio
async def test_quota_enforcement_podcast_creation(async_client, test_user_token, db_session, test_user):
    """Test quota enforcement blocks podcast creation at limit."""
    # Create 3 podcasts (Free tier limit)
    podcasts = [Podcast(user_id=test_user.id, name=f"Podcast {i}") for i in range(3)]
    db_session.add_all(podcasts)
    await db_session.commit()

    # Try to create 4th podcast
    headers = {"Authorization": f"Bearer {test_user_token}"}
    response = await async_client.post(
        "/api/v1/podcasts",
        headers=headers,
        json={"name": "Podcast 4", "description": "Test"}
    )

    assert response.status_code == 403
    data = response.json()

    assert data["error"] == "QUOTA_EXCEEDED"
    assert data["quota_details"]["current"] == 3
    assert data["quota_details"]["max"] == 3
```

### 9.3 Mock Stripe Responses

**Location**: `backend/tests/mocks/stripe_mocks.py`

```python
import stripe
from unittest.mock import MagicMock

def mock_stripe_subscription_deleted_event(subscription_id: str, user_email: str):
    """Mock Stripe subscription.deleted webhook event."""
    return {
        "id": "evt_test_webhook",
        "type": "customer.subscription.deleted",
        "data": {
            "object": {
                "id": subscription_id,
                "customer": "cus_test",
                "status": "canceled",
                "canceled_at": 1700000000,
                "current_period_end": 1700000000,
                "items": {
                    "data": [
                        {
                            "price": {
                                "id": "price_pro_monthly",
                                "unit_amount": 1000,
                                "currency": "usd"
                            }
                        }
                    ]
                },
                "metadata": {
                    "user_email": user_email,
                    "tier": "pro"
                }
            }
        }
    }

def mock_stripe_checkout_session(user_email: str, price_id: str):
    """Mock Stripe checkout.session.completed event."""
    return {
        "id": "evt_test_checkout",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "id": "cs_test_123",
                "customer": "cus_test",
                "customer_email": user_email,
                "subscription": "sub_test_123",
                "metadata": {
                    "user_email": user_email,
                    "tier": "pro"
                }
            }
        }
    }
```

### 9.4 Test Coverage Requirements

- **TierService**: 90%+ coverage
- **QuotaService**: 90%+ coverage
- **DowngradeService**: 90%+ coverage
- **Feature Gate Decorators**: 100% coverage (critical security)
- **API Endpoints**: 85%+ coverage
- **Overall Backend**: 80%+ coverage (enforced by CI)

---

## 10. Implementation Checklist

### Phase 1: Core Services (Week 1)

- [ ] Create `TierService` with tier determination logic
- [ ] Create `QuotaService` with consumption tracking
- [ ] Create `DowngradeService` with side effect execution
- [ ] Write unit tests for all services (90%+ coverage)
- [ ] Add request-level caching for tier determination

### Phase 2: Feature Gates (Week 1-2)

- [ ] Create feature gate decorators (`@require_tier`, `@require_feature`, `@check_quota`)
- [ ] Apply decorators to existing endpoints:
  - [ ] Public publishing endpoints
  - [ ] Analytics endpoints
  - [ ] YouTube integration endpoints
  - [ ] RSS feed endpoints
  - [ ] Podcast creation endpoint
  - [ ] Episode generation endpoint
- [ ] Write integration tests for feature gates (100% coverage)

### Phase 3: API Endpoints (Week 2)

- [ ] Create public tier endpoints:
  - [ ] `GET /api/v1/tiers` (tier comparison)
  - [ ] `GET /api/v1/users/me/tier` (current user tier)
  - [ ] `GET /api/v1/users/me/downgrade-preview` (downgrade preview)
- [ ] Create admin tier endpoints:
  - [ ] `POST /api/v1/admin/users/{user_id}/grant-pro` (grant free Pro)
  - [ ] `POST /api/v1/admin/users/{user_id}/extend-subscription` (extend subscription)
- [ ] Write API integration tests (85%+ coverage)

### Phase 4: Webhook Integration (Week 2-3)

- [ ] Extend F047 webhook handler with downgrade logic
- [ ] Handle `customer.subscription.deleted` event
- [ ] Execute downgrade side effects on cancellation
- [ ] Write webhook integration tests with mocked Stripe events
- [ ] Test downgrade flow end-to-end

### Phase 5: Business Logic Updates (Week 3)

- [ ] Modify episode generation to enforce quotas
- [ ] Modify podcast CRUD to respect read-only flag
- [ ] Add a la carte minute consumption logic (integration with F047)
- [ ] Write business logic integration tests

### Phase 6: Testing & QA (Week 3-4)

- [ ] Achieve 80%+ overall backend test coverage
- [ ] Manual QA with mock Stripe responses
- [ ] Test all upgrade/downgrade scenarios
- [ ] Test feature gate enforcement
- [ ] Test quota enforcement
- [ ] Load testing for tier determination performance (<50ms)

---

## Appendix

### A. Pydantic Schemas

**Location**: `backend/app/schemas/tier.py`

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class TierFeatures(BaseModel):
    """Tier feature flags."""
    can_publish_publicly: bool
    has_analytics: bool
    has_youtube_integration: bool
    has_rss_feeds: bool

class TierDetails(BaseModel):
    """Tier configuration details."""
    tier_name: str
    display_name: str
    description: Optional[str] = None
    monthly_minutes_quota: int
    max_podcasts: Optional[int] = None
    max_episode_duration_minutes: int
    retention_days: int
    features: TierFeatures

class TierComparisonResponse(BaseModel):
    """Response for tier comparison endpoint."""
    tiers: List[TierDetails]

class PodcastQuota(BaseModel):
    """Podcast quota information."""
    current: int
    max: Optional[int] = None

class MonthlyMinutesQuota(BaseModel):
    """Monthly minutes quota information."""
    used: int
    quota: int
    remaining: int
    percentage_used: float

class BillingPeriod(BaseModel):
    """Billing period information."""
    start: datetime
    end: datetime

class UserTierResponse(BaseModel):
    """Response for user tier endpoint."""
    tier: str
    tier_display_name: str
    podcasts: PodcastQuota
    monthly_minutes: MonthlyMinutesQuota
    alacarte_minutes: int
    billing_period: BillingPeriod
    features: TierFeatures

class AffectedPodcast(BaseModel):
    """Podcast affected by downgrade."""
    id: int
    name: str
    created_at: datetime
    is_public: bool
    will_be_readonly: bool
    will_be_unpublished: bool

class DowngradePreviewResponse(BaseModel):
    """Response for downgrade preview endpoint."""
    current_tier: str
    target_tier: str
    affected_podcasts: List[AffectedPodcast]
    total_affected: int
```

**Location**: `backend/app/schemas/admin.py`

```python
class GrantProRequest(BaseModel):
    """Request to grant free Pro access."""
    duration_months: int = Field(..., ge=1, le=12, description="Duration in months (1-12)")
    reason: str = Field(..., min_length=1, max_length=500, description="Reason for granting access")

class GrantProResponse(BaseModel):
    """Response after granting Pro access."""
    subscription_id: int
    user_id: int
    tier: str
    granted_until: datetime
    reason: str

class ExtendSubscriptionRequest(BaseModel):
    """Request to extend subscription."""
    extend_months: int = Field(..., ge=1, le=12, description="Months to extend (1-12)")
```

---

**End of DD-F048-Backend.md**

**Next Document**: DD-F048-Frontend.md
**Total Lines**: ~1,450
**Status**: Ready for Implementation Agent
