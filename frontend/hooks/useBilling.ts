// Custom React hooks for billing operations using TanStack Query
// Provides query and mutation hooks for all billing API calls

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { billingApi } from '@/lib/api/billing';
import type {
  CreateSubscriptionRequest,
  CancelSubscriptionRequest,
  PurchaseMinutesRequest,
  GetInvoicesRequest,
  CreatePortalSessionRequest,
} from '@/src/types/billing';

// ============================================================================
// Query Keys
// ============================================================================

export const billingKeys = {
  all: ['billing'] as const,
  plans: () => [...billingKeys.all, 'plans'] as const,
  subscription: () => [...billingKeys.all, 'subscription'] as const,
  invoices: (params?: GetInvoicesRequest) =>
    [...billingKeys.all, 'invoices', params] as const,
  invoice: (id: string) => [...billingKeys.all, 'invoice', id] as const,
  usage: () => [...billingKeys.all, 'usage'] as const,
};

// ============================================================================
// Plans
// ============================================================================

/**
 * Fetch all subscription plans (Free and Pro)
 */
export function usePlans() {
  return useQuery({
    queryKey: billingKeys.plans(),
    queryFn: billingApi.getPlans,
    staleTime: 1000 * 60 * 60, // 1 hour (plans rarely change)
  });
}

// ============================================================================
// Subscription
// ============================================================================

/**
 * Fetch current user's subscription
 */
export function useSubscription() {
  return useQuery({
    queryKey: billingKeys.subscription(),
    queryFn: billingApi.getCurrentSubscription,
    staleTime: 1000 * 60 * 5, // 5 minutes
  });
}

/**
 * Create a new subscription (upgrade)
 * Invalidates subscription query on success
 */
export function useCreateSubscription() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateSubscriptionRequest) =>
      billingApi.createSubscription(data),
    onSuccess: () => {
      // Invalidate and refetch subscription and usage
      queryClient.invalidateQueries({ queryKey: billingKeys.subscription() });
      queryClient.invalidateQueries({ queryKey: billingKeys.usage() });
    },
  });
}

/**
 * Cancel current subscription (downgrade)
 * Invalidates subscription query on success
 */
export function useCancelSubscription() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CancelSubscriptionRequest = {}) =>
      billingApi.cancelSubscription(data),
    onSuccess: () => {
      // Invalidate and refetch subscription
      queryClient.invalidateQueries({ queryKey: billingKeys.subscription() });
    },
  });
}

// ============================================================================
// Minutes Purchase
// ============================================================================

/**
 * Purchase a la carte minutes
 * Invalidates usage query on success
 */
export function usePurchaseMinutes() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: PurchaseMinutesRequest) => billingApi.purchaseMinutes(data),
    onSuccess: () => {
      // Invalidate and refetch usage and invoices
      queryClient.invalidateQueries({ queryKey: billingKeys.usage() });
      queryClient.invalidateQueries({ queryKey: billingKeys.invoices() });
    },
  });
}

// ============================================================================
// Invoices
// ============================================================================

/**
 * Fetch invoices with optional filtering
 */
export function useInvoices(params: GetInvoicesRequest = {}) {
  return useQuery({
    queryKey: billingKeys.invoices(params),
    queryFn: () => billingApi.getInvoices(params),
    staleTime: 1000 * 60, // 1 minute
  });
}

/**
 * Fetch a single invoice by ID
 */
export function useInvoice(invoiceId: string) {
  return useQuery({
    queryKey: billingKeys.invoice(invoiceId),
    queryFn: () => billingApi.getInvoice(invoiceId),
    enabled: !!invoiceId,
    staleTime: 1000 * 60 * 5, // 5 minutes
  });
}

// ============================================================================
// Stripe Customer Portal
// ============================================================================

/**
 * Create a Stripe Customer Portal session
 * Opens portal in new window on success
 */
export function useCreatePortalSession() {
  return useMutation({
    mutationFn: (data: CreatePortalSessionRequest) =>
      billingApi.createPortalSession(data),
    onSuccess: (response) => {
      // Open portal in new window
      window.open(response.url, '_blank');
    },
  });
}

// ============================================================================
// Usage (F049 integration)
// ============================================================================

/**
 * Fetch usage summary for current user
 */
export function useUsage() {
  return useQuery({
    queryKey: billingKeys.usage(),
    queryFn: billingApi.getUsage,
    staleTime: 1000 * 60, // 1 minute
  });
}
