/**
 * 🔴 RED PHASE: ISO 8601 DayOfWeek Conversion Utilities Tests
 *
 * Testing conversion between JavaScript Date.getDay() (0=Sunday, 6=Saturday)
 * and ISO 8601 standard (1=Monday, 7=Sunday)
 */

import { describe, it, expect } from 'vitest';
import { jsWeekdayToIso, isoWeekdayToJs, getDayName } from '@/lib/utils/date-utils';

describe('ISO 8601 DayOfWeek Conversion Utilities', () => {
  describe('jsWeekdayToIso', () => {
    it('should convert JavaScript Sunday (0) to ISO Sunday (7)', () => {
      expect(jsWeekdayToIso(0)).toBe(7);
    });

    it('should convert JavaScript Monday (1) to ISO Monday (1)', () => {
      expect(jsWeekdayToIso(1)).toBe(1);
    });

    it('should convert JavaScript Tuesday (2) to ISO Tuesday (2)', () => {
      expect(jsWeekdayToIso(2)).toBe(2);
    });

    it('should convert JavaScript Wednesday (3) to ISO Wednesday (3)', () => {
      expect(jsWeekdayToIso(3)).toBe(3);
    });

    it('should convert JavaScript Thursday (4) to ISO Thursday (4)', () => {
      expect(jsWeekdayToIso(4)).toBe(4);
    });

    it('should convert JavaScript Friday (5) to ISO Friday (5)', () => {
      expect(jsWeekdayToIso(5)).toBe(5);
    });

    it('should convert JavaScript Saturday (6) to ISO Saturday (6)', () => {
      expect(jsWeekdayToIso(6)).toBe(6);
    });

    it('should throw error for invalid day number less than 0', () => {
      expect(() => jsWeekdayToIso(-1)).toThrow('Invalid JavaScript weekday: -1 (must be 0-6)');
    });

    it('should throw error for invalid day number greater than 6', () => {
      expect(() => jsWeekdayToIso(7)).toThrow('Invalid JavaScript weekday: 7 (must be 0-6)');
    });

    it('should throw error for non-integer values', () => {
      expect(() => jsWeekdayToIso(1.5)).toThrow('Invalid JavaScript weekday');
    });
  });

  describe('isoWeekdayToJs', () => {
    it('should convert ISO Monday (1) to JavaScript Monday (1)', () => {
      expect(isoWeekdayToJs(1)).toBe(1);
    });

    it('should convert ISO Tuesday (2) to JavaScript Tuesday (2)', () => {
      expect(isoWeekdayToJs(2)).toBe(2);
    });

    it('should convert ISO Wednesday (3) to JavaScript Wednesday (3)', () => {
      expect(isoWeekdayToJs(3)).toBe(3);
    });

    it('should convert ISO Thursday (4) to JavaScript Thursday (4)', () => {
      expect(isoWeekdayToJs(4)).toBe(4);
    });

    it('should convert ISO Friday (5) to JavaScript Friday (5)', () => {
      expect(isoWeekdayToJs(5)).toBe(5);
    });

    it('should convert ISO Saturday (6) to JavaScript Saturday (6)', () => {
      expect(isoWeekdayToJs(6)).toBe(6);
    });

    it('should convert ISO Sunday (7) to JavaScript Sunday (0)', () => {
      expect(isoWeekdayToJs(7)).toBe(0);
    });

    it('should throw error for invalid ISO day less than 1', () => {
      expect(() => isoWeekdayToJs(0 as any)).toThrow('Invalid ISO weekday: 0 (must be 1-7)');
    });

    it('should throw error for invalid ISO day greater than 7', () => {
      expect(() => isoWeekdayToJs(8 as any)).toThrow('Invalid ISO weekday: 8 (must be 1-7)');
    });
  });

  describe('getDayName', () => {
    it('should return "Monday" for ISO day 1', () => {
      expect(getDayName(1)).toBe('Monday');
    });

    it('should return "Tuesday" for ISO day 2', () => {
      expect(getDayName(2)).toBe('Tuesday');
    });

    it('should return "Wednesday" for ISO day 3', () => {
      expect(getDayName(3)).toBe('Wednesday');
    });

    it('should return "Thursday" for ISO day 4', () => {
      expect(getDayName(4)).toBe('Thursday');
    });

    it('should return "Friday" for ISO day 5', () => {
      expect(getDayName(5)).toBe('Friday');
    });

    it('should return "Saturday" for ISO day 6', () => {
      expect(getDayName(6)).toBe('Saturday');
    });

    it('should return "Sunday" for ISO day 7', () => {
      expect(getDayName(7)).toBe('Sunday');
    });

    it('should throw error for invalid ISO day', () => {
      expect(() => getDayName(0 as any)).toThrow('Invalid ISO weekday');
    });

    it('should throw error for day greater than 7', () => {
      expect(() => getDayName(8 as any)).toThrow('Invalid ISO weekday');
    });
  });

  describe('Round-trip conversions', () => {
    it('should maintain consistency when converting JS -> ISO -> JS', () => {
      for (let jsDay = 0; jsDay <= 6; jsDay++) {
        const isoDay = jsWeekdayToIso(jsDay);
        const backToJs = isoWeekdayToJs(isoDay);
        expect(backToJs).toBe(jsDay);
      }
    });

    it('should maintain consistency when converting ISO -> JS -> ISO', () => {
      for (let isoDay = 1; isoDay <= 7; isoDay++) {
        const jsDay = isoWeekdayToJs(isoDay as any);
        const backToIso = jsWeekdayToIso(jsDay);
        expect(backToIso).toBe(isoDay);
      }
    });
  });
});
