/**
 * Pricing Utility Functions for F051 Dynamic Pricing
 *
 * Provides formatting functions for prices, billing intervals,
 * and tier quotas from the pricing API
 *
 * F082: Added annual pricing calculation utilities
 */

/**
 * Format price from cents to display string
 *
 * @param cents - Price in cents (e.g., 1000 for $10.00)
 * @param currency - Currency code (default: USD)
 * @returns Formatted price string (e.g., "$10", "$9.99", "Free")
 *
 * @example
 * formatPrice(1000) // "$10"
 * formatPrice(999) // "$9.99"
 * formatPrice(0) // "Free"
 * formatPrice(null) // "Free"
 */
export function formatPrice(
  cents: number | undefined | null,
  currency: string = 'USD'
): string {
  if (cents === undefined || cents === null || cents === 0) {
    return 'Free';
  }

  // Determine if we need decimals (only show if not whole dollars)
  const hasDecimals = cents % 100 !== 0;

  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: hasDecimals ? 2 : 0,
    maximumFractionDigits: 2,
  }).format(cents / 100);
}

/**
 * Format billing interval for display
 *
 * @param interval - Billing interval ('month' or 'year')
 * @returns Formatted interval (e.g., "/mo", "/yr")
 *
 * @example
 * formatBillingInterval('month') // "/mo"
 * formatBillingInterval('year') // "/yr"
 */
export function formatBillingInterval(interval: string): string {
  const map: Record<string, string> = {
    month: '/mo',
    year: '/yr',
  };
  return map[interval] || `/${interval}`;
}

/**
 * Format minutes quota for display
 *
 * @param minutes - Number of minutes
 * @returns Formatted string (e.g., "30 minutes", "240 minutes")
 *
 * @example
 * formatMinutes(30) // "30 minutes"
 * formatMinutes(1) // "1 minute"
 */
export function formatMinutes(minutes: number): string {
  if (minutes === 1) {
    return '1 minute';
  }
  return `${minutes} minutes`;
}

/**
 * Format podcast limit for display
 *
 * @param max - Maximum podcasts (null = unlimited)
 * @returns Formatted string (e.g., "3 podcasts", "Unlimited podcasts")
 *
 * @example
 * formatPodcastLimit(3) // "3 podcasts"
 * formatPodcastLimit(null) // "Unlimited podcasts"
 */
export function formatPodcastLimit(max: number | null): string {
  if (max === null) {
    return 'Unlimited podcasts';
  }
  if (max === 1) {
    return '1 podcast';
  }
  return `${max} podcasts`;
}

/**
 * Format episode duration for display
 *
 * @param minutes - Maximum episode duration in minutes
 * @returns Formatted string (e.g., "60-minute episodes")
 *
 * @example
 * formatEpisodeDuration(10) // "10-minute episodes"
 * formatEpisodeDuration(60) // "60-minute episodes"
 */
export function formatEpisodeDuration(minutes: number): string {
  return `${minutes}-minute episodes`;
}

/**
 * Format price with billing interval
 *
 * @param cents - Price in cents
 * @param interval - Billing interval ('month' or 'year')
 * @param currency - Currency code (default: USD)
 * @returns Combined price and interval (e.g., "$10/mo", "Free")
 *
 * @example
 * formatPriceWithInterval(1000, 'month') // "$10/mo"
 * formatPriceWithInterval(0, 'month') // "Free"
 */
export function formatPriceWithInterval(
  cents: number | undefined | null,
  interval: string,
  currency: string = 'USD'
): string {
  if (cents === undefined || cents === null || cents === 0) {
    return 'Free';
  }

  const price = formatPrice(cents, currency);
  const intervalStr = formatBillingInterval(interval);

  return `${price}${intervalStr}`;
}

// ============================================================================
// F082: Annual Pricing Utilities
// ============================================================================

/**
 * Calculate monthly equivalent for annual price
 *
 * @param annualCents - Annual price in cents
 * @returns Monthly equivalent in cents (rounded)
 *
 * @example
 * calculateMonthlyEquivalent(10000) // 833 ($8.33/mo for $100/yr)
 * calculateMonthlyEquivalent(12000) // 1000 ($10/mo for $120/yr)
 */
export function calculateMonthlyEquivalent(annualCents: number): number {
  return Math.round(annualCents / 12);
}

/**
 * Calculate savings between monthly and annual billing
 *
 * @param monthlyPriceCents - Monthly price in cents
 * @param annualPriceCents - Annual price in cents
 * @returns Object with percent and cents saved
 *
 * @example
 * calculateSavings(1000, 10000) // { percent: 17, cents: 2000 }
 * // $10/mo × 12 = $120/yr, annual = $100, saves $20 (17%)
 */
export function calculateSavings(
  monthlyPriceCents: number,
  annualPriceCents: number
): { percent: number; cents: number } {
  if (monthlyPriceCents <= 0) {
    return { percent: 0, cents: 0 };
  }

  const yearlyIfMonthly = monthlyPriceCents * 12;
  const savingsCents = yearlyIfMonthly - annualPriceCents;
  const savingsPercent = Math.round((savingsCents / yearlyIfMonthly) * 100);

  return {
    percent: Math.max(0, savingsPercent),
    cents: Math.max(0, savingsCents),
  };
}

/**
 * Format currency with optional decimal handling
 * Similar to formatPrice but always returns currency format (never "Free")
 *
 * @param cents - Amount in cents
 * @param currency - Currency code (default: USD)
 * @returns Formatted currency string (e.g., "$10", "$8.33")
 *
 * @example
 * formatCurrency(1000) // "$10"
 * formatCurrency(833) // "$8.33"
 * formatCurrency(0) // "$0"
 */
export function formatCurrency(
  cents: number,
  currency: string = 'USD'
): string {
  const hasDecimals = cents % 100 !== 0;

  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: hasDecimals ? 2 : 0,
    maximumFractionDigits: 2,
  }).format(cents / 100);
}

/**
 * Format annual price display with monthly equivalent
 *
 * @param annualCents - Annual price in cents
 * @param currency - Currency code (default: USD)
 * @returns Formatted string showing monthly equivalent
 *
 * @example
 * formatAnnualAsMonthly(10000) // "$8.33/mo"
 */
export function formatAnnualAsMonthly(
  annualCents: number,
  currency: string = 'USD'
): string {
  const monthlyEquivalent = calculateMonthlyEquivalent(annualCents);
  return `${formatCurrency(monthlyEquivalent, currency)}/mo`;
}

/**
 * Format savings display
 *
 * @param savingsCents - Savings amount in cents
 * @param currency - Currency code (default: USD)
 * @returns Formatted savings string
 *
 * @example
 * formatSavings(2000) // "Save $20/year"
 */
export function formatSavings(
  savingsCents: number,
  currency: string = 'USD'
): string {
  if (savingsCents <= 0) {
    return '';
  }
  return `Save ${formatCurrency(savingsCents, currency)}/year`;
}
