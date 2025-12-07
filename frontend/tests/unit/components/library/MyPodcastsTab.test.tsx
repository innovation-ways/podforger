/**
 * 🔴 RED PHASE: MyPodcastsTab Component Tests
 * F083: Public Library Subscriptions
 *
 * Tests for the My Podcasts tab (stats for Pro, upgrade CTA for Free)
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import { MyPodcastsTab } from '@/components/library/MyPodcastsTab';
import type { MyPublicPodcastsResponse } from '@/src/types/api/subscriptions.generated';

// Mock the hooks
vi.mock('@/lib/hooks/useSubscriptions', () => ({
  useMyPublicPodcasts: vi.fn(),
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

const mockMyPodcasts: MyPublicPodcastsResponse = {
  podcasts: [
    {
      podcastId: 50,
      title: 'My Tech Show',
      coverImageUrl: '/covers/myshow.jpg',
      subscriberCount: 1500,
      totalPlayCount: 50000,
      episodeCount: 25,
      latestEpisodeAt: '2025-12-06T10:00:00Z',
    },
    {
      podcastId: 51,
      title: 'Science Weekly',
      coverImageUrl: null,
      subscriberCount: 250,
      totalPlayCount: 5000,
      episodeCount: 10,
      latestEpisodeAt: '2025-12-05T08:00:00Z',
    },
  ],
  total: 2,
};

const mockEmptyPodcasts: MyPublicPodcastsResponse = {
  podcasts: [],
  total: 0,
};

// ============================================================================
// Test Setup
// ============================================================================

describe('MyPodcastsTab', () => {
  let queryClient: QueryClient;

  const createWrapper = () => {
    return function Wrapper({ children }: { children: React.ReactNode }) {
      return React.createElement(
        QueryClientProvider,
        { client: queryClient },
        children
      );
    };
  };

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false, gcTime: 0 },
      },
    });
    vi.clearAllMocks();
  });

  afterEach(() => {
    queryClient.clear();
  });

  // ============================================================================
  // Pro User Tests (Success Response)
  // ============================================================================

  describe('Pro User with Podcasts', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/useSubscriptions');
      vi.mocked(hooks.useMyPublicPodcasts).mockReturnValue({
        data: mockMyPodcasts,
        isLoading: false,
        isSuccess: true,
        isError: false,
        error: null,
      } as unknown as ReturnType<typeof hooks.useMyPublicPodcasts>);
    });

    it('should render podcast stats cards', async () => {
      render(<MyPodcastsTab />, { wrapper: createWrapper() });
      expect(screen.getByText('My Tech Show')).toBeInTheDocument();
      expect(screen.getByText('Science Weekly')).toBeInTheDocument();
    });

    it('should show subscriber counts', async () => {
      render(<MyPodcastsTab />, { wrapper: createWrapper() });
      // Should show formatted subscriber counts
      expect(screen.getByText(/1,500|1.5K/)).toBeInTheDocument();
    });

    it('should show play counts', async () => {
      render(<MyPodcastsTab />, { wrapper: createWrapper() });
      // Should show formatted play counts
      expect(screen.getByText(/50,000|50K/)).toBeInTheDocument();
    });

    it('should show header text', async () => {
      render(<MyPodcastsTab />, { wrapper: createWrapper() });
      expect(screen.getByText(/Your Public Podcasts/i)).toBeInTheDocument();
    });

    it('should NOT show upgrade CTA', async () => {
      render(<MyPodcastsTab />, { wrapper: createWrapper() });
      expect(screen.queryByText(/Upgrade to Pro/i)).not.toBeInTheDocument();
    });
  });

  // ============================================================================
  // Pro User with No Podcasts Tests
  // ============================================================================

  describe('Pro User with No Podcasts', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/useSubscriptions');
      vi.mocked(hooks.useMyPublicPodcasts).mockReturnValue({
        data: mockEmptyPodcasts,
        isLoading: false,
        isSuccess: true,
        isError: false,
        error: null,
      } as unknown as ReturnType<typeof hooks.useMyPublicPodcasts>);
    });

    it('should show empty state message', async () => {
      render(<MyPodcastsTab />, { wrapper: createWrapper() });
      expect(screen.getByText(/No public podcasts/i)).toBeInTheDocument();
    });

    it('should NOT show upgrade CTA', async () => {
      render(<MyPodcastsTab />, { wrapper: createWrapper() });
      expect(screen.queryByText(/Upgrade to Pro/i)).not.toBeInTheDocument();
    });
  });

  // ============================================================================
  // Free User Tests (403 Error)
  // ============================================================================

  describe('Free User (403 Error)', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/useSubscriptions');
      const error = new Error('Forbidden') as Error & { response?: { status: number } };
      error.response = { status: 403 };
      vi.mocked(hooks.useMyPublicPodcasts).mockReturnValue({
        data: undefined,
        isLoading: false,
        isSuccess: false,
        isError: true,
        error,
      } as unknown as ReturnType<typeof hooks.useMyPublicPodcasts>);
    });

    it('should show upgrade CTA', async () => {
      render(<MyPodcastsTab />, { wrapper: createWrapper() });
      expect(screen.getByText(/Unlock Podcast Analytics/i)).toBeInTheDocument();
    });

    it('should show upgrade button', async () => {
      render(<MyPodcastsTab />, { wrapper: createWrapper() });
      expect(screen.getByRole('link', { name: /Upgrade to Pro/i })).toBeInTheDocument();
    });

    it('should link to pricing page', async () => {
      render(<MyPodcastsTab />, { wrapper: createWrapper() });
      const link = screen.getByRole('link', { name: /Upgrade to Pro/i });
      expect(link).toHaveAttribute('href', '/pricing');
    });

    it('should NOT show podcast cards', async () => {
      render(<MyPodcastsTab />, { wrapper: createWrapper() });
      expect(screen.queryByText('My Tech Show')).not.toBeInTheDocument();
    });
  });

  // ============================================================================
  // Loading State Tests
  // ============================================================================

  describe('Loading State', () => {
    beforeEach(async () => {
      const hooks = await import('@/lib/hooks/useSubscriptions');
      vi.mocked(hooks.useMyPublicPodcasts).mockReturnValue({
        data: undefined,
        isLoading: true,
        isSuccess: false,
        isError: false,
        error: null,
      } as unknown as ReturnType<typeof hooks.useMyPublicPodcasts>);
    });

    it('should show loading skeletons', async () => {
      render(<MyPodcastsTab />, { wrapper: createWrapper() });
      // Should show skeleton loaders
      const skeletons = document.querySelectorAll('[class*="animate"]');
      expect(skeletons.length).toBeGreaterThan(0);
    });
  });
});
