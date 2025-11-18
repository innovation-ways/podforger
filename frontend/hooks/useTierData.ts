// Custom React hook for tier data using TanStack Query
// Provides query hooks for tier information and feature access

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import type {
  UserTierResponse,
  TierComparisonResponse,
  DowngradePreviewResponse,
} from '@/lib/types/api/tiers.generated';

// ============================================================================
// Query Keys
// ============================================================================

export const tierKeys = {
  all: ['tier'] as const,
  user: () => [...tierKeys.all, 'user'] as const,
  tiers: () => [...tierKeys.all, 'tiers'] as const,
  downgradePreview: (targetTier: string) =>
    [...tierKeys.all, 'downgrade-preview', targetTier] as const,
};

// ============================================================================
// User Tier
// ============================================================================

/**
 * Fetch current user's tier configuration and quota usage
 *
 * @returns User tier data including:
 * - Current tier (free, pro, creator)
 * - Quota usage (podcasts, monthly minutes)
 * - Feature access flags
 * - Billing period information
 *
 * @example
 * const { tierData, isLoading, error } = useTierData();
 *
 * if (tierData?.features.can_publish_publicly) {
 *   // User can publish publicly
 * }
 */
export function useTierData() {
  const query = useQuery<UserTierResponse>({
    queryKey: tierKeys.user(),
    queryFn: async () => {
      return apiClient<UserTierResponse>('/users/me/tier');
    },
    staleTime: 1000 * 60 * 5, // 5 minutes
    refetchOnWindowFocus: true,
  });

  return {
    tierData: query.data,
    isLoading: query.isLoading,
    error: query.error,
    refetch: query.refetch,
  };
}

// ============================================================================
// All Tiers (Pricing Page)
// ============================================================================

/**
 * Fetch all available tier configurations for pricing comparison
 *
 * @returns List of all active tiers with their features and quotas
 *
 * @example
 * const { tiers, isLoading } = useTiers();
 *
 * tiers?.tiers.map(tier => (
 *   <PricingCard key={tier.tier_name} tier={tier} />
 * ))
 */
export function useTiers() {
  const query = useQuery<TierComparisonResponse>({
    queryKey: tierKeys.tiers(),
    queryFn: async () => {
      return apiClient<TierComparisonResponse>('/tiers');
    },
    staleTime: 1000 * 60 * 60, // 1 hour (tiers rarely change)
  });

  return {
    tiers: query.data,
    isLoading: query.isLoading,
    error: query.error,
  };
}

// ============================================================================
// Downgrade Preview
// ============================================================================

/**
 * Preview which podcasts would be affected by downgrading to a target tier
 *
 * @param targetTier - Target tier to downgrade to (e.g., 'free')
 * @param enabled - Whether to enable the query
 *
 * @returns Preview of affected podcasts and downgrade consequences
 *
 * @example
 * const { preview, isLoading } = useDowngradePreview('free', isModalOpen);
 *
 * if (preview?.total_affected > 0) {
 *   // Show warning about affected podcasts
 * }
 */
export function useDowngradePreview(targetTier: string, enabled: boolean = true) {
  const query = useQuery<DowngradePreviewResponse>({
    queryKey: tierKeys.downgradePreview(targetTier),
    queryFn: async () => {
      return apiClient<DowngradePreviewResponse>(
        `/users/me/downgrade-preview?target_tier=${targetTier}`
      );
    },
    enabled: enabled && !!targetTier,
    staleTime: 1000 * 60, // 1 minute
  });

  return {
    preview: query.data,
    isLoading: query.isLoading,
    error: query.error,
  };
}
