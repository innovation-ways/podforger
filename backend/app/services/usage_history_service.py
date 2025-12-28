"""
UsageHistoryService: Usage history retrieval with running balance calculation (F094).

Provides:
- Paginated usage history with historical running balance
- Type and date filtering
- This month summary (episodes generated, minutes used)
- Expiring soon detection (packages expiring within 30 days)
"""

from datetime import UTC, datetime, timedelta
from typing import cast

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import Subscription, UsageRecord
from app.models.consumption_record import ConsumptionRecord
from app.models.episode import Episode
from app.schemas.usage import (
    ExpiringSoonSummary,
    ThisMonthSummary,
    UsageEventMetadata,
    UsageHistoryEvent,
    UsageHistoryResponse,
    UsagePagination,
    UsageSummary,
)
from app.services.tier_service import TierService


class UsageHistoryService:
    """Service for retrieving usage history with running balance."""

    # Maximum allowed limit for pagination
    MAX_LIMIT = 100

    # Default number of days to look ahead for expiring packages
    EXPIRING_DAYS = 30

    def __init__(self, db: AsyncSession, tier_service: TierService):
        """
        Initialize UsageHistoryService.

        Args:
            db: Async database session
            tier_service: TierService instance for tier determination
        """
        self.db = db
        self.tier_service = tier_service

    async def get_usage_history(
        self,
        user_id: int,
        types: list[str] | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        cursor: str | None = None,
        limit: int = 50,
    ) -> UsageHistoryResponse:
        """
        Get paginated usage history with running balance.

        Args:
            user_id: Current user ID
            types: Filter by event types (optional)
            from_date: Start date filter (optional)
            to_date: End date filter (optional)
            cursor: Pagination cursor (usage_record_id)
            limit: Items per page (max 100)

        Returns:
            UsageHistoryResponse with events, summary, and pagination
        """
        # Cap limit at maximum
        limit = min(limit, self.MAX_LIMIT)

        # Get events with running balance
        events_with_balance = await self._get_events_with_balance(
            user_id=user_id,
            types=types,
            from_date=from_date,
            to_date=to_date,
            cursor=cursor,
            limit=limit,
        )

        # Check if there are more events
        last_id = int(events_with_balance[-1][0].usage_record_id) if events_with_balance else None
        has_more = await self._check_has_more(
            user_id=user_id,
            types=types,
            from_date=from_date,
            to_date=to_date,
            last_event_id=last_id,
        )

        # Build event list
        events: list[UsageHistoryEvent] = []
        for record, balance_after in events_with_balance:
            description, metadata = await self._build_event_description(record)
            events.append(
                UsageHistoryEvent(
                    id=record.usage_record_id,
                    type=record.record_type,
                    minutes=record.minutes,
                    balance_after=balance_after,
                    description=description,
                    created_at=record.created_at,
                    metadata=metadata,
                )
            )

        # Get summary
        summary = await self.get_summary(user_id)

        # Build pagination
        next_cursor = None
        if has_more and events:
            next_cursor = str(events[-1].id)

        pagination = UsagePagination(has_more=has_more, next_cursor=next_cursor)

        return UsageHistoryResponse(
            events=events,
            summary=summary,
            pagination=pagination,
        )

    async def get_summary(self, user_id: int) -> UsageSummary:
        """
        Get usage summary (this month stats + expiring soon).

        Args:
            user_id: User ID

        Returns:
            UsageSummary with this_month and expiring_soon
        """
        # Get this month stats
        this_month = await self._get_this_month_stats(user_id)

        # Get expiring soon
        expiring_soon = await self._get_expiring_soon(user_id)

        return UsageSummary(this_month=this_month, expiring_soon=expiring_soon)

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
            now = datetime.now(UTC)
            period_start = datetime(now.year, now.month, 1, tzinfo=UTC)
            period_end = (period_start + timedelta(days=32)).replace(day=1)
        else:
            stmt = select(Subscription).where(
                Subscription.user_id == user_id, Subscription.status == "active"
            )
            result = await self.db.execute(stmt)
            subscription = result.scalar_one_or_none()

            if not subscription:
                now = datetime.now(UTC)
                period_start = datetime(now.year, now.month, 1, tzinfo=UTC)
                period_end = (period_start + timedelta(days=32)).replace(day=1)
            else:
                period_start = subscription.current_period_start
                period_end = subscription.current_period_end

        return period_start, period_end

    async def _get_this_month_stats(self, user_id: int) -> ThisMonthSummary:
        """
        Calculate this month's episodes generated and minutes used.

        Args:
            user_id: User ID

        Returns:
            ThisMonthSummary with episodes_generated and minutes_used
        """
        period_start, period_end = await self._get_billing_period(user_id)

        # Count consumption events and sum minutes in current period
        stmt = select(
            func.count().filter(UsageRecord.record_type == "consumption"),
            func.coalesce(
                func.abs(
                    func.sum(UsageRecord.minutes).filter(UsageRecord.record_type == "consumption")
                ),
                0,
            ),
        ).where(
            UsageRecord.user_id == user_id,
            UsageRecord.created_at >= period_start,
            UsageRecord.created_at < period_end,
        )

        result = await self.db.execute(stmt)
        episodes_generated, minutes_used = result.one()

        return ThisMonthSummary(
            episodes_generated=episodes_generated or 0,
            minutes_used=int(minutes_used or 0),
        )

    async def _get_expiring_soon(self, user_id: int) -> ExpiringSoonSummary | None:
        """
        Get soonest expiring package within 30 days.

        Args:
            user_id: User ID

        Returns:
            ExpiringSoonSummary if package expiring, None otherwise
        """
        now = datetime.now(UTC)
        cutoff_date = now + timedelta(days=self.EXPIRING_DAYS)

        # Subquery for consumed amounts
        consumed_subq = (
            select(
                ConsumptionRecord.source_usage_record_id,
                func.coalesce(func.sum(ConsumptionRecord.minutes), 0).label("consumed"),
            )
            .group_by(ConsumptionRecord.source_usage_record_id)
            .subquery()
        )

        # Get the next expiring package with remaining balance
        stmt = (
            select(
                UsageRecord.usage_record_id,
                UsageRecord.description,
                UsageRecord.expires_at,
                UsageRecord.minutes,
                func.coalesce(consumed_subq.c.consumed, 0).label("consumed"),
            )
            .outerjoin(
                consumed_subq,
                UsageRecord.usage_record_id == consumed_subq.c.source_usage_record_id,
            )
            .where(
                UsageRecord.user_id == user_id,
                UsageRecord.record_type.in_(["purchase", "manual_grant"]),
                UsageRecord.expires_at.isnot(None),
                UsageRecord.expires_at > now,
                UsageRecord.expires_at <= cutoff_date,
            )
            .order_by(UsageRecord.expires_at.asc())
        )

        result = await self.db.execute(stmt)
        rows = result.all()

        for row in rows:
            remaining = row.minutes - int(row.consumed)
            if remaining > 0:
                days_until = (row.expires_at - now).days
                return ExpiringSoonSummary(
                    minutes=remaining,
                    package_name=row.description or "Minute package",
                    days_until_expiry=max(0, days_until),
                    expires_at=row.expires_at,
                )

        return None

    async def _get_events_with_balance(
        self,
        user_id: int,
        types: list[str] | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        cursor: str | None = None,
        limit: int = 50,
    ) -> list[tuple[UsageRecord, int]]:
        """
        Get events with running balance calculated via window function.

        Args:
            user_id: User ID
            types: Filter by event types
            from_date: Start date filter
            to_date: End date filter
            cursor: Pagination cursor
            limit: Items per page

        Returns:
            List of (UsageRecord, balance_after) tuples
        """
        # First, calculate running balance for ALL events using window function
        # This is a subquery that calculates cumulative sum up to each event
        balance_subq = (
            select(
                UsageRecord.usage_record_id,
                func.sum(UsageRecord.minutes)
                .over(
                    partition_by=UsageRecord.user_id,
                    order_by=[UsageRecord.created_at, UsageRecord.usage_record_id],
                )
                .label("balance_after"),
            )
            .where(UsageRecord.user_id == user_id)
            .subquery()
        )

        # Build main query with filters
        conditions = [UsageRecord.user_id == user_id]

        if types:
            conditions.append(UsageRecord.record_type.in_(types))

        if from_date:
            conditions.append(UsageRecord.created_at >= from_date)

        if to_date:
            conditions.append(UsageRecord.created_at <= to_date)

        if cursor:
            try:
                cursor_id = int(cursor)
                conditions.append(UsageRecord.usage_record_id < cursor_id)
            except ValueError:
                # Invalid cursor, ignore it
                pass

        # Main query joining with balance subquery
        stmt = (
            select(UsageRecord, balance_subq.c.balance_after)
            .join(
                balance_subq,
                UsageRecord.usage_record_id == balance_subq.c.usage_record_id,
            )
            .where(and_(*conditions))
            .order_by(
                UsageRecord.created_at.desc(),
                UsageRecord.usage_record_id.desc(),
            )
            .limit(limit)
        )

        result = await self.db.execute(stmt)
        rows = result.all()

        return [(row[0], int(row[1])) for row in rows]

    async def _check_has_more(
        self,
        user_id: int,
        types: list[str] | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        last_event_id: int | None = None,
    ) -> bool:
        """
        Check if there are more events after the last returned event.

        Args:
            user_id: User ID
            types: Filter by event types
            from_date: Start date filter
            to_date: End date filter
            last_event_id: ID of the last event in current page

        Returns:
            True if more events exist, False otherwise
        """
        if last_event_id is None:
            return False

        conditions = [
            UsageRecord.user_id == user_id,
            UsageRecord.usage_record_id < last_event_id,
        ]

        if types:
            conditions.append(UsageRecord.record_type.in_(types))

        if from_date:
            conditions.append(UsageRecord.created_at >= from_date)

        if to_date:
            conditions.append(UsageRecord.created_at <= to_date)

        stmt = select(func.count()).select_from(UsageRecord).where(and_(*conditions))

        result = await self.db.execute(stmt)
        count = result.scalar_one()

        return cast(bool, count > 0)

    async def _build_event_description(
        self, record: UsageRecord
    ) -> tuple[str, UsageEventMetadata | None]:
        """
        Build human-readable description and metadata for an event.

        Args:
            record: UsageRecord instance

        Returns:
            Tuple of (description, metadata)
        """
        metadata: UsageEventMetadata | None = None

        if record.record_type == "monthly_quota":
            # Extract tier from description or use default
            description = (
                str(record.description) if record.description else "Monthly quota allocation"
            )
            if "tier" in description.lower():
                # Parse tier from description like "Pro tier monthly allocation"
                parts = description.split()
                tier = parts[0] if parts else None
                if tier:
                    metadata = UsageEventMetadata(tier=tier.lower())
            return description, metadata

        elif record.record_type == "consumption":
            if record.episode_id:
                # Look up episode title
                stmt = select(Episode).where(Episode.episode_id == record.episode_id)
                result = await self.db.execute(stmt)
                episode = result.scalar_one_or_none()

                if episode:
                    description = f"Episode: {episode.title}"
                    metadata = UsageEventMetadata(
                        episode_id=record.episode_id,
                        episode_title=str(episode.title),
                    )
                else:
                    description = (
                        str(record.description) if record.description else "Episode generation"
                    )
                    metadata = UsageEventMetadata(episode_id=record.episode_id)
            else:
                description = (
                    str(record.description) if record.description else "Episode generation"
                )
            return description, metadata

        elif record.record_type == "purchase":
            description = str(record.description) if record.description else "Minute package"
            metadata = UsageEventMetadata(
                package_name=description,
                invoice_id=record.invoice_id,
            )
            return description, metadata

        elif record.record_type == "expired":
            description = (
                str(record.description) if record.description else "Unused minutes expired"
            )
            return description, None

        elif record.record_type == "manual_grant":
            description = str(record.description) if record.description else "Admin credit"
            return description, None

        else:
            # Fallback for unknown types
            return str(record.description) if record.description else "Usage event", None
