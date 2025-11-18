/**
 * Tests for FeatureGate component
 *
 * Coverage target: 80%+
 */
import { describe, it, expect, vi } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { FeatureGate } from '@/components/tier/FeatureGate';
import { useTierData } from '@/hooks/useTierData';
import { mockTierData, mockProTierData } from '@tests/utils/msw';

// Mock the useTierData hook
vi.mock('@/hooks/useTierData');

describe('FeatureGate', () => {
  it('renders loading skeleton when tier data is loading', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: null,
      isLoading: true,
      error: null,
    });

    renderWithProviders(
      <FeatureGate feature="has_analytics">
        <div>Analytics Content</div>
      </FeatureGate>
    );

    // Should show skeleton loaders
    const skeletons = document.querySelectorAll('.animate-pulse');
    expect(skeletons.length).toBeGreaterThan(0);
  });

  it('renders children when user has access to feature', async () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: mockProTierData,
      isLoading: false,
      error: null,
    });

    renderWithProviders(
      <FeatureGate feature="has_analytics">
        <div>Analytics Content</div>
      </FeatureGate>
    );

    await waitFor(() => {
      expect(screen.getByText('Analytics Content')).toBeInTheDocument();
    });
  });

  it('renders LockedFeature when user does not have access', async () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: mockTierData, // Free tier without analytics
      isLoading: false,
      error: null,
    });

    renderWithProviders(
      <FeatureGate feature="has_analytics">
        <div>Analytics Content</div>
      </FeatureGate>
    );

    await waitFor(() => {
      expect(screen.getByText('Advanced Analytics')).toBeInTheDocument();
      expect(screen.getByText('Upgrade to Pro to Unlock')).toBeInTheDocument();
    });
  });

  it('renders custom fallback when provided and user lacks access', async () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: mockTierData,
      isLoading: false,
      error: null,
    });

    renderWithProviders(
      <FeatureGate
        feature="has_analytics"
        fallback={<div>Custom Fallback</div>}
      >
        <div>Analytics Content</div>
      </FeatureGate>
    );

    await waitFor(() => {
      expect(screen.getByText('Custom Fallback')).toBeInTheDocument();
      expect(screen.queryByText('Analytics Content')).not.toBeInTheDocument();
    });
  });

  it('renders nothing when showUpgrade is false and user lacks access', async () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: mockTierData,
      isLoading: false,
      error: null,
    });

    const { container } = renderWithProviders(
      <FeatureGate feature="has_analytics" showUpgrade={false}>
        <div>Analytics Content</div>
      </FeatureGate>
    );

    await waitFor(() => {
      expect(container.textContent).toBe('');
    });
  });

  it('handles different feature types correctly', async () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: mockProTierData, // Pro has all features
      isLoading: false,
      error: null,
    });

    const features: Array<
      'can_publish_publicly' | 'has_analytics' | 'has_youtube_integration' | 'has_rss_feeds'
    > = [
      'can_publish_publicly',
      'has_analytics',
      'has_youtube_integration',
      'has_rss_feeds',
    ];

    for (const feature of features) {
      const { unmount } = renderWithProviders(
        <FeatureGate feature={feature}>
          <div data-testid={feature}>Content</div>
        </FeatureGate>
      );

      await waitFor(() => {
        expect(screen.getByTestId(feature)).toBeInTheDocument();
      });

      unmount();
    }
  });

  it('shows LockedFeature for Free tier users on all Pro features', async () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: mockTierData, // Free tier
      isLoading: false,
      error: null,
    });

    const proFeatures: Array<
      'can_publish_publicly' | 'has_analytics' | 'has_youtube_integration' | 'has_rss_feeds'
    > = [
      'can_publish_publicly',
      'has_analytics',
      'has_youtube_integration',
      'has_rss_feeds',
    ];

    const expectedTitles = [
      'Public Publishing',
      'Advanced Analytics',
      'YouTube Integration',
      'RSS Feed Generation',
    ];

    for (let i = 0; i < proFeatures.length; i++) {
      const { unmount } = renderWithProviders(
        <FeatureGate feature={proFeatures[i]}>
          <div>Content</div>
        </FeatureGate>
      );

      await waitFor(() => {
        expect(screen.getByText(expectedTitles[i])).toBeInTheDocument();
      });

      unmount();
    }
  });

  it('handles null tierData gracefully', () => {
    vi.mocked(useTierData).mockReturnValue({
      tierData: null,
      isLoading: false,
      error: null,
    });

    renderWithProviders(
      <FeatureGate feature="has_analytics">
        <div>Analytics Content</div>
      </FeatureGate>
    );

    // Should show skeleton when tierData is null
    const skeletons = document.querySelectorAll('.animate-pulse');
    expect(skeletons.length).toBeGreaterThan(0);
  });
});
