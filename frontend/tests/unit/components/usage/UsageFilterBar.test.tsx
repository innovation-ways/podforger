/**
 * F094: UsageFilterBar Unit Tests
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, fireEvent } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { UsageFilterBar } from '@/components/usage/UsageFilterBar';

describe('UsageFilterBar', () => {
  const defaultProps = {
    selectedTypes: [] as any[],
    onTypesChange: vi.fn(),
    datePreset: 'month' as const,
    onDatePresetChange: vi.fn(),
    customDateRange: undefined,
    onCustomDateChange: vi.fn(),
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('should render filter bar', () => {
    renderWithProviders(<UsageFilterBar {...defaultProps} />);

    expect(screen.getByTestId('usage-filter-bar')).toBeInTheDocument();
  });

  it('should render type filter chips', () => {
    renderWithProviders(<UsageFilterBar {...defaultProps} />);

    expect(screen.getByTestId('type-filter-all')).toBeInTheDocument();
    expect(screen.getByTestId('type-filter-credits')).toBeInTheDocument();
    expect(screen.getByTestId('type-filter-usage')).toBeInTheDocument();
    expect(screen.getByTestId('type-filter-expired')).toBeInTheDocument();
  });

  it('should call onTypesChange when type filter is clicked', () => {
    const onTypesChange = vi.fn();
    renderWithProviders(
      <UsageFilterBar {...defaultProps} onTypesChange={onTypesChange} />
    );

    const usageButton = screen.getByTestId('type-filter-usage');
    fireEvent.click(usageButton);

    expect(onTypesChange).toHaveBeenCalledWith(['consumption']);
  });

  it('should call onTypesChange with empty array when All is clicked', () => {
    const onTypesChange = vi.fn();
    renderWithProviders(
      <UsageFilterBar
        {...defaultProps}
        selectedTypes={['consumption']}
        onTypesChange={onTypesChange}
      />
    );

    const allButton = screen.getByTestId('type-filter-all');
    fireEvent.click(allButton);

    expect(onTypesChange).toHaveBeenCalledWith([]);
  });

  it('should render date filter button', () => {
    renderWithProviders(<UsageFilterBar {...defaultProps} />);

    expect(screen.getByTestId('date-filter-button')).toBeInTheDocument();
    expect(screen.getByText('Last month')).toBeInTheDocument();
  });

  it('should show clear button when filters are active', () => {
    renderWithProviders(
      <UsageFilterBar {...defaultProps} datePreset="3months" />
    );

    expect(screen.getByTestId('clear-all-filters')).toBeInTheDocument();
  });

  it('should not show clear button when no filters active', () => {
    renderWithProviders(<UsageFilterBar {...defaultProps} />);

    expect(screen.queryByTestId('clear-all-filters')).not.toBeInTheDocument();
  });

  it('should clear all filters when clear button is clicked', () => {
    const onTypesChange = vi.fn();
    const onDatePresetChange = vi.fn();
    const onCustomDateChange = vi.fn();

    renderWithProviders(
      <UsageFilterBar
        {...defaultProps}
        selectedTypes={['consumption']}
        datePreset="3months"
        onTypesChange={onTypesChange}
        onDatePresetChange={onDatePresetChange}
        onCustomDateChange={onCustomDateChange}
      />
    );

    const clearButton = screen.getByTestId('clear-all-filters');
    fireEvent.click(clearButton);

    expect(onTypesChange).toHaveBeenCalledWith([]);
    expect(onDatePresetChange).toHaveBeenCalledWith('month');
    expect(onCustomDateChange).toHaveBeenCalledWith(undefined);
  });

  it('should highlight active type filter', () => {
    renderWithProviders(<UsageFilterBar {...defaultProps} selectedTypes={[]} />);

    const allButton = screen.getByTestId('type-filter-all');
    expect(allButton).toHaveClass('bg-primary');
  });

  it('should call onTypesChange with credits types when Credits clicked', () => {
    const onTypesChange = vi.fn();
    renderWithProviders(
      <UsageFilterBar {...defaultProps} onTypesChange={onTypesChange} />
    );

    const creditsButton = screen.getByTestId('type-filter-credits');
    fireEvent.click(creditsButton);

    expect(onTypesChange).toHaveBeenCalledWith([
      'purchase',
      'monthly_quota',
      'manual_grant',
    ]);
  });
});
