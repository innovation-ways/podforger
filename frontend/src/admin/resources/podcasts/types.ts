import type { components } from '@/src/types/api/podcasts-wizard.generated';

// Extract types from generated schemas
type PodcastResponse = components['schemas']['PodcastResponse'];
type PodcastCreateRequest = components['schemas']['PodcastCreateRequest'];
type PodcastUpdateRequest = components['schemas']['PodcastUpdateRequest'];
type PodcastListResponse = components['schemas']['PodcastListResponse'];
type GeneratedSegmentConfig = components['schemas']['SegmentConfig'];
type GeneratedSegmentMix = components['schemas']['SegmentMix'];
type GeneratedPublicationSchedule = components['schemas']['PublicationSchedule'];
type CasterReferenceResponse = components['schemas']['CasterReferenceResponse'];
type ContentAreaResponse = components['schemas']['ContentAreaResponse'];
type CoverImageUploadResponse = components['schemas']['CoverImageUploadResponse'];
type ErrorResponse = components['schemas']['ErrorResponse'];
type ValidationError = components['schemas']['ValidationError'];

/**
 * Core Podcast interface matching backend API response
 * All fields use camelCase as defined by Pydantic aliases
 *
 * NOTE: React-Admin requires 'id' field for resource identification.
 * The dataProvider maps podcastId → id automatically.
 */
export interface Podcast {
  id: number; // React-Admin resource ID (mapped from podcastId)
  podcastId?: number; // Original backend field (for direct API calls)
  userId: number;
  title: string;
  description: string | null;
  language: string;
  status: PodcastStatus;
  coverImageUrl: string | null; // ✅ FIXED (was coverImage) - URL path to stored image
  isPublic: boolean; // ✅ NEW - Whether podcast is publicly visible
  isActive: boolean; // ✅ NEW - Whether podcast is active
  targetDurationMinutes: number;
  segmentMix: SegmentMix | null;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule: PublicationSchedule | null;
  hostCasterId: number | null;
  guestCasterIds: number[];
  contentAreaIds: number[];
  createdDate: string; // ✅ FIXED (was createdAt) - ISO 8601 datetime
  archivedAt: string | null; // ISO 8601 datetime or null
}

export type PodcastStatus = 'active' | 'archived';

export type EpisodeFrequency =
  | 'daily'
  | 'weekly'
  | 'weekly_custom'
  | 'monthly'
  | 'manual';

export interface SegmentMix {
  totalDurationMinutes: number;
  segments: {
    intro: SegmentConfig;
    news: SegmentConfig;
    intermission: SegmentConfig;
    topics: SegmentConfig;
    outro: SegmentConfig;
  };
}

export interface SegmentConfig {
  included: boolean;
  estimatedMinutes?: number;
  targetMinutes?: number;
}

export interface PublicationSchedule {
  timeOfDay: string; // HH:MM format (24-hour)
  dayOfWeek?: number; // 1-7 (ISO 8601: 1=Monday, 7=Sunday)
  days?: number[]; // For weekly_custom: array of day numbers
  dayOfMonth?: number; // 1-31 for monthly frequency
}

/**
 * Related entity types
 */
export interface Caster {
  id: number;
  name: string;
  voiceId: string;
  personality: string | null;
}

// Import ContentArea from centralized location
export type { ContentArea } from '../contentAreas/types';

export interface RSSSource {
  id: number;
  name: string;
  feedUrl: string;
  isActive: boolean;
}

/**
 * Form data types for Create/Edit operations
 *
 * NOTE: For cover images:
 * - Request field: coverImageData (base64 string for upload)
 * - Response field: coverImageUrl (URL path to stored image)
 */
export interface PodcastFormData {
  title: string;
  description?: string;
  language: string;
  coverImageData?: string; // Base64 with data URI prefix (for upload)
  targetDurationMinutes: number;
  segmentMix: SegmentMix;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
  hostCasterId?: number;
  guestCasterIds: number[];
  contentAreaIds: number[];
  // rssSourceIds removed - not in Podcasts Wizard contract
}

/**
 * Filter types for list view
 */
export interface PodcastListFilters {
  status?: PodcastStatus;
  language?: string;
  episodeFrequency?: EpisodeFrequency;
}

/**
 * Re-export generated types for convenience
 * These are the contract-compliant types from the Podcasts Wizard API
 */
export type {
  PodcastResponse,
  PodcastCreateRequest,
  PodcastUpdateRequest,
  PodcastListResponse,
  CasterReferenceResponse,
  ContentAreaResponse,
  CoverImageUploadResponse,
  ErrorResponse,
  ValidationError,
  GeneratedSegmentConfig,
  GeneratedSegmentMix,
  GeneratedPublicationSchedule,
};
