"use client";

import { useMemo, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Calendar, Clock, Loader2, Mic, ArrowRight, Zap } from "lucide-react";
import { formatDistanceToNow, format } from "date-fns";
import { cronToHuman } from "@/components/schedules/CronPresetSelect";
import { ScheduleStatusBadge } from "@/components/schedules/ScheduleStatusBadge";
import { useAllUserSchedules, type UserScheduleWithPodcast } from "@/lib/hooks/useSchedules";
import { useGenerateEpisode } from "@/lib/hooks/useEpisodes";
import { useEpisodeGeneration } from "@/lib/contexts/EpisodeGenerationContext";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { NoScheduledEpisodeEmptyState } from "./NoScheduledEpisodeEmptyState";
import { getCoverImageUrl } from "@/lib/utils/cover-image";

/**
 * Display next scheduled podcast episode
 * Shows the schedule with the soonest next run time
 */
export function NextScheduledPodcastCard() {
  const queryClient = useQueryClient();
  const { data: schedules, isLoading, error } = useAllUserSchedules();
  const [imageError, setImageError] = useState(false);

  // F107: Episode generation progress tracking
  const { startTracking } = useEpisodeGeneration();
  const generateEpisode = useGenerateEpisode();

  // Find the next scheduled active schedule (soonest nextRun)
  const nextSchedule = useMemo(() => {
    if (!schedules || schedules.length === 0) return null;

    // Filter active schedules with a next run time
    const activeSchedules = schedules.filter(
      (s) => s.isActive && s.nextRun && !s.pauseReason
    );

    if (activeSchedules.length === 0) return null;

    // Sort by next run time and get the soonest
    return activeSchedules.sort((a, b) => {
      const dateA = new Date(a.nextRun!).getTime();
      const dateB = new Date(b.nextRun!).getTime();
      return dateA - dateB;
    })[0];
  }, [schedules]);

  /**
   * Handle Generate Now click - triggers episode generation with progress tracking
   * F107: Uses useGenerateEpisode and startTracking for floating card display
   */
  const handleTrigger = (schedule: UserScheduleWithPodcast) => {
    generateEpisode.mutate(
      { podcastId: schedule.podcastId },
      {
        onSuccess: (response) => {
          // F107: Start tracking episode generation progress for floating card
          if (response.episodeId && response.episodeNumber) {
            startTracking(
              response.episodeId,
              schedule.podcastId,
              schedule.podcastTitle,
              response.episodeNumber
            );
          }
          // Invalidate schedule queries to refresh the UI
          queryClient.invalidateQueries({ queryKey: ["all-user-schedules"] });
          queryClient.invalidateQueries({ queryKey: ["schedule-history", schedule.scheduleId] });
        },
        onError: (error: Error) => {
          const errMsg = error.message;
          if (errMsg.includes("429") || errMsg.includes("wait") || errMsg.includes("EPISODE_GENERATION_IN_PROGRESS")) {
            toast.error("Episode generation already in progress. Please wait.");
          } else if (errMsg.includes("PODCAST_READONLY")) {
            toast.error("This podcast is read-only. Upgrade to Pro to generate episodes.");
          } else {
            toast.error(`Failed to generate episode: ${errMsg}`);
          }
        },
      }
    );
  };

  // Loading state
  if (isLoading) {
    return (
      <Card data-testid="next-scheduled-podcast-card-loading">
        <CardHeader>
          <Skeleton className="h-6 w-48" />
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-4">
            <Skeleton className="w-16 h-16 rounded-lg" />
            <div className="flex-1 space-y-2">
              <Skeleton className="h-5 w-3/4" />
              <Skeleton className="h-4 w-1/2" />
            </div>
          </div>
          <div className="flex justify-between items-center">
            <Skeleton className="h-6 w-24" />
            <Skeleton className="h-9 w-28" />
          </div>
        </CardContent>
      </Card>
    );
  }

  // Error state
  if (error) {
    return (
      <Card data-testid="next-scheduled-podcast-card-error">
        <CardHeader>
          <CardTitle className="text-lg">Next Scheduled Podcast</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-red-600 dark:text-red-400">
            Failed to load schedules
          </p>
        </CardContent>
      </Card>
    );
  }

  // Empty state when no active schedules
  if (!nextSchedule) {
    return <NoScheduledEpisodeEmptyState />;
  }

  const coverUrl = getCoverImageUrl(nextSchedule.podcastCoverUrl);
  const shouldUseDefaultLogo = !coverUrl || imageError;
  const nextRunDate = nextSchedule.nextRun ? new Date(nextSchedule.nextRun) : null;

  return (
    <Card
      className="group dashboard-card-elevated"
      data-testid="next-scheduled-podcast-card"
    >
      <CardHeader className="pb-3">
        <CardTitle className="text-lg flex items-center gap-2">
          <Calendar className="w-5 h-5 text-primary" />
          Next Scheduled Podcast
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Podcast Info */}
        <div className="flex items-center gap-4">
          <Link
            href={`/podcasts/${nextSchedule.podcastId}`}
            className="relative w-16 h-16 rounded-lg overflow-hidden flex-shrink-0 ring-2 ring-primary/10 transition-all hover:ring-primary/40 hover:scale-105"
          >
            {shouldUseDefaultLogo ? (
              <div className="w-full h-full bg-gradient-to-br from-primary/80 to-primary flex items-center justify-center">
                <Mic className="w-8 h-8 text-white" />
              </div>
            ) : (
              /* eslint-disable-next-line @next/next/no-img-element */
              <img
                src={coverUrl!}
                alt={nextSchedule.podcastTitle}
                className="absolute inset-0 w-full h-full object-cover"
                onError={() => setImageError(true)}
              />
            )}
          </Link>
          <div className="flex-1 min-w-0">
            <Link
              href={`/podcasts/${nextSchedule.podcastId}`}
              className="block"
            >
              <h3 className="text-xl font-semibold truncate hover:text-primary transition-colors">
                {nextSchedule.podcastTitle}
              </h3>
            </Link>
            <p className="text-sm text-muted-foreground truncate">
              {nextSchedule.description || cronToHuman(nextSchedule.cronExpression)}
            </p>
          </div>
        </div>

        {/* Schedule Info */}
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <div className="flex items-center gap-1.5 text-muted-foreground">
            <Clock className="w-4 h-4" />
            <span>
              {nextRunDate
                ? formatDistanceToNow(nextRunDate, { addSuffix: true })
                : "No scheduled run"}
            </span>
          </div>
          {nextRunDate && (
            <Badge variant="outline" className="flex items-center gap-1">
              <Calendar className="w-3 h-3" />
              {format(nextRunDate, "MMM d, h:mm a")}
            </Badge>
          )}
          <ScheduleStatusBadge schedule={nextSchedule} />
        </div>

        {/* Actions */}
        <div className="flex items-center justify-between pt-2 border-t border-border/50">
          <Link
            href={`/podcasts/${nextSchedule.podcastId}/settings?tab=schedules`}
            className="text-sm text-primary hover:underline flex items-center gap-1 transition-colors"
          >
            View Schedule
            <ArrowRight className="w-3 h-3" />
          </Link>
          <Button
            size="sm"
            onClick={() => handleTrigger(nextSchedule)}
            disabled={generateEpisode.isPending}
            className="gap-1.5"
          >
            {generateEpisode.isPending ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Generating...
              </>
            ) : (
              <>
                <Zap className="w-4 h-4" />
                Generate Now
              </>
            )}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
