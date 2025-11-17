/**
 * 🔴 RED PHASE: Wizard Validation Tests
 *
 * Testing validation for:
 * - PublicationSchedule (all frequencies)
 * - SegmentMix (all 4 rules)
 * - Complete wizard form data
 */

import { describe, it, expect } from 'vitest';
import {
  validatePublicationSchedule,
  validateSegmentMix,
  validatePodcastCreateRequest,
} from '@/lib/validation/wizard-validation';
import type {
  PublicationSchedule,
  SegmentMixConfiguration,
  PodcastCreateRequest,
} from '@/lib/types/wizard';

describe('Wizard Validation', () => {
  describe('validatePublicationSchedule', () => {
    describe('daily frequency', () => {
      it('should pass validation for valid daily schedule', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
        };

        const result = validatePublicationSchedule('daily', schedule);
        expect(result.isValid).toBe(true);
        expect(result.errors).toHaveLength(0);
      });

      it('should reject invalid time format', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '25:00', // Invalid hour
          timezone: 'America/New_York',
        };

        const result = validatePublicationSchedule('daily', schedule);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Time of day must be in HH:MM format (24-hour)');
      });

      it('should reject if dayOfWeek is specified', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
          dayOfWeek: 1,
        };

        const result = validatePublicationSchedule('daily', schedule);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Daily frequency only requires timeOfDay and timezone');
      });
    });

    describe('weekly frequency', () => {
      it('should pass validation for valid weekly schedule', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
          dayOfWeek: 1, // Monday
        };

        const result = validatePublicationSchedule('weekly', schedule);
        expect(result.isValid).toBe(true);
        expect(result.errors).toHaveLength(0);
      });

      it('should require dayOfWeek', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
        };

        const result = validatePublicationSchedule('weekly', schedule);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Weekly frequency requires dayOfWeek (1-7, ISO 8601)');
      });

      it('should validate dayOfWeek range (1-7)', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
          dayOfWeek: 0 as any,
        };

        const result = validatePublicationSchedule('weekly', schedule);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Weekly frequency requires dayOfWeek (1-7, ISO 8601)');
      });

      it('should reject if days array is specified', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
          dayOfWeek: 1,
          days: [1, 2],
        };

        const result = validatePublicationSchedule('weekly', schedule);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Weekly frequency only requires timeOfDay, timezone, and dayOfWeek');
      });
    });

    describe('weekly_custom frequency', () => {
      it('should pass validation for valid weekly_custom schedule', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
          days: [1, 3, 5], // Monday, Wednesday, Friday
        };

        const result = validatePublicationSchedule('weekly_custom', schedule);
        expect(result.isValid).toBe(true);
        expect(result.errors).toHaveLength(0);
      });

      it('should require days array', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
        };

        const result = validatePublicationSchedule('weekly_custom', schedule);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Weekly custom frequency requires at least one day');
      });

      it('should validate days are in range 1-7', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
          days: [0, 8] as any,
        };

        const result = validatePublicationSchedule('weekly_custom', schedule);
        expect(result.isValid).toBe(false);
        expect(result.errors.some(e => e.includes('must be 1-7'))).toBe(true);
      });

      it('should reject empty days array', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
          days: [],
        };

        const result = validatePublicationSchedule('weekly_custom', schedule);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Weekly custom frequency requires at least one day');
      });
    });

    describe('monthly frequency', () => {
      it('should pass validation for valid monthly schedule', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
          dayOfMonth: 15,
        };

        const result = validatePublicationSchedule('monthly', schedule);
        expect(result.isValid).toBe(true);
        expect(result.errors).toHaveLength(0);
      });

      it('should require dayOfMonth', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
        };

        const result = validatePublicationSchedule('monthly', schedule);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Monthly frequency requires dayOfMonth (1-31)');
      });

      it('should validate dayOfMonth range (1-31)', () => {
        const schedule: PublicationSchedule = {
          timeOfDay: '09:00',
          timezone: 'America/New_York',
          dayOfMonth: 32,
        };

        const result = validatePublicationSchedule('monthly', schedule);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Monthly frequency requires dayOfMonth (1-31)');
      });
    });
  });

  describe('validateSegmentMix', () => {
    describe('Rule 1: If news enabled, at least 1 topic must be enabled', () => {
      it('should pass when news enabled and topics enabled', () => {
        const segmentMix: SegmentMixConfiguration = {
          totalTargetDuration: 30,
          segments: {
            newsSegment: { enabled: true, targetDuration: 10 },
            topicSegments: [{ enabled: true, targetDuration: 15 }],
          },
        };

        const result = validateSegmentMix(segmentMix);
        expect(result.isValid).toBe(true);
      });

      it('should fail when news enabled but no topics enabled', () => {
        const segmentMix: SegmentMixConfiguration = {
          totalTargetDuration: 30,
          segments: {
            newsSegment: { enabled: true, targetDuration: 10 },
            topicSegments: [{ enabled: false, targetDuration: 15 }],
          },
        };

        const result = validateSegmentMix(segmentMix);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('When news segment is enabled, at least one topic segment must be enabled');
      });
    });

    describe('Rule 2: At least one topic segment must be enabled', () => {
      it('should pass when at least one topic is enabled', () => {
        const segmentMix: SegmentMixConfiguration = {
          totalTargetDuration: 30,
          segments: {
            topicSegments: [
              { enabled: true, targetDuration: 15 },
              { enabled: false, targetDuration: 10 },
            ],
          },
        };

        const result = validateSegmentMix(segmentMix);
        expect(result.isValid).toBe(true);
      });

      it('should fail when no topics are enabled', () => {
        const segmentMix: SegmentMixConfiguration = {
          totalTargetDuration: 30,
          segments: {
            topicSegments: [
              { enabled: false, targetDuration: 15 },
              { enabled: false, targetDuration: 10 },
            ],
          },
        };

        const result = validateSegmentMix(segmentMix);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('At least one topic segment must be enabled');
      });
    });

    describe('Rule 3: Total duration validation', () => {
      it('should calculate total content duration correctly', () => {
        const segmentMix: SegmentMixConfiguration = {
          totalTargetDuration: 30,
          segments: {
            introSegment: { enabled: true, targetDuration: 2 },
            newsSegment: { enabled: true, targetDuration: 10 },
            topicSegments: [{ enabled: true, targetDuration: 15 }],
            outroSegment: { enabled: true, targetDuration: 1 },
          },
        };

        const result = validateSegmentMix(segmentMix);
        expect(result.totalContentMinutes).toBe(28); // 2 + 10 + 15 + 1
      });

      it('should add transition overhead (0.5 min per topic)', () => {
        const segmentMix: SegmentMixConfiguration = {
          totalTargetDuration: 30,
          segments: {
            topicSegments: [
              { enabled: true, targetDuration: 10 },
              { enabled: true, targetDuration: 10 },
            ],
          },
        };

        const result = validateSegmentMix(segmentMix);
        // 2 topics = 1 minute overhead (0.5 per topic)
        expect(result.totalWithOverhead).toBe(20 + 1 + 3); // content + transitions + processing
      });

      it('should fail when total exceeds target duration', () => {
        const segmentMix: SegmentMixConfiguration = {
          totalTargetDuration: 10, // Too short
          segments: {
            introSegment: { enabled: true, targetDuration: 2 },
            newsSegment: { enabled: true, targetDuration: 10 },
            topicSegments: [{ enabled: true, targetDuration: 15 }],
            outroSegment: { enabled: true, targetDuration: 1 },
          },
        };

        const result = validateSegmentMix(segmentMix);
        expect(result.isValid).toBe(false);
        expect(result.errors.some(e => e.includes('must be at least'))).toBe(true);
      });
    });

    describe('Rule 4: Individual segment duration limits', () => {
      it('should fail if intro exceeds 5 minutes', () => {
        const segmentMix: SegmentMixConfiguration = {
          totalTargetDuration: 30,
          segments: {
            introSegment: { enabled: true, targetDuration: 6 },
            topicSegments: [{ enabled: true, targetDuration: 15 }],
          },
        };

        const result = validateSegmentMix(segmentMix);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Intro segment duration should not exceed 5 minutes');
      });

      it('should fail if outro exceeds 3 minutes', () => {
        const segmentMix: SegmentMixConfiguration = {
          totalTargetDuration: 30,
          segments: {
            outroSegment: { enabled: true, targetDuration: 4 },
            topicSegments: [{ enabled: true, targetDuration: 15 }],
          },
        };

        const result = validateSegmentMix(segmentMix);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Outro segment duration should not exceed 3 minutes');
      });

      it('should fail if topic less than 3 minutes', () => {
        const segmentMix: SegmentMixConfiguration = {
          totalTargetDuration: 30,
          segments: {
            topicSegments: [{ enabled: true, targetDuration: 2 }],
          },
        };

        const result = validateSegmentMix(segmentMix);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Topic segment 1 duration should be at least 3 minutes');
      });

      it('should fail if topic exceeds 20 minutes', () => {
        const segmentMix: SegmentMixConfiguration = {
          totalTargetDuration: 30,
          segments: {
            topicSegments: [{ enabled: true, targetDuration: 25 }],
          },
        };

        const result = validateSegmentMix(segmentMix);
        expect(result.isValid).toBe(false);
        expect(result.errors).toContain('Topic segment 1 duration should not exceed 20 minutes');
      });
    });
  });

  describe('validatePodcastCreateRequest', () => {
    const validRequest: PodcastCreateRequest = {
      title: 'Test Podcast',
      description: 'A test podcast description',
      language: 'en',
      category: 'Technology',
      topicKeywords: ['tech', 'news'],
      segmentMix: {
        totalTargetDuration: 30,
        segments: {
          introSegment: { enabled: true, targetDuration: 2 },
          topicSegments: [{ enabled: true, targetDuration: 15 }],
          outroSegment: { enabled: true, targetDuration: 1 },
        },
      },
      episodeFrequency: 'manual',
      hostId: 1,
      guestIds: [],
      contentAreaIds: [1],
    };

    it('should pass validation for valid request', () => {
      const result = validatePodcastCreateRequest(validRequest);
      expect(result.isValid).toBe(true);
      expect(result.errors).toHaveLength(0);
    });

    it('should require title', () => {
      const request = { ...validRequest, title: '' };
      const result = validatePodcastCreateRequest(request);
      expect(result.isValid).toBe(false);
      expect(result.errors).toContain('Title is required');
    });

    it('should enforce title length (1-200 chars)', () => {
      const request = { ...validRequest, title: 'a'.repeat(201) };
      const result = validatePodcastCreateRequest(request);
      expect(result.isValid).toBe(false);
      expect(result.errors).toContain('Title must be between 1 and 200 characters');
    });

    it('should require description', () => {
      const request = { ...validRequest, description: '' };
      const result = validatePodcastCreateRequest(request);
      expect(result.isValid).toBe(false);
      expect(result.errors).toContain('Description is required');
    });

    it('should enforce description length (1-2000 chars)', () => {
      const request = { ...validRequest, description: 'a'.repeat(2001) };
      const result = validatePodcastCreateRequest(request);
      expect(result.isValid).toBe(false);
      expect(result.errors).toContain('Description must be between 1 and 2000 characters');
    });

    it('should validate language is ISO 639-1 code', () => {
      const request = { ...validRequest, language: 'eng' };
      const result = validatePodcastCreateRequest(request);
      expect(result.isValid).toBe(false);
      expect(result.errors).toContain('Language must be a valid 2-letter ISO 639-1 code');
    });

    it('should require at least one content area', () => {
      const request = { ...validRequest, contentAreaIds: [] };
      const result = validatePodcastCreateRequest(request);
      expect(result.isValid).toBe(false);
      expect(result.errors).toContain('At least one content area is required');
    });

    it('should limit content areas to 3', () => {
      const request = { ...validRequest, contentAreaIds: [1, 2, 3, 4] };
      const result = validatePodcastCreateRequest(request);
      expect(result.isValid).toBe(false);
      expect(result.errors).toContain('Maximum of 3 content areas allowed');
    });

    it('should require hostId', () => {
      const request = { ...validRequest, hostId: 0 };
      const result = validatePodcastCreateRequest(request);
      expect(result.isValid).toBe(false);
      expect(result.errors).toContain('Host is required');
    });

    it('should require publication schedule for non-manual frequency', () => {
      const request = {
        ...validRequest,
        episodeFrequency: 'daily' as const,
        publicationSchedule: undefined,
      };
      const result = validatePodcastCreateRequest(request);
      expect(result.isValid).toBe(false);
      expect(result.errors).toContain('Publication schedule is required for non-manual frequencies');
    });
  });
});
