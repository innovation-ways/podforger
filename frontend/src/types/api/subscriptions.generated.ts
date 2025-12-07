/**
 * TypeScript Types for Subscription API
 * F083: Public Library Subscriptions
 *
 * Generated from OpenAPI contract in DD-F083-Public-Library-Subscriptions.md
 */

// ============================================================================
// Subscription Types
// ============================================================================

/**
 * Response when subscribing to a podcast
 */
export interface SubscriptionResponse {
  subscriptionId: number;
  podcastId: number;
  subscribedAt: string;
  message: string;
}

/**
 * Generic message response
 */
export interface MessageResponse {
  message: string;
}

/**
 * Subscribed podcast with metadata
 */
export interface SubscribedPodcast {
  subscriptionId: number;
  podcastId: number;
  title: string;
  description: string | null;
  coverImageUrl: string | null;
  contentAreas: string[];
  subscribedAt: string;
  latestEpisodeAt: string | null;
  /** Number of unseen episodes since subscribing */
  newEpisodeCount: number;
}

/**
 * List of subscribed podcasts response
 */
export interface SubscriptionListResponse {
  subscriptions: SubscribedPodcast[];
  total: number;
  limit: number;
  offset: number;
}

// ============================================================================
// Feed Types
// ============================================================================

/**
 * Episode in subscription feed with podcast info
 */
export interface FeedEpisode {
  episodeId: number;
  title: string;
  description: string | null;
  audioFilePath: string | null;
  duration: number | null;
  publishedAt: string;
  /** True if user hasn't viewed this episode */
  isNew: boolean;
  podcast: {
    podcastId: number;
    title: string;
    coverImageUrl: string | null;
  };
}

/**
 * Subscription feed response with pagination
 */
export interface SubscriptionFeedResponse {
  episodes: FeedEpisode[];
  total: number;
  limit: number;
  offset: number;
  hasMore: boolean;
}

/**
 * Unread episode count response
 */
export interface UnreadCountResponse {
  /** Number of unread episodes */
  unreadCount: number;
}

// ============================================================================
// Play Tracking Types
// ============================================================================

/**
 * Response when recording a play
 */
export interface PlayRecordedResponse {
  message: string;
  /** User's total play count for this episode */
  playCount: number;
}

// ============================================================================
// Stats Types (for podcast owners)
// ============================================================================

/**
 * Episode statistics for podcast owner
 */
export interface EpisodeStats {
  episodeId: number;
  title: string;
  playCount: number;
  publishedAt: string | null;
}

/**
 * Podcast statistics response (owner only)
 */
export interface PodcastStatsResponse {
  podcastId: number;
  title: string;
  subscriberCount: number;
  totalPlayCount: number;
  episodes: EpisodeStats[];
}

/**
 * Public podcast with stats for My Podcasts tab
 */
export interface MyPublicPodcast {
  podcastId: number;
  title: string;
  coverImageUrl: string | null;
  subscriberCount: number;
  totalPlayCount: number;
  episodeCount: number;
  latestEpisodeAt: string | null;
}

/**
 * My public podcasts list response
 */
export interface MyPublicPodcastsResponse {
  podcasts: MyPublicPodcast[];
  total: number;
}

// ============================================================================
// Query Parameter Types
// ============================================================================

/**
 * Parameters for subscription list query
 */
export interface SubscriptionListParams {
  limit?: number;
  offset?: number;
}

/**
 * Parameters for subscription feed query
 */
export interface SubscriptionFeedParams {
  limit?: number;
  offset?: number;
  podcastId?: number;
}
