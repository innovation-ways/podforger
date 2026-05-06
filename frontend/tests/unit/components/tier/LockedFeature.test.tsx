/**
 * Tests for LockedFeature component
 *
 * Coverage target: 80%+
 */
import { describe, it, expect, vi } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '@tests/utils/test-utils';
import { LockedFeature } from '@/components/tier/LockedFeature';
import { useUpgradeModal } from '@/lib/stores/upgradeModalStore';

// Mock the upgrade modal store
vi.mock('@/lib/stores/upgradeModalStore');

describe('LockedFeature', () => {
  const mockOpenUpgradeModal = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(useUpgradeModal).mockReturnValue({
      isOpen: false,
      feature: null,
      openUpgradeModal: mockOpenUpgradeModal,
      closeUpgradeModal: vi.fn(),
    });
  });

  it('renders correct content for canPublishPublicly feature', () => {
    renderWithProviders(<LockedFeature feature="canPublishPublicly" />);

    expect(screen.getByText('Public Publishing')).toBeInTheDocument();
    expect(
      screen.getByText(
        'Share your podcasts publicly with a shareable link and player embed.'
      )
    ).toBeInTheDocument();
    expect(
      screen.getByText('Reach a wider audience and grow your listener base.')
    ).toBeInTheDocument();
  });

  it('renders correct content for hasAnalytics feature', () => {
    renderWithProviders(<LockedFeature feature="hasAnalytics" />);

    expect(screen.getByText('Advanced Analytics')).toBeInTheDocument();
    expect(
      screen.getByText(
        'Track listens, engagement, and audience demographics over time.'
      )
    ).toBeInTheDocument();
    expect(
      screen.getByText('Understand what content resonates with your audience.')
    ).toBeInTheDocument();
  });

  it('renders correct content for hasYoutubeIntegration feature', () => {
    renderWithProviders(<LockedFeature feature="hasYoutubeIntegration" />);

    expect(screen.getByText('YouTube Integration')).toBeInTheDocument();
    expect(
      screen.getByText(
        'Automatically upload your episodes to YouTube with custom thumbnails.'
      )
    ).toBeInTheDocument();
    expect(
      screen.getByText("Expand your reach to the world's largest video platform.")
    ).toBeInTheDocument();
  });

  it('renders correct content for hasRssFeeds feature', () => {
    renderWithProviders(<LockedFeature feature="hasRssFeeds" />);

    expect(screen.getByText('RSS Feed Generation')).toBeInTheDocument();
    expect(
      screen.getByText(
        'Generate podcast RSS feeds for distribution to Apple Podcasts, Spotify, and more.'
      )
    ).toBeInTheDocument();
    expect(
      screen.getByText('Get discovered on major podcast platforms.')
    ).toBeInTheDocument();
  });

  it('displays lock icon', () => {
    renderWithProviders(<LockedFeature feature="hasAnalytics" />);

    // Lock icon from lucide-react should be present
    const lockIcon = document.querySelector('[class*="lucide-lock"]');
    expect(lockIcon).toBeInTheDocument();
  });

  it('displays upgrade button', () => {
    renderWithProviders(<LockedFeature feature="hasAnalytics" />);

    const upgradeButton = screen.getByRole('button', {
      name: /upgrade to pro to unlock/i,
    });
    expect(upgradeButton).toBeInTheDocument();
  });

  it('opens upgrade modal when button is clicked', async () => {
    const user = userEvent.setup();
    renderWithProviders(<LockedFeature feature="hasAnalytics" />);

    const upgradeButton = screen.getByRole('button', {
      name: /upgrade to pro to unlock/i,
    });

    await user.click(upgradeButton);

    expect(mockOpenUpgradeModal).toHaveBeenCalledWith('hasAnalytics');
    expect(mockOpenUpgradeModal).toHaveBeenCalledTimes(1);
  });

  it('has dashed border styling', () => {
    const { container } = renderWithProviders(
      <LockedFeature feature="hasAnalytics" />
    );

    const card = container.querySelector('.border-dashed');
    expect(card).toBeInTheDocument();
  });

  it('renders Pro Feature label', () => {
    renderWithProviders(<LockedFeature feature="hasAnalytics" />);

    expect(screen.getByText(/Pro Feature:/)).toBeInTheDocument();
  });

  it('opens modal with correct feature for different features', async () => {
    const user = userEvent.setup();
    const features: Array<
      'canPublishPublicly' | 'hasAnalytics' | 'hasYoutubeIntegration' | 'hasRssFeeds'
    > = [
      'canPublishPublicly',
      'hasAnalytics',
      'hasYoutubeIntegration',
      'hasRssFeeds',
    ];

    for (const feature of features) {
      mockOpenUpgradeModal.mockClear();
      const { unmount } = renderWithProviders(<LockedFeature feature={feature} />);

      const upgradeButton = screen.getByRole('button', {
        name: /upgrade to pro to unlock/i,
      });
      await user.click(upgradeButton);

      expect(mockOpenUpgradeModal).toHaveBeenCalledWith(feature);

      unmount();
    }
  });
});
