/**
 * FeedEpisodeCard Component
 * F083: Public Library Subscriptions
 *
 * Episode card for subscription feed with red dot indicator
 * for new (unseen) episodes.
 */

'use client';

import { Card, CardContent } from '@/components/ui/card';
import { formatDistanceToNow } from 'date-fns';
import { Play } from 'lucide-react';
import Image from 'next/image';
import Link from 'next/link';
import type { FeedEpisode } from '@/src/types/api/subscriptions.generated';
import { cn } from '@/lib/utils';

interface FeedEpisodeCardProps {
  /** Episode data from subscription feed */
  episode: FeedEpisode;
  /** Callback when episode is clicked (marks as viewed) */
  onView: () => void;
}

/**
 * Episode card for subscription feed
 *
 * Features:
 * - Red dot indicator for new (unseen) episodes
 * - Podcast cover image with fallback
 * - Episode title, description, duration, and relative time
 * - Clicking clears the red dot by calling onView
 *
 * @example
 * <FeedEpisodeCard
 *   episode={episode}
 *   onView={() => markViewed(episode.episodeId)}
 * />
 */
export function FeedEpisodeCard({ episode, onView }: FeedEpisodeCardProps) {
  // Format duration from seconds to minutes
  const formatDuration = (seconds: number | null): string | null => {
    if (seconds === null) return null;
    return `${Math.round(seconds / 60)} min`;
  };

  return (
    <Link
      href={`/podcasts/${episode.podcast.podcastId}/episodes/${episode.episodeId}`}
      onClick={onView}
      data-testid="feed-episode-card"
    >
      <Card className="hover:bg-accent/50 transition-colors duration-200 cursor-pointer">
        <CardContent className="flex gap-4 p-4">
          {/* Podcast cover image */}
          <div className="relative h-20 w-20 shrink-0 rounded-md overflow-hidden bg-muted">
            {episode.podcast.coverImageUrl ? (
              <Image
                src={episode.podcast.coverImageUrl}
                alt={episode.podcast.title}
                fill
                className="object-cover"
                data-testid="episode-cover-image"
              />
            ) : (
              <div className="h-full w-full flex items-center justify-center">
                <Play className="h-8 w-8 text-muted-foreground" />
              </div>
            )}
          </div>

          {/* Episode info */}
          <div className="flex-1 min-w-0">
            {/* Title with red dot indicator */}
            <div className="flex items-center gap-2">
              {/* Red dot for new episodes */}
              {episode.isNew && (
                <span
                  className="h-2 w-2 rounded-full bg-red-500 shrink-0"
                  aria-label="New episode"
                />
              )}
              <h3
                className={cn(
                  'font-medium truncate text-foreground',
                  episode.isNew && 'font-semibold'
                )}
              >
                {episode.title}
              </h3>
            </div>

            {/* Podcast title */}
            <p className="text-sm text-muted-foreground truncate">
              {episode.podcast.title}
            </p>

            {/* Description (optional) */}
            {episode.description && (
              <p className="text-sm text-muted-foreground line-clamp-2 mt-1">
                {episode.description}
              </p>
            )}

            {/* Metadata row */}
            <div className="flex items-center gap-4 mt-2 text-xs text-muted-foreground">
              {/* Relative time */}
              <span>
                {formatDistanceToNow(new Date(episode.publishedAt), {
                  addSuffix: true,
                })}
              </span>

              {/* Duration */}
              {episode.duration && <span>{formatDuration(episode.duration)}</span>}
            </div>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}
