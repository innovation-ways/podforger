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

// F025: Extend EpisodeDetailResponse with publishing fields
// F106: publishedDate for scheduled visibility, publicPublishedDate for library
export interface EpisodeDetailResponse extends Omit<components['schemas']['EpisodeDetailResponse'], 'isPublic' | 'publishedAt'> {
  isPublic: boolean;
  publishedDate: string | null;       // F106: Visibility time
  publicPublishedDate: string | null; // F025: Renamed from publishedAt
}

export type EpisodeSegmentResponse = components['schemas']['EpisodeSegmentResponse'];
export type EpisodeTopicResponse = components['schemas']['EpisodeTopicResponse'];
export type EpisodeArticleResponse = components['schemas']['EpisodeArticleResponse'];
export type EpisodeStatusResponse = components['schemas']['EpisodeStatusResponse'];
export type EpisodeRetryResponse = components['schemas']['EpisodeRetryResponse'];
export type EpisodeStatisticsResponse = components['schemas']['EpisodeStatisticsResponse'];

// Extend RecentEpisodeItem to include isPublic field from backend
// Backend returns this field but OpenAPI spec needs updating
export type RecentEpisodeItem = components['schemas']['RecentEpisodeItem'] & {
  /** Whether the episode is publicly visible in the library */
  isPublic?: boolean;
  /** F106: Timestamp when the episode becomes visible */
  publishedDate?: string | null;
  /** F025: Timestamp when the episode was made public in library */
  publicPublishedDate?: string | null;
};

export type RecentEpisodesResponse = components['schemas']['RecentEpisodesResponse'];
export type EpisodeFilteredListResponse = components['schemas']['EpisodeFilteredListResponse'];

// F025: Public/Private Episode Publishing Types
// F101: Extended with podcast visibility fields
// F106: Extended with scheduled visibility fields
export interface EpisodePublishResponse {
  episodeId: number;
  isPublic: boolean;
  publishedDate: string | null;       // F106: Visibility time
  publicPublishedDate: string | null; // F025: Renamed from publishedAt
  message: string;
  /** F101: True if podcast is private and needs to be made public first */
  requiresPodcastPublic: boolean;
  /** F101: True if podcast visibility changed as a result of this action */
  podcastVisibilityChanged: boolean;
  /** F101: Current visibility state of the podcast after the operation */
  podcastIsPublic: boolean;
}

/** F101: Options for publishing an episode */
export interface PublishEpisodeOptions {
  /** Set to true to make the podcast public when publishing the episode */
  makePodcastPublic?: boolean;
}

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

export interface EpisodeGenerateRequest {
  podcast_id: number;
}

export interface EpisodeGenerateResponse {
  episode_id: number;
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

// ========================================
// F026: Public Library Types
// ========================================

/**
 * Content area information
 */
export interface ContentAreaItem {
  content_area_id: number;
  name: string;
  slug: string;
}

/**
 * Podcast information for public library
 */
export interface PodcastInfo {
  podcast_id: number;
  title: string;
  cover_image_url: string | null;
  content_areas?: ContentAreaItem[];  // May be undefined if podcast has no content areas
}

/**
 * Creator (user) information
 */
export interface CreatorInfo {
  user_id: number;
  first_name: string;
  last_name: string;
  full_name: string;
}

/**
 * Public episode item for library browsing
 */
export interface PublicEpisodeItem {
  episode_id: number;
  podcast_id: number;
  episode_number: number;
  title: string;
  description: string | null;
  status: string;
  audio_file_path: string | null;
  audio_duration_seconds: number | null;
  published_date: string | null;
  podcast: PodcastInfo;
  creator: CreatorInfo;
}

/**
 * Paginated response for public episodes list
 */
export interface PublicEpisodeListResponse {
  items: PublicEpisodeItem[];
  total: number;
  page: number;
  per_page: number;
  pages: number;
  has_next: boolean;
  has_prev: boolean;
}

// ========================================
// Episode Detail Redesign Types
// ========================================

/**
 * Adjacent episode info for navigation
 */
export interface AdjacentEpisodeInfo {
  episodeId: number;
  episodeNumber: number;
  title: string | null;
}

/**
 * Response for adjacent episodes endpoint
 */
export interface AdjacentEpisodesResponse {
  previous: AdjacentEpisodeInfo | null;
  next: AdjacentEpisodeInfo | null;
}

/**
 * Personality traits JSONB structure
 * After security migration, personality_traits is stored as JSONB
 */
export interface PersonalityTraits {
  description?: string;
  [key: string]: any; // Allow additional fields in JSONB
}

/**
 * Caster information for segment display
 */
export interface CasterInfo {
  casterId: number;
  casterName: string;
  casterBio: string | null;
  role: 'host' | 'guest';
  personalityTraits: PersonalityTraits | null;
  expertiseAreas: string[] | null;
  avatarUrl: string;
  languageCode: string;
  /** F105: Profile picture filename (stored in /assets/caster_pics/) */
  profilePic?: string | null;
}

/**
 * Response for episode casters endpoint
 */
export interface EpisodeCastersResponse {
  casters: Record<string, CasterInfo>;
}

/**
 * Segment colors by type for visual differentiation
 */
export const SEGMENT_TYPE_COLORS: Record<SegmentType, { bg: string; border: string; text: string }> = {
  intro: { bg: 'bg-emerald-500/20', border: 'border-emerald-500/50', text: 'text-emerald-400' },
  news: { bg: 'bg-blue-500/20', border: 'border-blue-500/50', text: 'text-blue-400' },
  main_transition: { bg: 'bg-purple-500/20', border: 'border-purple-500/50', text: 'text-purple-400' },
  topic: { bg: 'bg-amber-500/20', border: 'border-amber-500/50', text: 'text-amber-400' },
  quick_transition: { bg: 'bg-slate-500/20', border: 'border-slate-500/50', text: 'text-slate-400' },
  outro: { bg: 'bg-rose-500/20', border: 'border-rose-500/50', text: 'text-rose-400' },
};

/**
 * Get hue-varied color for topic segments
 * Varies the hue slightly for each topic segment to differentiate them
 */
export function getTopicVariantColor(topicIndex: number): { bg: string; border: string; text: string } {
  const variants = [
    { bg: 'bg-amber-500/20', border: 'border-amber-500/50', text: 'text-amber-400' },
    { bg: 'bg-orange-500/20', border: 'border-orange-500/50', text: 'text-orange-400' },
    { bg: 'bg-yellow-500/20', border: 'border-yellow-500/50', text: 'text-yellow-400' },
    { bg: 'bg-lime-500/20', border: 'border-lime-500/50', text: 'text-lime-400' },
  ];
  return variants[topicIndex % variants.length];
}

// ========================================
// F093: Episode Segment Enhancement Types
// ========================================

/**
 * Topic information for topic segments.
 * F093: Episode Segment Enhancement
 */
export interface TopicInfo {
  topicId: number;
  title: string;  // Changed from topicTitle to match backend
  description: string | null;  // Changed from topicDescription to match backend
  references: TopicReference[];  // References are nested inside topicInfo
}

/**
 * Research reference from topic_search_results.
 * F093: Episode Segment Enhancement
 */
export interface TopicReference {
  resultId: number;
  title: string;
  source: string; // Extracted domain (e.g., "mckinsey.com")
  url: string;
  summary: string | null;
  fetchedDate: string; // ISO date string
  relevanceScore: number | null;
}

/**
 * RSS article used in news segment.
 * F093: Episode Segment Enhancement
 */
export interface NewsArticle {
  articleId: number;
  title: string;
  source: string; // Extracted domain (e.g., "techcrunch.com")
  url: string;
  author: string | null;
  publishedDate: string | null; // ISO date string
  summary: string | null;
  articleOrder: number;
}

/**
 * Enhanced episode segment with topic/news details.
 * F093: Episode Segment Enhancement
 * Note: references are nested inside topicInfo, not at segment level
 *
 * Timing fields:
 * - startTimeSeconds: Calculated by backend accounting for delays and crossfade
 * - durationSeconds: Original segment audio duration (from parent type)
 */
export interface EpisodeSegmentEnhanced extends EpisodeSegmentResponse {
  topicInfo?: TopicInfo | null;
  newsArticles?: NewsArticle[] | null;
  /** Segment content start time in the concatenated audio (accounts for delays/crossfade) */
  startTimeSeconds?: number;
}
