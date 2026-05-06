/**
 * React Query hook for fetching adjacent episodes (prev/next) for navigation
 */

import { useQuery, type UseQueryResult } from '@tanstack/react-query';
import { getAdjacentEpisodes } from '@/lib/api/episodes';
import type { AdjacentEpisodesResponse } from '@/lib/types/episode';

/**
 * Hook to fetch adjacent (previous and next) completed episodes
 *
 * Used for episode navigation in the Episode Detail page.
 * Returns the previous completed episode (highest episode_number < current)
 * and next completed episode (lowest episode_number > current) within the same podcast.
 *
 * @param episodeId - Episode ID to find adjacent episodes for
 * @returns React Query result with adjacent episodes data
 *
 * @example
 * ```tsx
 * const { data: adjacentEpisodes } = useAdjacentEpisodes(episodeId);
 *
 * // Navigate to previous episode
 * if (adjacentEpisodes?.previous) {
 *   router.push(`/podcasts/${podcastId}/episodes/${adjacentEpisodes.previous.episodeId}`);
 * }
 * ```
 */
export function useAdjacentEpisodes(
  episodeId: number
): UseQueryResult<AdjacentEpisodesResponse, Error> {
  return useQuery({
    queryKey: ['episode', episodeId, 'adjacent'],
    queryFn: () => getAdjacentEpisodes(episodeId),

    // Cache for longer since adjacent episodes rarely change
    staleTime: 5 * 60 * 1000, // 5 minutes

    // Enable query only when episodeId is valid
    enabled: Boolean(episodeId && episodeId > 0),

    // Retry on failure
    retry: 2,
    retryDelay: 1000,
  });
}
