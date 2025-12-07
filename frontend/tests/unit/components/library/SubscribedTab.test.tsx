/**
 * 🔴 RED PHASE: SubscribedTab Component Tests
 * F083: Public Library Subscriptions
 *
 * Tests for the subscribed episodes feed tab
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import { SubscribedTab } from '@/components/library/SubscribedTab';
import type { SubscriptionFeedResponse } from '@/src/types/api/subscriptions.generated';

// Mock the hooks
vi.mock('@/lib/hooks/useSubscriptions', () => ({
  useSubscriptionFeed: vi.fn(),
  useMarkViewed: vi.fn(),
}));

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
  }),
}));

// Mock next/image
vi.mock('next/image', () => ({
  default: (props: { src: string; alt: string; fill?: boolean; className?: string }) => (
    React.createElement('img', {
      src: props.src,
      alt: props.alt,
      className: props.className,
      'data-testid': 'episode-cover-image',
    })
  ),
}));

// Mock next/link
vi.mock('next/link', () => ({
  default: ({ children, href, onClick, ...props }: { children: React.ReactNode; href: string; onClick?: () => void }) => (
    React.createElement('a', { href, onClick, ...props }, children)
  ),
}));

// ============================================================================
// Mock Data
// ============================================================================

const mockFeedWithEpisodes: SubscriptionFeedResponse = {
  episodes: [
    {
      episodeId: 100,
      title: 'AI Breakthrough 2025',
      description: 'Latest AI news',
      audioFilePath: '/audio/ep100.mp3',
      duration: 1800,
      publishedAt: '2025-12-06T08:00:00Z',
      isNew: true,
      podcast: {
        podcastId: 10,
        title: 'Tech News',
        coverImageUrl: '/covers/tech.jpg',
      },
    },
    {
      episodeId: 101,
      title: 'Climate Update',
      description: 'Environmental news',
      audioFilePath: '/audio/ep101.mp3',
      duration: 2400,
      publishedAt: '2025-12-05T12:00:00Z',
      isNew: false,
      podcast: {
        podcastId: 20,
        title: 'Science Hour',
        coverImageUrl: null,
      },
    },
  ],
  total: 2,
  limit: 20,
  offset: 0,
  hasMore: false,
};

const mockEmptyFeed: SubscriptionFeedResponse = {
  episodes: [],
  total: 0,
  limit: 20,
  offset: 0,
  hasMore: false,
};

// ============================================================================
// Test Setup
// ============================================================================

describe('SubscribedTab', () => {
  let queryClient: QueryClient;
  const mockMarkViewedMutate = vi.fn();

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

    // Setup default mocks
    const hooks = await import('@/lib/hooks/useSubscriptions');
    vi.mocked(hooks.useMarkViewed).mockReturnValue({
      mutate: mockMarkViewedMutate,
      isPending: false,
      isError: false,
      error: null,
      isSuccess: false,
    } as unknown as ReturnType<typeof hooks.useMarkViewed>);
  });

  afterEach(() => {
    queryClient.clear();
  });

  // ============================================================================
  // Rendering Tests
  // ============================================================================

  describe('With Episodes', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/useSubscriptions');
      vi.mocked(hooks.useSubscriptionFeed).mockReturnValue({
        data: { pages: [mockFeedWithEpisodes], pageParams: [0] },
        isLoading: false,
        isSuccess: true,
        fetchNextPage: vi.fn(),
        hasNextPage: false,
        isFetchingNextPage: false,
      } as unknown as ReturnType<typeof hooks.useSubscriptionFeed>);
    });

    it('should render episode cards', async () => {
      render(<SubscribedTab />, { wrapper: createWrapper() });
      expect(screen.getByText('AI Breakthrough 2025')).toBeInTheDocument();
      expect(screen.getByText('Climate Update')).toBeInTheDocument();
    });

    it('should show new indicator for new episodes', async () => {
      render(<SubscribedTab />, { wrapper: createWrapper() });
      const redDots = document.querySelectorAll('.rounded-full.bg-red-500');
      expect(redDots.length).toBeGreaterThan(0);
    });

    it('should show podcast titles', async () => {
      render(<SubscribedTab />, { wrapper: createWrapper() });
      expect(screen.getByText('Tech News')).toBeInTheDocument();
      expect(screen.getByText('Science Hour')).toBeInTheDocument();
    });
  });

  // ============================================================================
  // Empty State Tests
  // ============================================================================

  describe('Empty State', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/useSubscriptions');
      vi.mocked(hooks.useSubscriptionFeed).mockReturnValue({
        data: { pages: [mockEmptyFeed], pageParams: [0] },
        isLoading: false,
        isSuccess: true,
        fetchNextPage: vi.fn(),
        hasNextPage: false,
        isFetchingNextPage: false,
      } as unknown as ReturnType<typeof hooks.useSubscriptionFeed>);
    });

    it('should render empty state message', async () => {
      render(<SubscribedTab />, { wrapper: createWrapper() });
      expect(screen.getByText(/no subscriptions yet/i)).toBeInTheDocument();
    });

    it('should show discover link in empty state', async () => {
      render(<SubscribedTab />, { wrapper: createWrapper() });
      expect(screen.getByRole('button', { name: /discover podcasts/i })).toBeInTheDocument();
    });
  });

  // ============================================================================
  // Loading State Tests
  // ============================================================================

  describe('Loading State', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/useSubscriptions');
      vi.mocked(hooks.useSubscriptionFeed).mockReturnValue({
        data: undefined,
        isLoading: true,
        isSuccess: false,
        fetchNextPage: vi.fn(),
        hasNextPage: false,
        isFetchingNextPage: false,
      } as unknown as ReturnType<typeof hooks.useSubscriptionFeed>);
    });

    it('should show loading state', async () => {
      render(<SubscribedTab />, { wrapper: createWrapper() });
      // Should show loading indicator (skeleton or spinner)
      const container = document.querySelector('[class*="animate"]');
      expect(container).toBeTruthy();
    });
  });

  // ============================================================================
  // Interaction Tests
  // ============================================================================

  describe('Interactions', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/useSubscriptions');
      vi.mocked(hooks.useSubscriptionFeed).mockReturnValue({
        data: { pages: [mockFeedWithEpisodes], pageParams: [0] },
        isLoading: false,
        isSuccess: true,
        fetchNextPage: vi.fn(),
        hasNextPage: false,
        isFetchingNextPage: false,
      } as unknown as ReturnType<typeof hooks.useSubscriptionFeed>);
    });

    it('should call markViewed when clicking episode', async () => {
      const user = userEvent.setup();
      render(<SubscribedTab />, { wrapper: createWrapper() });

      const firstEpisode = screen.getByText('AI Breakthrough 2025').closest('a');
      if (firstEpisode) {
        await user.click(firstEpisode);
      }

      expect(mockMarkViewedMutate).toHaveBeenCalledWith(100);
    });
  });

  // ============================================================================
  // Pagination Tests
  // ============================================================================

  describe('Pagination', () => {
    it('should show Load More button when hasNextPage is true', async () => {
      const hooks = await import('@/lib/hooks/useSubscriptions');
      vi.mocked(hooks.useSubscriptionFeed).mockReturnValue({
        data: { pages: [{ ...mockFeedWithEpisodes, hasMore: true }], pageParams: [0] },
        isLoading: false,
        isSuccess: true,
        fetchNextPage: vi.fn(),
        hasNextPage: true,
        isFetchingNextPage: false,
      } as unknown as ReturnType<typeof hooks.useSubscriptionFeed>);

      render(<SubscribedTab />, { wrapper: createWrapper() });
      expect(screen.getByRole('button', { name: /load more/i })).toBeInTheDocument();
    });

    it('should NOT show Load More button when no more pages', async () => {
      const hooks = await import('@/lib/hooks/useSubscriptions');
      vi.mocked(hooks.useSubscriptionFeed).mockReturnValue({
        data: { pages: [mockFeedWithEpisodes], pageParams: [0] },
        isLoading: false,
        isSuccess: true,
        fetchNextPage: vi.fn(),
        hasNextPage: false,
        isFetchingNextPage: false,
      } as unknown as ReturnType<typeof hooks.useSubscriptionFeed>);

      render(<SubscribedTab />, { wrapper: createWrapper() });
      expect(screen.queryByRole('button', { name: /load more/i })).not.toBeInTheDocument();
    });
  });
});
