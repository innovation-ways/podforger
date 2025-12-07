/**
 * Public Podcasts Hooks
 * F083: Public Library Subscriptions
 *
 * React Query hooks for fetching public podcasts
 */

'use client';

import { useQuery } from '@tanstack/react-query';
import { listPublicPodcasts, getPublicPodcast } from '@/lib/api/public-podcasts';
import type { PublicPodcastListParams } from '@/src/types/api/public-podcasts.generated';

/**
 * Query key factory for public podcasts
 */
export const publicPodcastKeys = {
  all: ['public-podcasts'] as const,
  lists: () => [...publicPodcastKeys.all, 'list'] as const,
  list: (params: PublicPodcastListParams) =>
    [...publicPodcastKeys.lists(), params] as const,
  details: () => [...publicPodcastKeys.all, 'detail'] as const,
  detail: (id: number) => [...publicPodcastKeys.details(), id] as const,
};

/**
 * Hook to fetch public podcasts with optional filtering
 *
 * @param params - Query parameters for filtering
 * @returns Query result with public podcasts
 *
 * @example
 * const { data, isLoading } = usePublicPodcasts({ search: 'tech' });
 */
export function usePublicPodcasts(params: PublicPodcastListParams = {}) {
  return useQuery({
    queryKey: publicPodcastKeys.list(params),
    queryFn: () => listPublicPodcasts(params),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Hook to fetch a single public podcast by ID
 *
 * @param podcastId - The podcast ID
 * @returns Query result with podcast details
 *
 * @example
 * const { data } = usePublicPodcast(123);
 */
export function usePublicPodcast(podcastId: number) {
  return useQuery({
    queryKey: publicPodcastKeys.detail(podcastId),
    queryFn: () => getPublicPodcast(podcastId),
    enabled: podcastId > 0,
    staleTime: 5 * 60 * 1000,
  });
}
