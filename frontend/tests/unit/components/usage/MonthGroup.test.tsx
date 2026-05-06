/**
 * F094: MonthGroup Unit Tests
 */

import { describe, it, expect, vi } from 'vitest';
import { screen, fireEvent } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { MonthGroup } from '@/components/usage/MonthGroup';
import type { UsageHistoryEvent } from '@/src/types/api/usage.generated';

const mockEvents: UsageHistoryEvent[] = [
  {
    id: 1,
    type: 'consumption',
    minutes: -12,
    balance_after: 588,
    description: 'Episode: Tech News #1',
    created_at: '2025-12-15T10:30:00Z',
  },
  {
    id: 2,
    type: 'purchase',
    minutes: 100,
    balance_after: 600,
    description: 'Starter Pack',
    created_at: '2025-12-10T14:00:00Z',
  },
];

describe('MonthGroup', () => {
  const defaultProps = {
    month: 'December 2025',
    events: mockEvents,
    netChange: 88,
    isExpanded: true,
    onToggle: vi.fn(),
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('should render month name', () => {
    renderWithProviders(<MonthGroup {...defaultProps} />);

    expect(screen.getByText('December 2025')).toBeInTheDocument();
  });

  it('should render net change badge with positive styling', () => {
    renderWithProviders(<MonthGroup {...defaultProps} />);

    expect(screen.getByText('+88 min')).toBeInTheDocument();
  });

  it('should render net change badge with negative styling', () => {
    renderWithProviders(<MonthGroup {...defaultProps} netChange={-47} />);

    expect(screen.getByText('-47 min')).toBeInTheDocument();
  });

  it('should render event count', () => {
    renderWithProviders(<MonthGroup {...defaultProps} />);

    expect(screen.getByText('(2 events)')).toBeInTheDocument();
  });

  it('should render singular event count for single event', () => {
    renderWithProviders(
      <MonthGroup {...defaultProps} events={[mockEvents[0]]} />
    );

    expect(screen.getByText('(1 event)')).toBeInTheDocument();
  });

  it('should show events when expanded', () => {
    renderWithProviders(<MonthGroup {...defaultProps} isExpanded={true} />);

    expect(screen.getByText('Episode: Tech News #1')).toBeInTheDocument();
    expect(screen.getByText('Starter Pack')).toBeInTheDocument();
  });

  it('should hide events when collapsed', () => {
    renderWithProviders(<MonthGroup {...defaultProps} isExpanded={false} />);

    expect(screen.queryByText('Episode: Tech News #1')).not.toBeInTheDocument();
    expect(screen.queryByText('Starter Pack')).not.toBeInTheDocument();
  });

  it('should call onToggle when header is clicked', () => {
    const onToggle = vi.fn();
    renderWithProviders(<MonthGroup {...defaultProps} onToggle={onToggle} />);

    const header = screen.getByRole('button');
    fireEvent.click(header);

    expect(onToggle).toHaveBeenCalledTimes(1);
  });

  it('should have correct aria-expanded attribute', () => {
    renderWithProviders(<MonthGroup {...defaultProps} isExpanded={true} />);

    const header = screen.getByRole('button');
    expect(header).toHaveAttribute('aria-expanded', 'true');
  });

  it('should have correct test id based on month', () => {
    renderWithProviders(<MonthGroup {...defaultProps} />);

    expect(
      screen.getByTestId('month-group-December-2025')
    ).toBeInTheDocument();
  });
});
