/**
 * SubscribedTab Component
 * F083: Public Library Subscriptions
 *
 * Tab showing subscribed podcasts and episodes from them
 */

'use client';

import { useState } from 'react';
import Link from 'next/link';
import Image from 'next/image';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { Rss, Loader2, Play, Music } from 'lucide-react';
import { useSubscriptions, useSubscriptionFeed, useMarkViewed } from '@/lib/hooks/useSubscriptions';
import { FeedEpisodeCard } from './FeedEpisodeCard';

/**
 * Subscribed podcasts tab
 *
 * Shows subscribed podcasts and their episodes.
 *
 * Features:
 * - List of subscribed podcasts at top
 * - Episode feed from subscribed podcasts below
 * - Infinite scroll pagination for episodes
 * - Empty state with discover CTA
 *
 * @example
 * <SubscribedTab />
 */
export function SubscribedTab() {
  // Fetch subscribed podcasts
  const { data: subscriptionsData, isLoading: isLoadingSubscriptions } = useSubscriptions(100, 0);

  // Fetch episode feed
  const {
    data: feedData,
    isLoading: isLoadingFeed,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
  } = useSubscriptionFeed();

  const markViewedMutation = useMarkViewed();

  // Get subscribed podcasts list
  const subscriptions = subscriptionsData?.subscriptions ?? [];

  // Flatten pages into single episode list, filtering out any invalid entries
  const episodes = feedData?.pages.flatMap((page) => page.items ?? []).filter((ep) => ep != null && ep.episode_id != null) ?? [];

  // Handle episode click - mark as viewed
  const handleEpisodeClick = (episodeId: number) => {
    markViewedMutation.mutate(episodeId);
  };

  // Loading state
  if (isLoadingSubscriptions) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="flex flex-col gap-2">
              <Skeleton className="aspect-square rounded-lg" />
              <Skeleton className="h-4 w-3/4" />
            </div>
          ))}
        </div>
      </div>
    );
  }

  // Empty state - no subscriptions
  if (subscriptions.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <Rss className="h-12 w-12 text-muted-foreground mb-4" />
        <h3 className="text-lg font-medium">No subscriptions yet</h3>
        <p className="text-sm text-muted-foreground mt-1 max-w-md">
          Subscribe to podcasts in the Discover tab to see them here.
        </p>
        <Button
          variant="outline"
          className="mt-4"
          onClick={() => {
            // Switch to discover tab
            const url = new URL(window.location.href);
            url.searchParams.set('tab', 'discover');
            window.history.pushState({}, '', url.toString());
            window.dispatchEvent(new PopStateEvent('popstate'));
          }}
        >
          Discover Podcasts
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Subscribed Podcasts Section */}
      <div>
        <h3 className="text-lg font-semibold mb-4">Your Subscribed Podcasts</h3>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {subscriptions.map((sub) => (
            <SubscriptionCard key={sub.subscriptionId} subscription={sub} />
          ))}
        </div>
      </div>

      {/* Episodes Feed Section */}
      <div>
        <h3 className="text-lg font-semibold mb-4">Latest Episodes</h3>

        {isLoadingFeed ? (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="flex items-start gap-4 p-4 border rounded-lg animate-pulse"
              >
                <Skeleton className="h-20 w-20 rounded-md shrink-0" />
                <div className="flex-1 space-y-2">
                  <Skeleton className="h-4 w-1/4" />
                  <Skeleton className="h-5 w-3/4" />
                  <Skeleton className="h-3 w-full" />
                </div>
              </div>
            ))}
          </div>
        ) : episodes.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-8 text-center border rounded-lg bg-muted/50">
            <Play className="h-8 w-8 text-muted-foreground mb-2" />
            <p className="text-sm text-muted-foreground">
              No episodes available yet from your subscribed podcasts.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {episodes.map((episode) => (
              <FeedEpisodeCard
                key={episode.episode_id}
                episode={episode}
                onView={() => handleEpisodeClick(episode.episode_id)}
              />
            ))}

            {/* Load more button */}
            {hasNextPage && (
              <div className="flex justify-center pt-4">
                <Button
                  variant="outline"
                  onClick={() => fetchNextPage()}
                  disabled={isFetchingNextPage}
                >
                  {isFetchingNextPage ? (
                    <>
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                      Loading...
                    </>
                  ) : (
                    'Load More'
                  )}
                </Button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

/**
 * Individual subscription card with image error handling
 */
interface SubscriptionCardProps {
  subscription: {
    subscriptionId: number;
    podcastId: number;
    title: string;
    coverImageUrl: string | null;
    newEpisodeCount: number;
    contentAreas?: string[];
  };
}

function SubscriptionCard({ subscription: sub }: SubscriptionCardProps) {
  const [imageError, setImageError] = useState(false);
  // Always construct cover image URL from podcast ID (proxy route handles auth)
  const coverImageUrl = `/api/podcasts/${sub.podcastId}/cover`;

  return (
    <Link
      href={`/dashboard/library/podcasts/${sub.podcastId}`}
      className="group flex flex-col gap-2 p-3 rounded-lg border hover:bg-accent transition-colors"
    >
      <div className="relative aspect-square rounded-md overflow-hidden bg-gradient-to-br from-primary/20 to-primary/5">
        {!imageError ? (
          <Image
            src={coverImageUrl}
            alt={sub.title}
            fill
            className="object-cover group-hover:scale-105 transition-transform"
            unoptimized
            onError={() => setImageError(true)}
          />
        ) : (
          <div className="h-full w-full flex items-center justify-center">
            <Music className="h-8 w-8 text-primary/60" />
          </div>
        )}
        {sub.newEpisodeCount > 0 && (
          <div className="absolute top-2 right-2 bg-primary text-primary-foreground text-xs font-medium px-2 py-0.5 rounded-full">
            {sub.newEpisodeCount} new
          </div>
        )}
      </div>
      <div className="flex-1 min-w-0">
        <h4 className="font-medium text-sm truncate group-hover:text-primary transition-colors">
          {sub.title}
        </h4>
        {sub.contentAreas && sub.contentAreas.length > 0 && (
          <p className="text-xs text-muted-foreground truncate">
            {sub.contentAreas.slice(0, 2).join(', ')}
          </p>
        )}
      </div>
    </Link>
  );
}
