/**
 * API client for upgrade-related endpoints (F089)
 *
 * Provides functions for:
 * - Fetching upgrade-eligible plans based on current tier
 * - Creating Stripe Checkout sessions for subscription upgrades
 */
import { apiClient } from './client';
import type {
  UpgradeOptionsResponse,
  CheckoutRequest,
  CheckoutResponse,
} from '@/src/types/api/upgrade.generated';

export type { UpgradeOptionsResponse, CheckoutRequest, CheckoutResponse };

export const upgradeApi = {
  /**
   * Get plans available for upgrade based on current tier
   *
   * F089: Filters by sort_order > current tier's sort_order
   * Returns only plans user can actually upgrade to
   *
   * @returns Upgrade options with current tier and eligible plans
   */
  getUpgradeOptions: async (): Promise<UpgradeOptionsResponse> => {
    return apiClient<UpgradeOptionsResponse>('/pricing/upgrade-options');
  },

  /**
   * Create Stripe Checkout session for subscription upgrade
   *
   * F089: Returns Stripe Checkout URL for redirect
   * Uses Stripe Checkout (not Elements) for subscription purchases
   *
   * @param request - Checkout session parameters
   * @returns Stripe Checkout URL and session ID
   */
  createCheckoutSession: async (request: CheckoutRequest): Promise<CheckoutResponse> => {
    return apiClient<CheckoutResponse>('/billing/subscriptions/checkout', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  },
};
