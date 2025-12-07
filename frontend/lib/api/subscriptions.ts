/**
 * Subscriptions API Client
 * F083: Public Library Subscriptions
 *
 * Provides API functions for subscription management,
 * feed retrieval, and play tracking.
 */

import { apiClient } from './client';
import type {
  SubscriptionResponse,
  SubscriptionListResponse,
  SubscriptionFeedResponse,
  UnreadCountResponse,
  PlayRecordedResponse,
  PodcastStatsResponse,
  MyPublicPodcastsResponse,
  MessageResponse,
  SubscriptionListParams,
  SubscriptionFeedParams,
} from '@/src/types/api/subscriptions.generated';

// ============================================================================
// Subscription Management
// ============================================================================

/**
 * Subscribe to a public podcast
 * @param podcastId - ID of the podcast to subscribe to
 * @returns Subscription response with ID and timestamp
 */
export async function subscribe(podcastId: number): Promise<SubscriptionResponse> {
  return apiClient<SubscriptionResponse>(`/subscriptions/${podcastId}`, {
    method: 'POST',
  });
}

/**
 * Unsubscribe from a podcast
 * @param podcastId - ID of the podcast to unsubscribe from
 * @returns Message response confirming unsubscription
 */
export async function unsubscribe(podcastId: number): Promise<MessageResponse> {
  return apiClient<MessageResponse>(`/subscriptions/${podcastId}`, {
    method: 'DELETE',
  });
}

/**
 * List user's subscribed podcasts
 * @param params - Pagination parameters
 * @returns List of subscribed podcasts with metadata
 */
export async function listSubscriptions(
  params?: SubscriptionListParams
): Promise<SubscriptionListResponse> {
  const searchParams = new URLSearchParams();
  if (params?.limit !== undefined) {
    searchParams.set('limit', String(params.limit));
  }
  if (params?.offset !== undefined) {
    searchParams.set('offset', String(params.offset));
  }

  const queryString = searchParams.toString();
  const url = queryString ? `/subscriptions?${queryString}` : '/subscriptions';

  return apiClient<SubscriptionListResponse>(url);
}

// ============================================================================
// Subscription Feed
// ============================================================================

/**
 * Get episodes from subscribed podcasts
 * @param params - Pagination and filter parameters
 * @returns Feed of episodes with new/viewed status
 */
export async function getSubscriptionFeed(
  params?: SubscriptionFeedParams
): Promise<SubscriptionFeedResponse> {
  const searchParams = new URLSearchParams();
  if (params?.limit !== undefined) {
    searchParams.set('limit', String(params.limit));
  }
  if (params?.offset !== undefined) {
    searchParams.set('offset', String(params.offset));
  }
  if (params?.podcastId !== undefined) {
    searchParams.set('podcast_id', String(params.podcastId));
  }

  const queryString = searchParams.toString();
  const url = queryString ? `/subscriptions/feed?${queryString}` : '/subscriptions/feed';

  return apiClient<SubscriptionFeedResponse>(url);
}

/**
 * Get count of unseen episodes from subscriptions
 * @returns Unread count for red dot indicator
 */
export async function getUnreadCount(): Promise<UnreadCountResponse> {
  return apiClient<UnreadCountResponse>('/subscriptions/unread-count');
}

// ============================================================================
// Episode View & Play Tracking
// ============================================================================

/**
 * Mark an episode as viewed (clears red dot)
 * @param episodeId - ID of the episode to mark as viewed
 * @returns Message response confirming view
 */
export async function markEpisodeViewed(episodeId: number): Promise<MessageResponse> {
  return apiClient<MessageResponse>(`/episodes/${episodeId}/view`, {
    method: 'POST',
  });
}

/**
 * Record a play (30-second threshold reached)
 * @param episodeId - ID of the episode played
 * @returns Play count for the user
 */
export async function recordEpisodePlay(episodeId: number): Promise<PlayRecordedResponse> {
  return apiClient<PlayRecordedResponse>(`/episodes/${episodeId}/play`, {
    method: 'POST',
  });
}

// ============================================================================
// Podcast Stats (Owner Only)
// ============================================================================

/**
 * Get statistics for a podcast (owner only)
 * @param podcastId - ID of the podcast
 * @returns Podcast stats including subscriber count and play counts
 */
export async function getPodcastStats(podcastId: number): Promise<PodcastStatsResponse> {
  return apiClient<PodcastStatsResponse>(`/podcasts/${podcastId}/stats`);
}

/**
 * Get list of user's public podcasts with stats (Pro only)
 * @returns List of public podcasts with subscriber and play counts
 */
export async function getMyPublicPodcasts(): Promise<MyPublicPodcastsResponse> {
  return apiClient<MyPublicPodcastsResponse>('/podcasts/my-public');
}

// ============================================================================
// Convenience Object Export
// ============================================================================

/**
 * Subscriptions API client object
 * Provides all subscription-related API functions
 */
export const subscriptionsApi = {
  subscribe,
  unsubscribe,
  list: listSubscriptions,
  getFeed: getSubscriptionFeed,
  getUnreadCount,
  markViewed: markEpisodeViewed,
  recordPlay: recordEpisodePlay,
  getPodcastStats,
  getMyPublicPodcasts,
};
