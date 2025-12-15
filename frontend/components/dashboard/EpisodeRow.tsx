"use client";

import { useState } from "react";
import { Card, CardContent } from "@/components/ui/card";
import Image from "next/image";
import { Clock, Globe, Lock, ChevronRight } from "lucide-react";
import { useRouter } from "next/navigation";
import { formatDuration } from "@/lib/utils/format";
import defaultPodcastLogo from "@/assets/default_podcast_logo.png";
import { cn } from "@/lib/utils";
import { getCoverImageUrl } from "@/lib/utils/cover-image";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";

interface EpisodeRowProps {
  episode: {
    episodeId?: number;
    podcastId?: number;
    title?: string | null;
    podcastTitle?: string;
    podcastCoverUrl?: string | null;
    episodeNumber?: number;
    displayStatus?: string;
    statusColor?: string | null;
    audioDurationSeconds?: number | null;
    status?: string;
    isPublic?: boolean;
  };
  isPlaying?: boolean;
  onTogglePlay?: () => void;
}

export function EpisodeRow({ episode, isPlaying = false }: EpisodeRowProps) {
  const router = useRouter();
  const [imageError, setImageError] = useState(false);
  const [isHovered, setIsHovered] = useState(false);

  const handleRowClick = () => {
    if (episode.podcastId && episode.episodeId) {
      router.push(`/podcasts/${episode.podcastId}/episodes/${episode.episodeId}`);
    }
  };

  // Get the cover image URL, converting relative paths to absolute
  const coverUrl = getCoverImageUrl(episode.podcastCoverUrl);

  // Use cover URL if available and no error, otherwise use default logo
  const shouldUseDefaultLogo = !coverUrl || imageError;

  // Visibility status
  const isPublic = episode.isPublic ?? false;

  return (
    <Card
      variant="ghost"
      className={cn(
        "group cursor-pointer bg-card/50 backdrop-blur-sm",
        "transition-all duration-300 ease-out",
        "hover:bg-primary/5 hover:border-primary/30",
        "hover:shadow-lg dark:hover:shadow-[0_8px_30px_rgba(0,0,0,0.3),0_0_20px_rgba(29,185,84,0.1)]",
        "hover:scale-[1.005] hover:-translate-y-0.5",
        isPlaying && "ring-2 ring-primary/50 bg-primary/5 border-primary/30"
      )}
      onClick={handleRowClick}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      data-testid="episode-row"
    >
      <CardContent className="flex items-center gap-4 p-3 sm:p-4">
        {/* Thumbnail with hover overlay */}
        <div className="relative w-12 h-12 sm:w-14 sm:h-14 rounded-lg overflow-hidden shrink-0 shadow-md">
          {shouldUseDefaultLogo ? (
            <Image
              src={defaultPodcastLogo}
              alt={episode.podcastTitle || ''}
              fill
              className="object-cover transition-transform duration-300 group-hover:scale-105"
            />
          ) : (
            /* eslint-disable-next-line @next/next/no-img-element */
            <img
              src={coverUrl!}
              alt={episode.podcastTitle || ''}
              className={cn(
                "absolute inset-0 w-full h-full object-cover",
                "transition-transform duration-300 group-hover:scale-105"
              )}
              onError={() => setImageError(true)}
            />
          )}
          {/* Subtle gradient overlay on hover */}
          <div className={cn(
            "absolute inset-0 bg-gradient-to-t from-black/30 to-transparent",
            "opacity-0 transition-opacity duration-300 group-hover:opacity-100"
          )} />
        </div>

        {/* Episode Info */}
        <div className="flex-1 min-w-0 space-y-0.5">
          <h3 className={cn(
            "font-semibold text-sm sm:text-base leading-tight",
            "text-foreground/90 group-hover:text-foreground",
            "transition-colors duration-200",
            "break-words"
          )}>
            {episode.title || 'Untitled Episode'}
          </h3>
          <p className="text-xs sm:text-sm text-muted-foreground/70 truncate">
            {episode.podcastTitle || 'Unknown Podcast'}
          </p>
        </div>

        {/* Visibility Badge */}
        <TooltipProvider delayDuration={300}>
          <Tooltip>
            <TooltipTrigger asChild>
              <div className={cn(
                "flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium",
                "transition-all duration-200",
                isPublic
                  ? "bg-emerald-500/15 text-emerald-400 border border-emerald-500/20"
                  : "bg-muted/50 text-muted-foreground/70 border border-muted-foreground/10"
              )}>
                {isPublic ? (
                  <>
                    <Globe className="w-3 h-3" />
                    <span className="hidden sm:inline">Public</span>
                  </>
                ) : (
                  <>
                    <Lock className="w-3 h-3" />
                    <span className="hidden sm:inline">Private</span>
                  </>
                )}
              </div>
            </TooltipTrigger>
            <TooltipContent side="top" className="text-xs">
              {isPublic
                ? "Visible in public library"
                : "Only visible to you"}
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>

        {/* Duration with icon - clearly labeled */}
        {episode.audioDurationSeconds != null && episode.audioDurationSeconds > 0 && (
          <TooltipProvider delayDuration={300}>
            <Tooltip>
              <TooltipTrigger asChild>
                <div className={cn(
                  "flex items-center gap-1.5 text-muted-foreground/70",
                  "transition-colors duration-200 group-hover:text-muted-foreground"
                )}>
                  <Clock className="w-3.5 h-3.5" />
                  <span className="text-xs sm:text-sm font-medium tabular-nums">
                    {formatDuration(episode.audioDurationSeconds)}
                  </span>
                </div>
              </TooltipTrigger>
              <TooltipContent side="top" className="text-xs">
                Episode duration
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        )}

        {/* Chevron indicator for navigation */}
        <ChevronRight className={cn(
          "w-4 h-4 text-muted-foreground/40 shrink-0",
          "transition-all duration-200",
          "group-hover:text-muted-foreground/70 group-hover:translate-x-0.5"
        )} />
      </CardContent>
    </Card>
  );
}
