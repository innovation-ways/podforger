/**
 * Core Podcast interface matching backend API response
 * All fields use camelCase as defined by Pydantic aliases
 */
export interface Podcast {
  id: number;
  userId: number;
  title: string;
  description: string | null;
  language: string;
  status: PodcastStatus;
  coverImage: string | null; // Base64 data URI or URL path
  targetDurationMinutes: number;
  segmentMix: SegmentMix;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule: PublicationSchedule | null;
  hostCasterId: number | null;
  guestCasterIds: number[];
  contentAreaIds: number[];
  rssSourceIds: number[];
  createdAt: string; // ISO 8601 datetime
  updatedAt: string; // ISO 8601 datetime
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
 */
export interface PodcastFormData {
  title: string;
  description?: string;
  language: string;
  coverImageData?: string; // Base64 with data URI prefix
  targetDurationMinutes: number;
  segmentMix: SegmentMix;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
  hostCasterId?: number;
  guestCasterIds: number[];
  contentAreaIds: number[];
  rssSourceIds: number[];
}

/**
 * Filter types for list view
 */
export interface PodcastListFilters {
  status?: PodcastStatus;
  language?: string;
  episodeFrequency?: EpisodeFrequency;
}
