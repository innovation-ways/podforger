/**
 * Unit tests for useUpgrade hooks (F089)
 *
 * RED Phase: Tests written first before implementation
 */
import { renderHook, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { ReactNode } from 'react';

// Mock the upgrade API module
jest.mock('@/lib/api/upgrade', () => ({
  upgradeApi: {
    getUpgradeOptions: jest.fn(),
    createCheckoutSession: jest.fn(),
  },
}));

// Mock sonner toast
jest.mock('sonner', () => ({
  toast: {
    error: jest.fn(),
    success: jest.fn(),
  },
}));

// Import after mocking
import { useUpgradeOptions, useSubscriptionCheckout } from '@/lib/hooks/useUpgrade';
import { upgradeApi } from '@/lib/api/upgrade';

const mockUpgradeApi = upgradeApi as jest.Mocked<typeof upgradeApi>;

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
  return function Wrapper({ children }: { children: ReactNode }) {
    return (
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    );
  };
};

describe('useUpgradeOptions', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches upgrade options successfully', async () => {
    const mockData = {
      current_tier: 'free',
      current_sort_order: 1,
      eligible_plans: [
        {
          tierName: 'pro',
          displayName: 'Pro Tier',
          description: 'For power users',
          monthlyMinutesQuota: 240,
          maxPodcasts: null,
          maxEpisodeDurationMinutes: 60,
          retentionDays: 365,
          features: {
            canPublishPublicly: true,
            hasAnalytics: true,
            hasYoutubeIntegration: false,
            hasRssFeeds: true,
          },
          pricing: {
            priceCents: 1000,
            currency: 'USD',
            billingInterval: 'month' as const,
            stripePriceId: 'price_xxx',
            planGroupId: 1,
            planId: 2,
          },
          annualPricing: {
            priceCents: 10000,
            currency: 'USD',
            billingInterval: 'year' as const,
            stripePriceId: 'price_yyy',
            planGroupId: 1,
            monthlyCostCents: 833,
            savingsPercent: 17,
            savingsCents: 2000,
            planId: 3,
          },
          isHighlighted: true,
          ctaText: 'Upgrade Now',
          sortOrder: 2,
        },
      ],
    };
    mockUpgradeApi.getUpgradeOptions.mockResolvedValue(mockData);

    const { result } = renderHook(() => useUpgradeOptions(), {
      wrapper: createWrapper(),
    });

    // Initially loading
    expect(result.current.isLoading).toBe(true);

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data).toEqual(mockData);
    expect(mockUpgradeApi.getUpgradeOptions).toHaveBeenCalledTimes(1);
  });

  it('handles error state', async () => {
    mockUpgradeApi.getUpgradeOptions.mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useUpgradeOptions(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(result.current.error).toBeDefined();
  });

  it('returns empty eligible_plans for pro user', async () => {
    const mockData = {
      current_tier: 'pro',
      current_sort_order: 2,
      eligible_plans: [],
    };
    mockUpgradeApi.getUpgradeOptions.mockResolvedValue(mockData);

    const { result } = renderHook(() => useUpgradeOptions(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.eligible_plans).toHaveLength(0);
    expect(result.current.data?.current_tier).toBe('pro');
  });
});

describe('useSubscriptionCheckout', () => {
  let originalLocation: Location;

  beforeEach(() => {
    jest.clearAllMocks();
    // Save original location
    originalLocation = window.location;
    // Mock window.location
    delete (window as unknown as { location?: Location }).location;
    window.location = { href: '' } as Location;
  });

  afterEach(() => {
    // Restore original location
    window.location = originalLocation;
  });

  it('calls API and redirects on success', async () => {
    const mockResponse = {
      checkout_url: 'https://checkout.stripe.com/pay/cs_test',
      session_id: 'cs_test_123',
    };
    mockUpgradeApi.createCheckoutSession.mockResolvedValue(mockResponse);

    const { result } = renderHook(() => useSubscriptionCheckout(), {
      wrapper: createWrapper(),
    });

    act(() => {
      result.current.mutate({
        planId: 2,
        billingInterval: 'month',
        successUrl: 'http://localhost/success',
        cancelUrl: 'http://localhost/cancel',
      });
    });

    await waitFor(() => {
      expect(window.location.href).toBe(mockResponse.checkout_url);
    });

    expect(mockUpgradeApi.createCheckoutSession).toHaveBeenCalledWith({
      plan_id: 2,
      billing_interval: 'month',
      success_url: 'http://localhost/success',
      cancel_url: 'http://localhost/cancel',
    });
  });

  it('calls API with annual billing interval', async () => {
    const mockResponse = {
      checkout_url: 'https://checkout.stripe.com/pay/cs_test_annual',
      session_id: 'cs_test_456',
    };
    mockUpgradeApi.createCheckoutSession.mockResolvedValue(mockResponse);

    const { result } = renderHook(() => useSubscriptionCheckout(), {
      wrapper: createWrapper(),
    });

    act(() => {
      result.current.mutate({
        planId: 3,
        billingInterval: 'year',
        successUrl: 'http://localhost/success',
        cancelUrl: 'http://localhost/cancel',
      });
    });

    await waitFor(() => {
      expect(window.location.href).toBe(mockResponse.checkout_url);
    });

    expect(mockUpgradeApi.createCheckoutSession).toHaveBeenCalledWith({
      plan_id: 3,
      billing_interval: 'year',
      success_url: 'http://localhost/success',
      cancel_url: 'http://localhost/cancel',
    });
  });

  it('shows toast error on API failure', async () => {
    const { toast } = jest.requireMock('sonner');
    mockUpgradeApi.createCheckoutSession.mockRejectedValue(new Error('Payment failed'));

    const { result } = renderHook(() => useSubscriptionCheckout(), {
      wrapper: createWrapper(),
    });

    act(() => {
      result.current.mutate({
        planId: 2,
        billingInterval: 'month',
        successUrl: 'http://localhost/success',
        cancelUrl: 'http://localhost/cancel',
      });
    });

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });

    expect(toast.error).toHaveBeenCalledWith(
      'Failed to start checkout',
      expect.objectContaining({
        description: expect.any(String),
      })
    );
  });

  it('sets isPending during mutation', async () => {
    // Create a promise that we can control
    let resolvePromise: (value: unknown) => void;
    const pendingPromise = new Promise((resolve) => {
      resolvePromise = resolve;
    });
    mockUpgradeApi.createCheckoutSession.mockReturnValue(pendingPromise as Promise<{ checkout_url: string; session_id: string }>);

    const { result } = renderHook(() => useSubscriptionCheckout(), {
      wrapper: createWrapper(),
    });

    expect(result.current.isPending).toBe(false);

    act(() => {
      result.current.mutate({
        planId: 2,
        billingInterval: 'month',
        successUrl: 'http://localhost/success',
        cancelUrl: 'http://localhost/cancel',
      });
    });

    await waitFor(() => {
      expect(result.current.isPending).toBe(true);
    });

    // Resolve the promise
    act(() => {
      resolvePromise!({ checkout_url: 'https://stripe.com', session_id: 'test' });
    });

    await waitFor(() => {
      expect(result.current.isPending).toBe(false);
    });
  });
});
