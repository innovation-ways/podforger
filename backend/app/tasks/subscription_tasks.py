"""
Subscription-related scheduled tasks.

F082: Monthly quota grants for annual subscribers.

Tasks:
- grant_monthly_quota: Grants monthly minutes to annual subscribers
  on their subscription anniversary date.
"""

from datetime import UTC, datetime, timedelta

import sqlalchemy as sa
import structlog
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker
from app.models.billing import Subscription, SubscriptionPlan, UsageRecord
from app.tasks.registry import register_task

logger = structlog.get_logger(__name__)


@register_task("grant_monthly_quota")
async def grant_monthly_quota_task(payload: dict) -> None:
    """
    Grant monthly minutes to annual subscribers.

    Runs daily at 00:10 UTC. Finds all annual subscriptions where
    today is the monthly anniversary of their subscription start.

    Example: User subscribed on Jan 15th receives quota on:
    Feb 15, Mar 15, Apr 15, ... Dec 15, Jan 15 (renewal)

    Args:
        payload: Task payload (unused, empty dict expected)

    Returns:
        None
    """
    logger.info("grant_monthly_quota_started")

    async with async_session_maker() as session:
        result = await _process_monthly_grants(session)
        await session.commit()

    logger.info(
        "grant_monthly_quota_completed",
        processed=result["processed"],
        granted=result["granted"],
        skipped=result["skipped"],
    )


async def _process_monthly_grants(session: AsyncSession) -> dict[str, int]:
    """
    Process monthly quota grants for annual subscribers.

    Identifies annual subscribers whose monthly anniversary is today
    and grants them their monthly quota.

    Args:
        session: Database session

    Returns:
        Dict with processed, granted, and skipped counts
    """
    today = datetime.now(UTC).date()

    # Find annual subscriptions where today matches the start day
    # Use EXTRACT(DAY FROM ...) for anniversary matching
    query = (
        select(Subscription, SubscriptionPlan)
        .join(SubscriptionPlan, Subscription.plan_id == SubscriptionPlan.plan_id)
        .where(
            and_(
                SubscriptionPlan.billing_interval == "year",
                Subscription.status == "active",
                # Match day of month (handles month-end edge cases)
                sa.func.extract("day", Subscription.current_period_start) == today.day,
            )
        )
    )

    result = await session.execute(query)
    subscriptions = result.all()

    granted_count = 0
    skipped_count = 0

    for sub, plan in subscriptions:
        # Calculate which month of the annual subscription this is
        months_elapsed = _calculate_months_elapsed(
            sub.current_period_start, today
        )

        # Skip if already granted this month (idempotency)
        if await _already_granted_this_month(session, sub.user_id, today):
            logger.info(
                "quota_already_granted",
                user_id=sub.user_id,
                month=today.month
            )
            skipped_count += 1
            continue

        # Create usage record for monthly quota
        usage_record = UsageRecord(
            user_id=sub.user_id,
            record_type="monthly_quota",
            minutes=plan.monthly_minutes,
            description=f"Monthly quota (annual plan, month {months_elapsed}/12)",
            created_at=datetime.now(UTC),
        )
        session.add(usage_record)
        granted_count += 1

        logger.info(
            "monthly_quota_granted",
            user_id=sub.user_id,
            minutes=plan.monthly_minutes,
            month_number=months_elapsed,
        )

    logger.info(
        "monthly_quota_grant_batch_complete",
        processed=len(subscriptions),
        granted=granted_count,
        skipped=skipped_count,
        date=str(today),
    )

    return {
        "processed": len(subscriptions),
        "granted": granted_count,
        "skipped": skipped_count,
    }


def _calculate_months_elapsed(start_date: datetime, today) -> int:
    """
    Calculate how many months have elapsed since subscription start.

    Returns a 1-indexed month number (1-12), where 1 is the first month
    after subscription start.

    Args:
        start_date: Subscription start datetime
        today: Today's date

    Returns:
        Month number (1-12)
    """
    start = start_date.date() if hasattr(start_date, "date") else start_date
    months = (today.year - start.year) * 12 + (today.month - start.month)
    # 1-indexed and capped at 12
    return min(months + 1, 12)


async def _already_granted_this_month(
    session: AsyncSession,
    user_id: int,
    today
) -> bool:
    """
    Check if monthly quota was already granted this month (idempotency).

    Prevents duplicate grants if the task runs multiple times on the same day.

    Args:
        session: Database session
        user_id: User ID to check
        today: Today's date

    Returns:
        True if quota already granted this month, False otherwise
    """
    month_start = today.replace(day=1)
    next_month = month_start + timedelta(days=32)
    month_end = next_month.replace(day=1)

    query = select(UsageRecord).where(
        and_(
            UsageRecord.user_id == user_id,
            UsageRecord.record_type == "monthly_quota",
            sa.func.date(UsageRecord.created_at) >= month_start,
            sa.func.date(UsageRecord.created_at) < month_end,
        )
    )
    result = await session.execute(query)
    return result.first() is not None
