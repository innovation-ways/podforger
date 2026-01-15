/**
 * MyPodcastsTab Component
 * F083: Public Library Subscriptions
 *
 * Tab showing analytics for user's public podcasts (Pro tier only)
 */

'use client';

import { Skeleton } from '@/components/ui/skeleton';
import { Radio } from 'lucide-react';
import { useMyPublicPodcasts } from '@/lib/hooks/useSubscriptions';
import { PodcastStatsCard } from './PodcastStatsCard';
import { UpgradeCTA } from './UpgradeCTA';

/**
 * Check if error is a 403 Forbidden (Free tier)
 * ApiError has status as a direct property, not nested under response
 */
function is403Error(error: unknown): boolean {
  if (!error) return false;
  // Handle ApiError format (status is a direct property)
  const apiError = error as { status?: number };
  if (apiError.status === 403) return true;
  // Fallback: check response.status format (axios-style)
  const axiosError = error as { response?: { status?: number } };
  return axiosError.response?.status === 403;
}

/**
 * My public podcasts tab
 *
 * For Pro users:
 * - Shows stats cards for each public podcast
 * - Displays subscriber counts and play counts
 *
 * For Free users:
 * - Shows upgrade CTA to unlock analytics
 *
 * @example
 * <MyPodcastsTab />
 */
export function MyPodcastsTab() {
  const { data, isLoading, isError, error, isSuccess } = useMyPublicPodcasts();

  // Loading state
  if (isLoading) {
    return (
      <div className="space-y-4">
        <h2 className="text-lg font-semibold">Your Public Podcasts</h2>
        <div className="grid gap-4 md:grid-cols-2">
          {[1, 2].map((i) => (
            <div key={i} className="border rounded-lg p-4 animate-pulse">
              <div className="flex items-center gap-4 mb-4">
                <Skeleton className="h-16 w-16 rounded-md" />
                <div className="flex-1 space-y-2">
                  <Skeleton className="h-5 w-2/3" />
                  <Skeleton className="h-3 w-1/3" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <Skeleton className="h-16" />
                <Skeleton className="h-16" />
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  // Free user - show upgrade CTA
  if (isError && is403Error(error)) {
    return <UpgradeCTA />;
  }

  // Pro user with no public podcasts
  if (isSuccess && (!data?.podcasts || data.podcasts.length === 0)) {
    return (
      <div className="space-y-4">
        <h2 className="text-lg font-semibold">Your Public Podcasts</h2>
        <div className="flex flex-col items-center justify-center py-12 text-center border rounded-lg border-dashed">
          <Radio className="h-12 w-12 text-muted-foreground mb-4" />
          <h3 className="text-lg font-medium">No public podcasts</h3>
          <p className="text-sm text-muted-foreground mt-1 max-w-md">
            Make one of your podcasts public to see subscriber and play
            statistics here.
          </p>
        </div>
      </div>
    );
  }

  // Pro user with podcasts - show stats
  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">Your Public Podcasts</h2>
      <div className="grid gap-4 md:grid-cols-2">
        {data?.podcasts.map((podcast) => (
          <PodcastStatsCard key={podcast.podcastId} podcast={podcast} />
        ))}
      </div>
    </div>
  );
}
