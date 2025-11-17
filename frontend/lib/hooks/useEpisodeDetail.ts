/**
 * React Query hook for fetching episode details
 */

import { useQuery, type UseQueryResult } from '@tanstack/react-query';
import { getEpisodeDetail } from '@/lib/api/episodes';
import { isEpisodeInProgress, type EpisodeDetailResponse, type EpisodeStatus } from '@/lib/types/episode';

export interface UseEpisodeDetailOptions {
  /**
   * Enable polling for in-progress episodes
   * @default true
   */
  enablePolling?: boolean;

  /**
   * Polling interval in milliseconds
   * @default 5000 (5 seconds)
   */
  pollingInterval?: number;

  /**
   * Enable background polling when tab is not visible
   * @default false (saves resources)
   */
  pollInBackground?: boolean;
}

/**
 * Hook to fetch and poll episode details
 *
 * Features:
 * - Automatic polling for in-progress episodes
 * - Respects Visibility API (pauses polling when tab not visible)
 * - Configurable polling interval
 * - Type-safe episode data
 *
 * @param episodeId - Episode ID to fetch
 * @param options - Query options
 * @returns React Query result with episode data
 *
 * @example
 * ```tsx
 * const { data: episode, isLoading, error } = useEpisodeDetail(episodeId);
 *
 * if (isLoading) return <LoadingSpinner />;
 * if (error) return <ErrorMessage error={error} />;
 * if (!episode) return <NotFound />;
 *
 * return <EpisodeDetail episode={episode} />;
 * ```
 */
export function useEpisodeDetail(
  episodeId: number,
  options: UseEpisodeDetailOptions = {}
): UseQueryResult<EpisodeDetailResponse, Error> {
  const {
    enablePolling = true,
    pollingInterval = 5000,
    pollInBackground = false,
  } = options;

  return useQuery({
    queryKey: ['episode', episodeId],
    queryFn: () => getEpisodeDetail(episodeId),

    // Polling configuration
    refetchInterval: (query) => {
      // Only poll if polling is enabled
      if (!enablePolling) return false;

      // Access the actual data from the query state
      const data = query.state.data;

      // Only poll if episode is in progress
      if (!data?.status) return false;

      const status = data.status as EpisodeStatus;
      if (!isEpisodeInProgress(status)) {
        return false; // Stop polling when episode is complete/failed
      }

      return pollingInterval;
    },

    // Respect Visibility API (pause polling when tab is not visible)
    refetchIntervalInBackground: pollInBackground,

    // Keep data fresh
    staleTime: 30000, // Consider data stale after 30 seconds

    // Retry failed requests
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),

    // Enable query
    enabled: Boolean(episodeId),
  });
}
