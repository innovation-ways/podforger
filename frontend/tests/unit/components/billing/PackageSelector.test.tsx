/**
 * RED PHASE: PackageSelector Component Tests
 *
 * Tests for the minute package selector component
 * from F084 A La Carte Minute Packages
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, fireEvent, waitFor } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { PackageSelector } from '@/components/billing/PackageSelector';
import { billingApi } from '@/lib/api/billing';

// Mock the API
vi.mock('@/lib/api/billing', () => ({
  billingApi: {
    getPackages: vi.fn(),
    createPackageCheckout: vi.fn(),
  },
}));

// Mock window.location
const mockLocation = { href: '', origin: 'http://localhost:3000' };
Object.defineProperty(window, 'location', {
  value: mockLocation,
  writable: true,
});

describe('PackageSelector', () => {
  const mockPackages = {
    packages: [
      {
        package_id: 1,
        name: 'starter',
        display_name: '30 Minutes',
        description: 'Try it out',
        minutes: 30,
        price_cents: 1500,
        price_display: '$15.00',
        currency: 'usd',
        savings_percent: null,
        is_popular: false,
        expires_months: 12,
        sort_order: 1,
      },
      {
        package_id: 2,
        name: 'standard',
        display_name: '100 Minutes',
        description: 'Most popular',
        minutes: 100,
        price_cents: 4000,
        price_display: '$40.00',
        currency: 'usd',
        savings_percent: 20,
        is_popular: true,
        expires_months: 12,
        sort_order: 2,
      },
      {
        package_id: 3,
        name: 'bulk',
        display_name: '250 Minutes',
        description: 'Best value',
        minutes: 250,
        price_cents: 8750,
        price_display: '$87.50',
        currency: 'usd',
        savings_percent: 30,
        is_popular: false,
        expires_months: 12,
        sort_order: 3,
      },
    ],
  };

  beforeEach(() => {
    vi.clearAllMocks();
    mockLocation.href = '';
  });

  it('shows loading skeleton while fetching packages', () => {
    (billingApi.getPackages as ReturnType<typeof vi.fn>).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    );

    renderWithProviders(<PackageSelector />);

    expect(screen.getAllByTestId('skeleton')).toHaveLength(3);
  });

  it('renders all packages from API', async () => {
    (billingApi.getPackages as ReturnType<typeof vi.fn>).mockResolvedValue(
      mockPackages
    );

    renderWithProviders(<PackageSelector />);

    await waitFor(() => {
      expect(screen.getByText('30 Minutes')).toBeInTheDocument();
      expect(screen.getByText('100 Minutes')).toBeInTheDocument();
      expect(screen.getByText('250 Minutes')).toBeInTheDocument();
    });
  });

  it('shows error message when API fails', async () => {
    (billingApi.getPackages as ReturnType<typeof vi.fn>).mockRejectedValue(
      new Error('API Error')
    );

    renderWithProviders(<PackageSelector />);

    await waitFor(() => {
      expect(screen.getByText(/failed to load/i)).toBeInTheDocument();
    });
  });

  it('initiates checkout when buy button clicked', async () => {
    (billingApi.getPackages as ReturnType<typeof vi.fn>).mockResolvedValue(
      mockPackages
    );
    (
      billingApi.createPackageCheckout as ReturnType<typeof vi.fn>
    ).mockResolvedValue({
      checkout_url: 'https://checkout.stripe.com/test',
      session_id: 'cs_test_123',
    });

    renderWithProviders(<PackageSelector />);

    await waitFor(() => {
      expect(screen.getByText('30 Minutes')).toBeInTheDocument();
    });

    // Click buy on first package
    const buyButtons = screen.getAllByRole('button', { name: /buy now/i });
    fireEvent.click(buyButtons[0]);

    await waitFor(() => {
      expect(billingApi.createPackageCheckout).toHaveBeenCalledWith(
        1,
        expect.objectContaining({
          success_url: expect.stringContaining('/billing'),
          cancel_url: expect.stringContaining('/billing'),
        })
      );
    });

    // Should redirect to Stripe
    expect(mockLocation.href).toBe('https://checkout.stripe.com/test');
  });

  it('shows loading state on clicked package during checkout', async () => {
    (billingApi.getPackages as ReturnType<typeof vi.fn>).mockResolvedValue(
      mockPackages
    );
    (
      billingApi.createPackageCheckout as ReturnType<typeof vi.fn>
    ).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    );

    renderWithProviders(<PackageSelector />);

    await waitFor(() => {
      expect(screen.getByText('30 Minutes')).toBeInTheDocument();
    });

    const buyButtons = screen.getAllByRole('button', { name: /buy now/i });
    fireEvent.click(buyButtons[0]);

    await waitFor(() => {
      expect(screen.getByText('Processing...')).toBeInTheDocument();
    });
  });

  it('shows popular package with badge', async () => {
    (billingApi.getPackages as ReturnType<typeof vi.fn>).mockResolvedValue(
      mockPackages
    );

    renderWithProviders(<PackageSelector />);

    await waitFor(() => {
      expect(screen.getByText('Most Popular')).toBeInTheDocument();
    });
  });

  it('shows savings badges on packages with savings', async () => {
    (billingApi.getPackages as ReturnType<typeof vi.fn>).mockResolvedValue(
      mockPackages
    );

    renderWithProviders(<PackageSelector />);

    await waitFor(() => {
      expect(screen.getByText('Save 20%')).toBeInTheDocument();
      expect(screen.getByText('Save 30%')).toBeInTheDocument();
    });
  });

  it('renders empty state when no packages', async () => {
    (billingApi.getPackages as ReturnType<typeof vi.fn>).mockResolvedValue({
      packages: [],
    });

    renderWithProviders(<PackageSelector />);

    await waitFor(() => {
      // Should not show any package cards
      expect(screen.queryByText('Buy Now')).not.toBeInTheDocument();
    });
  });

  it('handles API returning null packages', async () => {
    (billingApi.getPackages as ReturnType<typeof vi.fn>).mockResolvedValue({
      packages: null,
    });

    renderWithProviders(<PackageSelector />);

    await waitFor(() => {
      expect(screen.getByText(/failed to load/i)).toBeInTheDocument();
    });
  });

  it('uses correct success and cancel URLs', async () => {
    (billingApi.getPackages as ReturnType<typeof vi.fn>).mockResolvedValue(
      mockPackages
    );
    (
      billingApi.createPackageCheckout as ReturnType<typeof vi.fn>
    ).mockResolvedValue({
      checkout_url: 'https://checkout.stripe.com/test',
      session_id: 'cs_test_123',
    });

    renderWithProviders(<PackageSelector />);

    await waitFor(() => {
      expect(screen.getByText('30 Minutes')).toBeInTheDocument();
    });

    const buyButtons = screen.getAllByRole('button', { name: /buy now/i });
    fireEvent.click(buyButtons[0]);

    await waitFor(() => {
      expect(billingApi.createPackageCheckout).toHaveBeenCalledWith(1, {
        success_url: 'http://localhost:3000/dashboard/settings/billing?success=true',
        cancel_url: 'http://localhost:3000/dashboard/settings/billing?cancelled=true',
      });
    });
  });
});
