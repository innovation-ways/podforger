/**
 * PodcastStatsCard Component
 * F083: Public Library Subscriptions
 *
 * Displays statistics for a public podcast (subscriber count, play counts).
 * Only visible to podcast owners (Pro tier).
 */

'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Users, Play, Music } from 'lucide-react';
import Image from 'next/image';
import type { MyPublicPodcast } from '@/src/types/api/subscriptions.generated';

interface PodcastStatsCardProps {
  /** Podcast data with statistics */
  podcast: MyPublicPodcast;
}

/**
 * Format large numbers for display
 *
 * @param num - Number to format
 * @returns Formatted string (e.g., "1.5M", "50K", "1,234")
 */
function formatNumber(num: number): string {
  if (num >= 1000000) {
    const millions = num / 1000000;
    return millions >= 10
      ? `${Math.round(millions)}M`
      : `${millions.toFixed(1).replace(/\.0$/, '')}M`;
  }
  if (num >= 1000) {
    const thousands = num / 1000;
    return thousands >= 10
      ? `${Math.round(thousands)}K`
      : `${thousands.toFixed(1).replace(/\.0$/, '')}K`;
  }
  return num.toLocaleString();
}

/**
 * Statistics card for a public podcast
 *
 * Displays:
 * - Podcast title and cover
 * - Episode count
 * - Subscriber count
 * - Total play count
 *
 * @example
 * <PodcastStatsCard podcast={myPodcast} />
 */
export function PodcastStatsCard({ podcast }: PodcastStatsCardProps) {
  const [imageError, setImageError] = useState(false);
  // Construct cover image URL from podcast ID (proxy route handles auth)
  const coverImageUrl = `/api/podcasts/${podcast.podcastId}/cover`;

  return (
    <Card className="group hover:shadow-md transition-shadow">
      <Link href={`/dashboard/library/podcasts/${podcast.podcastId}`}>
        <CardHeader className="flex flex-row items-center gap-4 pb-4 cursor-pointer">
          {/* Podcast cover */}
          <div className="relative h-16 w-16 rounded-md overflow-hidden shrink-0 bg-gradient-to-br from-primary/20 to-primary/5">
            {!imageError ? (
              <Image
                src={coverImageUrl}
                alt={podcast.title}
                fill
                className="object-cover group-hover:scale-105 transition-transform"
                data-testid="podcast-cover-image"
                unoptimized
                onError={() => setImageError(true)}
              />
            ) : (
              <div className="h-full w-full flex items-center justify-center">
                <Music className="h-6 w-6 text-primary/60" />
              </div>
            )}
          </div>

          <div className="flex-1 min-w-0">
            <CardTitle className="text-lg truncate group-hover:text-primary transition-colors">
              {podcast.title}
            </CardTitle>
            <p className="text-sm text-muted-foreground">
              {podcast.episodeCount} episodes
            </p>
          </div>
        </CardHeader>
      </Link>

      <CardContent>
        <div className="grid grid-cols-2 gap-4">
          {/* Subscriber count */}
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-primary/10">
              <Users className="h-5 w-5 text-primary" />
            </div>
            <div>
              <p className="text-2xl font-bold tabular-nums">
                {formatNumber(podcast.subscriberCount)}
              </p>
              <p className="text-xs text-muted-foreground">Subscribers</p>
            </div>
          </div>

          {/* Total plays */}
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-green-500/10">
              <Play className="h-5 w-5 text-green-500" />
            </div>
            <div>
              <p className="text-2xl font-bold tabular-nums">
                {formatNumber(podcast.totalPlayCount)}
              </p>
              <p className="text-xs text-muted-foreground">Total Plays</p>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
