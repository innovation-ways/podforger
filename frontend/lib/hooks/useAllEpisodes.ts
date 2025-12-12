/**
 * Hook to fetch all episodes across all user podcasts
 * Uses the backend's GET /episodes endpoint which returns episodes with podcast info
 */

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { EPISODE_ENDPOINTS } from '@/lib/api/endpoints';
import type { EpisodeStatus } from '@/lib/types/episode';

export interface AllEpisodesFilters {
  status?: EpisodeStatus | 'all';
  sortBy?: 'date_desc' | 'date_asc';
  excludeFailed?: boolean;
  page?: number;
  perPage?: number;
}

export interface EpisodeWithPodcast {
  episodeId: number;
  podcastId: number;
  podcastTitle: string;
  podcastCoverUrl: string | null;
  episodeNumber: number;
  title: string | null;
  description: string | null;
  status: string;
  displayStatus: string;
  statusIcon: string | null;
  statusColor: string | null;
  audioFilePath: string | null;
  audioFileUrl: string | null;
  audioDurationSeconds: number | null;
  totalCostUsd: number;
  createdDate: string | null;
  completedDate: string | null;
  publishedDate: string | null;
  isPublic: boolean;
  publishedAt: string | null;
}

interface EpisodeFilteredListResponse {
  total: number;
  page: number;
  perPage: number;
  items: EpisodeWithPodcast[];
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
 * Uses the backend's GET /episodes endpoint which already includes podcast info
 * Excludes failed episodes by default (as per user requirement)
 */
export function useAllEpisodes(filters?: AllEpisodesFilters): AllEpisodesResult {
  const {
    excludeFailed = true,
    status = 'all',
    sortBy = 'date_desc',
    page = 1,
    perPage = 100 // Get more episodes in a single request
  } = filters || {};

  // Build query params
  const queryParams = new URLSearchParams();
  queryParams.set('page', page.toString());
  queryParams.set('per_page', perPage.toString());

  // Only add status filter if not 'all'
  if (status && status !== 'all') {
    queryParams.set('status', status);
  }

  const queryKey = ['all-episodes', page, perPage, status];

  const episodesQuery = useQuery({
    queryKey,
    queryFn: async () => {
      const url = `${EPISODE_ENDPOINTS.LIST_ALL}?${queryParams.toString()}`;
      const response = await apiClient<EpisodeFilteredListResponse>(url);

      // Transform response to add audioFileUrl
      const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
      const items = (response.items || []).map((episode) => ({
        ...episode,
        audioFileUrl: episode.audioFilePath
          ? `${apiBaseUrl}/episodes/${episode.episodeId}/audio`
          : null,
      }));

      return {
        ...response,
        items,
      };
    },
    staleTime: 1000 * 30, // 30 seconds
  });

  // Apply client-side filters
  let filteredEpisodes = episodesQuery.data?.items || [];

  // Exclude failed episodes if requested
  if (excludeFailed) {
    filteredEpisodes = filteredEpisodes.filter((ep) => ep.status !== 'failed');
  }

  // Sort episodes (backend returns date_desc by default, but we can re-sort if needed)
  if (sortBy === 'date_desc') {
    filteredEpisodes.sort(
      (a, b) => new Date(b.createdDate || 0).getTime() - new Date(a.createdDate || 0).getTime()
    );
  } else if (sortBy === 'date_asc') {
    filteredEpisodes.sort(
      (a, b) => new Date(a.createdDate || 0).getTime() - new Date(b.createdDate || 0).getTime()
    );
  }

  return {
    episodes: filteredEpisodes,
    totalEpisodes: episodesQuery.data?.total || 0,
    isLoading: episodesQuery.isLoading,
    error: episodesQuery.error as Error | null,
    refetch: () => episodesQuery.refetch(),
  };
}
