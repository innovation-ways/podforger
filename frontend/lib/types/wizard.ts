/**
 * TypeScript type definitions for Podcast Creation Wizard
 *
 * These types match the backend API schemas and ensure type-safe
 * communication between frontend and backend.
 */

import { DayOfWeek } from '@/lib/utils/date-utils';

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
  timezone: string;                        // IANA timezone (e.g., "America/New_York")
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
  language: string;                        // ISO 639-1 code (e.g., "en")
  category: string;                        // Podcast category
  topicKeywords: string[];                 // Search keywords for content discovery
  coverImageData?: string;                 // Base64 encoded image (optional)
  targetDurationMinutes?: number;          // Total episode duration (optional, deprecated)
  segmentMix: SegmentMixConfiguration;
  episodeFrequency: EpisodeFrequency;
  publicationSchedule?: PublicationSchedule;
  hostId: number;                          // Caster ID for host
  guestIds: number[];                      // Array of caster IDs for guests
  contentAreaIds: number[];                // 1-3 content area IDs
}

/**
 * Content area response from backend
 */
export interface ContentAreaResponse {
  id: number;
  name: string;
  slug: string;
  description?: string;
  isActive: boolean;
  createdAt: string;                       // ISO 8601 datetime
  updatedAt: string;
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
  avatarUrl?: string;
  voiceSampleUrl?: string;
  createdAt: string;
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
 * Wizard step identifiers
 */
export type WizardStep =
  | 'basic-info'
  | 'content-areas'
  | 'casters'
  | 'episode-config'
  | 'review';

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
  language: string;
  category: string;
  topicKeywords: string[];
  coverImageData?: string;
  coverImagePreview?: string;              // Data URL for preview

  // Step 2: Content Areas
  contentAreaIds: number[];

  // Step 3: Casters
  hostId: number | null;
  guestIds: number[];

  // Step 4: Episode Configuration
  targetDurationMinutes: number;
  segmentMix: SegmentMixConfiguration;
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
