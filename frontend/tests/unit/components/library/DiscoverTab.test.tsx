/**
 * 🔴 RED PHASE: DiscoverTab Component Tests
 * F083: Public Library Subscriptions
 *
 * Tests for the discover public podcasts tab
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import { DiscoverTab } from '@/components/library/DiscoverTab';
import type { PublicPodcastListResponse } from '@/src/types/api/public-podcasts.generated';

// Mock the hooks
vi.mock('@/lib/hooks/useSubscriptions', () => ({
  useSubscribe: vi.fn(),
  useUnsubscribe: vi.fn(),
  useIsSubscribed: vi.fn(),
}));

vi.mock('@/lib/hooks/usePublicPodcasts', () => ({
  usePublicPodcasts: vi.fn(),
}));

// Mock next/link
vi.mock('next/link', () => ({
  default: ({ children, href, ...props }: { children: React.ReactNode; href: string }) => (
    React.createElement('a', { href, ...props }, children)
  ),
}));

// Mock next/image
vi.mock('next/image', () => ({
  default: (props: { src: string; alt: string; fill?: boolean; className?: string }) => (
    React.createElement('img', {
      src: props.src,
      alt: props.alt,
      className: props.className,
      'data-testid': 'podcast-cover-image',
    })
  ),
}));

// ============================================================================
// Mock Data
// ============================================================================

const mockPublicPodcasts: PublicPodcastListResponse = {
  podcasts: [
    {
      id: 10,
      title: 'Tech News Daily',
      description: 'Daily technology news and analysis',
      coverImageUrl: '/covers/tech.jpg',
      subscriberCount: 5000,
      episodeCount: 50,
      latestEpisodeAt: '2025-12-06T10:00:00Z',
    },
    {
      id: 20,
      title: 'Science Hour',
      description: 'Weekly science discussions',
      coverImageUrl: null,
      subscriberCount: 2500,
      episodeCount: 25,
      latestEpisodeAt: '2025-12-05T08:00:00Z',
    },
  ],
  total: 2,
  limit: 20,
  offset: 0,
};

const mockEmptyPodcasts: PublicPodcastListResponse = {
  podcasts: [],
  total: 0,
  limit: 20,
  offset: 0,
};

// ============================================================================
// Test Setup
// ============================================================================

describe('DiscoverTab', () => {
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

  describe('With Podcasts', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/usePublicPodcasts');
      vi.mocked(hooks.usePublicPodcasts).mockReturnValue({
        data: mockPublicPodcasts,
        isLoading: false,
        isSuccess: true,
        isError: false,
        error: null,
      } as unknown as ReturnType<typeof hooks.usePublicPodcasts>);
    });

    it('should render podcast cards', async () => {
      render(<DiscoverTab />, { wrapper: createWrapper() });
      expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
      expect(screen.getByText('Science Hour')).toBeInTheDocument();
    });

    it('should show podcast descriptions', async () => {
      render(<DiscoverTab />, { wrapper: createWrapper() });
      expect(screen.getByText(/Daily technology news/i)).toBeInTheDocument();
    });

    it('should show subscriber counts', async () => {
      render(<DiscoverTab />, { wrapper: createWrapper() });
      // Should show formatted subscriber counts
      expect(screen.getByText(/5,000|5K/)).toBeInTheDocument();
    });

    it('should show episode counts', async () => {
      render(<DiscoverTab />, { wrapper: createWrapper() });
      expect(screen.getByText(/50 episodes/i)).toBeInTheDocument();
    });

    it('should render subscribe buttons', async () => {
      render(<DiscoverTab />, { wrapper: createWrapper() });
      const subscribeButtons = screen.getAllByRole('button', { name: /subscribe/i });
      expect(subscribeButtons.length).toBeGreaterThan(0);
    });
  });

  // ============================================================================
  // Empty State Tests
  // ============================================================================

  describe('Empty State', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/usePublicPodcasts');
      vi.mocked(hooks.usePublicPodcasts).mockReturnValue({
        data: mockEmptyPodcasts,
        isLoading: false,
        isSuccess: true,
        isError: false,
        error: null,
      } as unknown as ReturnType<typeof hooks.usePublicPodcasts>);
    });

    it('should render empty state message', async () => {
      render(<DiscoverTab />, { wrapper: createWrapper() });
      expect(screen.getByText(/no public podcasts/i)).toBeInTheDocument();
    });
  });

  // ============================================================================
  // Loading State Tests
  // ============================================================================

  describe('Loading State', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/usePublicPodcasts');
      vi.mocked(hooks.usePublicPodcasts).mockReturnValue({
        data: undefined,
        isLoading: true,
        isSuccess: false,
        isError: false,
        error: null,
      } as unknown as ReturnType<typeof hooks.usePublicPodcasts>);
    });

    it('should show loading state', async () => {
      render(<DiscoverTab />, { wrapper: createWrapper() });
      // Should show loading indicator (skeleton or spinner)
      const container = document.querySelector('[class*="animate"]');
      expect(container).toBeTruthy();
    });
  });

  // ============================================================================
  // Subscription Interaction Tests
  // ============================================================================

  describe('Subscription Interactions', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/usePublicPodcasts');
      vi.mocked(hooks.usePublicPodcasts).mockReturnValue({
        data: mockPublicPodcasts,
        isLoading: false,
        isSuccess: true,
        isError: false,
        error: null,
      } as unknown as ReturnType<typeof hooks.usePublicPodcasts>);
    });

    it('should call subscribe when clicking subscribe button', async () => {
      const user = userEvent.setup();
      render(<DiscoverTab />, { wrapper: createWrapper() });

      const subscribeButtons = screen.getAllByRole('button', { name: /subscribe/i });
      await user.click(subscribeButtons[0]);

      expect(mockSubscribeMutate).toHaveBeenCalledWith(10);
    });

    it('should show subscribed state for subscribed podcasts', async () => {
      const subscriptionHooks = await import('@/lib/hooks/useSubscriptions');
      vi.mocked(subscriptionHooks.useIsSubscribed).mockImplementation((podcastId: number) => {
        return podcastId === 10;
      });

      render(<DiscoverTab />, { wrapper: createWrapper() });

      // First podcast should show subscribed (bell icon)
      const unsubscribeButtons = screen.queryAllByRole('button', { name: /unsubscribe/i });
      expect(unsubscribeButtons.length).toBeGreaterThan(0);
    });
  });

  // ============================================================================
  // Search/Filter Tests
  // ============================================================================

  describe('Search and Filter', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/usePublicPodcasts');
      vi.mocked(hooks.usePublicPodcasts).mockReturnValue({
        data: mockPublicPodcasts,
        isLoading: false,
        isSuccess: true,
        isError: false,
        error: null,
      } as unknown as ReturnType<typeof hooks.usePublicPodcasts>);
    });

    it('should render search input', async () => {
      render(<DiscoverTab />, { wrapper: createWrapper() });
      expect(screen.getByPlaceholderText(/search/i)).toBeInTheDocument();
    });

    it('should filter podcasts based on search term', async () => {
      const user = userEvent.setup();
      render(<DiscoverTab />, { wrapper: createWrapper() });

      const searchInput = screen.getByPlaceholderText(/search/i);
      await user.type(searchInput, 'Tech');

      // Should still show Tech News Daily
      await waitFor(() => {
        expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
      });
    });
  });
});
