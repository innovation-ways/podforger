"""
UsageService: Usage tracking and quota balance calculation (F049, F081).

Handles:
- Monthly quota usage calculation from consumption_records
- A la carte balance calculation (excluding expired minutes, deducting consumption)
- Consumption tracking with source allocation (monthly first, then a-la-carte FIFO)
- Monthly quota grants (webhook integration)
- Manual minute grants (admin tool)

F081 Fix: Credits consumed in priority order:
1. Monthly subscription credits FIRST
2. A-la-carte purchased minutes LAST (FIFO - oldest purchases first)
"""

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import Subscription, UsageRecord
from app.models.consumption_record import ConsumptionRecord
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

    # =========================================================================
    # F081: Helper Methods for Consumption Priority
    # =========================================================================

    async def _get_billing_period(self, user_id: int) -> tuple[datetime, datetime]:
        """
        Get user's current billing period (start, end).

        Args:
            user_id: User ID

        Returns:
            Tuple of (period_start, period_end) datetimes
        """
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

            if not subscription:
                now = datetime.utcnow()
                period_start = datetime(now.year, now.month, 1)
                period_end = (period_start + timedelta(days=32)).replace(day=1)
            else:
                period_start = subscription.current_period_start
                period_end = subscription.current_period_end

        return period_start, period_end

    async def _get_monthly_remaining(self, user_id: int) -> int:
        """
        Get user's remaining monthly minutes for current billing period.

        Args:
            user_id: User ID

        Returns:
            Remaining monthly minutes (0 if exhausted)
        """
        tier_config = await self.tier_service.get_user_tier_config(user_id)
        monthly_quota = tier_config.monthly_minutes_quota
        monthly_used = await self.get_monthly_usage(user_id)
        return max(0, monthly_quota - monthly_used)

    async def _get_available_purchases_fifo(self, user_id: int) -> list[UsageRecord]:
        """
        Get user's a-la-carte purchases ordered by creation date (oldest first).

        Only returns non-expired purchases.

        Args:
            user_id: User ID

        Returns:
            List of UsageRecord purchases ordered by created_at ASC
        """
        stmt = (
            select(UsageRecord)
            .where(
                UsageRecord.user_id == user_id,
                UsageRecord.record_type.in_(["purchase", "manual_grant"]),
                UsageRecord.minutes > 0,
                or_(
                    UsageRecord.expires_at.is_(None),
                    UsageRecord.expires_at > datetime.utcnow()
                )
            )
            .order_by(UsageRecord.created_at.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def _get_purchase_remaining(self, purchase_usage_record_id: int) -> int:
        """
        Get remaining minutes for a specific purchase.

        Calculation: purchase.minutes - SUM(consumption_records for this purchase)

        Args:
            purchase_usage_record_id: Usage record ID of the purchase

        Returns:
            Remaining minutes in the purchase
        """
        # Get original purchase amount
        stmt = select(UsageRecord.minutes).where(
            UsageRecord.usage_record_id == purchase_usage_record_id
        )
        result = await self.db.execute(stmt)
        purchase_amount = result.scalar_one_or_none()

        if purchase_amount is None:
            return 0

        # Get total consumed from this purchase
        consumed_stmt = select(
            func.coalesce(func.sum(ConsumptionRecord.minutes), 0)
        ).where(
            ConsumptionRecord.source_usage_record_id == purchase_usage_record_id
        )
        consumed_result = await self.db.execute(consumed_stmt)
        consumed = consumed_result.scalar_one()

        return max(0, purchase_amount - consumed)

    async def _consume_from_alacarte_fifo(
        self,
        user_id: int,
        usage_record_id: int,
        minutes_needed: int
    ) -> list[ConsumptionRecord]:
        """
        Consume minutes from oldest a-la-carte purchases (FIFO).

        Creates one or more ConsumptionRecord entries, each linked to a specific
        purchase being consumed.

        Args:
            user_id: User ID
            usage_record_id: Parent consumption UsageRecord ID
            minutes_needed: Total minutes to consume from a-la-carte

        Returns:
            List of created ConsumptionRecord objects
        """
        records_created = []
        remaining_to_consume = minutes_needed

        # Get purchases ordered by created_at ASC (oldest first)
        purchases = await self._get_available_purchases_fifo(user_id)

        for purchase in purchases:
            if remaining_to_consume <= 0:
                break

            available = await self._get_purchase_remaining(purchase.usage_record_id)
            if available <= 0:
                continue

            consume_amount = min(available, remaining_to_consume)

            record = ConsumptionRecord(
                usage_record_id=usage_record_id,
                source_type="alacarte",
                source_usage_record_id=purchase.usage_record_id,
                minutes=consume_amount
            )
            self.db.add(record)
            records_created.append(record)

            remaining_to_consume -= consume_amount

        return records_created

    # =========================================================================
    # Core Methods (Fixed for F081)
    # =========================================================================

    async def get_monthly_usage(self, user_id: int) -> int:
        """
        Calculate user's monthly audio generation usage from consumption_records.

        Args:
            user_id: User ID

        Returns:
            Total minutes consumed from monthly quota this billing period

        Note:
            Uses consumption_records.source_type='monthly' for accurate tracking.
            Falls back to usage_records for legacy consumption (pre-F081).
        """
        period_start, period_end = await self._get_billing_period(user_id)

        # Sum from consumption_records (F081+)
        stmt = select(
            func.coalesce(func.sum(ConsumptionRecord.minutes), 0)
        ).join(
            UsageRecord, ConsumptionRecord.usage_record_id == UsageRecord.usage_record_id
        ).where(
            UsageRecord.user_id == user_id,
            ConsumptionRecord.source_type == "monthly",
            UsageRecord.created_at >= period_start,
            UsageRecord.created_at < period_end
        )
        result = await self.db.execute(stmt)
        from_consumption_records = result.scalar_one()

        # Also count legacy consumption (usage_records without consumption_records)
        # This handles pre-F081 consumption
        legacy_stmt = select(
            func.coalesce(func.sum(func.abs(UsageRecord.minutes)), 0)
        ).where(
            UsageRecord.user_id == user_id,
            UsageRecord.record_type == "consumption",
            UsageRecord.created_at >= period_start,
            UsageRecord.created_at < period_end,
            ~UsageRecord.usage_record_id.in_(
                select(ConsumptionRecord.usage_record_id).distinct()
            )
        )
        legacy_result = await self.db.execute(legacy_stmt)
        from_legacy = legacy_result.scalar_one()

        return int(from_consumption_records + from_legacy)

    async def get_alacarte_balance(self, user_id: int) -> int:
        """
        Get user's current a-la-carte minute balance.

        Args:
            user_id: User ID

        Returns:
            Net a-la-carte minutes available (sum of remaining per-package)

        Note:
            F091 Fix: Uses per-package calculation to correctly handle historical
            over-consumption. Each package's remaining balance is calculated
            individually, and packages with 0 or negative balance are excluded.

            This fixes the bug where aggregate calculation (total_purchased - total_consumed)
            would return 0 when historical over-consumption existed on depleted packages.
        """
        breakdown = await self.get_alacarte_breakdown(user_id)
        return breakdown["total_remaining"]

    async def get_alacarte_breakdown(self, user_id: int) -> dict[str, Any]:
        """
        Get detailed breakdown of a la carte packages with remaining minutes.

        Uses per-package calculation which correctly handles historical
        over-consumption by excluding depleted packages.

        Args:
            user_id: User ID

        Returns:
            {
                "total_purchased": 35,  # Sum of valid packages with remaining minutes
                "total_remaining": 35,  # Sum of remaining across all packages
                "packages": [
                    {
                        "usage_record_id": 32,
                        "original_minutes": 30,
                        "remaining_minutes": 30,
                        "expires_at": datetime or None,
                        "days_until_expiry": 365 or None,
                        "description": "Package purchase: 30 Minutes",
                        "purchased_at": datetime
                    }
                ]
            }

        Note:
            Unlike get_alacarte_balance() which uses aggregate calculation,
            this method calculates remaining per-package and only includes
            packages with positive remaining balance.
        """
        # Get all non-expired purchases (oldest first)
        purchases = await self._get_available_purchases_fifo(user_id)

        packages = []
        total_purchased = 0
        total_remaining = 0
        from datetime import timezone
        now = datetime.now(timezone.utc)

        for purchase in purchases:
            remaining = await self._get_purchase_remaining(purchase.usage_record_id)

            # Skip fully consumed or over-consumed packages
            if remaining <= 0:
                continue

            days_until = None
            if purchase.expires_at:
                # Ensure expires_at is timezone-aware for comparison
                expires_at = purchase.expires_at
                if expires_at.tzinfo is None:
                    expires_at = expires_at.replace(tzinfo=timezone.utc)
                delta = expires_at - now
                days_until = max(0, delta.days)

            packages.append({
                "usage_record_id": purchase.usage_record_id,
                "original_minutes": purchase.minutes,
                "remaining_minutes": remaining,
                "expires_at": purchase.expires_at,
                "days_until_expiry": days_until,
                "description": purchase.description,
                "purchased_at": purchase.created_at
            })

            total_purchased += purchase.minutes
            total_remaining += remaining

        return {
            "total_purchased": total_purchased,
            "total_remaining": total_remaining,
            "packages": packages
        }

    async def get_quota_balance(self, user_id: int) -> dict[str, Any]:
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
        period_start, period_end = await self._get_billing_period(user_id)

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
        description: str | None = None,
        episode_number: int | None = None
    ) -> UsageRecord:
        """
        Record episode generation consumption with proper source tracking.

        Allocation Priority (F081):
        1. Monthly quota first (up to remaining balance)
        2. A-la-carte purchases (FIFO - oldest first)

        Args:
            user_id: User ID
            episode_id: Episode ID
            minutes: Actual audio duration in minutes
            description: Optional description
            episode_number: Optional episode number (not used for idempotency)

        Returns:
            Created or existing UsageRecord

        Raises:
            ValueError: If insufficient credits available
        """
        # Check idempotency
        stmt = select(UsageRecord).where(
            UsageRecord.episode_id == episode_id,
            UsageRecord.record_type == "consumption"
        )
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            return existing

        total_minutes = int(minutes)

        # Calculate allocation
        monthly_remaining = await self._get_monthly_remaining(user_id)
        alacarte_balance = await self.get_alacarte_balance(user_id)

        from_monthly = min(monthly_remaining, total_minutes)
        from_alacarte = total_minutes - from_monthly

        # Validate sufficient credits
        if from_alacarte > alacarte_balance:
            raise ValueError(
                f"Insufficient credits. Need {total_minutes} minutes, "
                f"have {monthly_remaining} monthly + {alacarte_balance} a-la-carte"
            )

        # Create parent consumption record
        usage_record = UsageRecord(
            user_id=user_id,
            episode_id=episode_id,
            record_type="consumption",
            minutes=-total_minutes,
            expires_at=None,
            description=description or f"Episode generation ({minutes:.1f} minutes)"
        )
        self.db.add(usage_record)
        await self.db.flush()  # Get usage_record_id

        # Create consumption_records for source tracking
        if from_monthly > 0:
            monthly_record = ConsumptionRecord(
                usage_record_id=usage_record.usage_record_id,
                source_type="monthly",
                source_usage_record_id=None,
                minutes=from_monthly
            )
            self.db.add(monthly_record)

        if from_alacarte > 0:
            await self._consume_from_alacarte_fifo(
                user_id=user_id,
                usage_record_id=usage_record.usage_record_id,
                minutes_needed=from_alacarte
            )

        await self.db.commit()
        await self.db.refresh(usage_record)

        return usage_record

    async def grant_monthly_quota(
        self,
        user_id: int,
        tier_name: str,
        description: str | None = None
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
        expires_at: datetime | None = None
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

    async def get_expiring_minutes(self, user_id: int, days: int = 30) -> dict[str, Any]:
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

        # Format response with remaining minutes (accounting for consumption)
        expiring_soon = []
        total_expiring = 0

        for record in expiring_records:
            # Get remaining minutes for this purchase (F081)
            remaining = await self._get_purchase_remaining(record.usage_record_id)
            if remaining <= 0:
                continue

            days_until = (record.expires_at - now).days
            expiring_soon.append({
                "usage_record_id": record.usage_record_id,
                "minutes": remaining,
                "original_minutes": record.minutes,
                "expires_at": record.expires_at,
                "days_until_expiry": max(0, days_until),  # Don't show negative
                "description": record.description or ""
            })
            total_expiring += remaining

        return {
            "expiring_soon": expiring_soon,
            "total_expiring_minutes": total_expiring
        }
