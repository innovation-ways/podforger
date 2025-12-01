/**
 * 🔴 RED PHASE: Pricing Utility Functions Tests
 *
 * Tests for formatting prices, billing intervals, and tier quotas
 * from the F051 Dynamic Pricing API
 */

import { describe, it, expect } from 'vitest';
import {
  formatPrice,
  formatBillingInterval,
  formatMinutes,
  formatPodcastLimit,
  formatEpisodeDuration,
  formatPriceWithInterval,
} from '@/lib/utils/pricing';

describe('Pricing Utility Functions', () => {
  describe('formatPrice', () => {
    it('should format cents to currency string', () => {
      expect(formatPrice(1000)).toBe('$10');
    });

    it('should format cents with decimals when not whole dollars', () => {
      expect(formatPrice(999)).toBe('$9.99');
      expect(formatPrice(850)).toBe('$8.50');
    });

    it('should return "Free" for zero', () => {
      expect(formatPrice(0)).toBe('Free');
    });

    it('should return "Free" for null', () => {
      expect(formatPrice(null)).toBe('Free');
    });

    it('should return "Free" for undefined', () => {
      expect(formatPrice(undefined)).toBe('Free');
    });

    it('should format large amounts correctly', () => {
      expect(formatPrice(10000)).toBe('$100');
      expect(formatPrice(99900)).toBe('$999');
    });

    it('should handle small cents correctly', () => {
      expect(formatPrice(99)).toBe('$0.99');
      expect(formatPrice(1)).toBe('$0.01');
    });

    it('should support different currencies', () => {
      const result = formatPrice(1000, 'EUR');
      // Euro symbol may vary by locale but should contain the amount
      expect(result).toContain('10');
    });
  });

  describe('formatBillingInterval', () => {
    it('should format month interval', () => {
      expect(formatBillingInterval('month')).toBe('/mo');
    });

    it('should format year interval', () => {
      expect(formatBillingInterval('year')).toBe('/yr');
    });

    it('should handle unknown interval gracefully', () => {
      expect(formatBillingInterval('week')).toBe('/week');
    });
  });

  describe('formatMinutes', () => {
    it('should format minutes correctly', () => {
      expect(formatMinutes(30)).toBe('30 minutes');
      expect(formatMinutes(240)).toBe('240 minutes');
    });

    it('should handle single minute', () => {
      expect(formatMinutes(1)).toBe('1 minute');
    });

    it('should handle zero minutes', () => {
      expect(formatMinutes(0)).toBe('0 minutes');
    });
  });

  describe('formatPodcastLimit', () => {
    it('should format limited podcasts', () => {
      expect(formatPodcastLimit(3)).toBe('3 podcasts');
      expect(formatPodcastLimit(10)).toBe('10 podcasts');
    });

    it('should format single podcast', () => {
      expect(formatPodcastLimit(1)).toBe('1 podcast');
    });

    it('should format unlimited podcasts', () => {
      expect(formatPodcastLimit(null)).toBe('Unlimited podcasts');
    });
  });

  describe('formatEpisodeDuration', () => {
    it('should format episode duration', () => {
      expect(formatEpisodeDuration(10)).toBe('10-minute episodes');
      expect(formatEpisodeDuration(60)).toBe('60-minute episodes');
    });

    it('should format single minute duration', () => {
      expect(formatEpisodeDuration(1)).toBe('1-minute episodes');
    });
  });

  describe('formatPriceWithInterval', () => {
    it('should combine price and interval', () => {
      expect(formatPriceWithInterval(1000, 'month')).toBe('$10/mo');
    });

    it('should return just "Free" for zero price', () => {
      expect(formatPriceWithInterval(0, 'month')).toBe('Free');
    });

    it('should handle null price', () => {
      expect(formatPriceWithInterval(null, 'month')).toBe('Free');
    });

    it('should format yearly price', () => {
      expect(formatPriceWithInterval(9900, 'year')).toBe('$99/yr');
    });
  });
});
