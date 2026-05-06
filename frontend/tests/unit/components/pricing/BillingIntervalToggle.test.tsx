/**
 * 🔴 RED PHASE: BillingIntervalToggle Component Tests
 *
 * Tests for the billing interval toggle component
 * from F082 Annual Subscriptions
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, fireEvent } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { BillingIntervalToggle } from '@/components/pricing/BillingIntervalToggle';

describe('BillingIntervalToggle', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders monthly and annual labels', () => {
    renderWithProviders(<BillingIntervalToggle onIntervalChange={() => {}} />);

    expect(screen.getByText('Monthly')).toBeInTheDocument();
    expect(screen.getByText('Annual')).toBeInTheDocument();
  });

  it('shows savings badge when savingsPercent provided', () => {
    renderWithProviders(
      <BillingIntervalToggle onIntervalChange={() => {}} savingsPercent={17} />
    );

    expect(screen.getByText('Save 17%')).toBeInTheDocument();
  });

  it('hides savings badge when savingsPercent is zero', () => {
    renderWithProviders(
      <BillingIntervalToggle onIntervalChange={() => {}} savingsPercent={0} />
    );

    expect(screen.queryByTestId('billing-savings-badge')).not.toBeInTheDocument();
  });

  it('calls onIntervalChange with year when toggled to annual', () => {
    const onIntervalChange = vi.fn();
    renderWithProviders(
      <BillingIntervalToggle onIntervalChange={onIntervalChange} />
    );

    const toggle = screen.getByRole('switch');
    fireEvent.click(toggle);

    expect(onIntervalChange).toHaveBeenCalledWith('year');
  });

  it('calls onIntervalChange with month when toggled back to monthly', () => {
    const onIntervalChange = vi.fn();
    renderWithProviders(
      <BillingIntervalToggle
        onIntervalChange={onIntervalChange}
        defaultInterval="year"
      />
    );

    const toggle = screen.getByRole('switch');
    fireEvent.click(toggle);

    expect(onIntervalChange).toHaveBeenCalledWith('month');
  });

  it('starts with monthly when defaultInterval is month', () => {
    renderWithProviders(
      <BillingIntervalToggle onIntervalChange={() => {}} defaultInterval="month" />
    );

    const toggle = screen.getByRole('switch');
    expect(toggle).not.toBeChecked();
  });

  it('starts with annual when defaultInterval is year', () => {
    renderWithProviders(
      <BillingIntervalToggle onIntervalChange={() => {}} defaultInterval="year" />
    );

    const toggle = screen.getByRole('switch');
    expect(toggle).toBeChecked();
  });

  it('has proper accessibility aria-label', () => {
    renderWithProviders(<BillingIntervalToggle onIntervalChange={() => {}} />);

    const toggle = screen.getByRole('switch');
    expect(toggle).toHaveAttribute(
      'aria-label',
      'Toggle between monthly and annual billing'
    );
  });

  it('applies custom className', () => {
    renderWithProviders(
      <BillingIntervalToggle
        onIntervalChange={() => {}}
        className="custom-class"
      />
    );

    const container = screen.getByTestId('billing-interval-toggle');
    expect(container).toHaveClass('custom-class');
  });

  it('highlights monthly label when monthly is selected', () => {
    renderWithProviders(
      <BillingIntervalToggle onIntervalChange={() => {}} defaultInterval="month" />
    );

    const monthlyLabel = screen.getByTestId('billing-toggle-monthly-label');
    const annualLabel = screen.getByTestId('billing-toggle-annual-label');

    expect(monthlyLabel).toHaveClass('text-foreground');
    expect(annualLabel).toHaveClass('text-muted-foreground');
  });

  it('highlights annual label when annual is selected', () => {
    renderWithProviders(
      <BillingIntervalToggle onIntervalChange={() => {}} defaultInterval="year" />
    );

    const monthlyLabel = screen.getByTestId('billing-toggle-monthly-label');
    const annualLabel = screen.getByTestId('billing-toggle-annual-label');

    expect(monthlyLabel).toHaveClass('text-muted-foreground');
    expect(annualLabel).toHaveClass('text-foreground');
  });

  it('uses default savingsPercent of 17 when not provided', () => {
    renderWithProviders(<BillingIntervalToggle onIntervalChange={() => {}} />);

    expect(screen.getByText('Save 17%')).toBeInTheDocument();
  });

  it('renders different savings percentages correctly', () => {
    const { rerender } = renderWithProviders(
      <BillingIntervalToggle onIntervalChange={() => {}} savingsPercent={20} />
    );
    expect(screen.getByText('Save 20%')).toBeInTheDocument();

    rerender(
      <BillingIntervalToggle onIntervalChange={() => {}} savingsPercent={25} />
    );
    expect(screen.getByText('Save 25%')).toBeInTheDocument();
  });
});
