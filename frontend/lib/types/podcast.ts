/**
 * TypeScript type definitions for Podcast Management
 * Module: DD-F004
 */

/**
 * Complete podcast data model matching backend schema
 */
export interface Podcast {
  podcastId: number;
  userId: number;
  title: string;
  description: string;
  language: string;
  coverImageUrl?: string;
  status: 'active' | 'archived';
  targetDurationMinutes: number;
  segmentMix: {
    includeIntro: boolean;
    includeNews: boolean;
    includeTopics: boolean;
    includeOutro: boolean;
  };
  episodeFrequency: 'daily' | 'weekly' | 'manual';
  publicationSchedule?: {
    dayOfWeek?: number; // 0-6 (Sunday-Saturday)
    timeOfDay: string; // HH:MM format
  };
  hostCasterId: number;
  guestCasterIds: number[];
  contentAreaIds: number[];
  episodeStats?: {
    total: number;
    published: number;
    draft: number;
    generating: number;
  };
  createdAt: string;
  updatedAt: string;
  archivedAt?: string;
}

/**
 * Content area for user-facing topic selection
 */
export interface ContentArea {
  contentAreaId: number;
  name: string;
  slug: string;
  description: string;
  iconName?: string;
  displayOrder: number;
  isActive: boolean;
}

/**
 * Caster (host or guest) information
 */
export interface Caster {
  casterId: number;
  name: string;
  voiceId: string;
  voiceProvider: string;
  personalityPrompt?: string;
  sampleAudioUrl?: string;
}

/**
 * Wizard form data structure (all 5 steps combined)
 */
export interface WizardFormData {
  // Step 1: Basic Info
  title: string;
  description: string;
  language: string;
  coverImageFile?: File;
  coverImagePreview?: string;
  coverImageUrl?: string;

  // Step 2: Episode Config
  targetDurationMinutes: number;
  segmentMix: {
    includeIntro: boolean;
    includeNews: boolean;
    includeTopics: boolean;
    includeOutro: boolean;
  };
  episodeFrequency: 'daily' | 'weekly' | 'manual';
  publicationSchedule?: {
    dayOfWeek?: number;
    timeOfDay: string;
  };

  // Step 3: Casters
  hostCasterId?: number;
  guestCasterIds: number[];

  // Step 4: Content Areas
  contentAreaIds: number[];
}

/**
 * Podcast creation/update request payload
 */
export interface PodcastCreateRequest {
  title: string;
  description: string;
  language: string;
  coverImageUrl?: string;
  targetDurationMinutes: number;
  segmentMix: {
    includeIntro: boolean;
    includeNews: boolean;
    includeTopics: boolean;
    includeOutro: boolean;
  };
  episodeFrequency: 'daily' | 'weekly' | 'manual';
  publicationSchedule?: {
    dayOfWeek?: number;
    timeOfDay: string;
  };
  hostCasterId: number;
  guestCasterIds: number[];
  contentAreaIds: number[];
  status: 'active' | 'archived';
}

/**
 * Podcast update request (partial updates allowed)
 */
export interface PodcastUpdateRequest extends Partial<PodcastCreateRequest> {}

/**
 * Status toggle request
 */
export interface PodcastStatusUpdate {
  status: 'active' | 'archived';
}

/**
 * Cover image upload response
 */
export interface CoverImageUploadResponse {
  url: string;
}

/**
 * Wizard step numbers (1-5)
 */
export type WizardStep = 1 | 2 | 3 | 4 | 5;

/**
 * Wizard step names for navigation and validation
 */
export const WIZARD_STEPS = {
  BASIC_INFO: 1,
  EPISODE_CONFIG: 2,
  CASTERS: 3,
  CONTENT_AREAS: 4,
  REVIEW: 5,
} as const;

/**
 * Language options for podcast creation
 */
export const LANGUAGE_OPTIONS = [
  { value: 'en', label: 'English' },
  { value: 'es', label: 'Spanish' },
  { value: 'fr', label: 'French' },
  { value: 'de', label: 'German' },
  { value: 'pt', label: 'Portuguese' },
] as const;

/**
 * Episode frequency options
 */
export const FREQUENCY_OPTIONS = [
  { value: 'daily', label: 'Daily', description: 'Publish new episode every day at scheduled time' },
  { value: 'weekly', label: 'Weekly', description: 'Publish new episode once a week on selected day' },
  { value: 'manual', label: 'Manual', description: 'Generate episodes on-demand (no automated schedule)' },
] as const;

/**
 * Days of the week for weekly scheduling
 */
export const DAY_OF_WEEK_OPTIONS = [
  { value: 0, label: 'Sunday' },
  { value: 1, label: 'Monday' },
  { value: 2, label: 'Tuesday' },
  { value: 3, label: 'Wednesday' },
  { value: 4, label: 'Thursday' },
  { value: 5, label: 'Friday' },
  { value: 6, label: 'Saturday' },
] as const;

/**
 * Target duration presets (in minutes)
 */
export const DURATION_PRESETS = [
  { value: 10, label: '10 minutes', description: 'Quick daily digest' },
  { value: 15, label: '15 minutes', description: 'Short commute length' },
  { value: 20, label: '20 minutes', description: 'Standard news format' },
  { value: 30, label: '30 minutes', description: 'Deep dive format' },
  { value: 45, label: '45 minutes', description: 'Extended discussion' },
  { value: 60, label: '60 minutes', description: 'Full hour show' },
] as const;
