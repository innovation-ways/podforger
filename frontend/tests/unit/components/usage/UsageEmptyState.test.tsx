/**
 * F094: UsageEmptyState Unit Tests
 */

import { describe, it, expect, vi } from 'vitest';
import { screen, fireEvent } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { UsageEmptyState } from '@/components/usage/UsageEmptyState';

describe('UsageEmptyState', () => {
  it('should render empty state without filters', () => {
    renderWithProviders(<UsageEmptyState hasFilters={false} />);

    expect(screen.getByTestId('usage-empty-state')).toBeInTheDocument();
    expect(screen.getByText('No usage history yet')).toBeInTheDocument();
    expect(
      screen.getByText(/Your usage history will appear here/i)
    ).toBeInTheDocument();
  });

  it('should render empty state with filters', () => {
    const mockClear = vi.fn();
    renderWithProviders(
      <UsageEmptyState hasFilters={true} onClearFilters={mockClear} />
    );

    expect(screen.getByText('No matching events')).toBeInTheDocument();
    expect(
      screen.getByText(/Try adjusting your filters/i)
    ).toBeInTheDocument();
  });

  it('should show clear filters button when filters are active', () => {
    const mockClear = vi.fn();
    renderWithProviders(
      <UsageEmptyState hasFilters={true} onClearFilters={mockClear} />
    );

    const clearButton = screen.getByTestId('clear-filters-button');
    expect(clearButton).toBeInTheDocument();
  });

  it('should not show clear filters button when no filters', () => {
    renderWithProviders(<UsageEmptyState hasFilters={false} />);

    expect(screen.queryByTestId('clear-filters-button')).not.toBeInTheDocument();
  });

  it('should call onClearFilters when button is clicked', () => {
    const mockClear = vi.fn();
    renderWithProviders(
      <UsageEmptyState hasFilters={true} onClearFilters={mockClear} />
    );

    const clearButton = screen.getByTestId('clear-filters-button');
    fireEvent.click(clearButton);

    expect(mockClear).toHaveBeenCalledTimes(1);
  });

  it('should render BarChart3 icon', () => {
    renderWithProviders(<UsageEmptyState hasFilters={false} />);

    // Check for icon container
    const container = screen.getByTestId('usage-empty-state');
    expect(container.querySelector('svg')).toBeInTheDocument();
  });
});
