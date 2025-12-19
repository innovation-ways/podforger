/**
 * Public Podcasts API Types
 * F083: Public Library Subscriptions
 *
 * Re-export and extend types from podcasts-core for public podcast listing
 */

import type { components } from './podcasts-core.generated';

// Re-export types from podcasts-core
export type PublicPodcastSummary = components['schemas']['PublicPodcastSummary'];
export type PublicPodcastDetail = components['schemas']['PublicPodcastDetail'];

// Extended response types for the Discover tab
export interface PublicPodcastListResponse {
  podcasts: PublicPodcastForDiscover[];
  total: number;
  limit: number;
  offset: number;
}

// Extended podcast type with subscriber count for Discover tab
export interface PublicPodcastForDiscover {
  id: number;
  title: string;
  description: string | null;
  coverImageUrl: string | null;
  subscriberCount: number;
  episodeCount: number;
  targetDurationMinutes: number | null;
  latestEpisodeAt: string | null;
  ownerUsername?: string;
  ownerDisplayName?: string;
  languageCode?: string;
  topicKeywords?: string[];
}

// Query parameters for listing public podcasts
export interface PublicPodcastListParams {
  search?: string;
  language?: string;
  topic?: string;
  orderBy?: 'createdAt' | 'title' | 'episodeCount';
  orderDirection?: 'asc' | 'desc';
  limit?: number;
  offset?: number;
}


// =============================================================================
// F083: Public Podcast Episodes Types
// =============================================================================

// Episode list item for public podcast
export interface PublicEpisodeListItem {
  episodeId: number;
  episodeNumber: number;
  title: string | null;
  description: string | null;
  audioDurationSeconds: number | null;
  publishedAt: string | null;
  createdAt: string;
}

// Response for episode list
export interface PublicEpisodeListResponse {
  episodes: PublicEpisodeListItem[];
  total: number;
  limit: number;
  offset: number;
}

// Segment in public episode detail
export interface PublicSegment {
  segmentId: number;
  segmentType: string;
  segmentOrder: number;
  scriptText: string | null;
  participatingCasters: number[];
  audioDurationSeconds: number | null;
  topicId: number | null;
}

// Research source for topic
export interface PublicResearchSource {
  sourceId: number;
  url: string;
  title: string;
  description: string | null;
}

// Topic in public episode detail
export interface PublicTopic {
  topicId: number;
  title: string;
  description: string | null;
  researchSources: PublicResearchSource[];
}

// Full episode detail response
export interface PublicEpisodeDetailResponse {
  episodeId: number;
  podcastId: number;
  podcastTitle: string;
  episodeNumber: number;
  title: string | null;
  description: string | null;
  status: string;
  audioDurationSeconds: number | null;
  publishedAt: string | null;
  createdAt: string;
  segments: PublicSegment[];
  topics: PublicTopic[];
}

// =============================================================================
// F091: Landing Page Podcasts Types
// =============================================================================

// Latest episode info for landing page
export interface LandingPageEpisode {
  episode_id: number;
  title: string;
  description: string | null;
  duration_seconds: number | null;
  audio_url: string | null;
  published_at: string | null;
}

// Podcast for landing page display
export interface LandingPagePodcast {
  podcast_id: number;
  title: string;
  description: string | null;
  cover_image_url: string | null;
  subscriber_count: number;
  total_play_count: number;
  latest_episode: LandingPageEpisode | null;
}

// Landing page podcasts response
export interface LandingPageResponse {
  podcasts: LandingPagePodcast[];
  total: number;
}
