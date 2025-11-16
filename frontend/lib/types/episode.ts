/**
 * Episode Management Types
 * TypeScript type definitions for episode management module
 *
 * ✅ UPDATED: Using generated types from OpenAPI contract
 * Contract: api-contracts/v1/episodes-api.yaml
 * Generated: frontend/src/types/api/episodes.generated.ts
 */

// ========================================
// Import Generated Types from Contract
// ========================================

import type { components } from '@/src/types/api/episodes.generated';
import type { components as topicComponents } from '@/src/types/api/topics.generated';

// Main API Types
export type EpisodeGenerationRequest = components['schemas']['EpisodeGenerationRequest'];
export type EpisodeGenerationResponse = components['schemas']['EpisodeGenerationResponse'];
export type EpisodeRegenerateRequest = components['schemas']['EpisodeRegenerateRequest'];

export type EpisodeListItem = components['schemas']['EpisodeListItem'];
export type EpisodeListResponse = components['schemas']['EpisodeListResponse'];
export type EpisodeDetailResponse = components['schemas']['EpisodeDetailResponse'];
export type EpisodeSegmentResponse = components['schemas']['EpisodeSegmentResponse'];
export type EpisodeArticleResponse = components['schemas']['EpisodeArticleResponse'];
export type EpisodeStatusResponse = components['schemas']['EpisodeStatusResponse'];
export type EpisodeRetryResponse = components['schemas']['EpisodeRetryResponse'];
export type EpisodeStatisticsResponse = components['schemas']['EpisodeStatisticsResponse'];

export type RecentEpisodeItem = components['schemas']['RecentEpisodeItem'];
export type RecentEpisodesResponse = components['schemas']['RecentEpisodesResponse'];
export type EpisodeFilteredListResponse = components['schemas']['EpisodeFilteredListResponse'];

// Admin API Types
export type AdminEpisodeCreateRequest = components['schemas']['AdminEpisodeCreateRequest'];
export type AdminEpisodeUpdateRequest = components['schemas']['AdminEpisodeUpdateRequest'];
export type StateTransitionRequest = components['schemas']['StateTransitionRequest'];
export type BulkStateUpdateRequest = components['schemas']['BulkStateUpdateRequest'];
export type BulkDeleteRequest = components['schemas']['BulkDeleteRequest'];

export type AdminEpisodeResponse = components['schemas']['AdminEpisodeResponse'];
export type AdminEpisodeListItem = components['schemas']['AdminEpisodeListItem'];
export type AdminEpisodeDetailResponse = components['schemas']['AdminEpisodeDetailResponse'];
export type StateTransitionResponse = components['schemas']['StateTransitionResponse'];
export type BulkOperationResponse = components['schemas']['BulkOperationResponse'];

// Legacy API Types
export type LegacyEpisodeGenerateRequest = components['schemas']['LegacyEpisodeGenerateRequest'];
export type LegacyEpisodeResponse = components['schemas']['LegacyEpisodeResponse'];

// Error Types
export type ErrorResponse = components['schemas']['ErrorResponse'];

// ========================================
// Type Aliases for Backward Compatibility
// ========================================

/**
 * @deprecated Use EpisodeListItem instead
 * Kept for backward compatibility during migration
 */
export type EpisodeListItemLegacy = EpisodeListItem;

/**
 * @deprecated Use EpisodeDetailResponse instead
 * Kept for backward compatibility during migration
 */
export type EpisodeDetail = EpisodeDetailResponse;

/**
 * @deprecated Use EpisodeSegmentResponse instead
 * Kept for backward compatibility during migration
 */
export type EpisodeSegment = EpisodeSegmentResponse;

// ========================================
// Episode Status and Segment Type Enums
// ========================================

/**
 * Episode Status Enum (11 states)
 * Matches contract enum values
 */
export type EpisodeStatus =
  | 'pending'
  | 'generating_content'
  | 'generating_topics'
  | 'writing_script'
  | 'generating_audio'
  | 'processing_audio'
  | 'concatenating_audio'
  | 'completed'
  | 'failed'
  | 'cancelled'
  | 'archived';

/**
 * Segment Type Enum (6 types)
 * Matches contract enum values
 */
export type SegmentType =
  | 'intro'
  | 'news'
  | 'main_transition'
  | 'topic'
  | 'quick_transition'
  | 'outro';

export interface EpisodeListItem {
  episode_id: number;
  episode_number: number;
  title: string;
  status: EpisodeStatus;
  publish_date: string | null;
  duration_seconds: number | null;
  audio_url: string | null;
  thumbnail_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface CasterInSegment {
  caster_id: number;
  name: string;
  voice_description: string | null;
}

export interface EpisodeSegment {
  episode_segment_id: number;
  segment_type: SegmentType;
  segment_order: number;
  duration_seconds: number | null;
  audio_url: string | null;
  script: string;
  casters: CasterInSegment[];
}

export interface ResearchSource {
  sourceId: number;
  url: string;
  title: string;
  description: string;
  retrievedAt: string;
}

/**
 * Topic response from Topics API
 */
export type TopicResponse = topicComponents['schemas']['TopicResponse'];

/**
 * Episode topic with research sources
 * Extends TopicResponse from Topics API with episode-specific research sources
 * Note: research_sources field comes from Episode Details API, not Topics API
 */
export interface EpisodeTopic extends TopicResponse {
  researchSources: ResearchSource[];
}

export interface SourceArticle {
  article_id: number;
  title: string;
  url: string;
  summary: string;
  published_at: string;
  rss_source: {
    source_id: number;
    name: string;
  };
}

export interface PodcastInEpisode {
  podcast_id: number;
  title: string;
  cover_image_url: string | null;
}

export interface EpisodeDetail {
  episode_id: number;
  episode_number: number;
  title: string;
  status: EpisodeStatus;
  publish_date: string | null;
  duration_seconds: number | null;
  audio_url: string | null;
  thumbnail_url: string | null;
  created_at: string;
  updated_at: string;
  error_message: string | null;

  segments: EpisodeSegment[];
  topics: EpisodeTopic[];
  source_articles: SourceArticle[];
  podcast: PodcastInEpisode;
}

export interface EpisodeGenerateRequest {
  podcast_id: number;
}

export interface EpisodeGenerateResponse {
  episode_id: number;
  message: string;
}

export interface EpisodeRetryResponse {
  message: string;
}

/**
 * Episode filters for list views
 */
export interface EpisodeFilters {
  status?: EpisodeStatus | 'all';
  sortBy?: 'date_desc' | 'date_asc';
  podcastId?: number;
  dateFrom?: string; // YYYY-MM-DD
  dateTo?: string;   // YYYY-MM-DD
}

// ========================================
// Utility Functions
// ========================================

/**
 * Utility function to format episode status for display
 */
export function formatEpisodeStatus(status: EpisodeStatus): string {
  const statusMap: Record<EpisodeStatus, string> = {
    pending: 'Pending',
    generating_content: 'Fetching Content',
    generating_topics: 'Generating Topics',
    writing_script: 'Writing Script',
    generating_audio: 'Generating Audio',
    processing_audio: 'Processing Audio',
    concatenating_audio: 'Finalizing',
    completed: 'Completed',
    failed: 'Failed',
    cancelled: 'Cancelled',
    archived: 'Archived',
  };

  return statusMap[status] || status;
}

/**
 * Utility function to format duration in MM:SS format
 */
export function formatDuration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined) {
    return '--:--';
  }

  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  return `${minutes}:${remainingSeconds.toString().padStart(2, '0')}`;
}

/**
 * Utility function to get episode status color
 */
export function getEpisodeStatusColor(status: EpisodeStatus): string {
  const colorMap: Record<EpisodeStatus, string> = {
    pending: 'gray',
    generating_content: 'blue',
    generating_topics: 'blue',
    writing_script: 'blue',
    generating_audio: 'blue',
    processing_audio: 'blue',
    concatenating_audio: 'blue',
    completed: 'green',
    failed: 'red',
    cancelled: 'orange',
    archived: 'gray',
  };

  return colorMap[status] || 'gray';
}

/**
 * Utility function to check if episode is in progress
 */
export function isEpisodeInProgress(status: EpisodeStatus): boolean {
  return [
    'pending',
    'generating_content',
    'generating_topics',
    'writing_script',
    'generating_audio',
    'processing_audio',
    'concatenating_audio',
  ].includes(status);
}

/**
 * Utility function to get segment type label
 */
export function formatSegmentType(type: SegmentType): string {
  const typeMap: Record<SegmentType, string> = {
    intro: 'Intro',
    news: 'News',
    main_transition: 'Transition',
    topic: 'Topic',
    quick_transition: 'Quick Transition',
    outro: 'Outro',
  };

  return typeMap[type] || type;
}

/**
 * Utility function to get segment type icon
 */
export function getSegmentTypeIcon(type: SegmentType): string {
  const iconMap: Record<SegmentType, string> = {
    intro: '🎙️',
    news: '📰',
    main_transition: '🔀',
    topic: '💡',
    quick_transition: '➡️',
    outro: '👋',
  };

  return iconMap[type] || '🎯';
}
