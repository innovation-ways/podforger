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
  /** F106: Timestamp when the episode becomes visible */
  publishedDate: string | null;
  /** F025: Timestamp when the episode was made public */
  publicPublishedDate: string | null;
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
  /** F106: Timestamp when the episode becomes visible */
  publishedDate: string | null;
  /** F025: Timestamp when the episode was made public */
  publicPublishedDate: string | null;
  createdAt: string;
  segments: PublicSegment[];
  topics: PublicTopic[];
}

// =============================================================================
// F091: Landing Page Podcasts Types
// =============================================================================

// Caster info for landing page (camelCase to match backend Pydantic output)
export interface LandingPageCaster {
  casterId: number;
  casterName: string;
  role: 'host' | 'guest';
  avatarUrl: string | null;
  personalityTraits: string | null;
}

// Latest episode info for landing page (camelCase to match backend Pydantic output)
export interface LandingPageEpisode {
  episodeId: number;
  title: string;
  description: string | null;
  durationSeconds: number | null;
  audioUrl: string | null;
  /** F106: Timestamp when the episode becomes visible */
  publishedDate: string | null;
  /** F025: Timestamp when the episode was made public */
  publicPublishedDate: string | null;
}

// Podcast for landing page display (camelCase to match backend Pydantic output)
export interface LandingPagePodcast {
  podcastId: number;
  title: string;
  description: string | null;
  coverImageUrl: string | null;
  subscriberCount: number;
  totalPlayCount: number;
  latestEpisode: LandingPageEpisode | null;
  casters: LandingPageCaster[];
}

// Landing page podcasts response
export interface LandingPageResponse {
  podcasts: LandingPagePodcast[];
  total: number;
}
