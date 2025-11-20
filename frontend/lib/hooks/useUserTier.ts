/**
 * F025: Simplified user tier hook for publishing components
 * Wraps useTierData with convenient helper flags
 */

'use client';

import { useTierData } from '@/hooks/useTierData';

export interface UserTierHook {
  tier: string;
  isPro: boolean;
  isFree: boolean;
  isCreator: boolean;
  canPublishPublicly: boolean;
  isLoading: boolean;
  error: Error | null;
}

/**
 * Hook to get user tier with convenient helper flags
 *
 * @example
 * const { tier, isPro, canPublishPublicly } = useUserTier();
 *
 * if (isPro && canPublishPublicly) {
 *   // Show publish button
 * }
 */
export function useUserTier(): UserTierHook {
  const { tierData, isLoading, error } = useTierData();

  const tier = tierData?.tier || 'free';
  const isPro = tier === 'pro' || tier === 'creator';
  const isFree = tier === 'free';
  const isCreator = tier === 'creator';
  const canPublishPublicly = tierData?.features?.can_publish_publicly || false;

  return {
    tier,
    isPro,
    isFree,
    isCreator,
    canPublishPublicly,
    isLoading,
    error: error as Error | null,
  };
}
