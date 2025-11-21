"""
UsageService: Usage tracking and quota balance calculation (F049).

Handles:
- Monthly quota usage calculation from usage_records
- A la carte balance calculation (excluding expired minutes)
- Consumption tracking (idempotent)
- Monthly quota grants (webhook integration)
- Manual minute grants (admin tool)
"""

from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_

from app.models.billing import UsageRecord, Subscription
from app.services.tier_service import TierService


class UsageService:
    """Service for usage tracking and quota balance calculation."""

    def __init__(self, db: AsyncSession, tier_service: TierService):
        """
        Initialize UsageService.

        Args:
            db: Async database session
            tier_service: TierService instance for tier determination
        """
        self.db = db
        self.tier_service = tier_service

    async def get_monthly_usage(self, user_id: int) -> int:
        """
        Calculate user's monthly audio generation usage from usage_records.

        Args:
            user_id: User ID

        Returns:
            Total minutes consumed this billing period

        Performance:
            - Query time: ~10ms (indexed on user_id, record_type)
            - Result NOT cached (real-time accuracy required)

        Business Logic:
            - Free users: Calculate for current calendar month
            - Pro users: Calculate for current billing period (from subscription)
            - Sums absolute value of all 'consumption' records in period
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
        stmt = select(func.coalesce(func.sum(func.abs(UsageRecord.minutes)), 0)).where(
            UsageRecord.user_id == user_id,
            UsageRecord.record_type == "consumption",
            UsageRecord.created_at >= period_start,
            UsageRecord.created_at < period_end
        )
        result = await self.db.execute(stmt)
        total_minutes = result.scalar_one()

        return int(total_minutes)

    async def get_alacarte_balance(self, user_id: int) -> int:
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
        stmt = select(func.coalesce(func.sum(UsageRecord.minutes), 0)).where(
            UsageRecord.user_id == user_id,
            UsageRecord.record_type.in_(["purchase", "manual_grant"]),
            or_(
                UsageRecord.expires_at.is_(None),
                UsageRecord.expires_at > datetime.utcnow()
            ),
            UsageRecord.minutes > 0
        )
        result = await self.db.execute(stmt)
        alacarte_balance = result.scalar_one()

        return int(alacarte_balance)

    async def get_quota_balance(self, user_id: int) -> Dict[str, Any]:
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
                "billing_period_start": datetime,
                "billing_period_end": datetime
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
        user_id: int,
        episode_id: int,
        minutes: float,
        description: Optional[str] = None,
        episode_number: Optional[int] = None
    ) -> UsageRecord:
        """
        Record episode generation consumption.

        Args:
            user_id: User ID
            episode_id: Episode ID
            minutes: Actual audio duration in minutes
            description: Optional description
            episode_number: Optional episode number (not used for idempotency)

        Returns:
            Created or existing UsageRecord

        Idempotency:
            - Checks if episode_id already has consumption record
            - If exists, returns existing record (no double-charging)
            - Note: Idempotency is based on episode_id only, not episode_number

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

        # Create consumption record (negative minutes)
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
        user_id: int,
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

        if not tier_config:
            raise ValueError(f"Tier configuration not found for tier: {tier_name}")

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
        user_id: int,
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

    async def get_expiring_minutes(self, user_id: int, days: int = 30) -> Dict[str, Any]:
        """
        Get user's a la carte minutes expiring within specified days.

        Args:
            user_id: User ID
            days: Number of days to look ahead (default 30)

        Returns:
            {
                "expiring_soon": [
                    {
                        "usage_record_id": 123,
                        "minutes": 60,
                        "expires_at": datetime,
                        "days_until_expiry": 5,
                        "description": "Purchased 60 minutes"
                    }
                ],
                "total_expiring_minutes": 60
            }

        Performance:
            - Query time: ~10ms (indexed on user_id, expires_at)
        """
        # Calculate cutoff date (now + days)
        now = datetime.utcnow()
        cutoff_date = now + timedelta(days=days)

        # Get expiring records
        stmt = (
            select(UsageRecord)
            .where(
                UsageRecord.user_id == user_id,
                UsageRecord.record_type.in_(["purchase", "manual_grant"]),
                UsageRecord.expires_at.isnot(None),
                UsageRecord.expires_at > now,  # Not yet expired
                UsageRecord.expires_at <= cutoff_date,  # Expires within days
                UsageRecord.minutes > 0  # Only positive balances
            )
            .order_by(UsageRecord.expires_at.asc())
        )
        result = await self.db.execute(stmt)
        expiring_records = result.scalars().all()

        # Format response
        expiring_soon = []
        total_expiring = 0

        for record in expiring_records:
            days_until = (record.expires_at - now).days
            expiring_soon.append({
                "usage_record_id": record.usage_record_id,
                "minutes": record.minutes,
                "expires_at": record.expires_at,
                "days_until_expiry": max(0, days_until),  # Don't show negative
                "description": record.description or ""
            })
            total_expiring += record.minutes

        return {
            "expiring_soon": expiring_soon,
            "total_expiring_minutes": total_expiring
        }
