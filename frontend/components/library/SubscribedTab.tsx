/**
 * SubscribedTab Component
 * F083: Public Library Subscriptions
 *
 * Tab showing episodes from subscribed podcasts (subscription feed)
 */

'use client';

import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { Rss, Loader2 } from 'lucide-react';
import { useSubscriptionFeed, useMarkViewed } from '@/lib/hooks/useSubscriptions';
import { FeedEpisodeCard } from './FeedEpisodeCard';

/**
 * Subscribed podcasts feed tab
 *
 * Shows a chronological feed of episodes from subscribed podcasts.
 * New episodes are marked with a red dot indicator.
 *
 * Features:
 * - Infinite scroll pagination
 * - Red dot indicator for new episodes
 * - Mark as viewed on click
 * - Empty state with discover CTA
 *
 * @example
 * <SubscribedTab />
 */
export function SubscribedTab() {
  const {
    data,
    isLoading,
    isSuccess,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
  } = useSubscriptionFeed();

  const markViewedMutation = useMarkViewed();

  // Flatten pages into single episode list, filtering out any invalid entries
  const episodes = data?.pages.flatMap((page) => page.items ?? []).filter((ep) => ep != null && ep.episode_id != null) ?? [];

  // Handle episode click - mark as viewed
  const handleEpisodeClick = (episodeId: number) => {
    markViewedMutation.mutate(episodeId);
  };

  // Loading state
  if (isLoading) {
    return (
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
              <Skeleton className="h-3 w-2/3" />
            </div>
          </div>
        ))}
      </div>
    );
  }

  // Empty state
  if (isSuccess && episodes.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <Rss className="h-12 w-12 text-muted-foreground mb-4" />
        <h3 className="text-lg font-medium">No subscriptions yet</h3>
        <p className="text-sm text-muted-foreground mt-1 max-w-md">
          Subscribe to podcasts in the Discover tab to see their latest episodes
          here.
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
    <div className="space-y-4">
      {/* Episode feed */}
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
  );
}
