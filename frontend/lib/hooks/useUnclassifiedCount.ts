/**
 * React Query hook for unclassified article count
 *
 * Fetches the count of unclassified articles for a given podcast.
 * Used to show badges/counters in the UI indicating how many articles
 * need classification before episode generation can proceed.
 */

import { useQuery, type UseQueryResult } from '@tanstack/react-query';
import { articlesApi, type UnclassifiedCountResponse } from '@/lib/api/articles';

export interface UseUnclassifiedCountOptions {
  /**
   * Podcast ID to check unclassified articles for
   */
  podcastId: number;

  /**
   * Whether to enable automatic refetching
   * @default true
   */
  enabled?: boolean;

  /**
   * Refetch interval in milliseconds
   * @default 30000 (30 seconds)
   */
  refetchInterval?: number;
}

export interface UseUnclassifiedCountReturn {
  /**
   * Unclassified article count (convenience accessor)
   */
  count: number | undefined;

  /**
   * Query loading state
   */
  isLoading: boolean;

  /**
   * Query error state
   */
  error: Error | null;

  /**
   * Full query data
   */
  data: UnclassifiedCountResponse | undefined;

  /**
   * Refetch function
   */
  refetch: UseQueryResult<UnclassifiedCountResponse, Error>['refetch'];
}

/**
 * Hook to fetch unclassified article count for a podcast
 *
 * @param options - Hook options with podcastId
 * @returns Query result with count data and loading/error states
 *
 * @example
 * ```typescript
 * function MyComponent({ podcastId }: { podcastId: number }) {
 *   const { count, isLoading, error } = useUnclassifiedCount({ podcastId });
 *
 *   if (isLoading) return <span>Loading...</span>;
 *   if (error) return <span>Error: {error.message}</span>;
 *
 *   return <span>{count} unclassified articles</span>;
 * }
 * ```
 */
export function useUnclassifiedCount(
  options: UseUnclassifiedCountOptions
): UseUnclassifiedCountReturn {
  const {
    podcastId,
    enabled = true,
    refetchInterval = 30000, // Default: refetch every 30 seconds
  } = options;

  const query = useQuery({
    queryKey: ['articles', 'unclassified-count', podcastId],
    queryFn: async () => {
      return await articlesApi.getUnclassifiedCount({
        podcastId // ✅ camelCase parameter
      });
    },
    enabled: enabled && !!podcastId && podcastId > 0,
    refetchInterval,
    staleTime: 15000, // Consider data stale after 15 seconds
    retry: 3,
    retryDelay: (attemptIndex: number) => Math.min(1000 * 2 ** attemptIndex, 30000),
  });

  return {
    count: query.data?.count,
    isLoading: query.isLoading,
    error: query.error,
    data: query.data,
    refetch: query.refetch,
  };
}
