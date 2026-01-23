/**
 * TypeScript type definitions for Podcast Creation Wizard
 *
 * These types match the backend API schemas and ensure type-safe
 * communication between frontend and backend.
 */

import { DayOfWeek } from '@/lib/utils/date-utils';

/**
 * Import generated types from OpenAPI contract (F058 - Enhanced Podcast API)
 * These types are auto-generated from api-contracts/v1/podcasts-enhanced-api.yaml
 */
import type { components } from '@/src/types/api/podcasts-enhanced.generated';

// Re-export generated types for convenience
export type EnhancedPodcastDetailResponse = components["schemas"]["EnhancedPodcastDetailResponse"];
export type CasterResponseGenerated = components["schemas"]["CasterResponse"];
export type ContentAreaResponseGenerated = components["schemas"]["ContentAreaResponse"];
export type PodcastStatsResponse = components["schemas"]["PodcastStatsResponse"];
export type SegmentResponseGenerated = components["schemas"]["SegmentResponse"];
export type EpisodeMetadataUpdateRequest = components["schemas"]["EpisodeMetadataUpdateRequest"];
export type EpisodeShareResponse = components["schemas"]["EpisodeShareResponse"];
export type ErrorResponse = components["schemas"]["ErrorResponse"];
export type PodcastUpdateRequestGenerated = components["schemas"]["PodcastUpdateRequest"];
export type PodcastResponseGenerated = components["schemas"]["PodcastResponse"];

/**
 * Episode frequency options
 */
export type EpisodeFrequency =
  | 'daily'
  | 'weekly'
  | 'weekly_custom'
  | 'monthly'
  | 'manual';

/**
 * Publication schedule configuration
 * Required for all frequencies EXCEPT manual
 */
export interface PublicationSchedule {
  timeOfDay: string;                       // "HH:MM" format (24-hour)
  timezone?: string;                       // IANA timezone (e.g., "America/New_York"), optional for backward compatibility
  dayOfWeek?: DayOfWeek;                   // Required for weekly (1-7, ISO 8601)
  days?: DayOfWeek[];                      // Required for weekly_custom (1-7, ISO 8601)
  dayOfMonth?: number;                     // Required for monthly (1-31)
  launchBuffer?: number;                   // Minutes before publication (default: 30)
}

/**
 * Segment configuration with duration and enabled state
 */
export interface SegmentConfig {
  enabled: boolean;
  targetDuration: number;                  // Minutes (1-30)
}

/**
 * Complete segment mix configuration
 *
 * Validation rules:
 * 1. If news segment enabled, at least 1 topic segment must be enabled
 * 2. At least one topic segment must be enabled
 * 3. Total duration must account for all enabled segments + transitions + overhead
 * 4. Individual segment durations must be reasonable:
 *    - Intro: ≤5 minutes
 *    - Outro: ≤3 minutes
 *    - Topics: 3-20 minutes each
 */
export interface SegmentMixConfiguration {
  totalTargetDuration: number;             // Total episode duration (minutes)
  segments: {
    introSegment?: SegmentConfig;
    newsSegment?: SegmentConfig;
    topicSegments: SegmentConfig[];        // At least 1 enabled required
    outroSegment?: SegmentConfig;
  };
}

/**
 * Podcast creation request (matches backend schema)
 */
export interface PodcastCreateRequest {
  title: string;                           // 1-200 chars
  description: string;                     // 1-2000 chars
  descriptionLlm?: string;                 // F095: Private AI generation instructions (0-5000 chars)
  language: string;                        // ISO 639-1 code (e.g., "en")
  category?: string;                       // Podcast category
  topicKeywords?: string[];                // Search keywords for content discovery
  coverImageData?: string;                 // Base64 encoded image (optional)
  coverImageUrl?: string;                  // Legacy field (optional)
  status?: 'active' | 'archived';          // Legacy field (optional)
  targetDurationMinutes?: number;          // Total episode duration (optional, deprecated)
  segmentMix: SegmentMixConfiguration | {  // Support legacy format
    includeIntro: boolean;
    includeNews: boolean;
    includeTopics: boolean;
    includeOutro: boolean;
  };
  episodeFrequency: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
  hostId?: number;                         // Caster ID for host
  hostCasterId?: number;                   // Legacy field name
  guestIds?: number[];                     // Array of caster IDs for guests
  guestCasterIds?: number[];               // Legacy field name
  contentAreaIds: number[];                // 1-3 content area IDs
}

/**
 * Content area response from backend
 */
export interface ContentAreaResponse {
  contentAreaId: number;
  name: string;
  slug: string;
  description?: string;
  iconName?: string;
  displayOrder?: number;
  isActive: boolean;
  createdAt: string;                       // ISO 8601 datetime
  updatedAt: string;
  defaultCoverFilename?: string | null;    // F113: Default cover image filename
}

/**
 * Caster reference (master template)
 */
export interface CasterReference {
  casterRefId: number;
  contentAreaSlug: string;
  casterName: string;
  casterBio: string;
  personalityTraits?: string;
  expertiseAreas?: string[];
  voiceFilename: string;
  languageCode: string;
  isActive: boolean;
  hasAvatar: boolean;
  hasVoiceSample: boolean;
  avatarUrl?: string;
  voiceSampleUrl?: string;
  createdAt: string;
  /** F105: Profile picture filename (stored in /assets/caster_pics/) */
  profilePic?: string | null;
}

/**
 * Caster instance (podcast-specific)
 */
export interface CasterInstance {
  id: number;
  podcastId: number;
  casterRefId: number;
  casterType: 'host' | 'guest';
  reference: CasterReference;
  createdAt: string;
}

/**
 * Podcast response from backend
 */
export interface PodcastResponse {
  id: number;
  userId: number;
  title: string;
  description: string;
  language: string;
  category: string;
  topicKeywords: string[];
  coverImageUrl?: string;
  targetDurationMinutes?: number;
  segmentMix: SegmentMixConfiguration;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
  host: CasterInstance;
  guests: CasterInstance[];
  contentAreas: ContentAreaResponse[];
  isPublic: boolean;
  isArchived: boolean;
  createdAt: string;
  updatedAt: string;
  archivedAt?: string;
}

/**
 * Wizard step identifiers (string format for new code)
 */
export type WizardStepString =
  | 'basic-info'
  | 'content-areas'
  | 'casters'
  | 'episode-config'
  | 'review';

/**
 * Wizard step identifiers (numeric format for legacy code)
 */
export type WizardStepNumber = 1 | 2 | 3 | 4 | 5;

/**
 * Wizard step identifiers (supports both string and numeric for compatibility)
 */
export type WizardStep = WizardStepString | WizardStepNumber;

/**
 * Wizard step status
 */
export type StepStatus = 'pending' | 'current' | 'completed' | 'error';

/**
 * Wizard step metadata
 */
export interface WizardStepInfo {
  step: WizardStep;
  title: string;
  description: string;
  status: StepStatus;
  isValid: boolean;
}

/**
 * Complete wizard form data (all steps combined)
 */
export interface WizardFormData {
  // Step 1: Basic Info
  title: string;
  description: string;
  descriptionLlm?: string;                 // F095: Private AI generation instructions
  language: string;
  category?: string;
  topicKeywords?: string[];
  coverImageData?: string;
  coverImagePreview?: string;              // Data URL for preview
  coverImageFile?: File;                   // Legacy field
  coverImageUrl?: string;                  // Legacy field
  isCustomCover?: boolean;                 // F113: Track if user uploaded custom cover

  // Step 2: Content Areas
  contentAreaIds: number[];

  // Step 3: Casters (support both new and legacy field names)
  hostId?: number | null;
  hostCasterId?: number;                   // Legacy field
  guestIds?: number[];
  guestCasterIds?: number[];               // Legacy field

  // Step 4: Episode Configuration
  targetDurationMinutes: number;
  segmentMix: SegmentMixConfiguration | {  // Support legacy format
    includeIntro: boolean;
    includeNews: boolean;
    includeTopics: boolean;
    includeOutro: boolean;
  };
  episodeFrequency: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
}

/**
 * Validation result for any validation check
 */
export interface ValidationResult {
  isValid: boolean;
  errors: string[];
}

/**
 * Field validation result
 */
export interface FieldValidation {
  field: string;
  isValid: boolean;
  errors: string[];
}

/**
 * Form validation result (all fields)
 */
export interface FormValidation {
  isValid: boolean;
  fieldValidations: Record<string, FieldValidation>;
}

/**
 * Wizard validation state (all steps)
 */
export interface WizardValidationState {
  steps: Record<WizardStep, FormValidation>;
  canProceed: boolean;
  currentStepValid: boolean;
}

/**
 * Segment mix validation result with calculated totals
 */
export interface SegmentMixValidationResult extends ValidationResult {
  totalContentMinutes: number;
  totalWithOverhead: number;
  requiredMinimum: number;
}

/**
 * Common IANA timezones for quick selection
 */
export const COMMON_TIMEZONES = [
  { value: 'America/New_York', label: 'Eastern Time (ET)' },
  { value: 'America/Chicago', label: 'Central Time (CT)' },
  { value: 'America/Denver', label: 'Mountain Time (MT)' },
  { value: 'America/Los_Angeles', label: 'Pacific Time (PT)' },
  { value: 'America/Anchorage', label: 'Alaska Time (AKT)' },
  { value: 'Pacific/Honolulu', label: 'Hawaii Time (HT)' },
  { value: 'Europe/London', label: 'London (GMT/BST)' },
  { value: 'Europe/Paris', label: 'Paris (CET/CEST)' },
  { value: 'Europe/Berlin', label: 'Berlin (CET/CEST)' },
  { value: 'Asia/Tokyo', label: 'Tokyo (JST)' },
  { value: 'Asia/Shanghai', label: 'Shanghai (CST)' },
  { value: 'Asia/Dubai', label: 'Dubai (GST)' },
  { value: 'Australia/Sydney', label: 'Sydney (AEDT/AEST)' },
  { value: 'UTC', label: 'UTC' },
] as const;

/**
 * Supported podcast languages
 */
export const SUPPORTED_LANGUAGES = [
  { code: 'en', name: 'English' },
  { code: 'es', name: 'Spanish' },
  { code: 'fr', name: 'French' },
  { code: 'de', name: 'German' },
  { code: 'it', name: 'Italian' },
  { code: 'pt', name: 'Portuguese' },
  { code: 'ja', name: 'Japanese' },
  { code: 'zh', name: 'Chinese' },
  { code: 'ko', name: 'Korean' },
  { code: 'ar', name: 'Arabic' },
] as const;

/**
 * Podcast categories
 */
export const PODCAST_CATEGORIES = [
  'Arts',
  'Business',
  'Comedy',
  'Education',
  'Fiction',
  'Government',
  'Health & Fitness',
  'History',
  'Kids & Family',
  'Leisure',
  'Music',
  'News',
  'Religion & Spirituality',
  'Science',
  'Society & Culture',
  'Sports',
  'Technology',
  'True Crime',
  'TV & Film',
] as const;

/**
 * Default segment mix configuration (30-minute episode)
 */
export function getDefaultSegmentMix(): SegmentMixConfiguration {
  return {
    totalTargetDuration: 30,
    segments: {
      introSegment: {
        enabled: true,
        targetDuration: 2,
      },
      newsSegment: {
        enabled: true,
        targetDuration: 10,
      },
      topicSegments: [
        {
          enabled: true,
          targetDuration: 15,
        },
      ],
      outroSegment: {
        enabled: true,
        targetDuration: 1,
      },
    },
  };
}

/**
 * Default wizard form data (initial state)
 */
export function getDefaultFormData(): WizardFormData {
  return {
    title: '',
    description: '',
    descriptionLlm: '',                      // F095: Empty by default
    language: 'en',
    category: 'Technology',
    topicKeywords: [],
    contentAreaIds: [],
    hostId: null,
    guestIds: [],
    targetDurationMinutes: 30,
    segmentMix: getDefaultSegmentMix(),
    episodeFrequency: 'manual',
  };
}

/**
 * Backward-compatible types (legacy field names)
 * These map to the new PodcastResponse/ContentAreaResponse/CasterReference types
 * but maintain old field names for compatibility with existing code
 */

/**
 * Legacy Podcast type (backward compatible)
 * Uses camelCase to match backend API responses
 * Based on actual API response structure from /api/v1/podcasts
 */
export interface Podcast {
  podcastId: number;
  userId: number;
  title: string;
  description: string;
  descriptionLlm?: string;                 // F095: Private AI generation instructions (owner-only)
  language: string;
  category?: string;
  topicKeywords?: string[];
  coverImageUrl?: string;
  status: 'active' | 'archived';
  targetDurationMinutes: number;
  segmentMix: {
    // Legacy format
    includeIntro?: boolean;
    includeNews?: boolean;
    includeTopics?: boolean;
    includeOutro?: boolean;
    // Database format
    segments?: {
      intro?: { included: boolean; targetMinutes?: number; estimatedMinutes?: number };
      news?: { included: boolean; targetMinutes?: number; estimatedMinutes?: number };
      topics?: { included: boolean; targetMinutes?: number; estimatedMinutes?: number };
      outro?: { included: boolean; targetMinutes?: number; estimatedMinutes?: number };
    };
    totalDurationMinutes?: number;
  } | null;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule?: {
    dayOfWeek?: DayOfWeek;      // ISO 8601: 1-7
    days?: DayOfWeek[];          // For weekly_custom
    dayOfMonth?: number;         // For monthly
    timeOfDay: string;
    timezone?: string;
  } | null;
  hostCasterId: number | null;
  guestCasterIds: number[];
  contentAreaIds: number[];
  isPublic: boolean;
  isActive: boolean;
  episodeStats?: {
    total: number;
    published: number;
    publicCount?: number;  // Completed episodes with is_public=true
    draft: number;
    generating: number;
    lastGeneratedDate?: string | null;
  };
  createdDate: string;              // Primary date field from API
  archivedAt?: string | null;
}

/**
 * Legacy ContentArea type (backward compatible)
 */
export interface ContentArea {
  contentAreaId: number;
  name: string;
  slug: string;
  description?: string;
  iconName?: string;
  displayOrder?: number;
  isActive: boolean;
  createdAt: string;
  updatedAt: string;
  defaultCoverFilename?: string | null;    // F113: Default cover image filename
}

/**
 * Legacy Caster type (backward compatible)
 * ✅ UPDATED: Using camelCase field names from OpenAPI contract
 * Contract: api-contracts/v1/casters-api.yaml
 */
export interface Caster {
  casterId: number;
  casterName: string;
  casterBio?: string;
  personalityTraits?: string;
  expertiseAreas?: string[];
  voiceProvider?: string;
  voiceFilename: string;
  voiceSpeed?: number;
  voicePitch?: number;
  languageCode: string;
  isActive: boolean;
  role?: 'host' | 'guest';
  podcastId?: number;
  createdDate?: string;
  /** F105: Profile picture filename (stored in /assets/caster_pics/) */
  profilePic?: string | null;

  // Legacy fields for backward compatibility
  /** @deprecated Use casterName instead */
  name?: string;
  /** @deprecated Use casterBio instead */
  bio?: string;
  /** @deprecated Field removed from contract */
  personalityPrompt?: string;
  /** @deprecated Field removed from contract */
  voiceId?: string;
  /** @deprecated Field removed from contract */
  avatarUrl?: string;
  /** @deprecated Field removed from contract */
  voiceSampleUrl?: string;
  /** @deprecated Field removed from contract */
  sampleAudioUrl?: string;
}

/**
 * Podcast update request (partial updates allowed)
 */
export interface PodcastUpdateRequest {
  title?: string;
  description?: string;
  descriptionLlm?: string;                 // F095: Private AI generation instructions
  language?: string;
  category?: string;
  topicKeywords?: string[];
  coverImageData?: string;
  segmentMix?: SegmentMixConfiguration;
  episodeFrequency?: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
  hostId?: number;
  guestIds?: number[];
  contentAreaIds?: number[];
  isActive?: boolean;
}

/**
 * Podcast status update request
 */
export interface PodcastStatusUpdate {
  status?: 'active' | 'archived';  // Legacy field
  isArchived?: boolean;
  isPublic?: boolean;
}

/**
 * Cover image upload response
 */
export interface CoverImageUploadResponse {
  url: string;
  previewData: string;
}

/**
 * Language options for podcast creation (backward compatible)
 */
export const LANGUAGE_OPTIONS = SUPPORTED_LANGUAGES.map(lang => ({
  value: lang.code,
  label: lang.name,
}));

/**
 * Episode frequency options with descriptions
 */
export const FREQUENCY_OPTIONS = [
  {
    value: 'daily',
    label: 'Daily',
    description: 'Publish new episode every day at scheduled time',
  },
  {
    value: 'weekly',
    label: 'Weekly',
    description: 'Publish new episode once a week on selected day',
  },
  // Commented out for initial release - enable when custom scheduling is implemented
  // {
  //   value: 'weekly_custom',
  //   label: 'Weekly (Custom)',
  //   description: 'Publish on multiple days of the week',
  // },
  // {
  //   value: 'monthly',
  //   label: 'Monthly',
  //   description: 'Publish once a month on a specific day',
  // },
  {
    value: 'manual',
    label: 'Manual',
    description: 'Generate episodes on-demand (no automated schedule)',
  },
] as const;

/**
 * Days of the week using ISO 8601 standard (1=Monday, 7=Sunday)
 * Compatible with backend API and international standards
 */
export const DAY_OF_WEEK_OPTIONS = [
  { value: 1 as DayOfWeek, label: 'Monday' },
  { value: 2 as DayOfWeek, label: 'Tuesday' },
  { value: 3 as DayOfWeek, label: 'Wednesday' },
  { value: 4 as DayOfWeek, label: 'Thursday' },
  { value: 5 as DayOfWeek, label: 'Friday' },
  { value: 6 as DayOfWeek, label: 'Saturday' },
  { value: 7 as DayOfWeek, label: 'Sunday' },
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

/**
 * Wizard step constants (supports both numeric and string formats)
 * F108: Reordered - Content Areas is now Step 1
 */
export const WIZARD_STEPS = {
  CONTENT_AREAS: 1 as WizardStep,        // F108: Now Step 1 (was Step 4)
  BASIC_INFO: 2 as WizardStep,           // F108: Now Step 2 (was Step 1)
  EPISODE_CONFIG: 3 as WizardStep,       // Unchanged
  CASTERS: 4 as WizardStep,              // F108: Now Step 4 (was Step 3)
  REVIEW: 5 as WizardStep,               // Unchanged
} as const;
