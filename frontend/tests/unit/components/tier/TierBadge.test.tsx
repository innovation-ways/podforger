/**
 * Tests for TierBadge component
 *
 * Coverage target: 80%+
 */
import { describe, it, expect, vi } from 'vitest';
import { screen } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { TierBadge } from '@/components/tier/TierBadge';
import { useTierData } from '@/hooks/useTierData';

// Mock the useTierData hook
vi.mock('@/hooks/useTierData');

describe('TierBadge', () => {
  it('shows loading state when tier data is loading', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: null,
      isLoading: true,
      error: null,
    });

    renderWithProviders(<TierBadge />);

    const loadingBadge = screen.getByText('...');
    expect(loadingBadge).toBeInTheDocument();
    expect(loadingBadge.parentElement).toHaveClass('animate-pulse');
  });

  it('renders Free tier badge with correct styling', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: {
        tier: 'free',
        tier_display_name: 'Free',
        current_tier: {
          tier_name: 'free',
        },
        features: {},
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<TierBadge />);

    expect(screen.getByText('Free')).toBeInTheDocument();
    // Free tier has no icon
    const crown = document.querySelector('[class*="lucide-crown"]');
    expect(crown).not.toBeInTheDocument();
  });

  it('renders Pro tier badge with crown icon', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: {
        tier: 'pro',
        tier_display_name: 'Pro',
        current_tier: {
          tier_name: 'pro',
        },
        features: {},
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<TierBadge />);

    expect(screen.getByText('Pro')).toBeInTheDocument();
    // Pro tier has crown icon
    const crown = document.querySelector('[class*="lucide-crown"]');
    expect(crown).toBeInTheDocument();
  });

  it('renders Creator tier badge with zap icon', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: {
        tier: 'creator',
        tier_display_name: 'Creator',
        current_tier: {
          tier_name: 'creator',
        },
        features: {},
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<TierBadge />);

    expect(screen.getByText('Creator')).toBeInTheDocument();
    // Creator tier has zap icon
    const zap = document.querySelector('[class*="lucide-zap"]');
    expect(zap).toBeInTheDocument();
  });

  it('renders compact variant with shorter label', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: {
        tier: 'pro',
        tier_display_name: 'Pro',
        current_tier: {
          tier_name: 'pro',
        },
        features: {},
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<TierBadge variant="compact" />);

    expect(screen.getByText('Pro')).toBeInTheDocument();
  });

  it('renders default variant with full display name', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: {
        tier: 'pro',
        tier_display_name: 'Pro Plan',
        current_tier: {
          tier_name: 'pro',
        },
        features: {},
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<TierBadge variant="default" />);

    expect(screen.getByText('Pro Plan')).toBeInTheDocument();
  });

  it('falls back to Free tier for unknown tier', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: {
        tier: 'unknown',
        tier_display_name: 'Unknown',
        current_tier: {
          tier_name: 'unknown',
        },
        features: {},
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<TierBadge />);

    // Should still render the display name but use Free tier config
    expect(screen.getByText('Unknown')).toBeInTheDocument();
    // No icon for unknown tier (fallback to Free config)
    const crown = document.querySelector('[class*="lucide-crown"]');
    expect(crown).not.toBeInTheDocument();
  });

  it('handles null tierData gracefully', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: null,
      isLoading: false,
      error: null,
    });

    renderWithProviders(<TierBadge />);

    const loadingBadge = screen.getByText('...');
    expect(loadingBadge).toBeInTheDocument();
  });
});
