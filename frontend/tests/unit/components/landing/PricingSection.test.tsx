/**
 * PricingSection Unit Tests
 * Tests for "Most Popular" badge visibility fix
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import { PricingSection } from '@/components/landing/PricingSection';
import { usePricing } from '@/lib/hooks/usePricing';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock the pricing hook
jest.mock('@/lib/hooks/usePricing', () => ({
  usePricing: jest.fn(),
}));

const mockUsePricing = usePricing as jest.Mock;

const mockPricingData = {
  tiers: [
    {
      tierName: 'free',
      displayName: 'Free Tier',
      description: 'Get started with podcast generation',
      pricing: { priceCents: 0 },
      annualPricing: null,
      isHighlighted: false,
      monthlyMinutesQuota: 30,
      maxPodcasts: 3,
      maxEpisodeDurationMinutes: 15,
      retentionDays: 60,
      features: {
        canPublishPublicly: false,
        hasAnalytics: false,
        hasYoutubeIntegration: false,
        hasRssFeeds: false,
      },
      ctaText: 'Get Started Free',
    },
    {
      tierName: 'pro',
      displayName: 'Pro Tier',
      description: 'Unlock the full potential',
      pricing: { priceCents: 1000 },
      annualPricing: {
        priceCents: 10000,
        monthlyCostCents: 833,
        savingsCents: 2000,
        savingsPercent: 17,
      },
      isHighlighted: true,
      monthlyMinutesQuota: 240,
      maxPodcasts: -1,
      maxEpisodeDurationMinutes: 60,
      retentionDays: 365,
      features: {
        canPublishPublicly: true,
        hasAnalytics: true,
        hasYoutubeIntegration: false,
        hasRssFeeds: true,
      },
      ctaText: 'Upgrade to Pro',
    },
  ],
};

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('PricingSection', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Layout Fixes - Most Popular Badge Visibility', () => {
    beforeEach(() => {
      mockUsePricing.mockReturnValue({
        data: mockPricingData,
        isLoading: false,
        error: null,
      });
    });

    it('renders Most Popular badge on highlighted tier', () => {
      render(<PricingSection />, { wrapper: createWrapper() });

      const badge = screen.getByText('Most Popular');
      expect(badge).toBeInTheDocument();
    });

    it('Most Popular badge has proper positioning to prevent truncation', () => {
      render(<PricingSection />, { wrapper: createWrapper() });

      const badge = screen.getByText('Most Popular');
      const parentDiv = badge.parentElement;

      // Badge should have -top-5 for proper spacing (not -top-4 which caused truncation)
      expect(parentDiv).toHaveClass('-top-5');
      // Badge should have whitespace-nowrap to prevent text wrapping
      expect(parentDiv).toHaveClass('whitespace-nowrap');
      // Badge should have proper z-index for visibility
      expect(parentDiv).toHaveClass('z-20');
    });

    it('Most Popular badge is absolutely positioned', () => {
      render(<PricingSection />, { wrapper: createWrapper() });

      const badge = screen.getByText('Most Popular');
      const parentDiv = badge.parentElement;

      expect(parentDiv).toHaveClass('absolute');
      expect(parentDiv).toHaveClass('left-1/2');
      expect(parentDiv).toHaveClass('-translate-x-1/2');
    });

    it('Most Popular badge has proper styling', () => {
      render(<PricingSection />, { wrapper: createWrapper() });

      const badge = screen.getByText('Most Popular');
      const parentDiv = badge.parentElement;

      expect(parentDiv).toHaveClass('rounded-full');
      expect(parentDiv).toHaveClass('bg-primary');
      expect(parentDiv).toHaveClass('text-primary-foreground');
    });

    it('only highlighted tier shows Most Popular badge', () => {
      render(<PricingSection />, { wrapper: createWrapper() });

      // Should only have one "Most Popular" badge
      const badges = screen.queryAllByText('Most Popular');
      expect(badges).toHaveLength(1);
    });
  });
});
