/**
 * F094: useUsageHistory Hook Unit Tests
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useUsageHistory, useUsageSummary, usageHistoryKeys } from '@/lib/hooks/useUsageHistory';
import * as usageApi from '@/lib/api/usage';
import type { UsageHistoryResponse } from '@/src/types/api/usage.generated';

// Mock the API client
vi.mock('@/lib/api/usage', () => ({
  getUsageHistory: vi.fn(),
}));

const mockResponse: UsageHistoryResponse = {
  events: [
    {
      id: 1,
      type: 'consumption',
      minutes: -12,
      balance_after: 588,
      description: 'Episode: Test Episode',
      created_at: '2025-12-15T10:30:00Z',
    },
  ],
  summary: {
    this_month: {
      episodes_generated: 5,
      minutes_used: 47,
    },
    expiring_soon: {
      minutes: 50,
      package_name: 'Starter Pack',
      days_until_expiry: 15,
      expires_at: '2026-01-03T00:00:00Z',
    },
  },
  pagination: {
    has_more: false,
    next_cursor: undefined,
  },
};

describe('useUsageHistory', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: {
        queries: {
          retry: false,
        },
      },
    });
  });

  const wrapper = ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );

  it('should return loading state initially', () => {
    vi.mocked(usageApi.getUsageHistory).mockImplementation(
      () => new Promise(() => {})
    );

    const { result } = renderHook(() => useUsageHistory(), { wrapper });

    expect(result.current.isLoading).toBe(true);
    expect(result.current.data).toBeUndefined();
  });

  it('should fetch and return data', async () => {
    vi.mocked(usageApi.getUsageHistory).mockResolvedValue(mockResponse);

    const { result } = renderHook(() => useUsageHistory(), { wrapper });

    await waitFor(() => {
      expect(result.current.isLoading).toBe(false);
    });

    expect(result.current.data?.pages[0]).toEqual(mockResponse);
    expect(result.current.data?.pages[0].events).toHaveLength(1);
  });

  it('should pass filter parameters to API', async () => {
    vi.mocked(usageApi.getUsageHistory).mockResolvedValue(mockResponse);

    const fromDate = new Date('2025-12-01');
    const toDate = new Date('2025-12-31');

    renderHook(
      () =>
        useUsageHistory({
          types: ['consumption'],
          fromDate,
          toDate,
        }),
      { wrapper }
    );

    await waitFor(() => {
      expect(usageApi.getUsageHistory).toHaveBeenCalledWith({
        types: ['consumption'],
        from_date: fromDate.toISOString(),
        to_date: toDate.toISOString(),
        cursor: undefined,
        limit: 50,
      });
    });
  });

  it('should respect enabled option', () => {
    vi.mocked(usageApi.getUsageHistory).mockResolvedValue(mockResponse);

    renderHook(() => useUsageHistory({ enabled: false }), { wrapper });

    expect(usageApi.getUsageHistory).not.toHaveBeenCalled();
  });
});

describe('useUsageSummary', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: {
        queries: {
          retry: false,
        },
      },
    });
  });

  const wrapper = ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );

  it('should fetch and return summary data', async () => {
    vi.mocked(usageApi.getUsageHistory).mockResolvedValue(mockResponse);

    const { result } = renderHook(() => useUsageSummary(), { wrapper });

    await waitFor(() => {
      expect(result.current.isLoading).toBe(false);
    });

    expect(result.current.data).toEqual(mockResponse.summary);
  });

  it('should call API with limit 1', async () => {
    vi.mocked(usageApi.getUsageHistory).mockResolvedValue(mockResponse);

    renderHook(() => useUsageSummary(), { wrapper });

    await waitFor(() => {
      expect(usageApi.getUsageHistory).toHaveBeenCalledWith({ limit: 1 });
    });
  });
});

describe('usageHistoryKeys', () => {
  it('should generate correct all key', () => {
    expect(usageHistoryKeys.all).toEqual(['usage-history']);
  });

  it('should generate correct list key with filters', () => {
    const fromDate = new Date('2025-12-01');
    const toDate = new Date('2025-12-31');
    const key = usageHistoryKeys.list({
      types: ['consumption'],
      fromDate,
      toDate,
    });

    expect(key).toEqual([
      'usage-history',
      'list',
      { types: ['consumption'], fromDate, toDate },
    ]);
  });

  it('should generate correct summary key', () => {
    expect(usageHistoryKeys.summary()).toEqual(['usage-history', 'summary']);
  });
});
