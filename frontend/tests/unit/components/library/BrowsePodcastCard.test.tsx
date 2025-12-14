/**
 * BrowsePodcastCard Component Tests
 * Tests for the Spotify-inspired podcast card in the Browse Library tab
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import { BrowsePodcastCard } from '@/components/library/BrowsePodcastCard';
import type { PublicPodcastForDiscover } from '@/src/types/api/public-podcasts.generated';

// Mock the hooks
vi.mock('@/lib/hooks/useSubscriptions', () => ({
  useSubscribe: vi.fn(),
  useUnsubscribe: vi.fn(),
  useIsSubscribed: vi.fn(),
}));

// Mock next/link
vi.mock('next/link', () => ({
  default: ({ children, href, ...props }: { children: React.ReactNode; href: string }) => (
    React.createElement('a', { href, ...props }, children)
  ),
}));

// Mock next/image
vi.mock('next/image', () => ({
  default: (props: { src: string; alt: string; fill?: boolean; className?: string; onError?: () => void }) => (
    React.createElement('img', {
      src: props.src,
      alt: props.alt,
      className: props.className,
      'data-testid': 'podcast-cover-image',
      onError: props.onError,
    })
  ),
}));

// ============================================================================
// Mock Data
// ============================================================================

const mockPodcast: PublicPodcastForDiscover = {
  id: 10,
  title: 'Tech News Daily',
  description: 'Daily technology news and analysis covering AI, startups, and innovation',
  coverImageUrl: '/covers/tech.jpg',
  subscriberCount: 5000,
  episodeCount: 50,
  targetDurationMinutes: 20,
  latestEpisodeAt: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toISOString(), // 2 days ago
  ownerDisplayName: 'John Smith',
  languageCode: 'en',
  topicKeywords: ['technology', 'AI', 'startups'],
};

const mockPodcastNoEpisodes: PublicPodcastForDiscover = {
  id: 20,
  title: 'New Podcast',
  description: 'A brand new podcast',
  coverImageUrl: null,
  subscriberCount: 0,
  episodeCount: 0,
  targetDurationMinutes: 15,
  latestEpisodeAt: null,
  ownerDisplayName: 'Jane Doe',
  languageCode: 'en',
  topicKeywords: [],
};

const mockPodcastLongDuration: PublicPodcastForDiscover = {
  id: 30,
  title: 'Long Format Show',
  description: 'In-depth discussions',
  coverImageUrl: '/covers/long.jpg',
  subscriberCount: 1000,
  episodeCount: 10,
  targetDurationMinutes: 90,
  latestEpisodeAt: new Date(Date.now() - 30 * 24 * 60 * 60 * 1000).toISOString(), // 30 days ago
  ownerUsername: 'user@example.com', // Falls back to ownerUsername
  languageCode: 'en',
  topicKeywords: [],
};

// ============================================================================
// Test Setup
// ============================================================================

describe('BrowsePodcastCard', () => {
  let queryClient: QueryClient;
  const mockSubscribeMutate = vi.fn();
  const mockUnsubscribeMutate = vi.fn();

  const createWrapper = () => {
    return function Wrapper({ children }: { children: React.ReactNode }) {
      return React.createElement(
        QueryClientProvider,
        { client: queryClient },
        children
      );
    };
  };

  beforeEach(async () => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false, gcTime: 0 },
        mutations: { retry: false },
      },
    });
    vi.clearAllMocks();

    // Setup default subscription mocks
    const subscriptionHooks = await import('@/lib/hooks/useSubscriptions');
    vi.mocked(subscriptionHooks.useSubscribe).mockReturnValue({
      mutate: mockSubscribeMutate,
      isPending: false,
    } as unknown as ReturnType<typeof subscriptionHooks.useSubscribe>);

    vi.mocked(subscriptionHooks.useUnsubscribe).mockReturnValue({
      mutate: mockUnsubscribeMutate,
      isPending: false,
    } as unknown as ReturnType<typeof subscriptionHooks.useUnsubscribe>);

    vi.mocked(subscriptionHooks.useIsSubscribed).mockReturnValue(false);
  });

  afterEach(() => {
    queryClient.clear();
  });

  // ============================================================================
  // Rendering Tests
  // ============================================================================

  describe('Rendering', () => {
    it('should render the podcast card with data-testid', () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });
      expect(screen.getByTestId('browse-podcast-card')).toBeInTheDocument();
    });

    it('should render podcast title', () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });
      expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
    });

    it('should render podcast description', () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });
      expect(screen.getByText(/Daily technology news/)).toBeInTheDocument();
    });

    it('should render creator name', () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });
      expect(screen.getByText('John Smith')).toBeInTheDocument();
    });

    it('should render episode count', () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });
      expect(screen.getByText('50 episodes')).toBeInTheDocument();
    });

    it('should render singular episode count', () => {
      const singleEpisodePodcast = { ...mockPodcast, episodeCount: 1 };
      render(<BrowsePodcastCard podcast={singleEpisodePodcast} />, { wrapper: createWrapper() });
      expect(screen.getByText('1 episode')).toBeInTheDocument();
    });

    it('should render target duration', () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });
      expect(screen.getByText('20 min')).toBeInTheDocument();
    });

    it('should format long duration correctly (hours)', () => {
      render(<BrowsePodcastCard podcast={mockPodcastLongDuration} />, { wrapper: createWrapper() });
      expect(screen.getByText('1h 30m')).toBeInTheDocument();
    });

    it('should render subscribe button', () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });
      const subscribeButton = screen.getByRole('button', { name: /subscribe/i });
      expect(subscribeButton).toBeInTheDocument();
    });

    it('should render cover image', () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });
      const image = screen.getByTestId('podcast-cover-image');
      expect(image).toBeInTheDocument();
      expect(image).toHaveAttribute('src', '/api/podcasts/10/cover');
    });
  });

  // ============================================================================
  // Relative Time Display Tests
  // ============================================================================

  describe('Relative Time Display', () => {
    it('should show "2 days ago" for recent episode', () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });
      expect(screen.getByText(/Last episode:.*2 days ago/)).toBeInTheDocument();
    });

    it('should show "No episodes yet" when no episodes exist', () => {
      render(<BrowsePodcastCard podcast={mockPodcastNoEpisodes} />, { wrapper: createWrapper() });
      expect(screen.getByText(/Last episode:.*No episodes yet/)).toBeInTheDocument();
    });

    it('should show "1 month ago" for older episode', () => {
      render(<BrowsePodcastCard podcast={mockPodcastLongDuration} />, { wrapper: createWrapper() });
      expect(screen.getByText(/Last episode:.*1 month ago/)).toBeInTheDocument();
    });
  });

  // ============================================================================
  // Creator Name Fallback Tests
  // ============================================================================

  describe('Creator Name Fallback', () => {
    it('should prefer ownerDisplayName over ownerUsername', () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });
      expect(screen.getByText('John Smith')).toBeInTheDocument();
    });

    it('should fallback to ownerUsername when ownerDisplayName is not available', () => {
      render(<BrowsePodcastCard podcast={mockPodcastLongDuration} />, { wrapper: createWrapper() });
      expect(screen.getByText('user@example.com')).toBeInTheDocument();
    });

    it('should show "Unknown Creator" when neither is available', () => {
      const noOwnerPodcast = {
        ...mockPodcast,
        ownerDisplayName: undefined,
        ownerUsername: undefined,
      };
      render(<BrowsePodcastCard podcast={noOwnerPodcast} />, { wrapper: createWrapper() });
      expect(screen.getByText('Unknown Creator')).toBeInTheDocument();
    });
  });

  // ============================================================================
  // Link Tests
  // ============================================================================

  describe('Links', () => {
    it('should link to podcast detail page', () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });
      const links = screen.getAllByRole('link');
      const podcastLink = links.find(link =>
        link.getAttribute('href')?.includes('/dashboard/library/podcasts/10')
      );
      expect(podcastLink).toBeInTheDocument();
    });
  });

  // ============================================================================
  // Hover State Tests
  // ============================================================================

  describe('Hover State', () => {
    it('should show play button on hover', () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });
      const card = screen.getByTestId('browse-podcast-card');

      // Trigger mouse enter
      fireEvent.mouseEnter(card);

      // Play button should be visible (aria-label="View podcast")
      const playButton = screen.getByRole('button', { name: /view podcast/i });
      expect(playButton).toBeInTheDocument();
    });
  });

  // ============================================================================
  // Duration Display Edge Cases
  // ============================================================================

  describe('Duration Display Edge Cases', () => {
    it('should show "--" when duration is null', () => {
      const noDurationPodcast = { ...mockPodcast, targetDurationMinutes: null };
      render(<BrowsePodcastCard podcast={noDurationPodcast} />, { wrapper: createWrapper() });
      expect(screen.getByText('--')).toBeInTheDocument();
    });

    it('should show hours format for 60+ minutes', () => {
      const hourPodcast = { ...mockPodcast, targetDurationMinutes: 60 };
      render(<BrowsePodcastCard podcast={hourPodcast} />, { wrapper: createWrapper() });
      expect(screen.getByText('1h')).toBeInTheDocument();
    });
  });

  // ============================================================================
  // Subscription Tests
  // ============================================================================

  describe('Subscription', () => {
    it('should call subscribe when clicking subscribe button', async () => {
      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });

      const subscribeButton = screen.getByRole('button', { name: /subscribe/i });
      fireEvent.click(subscribeButton);

      expect(mockSubscribeMutate).toHaveBeenCalledWith(10);
    });

    it('should show subscribed state when already subscribed', async () => {
      const subscriptionHooks = await import('@/lib/hooks/useSubscriptions');
      vi.mocked(subscriptionHooks.useIsSubscribed).mockReturnValue(true);

      render(<BrowsePodcastCard podcast={mockPodcast} />, { wrapper: createWrapper() });

      // Should show unsubscribe option
      const unsubscribeButton = screen.queryByRole('button', { name: /unsubscribe/i });
      expect(unsubscribeButton).toBeInTheDocument();
    });
  });
});
