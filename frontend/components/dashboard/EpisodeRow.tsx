"use client";

import { useState } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import Image from "next/image";
import { PlayIcon, Pause } from "lucide-react";
import { useRouter } from "next/navigation";
import { EpisodeStatusBadge } from "@/components/shared/EpisodeStatusBadge";
import { formatDuration } from "@/lib/utils/format";
import defaultPodcastLogo from "@/assets/default_podcast_logo.png";
import { cn } from "@/lib/utils";

/**
 * Get the full URL for a podcast cover image.
 * Converts relative API paths to absolute URLs pointing to the backend.
 */
function getCoverImageUrl(coverImageUrl: string | undefined | null): string | null {
  if (!coverImageUrl) {
    return null;
  }

  // If it's already an absolute URL, return as-is
  if (coverImageUrl.startsWith('http://') || coverImageUrl.startsWith('https://')) {
    return coverImageUrl;
  }

  // For relative API paths, prepend the backend base URL
  // Use NEXT_PUBLIC_AUTH_URL (without /api/v1) or fallback to localhost:8000
  const backendBaseUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
  return `${backendBaseUrl}${coverImageUrl}`;
}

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
  };
  isPlaying?: boolean;
  onTogglePlay?: () => void;
}

export function EpisodeRow({ episode, isPlaying = false, onTogglePlay }: EpisodeRowProps) {
  const router = useRouter();
  const [imageError, setImageError] = useState(false);

  const handleRowClick = () => {
    if (episode.podcastId && episode.episodeId) {
      router.push(`/podcasts/${episode.podcastId}/episodes/${episode.episodeId}`);
    }
  };

  const handlePlayClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (onTogglePlay) {
      onTogglePlay();
    }
  };

  // Get the cover image URL, converting relative paths to absolute
  const coverUrl = getCoverImageUrl(episode.podcastCoverUrl);

  // Use cover URL if available and no error, otherwise use default logo
  const shouldUseDefaultLogo = !coverUrl || imageError;

  const isCompleted = episode.status === 'completed';

  return (
    <Card
      className={cn(
        "cursor-pointer hover:shadow-md transition-shadow",
        isPlaying && "ring-2 ring-primary/50"
      )}
      onClick={handleRowClick}
      data-testid="episode-row"
    >
      <CardContent className="flex items-center gap-4 p-4">
        {/* Thumbnail (Podcast Cover) */}
        <div className="w-12 h-12 relative rounded-lg overflow-hidden shrink-0">
          {shouldUseDefaultLogo ? (
            <Image
              src={defaultPodcastLogo}
              alt={episode.podcastTitle || ''}
              fill
              className="object-cover"
            />
          ) : (
            /* eslint-disable-next-line @next/next/no-img-element */
            <img
              src={coverUrl!}
              alt={episode.podcastTitle || ''}
              className="absolute inset-0 w-full h-full object-cover"
              onError={() => setImageError(true)}
            />
          )}
        </div>

        {/* Episode Info */}
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold truncate">{episode.title || 'Untitled Episode'}</h3>
          <p className="text-sm text-gray-600 dark:text-gray-400">
            {episode.podcastTitle || 'Unknown Podcast'}
          </p>
        </div>

        {/* Status Badge - only show if available */}
        {episode.displayStatus && (
          <EpisodeStatusBadge status={episode.displayStatus} color={episode.statusColor ?? 'gray'} />
        )}

        {/* Duration and Play Button */}
        <div className="flex items-center gap-3 shrink-0">
          {episode.audioDurationSeconds && (
            <span className="text-sm text-gray-600 dark:text-gray-400">
              {formatDuration(episode.audioDurationSeconds)}
            </span>
          )}
          <Button
            size="icon"
            variant={isPlaying ? "default" : "ghost"}
            onClick={handlePlayClick}
            aria-label={isPlaying ? `Pause ${episode.title}` : `Play ${episode.title}`}
            disabled={!isCompleted}
            className={cn(
              !isCompleted && "opacity-50 cursor-not-allowed"
            )}
          >
            {isPlaying ? (
              <Pause className="w-5 h-5" />
            ) : (
              <PlayIcon className="w-5 h-5" />
            )}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
