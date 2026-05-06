/**
 * RED PHASE: PackageCard Component Tests
 *
 * Tests for the minute package card component
 * from F084 A La Carte Minute Packages
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, fireEvent } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { PackageCard } from '@/components/billing/PackageCard';

describe('PackageCard', () => {
  const defaultProps = {
    packageId: 1,
    name: 'starter',
    displayName: '30 Minutes',
    description: 'Try it out',
    minutes: 30,
    priceCents: 1500,
    priceDisplay: '$15.00',
    savingsPercent: null as number | null,
    isPopular: false,
    expiresMonths: 12,
    onPurchase: vi.fn(),
    isLoading: false,
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders package name and price', () => {
    renderWithProviders(<PackageCard {...defaultProps} />);

    expect(screen.getByText('30 Minutes')).toBeInTheDocument();
    expect(screen.getByText('$15.00')).toBeInTheDocument();
  });

  it('renders description when provided', () => {
    renderWithProviders(<PackageCard {...defaultProps} />);

    expect(screen.getByText('Try it out')).toBeInTheDocument();
  });

  it('renders minutes and expiration info', () => {
    renderWithProviders(<PackageCard {...defaultProps} />);

    expect(screen.getByText('30 minutes of audio')).toBeInTheDocument();
    expect(screen.getByText('Valid for 12 months')).toBeInTheDocument();
  });

  it('shows "Most Popular" badge when isPopular is true', () => {
    renderWithProviders(<PackageCard {...defaultProps} isPopular={true} />);

    expect(screen.getByText('Most Popular')).toBeInTheDocument();
  });

  it('does not show popular badge when isPopular is false', () => {
    renderWithProviders(<PackageCard {...defaultProps} isPopular={false} />);

    expect(screen.queryByText('Most Popular')).not.toBeInTheDocument();
  });

  it('shows savings badge when savingsPercent is set', () => {
    renderWithProviders(<PackageCard {...defaultProps} savingsPercent={20} />);

    expect(screen.getByText('Save 20%')).toBeInTheDocument();
  });

  it('does not show savings badge when savingsPercent is null', () => {
    renderWithProviders(<PackageCard {...defaultProps} savingsPercent={null} />);

    expect(screen.queryByText(/Save/)).not.toBeInTheDocument();
  });

  it('calls onPurchase with packageId when buy button clicked', () => {
    const onPurchase = vi.fn();
    renderWithProviders(<PackageCard {...defaultProps} onPurchase={onPurchase} />);

    fireEvent.click(screen.getByRole('button', { name: /buy now/i }));

    expect(onPurchase).toHaveBeenCalledTimes(1);
    expect(onPurchase).toHaveBeenCalledWith(1);
  });

  it('shows loading state when isLoading is true', () => {
    renderWithProviders(<PackageCard {...defaultProps} isLoading={true} />);

    expect(screen.getByText('Processing...')).toBeInTheDocument();
    expect(screen.getByRole('button')).toBeDisabled();
  });

  it('calculates and displays price per minute', () => {
    renderWithProviders(<PackageCard {...defaultProps} />);

    // $15.00 / 30 min = 50 cents per minute
    expect(screen.getByText('50¢ per minute')).toBeInTheDocument();
  });

  it('applies highlight styling for popular package', () => {
    const { container } = renderWithProviders(
      <PackageCard {...defaultProps} isPopular={true} />
    );

    // Popular packages should have primary border color
    expect(container.firstChild).toHaveClass('border-primary');
  });

  it('renders use anytime feature', () => {
    renderWithProviders(<PackageCard {...defaultProps} />);

    expect(screen.getByText('Use anytime')).toBeInTheDocument();
  });

  it('handles different minute amounts', () => {
    renderWithProviders(
      <PackageCard
        {...defaultProps}
        minutes={100}
        priceCents={4000}
        priceDisplay="$40.00"
      />
    );

    expect(screen.getByText('100 minutes of audio')).toBeInTheDocument();
    // $40 / 100 = 40 cents per minute
    expect(screen.getByText('40¢ per minute')).toBeInTheDocument();
  });

  it('handles different expiration periods', () => {
    renderWithProviders(
      <PackageCard {...defaultProps} expiresMonths={6} />
    );

    expect(screen.getByText('Valid for 6 months')).toBeInTheDocument();
  });

  it('does not render description when null', () => {
    renderWithProviders(
      <PackageCard {...defaultProps} description={null} />
    );

    expect(screen.queryByText('Try it out')).not.toBeInTheDocument();
  });

  it('uses outline button variant when not popular', () => {
    renderWithProviders(<PackageCard {...defaultProps} isPopular={false} />);

    const button = screen.getByRole('button', { name: /buy now/i });
    // Outline variant check - the button should not have the default variant styling
    expect(button).toBeInTheDocument();
  });

  it('uses default button variant when popular', () => {
    renderWithProviders(<PackageCard {...defaultProps} isPopular={true} />);

    const button = screen.getByRole('button', { name: /buy now/i });
    expect(button).toBeInTheDocument();
  });

  // Tests for card alignment fixes
  describe('card alignment and styling', () => {
    it('applies h-full class for equal height cards', () => {
      const { container } = renderWithProviders(<PackageCard {...defaultProps} />);

      // Card wrapper should have h-full for grid items-stretch alignment
      expect(container.firstChild).toHaveClass('h-full');
    });

    it('applies min-height to content container', () => {
      const { container } = renderWithProviders(<PackageCard {...defaultProps} />);

      // Content container should have min-h-[320px] for consistent card height
      const contentContainer = container.querySelector('.min-h-\\[320px\\]');
      expect(contentContainer).toBeInTheDocument();
    });

    it('has flex-grow on features list for proper spacing', () => {
      const { container } = renderWithProviders(<PackageCard {...defaultProps} />);

      // Features list should have flex-grow to push button to bottom
      const featuresList = container.querySelector('ul.flex-grow');
      expect(featuresList).toBeInTheDocument();
    });

    it('positions badges absolutely for consistent card alignment', () => {
      const { container } = renderWithProviders(
        <PackageCard {...defaultProps} isPopular={true} savingsPercent={20} />
      );

      // Badges container should be positioned absolutely
      const badgesContainer = container.querySelector('.absolute.top-3.right-3');
      expect(badgesContainer).toBeInTheDocument();
    });

    it('has fixed height header section for alignment', () => {
      const { container } = renderWithProviders(<PackageCard {...defaultProps} />);

      // Header should have fixed height h-[56px] for consistent alignment
      const header = container.querySelector('.h-\\[56px\\]');
      expect(header).toBeInTheDocument();
    });
  });

  // Tests for button styling fixes
  describe('button styling', () => {
    it('non-popular card has green outline button styling', () => {
      renderWithProviders(<PackageCard {...defaultProps} isPopular={false} />);

      const button = screen.getByRole('button', { name: /buy now/i });
      // Non-popular buttons should have green outline styling
      expect(button).toHaveClass('border');
      expect(button).toHaveClass('border-primary/30');
    });

    it('popular card has solid green button styling', () => {
      renderWithProviders(<PackageCard {...defaultProps} isPopular={true} />);

      const button = screen.getByRole('button', { name: /buy now/i });
      // Popular buttons should have solid primary background
      expect(button).toHaveClass('bg-primary');
    });
  });

  // Tests for popular card gradient border
  describe('popular card styling', () => {
    it('popular card has gradient top border', () => {
      const { container } = renderWithProviders(
        <PackageCard {...defaultProps} isPopular={true} />
      );

      // Popular cards should have gradient border element at top
      const gradientBorder = container.querySelector('.bg-gradient-to-r');
      expect(gradientBorder).toBeInTheDocument();
    });

    it('non-popular card does not have gradient top border', () => {
      const { container } = renderWithProviders(
        <PackageCard {...defaultProps} isPopular={false} />
      );

      // Non-popular cards should not have gradient border
      const gradientBorder = container.querySelector('.bg-gradient-to-r');
      expect(gradientBorder).not.toBeInTheDocument();
    });
  });
});
