"use client";

import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import Image from "next/image";
import { PlayIcon } from "lucide-react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { EpisodeStatusBadge } from "@/components/shared/EpisodeStatusBadge";
import { formatDuration } from "@/lib/utils/format";
import { RecentEpisode } from "@/lib/hooks/useDashboardData";

interface EpisodeRowProps {
  episode: RecentEpisode;
}

export function EpisodeRow({ episode }: EpisodeRowProps) {
  const router = useRouter();

  const handleRowClick = () => {
    router.push(`/episodes/${episode.episode_id}`);
  };

  const handlePlayClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    toast.info("Audio player coming soon!");
  };

  // Use podcast cover as thumbnail (episodes don't have their own thumbnails)
  const thumbnailUrl = episode.podcast_cover_url || "/images/default-podcast-cover.jpg";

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
            alt={episode.podcast_title}
            fill
            className="object-cover"
          />
        </div>

        {/* Episode Info */}
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold truncate">{episode.title}</h3>
          <p className="text-sm text-gray-600 dark:text-gray-400">
            Episode {episode.episode_number}
          </p>
        </div>

        {/* Status Badge */}
        <EpisodeStatusBadge status={episode.display_status} color={episode.status_color} />

        {/* Duration and Play Button */}
        <div className="flex items-center gap-3 shrink-0">
          {episode.audio_duration_seconds && (
            <span className="text-sm text-gray-600 dark:text-gray-400">
              {formatDuration(episode.audio_duration_seconds)}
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
