/**
 * Unit Tests: useEpisodes Hook
 *
 * Tests for the useEpisodes React Query hook that fetches episode data
 * with filtering and sorting support.
 *
 * Issue Fixed: Episodes were not showing because the page fetched all episodes
 * (status: 'all') and filtered client-side. With pagination (20 per page),
 * completed episodes on later pages were never fetched. Changed to server-side
 * filtering with status=completed.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';

// Mock toast
vi.mock('sonner', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}));

// Mock API client
const mockApiClient = vi.fn();
vi.mock('@/lib/api/client', () => ({
  apiClient: (...args: unknown[]) => mockApiClient(...args),
}));

// Import after mocks
import { useEpisodes } from '@/lib/hooks/useEpisodes';

describe('useEpisodes hook', () => {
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

  const mockEpisodesResponse = {
    total: 9,
    page: 1,
    perPage: 20,
    items: [
      {
        id: 62,
        title: 'AWS AI Frenzy: Are Enterprises Truly Ready?',
        status: 'completed',
        createdAt: '2024-12-13T10:00:00Z',
        durationSeconds: 1193,
      },
      {
        id: 61,
        title: 'Breaking Barriers: Real-Time Translation is Here',
        status: 'completed',
        createdAt: '2024-12-13T09:00:00Z',
        durationSeconds: 1256,
      },
    ],
  };

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: {
          retry: false,
          gcTime: 0,
        },
      },
    });
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.resetAllMocks();
  });

  describe('filtering behavior', () => {
    it('fetches all episodes when status filter is "all"', async () => {
      mockApiClient.mockResolvedValue(mockEpisodesResponse);

      const { result } = renderHook(
        () => useEpisodes(9, { status: 'all', sortBy: 'date_desc' }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      // Should NOT include status parameter when status is 'all'
      expect(mockApiClient).toHaveBeenCalledWith(
        '/episodes/podcasts/9/episodes?sort=date_desc'
      );
    });

    it('includes status parameter for server-side filtering when status is "completed"', async () => {
      mockApiClient.mockResolvedValue(mockEpisodesResponse);

      const { result } = renderHook(
        () => useEpisodes(9, { status: 'completed', sortBy: 'date_desc' }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      // CRITICAL: Must include status=completed for server-side filtering
      expect(mockApiClient).toHaveBeenCalledWith(
        '/episodes/podcasts/9/episodes?status=completed&sort=date_desc'
      );
    });

    it('includes status parameter for "failed" status', async () => {
      mockApiClient.mockResolvedValue({ ...mockEpisodesResponse, items: [] });

      const { result } = renderHook(
        () => useEpisodes(9, { status: 'failed', sortBy: 'date_desc' }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      expect(mockApiClient).toHaveBeenCalledWith(
        '/episodes/podcasts/9/episodes?status=failed&sort=date_desc'
      );
    });

    it('includes status parameter for "pending" status', async () => {
      mockApiClient.mockResolvedValue({ ...mockEpisodesResponse, items: [] });

      const { result } = renderHook(
        () => useEpisodes(9, { status: 'pending', sortBy: 'date_desc' }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      expect(mockApiClient).toHaveBeenCalledWith(
        '/episodes/podcasts/9/episodes?status=pending&sort=date_desc'
      );
    });
  });

  describe('sorting behavior', () => {
    it('includes sort parameter in request', async () => {
      mockApiClient.mockResolvedValue(mockEpisodesResponse);

      const { result } = renderHook(
        () => useEpisodes(9, { status: 'completed', sortBy: 'date_asc' }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      expect(mockApiClient).toHaveBeenCalledWith(
        '/episodes/podcasts/9/episodes?status=completed&sort=date_asc'
      );
    });

    it('defaults to no sort parameter when sortBy not provided', async () => {
      mockApiClient.mockResolvedValue(mockEpisodesResponse);

      const { result } = renderHook(
        () => useEpisodes(9, { status: 'completed' }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      expect(mockApiClient).toHaveBeenCalledWith(
        '/episodes/podcasts/9/episodes?status=completed'
      );
    });
  });

  describe('response handling', () => {
    it('returns items array from paginated response', async () => {
      mockApiClient.mockResolvedValue(mockEpisodesResponse);

      const { result } = renderHook(
        () => useEpisodes(9, { status: 'completed', sortBy: 'date_desc' }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      expect(result.current.data).toEqual(mockEpisodesResponse.items);
      expect(result.current.data).toHaveLength(2);
    });

    it('returns empty array when no items', async () => {
      mockApiClient.mockResolvedValue({ total: 0, page: 1, perPage: 20, items: [] });

      const { result } = renderHook(
        () => useEpisodes(9, { status: 'completed' }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      expect(result.current.data).toEqual([]);
    });

    it('returns empty array when items is undefined', async () => {
      mockApiClient.mockResolvedValue({ total: 0, page: 1, perPage: 20 });

      const { result } = renderHook(
        () => useEpisodes(9, { status: 'completed' }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      expect(result.current.data).toEqual([]);
    });
  });

  describe('disabled state', () => {
    it('returns empty array and does not fetch when podcastId is undefined', async () => {
      const { result } = renderHook(
        () => useEpisodes(undefined, { status: 'completed' }),
        { wrapper: createWrapper() }
      );

      // Query should not be fetching
      expect(result.current.isFetching).toBe(false);
      expect(mockApiClient).not.toHaveBeenCalled();
    });

    it('returns empty array and does not fetch when podcastId is 0', async () => {
      const { result } = renderHook(
        () => useEpisodes(0, { status: 'completed' }),
        { wrapper: createWrapper() }
      );

      // Query should be disabled due to enabled: !!podcastId
      expect(result.current.isFetching).toBe(false);
      expect(mockApiClient).not.toHaveBeenCalled();
    });
  });

  describe('query key invalidation', () => {
    it('uses correct query key for cache invalidation', async () => {
      mockApiClient.mockResolvedValue(mockEpisodesResponse);

      const filters = { status: 'completed' as const, sortBy: 'date_desc' as const };

      const { result } = renderHook(
        () => useEpisodes(9, filters),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      // Verify the query is cached with the correct key
      const cachedData = queryClient.getQueryData(['episodes', 9, filters]);
      expect(cachedData).toEqual(mockEpisodesResponse.items);
    });

    it('re-fetches when filters change', async () => {
      mockApiClient.mockResolvedValue(mockEpisodesResponse);

      const { result, rerender } = renderHook(
        ({ filters }) => useEpisodes(9, filters),
        {
          wrapper: createWrapper(),
          initialProps: { filters: { status: 'completed' as const } },
        }
      );

      await waitFor(() => {
        expect(result.current.isSuccess).toBe(true);
      });

      expect(mockApiClient).toHaveBeenCalledTimes(1);

      // Change filters
      rerender({ filters: { status: 'failed' as const } });

      await waitFor(() => {
        expect(mockApiClient).toHaveBeenCalledTimes(2);
      });
    });
  });
});
