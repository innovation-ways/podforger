/**
 * PodcastCard Component (DD-F004)
 * Displays individual podcast in card grid with cover image, title, description, and episode count
 */

import { Card, CardHeader, CardTitle, CardDescription, CardFooter } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import Image from "next/image";
import { Mic } from "lucide-react";
import { cn } from "@/lib/utils";
import { Podcast } from "@/lib/types/wizard";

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
  const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL?.replace('/api/v1', '') || 'http://localhost:8000';
  return `${apiBaseUrl}${coverImageUrl}`;
}

interface PodcastCardProps {
  podcast: Podcast;
  onClick?: (podcastId: number) => void;
  className?: string;
}

export function PodcastCard({ podcast, onClick, className }: PodcastCardProps) {
  const episodeCount = podcast.episodeStats?.total ?? 0;

  return (
    <Card
      className={cn(
        "cursor-pointer hover:shadow-lg transition-shadow overflow-hidden",
        className
      )}
      onClick={() => onClick?.(podcast.podcastId)}
      data-testid="podcast-card"
    >
      {/* Cover Image */}
      <div className="aspect-square relative bg-gradient-to-br from-purple-500 to-pink-500">
        {getCoverImageUrl(podcast.coverImageUrl) ? (
          <Image
            src={getCoverImageUrl(podcast.coverImageUrl)!}
            alt={podcast.title}
            fill
            className="object-cover"
            sizes="(max-width: 768px) 100vw, (max-width: 1024px) 50vw, 33vw"
            unoptimized
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center">
            <Mic className="w-16 h-16 text-white opacity-50" />
          </div>
        )}

        {/* Archived Badge (only show for archived podcasts) */}
        {podcast.status === 'archived' && (
          <Badge
            variant="secondary"
            className="absolute top-2 right-2 bg-gray-700 text-white"
            data-testid="status-badge"
          >
            Archived
          </Badge>
        )}
      </div>

      {/* Card Content */}
      <CardHeader className="p-4">
        <CardTitle
          className="text-base line-clamp-1"
          data-testid="podcast-title"
        >
          {podcast.title}
        </CardTitle>
        <CardDescription
          className="text-sm line-clamp-2 text-gray-600 dark:text-gray-400"
          data-testid="podcast-description"
        >
          {podcast.description}
        </CardDescription>
      </CardHeader>

      {/* Card Footer */}
      <CardFooter className="p-4 pt-0">
        <span
          className="text-xs text-gray-600 dark:text-gray-400"
          data-testid="episode-count"
        >
          {episodeCount} {episodeCount === 1 ? 'episode' : 'episodes'}
        </span>
      </CardFooter>
    </Card>
  );
}
