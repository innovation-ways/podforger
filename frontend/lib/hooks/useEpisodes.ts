/**
 * React Query hooks for Episode Management
 * Handles episode data fetching, mutations, and cache management
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { apiClient } from '@/lib/api/client';
import { EPISODE_ENDPOINTS } from '@/lib/api/endpoints';
import {
  EpisodeListItem,
  EpisodeDetail,
  EpisodeGenerateRequest,
  EpisodeGenerateResponse,
  EpisodeRetryResponse,
  EpisodeFilters,
} from '@/lib/types/episode';

/**
 * Fetch all episodes for a podcast with optional filtering
 */
export function useEpisodes(podcastId: number | undefined, filters?: EpisodeFilters) {
  return useQuery({
    queryKey: ['episodes', podcastId, filters],
    queryFn: async () => {
      if (!podcastId) return [];

      const params = new URLSearchParams();
      if (filters?.status && filters.status !== 'all') {
        params.append('status', filters.status);
      }
      if (filters?.sortBy) {
        params.append('sort', filters.sortBy);
      }

      const endpoint = params.toString()
        ? `${EPISODE_ENDPOINTS.LIST(podcastId)}?${params}`
        : EPISODE_ENDPOINTS.LIST(podcastId);

      return apiClient<EpisodeListItem[]>(endpoint);
    },
    enabled: !!podcastId,
    staleTime: 1000 * 30, // Cache for 30 seconds (shorter for episodes that may be generating)
  });
}

/**
 * Fetch single episode detail by ID
 */
export function useEpisode(episodeId: number | undefined) {
  return useQuery({
    queryKey: ['episodes', episodeId],
    queryFn: async () => {
      if (!episodeId) return null;

      return apiClient<EpisodeDetail>(EPISODE_ENDPOINTS.DETAIL(episodeId));
    },
    enabled: !!episodeId,
    staleTime: 1000 * 30,
  });
}

/**
 * Fetch episode generation status (for polling)
 */
export function useEpisodeStatus(episodeId: number | undefined) {
  return useQuery({
    queryKey: ['episodes', episodeId, 'status'],
    queryFn: async () => {
      if (!episodeId) return null;

      return apiClient<{ episode_id: number; status: string; progress_percentage: number }>(
        EPISODE_ENDPOINTS.STATUS(episodeId)
      );
    },
    enabled: !!episodeId,
    refetchInterval: 5000, // Poll every 5 seconds
    staleTime: 0, // Always refetch for status
  });
}

/**
 * Generate new episode
 */
export function useGenerateEpisode() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: EpisodeGenerateRequest) => {
      return apiClient<EpisodeGenerateResponse>(EPISODE_ENDPOINTS.GENERATE, {
        method: 'POST',
        body: JSON.stringify(data),
      });
    },
    onSuccess: (response, variables) => {
      // Invalidate episodes list for this podcast
      queryClient.invalidateQueries({ queryKey: ['episodes', variables.podcast_id] });

      toast.success('Episode generation started!', {
        description: 'The episode is being generated in the background.',
      });
    },
    onError: (error: Error) => {
      toast.error(`Failed to generate episode: ${error.message}`);
    },
  });
}

/**
 * Retry failed episode
 */
export function useRetryEpisode() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (episodeId: number) => {
      return apiClient<EpisodeRetryResponse>(EPISODE_ENDPOINTS.RETRY(episodeId), {
        method: 'POST',
      });
    },
    onSuccess: (_, episodeId) => {
      queryClient.invalidateQueries({ queryKey: ['episodes', episodeId] });
      queryClient.invalidateQueries({ queryKey: ['episodes'] });

      toast.success('Episode retry started');
    },
    onError: (error: Error) => {
      toast.error(`Failed to retry episode: ${error.message}`);
    },
  });
}

/**
 * Delete episode
 */
export function useDeleteEpisode() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (episodeId: number) => {
      return apiClient<void>(EPISODE_ENDPOINTS.DELETE(episodeId), {
        method: 'DELETE',
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['episodes'] });

      toast.success('Episode deleted successfully');
    },
    onError: (error: Error) => {
      toast.error(`Failed to delete episode: ${error.message}`);
    },
  });
}

/**
 * Get episode download URL
 */
export function useEpisodeDownloadUrl(episodeId: number | undefined) {
  return useQuery({
    queryKey: ['episodes', episodeId, 'download'],
    queryFn: async () => {
      if (!episodeId) return null;

      return apiClient<{ download_url: string }>(EPISODE_ENDPOINTS.DOWNLOAD(episodeId));
    },
    enabled: false, // Only fetch when explicitly requested
  });
}

/**
 * Get episode statistics
 */
export function useEpisodeStatistics(episodeId: number | undefined) {
  return useQuery({
    queryKey: ['episodes', episodeId, 'statistics'],
    queryFn: async () => {
      if (!episodeId) return null;

      return apiClient<{
        total_plays: number;
        total_downloads: number;
        average_listen_duration: number;
      }>(EPISODE_ENDPOINTS.STATISTICS(episodeId));
    },
    enabled: !!episodeId,
    staleTime: 1000 * 60 * 5, // Cache for 5 minutes
  });
}
