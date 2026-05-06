/**
 * F094: UsageSummarySection Unit Tests
 */

import { describe, it, expect } from 'vitest';
import { screen } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { UsageSummarySection } from '@/components/usage/UsageSummarySection';
import type { UsageSummary } from '@/src/types/api/usage.generated';

const mockSummaryWithExpiring: UsageSummary = {
  this_month: {
    episodes_generated: 5,
    minutes_used: 47,
  },
  expiring_soon: {
    minutes: 50,
    package_name: 'Starter Pack',
    days_until_expiry: 15,
    expires_at: '2026-01-03T00:00:00Z',
  },
};

const mockSummaryNoExpiring: UsageSummary = {
  this_month: {
    episodes_generated: 3,
    minutes_used: 120,
  },
};

describe('UsageSummarySection', () => {
  it('should render loading skeleton when loading', () => {
    renderWithProviders(
      <UsageSummarySection
        summary={undefined}
        monthlyQuota={600}
        isLoading={true}
      />
    );

    expect(screen.getByTestId('summary-skeleton')).toBeInTheDocument();
  });

  it('should render nothing when no summary and not loading', () => {
    const { container } = renderWithProviders(
      <UsageSummarySection
        summary={undefined}
        monthlyQuota={600}
        isLoading={false}
      />
    );

    expect(container.firstChild).toBeNull();
  });

  it('should render this month card with correct data', () => {
    renderWithProviders(
      <UsageSummarySection
        summary={mockSummaryWithExpiring}
        monthlyQuota={600}
        isLoading={false}
      />
    );

    expect(screen.getByTestId('this-month-card')).toBeInTheDocument();
    expect(screen.getByText('This Month')).toBeInTheDocument();
    expect(screen.getByText('Generated 5 episodes')).toBeInTheDocument();
    expect(screen.getByText(/Used 47 of 600 minutes/i)).toBeInTheDocument();
  });

  it('should handle singular episode correctly', () => {
    const singleEpisodeSummary: UsageSummary = {
      this_month: {
        episodes_generated: 1,
        minutes_used: 10,
      },
    };

    renderWithProviders(
      <UsageSummarySection
        summary={singleEpisodeSummary}
        monthlyQuota={600}
        isLoading={false}
      />
    );

    expect(screen.getByText('Generated 1 episode')).toBeInTheDocument();
  });

  it('should render expiring soon card when data exists', () => {
    renderWithProviders(
      <UsageSummarySection
        summary={mockSummaryWithExpiring}
        monthlyQuota={600}
        isLoading={false}
      />
    );

    expect(screen.getByTestId('expiring-soon-card')).toBeInTheDocument();
    expect(screen.getByText('Expiring Soon')).toBeInTheDocument();
    expect(
      screen.getByText('50 min from Starter Pack')
    ).toBeInTheDocument();
    expect(screen.getByText('Expires in 15 days')).toBeInTheDocument();
  });

  it('should render placeholder when no expiring minutes', () => {
    renderWithProviders(
      <UsageSummarySection
        summary={mockSummaryNoExpiring}
        monthlyQuota={600}
        isLoading={false}
      />
    );

    expect(screen.getByTestId('no-expiring-card')).toBeInTheDocument();
    expect(
      screen.getByText('No credits expiring soon')
    ).toBeInTheDocument();
  });

  it('should show correct percentage in progress text', () => {
    renderWithProviders(
      <UsageSummarySection
        summary={mockSummaryWithExpiring}
        monthlyQuota={100}
        isLoading={false}
      />
    );

    expect(screen.getByText('47% of monthly quota used')).toBeInTheDocument();
  });

  it('should handle expiring today', () => {
    const expiringToday: UsageSummary = {
      this_month: { episodes_generated: 1, minutes_used: 10 },
      expiring_soon: {
        minutes: 20,
        package_name: 'Test Pack',
        days_until_expiry: 0,
        expires_at: '2025-12-20T00:00:00Z',
      },
    };

    renderWithProviders(
      <UsageSummarySection
        summary={expiringToday}
        monthlyQuota={600}
        isLoading={false}
      />
    );

    expect(screen.getByText('Expires today')).toBeInTheDocument();
  });

  it('should handle expiring tomorrow', () => {
    const expiringTomorrow: UsageSummary = {
      this_month: { episodes_generated: 1, minutes_used: 10 },
      expiring_soon: {
        minutes: 20,
        package_name: 'Test Pack',
        days_until_expiry: 1,
        expires_at: '2025-12-21T00:00:00Z',
      },
    };

    renderWithProviders(
      <UsageSummarySection
        summary={expiringTomorrow}
        monthlyQuota={600}
        isLoading={false}
      />
    );

    expect(screen.getByText('Expires tomorrow')).toBeInTheDocument();
  });
});
