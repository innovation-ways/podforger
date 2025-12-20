# F094 Frontend Implementation Prompt

**Feature**: Usage History View - Frontend
**Design Document**: `docs/design/DD-F094-Usage-History.md`
**Workflow**: A (Full Pipeline)

---

## Context

You are implementing the frontend for the F094 Usage History feature. This feature shows users their complete usage history with smart summaries, filters, and an infinite scroll timeline.

**Read these documents before starting:**
1. `docs/design/DD-F094-Usage-History.md` - Complete design specification
2. `CLAUDE.md` - Project guidelines and conventions
3. `frontend/app/(dashboard)/dashboard/episodes/page.tsx` - Reference for date filtering pattern
4. `frontend/components/ui/date-range-picker.tsx` - Existing date picker component

---

## Implementation Requirements

### 1. Files to Create

#### 1.1 TypeScript Types
**File:** `frontend/src/types/api/usage.generated.ts`

```typescript
/**
 * F094: Usage History API Types
 * Generated from backend Pydantic schemas
 */

export interface UsageEventMetadata {
  episode_id?: number;
  episode_title?: string;
  package_name?: string;
  invoice_id?: number;
  tier?: string;
}

export type UsageEventType =
  | 'monthly_quota'
  | 'purchase'
  | 'consumption'
  | 'expired'
  | 'manual_grant';

export interface UsageHistoryEvent {
  id: number;
  type: UsageEventType;
  minutes: number;
  balance_after: number;
  description: string;
  created_at: string;
  metadata?: UsageEventMetadata;
}

export interface ThisMonthSummary {
  episodes_generated: number;
  minutes_used: number;
}

export interface ExpiringSoonSummary {
  minutes: number;
  package_name: string;
  days_until_expiry: number;
  expires_at: string;
}

export interface UsageSummary {
  this_month: ThisMonthSummary;
  expiring_soon?: ExpiringSoonSummary;
}

export interface UsagePagination {
  has_more: boolean;
  next_cursor?: string;
}

export interface UsageHistoryResponse {
  events: UsageHistoryEvent[];
  summary: UsageSummary;
  pagination: UsagePagination;
}

export interface UsageHistoryParams {
  types?: UsageEventType[];
  from_date?: string;
  to_date?: string;
  cursor?: string;
  limit?: number;
}
```

#### 1.2 API Client
**File:** `frontend/lib/api/usage.ts`

```typescript
import { apiClient } from './client';
import type { UsageHistoryResponse, UsageHistoryParams } from '@/src/types/api/usage.generated';

/**
 * Fetch usage history for the current user
 */
export async function getUsageHistory(
  params: UsageHistoryParams = {}
): Promise<UsageHistoryResponse> {
  const searchParams = new URLSearchParams();

  if (params.types?.length) {
    params.types.forEach(t => searchParams.append('types', t));
  }
  if (params.from_date) searchParams.set('from_date', params.from_date);
  if (params.to_date) searchParams.set('to_date', params.to_date);
  if (params.cursor) searchParams.set('cursor', params.cursor);
  if (params.limit) searchParams.set('limit', params.limit.toString());

  const query = searchParams.toString();
  const url = `/api/v1/usage/history${query ? `?${query}` : ''}`;

  return apiClient.get<UsageHistoryResponse>(url);
}
```

#### 1.3 TanStack Query Hook
**File:** `frontend/lib/hooks/useUsageHistory.ts`

```typescript
import { useInfiniteQuery, useQuery } from '@tanstack/react-query';
import { getUsageHistory } from '@/lib/api/usage';
import type { UsageHistoryParams, UsageEventType } from '@/src/types/api/usage.generated';

interface UseUsageHistoryOptions {
  types?: UsageEventType[];
  fromDate?: Date;
  toDate?: Date;
  limit?: number;
}

export function useUsageHistory(options: UseUsageHistoryOptions = {}) {
  const { types, fromDate, toDate, limit = 50 } = options;

  return useInfiniteQuery({
    queryKey: ['usage-history', { types, fromDate, toDate }],
    queryFn: async ({ pageParam }) => {
      const params: UsageHistoryParams = {
        types,
        from_date: fromDate?.toISOString(),
        to_date: toDate?.toISOString(),
        cursor: pageParam,
        limit,
      };
      return getUsageHistory(params);
    },
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) =>
      lastPage.pagination.has_more ? lastPage.pagination.next_cursor : undefined,
    staleTime: 30 * 1000, // 30 seconds
  });
}

// Separate hook for summary only (used in popup)
export function useUsageSummary() {
  return useQuery({
    queryKey: ['usage-summary'],
    queryFn: async () => {
      const response = await getUsageHistory({ limit: 1 });
      return response.summary;
    },
    staleTime: 60 * 1000, // 1 minute
  });
}
```

### 2. Components to Create

#### 2.1 Component Structure
```
frontend/components/usage/
├── UsageSummarySection.tsx   # Summary cards at top
├── UsageFilterBar.tsx        # Type + date filters
├── UsageTimeline.tsx         # Infinite scroll container
├── MonthGroup.tsx            # Collapsible month section
├── UsageEventCard.tsx        # Individual event row
├── UsageEventSkeleton.tsx    # Loading skeleton
├── UsageEmptyState.tsx       # Empty state
└── index.ts                  # Barrel export
```

#### 2.2 UsageSummarySection
**File:** `frontend/components/usage/UsageSummarySection.tsx`

Two cards side-by-side:
1. **This Month**: Shows episodes generated and minutes used with progress bar
2. **Expiring Soon** (conditional): Shows expiring package with warning styling

**Styling:**
- Cards use glassmorphism effect
- Warning card has amber border glow
- Progress bar shows usage ratio
- Stack vertically on mobile (grid-cols-1 md:grid-cols-2)

```tsx
interface UsageSummarySectionProps {
  summary: UsageSummary;
  monthlyQuota: number; // From user tier config
  isLoading?: boolean;
}
```

#### 2.3 UsageFilterBar
**File:** `frontend/components/usage/UsageFilterBar.tsx`

**Type Filter Chips:**
- Toggle buttons: All | Purchases | Consumption | Grants
- Use emerald highlight for active state
- Multiple can be active (shows union)
- When "All" active, others are inactive

**Date Filter:**
- Dropdown with presets: Last month, Last 3 months, Last 6 months, Custom
- When "Custom" selected, open DateRangePicker in popover
- Use existing `DateRangePicker` component
- Display selected range in button text

```tsx
interface UsageFilterBarProps {
  selectedTypes: UsageEventType[];
  onTypesChange: (types: UsageEventType[]) => void;
  datePreset: DatePreset;
  onDatePresetChange: (preset: DatePreset) => void;
  customDateRange?: DateRange;
  onCustomDateChange: (range: DateRange | undefined) => void;
}

type DatePreset = 'month' | '3months' | '6months' | 'custom';
```

**Mobile:** Stack filters vertically, type chips scroll horizontally

#### 2.4 UsageTimeline
**File:** `frontend/components/usage/UsageTimeline.tsx`

Main container for the timeline:
- Groups events by month
- Handles infinite scroll with intersection observer
- Shows loading skeleton when fetching
- Shows empty state when no events

```tsx
interface UsageTimelineProps {
  events: UsageHistoryEvent[];
  hasMore: boolean;
  isLoading: boolean;
  isFetchingMore: boolean;
  onLoadMore: () => void;
}
```

**Implementation:**
- Group events by `MMMM yyyy` format
- Use intersection observer on last item
- Current month expanded by default, others collapsed

#### 2.5 MonthGroup
**File:** `frontend/components/usage/MonthGroup.tsx`

Collapsible month section:
- Header with chevron, month name, and net change badge
- Animates expand/collapse with framer-motion
- Net change: green for positive, red for negative

```tsx
interface MonthGroupProps {
  month: string; // "December 2025"
  events: UsageHistoryEvent[];
  netChange: number;
  isExpanded: boolean;
  onToggle: () => void;
}
```

**Animation:**
```tsx
<AnimatePresence>
  {isExpanded && (
    <motion.div
      initial={{ height: 0, opacity: 0 }}
      animate={{ height: 'auto', opacity: 1 }}
      exit={{ height: 0, opacity: 0 }}
      transition={{ duration: 0.3, ease: [0.4, 0, 0.2, 1] }}
    >
      {events.map(event => <UsageEventCard key={event.id} event={event} />)}
    </motion.div>
  )}
</AnimatePresence>
```

#### 2.6 UsageEventCard
**File:** `frontend/components/usage/UsageEventCard.tsx`

The core visual element - a horizontal row:

**Layout:** `[Icon 40px] [Description flex-1] [Amount 80px] [Balance 100px]`

**Event Type Configuration:**
```tsx
const EVENT_CONFIG: Record<UsageEventType, {
  icon: LucideIcon;
  colorClass: string;
  bgClass: string;
}> = {
  monthly_quota: {
    icon: CalendarCheck,
    colorClass: 'text-emerald-400',
    bgClass: 'bg-emerald-500/15',
  },
  purchase: {
    icon: ShoppingBag,
    colorClass: 'text-emerald-400',
    bgClass: 'bg-emerald-500/15',
  },
  consumption: {
    icon: Podcast,
    colorClass: 'text-red-400',
    bgClass: 'bg-red-500/15',
  },
  expired: {
    icon: Clock,
    colorClass: 'text-amber-400',
    bgClass: 'bg-amber-500/15',
  },
  manual_grant: {
    icon: Gift,
    colorClass: 'text-emerald-400',
    bgClass: 'bg-emerald-500/15',
  },
};
```

**Balance Bar:**
- Mini progress bar showing relative balance
- Use max balance from the visible events as 100%

**Mobile:** Hide balance bar, show amount below description

#### 2.7 UsageEventSkeleton
**File:** `frontend/components/usage/UsageEventSkeleton.tsx`

Skeleton loader matching UsageEventCard layout:
```tsx
export function UsageEventSkeleton() {
  return (
    <div className="flex items-center gap-3 p-4 animate-pulse">
      <Skeleton className="w-10 h-10 rounded-lg" />
      <div className="flex-1 space-y-2">
        <Skeleton className="h-4 w-48" />
        <Skeleton className="h-3 w-24" />
      </div>
      <Skeleton className="h-4 w-16" />
      <Skeleton className="h-4 w-20 hidden md:block" />
    </div>
  );
}
```

#### 2.8 UsageEmptyState
**File:** `frontend/components/usage/UsageEmptyState.tsx`

Two variants:
1. **No history**: "No usage history yet" - first-time users
2. **No matches**: "No matching events" - filters applied but no results

```tsx
interface UsageEmptyStateProps {
  hasFilters: boolean;
  onClearFilters?: () => void;
}
```

### 3. Page Implementation

#### 3.1 Main Page
**File:** `frontend/app/(dashboard)/dashboard/settings/usage/page.tsx`

```tsx
'use client';

import { useState, useMemo } from 'react';
import { subDays, subMonths, startOfDay, endOfDay } from 'date-fns';
import { useUsageHistory } from '@/lib/hooks/useUsageHistory';
import { useUserTier } from '@/lib/hooks/useTier';
import {
  UsageSummarySection,
  UsageFilterBar,
  UsageTimeline,
} from '@/components/usage';
import type { UsageEventType } from '@/src/types/api/usage.generated';
import type { DateRange } from '@/components/ui/date-range-picker';

type DatePreset = 'month' | '3months' | '6months' | 'custom';

export default function UsageHistoryPage() {
  // Filter state
  const [selectedTypes, setSelectedTypes] = useState<UsageEventType[]>([]);
  const [datePreset, setDatePreset] = useState<DatePreset>('month');
  const [customDateRange, setCustomDateRange] = useState<DateRange>();

  // Calculate date range from preset
  const dateRange = useMemo(() => {
    const now = new Date();
    switch (datePreset) {
      case 'month':
        return { from: subMonths(now, 1), to: now };
      case '3months':
        return { from: subMonths(now, 3), to: now };
      case '6months':
        return { from: subMonths(now, 6), to: now };
      case 'custom':
        return customDateRange?.from && customDateRange?.to
          ? { from: customDateRange.from, to: customDateRange.to }
          : undefined;
      default:
        return undefined;
    }
  }, [datePreset, customDateRange]);

  // Fetch data
  const {
    data,
    isLoading,
    isFetchingNextPage,
    hasNextPage,
    fetchNextPage,
  } = useUsageHistory({
    types: selectedTypes.length > 0 ? selectedTypes : undefined,
    fromDate: dateRange?.from,
    toDate: dateRange?.to,
  });

  const { data: tierData } = useUserTier();

  // Flatten pages into events
  const events = useMemo(
    () => data?.pages.flatMap(page => page.events) ?? [],
    [data]
  );

  const summary = data?.pages[0]?.summary;

  return (
    <div className="px-6 py-8 space-y-8">
      {/* Summary Section */}
      <UsageSummarySection
        summary={summary}
        monthlyQuota={tierData?.monthlyMinutes?.total ?? 600}
        isLoading={isLoading && !data}
      />

      {/* Filter Bar */}
      <UsageFilterBar
        selectedTypes={selectedTypes}
        onTypesChange={setSelectedTypes}
        datePreset={datePreset}
        onDatePresetChange={setDatePreset}
        customDateRange={customDateRange}
        onCustomDateChange={setCustomDateRange}
      />

      {/* Timeline */}
      <UsageTimeline
        events={events}
        hasMore={hasNextPage ?? false}
        isLoading={isLoading}
        isFetchingMore={isFetchingNextPage}
        onLoadMore={() => fetchNextPage()}
      />
    </div>
  );
}
```

### 4. Modifications to Existing Files

#### 4.1 Add Usage Tab to Settings Layout
**File:** `frontend/app/(dashboard)/dashboard/settings/layout.tsx`

Add to `SETTINGS_TABS` array:
```tsx
import { BarChart3 } from 'lucide-react';

const SETTINGS_TABS = [
  {
    href: '/dashboard/settings',
    label: 'Account',
    icon: Settings,
    exact: true,
  },
  {
    href: '/dashboard/settings/billing',
    label: 'Billing',
    icon: CreditCard,
    exact: false,
  },
  {
    href: '/dashboard/settings/usage',
    label: 'Usage',
    icon: BarChart3,
    exact: false,
  },
];
```

#### 4.2 Add History Link to UsageDetailPopup
**File:** `frontend/components/dashboard/UsageDetailPopup.tsx`

Add at the bottom of the dialog, after the packages section:
```tsx
import Link from 'next/link';
import { ArrowRight } from 'lucide-react';

// Inside the DialogContent, after the packages section:
<div className="mt-4 pt-4 border-t border-gray-700/50">
  <Link
    href="/dashboard/settings/usage"
    className="flex items-center justify-center gap-2 w-full py-2 text-sm text-primary hover:text-primary/80 transition-colors"
    onClick={onClose}
  >
    View full history
    <ArrowRight className="w-4 h-4" />
  </Link>
</div>
```

### 5. Styling Specifications

#### 5.1 Color Palette
```css
/* Positive (credits gained) */
--color-positive: #10b981; /* emerald-500 */
--color-positive-bg: rgba(16, 185, 129, 0.15);

/* Negative (credits used) */
--color-negative: #ef4444; /* red-500 */
--color-negative-bg: rgba(239, 68, 68, 0.15);

/* Warning (expiring) */
--color-warning: #f59e0b; /* amber-500 */
--color-warning-bg: rgba(245, 158, 11, 0.15);

/* Neutral */
--color-muted: rgba(255, 255, 255, 0.5);
--color-border: rgba(255, 255, 255, 0.08);
```

#### 5.2 Animation Classes
```css
/* Page load stagger */
.summary-card {
  animation: slideUp 0.4s ease-out forwards;
}
.summary-card:nth-child(2) {
  animation-delay: 0.1s;
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
```

### 6. Test Requirements

#### 6.1 Unit Tests
**Directory:** `frontend/tests/unit/components/usage/`

- `UsageSummarySection.test.tsx`
- `UsageFilterBar.test.tsx`
- `UsageEventCard.test.tsx`
- `MonthGroup.test.tsx`
- `UsageEmptyState.test.tsx`

Test cases per component:
- Renders correctly with props
- Handles loading state
- Handles empty/null data
- Click handlers fire correctly
- Responsive layout changes

#### 6.2 Hook Tests
**File:** `frontend/tests/unit/hooks/useUsageHistory.test.ts`

- Returns loading state initially
- Returns data after fetch
- Handles pagination
- Handles filter changes

#### 6.3 E2E Tests
**File:** `frontend/tests/e2e/specs/usage-history.spec.ts`

Test cases:
- Navigate to Usage tab from Settings
- Summary cards display correctly
- Type filters work
- Date preset filters work
- Custom date range works
- Infinite scroll loads more
- Empty state displays when filtered
- Link from UsageDetailPopup works
- Mobile responsive layout

### 7. TDD Workflow

1. **RED**: Write component tests that fail
2. **GREEN**: Implement components to pass tests
3. **REFACTOR**: Clean up, optimize, add animations

Start with simpler components (Skeleton, EmptyState) then build up to Timeline.

### 8. Definition of Done

- [ ] All TypeScript types defined
- [ ] API client and hook implemented
- [ ] All 7 components created
- [ ] Main page implemented
- [ ] Settings layout updated with Usage tab
- [ ] UsageDetailPopup updated with history link
- [ ] All unit tests passing
- [ ] E2E test passing
- [ ] Mobile responsive verified
- [ ] Animations smooth (60fps)
- [ ] `npm run type-check` passes
- [ ] `npm run lint` passes

---

## Output Requirements

When implementation is complete, generate:
1. **Implementation Report**: `docs/reports/F094-frontend-implementation-report.md`
   - List of files created/modified
   - Component hierarchy
   - Test coverage summary
   - Screenshots (if possible)
   - Any design decisions or deviations

---

**Important Reminders:**
- Read the design document thoroughly before starting
- Follow TDD - write tests BEFORE implementation
- Reuse existing components (DateRangePicker, Skeleton, etc.)
- Match existing styling patterns (Spotify/Sonic Noir theme)
- Test mobile responsiveness early
- Use framer-motion for collapse animations
