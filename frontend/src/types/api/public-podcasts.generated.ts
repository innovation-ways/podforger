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
  latestEpisodeAt: string | null;
  ownerUsername?: string;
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
