import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';

export interface RecentEpisode {
  episode_id: number;
  podcast_id: number;
  podcast_title: string;
  podcast_cover_url: string | null;
  episode_number: number;
  title: string;
  description: string;
  status: string;
  display_status: string;
  status_icon: string | null;
  status_color: string | null;
  audio_file_path: string | null;
  audio_duration_seconds: number | null;
  total_cost_usd: number;
  created_date: string;
  completed_date: string | null;
  published_date: string | null;
}

export interface DashboardData {
  episodes: RecentEpisode[];
  total: number;
  hasPodcasts: boolean;
  isLoading: boolean;
  error: Error | null;
  refetch: () => void;
}

/**
 * Hook to fetch dashboard data from F056 API endpoints.
 *
 * Fetches:
 * - Recent episodes from /api/v1/episodes/recent
 * - Podcast count from /api/v1/podcasts/count
 *
 * Returns enriched episode data with podcast information and status mappings.
 */
export function useDashboardData(): DashboardData {
  // Fetch recent episodes
  const episodesQuery = useQuery({
    queryKey: ['episodes', 'recent'],
    queryFn: async () => {
      const response = await apiClient<{ total: number; items: RecentEpisode[] }>(
        '/episodes/recent?limit=5'
      );
      return response;
    },
    staleTime: 30000, // 30 seconds
    gcTime: 300000, // 5 minutes (formerly cacheTime in React Query v4)
  });

  // Fetch podcast count
  const podcastCountQuery = useQuery({
    queryKey: ['podcasts', 'count'],
    queryFn: async () => {
      const response = await apiClient<{ count: number; has_podcasts: boolean }>(
        '/podcasts/count'
      );
      return response;
    },
    staleTime: 300000, // 5 minutes
    gcTime: 600000, // 10 minutes (formerly cacheTime in React Query v4)
  });

  return {
    episodes: episodesQuery.data?.items || [],
    total: episodesQuery.data?.total || 0,
    hasPodcasts: podcastCountQuery.data?.has_podcasts || false,
    isLoading: episodesQuery.isLoading || podcastCountQuery.isLoading,
    error: (episodesQuery.error || podcastCountQuery.error) as Error | null,
    refetch: () => {
      episodesQuery.refetch();
      podcastCountQuery.refetch();
    },
  };
}
