/**
 * Wizard Form Validation Functions
 *
 * Implements all validation rules for podcast creation wizard:
 * - Publication schedule validation (all frequencies)
 * - Segment mix validation (4 rules)
 * - Complete request validation
 */

import type {
  PublicationSchedule,
  SegmentMixConfiguration,
  PodcastCreateRequest,
  ValidationResult,
  SegmentMixValidationResult,
  EpisodeFrequency,
  SegmentConfig,
} from '@/lib/types/wizard';

/**
 * Validate publication schedule based on episode frequency
 *
 * @param frequency - Episode frequency type
 * @param schedule - Publication schedule configuration
 * @returns Validation result with errors if any
 */
export function validatePublicationSchedule(
  frequency: EpisodeFrequency,
  schedule: PublicationSchedule
): ValidationResult {
  const errors: string[] = [];

  // Validate time format (HH:MM, 24-hour)
  const timeRegex = /^([01]\d|2[0-3]):([0-5]\d)$/;
  if (!schedule.timeOfDay || !timeRegex.test(schedule.timeOfDay)) {
    errors.push('Time of day must be in HH:MM format (24-hour)');
  }

  // Validate timezone is provided
  if (!schedule.timezone || schedule.timezone.trim() === '') {
    errors.push('Timezone is required');
  }

  // Frequency-specific validation
  switch (frequency) {
    case 'daily':
      // Daily should only have timeOfDay and timezone
      if (schedule.dayOfWeek !== undefined || schedule.days !== undefined || schedule.dayOfMonth !== undefined) {
        errors.push('Daily frequency only requires timeOfDay and timezone');
      }
      break;

    case 'weekly':
      // Weekly requires dayOfWeek (1-7, ISO 8601)
      if (schedule.dayOfWeek === undefined || schedule.dayOfWeek < 1 || schedule.dayOfWeek > 7) {
        errors.push('Weekly frequency requires dayOfWeek (1-7, ISO 8601)');
      }
      // Should not have days array or dayOfMonth
      if (schedule.days !== undefined || schedule.dayOfMonth !== undefined) {
        errors.push('Weekly frequency only requires timeOfDay, timezone, and dayOfWeek');
      }
      break;

    case 'weekly_custom':
      // Weekly custom requires days array (1-7, ISO 8601)
      if (!schedule.days || schedule.days.length === 0) {
        errors.push('Weekly custom frequency requires at least one day');
      } else {
        // Validate all days are in range 1-7
        const invalidDays = schedule.days.filter(d => d < 1 || d > 7);
        if (invalidDays.length > 0) {
          errors.push(`Invalid days: ${invalidDays.join(', ')} (must be 1-7, ISO 8601)`);
        }
      }
      // Should not have dayOfWeek or dayOfMonth
      if (schedule.dayOfWeek !== undefined || schedule.dayOfMonth !== undefined) {
        errors.push('Weekly custom frequency only requires timeOfDay, timezone, and days');
      }
      break;

    case 'monthly':
      // Monthly requires dayOfMonth (1-31)
      if (schedule.dayOfMonth === undefined || schedule.dayOfMonth < 1 || schedule.dayOfMonth > 31) {
        errors.push('Monthly frequency requires dayOfMonth (1-31)');
      }
      // Should not have dayOfWeek or days
      if (schedule.dayOfWeek !== undefined || schedule.days !== undefined) {
        errors.push('Monthly frequency only requires timeOfDay, timezone, and dayOfMonth');
      }
      break;

    case 'manual':
      // Manual should not have any schedule fields beyond timeOfDay and timezone
      // (manual episodes are generated on-demand, not scheduled)
      break;
  }

  return {
    isValid: errors.length === 0,
    errors,
  };
}

/**
 * Validate segment mix configuration
 *
 * Rules:
 * 1. If news segment enabled, at least 1 topic segment must be enabled
 * 2. At least one topic segment must be enabled
 * 3. Total duration must account for all enabled segments + transitions + overhead
 * 4. Individual segment durations must be reasonable
 *
 * @param segmentMix - Segment mix configuration
 * @returns Validation result with calculated durations
 */
export function validateSegmentMix(
  segmentMix: SegmentMixConfiguration
): SegmentMixValidationResult {
  const errors: string[] = [];

  // Calculate total content duration
  let totalContentMinutes = 0;
  const segments = segmentMix.segments;

  // Add intro segment
  if (segments.introSegment?.enabled) {
    totalContentMinutes += segments.introSegment.targetDuration;

    // Rule 4: Intro should not exceed 5 minutes
    if (segments.introSegment.targetDuration > 5) {
      errors.push('Intro segment duration should not exceed 5 minutes');
    }
  }

  // Add news segment
  if (segments.newsSegment?.enabled) {
    totalContentMinutes += segments.newsSegment.targetDuration;
  }

  // Add topic segments
  const enabledTopics = segments.topicSegments.filter((t: SegmentConfig) => t.enabled);
  enabledTopics.forEach((topic: SegmentConfig, index: number) => {
    totalContentMinutes += topic.targetDuration;

    // Rule 4: Topics should be 3-20 minutes
    if (topic.targetDuration < 3) {
      errors.push(`Topic segment ${index + 1} duration should be at least 3 minutes`);
    }
    if (topic.targetDuration > 20) {
      errors.push(`Topic segment ${index + 1} duration should not exceed 20 minutes`);
    }
  });

  // Add outro segment
  if (segments.outroSegment?.enabled) {
    totalContentMinutes += segments.outroSegment.targetDuration;

    // Rule 4: Outro should not exceed 3 minutes
    if (segments.outroSegment.targetDuration > 3) {
      errors.push('Outro segment duration should not exceed 3 minutes');
    }
  }

  // Rule 1: If news enabled, at least 1 topic must be enabled
  if (segments.newsSegment?.enabled && enabledTopics.length === 0) {
    errors.push('When news segment is enabled, at least one topic segment must be enabled');
  }

  // Rule 2: At least one topic segment must be enabled
  if (enabledTopics.length === 0) {
    errors.push('At least one topic segment must be enabled');
  }

  // Rule 3: Total duration validation
  // Transition overhead: 0.5 minutes per topic segment
  const transitionCount = enabledTopics.length > 0 ? enabledTopics.length : 1;
  const transitionOverhead = transitionCount * 0.5;

  // Audio processing overhead: 3 minutes
  const processingOverhead = 3;

  const totalWithOverhead = totalContentMinutes + transitionOverhead + processingOverhead;
  const requiredMinimum = totalWithOverhead;

  if (segmentMix.totalTargetDuration < requiredMinimum) {
    errors.push(
      `Total duration (${segmentMix.totalTargetDuration}min) must be at least ${requiredMinimum.toFixed(1)}min ` +
      `(segments: ${totalContentMinutes}min + transitions: ${transitionOverhead.toFixed(1)}min + overhead: ${processingOverhead}min)`
    );
  }

  return {
    isValid: errors.length === 0,
    errors,
    totalContentMinutes,
    totalWithOverhead,
    requiredMinimum,
  };
}

/**
 * Validate complete podcast creation request
 *
 * @param request - Podcast creation request data
 * @returns Validation result with all errors
 */
export function validatePodcastCreateRequest(
  request: PodcastCreateRequest
): ValidationResult {
  const errors: string[] = [];

  // Title validation
  if (!request.title || request.title.trim() === '') {
    errors.push('Title is required');
  } else if (request.title.length < 1 || request.title.length > 200) {
    errors.push('Title must be between 1 and 200 characters');
  }

  // Description validation
  if (!request.description || request.description.trim() === '') {
    errors.push('Description is required');
  } else if (request.description.length < 1 || request.description.length > 2000) {
    errors.push('Description must be between 1 and 2000 characters');
  }

  // Language validation (ISO 639-1: 2-letter code)
  if (!request.language || !/^[a-z]{2}$/.test(request.language)) {
    errors.push('Language must be a valid 2-letter ISO 639-1 code');
  }

  // Category validation
  if (!request.category || request.category.trim() === '') {
    errors.push('Category is required');
  }

  // Topic keywords validation (optional but must be array)
  if (!Array.isArray(request.topicKeywords)) {
    errors.push('Topic keywords must be an array');
  } else if (request.topicKeywords.length === 0) {
    errors.push('At least one topic keyword is required');
  }

  // Content areas validation (1-3 required)
  if (!Array.isArray(request.contentAreaIds) || request.contentAreaIds.length === 0) {
    errors.push('At least one content area is required');
  } else if (request.contentAreaIds.length > 3) {
    errors.push('Maximum of 3 content areas allowed');
  }

  // Host validation
  if (!request.hostId || request.hostId <= 0) {
    errors.push('Host is required');
  }

  // Guest validation (optional but must be array)
  if (!Array.isArray(request.guestIds)) {
    errors.push('Guest IDs must be an array (can be empty)');
  }

  // Segment mix validation
  if (!request.segmentMix) {
    errors.push('Segment mix configuration is required');
  } else if ('segments' in request.segmentMix) {
    const segmentValidation = validateSegmentMix(request.segmentMix);
    if (!segmentValidation.isValid) {
      errors.push(...segmentValidation.errors);
    }
  }

  // Episode frequency validation
  if (!request.episodeFrequency) {
    errors.push('Episode frequency is required');
  } else if (request.episodeFrequency !== 'manual') {
    // Non-manual frequencies require publication schedule
    if (!request.publicationSchedule) {
      errors.push('Publication schedule is required for non-manual frequencies');
    } else {
      const scheduleValidation = validatePublicationSchedule(
        request.episodeFrequency,
        request.publicationSchedule
      );
      if (!scheduleValidation.isValid) {
        errors.push(...scheduleValidation.errors);
      }
    }
  }

  return {
    isValid: errors.length === 0,
    errors,
  };
}

/**
 * Validate individual field with custom rules
 *
 * @param field - Field name
 * @param value - Field value
 * @param rules - Validation rules to apply
 * @returns Validation result for the field
 */
export function validateField(
  field: string,
  value: any,
  rules: Array<(value: any) => string | null>
): ValidationResult {
  const errors: string[] = [];

  for (const rule of rules) {
    const error = rule(value);
    if (error) {
      errors.push(error);
    }
  }

  return {
    isValid: errors.length === 0,
    errors,
  };
}

/**
 * Common validation rules
 */
export const ValidationRules = {
  required: (value: any): string | null => {
    if (value === null || value === undefined || value === '') {
      return 'This field is required';
    }
    return null;
  },

  minLength: (min: number) => (value: string): string | null => {
    if (value && value.length < min) {
      return `Must be at least ${min} characters`;
    }
    return null;
  },

  maxLength: (max: number) => (value: string): string | null => {
    if (value && value.length > max) {
      return `Must be at most ${max} characters`;
    }
    return null;
  },

  range: (min: number, max: number) => (value: number): string | null => {
    if (value < min || value > max) {
      return `Must be between ${min} and ${max}`;
    }
    return null;
  },

  pattern: (regex: RegExp, message: string) => (value: string): string | null => {
    if (value && !regex.test(value)) {
      return message;
    }
    return null;
  },

  arrayLength: (min: number, max?: number) => (value: any[]): string | null => {
    if (!Array.isArray(value)) {
      return 'Must be an array';
    }
    if (value.length < min) {
      return `Must have at least ${min} item${min !== 1 ? 's' : ''}`;
    }
    if (max !== undefined && value.length > max) {
      return `Must have at most ${max} item${max !== 1 ? 's' : ''}`;
    }
    return null;
  },

  email: (value: string): string | null => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (value && !emailRegex.test(value)) {
      return 'Must be a valid email address';
    }
    return null;
  },

  url: (value: string): string | null => {
    try {
      new URL(value);
      return null;
    } catch {
      return 'Must be a valid URL';
    }
  },
};
