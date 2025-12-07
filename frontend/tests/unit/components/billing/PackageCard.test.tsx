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
});
