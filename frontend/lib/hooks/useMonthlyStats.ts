import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';

/**
 * Response from GET /api/v1/users/me/monthly-stats
 */
export interface MonthlyStats {
  episodesCount: number;
  totalMinutes: number;
  activePodcasts: number;
  periodStart: string;
  periodEnd: string;
}

/**
 * Return type for useMonthlyStats hook
 */
export interface UseMonthlyStatsResult {
  data: MonthlyStats | undefined;
  isLoading: boolean;
  error: Error | null;
  refetch: () => void;
}

/**
 * Hook to fetch monthly statistics for the dashboard sidebar.
 *
 * Fetches from /api/v1/users/me/monthly-stats which returns:
 * - episodesCount: Number of completed episodes this month
 * - totalMinutes: Total audio duration in minutes
 * - activePodcasts: Podcasts with at least one completed episode this month
 * - periodStart: First day of current month (UTC)
 * - periodEnd: Current timestamp (UTC)
 *
 * Uses a 60-second stale time since stats don't change frequently.
 */
export function useMonthlyStats(): UseMonthlyStatsResult {
  const query = useQuery({
    queryKey: ['dashboard', 'monthly-stats'],
    queryFn: async () => {
      const response = await apiClient<MonthlyStats>('/users/me/monthly-stats');
      return response;
    },
    staleTime: 60000, // 1 minute (stats don't change frequently)
    gcTime: 300000, // 5 minutes cache
    retry: 1, // Only retry once on failure
  });

  return {
    data: query.data,
    isLoading: query.isLoading,
    error: query.error as Error | null,
    refetch: () => {
      query.refetch();
    },
  };
}
