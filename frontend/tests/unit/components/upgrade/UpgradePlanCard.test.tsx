/**
 * Unit tests for UpgradePlanCard component (F089)
 *
 * RED Phase: Tests written first before implementation
 */
import { render, screen, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom';
import { UpgradePlanCard } from '@/components/upgrade/UpgradePlanCard';
import type { PricingTier } from '@/src/types/api/pricing.generated';

const mockProTier: PricingTier = {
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
    billingInterval: 'month',
    stripePriceId: 'price_xxx',
    planGroupId: 1,
  },
  annualPricing: {
    priceCents: 10000,
    currency: 'USD',
    billingInterval: 'year',
    stripePriceId: 'price_yyy',
    planGroupId: 1,
    monthlyCostCents: 833,
    savingsPercent: 17,
    savingsCents: 2000,
  },
  isHighlighted: true,
  ctaText: 'Upgrade Now',
  sortOrder: 2,
};

// Extended tier type with planId for testing
interface ExtendedPricingTier extends Omit<PricingTier, 'pricing' | 'annualPricing'> {
  pricing: PricingTier['pricing'] & { planId?: number };
  annualPricing: PricingTier['annualPricing'] & { planId?: number };
}

const mockProTierWithPlanIds: ExtendedPricingTier = {
  ...mockProTier,
  pricing: {
    ...mockProTier.pricing!,
    planId: 2,
  },
  annualPricing: {
    ...mockProTier.annualPricing!,
    planId: 3,
  },
};

describe('UpgradePlanCard', () => {
  describe('Monthly Billing', () => {
    it('displays monthly price when monthly billing selected', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
        />
      );

      expect(screen.getByText('$10')).toBeInTheDocument();
      expect(screen.getByText('/mo')).toBeInTheDocument();
    });

    it('calls onSelect with monthly plan ID when clicked', () => {
      const onSelect = jest.fn();
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="month"
          onSelect={onSelect}
        />
      );

      fireEvent.click(screen.getByRole('button', { name: /upgrade/i }));
      expect(onSelect).toHaveBeenCalledWith(2); // monthly plan_id
    });
  });

  describe('Annual Billing', () => {
    it('displays effective monthly price when annual billing selected', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="year"
          onSelect={jest.fn()}
        />
      );

      // $8.33 is the monthly equivalent of $100/year
      expect(screen.getByText('$8.33')).toBeInTheDocument();
    });

    it('shows savings badge for annual billing', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="year"
          onSelect={jest.fn()}
        />
      );

      expect(screen.getByText(/save 17%/i)).toBeInTheDocument();
    });

    it('shows billed annually text', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="year"
          onSelect={jest.fn()}
        />
      );

      expect(screen.getByText(/billed annually/i)).toBeInTheDocument();
      expect(screen.getByText(/\$100\/year/i)).toBeInTheDocument();
    });

    it('calls onSelect with annual plan ID when clicked', () => {
      const onSelect = jest.fn();
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="year"
          onSelect={onSelect}
        />
      );

      fireEvent.click(screen.getByRole('button', { name: /upgrade/i }));
      expect(onSelect).toHaveBeenCalledWith(3); // annual plan_id
    });
  });

  describe('Loading State', () => {
    it('shows loading state when isLoading is true', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
          isLoading={true}
        />
      );

      expect(screen.getByRole('button')).toBeDisabled();
      expect(screen.getByText(/processing/i)).toBeInTheDocument();
    });

    it('button is enabled when not loading', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
          isLoading={false}
        />
      );

      expect(screen.getByRole('button')).not.toBeDisabled();
    });
  });

  describe('Tier Features', () => {
    it('displays tier features correctly', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
        />
      );

      expect(screen.getByText('240 minutes')).toBeInTheDocument();
      expect(screen.getByText(/unlimited podcasts/i)).toBeInTheDocument();
      expect(screen.getByText(/60 min/i)).toBeInTheDocument();
      expect(screen.getByText(/365 days/i)).toBeInTheDocument();
    });

    it('displays public publishing feature when available', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
        />
      );

      expect(screen.getByText('Public publishing')).toBeInTheDocument();
    });

    it('displays analytics feature when available', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
        />
      );

      expect(screen.getByText('Advanced analytics')).toBeInTheDocument();
    });

    it('displays RSS feature when available', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
        />
      );

      expect(screen.getByText('RSS feed generation')).toBeInTheDocument();
    });
  });

  describe('Highlighting', () => {
    it('shows "Most Popular" badge when highlighted', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
        />
      );

      expect(screen.getByText('Most Popular')).toBeInTheDocument();
    });

    it('does not show badge when not highlighted', () => {
      const nonHighlightedTier = {
        ...mockProTierWithPlanIds,
        isHighlighted: false,
      };
      render(
        <UpgradePlanCard
          tier={nonHighlightedTier as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
        />
      );

      expect(screen.queryByText('Most Popular')).not.toBeInTheDocument();
    });
  });

  describe('Data Test ID', () => {
    it('has correct data-testid attribute', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
        />
      );

      expect(screen.getByTestId('upgrade-plan-card-pro')).toBeInTheDocument();
    });
  });

  describe('Tier Display', () => {
    it('displays tier display name', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
        />
      );

      expect(screen.getByText('Pro Tier')).toBeInTheDocument();
    });

    it('displays tier description', () => {
      render(
        <UpgradePlanCard
          tier={mockProTierWithPlanIds as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
        />
      );

      expect(screen.getByText('For power users')).toBeInTheDocument();
    });
  });

  describe('Limited Podcasts', () => {
    it('displays specific podcast limit when not unlimited', () => {
      const limitedTier = {
        ...mockProTierWithPlanIds,
        maxPodcasts: 10,
      };
      render(
        <UpgradePlanCard
          tier={limitedTier as unknown as PricingTier}
          billingInterval="month"
          onSelect={jest.fn()}
        />
      );

      expect(screen.getByText(/10/)).toBeInTheDocument();
      expect(screen.getByText(/podcasts/i)).toBeInTheDocument();
    });
  });
});
