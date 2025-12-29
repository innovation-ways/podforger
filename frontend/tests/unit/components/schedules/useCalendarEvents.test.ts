/**
 * Tests for useCalendarEvents hook
 * F099: Schedule Calendar View
 *
 * Tests CRON parsing and calendar event generation.
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { renderHook } from '@testing-library/react';
import { useCalendarEvents, type CalendarEvent } from '@/components/schedules/useCalendarEvents';
import type { UserScheduleWithPodcast } from '@/lib/hooks/useSchedules';

// Mock schedule data
const createMockSchedule = (
  overrides: Partial<UserScheduleWithPodcast> = {}
): UserScheduleWithPodcast => ({
  scheduleId: 1,
  podcastId: 1,
  podcastTitle: 'Test Podcast',
  podcastCoverUrl: 'https://example.com/cover.jpg',
  description: 'Daily news podcast',
  cronExpression: '0 9 * * *', // Daily at 9 AM
  isActive: true,
  pauseReason: null,
  nextRun: new Date('2025-06-15T09:00:00.000Z').toISOString(),
  lastRun: new Date('2025-06-14T09:00:00.000Z').toISOString(),
  lastRunStatus: 'success',
  runCount: 10,
  userTimezone: 'UTC',
  consecutiveFailures: 0,
  lastErrorMessage: null,
  ...overrides,
});

describe('useCalendarEvents', () => {
  const fixedDate = new Date('2025-06-15T12:00:00.000Z');

  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(fixedDate);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  describe('basic functionality', () => {
    it('returns empty array when no schedules provided', () => {
      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules: [],
          startDate: new Date('2025-06-15'),
          endDate: new Date('2025-06-21'),
        })
      );

      expect(result.current.events).toEqual([]);
      expect(result.current.isLoading).toBe(false);
    });

    it('generates events from schedules', () => {
      const schedules = [createMockSchedule()];

      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules,
          startDate: new Date('2025-06-15'),
          endDate: new Date('2025-06-21'),
        })
      );

      expect(result.current.events.length).toBeGreaterThan(0);
    });

    it('includes schedule reference in events', () => {
      const schedules = [createMockSchedule()];

      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules,
          startDate: new Date('2025-06-15'),
          endDate: new Date('2025-06-21'),
        })
      );

      result.current.events.forEach((event) => {
        expect(event.schedule).toBeDefined();
        expect(event.schedule.scheduleId).toBe(1);
      });
    });
  });

  describe('CRON parsing', () => {
    it('generates daily events from daily cron', () => {
      const schedules = [
        createMockSchedule({ cronExpression: '0 9 * * *' }), // Daily at 9 AM
      ];

      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules,
          startDate: new Date('2025-06-15'),
          endDate: new Date('2025-06-21'),
        })
      );

      // Should have 7 events (one for each day)
      expect(result.current.events.length).toBe(7);
    });

    it('generates weekly events from weekly cron', () => {
      const schedules = [
        createMockSchedule({ cronExpression: '0 9 * * 1' }), // Every Monday at 9 AM
      ];

      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules,
          startDate: new Date('2025-06-15'),
          endDate: new Date('2025-06-28'),
        })
      );

      // Should have 2 events (2 Mondays in the range)
      expect(result.current.events.length).toBe(2);
    });

    it('generates multiple events for twice-daily cron', () => {
      const schedules = [
        createMockSchedule({ cronExpression: '0 9,18 * * *' }), // Daily at 9 AM and 6 PM
      ];

      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules,
          startDate: new Date('2025-06-15'),
          endDate: new Date('2025-06-16'),
        })
      );

      // Should have 4 events (2 per day, 2 days)
      expect(result.current.events.length).toBe(4);
    });
  });

  describe('event status', () => {
    it('marks past events as completed', () => {
      const schedules = [createMockSchedule()];

      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules,
          startDate: new Date('2025-06-14'),
          endDate: new Date('2025-06-21'),
        })
      );

      const pastEvents = result.current.events.filter(
        (e) => e.date < fixedDate && e.status === 'completed'
      );
      expect(pastEvents.length).toBeGreaterThan(0);
    });

    it('marks future events as upcoming', () => {
      const schedules = [createMockSchedule()];

      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules,
          startDate: new Date('2025-06-15'),
          endDate: new Date('2025-06-21'),
        })
      );

      const futureEvents = result.current.events.filter(
        (e) => e.date > fixedDate && e.status === 'upcoming'
      );
      expect(futureEvents.length).toBeGreaterThan(0);
    });
  });

  describe('filtering', () => {
    it('filters by active status', () => {
      const schedules = [
        createMockSchedule({ scheduleId: 1, isActive: true }),
        createMockSchedule({ scheduleId: 2, isActive: false }),
      ];

      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules,
          startDate: new Date('2025-06-15'),
          endDate: new Date('2025-06-21'),
          statusFilter: 'active',
        })
      );

      result.current.events.forEach((event) => {
        expect(event.schedule.isActive).toBe(true);
      });
    });

    it('filters by paused status', () => {
      const schedules = [
        createMockSchedule({ scheduleId: 1, isActive: true }),
        createMockSchedule({ scheduleId: 2, isActive: false }),
      ];

      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules,
          startDate: new Date('2025-06-15'),
          endDate: new Date('2025-06-21'),
          statusFilter: 'paused',
        })
      );

      result.current.events.forEach((event) => {
        expect(event.schedule.isActive).toBe(false);
      });
    });

    it('shows all schedules when filter is all', () => {
      const schedules = [
        createMockSchedule({ scheduleId: 1, isActive: true }),
        createMockSchedule({ scheduleId: 2, isActive: false }),
      ];

      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules,
          startDate: new Date('2025-06-15'),
          endDate: new Date('2025-06-16'),
          statusFilter: 'all',
        })
      );

      const scheduleIds = new Set(result.current.events.map((e) => e.schedule.scheduleId));
      expect(scheduleIds.size).toBe(2);
    });
  });

  describe('edge cases', () => {
    it('handles invalid cron expressions gracefully', () => {
      const schedules = [
        createMockSchedule({ cronExpression: 'invalid cron' }),
      ];

      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules,
          startDate: new Date('2025-06-15'),
          endDate: new Date('2025-06-21'),
        })
      );

      // Should not throw and return empty events for invalid cron
      expect(Array.isArray(result.current.events)).toBe(true);
    });

    it('handles schedules without next run', () => {
      const schedules = [
        createMockSchedule({ nextRun: null }),
      ];

      const { result } = renderHook(() =>
        useCalendarEvents({
          schedules,
          startDate: new Date('2025-06-15'),
          endDate: new Date('2025-06-21'),
        })
      );

      // Should still generate events from cron
      expect(Array.isArray(result.current.events)).toBe(true);
    });
  });
});
