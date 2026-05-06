/**
 * UsageCard Component Tests
 *
 * Tests the UsageCard component rendering and behavior.
 * Key test: The card should NOT be clickable (no onClick handler, no cursor-pointer)
 *
 * Coverage target: 80%+
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, fireEvent } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { UsageCard } from '@/components/dashboard/UsageCard';
import { useTierData } from '@/hooks/useTierData';

// Mock the useTierData hook
vi.mock('@/hooks/useTierData');

// Mock next/navigation
const mockPush = vi.fn();
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
    replace: vi.fn(),
    back: vi.fn(),
    forward: vi.fn(),
    refresh: vi.fn(),
    prefetch: vi.fn(),
  }),
}));

// Sample tier data for testing
const mockTierData = {
  tier: 'pro',
  tierDisplayName: 'Pro Tier',
  monthlyMinutes: {
    quota: 1000,
    used: 100,
    remaining: 900,
  },
  alacarteMinutes: 50,
  billingPeriod: {
    start: new Date().toISOString(),
    end: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString(),
  },
};

describe('UsageCard', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('card click behavior', () => {
    it('should NOT navigate when card is clicked', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: mockTierData,
        isLoading: false,
        error: null,
      });

      renderWithProviders(<UsageCard />);

      const card = screen.getByTestId('usage-card');
      fireEvent.click(card);

      // The card should NOT trigger navigation to /usage
      expect(mockPush).not.toHaveBeenCalledWith('/usage');
    });

    it('should NOT have cursor-pointer class on the card', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: mockTierData,
        isLoading: false,
        error: null,
      });

      renderWithProviders(<UsageCard />);

      const card = screen.getByTestId('usage-card');
      expect(card.className).not.toContain('cursor-pointer');
    });

    it('should NOT have onClick handler on the card element', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: mockTierData,
        isLoading: false,
        error: null,
      });

      renderWithProviders(<UsageCard />);

      const card = screen.getByTestId('usage-card');
      // The onclick property should be null (no handler attached)
      expect(card.onclick).toBeNull();
    });
  });

  describe('button navigation', () => {
    it('should navigate to billing when Manage Plan button is clicked', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: mockTierData,
        isLoading: false,
        error: null,
      });

      renderWithProviders(<UsageCard />);

      const manageButton = screen.getByRole('button', { name: /manage plan/i });
      fireEvent.click(manageButton);

      expect(mockPush).toHaveBeenCalledWith('/dashboard/settings/billing');
    });

    it('should navigate to billing when Buy Minutes button is clicked', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: mockTierData,
        isLoading: false,
        error: null,
      });

      renderWithProviders(<UsageCard />);

      const buyButton = screen.getByRole('button', { name: /buy minutes/i });
      fireEvent.click(buyButton);

      expect(mockPush).toHaveBeenCalledWith('/dashboard/settings/billing');
    });
  });

  describe('loading state', () => {
    it('should show loading skeleton when data is loading', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: null,
        isLoading: true,
        error: null,
      });

      renderWithProviders(<UsageCard />);

      expect(screen.getByTestId('usage-card-loading')).toBeInTheDocument();
    });
  });

  describe('error state', () => {
    it('should show error state when there is an error', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: null,
        isLoading: false,
        error: new Error('Failed to load'),
      });

      renderWithProviders(<UsageCard />);

      expect(screen.getByTestId('usage-card-error')).toBeInTheDocument();
      expect(screen.getByText('Unable to load usage data')).toBeInTheDocument();
    });
  });

  describe('usage display', () => {
    it('should display the tier badge', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: mockTierData,
        isLoading: false,
        error: null,
      });

      renderWithProviders(<UsageCard />);

      expect(screen.getByText('Pro Tier')).toBeInTheDocument();
    });

    it('should display remaining time', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: mockTierData,
        isLoading: false,
        error: null,
      });

      renderWithProviders(<UsageCard />);

      // With 950 minutes remaining (900 + 50 alacarte), should show "15h 50m"
      expect(screen.getByText('15h 50m')).toBeInTheDocument();
      expect(screen.getByText('remaining')).toBeInTheDocument();
    });

    it('should display usage statistics', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: mockTierData,
        isLoading: false,
        error: null,
      });

      renderWithProviders(<UsageCard />);

      // 100 of 1050 min used (1000 quota + 50 alacarte)
      expect(screen.getByText('100 of 1050 min used')).toBeInTheDocument();
    });

    it('should display monthly quota reset info', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: mockTierData,
        isLoading: false,
        error: null,
      });

      renderWithProviders(<UsageCard />);

      expect(screen.getByText(/Monthly quota resets in/)).toBeInTheDocument();
    });
  });

  describe('free tier', () => {
    it('should NOT show Manage Plan button for free tier', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: {
          ...mockTierData,
          tier: 'free',
          tierDisplayName: 'Free',
        },
        isLoading: false,
        error: null,
      });

      renderWithProviders(<UsageCard />);

      expect(screen.queryByRole('button', { name: /manage plan/i })).not.toBeInTheDocument();
    });

    it('should show Buy Minutes button for free tier', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: {
          ...mockTierData,
          tier: 'free',
          tierDisplayName: 'Free',
        },
        isLoading: false,
        error: null,
      });

      renderWithProviders(<UsageCard />);

      expect(screen.getByRole('button', { name: /buy minutes/i })).toBeInTheDocument();
    });
  });

  describe('className prop', () => {
    it('should apply custom className', () => {
      vi.mocked(useTierData).mockReturnValue({
        tierData: mockTierData,
        isLoading: false,
        error: null,
      });

      renderWithProviders(<UsageCard className="custom-test-class" />);

      const card = screen.getByTestId('usage-card');
      expect(card).toHaveClass('custom-test-class');
    });
  });
});
