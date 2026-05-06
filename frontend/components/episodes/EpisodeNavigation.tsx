/**
 * EpisodeNavigation Component
 *
 * Episode Detail Redesign: Navigation between completed episodes.
 * Shows prev/next buttons with tooltips showing episode title.
 */

'use client';

import { useRouter, useSearchParams } from 'next/navigation';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { useAdjacentEpisodes } from '@/lib/hooks/useAdjacentEpisodes';

interface EpisodeNavigationProps {
  episodeId: number;
  podcastId: string;
}

export function EpisodeNavigation({ episodeId, podcastId }: EpisodeNavigationProps) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { data: adjacentEpisodes, isLoading } = useAdjacentEpisodes(episodeId);

  // Preserve the 'from' parameter when navigating between episodes
  const fromParam = searchParams.get('from');
  const queryString = fromParam ? `?from=${fromParam}` : '';

  const handleNavigate = (targetEpisodeId: number) => {
    router.push(`/podcasts/${podcastId}/episodes/${targetEpisodeId}${queryString}`);
  };

  // Don't render if still loading or no navigation available
  if (isLoading) {
    return (
      <div className="flex justify-between items-center mb-4">
        <div className="h-10 w-32 bg-muted animate-pulse rounded" />
        <div className="h-10 w-32 bg-muted animate-pulse rounded" />
      </div>
    );
  }

  const hasPrevious = adjacentEpisodes?.previous !== null && adjacentEpisodes?.previous !== undefined;
  const hasNext = adjacentEpisodes?.next !== null && adjacentEpisodes?.next !== undefined;

  // Don't render if no navigation available at all
  if (!hasPrevious && !hasNext) {
    return null;
  }

  return (
    <TooltipProvider>
      <div
        data-testid="episode-navigation"
        className="flex justify-between items-center"
      >
        {/* Previous Episode Button */}
        <div>
          {hasPrevious ? (
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleNavigate(adjacentEpisodes.previous!.episodeId)}
                  data-testid="prev-episode-button"
                  className="gap-2"
                >
                  <ChevronLeft className="h-4 w-4" />
                  <span className="hidden sm:inline">Previous Episode</span>
                  <span className="sm:hidden">Prev</span>
                </Button>
              </TooltipTrigger>
              <TooltipContent side="bottom" className="max-w-xs">
                <div className="text-sm">
                  <p className="font-medium">
                    Episode {adjacentEpisodes.previous!.episodeNumber}
                  </p>
                  {adjacentEpisodes.previous!.title && (
                    <p className="text-muted-foreground truncate">
                      {adjacentEpisodes.previous!.title}
                    </p>
                  )}
                </div>
              </TooltipContent>
            </Tooltip>
          ) : (
            <Button
              variant="outline"
              size="sm"
              disabled
              className="gap-2 opacity-50"
            >
              <ChevronLeft className="h-4 w-4" />
              <span className="hidden sm:inline">Previous Episode</span>
              <span className="sm:hidden">Prev</span>
            </Button>
          )}
        </div>

        {/* Episode indicator */}
        <div className="text-sm text-muted-foreground">
          Navigate between episodes
        </div>

        {/* Next Episode Button */}
        <div>
          {hasNext ? (
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleNavigate(adjacentEpisodes.next!.episodeId)}
                  data-testid="next-episode-button"
                  className="gap-2"
                >
                  <span className="hidden sm:inline">Next Episode</span>
                  <span className="sm:hidden">Next</span>
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </TooltipTrigger>
              <TooltipContent side="bottom" className="max-w-xs">
                <div className="text-sm">
                  <p className="font-medium">
                    Episode {adjacentEpisodes.next!.episodeNumber}
                  </p>
                  {adjacentEpisodes.next!.title && (
                    <p className="text-muted-foreground truncate">
                      {adjacentEpisodes.next!.title}
                    </p>
                  )}
                </div>
              </TooltipContent>
            </Tooltip>
          ) : (
            <Button
              variant="outline"
              size="sm"
              disabled
              className="gap-2 opacity-50"
            >
              <span className="hidden sm:inline">Next Episode</span>
              <span className="sm:hidden">Next</span>
              <ChevronRight className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>
    </TooltipProvider>
  );
}
