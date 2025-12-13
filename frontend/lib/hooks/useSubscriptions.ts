/**
 * useSubscriptions Hooks
 * F083: Public Library Subscriptions
 *
 * React Query hooks for subscription management,
 * feed retrieval, play tracking, and analytics.
 */

'use client';

import { useQuery, useMutation, useQueryClient, useInfiniteQuery } from '@tanstack/react-query';
import { toast } from 'sonner';
import { subscriptionsApi } from '@/lib/api/subscriptions';
import type {
  SubscriptionListResponse,
  SubscriptionFeedResponse,
  UnreadCountResponse,
  SubscriptionResponse,
  PlayRecordedResponse,
  MyPublicPodcastsResponse,
  PodcastStatsResponse,
  MessageResponse,
} from '@/src/types/api/subscriptions.generated';

// ============================================================================
// Query Keys
// ============================================================================

export const subscriptionKeys = {
  all: ['subscriptions'] as const,
  list: (params: { limit: number; offset: number }) =>
    [...subscriptionKeys.all, 'list', params] as const,
  feed: (podcastId?: number) => ['subscription-feed', { podcastId }] as const,
  unreadCount: () => ['unread-count'] as const,
  myPublicPodcasts: () => ['my-public-podcasts'] as const,
  podcastStats: (podcastId: number) => ['podcast-stats', podcastId] as const,
};

// ============================================================================
// Subscription List Hook
// ============================================================================

/**
 * Hook to fetch user's subscribed podcasts
 *
 * @param limit - Maximum items per page (default: 20)
 * @param offset - Pagination offset (default: 0)
 * @returns Query result with subscriptions list
 *
 * @example
 * const { data, isLoading } = useSubscriptions();
 * data?.subscriptions.map(sub => <PodcastCard podcast={sub} />)
 */
export function useSubscriptions(limit = 20, offset = 0) {
  return useQuery<SubscriptionListResponse>({
    queryKey: subscriptionKeys.list({ limit, offset }),
    queryFn: () => subscriptionsApi.list({ limit, offset }),
    staleTime: 1000 * 60 * 5, // 5 minutes
  });
}

// ============================================================================
// Subscription Feed Hook (Infinite Query)
// ============================================================================

/**
 * Hook to fetch subscription feed with infinite scroll support
 *
 * @param podcastId - Optional podcast ID to filter feed
 * @returns Infinite query result with feed items
 *
 * @example
 * const { data, fetchNextPage, hasNextPage } = useSubscriptionFeed();
 * data?.pages.flatMap(page => page.items).map(item => <FeedEpisodeCard episode={item} />)
 */
export function useSubscriptionFeed(podcastId?: number) {
  return useInfiniteQuery<SubscriptionFeedResponse>({
    queryKey: subscriptionKeys.feed(podcastId),
    queryFn: ({ pageParam = 1 }) =>
      subscriptionsApi.getFeed({
        page: pageParam as number,
        perPage: 20,
        podcastId,
      }),
    getNextPageParam: (lastPage) =>
      lastPage.page < lastPage.pages ? lastPage.page + 1 : undefined,
    initialPageParam: 1,
    staleTime: 1000 * 60, // 1 minute
  });
}

// ============================================================================
// Unread Count Hook
// ============================================================================

/**
 * Hook to fetch unread episode count (for red dot indicator)
 *
 * Refetches every minute to keep indicator fresh.
 *
 * @returns Query result with unread count
 *
 * @example
 * const { data } = useUnreadCount();
 * const hasUnread = (data?.count ?? 0) > 0;
 */
export function useUnreadCount() {
  return useQuery<UnreadCountResponse>({
    queryKey: subscriptionKeys.unreadCount(),
    queryFn: () => subscriptionsApi.getUnreadCount(),
    refetchInterval: 60000, // Refetch every minute
    staleTime: 30000, // Consider stale after 30s
  });
}

// ============================================================================
// Subscribe Mutation Hook
// ============================================================================

/**
 * Hook to subscribe to a podcast
 *
 * Invalidates related queries and shows toast notification.
 *
 * @returns Mutation result for subscribing
 *
 * @example
 * const { mutate: subscribe, isPending } = useSubscribe();
 * subscribe(podcastId);
 */
export function useSubscribe() {
  const queryClient = useQueryClient();

  return useMutation<SubscriptionResponse, Error, number>({
    mutationFn: (podcastId: number) => subscriptionsApi.subscribe(podcastId),
    onSuccess: () => {
      // No toast - button text change is sufficient feedback
      queryClient.invalidateQueries({ queryKey: ['subscriptions'] });
      queryClient.invalidateQueries({ queryKey: ['public-podcasts'] });
      queryClient.invalidateQueries({ queryKey: ['unread-count'] });
    },
    onError: (error) => {
      // ApiError from client.ts includes the backend error message in error.message
      console.log('[useSubscribe] Error received:', error.message, error);
      const errorMessage = error.message || 'Failed to subscribe. Please try again.';
      toast.error(errorMessage);
    },
  });
}

// ============================================================================
// Unsubscribe Mutation Hook
// ============================================================================

/**
 * Hook to unsubscribe from a podcast
 *
 * Invalidates related queries and shows toast notification.
 *
 * @returns Mutation result for unsubscribing
 *
 * @example
 * const { mutate: unsubscribe, isPending } = useUnsubscribe();
 * unsubscribe(podcastId);
 */
export function useUnsubscribe() {
  const queryClient = useQueryClient();

  return useMutation<MessageResponse, Error, number>({
    mutationFn: (podcastId: number) => subscriptionsApi.unsubscribe(podcastId),
    onSuccess: () => {
      // No toast - button text change is sufficient feedback
      queryClient.invalidateQueries({ queryKey: ['subscriptions'] });
      queryClient.invalidateQueries({ queryKey: ['subscription-feed'] });
      queryClient.invalidateQueries({ queryKey: ['unread-count'] });
    },
    onError: (error) => {
      // ApiError from client.ts includes the backend error message in error.message
      const errorMessage = error.message || 'Failed to unsubscribe. Please try again.';
      toast.error(errorMessage);
    },
  });
}

// ============================================================================
// Mark Viewed Mutation Hook
// ============================================================================

/**
 * Hook to mark an episode as viewed (clears red dot)
 *
 * Invalidates feed and unread count queries.
 *
 * @returns Mutation result for marking viewed
 *
 * @example
 * const { mutate: markViewed } = useMarkViewed();
 * markViewed(episodeId);
 */
export function useMarkViewed() {
  const queryClient = useQueryClient();

  return useMutation<MessageResponse, Error, number>({
    mutationFn: (episodeId: number) => subscriptionsApi.markViewed(episodeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subscription-feed'] });
      queryClient.invalidateQueries({ queryKey: ['unread-count'] });
    },
  });
}

// ============================================================================
// Record Play Mutation Hook
// ============================================================================

/**
 * Hook to record a play (30-second threshold reached)
 *
 * Called by audio player when user plays 30+ seconds.
 * Frontend should dedupe to prevent multiple calls per session.
 *
 * @returns Mutation result for recording play
 *
 * @example
 * const { mutate: recordPlay } = useRecordPlay();
 * recordPlay(episodeId);
 */
export function useRecordPlay() {
  return useMutation<PlayRecordedResponse, Error, number>({
    mutationFn: (episodeId: number) => subscriptionsApi.recordPlay(episodeId),
  });
}

// ============================================================================
// My Public Podcasts Hook (Pro Only)
// ============================================================================

/**
 * Hook to fetch user's public podcasts with stats
 *
 * Only available to Pro users. Returns 403 for Free users.
 *
 * @returns Query result with public podcasts and stats
 *
 * @example
 * const { data, isLoading, error } = useMyPublicPodcasts();
 * if (error?.response?.status === 403) {
 *   return <UpgradeCTA />;
 * }
 */
export function useMyPublicPodcasts() {
  return useQuery<MyPublicPodcastsResponse, Error & { response?: { status: number } }>({
    queryKey: subscriptionKeys.myPublicPodcasts(),
    queryFn: () => subscriptionsApi.getMyPublicPodcasts(),
    retry: false, // Don't retry on 403 (not Pro)
    staleTime: 1000 * 60 * 5, // 5 minutes
  });
}

// ============================================================================
// Podcast Stats Hook (Owner Only)
// ============================================================================

/**
 * Hook to fetch statistics for a podcast (owner only)
 *
 * @param podcastId - ID of the podcast to get stats for
 * @returns Query result with podcast statistics
 *
 * @example
 * const { data } = usePodcastStats(podcastId);
 * console.log(data?.subscriberCount, data?.totalPlayCount);
 */
export function usePodcastStats(podcastId: number) {
  return useQuery<PodcastStatsResponse>({
    queryKey: subscriptionKeys.podcastStats(podcastId),
    queryFn: () => subscriptionsApi.getPodcastStats(podcastId),
    enabled: !!podcastId,
    staleTime: 1000 * 60 * 5, // 5 minutes
  });
}

// ============================================================================
// Convenience Hook: Check Subscription Status
// ============================================================================

/**
 * Hook to check if user is subscribed to a specific podcast
 *
 * @param podcastId - ID of the podcast to check
 * @returns Boolean indicating subscription status
 *
 * @example
 * const isSubscribed = useIsSubscribed(podcastId);
 */
export function useIsSubscribed(podcastId: number): boolean {
  const { data } = useSubscriptions(100, 0);
  return data?.subscriptions?.some((sub) => sub.podcastId === podcastId) ?? false;
}
