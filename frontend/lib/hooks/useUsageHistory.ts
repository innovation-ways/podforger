/**
 * F094: Usage History Hooks
 *
 * TanStack Query hooks for fetching usage history data with infinite scroll support.
 */

'use client';

import { useInfiniteQuery, useQuery } from '@tanstack/react-query';
import { getUsageHistory } from '@/lib/api/usage';
import type {
  UsageHistoryParams,
  UsageEventType,
  UsageSummary,
} from '@/src/types/api/usage.generated';

// ============================================================================
// Query Keys
// ============================================================================

export const usageHistoryKeys = {
  all: ['usage-history'] as const,
  list: (filters: { types?: UsageEventType[]; fromDate?: Date; toDate?: Date }) =>
    [...usageHistoryKeys.all, 'list', filters] as const,
  summary: () => [...usageHistoryKeys.all, 'summary'] as const,
};

// ============================================================================
// Types
// ============================================================================

export interface UseUsageHistoryOptions {
  /** Filter by event types */
  types?: UsageEventType[];
  /** Start date for filtering */
  fromDate?: Date;
  /** End date for filtering */
  toDate?: Date;
  /** Items per page */
  limit?: number;
  /** Whether to enable the query */
  enabled?: boolean;
}

// ============================================================================
// Main Infinite Query Hook
// ============================================================================

/**
 * Hook to fetch usage history with infinite scroll support
 *
 * @param options - Query options including filters and pagination
 * @returns TanStack Query infinite query result
 *
 * @example
 * const {
 *   data,
 *   isLoading,
 *   isFetchingNextPage,
 *   hasNextPage,
 *   fetchNextPage,
 * } = useUsageHistory({
 *   types: ['consumption', 'purchase'],
 *   fromDate: subMonths(new Date(), 1),
 *   toDate: new Date(),
 * });
 *
 * // Flatten pages into events
 * const events = data?.pages.flatMap(page => page.events) ?? [];
 */
export function useUsageHistory(options: UseUsageHistoryOptions = {}) {
  const { types, fromDate, toDate, limit = 50, enabled = true } = options;

  return useInfiniteQuery({
    queryKey: usageHistoryKeys.list({ types, fromDate, toDate }),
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
      lastPage.pagination.hasMore ? lastPage.pagination.nextCursor : undefined,
    staleTime: 30 * 1000, // 30 seconds
    gcTime: 5 * 60 * 1000, // 5 minutes
    enabled,
  });
}

// ============================================================================
// Summary Hook
// ============================================================================

/**
 * Hook to fetch only the usage summary (for popup/quick view)
 *
 * @returns TanStack Query result with summary data
 *
 * @example
 * const { data: summary, isLoading } = useUsageSummary();
 * if (summary) {
 *   console.log(`This month: ${summary.thisMonth.minutesUsed} minutes used`);
 * }
 */
export function useUsageSummary() {
  return useQuery<UsageSummary>({
    queryKey: usageHistoryKeys.summary(),
    queryFn: async () => {
      // Fetch with minimal limit since we only need summary
      const response = await getUsageHistory({ limit: 1 });
      return response.summary;
    },
    staleTime: 60 * 1000, // 1 minute
    gcTime: 5 * 60 * 1000, // 5 minutes
  });
}
