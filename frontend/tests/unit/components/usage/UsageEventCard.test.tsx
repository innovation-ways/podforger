/**
 * F094: UsageEventCard Unit Tests
 */

import { describe, it, expect } from 'vitest';
import { screen } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { UsageEventCard } from '@/components/usage/UsageEventCard';
import type { UsageHistoryEvent } from '@/src/types/api/usage.generated';

const mockConsumptionEvent: UsageHistoryEvent = {
  id: 1,
  type: 'consumption',
  minutes: -12,
  balance_after: 588,
  description: 'Episode: Tech News Weekly #42',
  created_at: '2025-12-15T10:30:00Z',
  metadata: {
    episode_id: 456,
    episode_title: 'Tech News Weekly #42',
  },
};

const mockPurchaseEvent: UsageHistoryEvent = {
  id: 2,
  type: 'purchase',
  minutes: 100,
  balance_after: 700,
  description: 'Starter Pack (100 min)',
  created_at: '2025-12-10T14:00:00Z',
  metadata: {
    package_name: 'Starter Pack',
  },
};

const mockQuotaEvent: UsageHistoryEvent = {
  id: 3,
  type: 'monthly_quota',
  minutes: 600,
  balance_after: 600,
  description: 'Pro tier monthly allocation',
  created_at: '2025-12-01T00:00:00Z',
  metadata: {
    tier: 'pro',
  },
};

const mockExpiredEvent: UsageHistoryEvent = {
  id: 4,
  type: 'expired',
  minutes: -50,
  balance_after: 550,
  description: 'Unused minutes expired',
  created_at: '2025-12-01T00:00:00Z',
};

const mockGrantEvent: UsageHistoryEvent = {
  id: 5,
  type: 'manual_grant',
  minutes: 25,
  balance_after: 625,
  description: 'Admin credit: Welcome bonus',
  created_at: '2025-11-15T12:00:00Z',
};

describe('UsageEventCard', () => {
  it('should render consumption event correctly', () => {
    renderWithProviders(<UsageEventCard event={mockConsumptionEvent} />);

    expect(screen.getByTestId('usage-event-1')).toBeInTheDocument();
    expect(screen.getByText('Episode: Tech News Weekly #42')).toBeInTheDocument();
    expect(screen.getByText('-12')).toBeInTheDocument();
    expect(screen.getByText('Dec 15')).toBeInTheDocument();
  });

  it('should render purchase event with positive styling', () => {
    renderWithProviders(<UsageEventCard event={mockPurchaseEvent} />);

    expect(screen.getByTestId('usage-event-2')).toBeInTheDocument();
    expect(screen.getByText('Starter Pack (100 min)')).toBeInTheDocument();
    expect(screen.getByText('+100')).toBeInTheDocument();
  });

  it('should render monthly quota event', () => {
    renderWithProviders(<UsageEventCard event={mockQuotaEvent} />);

    expect(screen.getByTestId('usage-event-3')).toBeInTheDocument();
    expect(screen.getByText('Pro tier monthly allocation')).toBeInTheDocument();
    expect(screen.getByText('+600')).toBeInTheDocument();
  });

  it('should render expired event with negative amount', () => {
    renderWithProviders(<UsageEventCard event={mockExpiredEvent} />);

    expect(screen.getByTestId('usage-event-4')).toBeInTheDocument();
    expect(screen.getByText('Unused minutes expired')).toBeInTheDocument();
    expect(screen.getByText('-50')).toBeInTheDocument();
  });

  it('should render manual grant event', () => {
    renderWithProviders(<UsageEventCard event={mockGrantEvent} />);

    expect(screen.getByTestId('usage-event-5')).toBeInTheDocument();
    expect(screen.getByText('Admin credit: Welcome bonus')).toBeInTheDocument();
    expect(screen.getByText('+25')).toBeInTheDocument();
  });

  it('should have data-event-type attribute', () => {
    renderWithProviders(<UsageEventCard event={mockConsumptionEvent} />);

    const card = screen.getByTestId('usage-event-1');
    expect(card).toHaveAttribute('data-event-type', 'consumption');
  });

  it('should display balance after event', () => {
    renderWithProviders(<UsageEventCard event={mockConsumptionEvent} />);

    expect(screen.getByText('588')).toBeInTheDocument();
  });

  it('should apply correct color class for negative events', () => {
    renderWithProviders(<UsageEventCard event={mockConsumptionEvent} />);

    const amount = screen.getByText('-12');
    expect(amount).toHaveClass('text-red-400');
  });

  it('should apply correct color class for positive events', () => {
    renderWithProviders(<UsageEventCard event={mockPurchaseEvent} />);

    const amount = screen.getByText('+100');
    expect(amount).toHaveClass('text-emerald-400');
  });
});
