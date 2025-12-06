# DD-F082 - Annual Subscriptions

**Feature ID**: F082
**Version**: 1.0
**Last Updated**: 2025-12-06
**Status**: Design
**Author**: Claude Code
**Reviewer**: [Human Reviewer]
**Workflow**: Workflow A - Full Pipeline (database schema + API + multi-component changes)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Full Pipeline
- **Rationale**: Database schema changes, new API endpoints, multi-component changes (backend + frontend), Stripe integration
- **Agent Responsible**: Design Architect Agent (Phase 1 - Workflow A)
- **Contract-First Development**: OpenAPI contracts defined in Section 3

**Expected Outputs**:
- This design document
- Alembic migration for `plan_group_id` column
- Updated pricing API response schema
- New scheduled task for monthly quota grants
- Frontend monthly/annual toggle component
- Stripe webhook handler updates

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Dynamic Pricing: `docs/design/DD-F051-Dynamic-Pricing.md`
- Database Schema: `docs/db_datamodel.md`

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Scheduled Task](#4-scheduled-task)
5. [Stripe Integration](#5-stripe-integration)
6. [Frontend Changes](#6-frontend-changes)
7. [Seed Data / Configuration](#7-seed-data--configuration)
8. [Test Requirements](#8-test-requirements)
9. [Security Considerations](#9-security-considerations)
10. [Performance Requirements](#10-performance-requirements)
11. [Rollback Plan](#11-rollback-plan)
12. [Acceptance Criteria](#12-acceptance-criteria)
13. [Definition of Done](#13-definition-of-done)

---

## 1. Overview

### Feature Summary

Annual subscriptions allow users to pay upfront for a full year of service at a discounted rate. This feature links monthly and annual variants of the same tier, enabling:

- **17% discount**: $100/year vs $120/year ($10/month × 12)
- **Monthly quota grants**: 240 minutes granted monthly on subscription anniversary
- **Plan switching**: Monthly → Annual with proration, Annual → Monthly at period end only
- **No refunds**: Annual cancellations continue until year end

**Problem Statement:**
- Users can only pay monthly, no annual option despite frontend toggle existing
- No way to offer discounts for annual commitment
- Missing infrastructure to link monthly/annual plan variants

**Solution:**
- Add `plan_group_id` to `subscription_plans` table to link variants
- Create annual subscription plans in Stripe
- Implement daily scheduled task for monthly quota grants
- Update pricing API to return grouped plans
- Frontend toggle between monthly/annual with savings display

### Feature ID
- **ID**: F082
- **Phase**: Phase 2 (Frontend connected to backend)
- **Priority**: MEDIUM
- **Effort Estimate**: Medium-Large (5-7 days)

### Dependencies
- **Depends On**:
  - F051 (Dynamic Pricing) - pricing API endpoint
  - F047 (Stripe Integration) - subscription plans table
- **Blocks**: None

### Affected Modules
- [x] Backend (Python/FastAPI) - API updates, new scheduled task
- [x] Frontend (Next.js/React) - Pricing toggle, savings display
- [x] Database (PostgreSQL) - New column, seed data
- [ ] TTS Service
- [x] Task Queue / Worker - Monthly quota grant task
- [ ] Documentation Only

### Related Documents
- **Stripe Docs**: [Subscription Schedules](https://stripe.com/docs/billing/subscriptions/subscription-schedules)
- **Database Schema**: `docs/db_datamodel.md` - Table: `subscription_plans`
- **Pricing API**: `docs/design/DD-F051-Dynamic-Pricing.md`

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - New column and seed data

### 2.1 Table: `subscription_plans`

**New Column:**

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `plan_group_id` | INTEGER | YES | NULL | Groups monthly/annual variants of same tier |

**Migration Name**: `2025_12_XX_XXXX_f082_annual_subscriptions.py`

```python
"""
F082: Add annual subscription support

- Add plan_group_id column to subscription_plans
- Groups monthly and annual variants of the same tier
- NULL for standalone plans (e.g., free tier)
"""

from alembic import op
import sqlalchemy as sa

revision = "f082_annual_subscriptions"
down_revision = "previous_revision"  # Update with actual
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add plan_group_id column
    op.add_column(
        "subscription_plans",
        sa.Column("plan_group_id", sa.Integer(), nullable=True)
    )

    # Add index for efficient grouping queries
    op.create_index(
        "idx_subscription_plans_group",
        "subscription_plans",
        ["plan_group_id"],
        postgresql_where=sa.text("plan_group_id IS NOT NULL")
    )


def downgrade() -> None:
    op.drop_index("idx_subscription_plans_group", table_name="subscription_plans")
    op.drop_column("subscription_plans", "plan_group_id")
```

### 2.2 Data Model After Migration

```
subscription_plans (after F082):
┌──────────┬───────────────┬───────────────┬──────────────────┬─────────────┬─────────────────┐
│ plan_id  │ name          │ plan_group_id │ billing_interval │ price_cents │ monthly_minutes │
├──────────┼───────────────┼───────────────┼──────────────────┼─────────────┼─────────────────┤
│ 1        │ free          │ NULL          │ month            │ 0           │ 30              │
│ 2        │ pro_monthly   │ 1             │ month            │ 1000        │ 240             │
│ 3        │ pro_annual    │ 1             │ year             │ 10000       │ 240             │
└──────────┴───────────────┴───────────────┴──────────────────┴─────────────┴─────────────────┘

Note: monthly_minutes remains 240 for both monthly and annual.
      Annual users receive 240 minutes monthly via scheduled task.
```

### 2.3 Model Update

**File**: `backend/app/models/billing.py`

```python
class SubscriptionPlan(Base):
    # ... existing fields ...

    # F082: Plan grouping for monthly/annual variants
    plan_group_id = Column(Integer, nullable=True, index=True)

    # Add to __table_args__
    Index("idx_subscription_plans_group", "plan_group_id",
          postgresql_where=sa.text("plan_group_id IS NOT NULL")),
```

---

## 3. API Changes

### API Changes Required
- [x] **YES** - Updated response schema, new endpoint

### 3.1 Updated: GET /api/v1/pricing

**Changes:**
- Add `planGroupId` to each tier
- Add `annualPlan` with linked annual variant (if exists)
- Add `savings` calculation for annual plans

**Updated Response Schema:**

```json
{
  "tiers": [
    {
      "tierName": "pro",
      "displayName": "Pro",
      "description": "For serious podcasters",
      "monthlyMinutesQuota": 240,
      "maxPodcasts": null,
      "maxEpisodeDurationMinutes": 30,
      "retentionDays": 365,
      "features": {
        "canPublishPublicly": true,
        "hasAnalytics": true,
        "hasYoutubeIntegration": true,
        "hasRssFeeds": true
      },
      "pricing": {
        "priceCents": 1000,
        "currency": "USD",
        "billingInterval": "month",
        "stripePriceId": "price_monthly_xxx",
        "planGroupId": 1
      },
      "annualPricing": {
        "priceCents": 10000,
        "currency": "USD",
        "billingInterval": "year",
        "stripePriceId": "price_annual_xxx",
        "planGroupId": 1,
        "monthlyCostCents": 833,
        "savingsPercent": 17,
        "savingsCents": 2000
      },
      "isHighlighted": true,
      "ctaText": "Get Pro",
      "sortOrder": 1
    }
  ],
  "currentUserTier": "free"
}
```

**New Fields:**

| Field | Type | Description |
|-------|------|-------------|
| `pricing.planGroupId` | int \| null | Group ID linking monthly/annual variants |
| `annualPricing` | object \| null | Annual variant pricing (null if no annual) |
| `annualPricing.monthlyCostCents` | int | Annual price / 12 (for "per month" display) |
| `annualPricing.savingsPercent` | int | Percentage saved vs monthly (17%) |
| `annualPricing.savingsCents` | int | Total savings in cents ($20 = 2000) |

### 3.2 New: POST /api/v1/subscriptions/switch-interval

Switch between monthly and annual billing for current subscription.

| Attribute | Value |
|-----------|-------|
| **Method** | POST |
| **URL** | `/api/v1/subscriptions/switch-interval` |
| **Authentication** | Required |
| **Authorization** | Authenticated user with active subscription |

**Request Schema:**

```json
{
  "targetInterval": "year"  // "month" or "year"
}
```

**Response Schema (Success - 200 OK):**

```json
{
  "success": true,
  "message": "Subscription updated to annual billing",
  "effectiveDate": "2025-12-06T00:00:00Z",
  "proratedAmountCents": -500,
  "newPriceCents": 10000,
  "newInterval": "year"
}
```

**Response Schema (Error - 400 Bad Request):**

```json
{
  "detail": "Cannot switch from annual to monthly mid-cycle. Change will apply at period end.",
  "effectiveDate": "2026-12-06T00:00:00Z"
}
```

**Business Rules:**
- **Monthly → Annual**: Immediate with proration (credit remaining days)
- **Annual → Monthly**: Scheduled for period end (no mid-year changes)

---

## 4. Scheduled Task

### 4.1 Monthly Quota Grant Task

**Task Type**: `grant_monthly_quota`
**Schedule**: Daily at 00:10 UTC (`10 0 * * *`)
**Purpose**: Grant monthly minutes to annual subscribers on their anniversary

**File**: `backend/app/tasks/subscription_tasks.py` (new file)

```python
"""
Subscription-related scheduled tasks.

F082: Monthly quota grants for annual subscribers.
"""

from datetime import UTC, datetime, timedelta

import structlog
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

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
    from app.core.database import async_session_maker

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
    """Check if monthly quota was already granted this month."""
    month_start = today.replace(day=1)
    month_end = (month_start + timedelta(days=32)).replace(day=1)

    query = select(UsageRecord).where(
        and_(
            UsageRecord.user_id == user_id,
            UsageRecord.record_type == "monthly_quota",
            UsageRecord.created_at >= month_start,
            UsageRecord.created_at < month_end,
        )
    )
    result = await session.execute(query)
    return result.first() is not None
```

### 4.2 Seed Data Update

**File**: `database/seed/005_scheduled_tasks.sql`

Add new scheduled task:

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

## 5. Stripe Integration

### 5.1 Stripe Product/Price Structure

```
Stripe Configuration:
┌─────────────────────────────────────────────────────────────────┐
│ Product: "Pro Tier" (prod_ProTier123)                           │
│                                                                 │
│ Prices:                                                         │
│ ├── price_ProMonthly123                                         │
│ │   ├── unit_amount: 1000 ($10.00)                             │
│ │   ├── recurring.interval: month                               │
│ │   └── recurring.interval_count: 1                             │
│ │                                                               │
│ └── price_ProAnnual123                                          │
│     ├── unit_amount: 10000 ($100.00)                           │
│     ├── recurring.interval: year                                │
│     └── recurring.interval_count: 1                             │
└─────────────────────────────────────────────────────────────────┘
```

### 5.2 Subscription Operations

**Monthly → Annual Upgrade (with proration):**

```python
async def upgrade_to_annual(
    subscription_id: str,
    annual_price_id: str
) -> stripe.Subscription:
    """
    Upgrade from monthly to annual with proration.

    Stripe automatically calculates prorated credit.
    """
    subscription = stripe.Subscription.retrieve(subscription_id)

    return stripe.Subscription.modify(
        subscription_id,
        items=[{
            "id": subscription["items"]["data"][0]["id"],
            "price": annual_price_id,
        }],
        proration_behavior="create_prorations",
        # Invoice immediately with proration
        payment_behavior="pending_if_incomplete",
    )
```

**Annual → Monthly Downgrade (at period end):**

```python
async def schedule_downgrade_to_monthly(
    subscription_id: str,
    monthly_price_id: str
) -> stripe.Subscription:
    """
    Schedule downgrade to monthly at current period end.

    No proration - change only applies at renewal.
    """
    subscription = stripe.Subscription.retrieve(subscription_id)

    # Use subscription schedule for future changes
    schedule = stripe.SubscriptionSchedule.create(
        from_subscription=subscription_id
    )

    return stripe.SubscriptionSchedule.modify(
        schedule["id"],
        phases=[
            # Current phase continues
            {
                "items": [{"price": subscription["items"]["data"][0]["price"]["id"]}],
                "start_date": subscription["current_period_start"],
                "end_date": subscription["current_period_end"],
            },
            # New phase with monthly pricing
            {
                "items": [{"price": monthly_price_id}],
                "iterations": 1,  # Continue monthly indefinitely
            },
        ],
    )
```

### 5.3 Webhook Updates

**File**: `backend/app/services/stripe_webhook_service.py`

Handle additional events:

| Event | Handler Action |
|-------|----------------|
| `customer.subscription.updated` | Update `subscriptions.plan_id` if price changed |
| `invoice.paid` | For annual: First payment grants initial quota |
| `subscription_schedule.completed` | Log schedule completion |

```python
async def handle_subscription_updated(event: dict) -> None:
    """Handle subscription plan changes (monthly ↔ annual)."""
    subscription = event["data"]["object"]

    # Get new price ID
    new_price_id = subscription["items"]["data"][0]["price"]["id"]

    # Find matching plan in our database
    plan = await get_plan_by_stripe_price_id(new_price_id)
    if not plan:
        logger.error("unknown_stripe_price", price_id=new_price_id)
        return

    # Update subscription record
    await update_subscription_plan(
        stripe_subscription_id=subscription["id"],
        new_plan_id=plan.plan_id,
        new_period_end=datetime.fromtimestamp(
            subscription["current_period_end"], tz=UTC
        ),
    )

    logger.info(
        "subscription_plan_changed",
        subscription_id=subscription["id"],
        new_plan=plan.name,
    )
```

---

## 6. Frontend Changes

### 6.1 Pricing Toggle Component

**File**: `frontend/components/pricing/BillingIntervalToggle.tsx`

```tsx
"use client";

import { useState } from "react";
import { Switch } from "@/components/ui/switch";
import { Badge } from "@/components/ui/badge";

interface BillingIntervalToggleProps {
  onIntervalChange: (interval: "month" | "year") => void;
  savingsPercent?: number;
  defaultInterval?: "month" | "year";
}

export function BillingIntervalToggle({
  onIntervalChange,
  savingsPercent = 17,
  defaultInterval = "month",
}: BillingIntervalToggleProps) {
  const [isAnnual, setIsAnnual] = useState(defaultInterval === "year");

  const handleChange = (checked: boolean) => {
    setIsAnnual(checked);
    onIntervalChange(checked ? "year" : "month");
  };

  return (
    <div className="flex items-center justify-center gap-4 py-6">
      <span className={!isAnnual ? "font-semibold" : "text-muted-foreground"}>
        Monthly
      </span>

      <Switch
        checked={isAnnual}
        onCheckedChange={handleChange}
        aria-label="Toggle annual billing"
      />

      <span className={isAnnual ? "font-semibold" : "text-muted-foreground"}>
        Annual
      </span>

      {savingsPercent > 0 && (
        <Badge variant="secondary" className="bg-green-100 text-green-800">
          Save {savingsPercent}%
        </Badge>
      )}
    </div>
  );
}
```

### 6.2 Updated PricingSection Component

**File**: `frontend/components/landing/PricingSection.tsx`

Key changes:
- Add `BillingIntervalToggle`
- Display annual price when toggle is on
- Show "per month" equivalent for annual ($8.33/mo)
- Show savings badge ($20 saved)

```tsx
// Price display logic
const displayPrice = isAnnual && tier.annualPricing
  ? {
      amount: tier.annualPricing.monthlyCostCents / 100,
      label: "/mo billed annually",
      total: tier.annualPricing.priceCents / 100,
      savings: tier.annualPricing.savingsCents / 100,
    }
  : {
      amount: tier.pricing.priceCents / 100,
      label: "/mo",
      total: null,
      savings: null,
    };
```

### 6.3 Updated TypeScript Types

**File**: `frontend/src/types/api/pricing.generated.ts`

```typescript
export interface AnnualPricingInfo {
  priceCents: number;
  currency: string;
  billingInterval: "year";
  stripePriceId: string | null;
  planGroupId: number;
  monthlyCostCents: number;
  savingsPercent: number;
  savingsCents: number;
}

export interface PricingInfo {
  priceCents: number;
  currency: string;
  billingInterval: "month" | "year";
  stripePriceId: string | null;
  planGroupId: number | null;  // NEW
}

export interface PricingTier {
  tierName: string;
  displayName: string;
  description: string | null;
  monthlyMinutesQuota: number;
  maxPodcasts: number | null;
  maxEpisodeDurationMinutes: number;
  retentionDays: number;
  features: TierFeatures;
  pricing: PricingInfo | null;
  annualPricing: AnnualPricingInfo | null;  // NEW
  isHighlighted: boolean;
  ctaText: string;
  sortOrder: number;
}
```

---

## 7. Seed Data / Configuration

### 7.1 Updated Subscription Plans Seed

**File**: `database/seed/XXX_subscription_plans.sql` (update existing)

```sql
-- Update existing pro plan to be pro_monthly
UPDATE subscription_plans
SET name = 'pro_monthly',
    plan_group_id = 1
WHERE name = 'pro';

-- Add annual pro plan
INSERT INTO subscription_plans (
    name,
    display_name,
    description,
    price_cents,
    currency,
    billing_interval,
    monthly_minutes,
    stripe_price_id,
    stripe_product_id,
    plan_group_id,
    is_active
) VALUES (
    'pro_annual',
    'Pro (Annual)',
    'Pro tier with annual billing - save 17%!',
    10000,  -- $100/year
    'USD',
    'year',
    240,    -- Same monthly quota
    NULL,   -- Set after Stripe price creation
    NULL,   -- Same product as monthly
    1,      -- Same group as pro_monthly
    true
) ON CONFLICT (name) DO NOTHING;
```

### 7.2 Environment Variables

No new environment variables required. Stripe API keys already configured.

---

## 8. Test Requirements

### 8.1 Unit Tests - Backend

#### File: `backend/tests/unit/tasks/test_subscription_tasks.py`

| Test Name | Description | Expected Outcome |
|-----------|-------------|------------------|
| `test_grant_monthly_quota_to_annual_subscriber` | Grant quota on anniversary day | UsageRecord created with 240 minutes |
| `test_skip_non_anniversary_day` | No grant if not anniversary | No UsageRecord created |
| `test_skip_monthly_subscribers` | Only annual subs receive grants | Monthly subs ignored |
| `test_skip_inactive_subscriptions` | Only active subs receive grants | Canceled/past_due subs ignored |
| `test_idempotency_same_day` | Double run doesn't duplicate | Only one UsageRecord per month |
| `test_calculate_months_elapsed_first_month` | First month returns 1 | Returns 1 |
| `test_calculate_months_elapsed_sixth_month` | Sixth month returns 6 | Returns 6 |
| `test_calculate_months_elapsed_max_twelve` | 13th month returns 12 | Returns 12 (capped) |
| `test_month_end_edge_case_30th` | User on 30th, Feb 28 | Grants on 28th |
| `test_month_end_edge_case_31st` | User on 31st, shorter month | Grants on last day |
| `test_usage_record_description_format` | Description includes month number | "Monthly quota (annual plan, month 3/12)" |

#### File: `backend/tests/unit/services/test_pricing_service_f082.py`

| Test Name | Description | Expected Outcome |
|-----------|-------------|------------------|
| `test_get_pricing_tiers_includes_annual` | Annual pricing returned | annualPricing object present |
| `test_plan_group_linking` | Monthly/annual linked correctly | Same planGroupId |
| `test_savings_calculation_17_percent` | 17% discount calculated | savingsPercent=17, savingsCents=2000 |
| `test_monthly_cost_calculation` | $8.33/mo for $100/yr | monthlyCostCents=833 |
| `test_free_tier_no_annual` | Free tier has no annual | annualPricing=null |
| `test_group_plans_by_group_id` | Plans grouped correctly | Dict with interval keys |
| `test_null_plan_group_standalone` | NULL group = standalone | Not grouped with others |

#### File: `backend/tests/unit/api/test_switch_interval.py`

| Test Name | Description | Expected Outcome |
|-----------|-------------|------------------|
| `test_switch_monthly_to_annual_success` | Valid upgrade request | 200 with proration details |
| `test_switch_annual_to_monthly_scheduled` | Downgrade scheduled | 200 with effectiveDate at period end |
| `test_invalid_interval_rejected` | Invalid interval value | 400 Bad Request |
| `test_unauthenticated_rejected` | No auth token | 401 Unauthorized |
| `test_no_subscription_error` | User has no subscription | 404 Not Found |
| `test_already_on_target_interval` | Already annual, switch to annual | 400 "Already on annual" |
| `test_free_tier_cannot_switch` | Free tier switch attempt | 400 "Free tier cannot switch" |

### 8.2 Unit Tests - Frontend

#### File: `frontend/tests/unit/components/pricing/BillingIntervalToggle.test.tsx`

| Test Name | Description | Expected Outcome |
|-----------|-------------|------------------|
| `test_renders_monthly_and_annual_labels` | Labels visible | "Monthly" and "Annual" text present |
| `test_shows_savings_badge` | Badge displays savings | "Save 17%" visible |
| `test_hides_savings_badge_when_zero` | No badge if 0% | Badge not rendered |
| `test_calls_onIntervalChange_year` | Toggle to annual | onIntervalChange("year") called |
| `test_calls_onIntervalChange_month` | Toggle back to monthly | onIntervalChange("month") called |
| `test_defaultInterval_month` | Default is monthly | Switch unchecked |
| `test_defaultInterval_year` | Default is annual | Switch checked |
| `test_accessibility_aria_label` | Has aria-label | "Toggle annual billing" present |

#### File: `frontend/tests/unit/lib/utils/pricing.test.ts`

| Test Name | Description | Expected Outcome |
|-----------|-------------|------------------|
| `test_formatCurrency_whole_dollars` | $10.00 → "$10" | No decimal for whole |
| `test_formatCurrency_with_cents` | $10.99 | "$10.99" |
| `test_formatCurrency_zero` | 0 cents | "$0" |
| `test_calculateMonthlyEquivalent_even` | 12000/12 | 1000 |
| `test_calculateMonthlyEquivalent_rounds` | 10000/12 | 833 |
| `test_calculateSavings_17_percent` | 1000 monthly, 10000 annual | {percent: 17, cents: 2000} |

### 8.3 Integration Tests

#### File: `backend/tests/integration/tasks/test_subscription_tasks_integration.py`

| Test Name | Description | Expected Outcome |
|-----------|-------------|------------------|
| `test_full_annual_subscription_flow` | Create sub → run task → verify | UsageRecord in DB |
| `test_grant_creates_usage_record_in_db` | Record persists | Query returns record |
| `test_concurrent_task_safety` | Parallel execution | No duplicates |
| `test_task_with_multiple_annual_subs` | 5 annual subs | 5 grants created |

#### File: `backend/tests/integration/api/test_pricing_api_f082.py`

| Test Name | Description | Expected Outcome |
|-----------|-------------|------------------|
| `test_pricing_endpoint_returns_annual` | GET /pricing | annualPricing in response |
| `test_plan_group_id_in_response` | planGroupId present | Non-null for pro |
| `test_pricing_caching` | Multiple calls | Same response, fast |

#### File: `backend/tests/integration/api/test_subscription_api_f082.py`

| Test Name | Description | Expected Outcome |
|-----------|-------------|------------------|
| `test_switch_interval_full_flow` | Create sub → switch → verify | Plan changed in DB |
| `test_switch_updates_stripe` | Stripe API called | Mock verifies call |

### 8.4 E2E Tests

#### File: `frontend/tests/e2e/specs/annual-subscription.spec.ts`

| Test Name | Description | Expected Outcome |
|-----------|-------------|------------------|
| `test_pricing_page_shows_toggle` | Visit /pricing | Toggle visible |
| `test_toggle_switches_to_annual` | Click toggle | Annual prices shown |
| `test_annual_shows_monthly_equivalent` | Annual selected | "$8.33/mo" visible |
| `test_annual_shows_savings_badge` | Annual selected | "Save $20/year" visible |
| `test_toggle_back_to_monthly` | Toggle twice | Monthly prices restored |

#### File: `frontend/tests/e2e/specs/plan-switching.spec.ts`

| Test Name | Description | Expected Outcome |
|-----------|-------------|------------------|
| `test_monthly_user_sees_upgrade_option` | Monthly subscriber | "Switch to Annual" button visible |
| `test_annual_user_sees_downgrade_option` | Annual subscriber | "Schedule Switch" button visible |
| `test_switch_shows_confirmation` | Click switch | Confirmation dialog appears |

### 8.5 Coverage Requirements

| Category | Minimum Coverage | Target Coverage |
|----------|------------------|-----------------|
| Unit tests (backend) | 80% | 90% |
| Unit tests (frontend) | 80% | 85% |
| Integration tests | 75% | 85% |
| E2E tests | Critical paths | All user stories |

### 8.6 Test Data Requirements

```python
# Fixtures needed for tests
ANNUAL_SUBSCRIPTION_FIXTURE = {
    "plan_name": "pro_annual",
    "price_cents": 10000,
    "billing_interval": "year",
    "monthly_minutes": 240,
    "plan_group_id": 1,
}

MONTHLY_SUBSCRIPTION_FIXTURE = {
    "plan_name": "pro_monthly",
    "price_cents": 1000,
    "billing_interval": "month",
    "monthly_minutes": 240,
    "plan_group_id": 1,
}
```

---

## 9. Security Considerations

### 9.1 Stripe Webhook Verification

All webhook events must be verified using Stripe signature:

```python
@app.post("/webhooks/stripe")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig = request.headers.get("stripe-signature")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        raise HTTPException(400, "Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(400, "Invalid signature")
```

### 9.2 Authorization

- Only subscription owner can switch billing interval
- Admin endpoints require admin role
- Rate limiting on subscription changes (1 per 24 hours)

---

## 10. Performance Requirements

### 10.1 API Response Times

| Endpoint | Target | Max |
|----------|--------|-----|
| GET /pricing | 50ms | 200ms |
| POST /switch-interval | 500ms | 2000ms (Stripe call) |

### 10.2 Scheduled Task Performance

| Metric | Target |
|--------|--------|
| Task execution time | < 30 seconds |
| Max subscriptions processed | 10,000 per run |
| Database queries | Batched, max 3 queries |

### 10.3 Caching Strategy

- Pricing data cached for 5 minutes (same as F051)
- Cache invalidated on plan updates

---

## 11. Rollback Plan

### 11.1 Database Rollback

```bash
# Revert migration
alembic downgrade -1
```

### 11.2 Feature Flag

Add feature flag for gradual rollout:

```python
# app/core/config.py
ENABLE_ANNUAL_SUBSCRIPTIONS: bool = Field(default=False)
```

### 11.3 Stripe Rollback

- Annual prices can be archived (not deleted)
- Existing annual subscribers continue until period end
- New subscriptions fall back to monthly only

---

## 12. Acceptance Criteria

### 12.1 User Stories

- [ ] **US-1**: As a user, I can toggle between monthly and annual pricing on the pricing page
- [ ] **US-2**: As a user, I can see the savings when selecting annual billing (e.g., "Save $20!")
- [ ] **US-3**: As a monthly subscriber, I can upgrade to annual and receive a prorated credit
- [ ] **US-4**: As an annual subscriber, I receive my monthly quota on each anniversary date
- [ ] **US-5**: As an annual subscriber, I can schedule a downgrade to monthly at period end
- [ ] **US-6**: As an annual subscriber who exceeds quota, I can purchase a-la-carte minutes

### 12.2 Technical Acceptance

- [ ] **TA-1**: `plan_group_id` column added to `subscription_plans`
- [ ] **TA-2**: Pricing API returns `annualPricing` for grouped plans
- [ ] **TA-3**: Scheduled task runs daily at 00:10 UTC
- [ ] **TA-4**: Monthly quota grants are idempotent
- [ ] **TA-5**: Stripe webhooks handle subscription.updated events
- [ ] **TA-6**: All tests pass with 80%+ coverage

---

## 13. Definition of Done

- [ ] Design document approved
- [ ] Database migration created and tested
- [ ] Backend API implemented with tests
- [ ] Scheduled task implemented with tests
- [ ] Stripe integration tested in sandbox
- [ ] Frontend components updated
- [ ] E2E tests passing
- [ ] Code review completed
- [ ] Documentation updated (`db_datamodel.md`, `project_roadmap.md`)
- [ ] Deployed to staging and verified
- [ ] Product owner sign-off

---

## Appendix A: Data Flow Diagrams

### A.1 Annual Subscription Flow

```
User Flow:
┌─────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────┐
│ Pricing │───▶│ Select      │───▶│ Stripe      │───▶│ Active  │
│ Page    │    │ Annual Plan │    │ Checkout    │    │ Sub     │
└─────────┘    └─────────────┘    └─────────────┘    └─────────┘
                                                           │
                                                           ▼
                                  ┌─────────────────────────────────────┐
                                  │ Scheduled Task (Daily 00:10 UTC)    │
                                  │                                     │
                                  │ 1. Find annual subs with today's    │
                                  │    anniversary                      │
                                  │ 2. Grant 240 minutes                │
                                  │ 3. Create usage_record              │
                                  └─────────────────────────────────────┘
```

### A.2 Interval Switch Flow

```
Monthly → Annual:
┌─────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────┐
│ Settings│───▶│ Switch to   │───▶│ Stripe      │───▶│ Updated │
│ Page    │    │ Annual      │    │ Proration   │    │ Sub     │
└─────────┘    └─────────────┘    └─────────────┘    └─────────┘
                                         │
                                         ▼
                                  Credit: $5 (unused days)
                                  Charge: $95 (annual - credit)

Annual → Monthly:
┌─────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────┐
│ Settings│───▶│ Schedule    │───▶│ Wait for    │───▶│ Monthly │
│ Page    │    │ Downgrade   │    │ Period End  │    │ Sub     │
└─────────┘    └─────────────┘    └─────────────┘    └─────────┘
                                         │
                                         ▼
                                  No refund, continues until year end
```

---

**Document Version History:**

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-12-06 | Claude Code | Initial design document |
