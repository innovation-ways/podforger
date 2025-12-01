/**
 * TypeScript types for F051 Dynamic Pricing API
 *
 * Generated from OpenAPI contract in docs/design/DD-F051-Dynamic-Pricing.md
 * These types match the backend Pydantic schemas with camelCase serialization
 */

/**
 * Subscription pricing information
 */
export interface PricingInfo {
  /** Price in cents (e.g., 1000 = $10.00) */
  priceCents: number;
  /** ISO 4217 currency code */
  currency: string;
  /** Billing frequency */
  billingInterval: 'month' | 'year';
  /** Stripe Price ID for checkout (null for free tier) */
  stripePriceId: string | null;
}

/**
 * Tier feature flags
 */
export interface TierFeatures {
  /** Can publish podcasts publicly */
  canPublishPublicly: boolean;
  /** Has access to analytics */
  hasAnalytics: boolean;
  /** Has YouTube integration */
  hasYoutubeIntegration: boolean;
  /** Has RSS feed generation */
  hasRssFeeds: boolean;
}

/**
 * Combined tier configuration with pricing
 */
export interface PricingTier {
  /** Internal tier identifier (e.g., 'free', 'pro') */
  tierName: string;
  /** Human-readable tier name (e.g., 'Free Tier', 'Pro Tier') */
  displayName: string;
  /** Marketing description */
  description: string | null;
  /** Monthly audio minutes quota */
  monthlyMinutesQuota: number;
  /** Maximum podcasts (null = unlimited) */
  maxPodcasts: number | null;
  /** Maximum episode duration in minutes */
  maxEpisodeDurationMinutes: number;
  /** Episode retention period in days */
  retentionDays: number;
  /** Feature flags */
  features: TierFeatures;
  /** Pricing information (null for tiers without paid plans) */
  pricing: PricingInfo | null;
  /** UI hint - highlight this tier */
  isHighlighted: boolean;
  /** Call-to-action button text */
  ctaText: string;
  /** Display order (0 = first) */
  sortOrder: number;
}

/**
 * API response for pricing endpoint
 */
export interface PricingResponse {
  /** List of all available tiers */
  tiers: PricingTier[];
  /** Current user's tier name (null if unauthenticated) */
  currentUserTier: string | null;
}
