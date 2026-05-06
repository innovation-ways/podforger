/**
 * Tests for UpgradeModal component
 * Coverage target: 80%+
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '@tests/utils/test-utils';
import { UpgradeModal } from '@/components/tier/UpgradeModal';
import { useUpgradeModalStore } from '@/lib/stores/upgradeModalStore';
import { useRouter } from 'next/navigation';

vi.mock('@/lib/stores/upgradeModalStore');
vi.mock('next/navigation');

describe('UpgradeModal', () => {
  const mockClose = vi.fn();
  const mockPush = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(useRouter).mockReturnValue({
      push: mockPush,
      back: vi.fn(),
      forward: vi.fn(),
      refresh: vi.fn(),
      replace: vi.fn(),
      prefetch: vi.fn(),
    } as any);
  });

  it('renders when isOpen is true', () => {
    vi.mocked(useUpgradeModalStore).mockReturnValue({
      isOpen: true,
      feature: 'has_analytics',
      close: mockClose,
      open: vi.fn(),
    });

    renderWithProviders(<UpgradeModal />);
    expect(screen.getByText('Upgrade to Pro')).toBeInTheDocument();
  });

  it('does not render when isOpen is false', () => {
    vi.mocked(useUpgradeModalStore).mockReturnValue({
      isOpen: false,
      feature: null,
      close: mockClose,
      open: vi.fn(),
    });

    renderWithProviders(<UpgradeModal />);
    expect(screen.queryByText('Upgrade to Pro')).not.toBeInTheDocument();
  });

  it('displays feature-specific benefits for analytics', () => {
    vi.mocked(useUpgradeModalStore).mockReturnValue({
      isOpen: true,
      feature: 'has_analytics',
      close: mockClose,
      open: vi.fn(),
    });

    renderWithProviders(<UpgradeModal />);
    expect(screen.getByText('Track listener demographics')).toBeInTheDocument();
    expect(screen.getByText('Monitor episode performance')).toBeInTheDocument();
  });

  it('navigates to billing page on upgrade click', async () => {
    const user = userEvent.setup();
    vi.mocked(useUpgradeModalStore).mockReturnValue({
      isOpen: true,
      feature: 'has_analytics',
      close: mockClose,
      open: vi.fn(),
    });

    renderWithProviders(<UpgradeModal />);
    const upgradeButton = screen.getByRole('button', { name: /upgrade to pro/i });
    
    await user.click(upgradeButton);

    expect(mockClose).toHaveBeenCalled();
    expect(mockPush).toHaveBeenCalledWith('/settings/billing?upgrade=pro');
  });

  it('closes modal when Maybe Later is clicked', async () => {
    const user = userEvent.setup();
    vi.mocked(useUpgradeModalStore).mockReturnValue({
      isOpen: true,
      feature: 'has_analytics',
      close: mockClose,
      open: vi.fn(),
    });

    renderWithProviders(<UpgradeModal />);
    const laterButton = screen.getByRole('button', { name: /maybe later/i });
    
    await user.click(laterButton);

    expect(mockClose).toHaveBeenCalled();
  });

  it('displays Pro plan details', () => {
    vi.mocked(useUpgradeModalStore).mockReturnValue({
      isOpen: true,
      feature: 'has_analytics',
      close: mockClose,
      open: vi.fn(),
    });

    renderWithProviders(<UpgradeModal />);
    expect(screen.getByText(/240 minutes of audio per month/i)).toBeInTheDocument();
    expect(screen.getByText(/Unlimited podcasts/i)).toBeInTheDocument();
    expect(screen.getByText('$10')).toBeInTheDocument();
  });
});
