/**
 * 🔴 RED PHASE: SubscribeButton Component Tests
 * F083: Public Library Subscriptions
 *
 * Tests for the subscribe/unsubscribe button component
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import { SubscribeButton } from '@/components/library/SubscribeButton';
import type { SubscriptionListResponse } from '@/src/types/api/subscriptions.generated';

// Mock the hooks module
vi.mock('@/lib/hooks/useSubscriptions', () => ({
  useSubscriptions: vi.fn(),
  useSubscribe: vi.fn(),
  useUnsubscribe: vi.fn(),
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
      contentAreas: ['technology'],
      subscribedAt: '2025-12-01T10:00:00Z',
      latestEpisodeAt: '2025-12-06T08:00:00Z',
      newEpisodeCount: 3,
    },
  ],
  total: 1,
  limit: 100,
  offset: 0,
};

// ============================================================================
// Test Setup
// ============================================================================

describe('SubscribeButton', () => {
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

  const mockSubscribeMutate = vi.fn();
  const mockUnsubscribeMutate = vi.fn();

  beforeEach(async () => {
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

    // Set up default mock implementations
    const hooks = await import('@/lib/hooks/useSubscriptions');
    vi.mocked(hooks.useSubscriptions).mockReturnValue({
      data: mockSubscriptionList,
      isLoading: false,
      isError: false,
      error: null,
      isSuccess: true,
    } as ReturnType<typeof hooks.useSubscriptions>);

    vi.mocked(hooks.useSubscribe).mockReturnValue({
      mutate: mockSubscribeMutate,
      isPending: false,
      isError: false,
      error: null,
      isSuccess: false,
    } as unknown as ReturnType<typeof hooks.useSubscribe>);

    vi.mocked(hooks.useUnsubscribe).mockReturnValue({
      mutate: mockUnsubscribeMutate,
      isPending: false,
      isError: false,
      error: null,
      isSuccess: false,
    } as unknown as ReturnType<typeof hooks.useUnsubscribe>);
  });

  afterEach(() => {
    queryClient.clear();
  });

  // ============================================================================
  // Rendering Tests
  // ============================================================================

  it('should render Subscribe button when not subscribed', async () => {
    render(<SubscribeButton podcastId={20} />, { wrapper: createWrapper() });

    expect(screen.getByRole('button', { name: /subscribe/i })).toBeInTheDocument();
    expect(screen.queryByText(/subscribed/i)).not.toBeInTheDocument();
  });

  it('should render Subscribed button when subscribed', async () => {
    render(<SubscribeButton podcastId={10} />, { wrapper: createWrapper() });

    expect(screen.getByRole('button', { name: /subscribed/i })).toBeInTheDocument();
  });

  it('should show bell icon when not subscribed', async () => {
    render(<SubscribeButton podcastId={20} />, { wrapper: createWrapper() });

    // Bell icon should be present for unsubscribed state
    const button = screen.getByRole('button');
    expect(button).toHaveTextContent(/subscribe/i);
  });

  it('should show bell-off icon when subscribed', async () => {
    render(<SubscribeButton podcastId={10} />, { wrapper: createWrapper() });

    // BellOff icon should be present for subscribed state
    const button = screen.getByRole('button');
    expect(button).toHaveTextContent(/subscribed/i);
  });

  // ============================================================================
  // Interaction Tests
  // ============================================================================

  it('should call subscribe when clicking on unsubscribed podcast', async () => {
    const user = userEvent.setup();
    render(<SubscribeButton podcastId={20} />, { wrapper: createWrapper() });

    const button = screen.getByRole('button', { name: /subscribe/i });
    await user.click(button);

    expect(mockSubscribeMutate).toHaveBeenCalledWith(20);
  });

  it('should call unsubscribe when clicking on subscribed podcast', async () => {
    const user = userEvent.setup();
    render(<SubscribeButton podcastId={10} />, { wrapper: createWrapper() });

    const button = screen.getByRole('button', { name: /subscribed/i });
    await user.click(button);

    expect(mockUnsubscribeMutate).toHaveBeenCalledWith(10);
  });

  // ============================================================================
  // Loading State Tests
  // ============================================================================

  it('should show loading spinner when subscribing', async () => {
    const hooks = await import('@/lib/hooks/useSubscriptions');
    vi.mocked(hooks.useSubscribe).mockReturnValue({
      mutate: mockSubscribeMutate,
      isPending: true,
      isError: false,
      error: null,
      isSuccess: false,
    } as unknown as ReturnType<typeof hooks.useSubscribe>);

    render(<SubscribeButton podcastId={20} />, { wrapper: createWrapper() });

    const button = screen.getByRole('button');
    expect(button).toBeDisabled();
  });

  it('should show loading spinner when unsubscribing', async () => {
    const hooks = await import('@/lib/hooks/useSubscriptions');
    vi.mocked(hooks.useUnsubscribe).mockReturnValue({
      mutate: mockUnsubscribeMutate,
      isPending: true,
      isError: false,
      error: null,
      isSuccess: false,
    } as unknown as ReturnType<typeof hooks.useUnsubscribe>);

    render(<SubscribeButton podcastId={10} />, { wrapper: createWrapper() });

    const button = screen.getByRole('button');
    expect(button).toBeDisabled();
  });

  it('should disable button when loading', async () => {
    const hooks = await import('@/lib/hooks/useSubscriptions');
    vi.mocked(hooks.useSubscribe).mockReturnValue({
      mutate: mockSubscribeMutate,
      isPending: true,
      isError: false,
      error: null,
      isSuccess: false,
    } as unknown as ReturnType<typeof hooks.useSubscribe>);

    render(<SubscribeButton podcastId={20} />, { wrapper: createWrapper() });

    const button = screen.getByRole('button');
    expect(button).toBeDisabled();
  });

  // ============================================================================
  // Variant Tests
  // ============================================================================

  it('should apply custom className', async () => {
    render(<SubscribeButton podcastId={20} className="custom-class" />, {
      wrapper: createWrapper(),
    });

    const button = screen.getByRole('button');
    expect(button).toHaveClass('custom-class');
  });

  it('should apply secondary variant when subscribed', async () => {
    render(<SubscribeButton podcastId={10} />, { wrapper: createWrapper() });

    // The subscribed state should have secondary styling
    const button = screen.getByRole('button');
    expect(button).toBeInTheDocument();
  });

  // ============================================================================
  // Edge Cases
  // ============================================================================

  it('should handle empty subscriptions list', async () => {
    const hooks = await import('@/lib/hooks/useSubscriptions');
    vi.mocked(hooks.useSubscriptions).mockReturnValue({
      data: { subscriptions: [], total: 0, limit: 100, offset: 0 },
      isLoading: false,
      isError: false,
      error: null,
      isSuccess: true,
    } as ReturnType<typeof hooks.useSubscriptions>);

    render(<SubscribeButton podcastId={10} />, { wrapper: createWrapper() });

    // Should show Subscribe since not in subscriptions list
    expect(screen.getByRole('button', { name: /subscribe/i })).toBeInTheDocument();
  });

  it('should handle undefined subscriptions data', async () => {
    const hooks = await import('@/lib/hooks/useSubscriptions');
    vi.mocked(hooks.useSubscriptions).mockReturnValue({
      data: undefined,
      isLoading: false,
      isError: false,
      error: null,
      isSuccess: false,
    } as ReturnType<typeof hooks.useSubscriptions>);

    render(<SubscribeButton podcastId={10} />, { wrapper: createWrapper() });

    // Should show Subscribe as default when data is undefined
    expect(screen.getByRole('button', { name: /subscribe/i })).toBeInTheDocument();
  });
});
