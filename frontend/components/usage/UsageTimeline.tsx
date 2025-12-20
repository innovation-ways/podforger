/**
 * F094: UsageTimeline Component
 *
 * Main container for the usage history timeline.
 * Groups events by month and handles infinite scroll.
 */

'use client';

import { useState, useMemo, useEffect, useRef, useCallback } from 'react';
import { format } from 'date-fns';
import { Loader2 } from 'lucide-react';
import { MonthGroup } from './MonthGroup';
import { UsageEmptyState } from './UsageEmptyState';
import { UsageEventSkeleton } from './UsageEventSkeleton';
import type { UsageHistoryEvent } from '@/src/types/api/usage.generated';

// ============================================================================
// Types
// ============================================================================

interface MonthData {
  month: string;
  events: UsageHistoryEvent[];
  netChange: number;
}

interface UsageTimelineProps {
  /** Array of usage events (already flattened from paginated response) */
  events: UsageHistoryEvent[];
  /** Whether there are more pages to load */
  hasMore: boolean;
  /** Whether initial load is in progress */
  isLoading: boolean;
  /** Whether fetching next page */
  isFetchingMore: boolean;
  /** Callback to load more events */
  onLoadMore: () => void;
  /** Whether filters are applied (for empty state) */
  hasFilters?: boolean;
  /** Callback to clear filters */
  onClearFilters?: () => void;
}

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Group events by month and calculate net change
 */
function groupEventsByMonth(events: UsageHistoryEvent[]): MonthData[] {
  const groups = new Map<string, UsageHistoryEvent[]>();

  for (const event of events) {
    const date = new Date(event.createdAt);
    const monthKey = format(date, 'MMMM yyyy');

    if (!groups.has(monthKey)) {
      groups.set(monthKey, []);
    }
    groups.get(monthKey)!.push(event);
  }

  // Convert to array with net change calculation
  return Array.from(groups.entries()).map(([month, monthEvents]) => ({
    month,
    events: monthEvents,
    netChange: monthEvents.reduce((sum, e) => sum + e.minutes, 0),
  }));
}

/**
 * Get current month string for default expansion
 */
function getCurrentMonthKey(): string {
  return format(new Date(), 'MMMM yyyy');
}

// ============================================================================
// Component
// ============================================================================

/**
 * UsageTimeline - Main timeline container with month grouping and infinite scroll
 *
 * Features:
 * - Groups events by month automatically
 * - Collapsible month sections (current month expanded by default)
 * - Infinite scroll with intersection observer
 * - Loading states (initial and pagination)
 * - Empty state with contextual messaging
 *
 * @param events - Flattened array of all loaded events
 * @param hasMore - Whether more pages are available
 * @param isLoading - Initial loading state
 * @param isFetchingMore - Pagination loading state
 * @param onLoadMore - Handler to fetch next page
 * @param hasFilters - Whether filters are active (for empty state)
 * @param onClearFilters - Handler to clear filters
 */
export function UsageTimeline({
  events,
  hasMore,
  isLoading,
  isFetchingMore,
  onLoadMore,
  hasFilters = false,
  onClearFilters,
}: UsageTimelineProps) {
  // Track which months are expanded
  const [expandedMonths, setExpandedMonths] = useState<Set<string>>(
    new Set([getCurrentMonthKey()])
  );

  // Ref for intersection observer (infinite scroll trigger)
  const loadMoreRef = useRef<HTMLDivElement>(null);

  // Group events by month
  const monthGroups = useMemo(() => groupEventsByMonth(events), [events]);

  // Toggle month expansion
  const toggleMonth = useCallback((month: string) => {
    setExpandedMonths((prev) => {
      const next = new Set(prev);
      if (next.has(month)) {
        next.delete(month);
      } else {
        next.add(month);
      }
      return next;
    });
  }, []);

  // Auto-expand current month when data loads
  useEffect(() => {
    if (monthGroups.length > 0) {
      const currentMonth = getCurrentMonthKey();
      const hasCurrentMonth = monthGroups.some((g) => g.month === currentMonth);
      if (hasCurrentMonth) {
        setExpandedMonths((prev) => new Set([...prev, currentMonth]));
      }
      // Expand first month if current month not in data
      if (!hasCurrentMonth && monthGroups.length > 0) {
        setExpandedMonths((prev) => new Set([...prev, monthGroups[0].month]));
      }
    }
  }, [monthGroups]);

  // Intersection observer for infinite scroll
  useEffect(() => {
    if (!loadMoreRef.current || !hasMore || isFetchingMore) return;

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) {
          onLoadMore();
        }
      },
      { threshold: 0.1, rootMargin: '100px' }
    );

    observer.observe(loadMoreRef.current);

    return () => observer.disconnect();
  }, [hasMore, isFetchingMore, onLoadMore]);

  // Initial loading state
  if (isLoading && events.length === 0) {
    return (
      <div data-testid="usage-timeline-loading">
        <UsageEventSkeleton count={8} />
      </div>
    );
  }

  // Empty state
  if (!isLoading && events.length === 0) {
    return (
      <UsageEmptyState
        hasFilters={hasFilters}
        onClearFilters={onClearFilters}
      />
    );
  }

  return (
    <div className="space-y-4" data-testid="usage-timeline">
      {/* Month Groups */}
      {monthGroups.map((group) => (
        <MonthGroup
          key={group.month}
          month={group.month}
          events={group.events}
          netChange={group.netChange}
          isExpanded={expandedMonths.has(group.month)}
          onToggle={() => toggleMonth(group.month)}
        />
      ))}

      {/* Load More Trigger */}
      <div
        ref={loadMoreRef}
        className="flex items-center justify-center py-4"
        data-testid="load-more-trigger"
      >
        {isFetchingMore && (
          <div className="flex items-center gap-2 text-muted-foreground text-sm">
            <Loader2 className="w-4 h-4 animate-spin" />
            Loading more...
          </div>
        )}
      </div>
    </div>
  );
}
