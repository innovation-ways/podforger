/**
 * TypeScript types for F089 Unified Upgrade Flow API
 *
 * Generated from OpenAPI contract in docs/design/DD-F089-Unified-Upgrade-Flow.md
 * These types match the backend Pydantic schemas with camelCase serialization
 */

import type { PricingTier } from './pricing.generated';

/**
 * Extended pricing tier with plan IDs for checkout
 * F089: Extends base PricingTier with plan_id for checkout session creation
 */
export interface UpgradePricingTier extends Omit<PricingTier, 'pricing' | 'annualPricing'> {
  pricing: PricingTier['pricing'] & {
    /** Plan ID for checkout session */
    planId: number;
  } | null;
  annualPricing: PricingTier['annualPricing'] & {
    /** Plan ID for annual checkout session */
    planId: number;
  } | null;
}

/**
 * Pricing information for a plan variant (F089)
 * Used in upgrade options to show monthly/annual pricing
 */
export interface UpgradePricingInfo {
  /** Plan ID for checkout session */
  planId: number;
  /** Price in cents */
  priceCents: number;
  /** Billing interval: 'month' or 'year' */
  billingInterval: string;
  /** For annual: price_cents / 12 (rounded) */
  monthlyCostCents: number | null;
  /** For annual: % savings vs monthly */
  savingsPercent: number | null;
}

/**
 * Feature set for a tier (F089)
 * Subset of tier configuration focused on upgrade comparison
 */
export interface UpgradeFeatures {
  /** Monthly minutes quota */
  monthlyMinutesQuota: number;
  /** Max podcasts (null = unlimited) */
  maxPodcasts: number | null;
  /** Max episode duration in minutes */
  maxEpisodeDurationMinutes: number;
  /** Data retention in days */
  retentionDays: number;
  /** Can publish publicly */
  canPublishPublicly: boolean;
  /** Has analytics access */
  hasAnalytics: boolean;
}

/**
 * An eligible upgrade plan with pricing and features (F089)
 * Represents a tier that the user can upgrade to
 */
export interface EligiblePlan {
  /** Tier name (e.g., 'pro', 'enterprise') */
  tierName: string;
  /** Display name (e.g., 'Pro Tier') */
  displayName: string;
  /** Sort order for display */
  sortOrder: number;
  /** Monthly pricing information */
  monthlyPricing: UpgradePricingInfo;
  /** Annual pricing information (null if not available) */
  annualPricing: UpgradePricingInfo | null;
  /** Tier features */
  features: UpgradeFeatures;
}

/**
 * Response from GET /pricing/upgrade-options
 * F089: Returns plans user can upgrade to based on sort_order
 * Note: Backend uses camelCase serialization (Pydantic alias_generator=to_camel)
 */
export interface UpgradeOptionsResponse {
  /** User's current tier name (e.g., 'free', 'pro') */
  currentTier: string;
  /** Current tier's sort order for comparison */
  currentSortOrder: number;
  /** Plans available for upgrade (sort_order > current) */
  eligiblePlans: EligiblePlan[];
}

/**
 * Request for POST /billing/subscriptions/checkout
 * F089: Creates Stripe Checkout session for subscription upgrade
 */
export interface CheckoutRequest {
  /** Plan ID from subscription_plans table */
  plan_id: number;
  /** Billing frequency */
  billing_interval: 'month' | 'year';
  /** URL after successful payment */
  success_url: string;
  /** URL if checkout cancelled */
  cancel_url: string;
}

/**
 * Response from POST /billing/subscriptions/checkout
 * F089: Returns Stripe Checkout URL for redirect
 */
export interface CheckoutResponse {
  /** Stripe Checkout URL to redirect to */
  checkout_url: string;
  /** Stripe Checkout Session ID */
  session_id: string;
}

/**
 * Request for POST /billing/subscriptions/switch-interval
 * F089: Switches between monthly and annual billing
 */
export interface SwitchIntervalRequest {
  /** Target billing interval */
  target_interval: 'month' | 'year';
}

/**
 * Response from POST /billing/subscriptions/switch-interval
 * F089: Confirmation of billing interval change
 */
export interface SwitchIntervalResponse {
  /** Whether the switch was successful */
  success: boolean;
  /** Human-readable message */
  message: string;
  /** When the change takes effect */
  effective_date: string;
  /** New price in cents */
  new_price_cents: number;
  /** New billing interval */
  new_interval: 'month' | 'year';
  /** Proration amount in cents (positive = charge, negative = credit) */
  proration_amount_cents?: number;
}
