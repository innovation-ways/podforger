"use client";

import { Button } from "@/components/ui/button";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { useMockDashboardData as useDashboardData } from "@/lib/mock-data/dashboard";
import { EpisodeRow } from "./EpisodeRow";
import { NoEpisodesEmptyState } from "./NoEpisodesEmptyState";

interface RecentEpisodesSectionProps {
  className?: string;
}

export function RecentEpisodesSection({ className }: RecentEpisodesSectionProps) {
  const { data, isLoading } = useDashboardData();

  if (isLoading) {
    return <div>Loading...</div>; // TODO: Add skeleton
  }

  const episodes = data?.recent_episodes?.slice(0, 5) || [];

  if (episodes.length === 0) {
    return <NoEpisodesEmptyState />;
  }

  return (
    <section className={cn("", className)} data-testid="recent-episodes-section">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold">Recent Episodes</h2>
        <Button variant="link" asChild>
          <Link href="/podcasts">View All</Link>
        </Button>
      </div>

      <div className="space-y-3">
        {episodes.map((episode) => (
          <EpisodeRow key={episode.episode_id} episode={episode} />
        ))}
      </div>
    </section>
  );
}
