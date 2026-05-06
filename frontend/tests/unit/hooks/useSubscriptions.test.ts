/**
 * 🔴 RED PHASE: useSubscriptions Hook Tests
 * F083: Public Library Subscriptions
 *
 * Tests for subscription management hooks
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import {
  useSubscriptions,
  useSubscriptionFeed,
  useUnreadCount,
  useSubscribe,
  useUnsubscribe,
  useMarkViewed,
  useRecordPlay,
  useMyPublicPodcasts,
  usePodcastStats,
} from '@/lib/hooks/useSubscriptions';
import type {
  SubscriptionListResponse,
  SubscriptionFeedResponse,
  UnreadCountResponse,
  SubscriptionResponse,
  PlayRecordedResponse,
  MyPublicPodcastsResponse,
  PodcastStatsResponse,
} from '@/src/types/api/subscriptions.generated';

// Mock the API client
vi.mock('@/lib/api/subscriptions', () => ({
  subscriptionsApi: {
    list: vi.fn(),
    getFeed: vi.fn(),
    getUnreadCount: vi.fn(),
    subscribe: vi.fn(),
    unsubscribe: vi.fn(),
    markViewed: vi.fn(),
    recordPlay: vi.fn(),
    getMyPublicPodcasts: vi.fn(),
    getPodcastStats: vi.fn(),
  },
}));

// Mock sonner toast
vi.mock('sonner', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}));

// ============================================================================
// Mock Data
// ============================================================================

const mockSubscriptionList: SubscriptionListResponse = {
  subscriptions: [
    {
      subscriptionId: 1,
      podcastId: 10,
      title: 'Tech News Daily',
      description: 'Daily tech updates',
      coverImageUrl: '/covers/tech.jpg',
      contentAreas: ['technology', 'science'],
      subscribedAt: '2025-12-01T10:00:00Z',
      latestEpisodeAt: '2025-12-06T08:00:00Z',
      newEpisodeCount: 3,
    },
    {
      subscriptionId: 2,
      podcastId: 20,
      title: 'Science Hour',
      description: 'Weekly science discussions',
      coverImageUrl: null,
      contentAreas: ['science'],
      subscribedAt: '2025-12-02T14:00:00Z',
      latestEpisodeAt: '2025-12-05T12:00:00Z',
      newEpisodeCount: 1,
    },
  ],
  total: 2,
  limit: 20,
  offset: 0,
};

const mockFeedResponse: SubscriptionFeedResponse = {
  episodes: [
    {
      episodeId: 100,
      title: 'AI Breakthrough in 2025',
      description: 'Latest AI developments',
      audioFilePath: '/audio/ep100.mp3',
      duration: 1800,
      publishedAt: '2025-12-06T08:00:00Z',
      isNew: true,
      podcast: {
        podcastId: 10,
        title: 'Tech News Daily',
        coverImageUrl: '/covers/tech.jpg',
      },
    },
    {
      episodeId: 101,
      title: 'Climate Change Update',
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

const mockUnreadCount: UnreadCountResponse = {
  count: 4,
};

const mockSubscribeResponse: SubscriptionResponse = {
  subscriptionId: 3,
  podcastId: 30,
  subscribedAt: '2025-12-07T10:00:00Z',
  message: 'Successfully subscribed to podcast',
};

const mockPlayResponse: PlayRecordedResponse = {
  message: 'Play recorded',
  playCount: 1,
};

const mockMyPublicPodcasts: MyPublicPodcastsResponse = {
  podcasts: [
    {
      podcastId: 50,
      title: 'My Tech Show',
      coverImageUrl: '/covers/myshow.jpg',
      subscriberCount: 150,
      totalPlayCount: 5000,
      episodeCount: 25,
      latestEpisodeAt: '2025-12-06T10:00:00Z',
    },
  ],
  total: 1,
};

const mockPodcastStats: PodcastStatsResponse = {
  podcastId: 50,
  title: 'My Tech Show',
  subscriberCount: 150,
  totalPlayCount: 5000,
  episodes: [
    {
      episodeId: 200,
      title: 'Episode 25',
      playCount: 500,
      publishedAt: '2025-12-06T10:00:00Z',
    },
  ],
};

// ============================================================================
// Test Setup
// ============================================================================

describe('useSubscriptions hooks', () => {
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
        queries: {
          retry: false,
          gcTime: 0,
        },
        mutations: {
          retry: false,
        },
      },
    });
    vi.clearAllMocks();
  });

  afterEach(() => {
    queryClient.clear();
  });

  // ============================================================================
  // useSubscriptions Tests
  // ============================================================================

  describe('useSubscriptions', () => {
    it('should fetch subscriptions list', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.list).mockResolvedValue(mockSubscriptionList);

      const { result } = renderHook(() => useSubscriptions(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.data?.subscriptions).toHaveLength(2);
      expect(result.current.data?.subscriptions[0].title).toBe('Tech News Daily');
    });

    it('should handle empty subscriptions', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.list).mockResolvedValue({
        subscriptions: [],
        total: 0,
        limit: 20,
        offset: 0,
      });

      const { result } = renderHook(() => useSubscriptions(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.data?.subscriptions).toHaveLength(0);
    });

    it('should pass pagination parameters', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.list).mockResolvedValue(mockSubscriptionList);

      renderHook(() => useSubscriptions(10, 5), {
        wrapper: createWrapper(),
      });

      await waitFor(() =>
        expect(subscriptionsApi.list).toHaveBeenCalledWith({ limit: 10, offset: 5 })
      );
    });

    it('should return loading state while fetching', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.list).mockImplementation(
        () => new Promise(() => {}) // Never resolves
      );

      const { result } = renderHook(() => useSubscriptions(), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(true);
    });
  });

  // ============================================================================
  // useSubscriptionFeed Tests
  // ============================================================================

  describe('useSubscriptionFeed', () => {
    it('should fetch subscription feed', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.getFeed).mockResolvedValue(mockFeedResponse);

      const { result } = renderHook(() => useSubscriptionFeed(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.data?.pages[0].episodes).toHaveLength(2);
    });

    it('should identify new episodes correctly', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.getFeed).mockResolvedValue(mockFeedResponse);

      const { result } = renderHook(() => useSubscriptionFeed(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      const episodes = result.current.data?.pages[0].episodes;
      expect(episodes?.[0].isNew).toBe(true);
      expect(episodes?.[1].isNew).toBe(false);
    });

    it('should filter by podcast ID', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.getFeed).mockResolvedValue(mockFeedResponse);

      renderHook(() => useSubscriptionFeed(10), {
        wrapper: createWrapper(),
      });

      await waitFor(() =>
        expect(subscriptionsApi.getFeed).toHaveBeenCalledWith(
          expect.objectContaining({ podcastId: 10 })
        )
      );
    });

    it('should support infinite scroll with hasMore', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.getFeed).mockResolvedValue({
        ...mockFeedResponse,
        hasMore: true,
      });

      const { result } = renderHook(() => useSubscriptionFeed(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.hasNextPage).toBe(true);
    });
  });

  // ============================================================================
  // useUnreadCount Tests
  // ============================================================================

  describe('useUnreadCount', () => {
    it('should fetch unread count', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.getUnreadCount).mockResolvedValue(mockUnreadCount);

      const { result } = renderHook(() => useUnreadCount(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.data?.count).toBe(4);
    });

    it('should return 0 when no unread episodes', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.getUnreadCount).mockResolvedValue({ count: 0 });

      const { result } = renderHook(() => useUnreadCount(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.data?.count).toBe(0);
    });
  });

  // ============================================================================
  // useSubscribe Tests
  // ============================================================================

  describe('useSubscribe', () => {
    it('should call subscribe API on mutate', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.subscribe).mockResolvedValue(mockSubscribeResponse);

      const { result } = renderHook(() => useSubscribe(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate(30);
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(subscriptionsApi.subscribe).toHaveBeenCalledWith(30);
    });

    it('should show success toast on subscribe', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      const { toast } = await import('sonner');
      vi.mocked(subscriptionsApi.subscribe).mockResolvedValue(mockSubscribeResponse);

      const { result } = renderHook(() => useSubscribe(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate(30);
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(toast.success).toHaveBeenCalledWith('Successfully subscribed to podcast');
    });

    it('should invalidate queries on success', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.subscribe).mockResolvedValue(mockSubscribeResponse);
      const invalidateSpy = vi.spyOn(queryClient, 'invalidateQueries');

      const { result } = renderHook(() => useSubscribe(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate(30);
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ['subscriptions'] });
    });

    it('should show error toast on failure', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      const { toast } = await import('sonner');
      const error = new Error('Already subscribed') as Error & { response?: { data?: { detail?: string } } };
      error.response = { data: { detail: 'Already subscribed to this podcast' } };
      vi.mocked(subscriptionsApi.subscribe).mockRejectedValue(error);

      const { result } = renderHook(() => useSubscribe(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate(30);
      });

      await waitFor(() => expect(result.current.isError).toBe(true));
      expect(toast.error).toHaveBeenCalled();
    });
  });

  // ============================================================================
  // useUnsubscribe Tests
  // ============================================================================

  describe('useUnsubscribe', () => {
    it('should call unsubscribe API on mutate', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.unsubscribe).mockResolvedValue({ message: 'Unsubscribed' });

      const { result } = renderHook(() => useUnsubscribe(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate(10);
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(subscriptionsApi.unsubscribe).toHaveBeenCalledWith(10);
    });

    it('should show success toast on unsubscribe', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      const { toast } = await import('sonner');
      vi.mocked(subscriptionsApi.unsubscribe).mockResolvedValue({ message: 'Unsubscribed' });

      const { result } = renderHook(() => useUnsubscribe(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate(10);
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(toast.success).toHaveBeenCalledWith('Unsubscribed successfully');
    });

    it('should invalidate queries on success', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.unsubscribe).mockResolvedValue({ message: 'Unsubscribed' });
      const invalidateSpy = vi.spyOn(queryClient, 'invalidateQueries');

      const { result } = renderHook(() => useUnsubscribe(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate(10);
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ['subscriptions'] });
      expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ['subscription-feed'] });
      expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ['unread-count'] });
    });
  });

  // ============================================================================
  // useMarkViewed Tests
  // ============================================================================

  describe('useMarkViewed', () => {
    it('should mark episode as viewed', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.markViewed).mockResolvedValue({ message: 'Viewed' });

      const { result } = renderHook(() => useMarkViewed(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate(100);
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(subscriptionsApi.markViewed).toHaveBeenCalledWith(100);
    });

    it('should invalidate feed and unread count on success', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.markViewed).mockResolvedValue({ message: 'Viewed' });
      const invalidateSpy = vi.spyOn(queryClient, 'invalidateQueries');

      const { result } = renderHook(() => useMarkViewed(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate(100);
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ['subscription-feed'] });
      expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ['unread-count'] });
    });
  });

  // ============================================================================
  // useRecordPlay Tests
  // ============================================================================

  describe('useRecordPlay', () => {
    it('should record play successfully', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.recordPlay).mockResolvedValue(mockPlayResponse);

      const { result } = renderHook(() => useRecordPlay(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate(100);
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(subscriptionsApi.recordPlay).toHaveBeenCalledWith(100);
    });

    it('should return play count on success', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.recordPlay).mockResolvedValue(mockPlayResponse);

      const { result } = renderHook(() => useRecordPlay(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate(100);
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.data?.playCount).toBe(1);
    });
  });

  // ============================================================================
  // useMyPublicPodcasts Tests
  // ============================================================================

  describe('useMyPublicPodcasts', () => {
    it('should fetch Pro user public podcasts', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.getMyPublicPodcasts).mockResolvedValue(mockMyPublicPodcasts);

      const { result } = renderHook(() => useMyPublicPodcasts(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.data?.podcasts).toHaveLength(1);
      expect(result.current.data?.podcasts[0].subscriberCount).toBe(150);
    });

    it('should handle 403 error for Free users', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      const error = new Error('Forbidden') as Error & { response?: { status: number } };
      error.response = { status: 403 };
      vi.mocked(subscriptionsApi.getMyPublicPodcasts).mockRejectedValue(error);

      const { result } = renderHook(() => useMyPublicPodcasts(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isError).toBe(true));
      expect(result.current.error).toBeDefined();
    });
  });

  // ============================================================================
  // usePodcastStats Tests
  // ============================================================================

  describe('usePodcastStats', () => {
    it('should fetch podcast stats for owner', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.getPodcastStats).mockResolvedValue(mockPodcastStats);

      const { result } = renderHook(() => usePodcastStats(50), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.data?.subscriberCount).toBe(150);
      expect(result.current.data?.totalPlayCount).toBe(5000);
    });

    it('should be disabled when podcast ID is not provided', async () => {
      const { subscriptionsApi } = await import('@/lib/api/subscriptions');
      vi.mocked(subscriptionsApi.getPodcastStats).mockResolvedValue(mockPodcastStats);

      const { result } = renderHook(() => usePodcastStats(0), {
        wrapper: createWrapper(),
      });

      // Should not fetch when disabled
      expect(result.current.isFetching).toBe(false);
      expect(subscriptionsApi.getPodcastStats).not.toHaveBeenCalled();
    });
  });
});
