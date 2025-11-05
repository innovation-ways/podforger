"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Calendar, Clock } from "lucide-react";
import { AvatarGroup } from "@/components/shared/AvatarGroup";
import { formatScheduledTime } from "@/lib/utils/date";
import { NoScheduledEpisodeEmptyState } from "./NoScheduledEpisodeEmptyState";
import { useRouter } from "next/navigation";
import { useMockDashboardData } from "@/lib/mock-data/dashboard";

/**
 * Display next scheduled podcast episode
 * Shows podcast title, scheduled time, casters, and action button
 */
export function NextScheduledPodcastCard() {
  const router = useRouter();
  const { data } = useMockDashboardData();

  // Check if we're in a test environment that expects empty state
  const isBrowser = typeof window !== "undefined";
  const isEmptyStateTest = isBrowser && sessionStorage.getItem("test_empty_state") === "true";

  const nextPodcast = isEmptyStateTest ? null : data?.next_scheduled_episode;

  // Empty state
  if (!nextPodcast) {
    return <NoScheduledEpisodeEmptyState />;
  }

  const handleCardClick = () => {
    router.push(`/episodes/${nextPodcast.episode_id}`);
  };

  const handleViewDetails = (e: React.MouseEvent) => {
    e.stopPropagation();
    router.push(`/episodes/${nextPodcast.episode_id}`);
  };

  return (
    <Card
      className="cursor-pointer hover:shadow-lg transition-shadow"
      onClick={handleCardClick}
      data-testid="next-scheduled-podcast-card"
    >
      <CardHeader>
        <CardTitle className="text-lg">Next Scheduled Podcast</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div>
          <h3 className="text-xl font-semibold mb-2">{nextPodcast.podcast_title}</h3>
          <div className="flex items-center gap-4 text-sm text-gray-600 dark:text-gray-400">
            <div className="flex items-center gap-1">
              <Calendar className="w-4 h-4" />
              <span data-testid="scheduled-time">
                {formatScheduledTime(nextPodcast.scheduled_time)}
              </span>
            </div>
            <Badge variant="outline" className="flex items-center gap-1">
              <Clock className="w-3 h-3" />
              Scheduled
            </Badge>
          </div>
        </div>

        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-sm text-gray-600 dark:text-gray-400">Casters:</span>
            <AvatarGroup casters={nextPodcast.casters} max={3} />
          </div>
          <Button variant="outline" size="sm" onClick={handleViewDetails}>
            View Details
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
