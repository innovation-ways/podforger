/**
 * BrowsePodcastCard Component
 * Clean card design matching site aesthetic for Browse tab
 *
 * Features:
 * - Matches Discover tab's Card design language
 * - Shows creator name, episode count, duration, last episode
 * - Proper contrast in light and dark modes
 * - Hover states and subscribe functionality
 */

'use client';

import { useState } from 'react';
import Link from 'next/link';
import Image from 'next/image';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { SubscribeButton } from './SubscribeButton';
import {
  Music,
  User,
  Mic2,
  Clock,
  Calendar,
} from 'lucide-react';
import type { PublicPodcastForDiscover } from '@/src/types/api/public-podcasts.generated';

interface BrowsePodcastCardProps {
  podcast: PublicPodcastForDiscover;
}

/**
 * Format duration in minutes to a readable string
 */
function formatDuration(minutes: number | null): string {
  if (!minutes) return '--';
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  if (mins === 0) return `${hours}h`;
  return `${hours}h ${mins}m`;
}

/**
 * Format relative time from ISO string
 */
function formatRelativeTime(isoString: string | null): string {
  if (!isoString) return 'No episodes yet';

  const date = new Date(isoString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

  if (diffDays === 0) return 'Today';
  if (diffDays === 1) return 'Yesterday';
  if (diffDays < 7) return `${diffDays} days ago`;
  if (diffDays < 30) {
    const weeks = Math.floor(diffDays / 7);
    return `${weeks} ${weeks === 1 ? 'week' : 'weeks'} ago`;
  }
  if (diffDays < 365) {
    const months = Math.floor(diffDays / 30);
    return `${months} ${months === 1 ? 'month' : 'months'} ago`;
  }
  const years = Math.floor(diffDays / 365);
  return `${years} ${years === 1 ? 'year' : 'years'} ago`;
}

/**
 * Browse podcast card - clean design matching site aesthetic
 */
export function BrowsePodcastCard({ podcast }: BrowsePodcastCardProps) {
  const [imageError, setImageError] = useState(false);
  const coverImageUrl = `/api/podcasts/${podcast.id}/cover`;

  // Get creator name with fallback
  const creatorName = podcast.ownerDisplayName || podcast.ownerUsername || 'Unknown Creator';

  return (
    <Card
      className="overflow-hidden group hover:shadow-md transition-all duration-200 hover:border-primary/30"
      data-testid="browse-podcast-card"
    >
      <Link href={`/dashboard/library/podcasts/${podcast.id}`}>
        <CardHeader className="pb-3">
          <div className="flex items-start gap-4">
            {/* Podcast cover - larger for browse */}
            <div className="relative h-20 w-20 rounded-lg overflow-hidden shrink-0 bg-gradient-to-br from-primary/20 to-primary/5">
              {!imageError ? (
                <Image
                  src={coverImageUrl}
                  alt={podcast.title}
                  fill
                  className="object-cover group-hover:scale-105 transition-transform duration-300"
                  unoptimized
                  onError={() => setImageError(true)}
                />
              ) : (
                <div className="h-full w-full flex items-center justify-center">
                  <Music className="h-8 w-8 text-primary/60" />
                </div>
              )}
            </div>

            <div className="flex-1 min-w-0">
              <CardTitle className="text-base line-clamp-1 group-hover:text-primary transition-colors">
                {podcast.title}
              </CardTitle>

              {/* Creator name */}
              <div className="flex items-center gap-1.5 mt-1.5 text-sm text-muted-foreground">
                <User className="h-3.5 w-3.5 shrink-0" />
                <span className="truncate">{creatorName}</span>
              </div>

              {/* Stats row */}
              <div className="flex items-center gap-3 mt-2 text-xs text-muted-foreground">
                <span className="flex items-center gap-1">
                  <Mic2 className="h-3 w-3" />
                  {podcast.episodeCount} {podcast.episodeCount === 1 ? 'episode' : 'episodes'}
                </span>
                <span className="flex items-center gap-1">
                  <Clock className="h-3 w-3" />
                  {formatDuration(podcast.targetDurationMinutes)}
                </span>
              </div>
            </div>
          </div>
        </CardHeader>
      </Link>

      <CardContent className="pt-0 space-y-3">
        {/* Description */}
        {podcast.description && (
          <p className="text-sm text-muted-foreground line-clamp-2">
            {podcast.description}
          </p>
        )}

        {/* Footer: Last episode + Subscribe */}
        <div className="flex items-center justify-between gap-3 pt-1">
          <span className="text-xs text-muted-foreground flex items-center gap-1.5">
            <Calendar className="h-3 w-3" />
            {formatRelativeTime(podcast.latestEpisodeAt)}
          </span>

          <SubscribeButton
            podcastId={podcast.id}
            variant="outline"
            size="sm"
          />
        </div>
      </CardContent>
    </Card>
  );
}
