# DD-F094: Usage History View

**Feature ID**: F094
**Title**: Usage History View
**Status**: Design Complete
**Created**: 2025-12-19
**Author**: AI Designer Agent
**Workflow**: A (Full Pipeline) - New API endpoint + Multi-component frontend

---

## 1. Executive Summary

### 1.1 Problem Statement

Users currently have no visibility into their historical usage of minutes. They cannot see:
- When they bought minute packages and when those minutes were spent
- When they paid for monthly subscriptions and where the entitled minutes went
- A chronological ledger of all events that impact their minute balance

### 1.2 Solution Overview

Add a new "Usage" tab to the user settings page that displays a complete history of all usage events with:
- Smart summary section showing this month's activity and expiring minutes
- Filterable timeline of all usage events (purchases, consumption, grants, expirations)
- Running balance shown after each event (bank statement style)
- Monthly grouping with collapsible sections
- Infinite scroll pagination

### 1.3 Key Features

| Feature | Description |
|---------|-------------|
| Smart Summary | "This month: Generated X episodes, used Y min" + expiring minutes warning |
| Type Filtering | Filter by: All, Purchases, Consumption, Grants |
| Date Filtering | Presets: Last month, Last 3 months, Last 6 months, Custom range |
| Timeline View | Chronological events grouped by month, color-coded by type |
| Running Balance | Balance after each event displayed inline |
| Infinite Scroll | Load more events as user scrolls down |

### 1.4 Success Metrics

- Users can view complete usage history
- Page loads in < 2 seconds
- Smooth infinite scroll with no jank
- Mobile responsive design

---

## 2. Technical Requirements

### 2.1 Workflow Classification

**Workflow A (Full Pipeline)** is required because:
- ✅ New API endpoint: `GET /api/v1/usage/history`
- ✅ Multi-component changes: Backend API + Frontend page + New components
- ✅ Involves billing/subscription data (sensitive)

### 2.2 Database Impact

**No schema changes required.** All data is already available in existing tables:

| Table | Usage |
|-------|-------|
| `usage_records` | All minute events (quota, purchase, consumption, expired, manual_grant) |
| `consumption_records` | Source breakdown for consumption events (F081) |
| `subscriptions` | Current subscription info, tier changes |
| `invoices` | Payment records for purchases |
| `episodes` | Episode titles for consumption events |

### 2.3 API Changes

**New Endpoint:**
```
GET /api/v1/usage/history
```

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `types` | string[] | No | Filter by event types: `monthly_quota`, `purchase`, `consumption`, `expired`, `manual_grant`, `upgrade`, `downgrade` |
| `from_date` | ISO date | No | Start date filter |
| `to_date` | ISO date | No | End date filter |
| `cursor` | string | No | Pagination cursor (usage_record_id) |
| `limit` | int | No | Items per page (default: 50, max: 100) |

**Response Schema:**
```json
{
  "events": [
    {
      "id": 12345,
      "type": "consumption",
      "minutes": -12,
      "balance_after": 588,
      "description": "Episode: Tech News Weekly #42",
      "created_at": "2025-12-15T10:30:00Z",
      "metadata": {
        "episode_id": 456,
        "episode_title": "Tech News Weekly #42"
      }
    }
  ],
  "summary": {
    "this_month": {
      "episodes_generated": 5,
      "minutes_used": 47
    },
    "expiring_soon": {
      "minutes": 50,
      "package_name": "Starter Pack",
      "days_until_expiry": 15,
      "expires_at": "2026-01-03T00:00:00Z"
    }
  },
  "pagination": {
    "has_more": true,
    "next_cursor": "12340"
  }
}
```

### 2.4 Frontend Changes

**New Page:**
- `frontend/app/(dashboard)/dashboard/settings/usage/page.tsx`

**New Components:**
- `frontend/components/usage/UsageSummarySection.tsx`
- `frontend/components/usage/UsageFilterBar.tsx`
- `frontend/components/usage/UsageTimeline.tsx`
- `frontend/components/usage/MonthGroup.tsx`
- `frontend/components/usage/UsageEventCard.tsx`
- `frontend/components/usage/UsageEventSkeleton.tsx`
- `frontend/components/usage/UsageEmptyState.tsx`
- `frontend/components/usage/index.ts`

**New Hooks:**
- `frontend/lib/hooks/useUsageHistory.ts`

**New API Client:**
- `frontend/lib/api/usage.ts`

**New Types:**
- `frontend/src/types/api/usage.generated.ts`

**Modified Files:**
- `frontend/app/(dashboard)/dashboard/settings/layout.tsx` - Add "Usage" tab
- `frontend/components/dashboard/UsageDetailPopup.tsx` - Add "View History" link

### 2.5 Navigation Entry Points

1. **Settings Tab**: Account | Billing | **Usage** (new tab)
2. **UsageDetailPopup**: Add "View full history →" link at bottom

---

## 3. Detailed Design

### 3.1 Event Types

| Type | Direction | Icon | Color | Description Template |
|------|-----------|------|-------|---------------------|
| `monthly_quota` | + | `CalendarCheck` | Emerald (#10b981) | "{tier} tier monthly allocation" |
| `purchase` | + | `ShoppingBag` | Emerald (#10b981) | "{package_name}" |
| `consumption` | - | `Podcast` | Red (#ef4444) | "Episode: {episode_title}" |
| `expired` | - | `Clock` | Amber (#f59e0b) | "Unused minutes expired" |
| `manual_grant` | + | `Gift` | Emerald (#10b981) | "Admin credit: {description}" |
| `upgrade` | info | `ArrowUp` | Blue (#3b82f6) | "Upgraded to {new_tier}" |
| `downgrade` | info | `ArrowDown` | Amber (#f59e0b) | "Downgraded to {new_tier}" |

### 3.2 Running Balance Calculation

The API must calculate `balance_after` for each event. This is computed by:

```sql
-- For each event, sum all minutes from user's first event up to and including this event
SELECT
  ur.usage_record_id,
  ur.record_type,
  ur.minutes,
  SUM(ur2.minutes) OVER (
    PARTITION BY ur.user_id
    ORDER BY ur2.created_at, ur2.usage_record_id
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
  ) as balance_after
FROM usage_records ur
JOIN usage_records ur2 ON ur.user_id = ur2.user_id
WHERE ur.user_id = :user_id
ORDER BY ur.created_at DESC, ur.usage_record_id DESC
```

**Note:** Running balance is historical - it shows what the balance was AT THAT TIME, not the current balance.

### 3.3 Subscription Change Events

Subscription changes (upgrade/downgrade) are NOT stored in `usage_records`. They must be derived from:

1. **Option A (Recommended)**: Query `stripe_webhook_events` for `customer.subscription.updated` events
2. **Option B**: Track tier changes in a separate table (future enhancement)

For F094, we will **exclude subscription change events** from the initial implementation and add them in a future iteration. The API should be designed to support them later.

### 3.4 Summary Calculation

**This Month Stats:**
```sql
SELECT
  COUNT(*) FILTER (WHERE record_type = 'consumption') as episodes_generated,
  ABS(COALESCE(SUM(minutes) FILTER (WHERE record_type = 'consumption'), 0)) as minutes_used
FROM usage_records
WHERE user_id = :user_id
  AND created_at >= :current_period_start
  AND created_at < :current_period_end
```

**Expiring Soon:**
```sql
-- Get the next package to expire (within 30 days)
SELECT
  ur.usage_record_id,
  ur.description as package_name,
  ur.expires_at,
  ur.minutes - COALESCE(SUM(cr.minutes), 0) as remaining_minutes
FROM usage_records ur
LEFT JOIN consumption_records cr ON cr.source_usage_record_id = ur.usage_record_id
WHERE ur.user_id = :user_id
  AND ur.record_type IN ('purchase', 'manual_grant')
  AND ur.expires_at IS NOT NULL
  AND ur.expires_at > NOW()
  AND ur.expires_at <= NOW() + INTERVAL '30 days'
GROUP BY ur.usage_record_id
HAVING ur.minutes - COALESCE(SUM(cr.minutes), 0) > 0
ORDER BY ur.expires_at ASC
LIMIT 1
```

---

## 4. UI Specifications

### 4.1 Page Layout

```
┌─────────────────────────────────────────────────────────────────┐
│ ← Back to Podcasts                                              │
│                                                                 │
│ [Avatar] Profile                                                │
│          User Name                                              │
│          user@email.com                                         │
│                                                                 │
│ [Account] [Billing] [Usage]  ← Active tab                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────────────┐ ┌─────────────────────────┐       │
│  │ THIS MONTH              │ │ EXPIRING SOON           │       │
│  │ Generated 5 episodes    │ │ 50 min from Starter     │       │
│  │ Used 47 minutes         │ │ Expires in 15 days      │       │
│  │ ▓▓▓▓▓░░░░ 47/600       │ │                         │       │
│  └─────────────────────────┘ └─────────────────────────┘       │
│                                                                 │
│  [All] [Purchases] [Consumption] [Grants]   📅 Last month ▾    │
│                                                                 │
│  ▼ December 2025                                   +553 min    │
│  ├─────────────────────────────────────────────────────────────│
│  │ 🟢 Monthly Quota Grant              +600      ▓▓▓ 1,247    │
│  │    Pro tier monthly allocation      Dec 15                  │
│  ├─────────────────────────────────────────────────────────────│
│  │ 🔴 Episode Consumption              -12         ▓▓ 647     │
│  │    Episode: Tech News Weekly #42    Dec 14                  │
│  ├─────────────────────────────────────────────────────────────│
│  │ 🟢 Package Purchase                 +100        ▓▓ 659     │
│  │    Starter Pack (100 min)           Dec 10                  │
│  └─────────────────────────────────────────────────────────────│
│                                                                 │
│  ▶ November 2025                                    -47 min    │
│                                                                 │
│  ▶ October 2025                                    +600 min    │
│                                                                 │
│                    [Loading more...]                            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 4.2 Component Specifications

#### 4.2.1 UsageSummarySection

Two cards side-by-side (stack on mobile):

**Card 1: This Month**
- Icon: `BarChart3` in emerald circle
- Title: "THIS MONTH" (uppercase, small, muted)
- Line 1: "Generated {n} episodes"
- Line 2: "Used {n} minutes"
- Progress bar: {used}/{quota} minutes

**Card 2: Expiring Soon** (only if expiring_soon exists)
- Icon: `AlertTriangle` in amber circle
- Title: "EXPIRING SOON" (uppercase, small, muted)
- Line 1: "{n} min from {package_name}"
- Line 2: "Expires in {n} days"
- Warning border (amber glow)

**Styling:**
```css
.summary-card {
  background: linear-gradient(135deg, rgba(24,24,24,0.9), rgba(18,18,18,0.95));
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 16px;
  padding: 24px;
}

.summary-card--warning {
  border-color: rgba(251,191,36,0.3);
  background: linear-gradient(135deg, rgba(251,191,36,0.05), transparent);
}
```

#### 4.2.2 UsageFilterBar

**Type Filter Chips:**
- Toggle buttons in a row
- Multiple can be active (filter shows union)
- When none active, show all
- Pills style with emerald highlight when active

**Date Filter:**
- Dropdown with presets: Last month, Last 3 months, Last 6 months, Custom
- When "Custom" selected, show DateRangePicker popover
- Use existing `DateRangePicker` component

**Mobile:** Stack vertically, type chips in horizontal scroll

#### 4.2.3 MonthGroup

**Header:**
- Chevron icon (rotates on expand/collapse)
- Month name: "December 2025" (Clash Display font)
- Net change badge: "+553 min" (emerald) or "-47 min" (red)

**Content:**
- List of UsageEventCard components
- Collapsible with smooth animation (framer-motion)
- Default: Current month expanded, others collapsed

#### 4.2.4 UsageEventCard

**Layout Grid:**
```
[Icon 40px] [Description flex-1] [Amount 80px] [Balance 100px]
            [Subtitle + Date]
```

**Icon:** 40x40px rounded square with colored background
**Title:** Event description (14px, white)
**Subtitle:** Date formatted as "Dec 15" (12px, muted)
**Amount:** "+600" or "-12" with sign, monospace font
**Balance:** Mini progress bar + number "▓▓▓ 1,247"

**Mobile:** 2-row layout, hide balance bar

#### 4.2.5 UsageEmptyState

When no events match filters:
- Icon: `BarChart3` in circle
- Title: "No matching events" (if filters active) or "No usage history yet"
- Subtitle: Contextual message

### 4.3 Animations

**Page Load:**
```css
.summary-card { animation: slideUp 0.4s ease-out forwards; }
.summary-card:nth-child(2) { animation-delay: 0.1s; }
.filter-bar { animation: fadeIn 0.3s ease-out 0.2s forwards; }
.timeline { animation: fadeIn 0.3s ease-out 0.3s forwards; }
```

**Month Expand/Collapse:**
- Chevron rotates 90deg
- Content height animates with spring easing
- Use framer-motion `AnimatePresence`

**New Events (Infinite Scroll):**
- Fade in from bottom with slight translateY

### 4.4 Color Palette

| Usage | Color | Hex |
|-------|-------|-----|
| Positive (credits gained) | Emerald | #10b981 |
| Negative (credits used) | Red | #ef4444 |
| Warning (expiring) | Amber | #f59e0b |
| Info (subscription changes) | Blue | #3b82f6 |
| Background | Near-black | #0a0a0a |
| Card background | Dark gray | #181818 |
| Border | White 8% | rgba(255,255,255,0.08) |
| Muted text | White 50% | rgba(255,255,255,0.5) |

---

## 5. API Specification

### 5.1 Endpoint: GET /api/v1/usage/history

**File:** `backend/app/api/v1/usage.py` (new file)

**Authentication:** Required (current user from JWT)

**Request:**
```
GET /api/v1/usage/history?types=consumption,purchase&from_date=2025-12-01&limit=50
```

**Response (200 OK):**
```json
{
  "events": [
    {
      "id": 12345,
      "type": "consumption",
      "minutes": -12,
      "balance_after": 588,
      "description": "Episode: Tech News Weekly #42",
      "created_at": "2025-12-15T10:30:00Z",
      "metadata": {
        "episode_id": 456,
        "episode_title": "Tech News Weekly #42"
      }
    },
    {
      "id": 12340,
      "type": "monthly_quota",
      "minutes": 600,
      "balance_after": 600,
      "description": "Pro tier monthly allocation",
      "created_at": "2025-12-01T00:00:00Z",
      "metadata": {
        "tier": "pro"
      }
    }
  ],
  "summary": {
    "this_month": {
      "episodes_generated": 5,
      "minutes_used": 47
    },
    "expiring_soon": {
      "minutes": 50,
      "package_name": "Starter Pack",
      "days_until_expiry": 15,
      "expires_at": "2026-01-03T00:00:00Z"
    }
  },
  "pagination": {
    "has_more": true,
    "next_cursor": "12335"
  }
}
```

**Error Responses:**
- 401 Unauthorized: Missing or invalid token
- 400 Bad Request: Invalid query parameters

### 5.2 Pydantic Schemas

**File:** `backend/app/schemas/usage.py` (new file)

```python
from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field

class UsageEventMetadata(BaseModel):
    """Metadata for usage events."""
    episode_id: Optional[int] = None
    episode_title: Optional[str] = None
    package_name: Optional[str] = None
    invoice_id: Optional[int] = None
    tier: Optional[str] = None

class UsageHistoryEvent(BaseModel):
    """Single usage history event."""
    id: int
    type: Literal['monthly_quota', 'purchase', 'consumption', 'expired', 'manual_grant']
    minutes: int
    balance_after: int
    description: str
    created_at: datetime
    metadata: Optional[UsageEventMetadata] = None

class ThisMonthSummary(BaseModel):
    """Summary of this month's usage."""
    episodes_generated: int
    minutes_used: int

class ExpiringSoonSummary(BaseModel):
    """Info about soonest expiring minutes."""
    minutes: int
    package_name: str
    days_until_expiry: int
    expires_at: datetime

class UsageSummary(BaseModel):
    """Usage summary section data."""
    this_month: ThisMonthSummary
    expiring_soon: Optional[ExpiringSoonSummary] = None

class UsagePagination(BaseModel):
    """Pagination info."""
    has_more: bool
    next_cursor: Optional[str] = None

class UsageHistoryResponse(BaseModel):
    """Response for GET /api/v1/usage/history."""
    events: list[UsageHistoryEvent]
    summary: UsageSummary
    pagination: UsagePagination
```

### 5.3 Service Layer

**File:** `backend/app/services/usage_history_service.py` (new file)

```python
class UsageHistoryService:
    """Service for retrieving usage history with running balance."""

    async def get_usage_history(
        self,
        user_id: int,
        types: list[str] | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        cursor: str | None = None,
        limit: int = 50
    ) -> UsageHistoryResponse:
        """Get paginated usage history with running balance."""
        pass

    async def get_summary(self, user_id: int) -> UsageSummary:
        """Get usage summary (this month + expiring soon)."""
        pass

    async def _calculate_running_balance(
        self,
        user_id: int,
        events: list[UsageRecord]
    ) -> dict[int, int]:
        """Calculate running balance for each event."""
        pass
```

---

## 6. Test Strategy

### 6.1 Backend Tests

**Unit Tests:** `backend/tests/unit/services/test_usage_history_service.py`
- Test running balance calculation
- Test type filtering
- Test date filtering
- Test pagination with cursor
- Test summary calculation
- Test expiring soon detection

**Integration Tests:** `backend/tests/integration/api/test_usage_history_api.py`
- Test endpoint authentication
- Test full response structure
- Test pagination flow
- Test filter combinations
- Test empty history case

### 6.2 Frontend Tests

**Unit Tests:** `frontend/tests/unit/components/usage/*.test.tsx`
- UsageSummarySection renders correctly
- UsageFilterBar filter toggling
- UsageEventCard displays all event types
- MonthGroup expand/collapse
- Empty state displays

**E2E Tests:** `frontend/tests/e2e/specs/usage-history.spec.ts`
- Navigate to Usage tab
- Verify summary cards
- Apply type filters
- Apply date filters
- Scroll to load more
- Mobile responsive layout

### 6.3 Coverage Requirements

- Backend: 85%+ coverage on new code
- Frontend: All components have tests
- E2E: Full user journey covered

---

## 7. Implementation Checklist

### 7.1 Backend Tasks

- [ ] Create `backend/app/schemas/usage.py` with Pydantic models
- [ ] Create `backend/app/services/usage_history_service.py`
- [ ] Create `backend/app/api/v1/usage.py` with endpoint
- [ ] Register router in `backend/app/api/v1/__init__.py`
- [ ] Write unit tests for UsageHistoryService
- [ ] Write integration tests for API endpoint

### 7.2 Frontend Tasks

- [ ] Create `frontend/src/types/api/usage.generated.ts` with TypeScript types
- [ ] Create `frontend/lib/api/usage.ts` with API client
- [ ] Create `frontend/lib/hooks/useUsageHistory.ts` with TanStack Query hook
- [ ] Create `frontend/components/usage/UsageSummarySection.tsx`
- [ ] Create `frontend/components/usage/UsageFilterBar.tsx`
- [ ] Create `frontend/components/usage/UsageTimeline.tsx`
- [ ] Create `frontend/components/usage/MonthGroup.tsx`
- [ ] Create `frontend/components/usage/UsageEventCard.tsx`
- [ ] Create `frontend/components/usage/UsageEventSkeleton.tsx`
- [ ] Create `frontend/components/usage/UsageEmptyState.tsx`
- [ ] Create `frontend/components/usage/index.ts` barrel export
- [ ] Create `frontend/app/(dashboard)/dashboard/settings/usage/page.tsx`
- [ ] Update `frontend/app/(dashboard)/dashboard/settings/layout.tsx` to add Usage tab
- [ ] Update `frontend/components/dashboard/UsageDetailPopup.tsx` to add history link
- [ ] Write unit tests for all components
- [ ] Write E2E test for usage history flow

---

## 8. Dependencies

### 8.1 External Dependencies

None required. All functionality uses existing libraries.

### 8.2 Internal Dependencies

| Dependency | Status | Notes |
|------------|--------|-------|
| `usage_records` table | ✅ Exists | F049 |
| `consumption_records` table | ✅ Exists | F081 |
| `UsageService` | ✅ Exists | For balance calculations |
| `DateRangePicker` component | ✅ Exists | Reuse for custom date |
| `framer-motion` | ✅ Installed | For animations |
| TanStack Query | ✅ Installed | For data fetching |

---

## 9. Rollback Plan

Since there are no database schema changes:

1. **Backend Rollback:** Remove new API endpoint route registration
2. **Frontend Rollback:** Revert settings layout to remove Usage tab

No data migration required.

---

## 10. Future Enhancements (Out of Scope)

1. **Subscription Change Events**: Show upgrade/downgrade in timeline
2. **Export to CSV/PDF**: Download usage history
3. **Balance Graph**: Visual chart of balance over time
4. **Episode Linking**: Click consumption event to view episode
5. **Search**: Search by episode name

---

## 11. Approval

| Role | Name | Date | Status |
|------|------|------|--------|
| Designer | AI Designer Agent | 2025-12-19 | ✅ Complete |
| Reviewer | - | - | Pending |
| Approver | - | - | Pending |

---

**Document Version:** 1.0
**Last Updated:** 2025-12-19
