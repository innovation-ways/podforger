/**
 * usePricing Hook - F051 Dynamic Pricing
 *
 * Provides React Query hooks for fetching pricing data from the API.
 * Includes caching with 1-hour stale time for efficient data fetching.
 */

'use client';

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import type { PricingResponse, PricingTier } from '@/src/types/api/pricing.generated';

// ============================================================================
// Query Keys
// ============================================================================

export const pricingKeys = {
  all: ['pricing'] as const,
  detail: () => [...pricingKeys.all, 'detail'] as const,
};

// ============================================================================
// API Fetcher
// ============================================================================

/**
 * Fetch pricing data from API
 * @returns Promise<PricingResponse>
 */
async function fetchPricing(): Promise<PricingResponse> {
  return apiClient<PricingResponse>('/pricing');
}

// ============================================================================
// Main Hook
// ============================================================================

/**
 * Hook to fetch pricing data with caching
 *
 * @returns Query result with pricing data
 *
 * @example
 * const { data, isLoading, error } = usePricing();
 * if (data) {
 *   data.tiers.map(tier => <PricingCard key={tier.tierName} tier={tier} />)
 * }
 */
export function usePricing() {
  return useQuery<PricingResponse>({
    queryKey: pricingKeys.detail(),
    queryFn: fetchPricing,
    staleTime: 1000 * 60 * 60, // 1 hour
    gcTime: 1000 * 60 * 60 * 2, // 2 hours (cache time)
    retry: 2, // Retry twice on failure
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 3000), // Exponential backoff: 1s, 2s
  });
}

// ============================================================================
// Tier-Specific Hooks
// ============================================================================

/**
 * Get a specific tier by name
 *
 * @param tierName - Tier name to find (e.g., 'free', 'pro')
 * @returns Pricing tier or undefined
 *
 * @example
 * const { tier, isLoading } = useTier('pro');
 * if (tier) {
 *   console.log(tier.monthlyMinutesQuota); // 240
 * }
 */
export function useTier(tierName: string) {
  const query = usePricing();
  const tier = query.data?.tiers.find((t) => t.tierName === tierName);

  return {
    tier,
    ...query,
  };
}

/**
 * Get the Pro tier specifically
 *
 * @returns Pro tier data
 *
 * @example
 * const { tier: proTier, isLoading } = useProTier();
 * if (proTier) {
 *   console.log(proTier.pricing?.priceCents); // 1000
 * }
 */
export function useProTier() {
  return useTier('pro');
}

/**
 * Get the Free tier specifically
 *
 * @returns Free tier data
 *
 * @example
 * const { tier: freeTier, isLoading } = useFreeTier();
 * if (freeTier) {
 *   console.log(freeTier.monthlyMinutesQuota); // 30
 * }
 */
export function useFreeTier() {
  return useTier('free');
}

/**
 * Get the next tier for upgrade (e.g., free -> pro)
 *
 * @param currentTierName - Current tier name
 * @returns Next tier for upgrade, or undefined if on highest tier
 *
 * @example
 * const { tier: upgradeTier, isLoading } = useUpgradeTier('free');
 * if (upgradeTier) {
 *   console.log(upgradeTier.tierName); // 'pro'
 * }
 */
export function useUpgradeTier(currentTierName: string) {
  const query = usePricing();

  const currentTier = query.data?.tiers.find(
    (t) => t.tierName === currentTierName
  );
  const nextTier = query.data?.tiers.find(
    (t) =>
      t.sortOrder > (currentTier?.sortOrder ?? -1) && t.pricing !== null
  );

  return {
    tier: nextTier,
    ...query,
  };
}

// ============================================================================
// Utility Types
// ============================================================================

export type { PricingResponse, PricingTier };
