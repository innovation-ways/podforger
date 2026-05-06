import { DashboardData } from "@/lib/hooks/use-dashboard-data";

export const MOCK_DASHBOARD_DATA: DashboardData = {
  user: {
    user_id: 1,
    name: "Alex Johnson",
    email: "alex@example.com",
  },
  usage: {
    hours_used: 6,
    hours_limit: 10,
    percentage: 60,
  },
  next_scheduled_episode: {
    episode_id: 42,
    podcast_title: "Tech News Daily",
    episode_title: "The Future of AI in Creative Industries",
    scheduled_time: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(), // Tomorrow
    casters: [
      {
        caster_id: 1,
        name: "Alex",
        avatar_url: "/images/avatars/alex.jpg",
      },
      {
        caster_id: 2,
        name: "Sam",
        avatar_url: "/images/avatars/sam.jpg",
      },
      {
        caster_id: 3,
        name: "Jordan",
        avatar_url: "/images/avatars/jordan.jpg",
      },
      {
        caster_id: 4,
        name: "Taylor",
        avatar_url: "/images/avatars/taylor.jpg",
      },
    ],
    has_special_guests: true,
  },
  recent_episodes: [
    {
      episode_id: 41,
      title: "The AI Revolution",
      episode_number: 1,
      thumbnail_url: "/images/episodes/ai-revolution.jpg",
      status: "published",
      duration_seconds: 754, // 12:34
      created_at: new Date(Date.now() - 1 * 24 * 60 * 60 * 1000).toISOString(), // 1 day ago
    },
    {
      episode_id: 40,
      title: "AI and Ethics",
      episode_number: 2,
      thumbnail_url: "/images/episodes/ai-ethics.jpg",
      status: "draft",
      duration_seconds: 902, // 15:02
      created_at: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toISOString(),
    },
    {
      episode_id: 39,
      title: "AI in Healthcare",
      episode_number: 3,
      thumbnail_url: "/images/episodes/ai-healthcare.jpg",
      status: "published",
      duration_seconds: 1101, // 18:21
      created_at: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString(),
    },
    {
      episode_id: 38,
      title: "AI in Education",
      episode_number: 4,
      thumbnail_url: "/images/episodes/ai-education.jpg",
      status: "generating",
      duration_seconds: 0, // Not yet generated
      created_at: new Date(Date.now() - 4 * 24 * 60 * 60 * 1000).toISOString(),
    },
    {
      episode_id: 37,
      title: "AI in Finance",
      episode_number: 5,
      thumbnail_url: "/images/episodes/ai-finance.jpg",
      status: "processing",
      duration_seconds: 0,
      created_at: new Date(Date.now() - 5 * 24 * 60 * 60 * 1000).toISOString(),
    },
  ],
  podcast_count: 3,
  total_episodes: 15,
};

// Mock hook using static data
export function useMockDashboardData() {
  return {
    data: MOCK_DASHBOARD_DATA,
    isLoading: false,
    error: null,
    refetch: () => Promise.resolve({ data: MOCK_DASHBOARD_DATA }),
  };
}
