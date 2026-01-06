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
 * Episode item in subscription feed (matches backend SubscriptionFeedItem)
 */
export interface FeedEpisode {
  episode_id: number;
  podcast_id: number;
  podcast_title: string;
  podcast_cover_url: string | null;
  episode_number: number;
  title: string | null;
  description: string | null;
  audio_duration_seconds: number | null;
  /** F106: Timestamp when the episode becomes visible */
  published_date: string | null;
  /** F025: Timestamp when the episode was made public (renamed from published_at) */
  public_published_date: string | null;
  play_count: number;
}

/**
 * Subscription feed response with pagination (matches backend SubscriptionFeedResponse)
 */
export interface SubscriptionFeedResponse {
  items: FeedEpisode[];
  total: number;
  page: number;
  per_page: number;
  pages: number;
  has_new_episodes: boolean;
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
  /** F106: Timestamp when the episode becomes visible */
  publishedDate: string | null;
  /** F025: Timestamp when the episode was made public (renamed from publishedAt) */
  publicPublishedDate: string | null;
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
 * Parameters for subscription feed query (matches backend parameters)
 */
export interface SubscriptionFeedParams {
  page?: number;
  perPage?: number;
  podcastId?: number;
}
