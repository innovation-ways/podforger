/**
 * React Query hooks for upgrade flow (F089)
 *
 * Provides:
 * - useUpgradeOptions: Fetch upgrade-eligible plans based on current tier
 * - useSubscriptionCheckout: Create Stripe Checkout session for subscription upgrade
 */
import { useQuery, useMutation } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  upgradeApi,
  type UpgradeOptionsResponse,
  type CheckoutResponse,
} from '@/lib/api/upgrade';

/**
 * Parameters for creating a checkout session
 */
interface CheckoutParams {
  /** Plan ID to subscribe to */
  planId: number;
  /** Billing frequency */
  billingInterval: 'month' | 'year';
  /** URL after successful payment */
  successUrl: string;
  /** URL if checkout cancelled */
  cancelUrl: string;
}

/**
 * Fetch upgrade-eligible plans based on current tier
 *
 * F089: Returns only plans with higher sort_order than current tier
 * Filters out downgrades and current plan automatically
 *
 * @returns Query result with upgrade options
 *
 * @example
 * const { data, isLoading, error } = useUpgradeOptions();
 * if (data?.eligible_plans.length === 0) {
 *   // User is on highest tier
 * }
 */
export function useUpgradeOptions() {
  return useQuery<UpgradeOptionsResponse>({
    queryKey: ['pricing', 'upgrade-options'],
    queryFn: upgradeApi.getUpgradeOptions,
    staleTime: 1000 * 60 * 60, // 1 hour - upgrade options rarely change
  });
}

/**
 * Create Stripe Checkout session for subscription upgrade
 *
 * F089: Redirects to Stripe Checkout on success
 * Uses Stripe Checkout (not Elements) consistent with minute packages
 *
 * @returns Mutation for creating checkout session
 *
 * @example
 * const checkout = useSubscriptionCheckout();
 * checkout.mutate({
 *   planId: 2,
 *   billingInterval: 'month',
 *   successUrl: 'https://app.podforger.com/billing?success=true',
 *   cancelUrl: 'https://app.podforger.com/upgrade?cancelled=true',
 * });
 */
export function useSubscriptionCheckout() {
  return useMutation<CheckoutResponse, Error, CheckoutParams>({
    mutationFn: async (params) => {
      return upgradeApi.createCheckoutSession({
        plan_id: params.planId,
        billing_interval: params.billingInterval,
        success_url: params.successUrl,
        cancel_url: params.cancelUrl,
      });
    },
    onSuccess: (data) => {
      // Redirect to Stripe Checkout
      window.location.href = data.checkout_url;
    },
    onError: (error) => {
      toast.error('Failed to start checkout', {
        description: error.message || 'Please try again later',
      });
    },
  });
}
