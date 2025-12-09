/**
 * FeedEpisodeCard Component
 * F083: Public Library Subscriptions
 *
 * Episode card for subscription feed.
 */

'use client';

import { Card, CardContent } from '@/components/ui/card';
import { formatDistanceToNow } from 'date-fns';
import { Play } from 'lucide-react';
import Image from 'next/image';
import Link from 'next/link';
import type { FeedEpisode } from '@/src/types/api/subscriptions.generated';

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
 * - Podcast cover image with fallback
 * - Episode title, description, duration, and relative time
 * - Clicking navigates to episode and calls onView
 *
 * @example
 * <FeedEpisodeCard
 *   episode={episode}
 *   onView={() => markViewed(episode.episode_id)}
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
      href={`/podcasts/${episode.podcast_id}/episodes/${episode.episode_id}`}
      onClick={onView}
      data-testid="feed-episode-card"
    >
      <Card className="hover:bg-accent/50 transition-colors duration-200 cursor-pointer">
        <CardContent className="flex gap-4 p-4">
          {/* Podcast cover image */}
          <div className="relative h-20 w-20 shrink-0 rounded-md overflow-hidden bg-muted">
            {episode.podcast_cover_url ? (
              <Image
                src={episode.podcast_cover_url}
                alt={episode.podcast_title}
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
            {/* Title */}
            <h3 className="font-medium truncate text-foreground">
              {episode.title || `Episode ${episode.episode_number}`}
            </h3>

            {/* Podcast title */}
            <p className="text-sm text-muted-foreground truncate">
              {episode.podcast_title}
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
              {episode.published_at && (
                <span>
                  {formatDistanceToNow(new Date(episode.published_at), {
                    addSuffix: true,
                  })}
                </span>
              )}

              {/* Duration */}
              {episode.audio_duration_seconds && (
                <span>{formatDuration(episode.audio_duration_seconds)}</span>
              )}

              {/* Play count */}
              {episode.play_count > 0 && (
                <span>{episode.play_count} plays</span>
              )}
            </div>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}
