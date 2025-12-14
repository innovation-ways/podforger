/**
 * BrowseTab Component Tests
 * Tests for the Browse Library tab that displays public podcasts
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import { BrowseTab } from '@/components/library/BrowseTab';
import type { PublicPodcastListResponse } from '@/src/types/api/public-podcasts.generated';

// Mock the API
vi.mock('@/lib/api/public-podcasts', () => ({
  listPublicPodcasts: vi.fn(),
}));

// Mock the subscription hooks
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

const mockPodcastsResponse: PublicPodcastListResponse = {
  podcasts: [
    {
      id: 10,
      title: 'Tech News Daily',
      description: 'Daily technology news and analysis',
      coverImageUrl: '/covers/tech.jpg',
      subscriberCount: 5000,
      episodeCount: 50,
      targetDurationMinutes: 20,
      latestEpisodeAt: '2025-12-06T10:00:00Z',
      ownerDisplayName: 'John Smith',
    },
    {
      id: 20,
      title: 'Science Hour',
      description: 'Weekly science discussions',
      coverImageUrl: null,
      subscriberCount: 2500,
      episodeCount: 25,
      targetDurationMinutes: 45,
      latestEpisodeAt: '2025-12-05T08:00:00Z',
      ownerDisplayName: 'Jane Doe',
    },
    {
      id: 30,
      title: 'Business Insights',
      description: 'Business news and analysis',
      coverImageUrl: '/covers/business.jpg',
      subscriberCount: 3000,
      episodeCount: 100,
      targetDurationMinutes: 30,
      latestEpisodeAt: '2025-12-04T14:00:00Z',
      ownerDisplayName: 'Bob Wilson',
    },
  ],
  total: 3,
  limit: 12,
  offset: 0,
};

const mockEmptyResponse: PublicPodcastListResponse = {
  podcasts: [],
  total: 0,
  limit: 12,
  offset: 0,
};

// ============================================================================
// Test Setup
// ============================================================================

describe('BrowseTab', () => {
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
  // With Podcasts Tests
  // ============================================================================

  describe('With Podcasts', () => {
    beforeEach(async () => {
      const api = await import('@/lib/api/public-podcasts');
      vi.mocked(api.listPublicPodcasts).mockResolvedValue(mockPodcastsResponse);
    });

    it('should render podcast cards', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
      });

      expect(screen.getByText('Science Hour')).toBeInTheDocument();
      expect(screen.getByText('Business Insights')).toBeInTheDocument();
    });

    it('should render header with total count', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByText('Browse All Podcasts')).toBeInTheDocument();
      });

      expect(screen.getByText('3 podcasts available')).toBeInTheDocument();
    });

    it('should render search input', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByPlaceholderText(/search podcasts/i)).toBeInTheDocument();
      });
    });

    it('should render browse podcast cards with correct test ids', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        const cards = screen.getAllByTestId('browse-podcast-card');
        expect(cards).toHaveLength(3);
      });
    });

    it('should show episode counts for each podcast', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByText('50 episodes')).toBeInTheDocument();
      });

      expect(screen.getByText('25 episodes')).toBeInTheDocument();
      expect(screen.getByText('100 episodes')).toBeInTheDocument();
    });

    it('should show target durations for each podcast', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByText('20 min')).toBeInTheDocument();
      });

      expect(screen.getByText('45 min')).toBeInTheDocument();
      expect(screen.getByText('30 min')).toBeInTheDocument();
    });

    it('should show creator names', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByText('John Smith')).toBeInTheDocument();
      });

      expect(screen.getByText('Jane Doe')).toBeInTheDocument();
      expect(screen.getByText('Bob Wilson')).toBeInTheDocument();
    });
  });

  // ============================================================================
  // Empty State Tests
  // ============================================================================

  describe('Empty State', () => {
    beforeEach(async () => {
      const api = await import('@/lib/api/public-podcasts');
      vi.mocked(api.listPublicPodcasts).mockResolvedValue(mockEmptyResponse);
    });

    it('should render empty state message', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByText(/no podcasts found/i)).toBeInTheDocument();
      });
    });

    it('should still render search input in empty state', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByPlaceholderText(/search podcasts/i)).toBeInTheDocument();
      });
    });
  });

  // ============================================================================
  // Loading State Tests
  // ============================================================================

  describe('Loading State', () => {
    beforeEach(async () => {
      const api = await import('@/lib/api/public-podcasts');
      // Make the API call hang to show loading state
      vi.mocked(api.listPublicPodcasts).mockImplementation(() => new Promise(() => {}));
    });

    it('should show loading state initially', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      // Should show skeleton loading
      const skeletons = document.querySelectorAll('[class*="bg-zinc-800"]');
      expect(skeletons.length).toBeGreaterThan(0);
    });

    it('should disable search input during loading', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      const searchInput = screen.getByPlaceholderText(/search podcasts/i);
      expect(searchInput).toBeDisabled();
    });
  });

  // ============================================================================
  // Error State Tests
  // ============================================================================

  describe('Error State', () => {
    beforeEach(async () => {
      const api = await import('@/lib/api/public-podcasts');
      vi.mocked(api.listPublicPodcasts).mockRejectedValue(new Error('API Error'));
    });

    it('should show error state', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByText(/failed to load podcasts/i)).toBeInTheDocument();
      });
    });

    it('should show retry button', async () => {
      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /retry/i })).toBeInTheDocument();
      });
    });
  });

  // ============================================================================
  // Search Tests
  // ============================================================================

  describe('Search', () => {
    beforeEach(async () => {
      const api = await import('@/lib/api/public-podcasts');
      vi.mocked(api.listPublicPodcasts).mockResolvedValue(mockPodcastsResponse);
    });

    it('should allow typing in search input', async () => {
      const user = userEvent.setup();
      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText(/search podcasts/i);
      await user.type(searchInput, 'Tech');

      expect(searchInput).toHaveValue('Tech');
    });
  });

  // ============================================================================
  // Pagination Tests
  // ============================================================================

  describe('Pagination', () => {
    it('should show load more button when there are more podcasts', async () => {
      const api = await import('@/lib/api/public-podcasts');
      vi.mocked(api.listPublicPodcasts).mockResolvedValue({
        ...mockPodcastsResponse,
        total: 20, // More than the 3 returned
      });

      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByRole('button', { name: /load more/i })).toBeInTheDocument();
      });

      expect(screen.getByText(/showing 3 of 20 podcasts/i)).toBeInTheDocument();
    });

    it('should not show load more button when all podcasts are loaded', async () => {
      const api = await import('@/lib/api/public-podcasts');
      vi.mocked(api.listPublicPodcasts).mockResolvedValue(mockPodcastsResponse);

      render(<BrowseTab />, { wrapper: createWrapper() });

      await waitFor(() => {
        expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
      });

      expect(screen.queryByRole('button', { name: /load more/i })).not.toBeInTheDocument();
    });
  });
});
