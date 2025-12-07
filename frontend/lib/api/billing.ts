// Billing API Client for F047 Stripe Integration
// Provides typed API functions for all billing endpoints

import { apiClient } from './client';
import type {
  GetPlansResponse,
  Subscription,
  CreateSubscriptionRequest,
  CreateSubscriptionResponse,
  CancelSubscriptionRequest,
  CancelSubscriptionResponse,
  PurchaseMinutesRequest,
  PurchaseMinutesResponse,
  GetInvoicesRequest,
  GetInvoicesResponse,
  Invoice,
  CreatePortalSessionRequest,
  CreatePortalSessionResponse,
  UsageSummary,
  MinutePackageListResponse,
  PackageCheckoutRequest,
  PackageCheckoutResponse,
} from '@/src/types/billing';

/**
 * Billing API client
 * All endpoints are under /billing
 */
export const billingApi = {
  // ============================================================================
  // Plans
  // ============================================================================

  /**
   * Get all available subscription plans (Free and Pro)
   * GET /billing/plans
   */
  getPlans: async (): Promise<GetPlansResponse> => {
    return apiClient<GetPlansResponse>('/billing/plans', {
      method: 'GET',
    });
  },

  // ============================================================================
  // Subscriptions
  // ============================================================================

  /**
   * Get current user's subscription
   * GET /billing/subscriptions/current
   */
  getCurrentSubscription: async (): Promise<Subscription> => {
    return apiClient<Subscription>('/billing/subscriptions/current', {
      method: 'GET',
    });
  },

  /**
   * Create a new subscription (upgrade from Free to Pro)
   * POST /billing/subscriptions/create
   */
  createSubscription: async (
    data: CreateSubscriptionRequest
  ): Promise<CreateSubscriptionResponse> => {
    return apiClient<CreateSubscriptionResponse>('/billing/subscriptions/create', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  /**
   * Cancel current subscription (downgrade to Free at period end)
   * POST /billing/subscriptions/cancel
   */
  cancelSubscription: async (
    data: CancelSubscriptionRequest = {}
  ): Promise<CancelSubscriptionResponse> => {
    return apiClient<CancelSubscriptionResponse>('/billing/subscriptions/cancel', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  // ============================================================================
  // A La Carte Minutes
  // ============================================================================

  /**
   * Purchase additional minutes (a la carte)
   * POST /billing/minutes/purchase
   */
  purchaseMinutes: async (
    data: PurchaseMinutesRequest
  ): Promise<PurchaseMinutesResponse> => {
    return apiClient<PurchaseMinutesResponse>('/billing/minutes/purchase', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  // ============================================================================
  // Invoices
  // ============================================================================

  /**
   * Get list of invoices with optional filtering
   * GET /billing/invoices
   */
  getInvoices: async (params: GetInvoicesRequest = {}): Promise<GetInvoicesResponse> => {
    const queryParams = new URLSearchParams();

    if (params.limit !== undefined) {
      queryParams.append('limit', params.limit.toString());
    }
    if (params.offset !== undefined) {
      queryParams.append('offset', params.offset.toString());
    }
    if (params.status) {
      queryParams.append('status', params.status);
    }

    const queryString = queryParams.toString();
    const endpoint = queryString ? `/billing/invoices?${queryString}` : '/billing/invoices';

    return apiClient<GetInvoicesResponse>(endpoint, {
      method: 'GET',
    });
  },

  /**
   * Get a single invoice by ID
   * GET /billing/invoices/:invoice_id
   */
  getInvoice: async (invoiceId: string): Promise<Invoice> => {
    return apiClient<Invoice>(`/billing/invoices/${invoiceId}`, {
      method: 'GET',
    });
  },

  // ============================================================================
  // Stripe Customer Portal
  // ============================================================================

  /**
   * Create a Stripe Customer Portal session for managing payment methods
   * POST /billing/portal-session
   */
  createPortalSession: async (
    data: CreatePortalSessionRequest
  ): Promise<CreatePortalSessionResponse> => {
    return apiClient<CreatePortalSessionResponse>('/billing/portal-session', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  // ============================================================================
  // Usage (F049 integration)
  // ============================================================================

  /**
   * Get usage summary for current user
   * GET /billing/usage
   * Note: This endpoint is provided by F049 but consumed by billing UI
   */
  getUsage: async (): Promise<UsageSummary> => {
    return apiClient<UsageSummary>('/billing/usage', {
      method: 'GET',
    });
  },

  // ============================================================================
  // Minute Packages (F084)
  // ============================================================================

  /**
   * Get all active minute packages
   * GET /billing/packages
   */
  getPackages: async (): Promise<MinutePackageListResponse> => {
    return apiClient<MinutePackageListResponse>('/billing/packages', {
      method: 'GET',
    });
  },

  /**
   * Create checkout session for package purchase
   * POST /billing/packages/{package_id}/checkout
   */
  createPackageCheckout: async (
    packageId: number,
    data: PackageCheckoutRequest
  ): Promise<PackageCheckoutResponse> => {
    return apiClient<PackageCheckoutResponse>(
      `/billing/packages/${packageId}/checkout`,
      {
        method: 'POST',
        body: JSON.stringify(data),
      }
    );
  },
};
