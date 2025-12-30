/**
 * EpisodesList Component (F058)
 *
 * Displays list of completed episodes for a podcast
 * Each episode card is clickable to open episode detail drawer
 * Includes "Podcast Details" button for navigation to full podcast view
 */

'use client';

import { useRouter } from 'next/navigation';
import { Calendar, Clock, Plus, Globe, Lock, Info } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Skeleton } from '@/components/ui/skeleton';
import type { EpisodeListItem } from '@/lib/types/episode';
import { formatDuration } from '@/lib/types/episode';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { cn } from '@/lib/utils';

interface EpisodesListProps {
  podcastId: number;
  episodes: EpisodeListItem[];
  isLoading: boolean;
  onEpisodeClick?: (episodeId: number) => void;
}

export function EpisodesList({
  podcastId,
  episodes,
  isLoading,
  onEpisodeClick
}: EpisodesListProps) {
  const router = useRouter();

  // Filter to show only completed episodes (as per F058 spec)
  const completedEpisodes = episodes.filter((ep) => ep.status === 'completed');

  const handleEpisodeClick = (episodeId: number) => {
    // Use provided callback or fall back to navigation
    if (onEpisodeClick) {
      onEpisodeClick(episodeId);
    } else {
      router.push(`/dashboard/podcasts/${podcastId}/${episodeId}`);
    }
  };

  const handleCreateEpisode = () => {
    router.push(`/podcasts/${podcastId}/episodes/new`);
  };

  const handlePodcastDetails = () => {
    router.push(`/podcasts/${podcastId}`);
  };

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-border bg-background flex items-center justify-between">
        <h2 className="text-lg font-semibold text-foreground">
          Episodes ({completedEpisodes.length})
        </h2>
        <div className="flex items-center gap-2">
          <TooltipProvider delayDuration={300}>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  onClick={handlePodcastDetails}
                  size="sm"
                  variant="outline"
                  className="gap-2 border-primary/30 hover:border-primary hover:bg-primary/10 text-foreground"
                  data-testid="podcast-details-button"
                >
                  <Info className="w-4 h-4" />
                  Podcast Details
                </Button>
              </TooltipTrigger>
              <TooltipContent side="bottom" className="text-xs">
                View full podcast details and settings
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
          <Button
            onClick={handleCreateEpisode}
            size="sm"
            className="bg-primary hover:bg-primary/90 text-primary-foreground"
          >
            <Plus className="w-4 h-4 mr-2" />
            Create Episode
          </Button>
        </div>
      </div>

      {/* Episodes List */}
      <ScrollArea className="flex-1">
        {isLoading ? (
          <div className="p-4 space-y-3">
            {[1, 2, 3].map((i) => (
              <Skeleton key={i} className="h-24 w-full" />
            ))}
          </div>
        ) : completedEpisodes.length === 0 ? (
          <div className="p-8 text-center">
            <Calendar className="w-12 h-12 mx-auto mb-3 text-muted-foreground/50" />
            <p className="text-muted-foreground mb-4">
              No episodes yet
            </p>
            <Button onClick={handleCreateEpisode} variant="outline" size="sm">
              <Plus className="w-4 h-4 mr-2" />
              Create first episode
            </Button>
          </div>
        ) : (
          <div className="p-4 space-y-3">
            {completedEpisodes.map((episode) => (
              <button
                key={episode.episodeId}
                onClick={() => handleEpisodeClick(episode.episodeId!)}
                className="w-full text-left p-4 rounded-xl border border-border bg-card hover:border-primary/50 hover:bg-card/80 transition-all duration-200 cursor-pointer"
                data-testid={`episode-item-${episode.episodeId}`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex-1 min-w-0">
                    <span className="text-xs font-medium text-muted-foreground mb-1">
                      Episode {episode.episodeNumber}
                    </span>
                    <h3 className="font-medium text-sm mb-1 break-words text-foreground">
                      {episode.title || `Episode ${episode.episodeNumber}`}
                    </h3>
                    <div className="flex items-center gap-3 text-xs text-muted-foreground">
                      <span className="flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {formatDuration(episode.audioDurationSeconds)}
                      </span>
                      <span className="flex items-center gap-1">
                        <Calendar className="w-3 h-3" />
                        {new Date(episode.createdDate || Date.now()).toLocaleDateString()}
                      </span>
                    </div>
                  </div>

                  {/* Public/Private Icon */}
                  <TooltipProvider delayDuration={300}>
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <div className={cn(
                          "flex items-center gap-1 px-1.5 py-0.5 rounded-full shrink-0 mt-1",
                          episode.isPublic
                            ? "bg-emerald-500/15 text-emerald-400"
                            : "bg-muted/50 text-muted-foreground/70"
                        )}>
                          {episode.isPublic ? (
                            <Globe className="w-3 h-3" />
                          ) : (
                            <Lock className="w-3 h-3" />
                          )}
                        </div>
                      </TooltipTrigger>
                      <TooltipContent side="top" className="text-xs">
                        {episode.isPublic
                          ? "Visible in public library"
                          : "Only visible to you"}
                      </TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                </div>
              </button>
            ))}
          </div>
        )}
      </ScrollArea>
    </div>
  );
}
