/**
 * Zod validation schemas for Podcast Management Module (DD-F004)
 * Used for wizard form validation and API request validation
 */

import { z } from 'zod';

/**
 * Step 1: Basic Info Schema
 */
export const basicInfoSchema = z.object({
  title: z.string()
    .min(3, 'Title must be at least 3 characters')
    .max(100, 'Title must be less than 100 characters')
    .trim(),
  description: z.string()
    .min(10, 'Description must be at least 10 characters')
    .max(500, 'Description must be less than 500 characters')
    .trim(),
  language: z.string()
    .min(2, 'Please select a language')
    .max(5, 'Invalid language code'),
  coverImageFile: z.instanceof(File).optional(),
  coverImagePreview: z.string().url().optional().or(z.literal('')),
  coverImageUrl: z.string().url().optional().or(z.literal('')),
});

/**
 * Step 2: Episode Config Schema
 */
export const episodeConfigSchema = z.object({
  targetDurationMinutes: z.number()
    .int('Duration must be a whole number')
    .min(10, 'Duration must be at least 10 minutes')
    .max(60, 'Duration must be at most 60 minutes'),
  segmentMix: z.object({
    includeIntro: z.boolean(),
    includeNews: z.boolean(),
    includeTopics: z.boolean(),
    includeOutro: z.boolean(),
  }).refine(
    (data) => Object.values(data).some(v => v === true),
    { message: 'At least one segment must be selected' }
  ),
  episodeFrequency: z.enum(['daily', 'weekly', 'manual'], {
    message: 'Please select an episode frequency',
  }),
  publicationSchedule: z.object({
    dayOfWeek: z.number().int().min(0).max(6).optional(),
    timeOfDay: z.string().regex(/^\d{2}:\d{2}$/, 'Time must be in HH:MM format'),
  }).optional(),
}).refine(
  (data) => {
    // Weekly frequency requires day of week
    if (data.episodeFrequency === 'weekly') {
      return data.publicationSchedule?.dayOfWeek !== undefined;
    }
    return true;
  },
  {
    message: 'Day of week is required for weekly frequency',
    path: ['publicationSchedule', 'dayOfWeek'],
  }
).refine(
  (data) => {
    // Daily and weekly require publication schedule
    if (data.episodeFrequency === 'daily' || data.episodeFrequency === 'weekly') {
      return data.publicationSchedule?.timeOfDay !== undefined;
    }
    return true;
  },
  {
    message: 'Publication time is required for automated frequency',
    path: ['publicationSchedule', 'timeOfDay'],
  }
);

/**
 * Step 3: Content Areas Schema
 */
export const contentAreasSchema = z.object({
  contentAreaIds: z.array(z.number())
    .min(1, 'Please select at least one content area')
    .max(3, 'Maximum 3 content areas allowed'),
});

/**
 * Step 4: Casters Schema
 */
export const castersSchema = z.object({
  hostCasterId: z.number().positive('Please select a host caster'),
  guestCasterIds: z.array(z.number())
    .max(10, 'Maximum 10 guest casters allowed')
    .default([]),
});

/**
 * Complete wizard schema (all steps combined)
 */
export const completePodcastSchema = basicInfoSchema
  .merge(episodeConfigSchema)
  .merge(castersSchema)
  .merge(contentAreasSchema);

/**
 * Podcast creation request schema (for API)
 */
export const podcastCreateRequestSchema = z.object({
  title: z.string().min(3).max(100),
  description: z.string().min(10).max(500),
  language: z.string().min(2).max(5),
  coverImageUrl: z.string().url().optional(),
  targetDurationMinutes: z.number().int().min(10).max(60),
  segmentMix: z.object({
    includeIntro: z.boolean(),
    includeNews: z.boolean(),
    includeTopics: z.boolean(),
    includeOutro: z.boolean(),
  }),
  episodeFrequency: z.enum(['daily', 'weekly', 'manual']),
  publicationSchedule: z.object({
    dayOfWeek: z.number().int().min(0).max(6).optional(),
    timeOfDay: z.string().regex(/^\d{2}:\d{2}$/),
  }).optional(),
  hostCasterId: z.number().positive(),
  guestCasterIds: z.array(z.number()),
  contentAreaIds: z.array(z.number()).min(1).max(3),
  status: z.enum(['active', 'archived']).default('active'),
});

/**
 * Podcast update request schema (partial updates allowed)
 */
export const podcastUpdateRequestSchema = podcastCreateRequestSchema.partial();

/**
 * Status update schema
 */
export const podcastStatusUpdateSchema = z.object({
  status: z.enum(['active', 'archived']),
});

/**
 * Cover image file validation schema
 */
export const coverImageFileSchema = z.instanceof(File)
  .refine(
    (file) => file.size <= 5 * 1024 * 1024, // 5MB
    'Image must be less than 5MB'
  )
  .refine(
    (file) => ['image/jpeg', 'image/png', 'image/webp'].includes(file.type),
    'Image must be JPEG, PNG, or WebP format'
  )
  .refine(
    async (file) => {
      // Validate image dimensions (min 400x400, recommended 1400x1400)
      return new Promise<boolean>((resolve) => {
        const img = new Image();
        const url = URL.createObjectURL(file);

        img.onload = () => {
          URL.revokeObjectURL(url);
          resolve(img.width >= 400 && img.height >= 400);
        };

        img.onerror = () => {
          URL.revokeObjectURL(url);
          resolve(false);
        };

        img.src = url;
      });
    },
    'Image must be at least 400x400 pixels'
  );

/**
 * Type inference from schemas
 */
export type BasicInfoFormData = z.infer<typeof basicInfoSchema>;
export type EpisodeConfigFormData = z.infer<typeof episodeConfigSchema>;
export type CastersFormData = z.infer<typeof castersSchema>;
export type ContentAreasFormData = z.infer<typeof contentAreasSchema>;
export type CompletePodcastFormData = z.infer<typeof completePodcastSchema>;
export type PodcastCreateRequest = z.infer<typeof podcastCreateRequestSchema>;
export type PodcastUpdateRequest = z.infer<typeof podcastUpdateRequestSchema>;
export type PodcastStatusUpdate = z.infer<typeof podcastStatusUpdateSchema>;

/**
 * Validation helper functions
 */

/**
 * Validate individual wizard step
 */
export function validateWizardStep(step: number, data: Partial<CompletePodcastFormData>): {
  success: boolean;
  errors?: Record<string, string>;
} {
  try {
    switch (step) {
      case 1:
        basicInfoSchema.parse(data);
        break;
      case 2:
        episodeConfigSchema.parse(data);
        break;
      case 3:
        contentAreasSchema.parse(data);
        break;
      case 4:
        castersSchema.parse(data);
        break;
      case 5:
        completePodcastSchema.parse(data);
        break;
      default:
        throw new Error('Invalid wizard step');
    }
    return { success: true };
  } catch (error) {
    if (error instanceof z.ZodError) {
      const errors: Record<string, string> = {};
      error.issues.forEach((err) => {
        const path = err.path.join('.');
        errors[path] = err.message;
      });
      return { success: false, errors };
    }
    return { success: false, errors: { _form: 'Validation failed' } };
  }
}

/**
 * Check if wizard step is complete and valid
 */
export function isWizardStepComplete(step: number, data: Partial<CompletePodcastFormData>): boolean {
  const result = validateWizardStep(step, data);
  return result.success;
}

/**
 * Get required fields for a wizard step
 */
export function getRequiredFieldsForStep(step: number): string[] {
  switch (step) {
    case 1:
      return ['title', 'description', 'language'];
    case 2:
      return ['targetDurationMinutes', 'segmentMix', 'episodeFrequency'];
    case 3:
      return ['contentAreaIds'];
    case 4:
      return ['hostCasterId'];
    case 5:
      return []; // Review step doesn't add new required fields
    default:
      return [];
  }
}
