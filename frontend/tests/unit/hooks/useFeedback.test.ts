/**
 * 🔴 RED PHASE: useFeedback Hook Tests
 *
 * Tests for the feedback submission hook
 * from F080 User Feedback System
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import { useSubmitFeedback, useMyFeedback } from '@/lib/hooks/useFeedback';
import type { FeedbackSubmitResponse, FeedbackListResponse } from '@/src/types/api/feedback.generated';

// Mock the API client
vi.mock('@/lib/api/feedback', () => ({
  submitFeedback: vi.fn(),
  getMyFeedback: vi.fn(),
}));

// Mock sonner toast
vi.mock('sonner', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}));

const mockSubmitResponse: FeedbackSubmitResponse = {
  feedbackId: 1,
  message: 'Thank you for your feedback!',
};

const mockListResponse: FeedbackListResponse = {
  submissions: [
    {
      feedbackId: 1,
      feedbackType: 'feedback',
      email: 'user@example.com',
      subject: null,
      message: 'Great product!',
      productInterest: null,
      status: 'new',
      createdDate: '2025-12-06T10:00:00Z',
    },
  ],
  total: 1,
  offset: 0,
  limit: 20,
};

describe('useFeedback hooks', () => {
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

  describe('useSubmitFeedback', () => {
    it('should call submitFeedback API on mutate', async () => {
      const { submitFeedback } = await import('@/lib/api/feedback');
      vi.mocked(submitFeedback).mockResolvedValue(mockSubmitResponse);

      const { result } = renderHook(() => useSubmitFeedback(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate({
          feedbackType: 'feedback',
          email: 'user@example.com',
          message: 'Test feedback',
        });
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(submitFeedback).toHaveBeenCalledWith({
        feedbackType: 'feedback',
        email: 'user@example.com',
        message: 'Test feedback',
      });
    });

    it('should show success toast on success', async () => {
      const { submitFeedback } = await import('@/lib/api/feedback');
      const { toast } = await import('sonner');
      vi.mocked(submitFeedback).mockResolvedValue(mockSubmitResponse);

      const { result } = renderHook(() => useSubmitFeedback(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate({
          feedbackType: 'feedback',
          message: 'Test feedback',
        });
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(toast.success).toHaveBeenCalledWith('Thank you for your feedback!');
    });

    it('should handle rate limit error (429)', async () => {
      const { submitFeedback } = await import('@/lib/api/feedback');
      const { toast } = await import('sonner');

      const rateLimitError = new Error('Rate limited') as Error & { response?: { status: number } };
      rateLimitError.response = { status: 429 };
      vi.mocked(submitFeedback).mockRejectedValue(rateLimitError);

      const { result } = renderHook(() => useSubmitFeedback(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate({
          feedbackType: 'feedback',
          message: 'Test feedback',
        });
      });

      await waitFor(() => expect(result.current.isError).toBe(true));
      expect(toast.error).toHaveBeenCalledWith('Too many submissions. Please try again later.');
    });

    it('should handle generic error', async () => {
      const { submitFeedback } = await import('@/lib/api/feedback');
      const { toast } = await import('sonner');
      vi.mocked(submitFeedback).mockRejectedValue(new Error('Network error'));

      const { result } = renderHook(() => useSubmitFeedback(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate({
          feedbackType: 'feedback',
          message: 'Test feedback',
        });
      });

      await waitFor(() => expect(result.current.isError).toBe(true));
      expect(toast.error).toHaveBeenCalledWith('Failed to submit feedback. Please try again.');
    });

    it('should return feedback ID on success', async () => {
      const { submitFeedback } = await import('@/lib/api/feedback');
      vi.mocked(submitFeedback).mockResolvedValue(mockSubmitResponse);

      const { result } = renderHook(() => useSubmitFeedback(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate({
          feedbackType: 'feedback',
          message: 'Test feedback',
        });
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.data?.feedbackId).toBe(1);
    });

    it('should reset mutation state on reset', async () => {
      const { submitFeedback } = await import('@/lib/api/feedback');
      vi.mocked(submitFeedback).mockResolvedValue(mockSubmitResponse);

      const { result } = renderHook(() => useSubmitFeedback(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        result.current.mutate({
          feedbackType: 'feedback',
          message: 'Test feedback',
        });
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));

      act(() => {
        result.current.reset();
      });

      expect(result.current.isSuccess).toBe(false);
      expect(result.current.data).toBeUndefined();
    });
  });

  describe('useMyFeedback', () => {
    it('should fetch user feedback submissions', async () => {
      const { getMyFeedback } = await import('@/lib/api/feedback');
      vi.mocked(getMyFeedback).mockResolvedValue(mockListResponse);

      const { result } = renderHook(() => useMyFeedback(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(result.current.data?.submissions).toHaveLength(1);
      expect(result.current.data?.submissions[0].message).toBe('Great product!');
    });

    it('should handle pagination params', async () => {
      const { getMyFeedback } = await import('@/lib/api/feedback');
      vi.mocked(getMyFeedback).mockResolvedValue(mockListResponse);

      const { result } = renderHook(() => useMyFeedback({ limit: 10, offset: 5 }), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));
      expect(getMyFeedback).toHaveBeenCalledWith(10, 5);
    });

    it('should return loading state while fetching', async () => {
      const { getMyFeedback } = await import('@/lib/api/feedback');
      vi.mocked(getMyFeedback).mockImplementation(
        () => new Promise(() => {}) // Never resolves
      );

      const { result } = renderHook(() => useMyFeedback(), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(true);
    });

    it('should handle API errors gracefully', async () => {
      const { getMyFeedback } = await import('@/lib/api/feedback');
      vi.mocked(getMyFeedback).mockRejectedValue(new Error('API Error'));

      const { result } = renderHook(() => useMyFeedback(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isError).toBe(true));
      expect(result.current.error).toBeDefined();
    });

    it('should be disabled when enabled=false', async () => {
      const { getMyFeedback } = await import('@/lib/api/feedback');
      vi.mocked(getMyFeedback).mockResolvedValue(mockListResponse);

      const { result } = renderHook(() => useMyFeedback({ enabled: false }), {
        wrapper: createWrapper(),
      });

      // Should not fetch when disabled
      expect(result.current.isFetching).toBe(false);
      expect(getMyFeedback).not.toHaveBeenCalled();
    });
  });
});
