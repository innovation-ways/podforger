# F082 Backend Implementation Prompt

## Context

You are implementing the Annual Subscriptions feature (F082) for PodForger. This feature allows users to subscribe with annual billing at a discounted rate.

**Design Document**: `docs/design/DD-F082-Annual-Subscriptions.md`

Read this document COMPLETELY before starting.

## Feature Summary

**Goal**: Enable annual subscription option that:
1. Offers 17% discount ($100/year vs $120/year)
2. Grants monthly quota (240 min) on each anniversary
3. Links monthly/annual variants via `plan_group_id`
4. Handles plan switching with proper proration

---

## Implementation Tasks

### Task 1: Create Alembic Migration

**File**: `backend/alembic/versions/2025_12_XX_XXXX_f082_annual_subscriptions.py`

First, find the latest migration revision:
```bash
ls -la backend/alembic/versions/ | tail -5
```

Create migration:

```python
"""F082: Add annual subscription support

Adds plan_group_id column to subscription_plans for linking monthly/annual variants.

Revision ID: f082_annual_subscriptions
Revises: [FIND_LATEST_REVISION]
Create Date: 2025-12-XX
"""
from alembic import op
import sqlalchemy as sa

revision = 'f082_annual_subscriptions'
down_revision = '[REPLACE_WITH_LATEST]'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add plan_group_id column
    op.add_column(
        "subscription_plans",
        sa.Column("plan_group_id", sa.Integer(), nullable=True)
    )

    # Add partial index for efficient grouping queries
    op.create_index(
        "idx_subscription_plans_group",
        "subscription_plans",
        ["plan_group_id"],
        postgresql_where=sa.text("plan_group_id IS NOT NULL")
    )

    # Update existing pro plan to be pro_monthly and set plan_group_id
    op.execute("""
        UPDATE subscription_plans
        SET name = 'pro_monthly',
            plan_group_id = 1
        WHERE name = 'pro'
    """)

    # Insert annual pro plan
    op.execute("""
        INSERT INTO subscription_plans (
            name, display_name, description, price_cents, currency,
            billing_interval, monthly_minutes, plan_group_id, is_active
        ) VALUES (
            'pro_annual',
            'Pro (Annual)',
            'Pro tier with annual billing - save 17%!',
            10000,
            'USD',
            'year',
            240,
            1,
            true
        )
        ON CONFLICT (name) DO NOTHING
    """)


def downgrade() -> None:
    # Remove annual plan
    op.execute("DELETE FROM subscription_plans WHERE name = 'pro_annual'")

    # Revert pro_monthly back to pro
    op.execute("""
        UPDATE subscription_plans
        SET name = 'pro',
            plan_group_id = NULL
        WHERE name = 'pro_monthly'
    """)

    # Drop index and column
    op.drop_index("idx_subscription_plans_group", table_name="subscription_plans")
    op.drop_column("subscription_plans", "plan_group_id")
```

**Verify migration**:
```bash
cd backend && alembic upgrade head
cd backend && alembic downgrade -1 && alembic upgrade head  # Test rollback
```

---

### Task 2: Update SubscriptionPlan Model

**File**: `backend/app/models/billing.py`

Add to `SubscriptionPlan` class:

```python
class SubscriptionPlan(Base):
    # ... existing fields ...

    # F082: Plan grouping for monthly/annual variants
    plan_group_id = Column(Integer, nullable=True, index=True)

    # Update __table_args__ to include:
    __table_args__ = (
        # ... existing constraints ...
        Index("idx_subscription_plans_group", "plan_group_id",
              postgresql_where=sa.text("plan_group_id IS NOT NULL")),
    )
```

---

### Task 3: Create Subscription Task File

**File**: `backend/app/tasks/subscription_tasks.py` (NEW)

```python
"""
Subscription-related scheduled tasks.

F082: Monthly quota grants for annual subscribers.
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
    """
    async with async_session_maker() as session:
        await _process_monthly_grants(session)
        await session.commit()


async def _process_monthly_grants(session: AsyncSession) -> None:
    """
    Process monthly quota grants for annual subscribers.

    Identifies annual subscribers whose monthly anniversary is today
    and grants them their monthly quota.
    """
    today = datetime.now(UTC).date()

    # Find annual subscriptions where today matches the start day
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
        "monthly_quota_grant_complete",
        processed=len(subscriptions),
        granted=granted_count,
        skipped=skipped_count,
        date=str(today),
    )


def _calculate_months_elapsed(start_date: datetime, today) -> int:
    """Calculate how many months have elapsed since subscription start."""
    start = start_date.date() if hasattr(start_date, 'date') else start_date
    months = (today.year - start.year) * 12 + (today.month - start.month)
    return min(months + 1, 12)  # 1-indexed, max 12


async def _already_granted_this_month(
    session: AsyncSession,
    user_id: int,
    today
) -> bool:
    """Check if monthly quota was already granted this month (idempotency)."""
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
```

---

### Task 4: Register Task in __init__.py

**File**: `backend/app/tasks/__init__.py`

Add import to register the task:

```python
# Add to existing imports
from app.tasks import subscription_tasks  # noqa: F401 - registers task
```

---

### Task 5: Update Pricing Schemas

**File**: `backend/app/schemas/pricing.py`

Add new schema for annual pricing:

```python
class AnnualPricingInfo(BaseModel):
    """Annual pricing variant with savings calculation."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    price_cents: int
    currency: str = "USD"
    billing_interval: str = "year"
    stripe_price_id: str | None = None
    plan_group_id: int
    monthly_cost_cents: int  # price_cents / 12
    savings_percent: int  # e.g., 17
    savings_cents: int  # e.g., 2000 ($20)


class PricingInfo(BaseModel):
    """Updated to include plan_group_id."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    price_cents: int
    currency: str = "USD"
    billing_interval: str = "month"
    stripe_price_id: str | None = None
    plan_group_id: int | None = None  # NEW FIELD


class PricingTier(BaseModel):
    """Updated to include annual pricing variant."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True
    )

    tier_name: str
    display_name: str
    description: str | None = None
    monthly_minutes_quota: int
    max_podcasts: int | None = None
    max_episode_duration_minutes: int
    retention_days: int
    features: TierFeatures
    pricing: PricingInfo | None = None
    annual_pricing: AnnualPricingInfo | None = None  # NEW FIELD
    is_highlighted: bool = False
    cta_text: str
    sort_order: int
```

---

### Task 6: Update Pricing Service

**File**: `backend/app/services/pricing_service.py`

Add method to fetch and group annual pricing:

```python
async def get_pricing_tiers(
    self,
    user_tier: str | None = None
) -> list[PricingTier]:
    """
    Get all pricing tiers with annual variants.

    Groups monthly and annual plans by plan_group_id.
    """
    # Fetch all active tiers
    tiers = await self._get_active_tiers()

    # Fetch all subscription plans grouped by plan_group_id
    plans = await self._get_subscription_plans()

    # Build grouped plan lookup
    plan_groups = self._group_plans_by_group_id(plans)

    result = []
    for tier in tiers:
        pricing_tier = await self._build_pricing_tier(tier, plan_groups)
        result.append(pricing_tier)

    return result


def _group_plans_by_group_id(
    self,
    plans: list[SubscriptionPlan]
) -> dict[int | None, dict[str, SubscriptionPlan]]:
    """Group plans by plan_group_id with interval key."""
    groups: dict[int | None, dict[str, SubscriptionPlan]] = {}

    for plan in plans:
        group_id = plan.plan_group_id
        if group_id not in groups:
            groups[group_id] = {}
        groups[group_id][plan.billing_interval] = plan

    return groups


def _calculate_annual_savings(
    self,
    monthly_price: int,
    annual_price: int
) -> tuple[int, int]:
    """
    Calculate savings for annual vs monthly.

    Returns:
        (savings_percent, savings_cents)
    """
    yearly_if_monthly = monthly_price * 12
    savings_cents = yearly_if_monthly - annual_price
    savings_percent = int((savings_cents / yearly_if_monthly) * 100)
    return savings_percent, savings_cents
```

---

### Task 7: Add Switch Interval Endpoint

**File**: `backend/app/api/v1/subscriptions.py` (NEW or update existing)

```python
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.auth import get_current_user
from app.services.subscription_service import SubscriptionService

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


class SwitchIntervalRequest(BaseModel):
    """Request to switch billing interval."""
    target_interval: str  # "month" or "year"


class SwitchIntervalResponse(BaseModel):
    """Response for interval switch."""
    success: bool
    message: str
    effective_date: str
    prorated_amount_cents: int | None = None
    new_price_cents: int
    new_interval: str


@router.post("/switch-interval", response_model=SwitchIntervalResponse)
async def switch_billing_interval(
    request: SwitchIntervalRequest,
    current_user = Depends(get_current_user),
    subscription_service: SubscriptionService = Depends(),
) -> SwitchIntervalResponse:
    """
    Switch between monthly and annual billing.

    - Monthly → Annual: Immediate with proration
    - Annual → Monthly: Scheduled for period end
    """
    if request.target_interval not in ("month", "year"):
        raise HTTPException(400, "Invalid interval. Must be 'month' or 'year'")

    result = await subscription_service.switch_billing_interval(
        user_id=current_user.user_id,
        target_interval=request.target_interval,
    )

    return SwitchIntervalResponse(**result)
```

---

### Task 8: Add Scheduled Task Seed Data

**File**: `database/seed/005_scheduled_tasks.sql`

Add to existing file:

```sql
-- F082: Monthly Quota Grant for Annual Subscribers - Daily at 00:10 UTC
INSERT INTO scheduled_tasks (
    task_type,
    payload_template,
    cron_expression,
    is_active,
    description,
    next_run,
    run_count,
    created_date,
    updated_date
)
SELECT
    'grant_monthly_quota',
    '{}'::jsonb,
    '10 0 * * *',
    true,
    'Grant monthly minutes to annual subscribers on their anniversary',
    date_trunc('day', CURRENT_TIMESTAMP) + INTERVAL '1 day' + INTERVAL '10 minutes',
    0,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
WHERE NOT EXISTS (
    SELECT 1 FROM scheduled_tasks
    WHERE task_type = 'grant_monthly_quota'
);
```

---

## Unit Tests

### Test File: `backend/tests/unit/tasks/test_subscription_tasks.py`

Write tests for:

| Test Name | Description |
|-----------|-------------|
| `test_grant_monthly_quota_to_annual_subscriber` | Grants quota on anniversary day |
| `test_skip_non_anniversary_day` | No grant if not anniversary |
| `test_skip_monthly_subscribers` | Only annual subs receive grants |
| `test_idempotency_same_day` | Double run doesn't duplicate |
| `test_calculate_months_elapsed` | Correct month number calculation |
| `test_month_end_edge_cases` | Feb 28/29, 30th of month handling |

### Test File: `backend/tests/unit/services/test_pricing_service_f082.py`

Write tests for:

| Test Name | Description |
|-----------|-------------|
| `test_get_pricing_tiers_includes_annual` | Annual pricing returned |
| `test_plan_group_linking` | Monthly/annual linked correctly |
| `test_savings_calculation` | 17% discount calculated correctly |
| `test_monthly_cost_calculation` | $8.33/mo for $100/yr |
| `test_free_tier_no_annual` | Free tier has no annual variant |

### Test File: `backend/tests/unit/api/test_switch_interval.py`

Write tests for:

| Test Name | Description |
|-----------|-------------|
| `test_switch_monthly_to_annual` | Returns prorated amount |
| `test_switch_annual_to_monthly_scheduled` | Returns period end date |
| `test_invalid_interval_rejected` | 400 for invalid input |
| `test_unauthenticated_rejected` | 401 without auth |
| `test_no_subscription_error` | 404 if no subscription |

---

## Integration Tests

### Test File: `backend/tests/integration/tasks/test_subscription_tasks_integration.py`

Write tests for:

| Test Name | Description |
|-----------|-------------|
| `test_full_annual_subscription_flow` | Create annual sub → verify grants |
| `test_grant_creates_usage_record` | DB record created correctly |
| `test_concurrent_grant_safety` | No race conditions |

### Test File: `backend/tests/integration/api/test_pricing_api_f082.py`

Write tests for:

| Test Name | Description |
|-----------|-------------|
| `test_pricing_endpoint_returns_annual` | Full API response correct |
| `test_plan_group_id_in_response` | plan_group_id present |

---

## Documentation Updates

### Update: `docs/db_datamodel.md`

Add to `subscription_plans` table documentation:

```markdown
| plan_group_id | INTEGER | YES | NULL | Groups monthly/annual variants (F082) |
```

Add to Indexes section:
```markdown
- INDEX: `idx_subscription_plans_group` on (plan_group_id) WHERE plan_group_id IS NOT NULL
```

---

## TDD Workflow

**MANDATORY**: Follow Red-Green-Refactor for ALL code changes.

```
1. RED: Write failing test first
2. GREEN: Write minimal code to pass
3. REFACTOR: Clean up while tests pass
```

Example for subscription task:
```python
# 1. RED - Write failing test
def test_grant_monthly_quota_to_annual_subscriber():
    # Create annual subscription for day 15
    # Run task on day 15
    # Assert usage_record created with 240 minutes

# 2. GREEN - Implement grant_monthly_quota_task

# 3. REFACTOR - Extract helpers, improve logging
```

---

## Validation Checklist

Before marking complete:

- [ ] Migration creates `plan_group_id` column
- [ ] Migration seeds `pro_annual` plan with correct data
- [ ] Model updated with new column
- [ ] Scheduled task registered and runs correctly
- [ ] Pricing schemas updated with annual fields
- [ ] Pricing service groups plans correctly
- [ ] Switch interval endpoint works (mock Stripe for now)
- [ ] All unit tests pass (>= 85% coverage)
- [ ] All integration tests pass
- [ ] `docs/db_datamodel.md` updated
- [ ] Seed file updated for scheduled task

---

## Quick Commands

```bash
# Run migration
cd backend && alembic upgrade head

# Run all F082 tests
pytest backend/tests/ -v -k "f082"

# Run with coverage
pytest backend/tests/ --cov=app --cov-report=term-missing -k "f082"

# Type check
mypy backend/app/

# Lint
ruff check backend/
```
