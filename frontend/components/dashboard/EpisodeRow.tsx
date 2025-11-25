"use client";

import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import Image from "next/image";
import { PlayIcon } from "lucide-react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { EpisodeStatusBadge } from "@/components/shared/EpisodeStatusBadge";
import { formatDuration } from "@/lib/utils/format";

interface EpisodeRowProps {
  episode: {
    episodeId: number;
    podcastId: number;
    title: string | null;
    podcastTitle?: string;
    podcastCoverUrl?: string | null;
    episodeNumber?: number;
    displayStatus?: string;
    statusColor?: string;
    audioDurationSeconds?: number;
  };
}

export function EpisodeRow({ episode }: EpisodeRowProps) {
  const router = useRouter();

  const handleRowClick = () => {
    router.push(`/podcasts/${episode.podcastId}/episodes/${episode.episodeId}`);
  };

  const handlePlayClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    toast.info("Audio player coming soon!");
  };

  // Use podcast cover as thumbnail (episodes don't have their own thumbnails)
  const thumbnailUrl = episode.podcastCoverUrl || "/images/default-podcast-cover.jpg";

  return (
    <Card
      className="cursor-pointer hover:shadow-md transition-shadow"
      onClick={handleRowClick}
      data-testid="episode-row"
    >
      <CardContent className="flex items-center gap-4 p-4">
        {/* Thumbnail (Podcast Cover) */}
        <div className="w-12 h-12 relative rounded-lg overflow-hidden shrink-0">
          <Image
            src={thumbnailUrl}
            alt={episode.podcastTitle || ''}
            fill
            className="object-cover"
          />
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
          <EpisodeStatusBadge status={episode.displayStatus} color={episode.statusColor || 'gray'} />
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
            variant="ghost"
            onClick={handlePlayClick}
            aria-label={`Play ${episode.title}`}
          >
            <PlayIcon className="w-5 h-5" />
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
