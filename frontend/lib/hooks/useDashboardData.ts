import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';

export interface DashboardData {
  episodes: DashboardRecentEpisode[];
  total: number;
  hasPodcasts: boolean;
  isLoading: boolean;
  error: Error | null;
  refetch: () => void;
}

interface DashboardRecentEpisode {
  episodeId: number;
  title: string | null;
  createdDate: string;
  podcastId: number;
  podcastTitle: string;
}

interface UserDashboardResponse {
  total_podcasts: number;
  public_podcasts: number;
  total_episodes: number;
  recent_episodes: DashboardRecentEpisode[];
}

/**
 * Hook to fetch dashboard data from user dashboard endpoint.
 *
 * Fetches from /api/v1/users/me/dashboard which returns:
 * - totalPodcasts: Total number of user's podcasts
 * - publicPodcasts: Number of public podcasts
 * - totalEpisodes: Total number of episodes
 * - recentEpisodes: Array of recent episodes with podcast information
 */
export function useDashboardData(): DashboardData {
  const dashboardQuery = useQuery({
    queryKey: ['dashboard', 'user'],
    queryFn: async () => {
      const response = await apiClient<UserDashboardResponse>('/users/me/dashboard');
      return response;
    },
    staleTime: 30000, // 30 seconds
    gcTime: 300000, // 5 minutes (formerly cacheTime in React Query v4)
  });

  return {
    episodes: dashboardQuery.data?.recent_episodes || [],
    total: dashboardQuery.data?.total_episodes || 0,
    hasPodcasts: (dashboardQuery.data?.total_podcasts || 0) > 0,
    isLoading: dashboardQuery.isLoading,
    error: dashboardQuery.error as Error | null,
    refetch: () => {
      dashboardQuery.refetch();
    },
  };
}
