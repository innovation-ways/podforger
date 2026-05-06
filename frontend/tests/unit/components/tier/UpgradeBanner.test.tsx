/**
 * Tests for UpgradeBanner component
 * Coverage target: 80%+
 */
import { describe, it, expect, vi } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '@tests/utils/test-utils';
import { UpgradeBanner } from '@/components/tier/UpgradeBanner';
import { useTierData } from '@/hooks/useTierData';
import { useRouter } from 'next/navigation';

vi.mock('@/hooks/useTierData');
vi.mock('next/navigation');

describe('UpgradeBanner', () => {
  const mockPush = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(useRouter).mockReturnValue({
      push: mockPush,
    } as any);
  });

  it('does not render when tierData is null', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: null,
      isLoading: false,
      error: null,
    });

    const { container } = renderWithProviders(<UpgradeBanner />);
    expect(container.textContent).toBe('');
  });

  it('does not render for Pro tier users', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: {
        tier: 'pro',
        monthly_minutes: { used: 100, quota: 300, percentage_used: 33 },
        podcasts: { current: 5, max: null },
      },
      isLoading: false,
      error: null,
    });

    const { container } = renderWithProviders(<UpgradeBanner />);
    expect(container.textContent).toBe('');
  });

  it('renders when Free user exceeds 80% minutes', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: {
        tier: 'free',
        monthly_minutes: { used: 50, quota: 60, percentage_used: 83 },
        podcasts: { current: 1, max: 3 },
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<UpgradeBanner />);
    expect(screen.getByText(/Approaching Your Free Tier Limits/i)).toBeInTheDocument();
    expect(screen.getByText(/83%/)).toBeInTheDocument();
  });

  it('renders when Free user reaches podcast limit', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: {
        tier: 'free',
        monthly_minutes: { used: 10, quota: 60, percentage_used: 17 },
        podcasts: { current: 3, max: 3 },
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<UpgradeBanner />);
    expect(screen.getByText(/Approaching Your Free Tier Limits/i)).toBeInTheDocument();
    expect(screen.getByText(/3 podcasts/)).toBeInTheDocument();
  });

  it('navigates to pricing page when Upgrade clicked', async () => {
    const user = userEvent.setup();
    vi.mocked(useTierData).mockReturnValue({
      tierData: {
        tier: 'free',
        monthly_minutes: { used: 50, quota: 60, percentage_used: 83 },
        podcasts: { current: 1, max: 3 },
      },
      isLoading: false,
      error: null,
    });

    renderWithProviders(<UpgradeBanner />);
    const upgradeButton = screen.getByRole('button', { name: /upgrade/i });
    
    await user.click(upgradeButton);

    expect(mockPush).toHaveBeenCalledWith('/pricing');
  });

  it('does not render when below 80% and under podcast limit', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: {
        tier: 'free',
        monthly_minutes: { used: 40, quota: 60, percentage_used: 67 },
        podcasts: { current: 2, max: 3 },
      },
      isLoading: false,
      error: null,
    });

    const { container } = renderWithProviders(<UpgradeBanner />);
    expect(container.textContent).toBe('');
  });
});
