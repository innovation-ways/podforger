/**
 * React Query hook for fetching episode casters
 */

import { useQuery, type UseQueryResult } from '@tanstack/react-query';
import { getEpisodeCasters } from '@/lib/api/episodes';
import type { EpisodeCastersResponse, CasterInfo } from '@/lib/types/episode';

/**
 * Hook to fetch all casters participating in an episode's segments
 *
 * Returns a map of caster ID to caster details for efficient lookup
 * when rendering segment information with caster avatars and details.
 *
 * @param episodeId - Episode ID to fetch casters for
 * @returns React Query result with casters map
 *
 * @example
 * ```tsx
 * const { data: castersData } = useEpisodeCasters(episodeId);
 *
 * // Get caster info for a segment
 * const caster = castersData?.casters[casterId];
 * if (caster) {
 *   return <CasterAvatar src={caster.avatarUrl} name={caster.casterName} />;
 * }
 * ```
 */
export function useEpisodeCasters(
  episodeId: number
): UseQueryResult<EpisodeCastersResponse, Error> {
  return useQuery({
    queryKey: ['episode', episodeId, 'casters'],
    queryFn: () => getEpisodeCasters(episodeId),

    // Cache for longer since caster info rarely changes
    staleTime: 10 * 60 * 1000, // 10 minutes

    // Enable query only when episodeId is valid
    enabled: Boolean(episodeId && episodeId > 0),

    // Retry on failure
    retry: 2,
    retryDelay: 1000,
  });
}

/**
 * Helper function to get caster info by ID from the casters response
 */
export function getCasterById(
  castersData: EpisodeCastersResponse | undefined,
  casterId: number
): CasterInfo | undefined {
  if (!castersData?.casters) return undefined;
  return castersData.casters[String(casterId)];
}

/**
 * Helper function to get multiple casters by IDs
 */
export function getCastersByIds(
  castersData: EpisodeCastersResponse | undefined,
  casterIds: number[]
): CasterInfo[] {
  if (!castersData?.casters || !casterIds) return [];
  return casterIds
    .map((id) => castersData.casters[String(id)])
    .filter((caster): caster is CasterInfo => caster !== undefined);
}
