/**
 * 🔴 RED PHASE: usePricing Hook Tests
 *
 * Tests for the pricing data fetching hook
 * from F051 Dynamic Pricing API
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import {
  usePricing,
  useTier,
  useProTier,
  useFreeTier,
  useUpgradeTier,
} from '@/lib/hooks/usePricing';
import type { PricingResponse } from '@/src/types/api/pricing.generated';

// Mock the API client
vi.mock('@/lib/api/client', () => ({
  apiClient: vi.fn(),
}));

const mockPricingResponse: PricingResponse = {
  tiers: [
    {
      tierName: 'free',
      displayName: 'Free Tier',
      description: 'Perfect for getting started',
      monthlyMinutesQuota: 30,
      maxPodcasts: 3,
      maxEpisodeDurationMinutes: 10,
      retentionDays: 30,
      features: {
        canPublishPublicly: false,
        hasAnalytics: false,
        hasYoutubeIntegration: false,
        hasRssFeeds: false,
      },
      pricing: {
        priceCents: 0,
        currency: 'USD',
        billingInterval: 'month',
        stripePriceId: null,
      },
      isHighlighted: false,
      ctaText: 'Get Started Free',
      sortOrder: 0,
    },
    {
      tierName: 'pro',
      displayName: 'Pro Tier',
      description: 'For serious podcast creators',
      monthlyMinutesQuota: 240,
      maxPodcasts: null,
      maxEpisodeDurationMinutes: 60,
      retentionDays: 90,
      features: {
        canPublishPublicly: true,
        hasAnalytics: true,
        hasYoutubeIntegration: false,
        hasRssFeeds: false,
      },
      pricing: {
        priceCents: 1000,
        currency: 'USD',
        billingInterval: 'month',
        stripePriceId: 'price_xxx',
      },
      isHighlighted: true,
      ctaText: 'Upgrade to Pro',
      sortOrder: 1,
    },
  ],
  currentUserTier: 'free',
};

describe('usePricing hook', () => {
  let queryClient: QueryClient;

  const createWrapper = () => {
    return function Wrapper({ children }: { children: React.ReactNode }) {
      return React.createElement(
        QueryClientProvider,
        { client: queryClient },
        children
      );
    };
  };

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: {
          retry: false,
          gcTime: 0,
        },
      },
    });
    vi.clearAllMocks();
  });

  describe('usePricing', () => {
    it('fetches pricing data from API', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPricingResponse);

      const { result } = renderHook(() => usePricing(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.data?.tiers).toHaveLength(2);
      expect(result.current.data?.currentUserTier).toBe('free');
    });

    it('returns loading state while fetching', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockImplementation(
        () => new Promise(() => {}) // Never resolves
      );

      const { result } = renderHook(() => usePricing(), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(true);
    });

    it('handles API errors gracefully', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockRejectedValue(new Error('API Error'));

      const { result } = renderHook(() => usePricing(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isError).toBe(true));
      expect(result.current.error).toBeDefined();
    });
  });

  describe('useTier', () => {
    it('returns specific tier by name', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPricingResponse);

      const { result } = renderHook(() => useTier('pro'), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.tier?.tierName).toBe('pro');
      expect(result.current.tier?.monthlyMinutesQuota).toBe(240);
    });

    it('returns undefined for non-existent tier', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPricingResponse);

      const { result } = renderHook(() => useTier('nonexistent'), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.tier).toBeUndefined();
    });
  });

  describe('useProTier', () => {
    it('returns Pro tier data', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPricingResponse);

      const { result } = renderHook(() => useProTier(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.tier?.tierName).toBe('pro');
      expect(result.current.tier?.pricing?.priceCents).toBe(1000);
    });
  });

  describe('useFreeTier', () => {
    it('returns Free tier data', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPricingResponse);

      const { result } = renderHook(() => useFreeTier(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.tier?.tierName).toBe('free');
      expect(result.current.tier?.monthlyMinutesQuota).toBe(30);
    });
  });

  describe('useUpgradeTier', () => {
    it('returns next tier for upgrade from free', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPricingResponse);

      const { result } = renderHook(() => useUpgradeTier('free'), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.tier?.tierName).toBe('pro');
    });

    it('returns undefined when already on highest tier', async () => {
      const { apiClient } = await import('@/lib/api/client');
      vi.mocked(apiClient).mockResolvedValue(mockPricingResponse);

      const { result } = renderHook(() => useUpgradeTier('pro'), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.tier).toBeUndefined();
    });
  });
});
