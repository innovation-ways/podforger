/**
 * Public Podcasts Hooks
 * F083: Public Library Subscriptions
 * F091: Landing page podcasts with fixed URL path
 *
 * React Query hooks for fetching public podcasts and episodes
 */

'use client';

import { useQuery } from '@tanstack/react-query';
import {
  listPublicPodcasts,
  getPublicPodcast,
  listPublicPodcastEpisodes,
  getPublicEpisodeDetail,
  getLandingPagePodcasts,
} from '@/lib/api/public-podcasts';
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


// =============================================================================
// F083: Public Podcast Episodes Hooks
// =============================================================================

/**
 * Query key factory for public podcast episodes
 */
export const publicEpisodeKeys = {
  all: ['public-episodes'] as const,
  lists: () => [...publicEpisodeKeys.all, 'list'] as const,
  list: (podcastId: number, params?: { limit?: number; offset?: number }) =>
    [...publicEpisodeKeys.lists(), podcastId, params] as const,
  details: () => [...publicEpisodeKeys.all, 'detail'] as const,
  detail: (podcastId: number, episodeId: number) =>
    [...publicEpisodeKeys.details(), podcastId, episodeId] as const,
};

/**
 * Hook to fetch published episodes for a public podcast
 *
 * @param podcastId - The public podcast ID
 * @param params - Pagination parameters
 * @returns Query result with published episodes
 *
 * @example
 * const { data, isLoading } = usePublicPodcastEpisodes(123);
 */
export function usePublicPodcastEpisodes(
  podcastId: number,
  params: { limit?: number; offset?: number } = {}
) {
  return useQuery({
    queryKey: publicEpisodeKeys.list(podcastId, params),
    queryFn: () => listPublicPodcastEpisodes(podcastId, params),
    enabled: podcastId > 0,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/**
 * Hook to fetch a single published episode detail
 *
 * @param podcastId - The public podcast ID
 * @param episodeId - The episode ID
 * @returns Query result with episode details including segments and topics
 *
 * @example
 * const { data } = usePublicEpisodeDetail(123, 456);
 */
export function usePublicEpisodeDetail(podcastId: number, episodeId: number) {
  return useQuery({
    queryKey: publicEpisodeKeys.detail(podcastId, episodeId),
    queryFn: () => getPublicEpisodeDetail(podcastId, episodeId),
    enabled: podcastId > 0 && episodeId > 0,
    staleTime: 5 * 60 * 1000,
  });
}


// =============================================================================
// F091: Landing Page Podcasts Hook
// =============================================================================

/**
 * Query key factory for landing page podcasts
 */
export const landingPageKeys = {
  all: ['landing-page-podcasts'] as const,
};

/**
 * Hook to fetch podcasts for the landing page
 *
 * Fetches podcasts marked as landing_page_eligible with their latest episodes.
 * This is a public endpoint that doesn't require authentication.
 *
 * @returns Query result with landing page podcasts
 *
 * @example
 * const { data, isLoading } = useLandingPagePodcasts();
 */
export function useLandingPagePodcasts() {
  return useQuery({
    queryKey: landingPageKeys.all,
    queryFn: getLandingPagePodcasts,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}
