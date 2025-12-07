/**
 * 🔴 RED PHASE: Pricing Utility Functions Tests
 *
 * Tests for formatting prices, billing intervals, and tier quotas
 * from the F051 Dynamic Pricing API
 *
 * F082: Added tests for annual pricing utilities
 */

import { describe, it, expect } from 'vitest';
import {
  formatPrice,
  formatBillingInterval,
  formatMinutes,
  formatPodcastLimit,
  formatEpisodeDuration,
  formatPriceWithInterval,
  calculateMonthlyEquivalent,
  calculateSavings,
  formatCurrency,
  formatAnnualAsMonthly,
  formatSavings,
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

  // ============================================================================
  // F082: Annual Pricing Utilities Tests
  // ============================================================================

  describe('calculateMonthlyEquivalent', () => {
    it('should divide annual by 12 evenly', () => {
      expect(calculateMonthlyEquivalent(12000)).toBe(1000);
    });

    it('should round monthly equivalent for non-even division', () => {
      // $100/year = $8.33/month = 833 cents
      expect(calculateMonthlyEquivalent(10000)).toBe(833);
    });

    it('should handle zero', () => {
      expect(calculateMonthlyEquivalent(0)).toBe(0);
    });

    it('should handle small amounts', () => {
      expect(calculateMonthlyEquivalent(12)).toBe(1);
    });

    it('should round correctly for edge cases', () => {
      // 2400 / 12 = 200
      expect(calculateMonthlyEquivalent(2400)).toBe(200);
      // 2500 / 12 = 208.33... rounds to 208
      expect(calculateMonthlyEquivalent(2500)).toBe(208);
    });
  });

  describe('calculateSavings', () => {
    it('should calculate 17% savings correctly', () => {
      // $10/mo × 12 = $120/yr, annual = $100, saves $20 (17%)
      const result = calculateSavings(1000, 10000);
      expect(result.percent).toBe(17);
      expect(result.cents).toBe(2000);
    });

    it('should calculate 20% savings correctly', () => {
      // $10/mo × 12 = $120/yr, annual = $96, saves $24 (20%)
      const result = calculateSavings(1000, 9600);
      expect(result.percent).toBe(20);
      expect(result.cents).toBe(2400);
    });

    it('should return zero savings for free tier', () => {
      const result = calculateSavings(0, 0);
      expect(result.percent).toBe(0);
      expect(result.cents).toBe(0);
    });

    it('should handle equal monthly and annual costs', () => {
      // No savings if annual = monthly * 12
      const result = calculateSavings(1000, 12000);
      expect(result.percent).toBe(0);
      expect(result.cents).toBe(0);
    });

    it('should cap negative savings at zero', () => {
      // If annual is more expensive (shouldn't happen but handle gracefully)
      const result = calculateSavings(1000, 15000);
      expect(result.percent).toBe(0);
      expect(result.cents).toBe(0);
    });
  });

  describe('formatCurrency', () => {
    it('should format whole dollars without decimals', () => {
      expect(formatCurrency(1000)).toBe('$10');
    });

    it('should format cents with decimals', () => {
      expect(formatCurrency(1099)).toBe('$10.99');
      expect(formatCurrency(833)).toBe('$8.33');
    });

    it('should handle zero', () => {
      expect(formatCurrency(0)).toBe('$0');
    });

    it('should format large amounts', () => {
      expect(formatCurrency(10000)).toBe('$100');
      expect(formatCurrency(99900)).toBe('$999');
    });

    it('should format small amounts with cents', () => {
      expect(formatCurrency(99)).toBe('$0.99');
      expect(formatCurrency(1)).toBe('$0.01');
    });
  });

  describe('formatAnnualAsMonthly', () => {
    it('should format annual price as monthly equivalent', () => {
      // $100/year = $8.33/month
      expect(formatAnnualAsMonthly(10000)).toBe('$8.33/mo');
    });

    it('should handle even division', () => {
      // $120/year = $10/month
      expect(formatAnnualAsMonthly(12000)).toBe('$10/mo');
    });

    it('should handle zero', () => {
      expect(formatAnnualAsMonthly(0)).toBe('$0/mo');
    });
  });

  describe('formatSavings', () => {
    it('should format savings amount', () => {
      expect(formatSavings(2000)).toBe('Save $20/year');
    });

    it('should return empty string for zero savings', () => {
      expect(formatSavings(0)).toBe('');
    });

    it('should return empty string for negative savings', () => {
      expect(formatSavings(-100)).toBe('');
    });

    it('should format small savings', () => {
      expect(formatSavings(500)).toBe('Save $5/year');
    });

    it('should format savings with cents', () => {
      expect(formatSavings(1050)).toBe('Save $10.50/year');
    });
  });
});
