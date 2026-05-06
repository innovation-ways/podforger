import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api/client";

export interface DashboardData {
  user: {
    user_id: number;
    name: string;
    email: string;
  };
  usage: {
    hours_used: number;
    hours_limit: number;
    percentage: number;
  };
  next_scheduled_episode: {
    episode_id: number;
    podcast_title: string;
    episode_title: string;
    scheduled_time: string;
    casters: {
      caster_id: number;
      name: string;
      avatar_url: string;
    }[];
    has_special_guests: boolean;
  } | null;
  recent_episodes: {
    episode_id: number;
    title: string;
    episode_number: number;
    thumbnail_url: string;
    status: "published" | "draft" | "generating" | "processing";
    duration_seconds: number;
    created_at: string;
  }[];
  podcast_count: number;
  total_episodes: number;
}

export function useDashboardData() {
  return useQuery({
    queryKey: ["dashboard"],
    queryFn: () => apiClient<DashboardData>("/users/dashboard"),
    staleTime: 1 * 60 * 1000, // 1 minute
    refetchOnWindowFocus: true,
  });
}

// Convenience hooks for individual sections
export function useNextScheduledEpisode() {
  const { data, ...rest } = useDashboardData();
  return {
    data: data?.next_scheduled_episode,
    ...rest,
  };
}

export function useRecentEpisodes(options?: { limit?: number }) {
  const { data, ...rest } = useDashboardData();
  const episodes = data?.recent_episodes || [];

  return {
    data: options?.limit ? episodes.slice(0, options.limit) : episodes,
    ...rest,
  };
}
