/**
 * Unit tests for CurrentPlanBadge component (F089)
 *
 * RED Phase: Tests written first before implementation
 */
import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import { CurrentPlanBadge } from '@/components/upgrade/CurrentPlanBadge';

describe('CurrentPlanBadge', () => {
  it('displays tier display name', () => {
    render(
      <CurrentPlanBadge tierName="free" tierDisplayName="Free Tier" />
    );

    expect(screen.getByText('Free Tier')).toBeInTheDocument();
  });

  it('displays "Current Plan" label', () => {
    render(
      <CurrentPlanBadge tierName="free" tierDisplayName="Free Tier" />
    );

    expect(screen.getByText('Current Plan')).toBeInTheDocument();
  });

  it('displays Active badge', () => {
    render(
      <CurrentPlanBadge tierName="pro" tierDisplayName="Pro Tier" />
    );

    expect(screen.getByText('Active')).toBeInTheDocument();
  });

  it('applies custom className', () => {
    const { container } = render(
      <CurrentPlanBadge
        tierName="pro"
        tierDisplayName="Pro Tier"
        className="custom-test-class"
      />
    );

    expect(container.firstChild).toHaveClass('custom-test-class');
  });

  it('has correct data-testid attribute', () => {
    render(
      <CurrentPlanBadge tierName="free" tierDisplayName="Free Tier" />
    );

    expect(screen.getByTestId('current-plan-badge')).toBeInTheDocument();
  });

  it('renders correctly for pro tier', () => {
    render(
      <CurrentPlanBadge tierName="pro" tierDisplayName="Pro Tier" />
    );

    expect(screen.getByText('Pro Tier')).toBeInTheDocument();
    expect(screen.getByText('Current Plan')).toBeInTheDocument();
    expect(screen.getByText('Active')).toBeInTheDocument();
  });

  it('renders correctly for creator tier', () => {
    render(
      <CurrentPlanBadge tierName="creator" tierDisplayName="Creator Tier" />
    );

    expect(screen.getByText('Creator Tier')).toBeInTheDocument();
    expect(screen.getByText('Current Plan')).toBeInTheDocument();
  });
});
