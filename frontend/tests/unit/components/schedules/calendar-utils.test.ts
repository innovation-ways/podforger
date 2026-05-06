/**
 * Tests for calendar-utils.ts
 * F099: Schedule Calendar View
 *
 * Tests date range calculations, event positioning, and time formatting utilities.
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import {
  getWeekDays,
  getMonthDays,
  getDayHours,
  getEventPosition,
  formatRelativeTime,
  formatTimeDisplay,
  isToday,
  isSameDay,
  getDateRangeForView,
  formatDateLabel,
  navigateDate,
} from '@/components/schedules/calendar-utils';

describe('calendar-utils', () => {
  // Use a fixed date for consistent testing
  const fixedDate = new Date('2025-06-15T12:00:00.000Z');

  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(fixedDate);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  describe('getWeekDays', () => {
    it('returns 7 days starting from Sunday', () => {
      const days = getWeekDays(fixedDate);
      expect(days).toHaveLength(7);
      expect(days[0].getDay()).toBe(0); // Sunday
      expect(days[6].getDay()).toBe(6); // Saturday
    });

    it('includes the reference date in the week', () => {
      const days = getWeekDays(fixedDate);
      const found = days.some((day) => isSameDay(day, fixedDate));
      expect(found).toBe(true);
    });

    it('returns consecutive days', () => {
      const days = getWeekDays(fixedDate);
      for (let i = 1; i < days.length; i++) {
        const diff = days[i].getTime() - days[i - 1].getTime();
        expect(diff).toBe(24 * 60 * 60 * 1000); // 1 day in milliseconds
      }
    });
  });

  describe('getMonthDays', () => {
    it('returns all days for the calendar grid (including overflow)', () => {
      const days = getMonthDays(fixedDate);
      expect(days.length % 7).toBe(0); // Should be multiple of 7 for grid
      expect(days.length).toBeGreaterThanOrEqual(28);
      expect(days.length).toBeLessThanOrEqual(42);
    });

    it('starts the grid from Sunday of the first week', () => {
      const days = getMonthDays(fixedDate);
      expect(days[0].getDay()).toBe(0); // First day is Sunday
    });

    it('includes all days of the month', () => {
      const days = getMonthDays(fixedDate);
      const month = fixedDate.getMonth();
      const daysInMonth = new Date(fixedDate.getFullYear(), month + 1, 0).getDate();

      const monthDays = days.filter((day) => day.getMonth() === month);
      expect(monthDays).toHaveLength(daysInMonth);
    });
  });

  describe('getDayHours', () => {
    it('returns 24 hours', () => {
      const hours = getDayHours();
      expect(hours).toHaveLength(24);
      expect(hours[0]).toBe(0);
      expect(hours[23]).toBe(23);
    });
  });

  describe('getEventPosition', () => {
    it('returns correct pixel position for midnight', () => {
      const date = new Date('2025-06-15T00:00:00.000Z');
      const position = getEventPosition(date);
      expect(position).toBe(0);
    });

    it('returns correct position for noon (12:00)', () => {
      const date = new Date('2025-06-15T12:00:00.000Z');
      const position = getEventPosition(date);
      expect(position).toBe(12 * 64); // 768px (64px per hour)
    });

    it('returns correct position for fractional hours', () => {
      const date = new Date('2025-06-15T09:30:00.000Z');
      const position = getEventPosition(date);
      expect(position).toBe(9 * 64 + 32); // 9 hours + 30 min (half of 64px)
    });

    it('uses custom hour height when provided', () => {
      const date = new Date('2025-06-15T12:00:00.000Z');
      const position = getEventPosition(date, 48);
      expect(position).toBe(12 * 48); // 576px (48px per hour)
    });
  });

  describe('formatRelativeTime', () => {
    it('formats past times correctly', () => {
      const pastDate = new Date(fixedDate.getTime() - 30 * 60 * 1000); // 30 minutes ago
      expect(formatRelativeTime(pastDate)).toContain('30m ago');
    });

    it('formats future times correctly', () => {
      const futureDate = new Date(fixedDate.getTime() + 2 * 60 * 60 * 1000); // 2 hours from now
      expect(formatRelativeTime(futureDate)).toContain('in 2h');
    });

    it('formats days for longer periods', () => {
      const futureDate = new Date(fixedDate.getTime() + 3 * 24 * 60 * 60 * 1000); // 3 days from now
      expect(formatRelativeTime(futureDate)).toContain('in 3d');
    });

    it('handles "just now" for very recent times', () => {
      const recentDate = new Date(fixedDate.getTime() - 30 * 1000); // 30 seconds ago
      const result = formatRelativeTime(recentDate);
      expect(result).toMatch(/just now|0m ago|1m ago/);
    });
  });

  describe('formatTimeDisplay', () => {
    it('formats time in 24-hour format', () => {
      const date = new Date('2025-06-15T09:30:00.000Z');
      expect(formatTimeDisplay(date)).toBe('09:30');
    });

    it('formats midnight correctly', () => {
      const date = new Date('2025-06-15T00:00:00.000Z');
      expect(formatTimeDisplay(date)).toBe('00:00');
    });

    it('formats afternoon times correctly', () => {
      const date = new Date('2025-06-15T14:45:00.000Z');
      expect(formatTimeDisplay(date)).toBe('14:45');
    });
  });

  describe('isToday', () => {
    it('returns true for today', () => {
      expect(isToday(fixedDate)).toBe(true);
    });

    it('returns false for yesterday', () => {
      const yesterday = new Date(fixedDate);
      yesterday.setDate(yesterday.getDate() - 1);
      expect(isToday(yesterday)).toBe(false);
    });

    it('returns false for tomorrow', () => {
      const tomorrow = new Date(fixedDate);
      tomorrow.setDate(tomorrow.getDate() + 1);
      expect(isToday(tomorrow)).toBe(false);
    });
  });

  describe('isSameDay', () => {
    it('returns true for same day at different times', () => {
      const date1 = new Date('2025-06-15T09:00:00.000Z');
      const date2 = new Date('2025-06-15T18:30:00.000Z');
      expect(isSameDay(date1, date2)).toBe(true);
    });

    it('returns false for different days', () => {
      const date1 = new Date('2025-06-15T09:00:00.000Z');
      const date2 = new Date('2025-06-16T09:00:00.000Z');
      expect(isSameDay(date1, date2)).toBe(false);
    });
  });

  describe('getDateRangeForView', () => {
    it('returns week range for week view', () => {
      const { start, end } = getDateRangeForView(fixedDate, 'week');
      const diff = (end.getTime() - start.getTime()) / (24 * 60 * 60 * 1000);
      expect(diff).toBeGreaterThanOrEqual(6);
      expect(diff).toBeLessThanOrEqual(7);
    });

    it('returns month range for month view', () => {
      const { start, end } = getDateRangeForView(fixedDate, 'month');
      const diff = (end.getTime() - start.getTime()) / (24 * 60 * 60 * 1000);
      expect(diff).toBeGreaterThanOrEqual(27);
      expect(diff).toBeLessThanOrEqual(42);
    });

    it('returns single day range for day view', () => {
      const { start, end } = getDateRangeForView(fixedDate, 'day');
      expect(isSameDay(start, fixedDate)).toBe(true);
      expect(isSameDay(end, fixedDate)).toBe(true);
    });
  });

  describe('formatDateLabel', () => {
    it('formats month view label with month and year', () => {
      const label = formatDateLabel(fixedDate, 'month');
      expect(label).toContain('June');
      expect(label).toContain('2025');
    });

    it('formats week view label with month and year', () => {
      const label = formatDateLabel(fixedDate, 'week');
      expect(label).toContain('2025');
    });

    it('formats day view label with full date', () => {
      const label = formatDateLabel(fixedDate, 'day');
      expect(label).toContain('June');
      expect(label).toContain('2025');
      expect(label).toContain('15');
    });
  });

  describe('navigateDate', () => {
    it('navigates to previous week', () => {
      const newDate = navigateDate(fixedDate, 'prev', 'week');
      const diff = (fixedDate.getTime() - newDate.getTime()) / (24 * 60 * 60 * 1000);
      expect(diff).toBe(7);
    });

    it('navigates to next week', () => {
      const newDate = navigateDate(fixedDate, 'next', 'week');
      const diff = (newDate.getTime() - fixedDate.getTime()) / (24 * 60 * 60 * 1000);
      expect(diff).toBe(7);
    });

    it('navigates to previous month', () => {
      const newDate = navigateDate(fixedDate, 'prev', 'month');
      expect(newDate.getMonth()).toBe(fixedDate.getMonth() - 1);
    });

    it('navigates to next month', () => {
      const newDate = navigateDate(fixedDate, 'next', 'month');
      expect(newDate.getMonth()).toBe(fixedDate.getMonth() + 1);
    });

    it('navigates to today', () => {
      const pastDate = new Date('2025-01-01T12:00:00.000Z');
      const newDate = navigateDate(pastDate, 'today', 'week');
      expect(isSameDay(newDate, fixedDate)).toBe(true);
    });
  });
});
