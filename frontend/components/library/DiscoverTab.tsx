/**
 * DiscoverTab Component
 * F083: Public Library Subscriptions
 *
 * Tab for discovering and subscribing to public podcasts
 */

'use client';

import { useState, useMemo, useCallback } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import { Search, Music, Users } from 'lucide-react';
import Image from 'next/image';
import Link from 'next/link';
import { usePublicPodcasts } from '@/lib/hooks/usePublicPodcasts';
import { SubscribeButton } from './SubscribeButton';

/**
 * Format large numbers for display
 */
function formatNumber(num: number): string {
  if (num >= 1000000) {
    return `${(num / 1000000).toFixed(1).replace(/\.0$/, '')}M`;
  }
  if (num >= 1000) {
    return `${(num / 1000).toFixed(1).replace(/\.0$/, '')}K`;
  }
  return num.toLocaleString();
}

/**
 * Discover public podcasts tab
 *
 * Features:
 * - Search podcasts by title/description
 * - Display podcast cards with subscriber counts
 * - Subscribe/unsubscribe buttons
 * - Links to podcast detail pages
 *
 * @example
 * <DiscoverTab />
 */
export function DiscoverTab() {
  const [searchTerm, setSearchTerm] = useState('');
  const { data, isLoading } = usePublicPodcasts();

  // Filter podcasts based on search term (client-side for now)
  const filteredPodcasts = useMemo(() => {
    if (!data?.podcasts) return [];
    if (!searchTerm.trim()) return data.podcasts;

    const term = searchTerm.toLowerCase();
    return data.podcasts.filter(
      (p) =>
        p.title.toLowerCase().includes(term) ||
        p.description?.toLowerCase().includes(term)
    );
  }, [data?.podcasts, searchTerm]);

  // Loading state
  if (isLoading) {
    return (
      <div className="space-y-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search public podcasts..."
            className="pl-10"
            value=""
            disabled
            readOnly
          />
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <Card key={i} className="animate-pulse">
              <CardHeader>
                <div className="flex items-center gap-4">
                  <Skeleton className="h-16 w-16 rounded-md" />
                  <div className="flex-1 space-y-2">
                    <Skeleton className="h-4 w-3/4" />
                    <Skeleton className="h-3 w-1/2" />
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <Skeleton className="h-3 w-full" />
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  // Empty state
  if (!filteredPodcasts.length) {
    return (
      <div className="space-y-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search public podcasts..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-10"
          />
        </div>
        <Card className="border-dashed">
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <Music className="h-12 w-12 text-muted-foreground mb-4" />
            <p className="text-lg font-medium text-muted-foreground">
              No public podcasts found
            </p>
            <p className="text-sm text-muted-foreground mt-1">
              {searchTerm
                ? 'Try adjusting your search terms'
                : 'Check back later for new podcasts'}
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Search input */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          placeholder="Search public podcasts..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="pl-10"
        />
      </div>

      {/* Podcast grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {filteredPodcasts.map((podcast) => (
          <PodcastCard
            key={podcast.id}
            podcast={podcast}
          />
        ))}
      </div>
    </div>
  );
}

interface PodcastCardProps {
  podcast: {
    id: number;
    title: string;
    description: string | null;
    coverImageUrl: string | null;
    subscriberCount: number;
    episodeCount: number;
  };
}

function PodcastCard({ podcast }: PodcastCardProps) {
  const [imageError, setImageError] = useState(false);
  // Always construct cover image URL from podcast ID (proxy route handles auth)
  const coverImageUrl = `/api/podcasts/${podcast.id}/cover`;

  return (
    <Card className="overflow-hidden group hover:shadow-md transition-shadow">
      <Link href={`/dashboard/library/podcasts/${podcast.id}`}>
        <CardHeader className="pb-3">
          <div className="flex items-start gap-4">
            {/* Podcast cover */}
            <div className="relative h-16 w-16 rounded-md overflow-hidden shrink-0 bg-gradient-to-br from-primary/20 to-primary/5">
              {!imageError ? (
                <Image
                  src={coverImageUrl}
                  alt={podcast.title}
                  fill
                  className="object-cover group-hover:scale-105 transition-transform"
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
              <CardTitle className="text-base line-clamp-1">
                {podcast.title}
              </CardTitle>
              <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
                <span className="flex items-center gap-1">
                  <Users className="h-3 w-3" />
                  {formatNumber(podcast.subscriberCount)}
                </span>
                <span>{podcast.episodeCount} episodes</span>
              </div>
            </div>
          </div>
        </CardHeader>
      </Link>

      <CardContent className="pt-0">
        {podcast.description && (
          <p className="text-sm text-muted-foreground line-clamp-2 mb-3">
            {podcast.description}
          </p>
        )}

        <SubscribeButton
          podcastId={podcast.id}
          variant="outline"
          size="sm"
          className="w-full"
        />
      </CardContent>
    </Card>
  );
}
