"use client";

import { Button } from "@/components/ui/button";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { useRecentEpisodes } from "@/lib/hooks/useRecentEpisodes";
import { useDashboardData } from "@/lib/hooks/useDashboardData";
import { EpisodeRow } from "./EpisodeRow";
import { NoEpisodesEmptyState } from "./NoEpisodesEmptyState";
import { Loader2 } from "lucide-react";

interface RecentEpisodesSectionProps {
  className?: string;
}

export function RecentEpisodesSection({ className }: RecentEpisodesSectionProps) {
  const { episodes, isLoading, error } = useRecentEpisodes(10);
  const { hasPodcasts, isLoading: dashboardLoading } = useDashboardData();

  if (isLoading || dashboardLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-6 h-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-8">
        <p className="text-red-600 dark:text-red-400">
          Failed to load recent episodes. Please try again.
        </p>
      </div>
    );
  }

  if (episodes.length === 0) {
    return <NoEpisodesEmptyState hasPodcasts={hasPodcasts} />;
  }

  return (
    <section className={cn("", className)} data-testid="recent-episodes-section">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold">Recent Episodes</h2>
        <Button variant="link" asChild>
          <Link href="/dashboard/episodes">View All</Link>
        </Button>
      </div>

      <div className="space-y-2">
        {episodes.map((episode) => (
          <EpisodeRow
            key={episode.episodeId}
            episode={episode}
          />
        ))}
      </div>
    </section>
  );
}
