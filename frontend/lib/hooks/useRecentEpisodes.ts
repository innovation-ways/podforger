/**
 * Hook to fetch recent episodes with full data for audio playback
 *
 * F070: NextAuth.js Migration
 * Uses useSession() for authentication status instead of localStorage.
 */

'use client';

import { useQuery } from '@tanstack/react-query';
import { useSession } from 'next-auth/react';
import { apiClient } from '@/lib/api/client';
import type { RecentEpisodeItem, RecentEpisodesResponse } from '@/lib/types/episode';

export interface RecentEpisodeWithAudio extends RecentEpisodeItem {
  audioFileUrl: string | null;
}

export interface UseRecentEpisodesResult {
  episodes: RecentEpisodeWithAudio[];
  total: number;
  isLoading: boolean;
  error: Error | null;
  refetch: () => void;
}

/**
 * Fetch recent episodes with audio URLs
 * @param limit - Number of episodes to fetch (default: 10)
 */
export function useRecentEpisodes(limit: number = 10): UseRecentEpisodesResult {
  // Use NextAuth session to determine if we should make the request (F070)
  const { status } = useSession();
  const isAuthenticated = status === 'authenticated';

  const query = useQuery({
    queryKey: ['episodes', 'recent', limit],
    queryFn: async () => {
      const response = await apiClient<RecentEpisodesResponse>(
        `/episodes/recent?limit=${limit}`
      );
      return response;
    },
    staleTime: 30000, // 30 seconds
    gcTime: 300000, // 5 minutes
    enabled: isAuthenticated, // Only run query when authenticated (F070)
    retry: (failureCount, error) => {
      // Don't retry on 401/403 auth errors
      if (error instanceof Error && error.message.includes('Unauthorized')) {
        return false;
      }
      return failureCount < 3;
    },
  });

  // Transform episodes to include audio URL
  const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
  const episodes: RecentEpisodeWithAudio[] = (query.data?.items || []).map((episode) => ({
    ...episode,
    audioFileUrl: episode.audioFilePath
      ? `${apiBaseUrl}/episodes/${episode.episodeId}/audio`
      : null,
  }));

  return {
    episodes,
    total: query.data?.total || 0,
    isLoading: query.isLoading,
    error: query.error as Error | null,
    refetch: () => query.refetch(),
  };
}
