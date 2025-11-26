/**
 * Hook to fetch all episodes across all user podcasts
 * Aggregates episodes from all podcasts and provides filtering
 */

import { useQueries, useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { PODCAST_ENDPOINTS, EPISODE_ENDPOINTS } from '@/lib/api/endpoints';
import type { Podcast } from '@/lib/types/wizard';
import type { EpisodeListItem, EpisodeListResponse, EpisodeStatus } from '@/lib/types/episode';

export interface AllEpisodesFilters {
  status?: EpisodeStatus | 'all';
  sortBy?: 'date_desc' | 'date_asc';
  excludeFailed?: boolean;
}

export interface EpisodeWithPodcast extends EpisodeListItem {
  podcastTitle: string;
  podcastCoverUrl: string | null;
  audioFileUrl: string | null;
}

export interface AllEpisodesResult {
  episodes: EpisodeWithPodcast[];
  totalEpisodes: number;
  isLoading: boolean;
  error: Error | null;
  refetch: () => void;
}

/**
 * Fetch all episodes across all user podcasts
 * Excludes failed episodes by default (as per user requirement)
 */
export function useAllEpisodes(filters?: AllEpisodesFilters): AllEpisodesResult {
  const { excludeFailed = true, status = 'all', sortBy = 'date_desc' } = filters || {};

  // First, fetch all user podcasts
  const podcastsQuery = useQuery({
    queryKey: ['podcasts'],
    queryFn: async () => {
      const response = await apiClient<{ items: Podcast[] }>(PODCAST_ENDPOINTS.LIST);
      return response.items;
    },
    staleTime: 1000 * 60 * 5, // 5 minutes
  });

  // Then, fetch episodes for each podcast in parallel
  const episodeQueries = useQueries({
    queries: (podcastsQuery.data || []).map((podcast) => ({
      queryKey: ['episodes', podcast.podcastId],
      queryFn: async () => {
        const response = await apiClient<EpisodeListResponse>(
          EPISODE_ENDPOINTS.LIST(podcast.podcastId)
        );
        // Attach podcast info to each episode
        // Note: audioFilePath from DB is a file:// URI, so we construct the API streaming URL
        const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
        return (response.items || []).map((episode) => ({
          ...episode,
          podcastTitle: podcast.title,
          podcastCoverUrl: podcast.coverImageUrl || null,
          audioFileUrl: episode.audioFilePath
            ? `${apiBaseUrl}/episodes/${episode.episodeId}/audio`
            : null,
        }));
      },
      enabled: !!podcastsQuery.data,
      staleTime: 1000 * 30, // 30 seconds for episodes
    })),
  });

  // Aggregate all episodes
  const allEpisodes = episodeQueries
    .filter((q) => q.data)
    .flatMap((q) => q.data as EpisodeWithPodcast[]);

  // Apply filters
  let filteredEpisodes = allEpisodes;

  // Exclude failed episodes if requested
  if (excludeFailed) {
    filteredEpisodes = filteredEpisodes.filter((ep) => ep.status !== 'failed');
  }

  // Filter by specific status
  if (status && status !== 'all') {
    filteredEpisodes = filteredEpisodes.filter((ep) => ep.status === status);
  }

  // Sort episodes
  if (sortBy === 'date_desc') {
    filteredEpisodes.sort(
      (a, b) => new Date(b.createdDate || 0).getTime() - new Date(a.createdDate || 0).getTime()
    );
  } else if (sortBy === 'date_asc') {
    filteredEpisodes.sort(
      (a, b) => new Date(a.createdDate || 0).getTime() - new Date(b.createdDate || 0).getTime()
    );
  }

  const isLoading = podcastsQuery.isLoading || episodeQueries.some((q) => q.isLoading);
  const error =
    podcastsQuery.error ||
    (episodeQueries.find((q) => q.error)?.error as Error | null);

  const refetch = () => {
    podcastsQuery.refetch();
    episodeQueries.forEach((q) => q.refetch());
  };

  return {
    episodes: filteredEpisodes,
    totalEpisodes: filteredEpisodes.length,
    isLoading,
    error,
    refetch,
  };
}
