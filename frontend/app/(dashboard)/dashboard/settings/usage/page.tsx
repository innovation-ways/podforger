/**
 * F094: Usage History Page
 *
 * Shows complete usage history with smart summaries, filters, and infinite scroll.
 * Located at /dashboard/settings/usage
 */

'use client';

import { useState, useMemo } from 'react';
import { subMonths } from 'date-fns';
import { useUsageHistory } from '@/lib/hooks/useUsageHistory';
import { useTierData } from '@/hooks/useTierData';
import {
  UsageSummarySection,
  UsageFilterBar,
  UsageTimeline,
  type DatePreset,
} from '@/components/usage';
import type { UsageEventType } from '@/src/types/api/usage.generated';
import type { DateRange } from '@/components/ui/date-range-picker';

/**
 * UsageHistoryPage - Main usage history view
 *
 * Features:
 * - Summary cards showing this month's activity and expiring minutes
 * - Type filter chips (All, Credits, Usage, Expired)
 * - Date preset dropdown with custom range option
 * - Infinite scroll timeline grouped by month
 * - Mobile responsive layout
 */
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

  // Fetch usage history data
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

  // Fetch tier data for monthly quota
  const { tierData } = useTierData();

  // Flatten pages into events array
  const events = useMemo(
    () => data?.pages.flatMap((page) => page.events) ?? [],
    [data]
  );

  // Get summary from first page
  const summary = data?.pages[0]?.summary;

  // Check if filters are active
  const hasFilters = selectedTypes.length > 0 || datePreset !== 'month';

  // Clear all filters
  const handleClearFilters = () => {
    setSelectedTypes([]);
    setDatePreset('month');
    setCustomDateRange(undefined);
  };

  return (
    <div className="px-6 py-8 space-y-8" data-testid="usage-history-page">
      {/* Summary Section */}
      <UsageSummarySection
        summary={summary}
        monthlyQuota={tierData?.monthlyMinutes?.quota ?? 60}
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
        hasFilters={hasFilters}
        onClearFilters={handleClearFilters}
      />
    </div>
  );
}
