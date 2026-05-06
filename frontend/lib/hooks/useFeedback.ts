/**
 * React Query hooks for Feedback System (F080)
 *
 * Handles feedback submission and user's feedback history.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { submitFeedback, getMyFeedback } from '@/lib/api/feedback';
import type {
  FeedbackCreate,
  FeedbackSubmitResponse,
  FeedbackListResponse,
} from '@/src/types/api/feedback.generated';

// ============================================================================
// Feedback Hooks
// ============================================================================

interface UseSubmitFeedbackOptions {
  onSuccess?: (data: FeedbackSubmitResponse) => void;
  onError?: (error: Error) => void;
}

/**
 * Hook for submitting feedback
 *
 * Handles both anonymous and authenticated submissions.
 * Shows toast messages for success and error states.
 * Handles 429 rate limit errors specially.
 */
export function useSubmitFeedback(options?: UseSubmitFeedbackOptions) {
  const queryClient = useQueryClient();

  return useMutation<FeedbackSubmitResponse, Error, FeedbackCreate>({
    mutationFn: submitFeedback,
    onSuccess: (data) => {
      toast.success(data.message);
      // Invalidate user's feedback list if they're authenticated
      queryClient.invalidateQueries({ queryKey: ['my-feedback'] });
      options?.onSuccess?.(data);
    },
    onError: (error: Error & { response?: { status: number } }) => {
      if (error.response?.status === 429) {
        toast.error('Too many submissions. Please try again later.');
      } else {
        toast.error('Failed to submit feedback. Please try again.');
      }
      options?.onError?.(error);
    },
  });
}

interface UseMyFeedbackOptions {
  limit?: number;
  offset?: number;
  enabled?: boolean;
}

/**
 * Hook for fetching user's feedback submissions
 *
 * Only available for authenticated users.
 * Supports pagination via limit and offset.
 */
export function useMyFeedback(options?: UseMyFeedbackOptions) {
  const { limit = 20, offset = 0, enabled = true } = options ?? {};

  return useQuery<FeedbackListResponse, Error>({
    queryKey: ['my-feedback', limit, offset],
    queryFn: () => getMyFeedback(limit, offset),
    enabled,
    staleTime: 1000 * 60, // Cache for 1 minute
  });
}

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Get human-readable label for feedback type
 */
export function getFeedbackTypeLabel(type: string): string {
  switch (type) {
    case 'feedback':
      return 'Feedback';
    case 'newsletter':
      return 'Newsletter';
    case 'waitlist':
      return 'Waitlist';
    case 'contact':
      return 'Contact';
    case 'issue':
      return 'Issue Report';
    default:
      return type;
  }
}

/**
 * Get human-readable label for feedback status
 */
export function getFeedbackStatusLabel(status: string): string {
  switch (status) {
    case 'new':
      return 'New';
    case 'in_review':
      return 'In Review';
    case 'responded':
      return 'Responded';
    case 'resolved':
      return 'Resolved';
    case 'archived':
      return 'Archived';
    case 'spam':
      return 'Spam';
    default:
      return status;
  }
}

/**
 * Get color class for feedback status
 */
export function getFeedbackStatusColor(status: string): string {
  switch (status) {
    case 'new':
      return 'text-blue-500';
    case 'in_review':
      return 'text-yellow-500';
    case 'responded':
      return 'text-green-500';
    case 'resolved':
      return 'text-gray-500';
    case 'archived':
      return 'text-gray-400';
    case 'spam':
      return 'text-red-500';
    default:
      return 'text-gray-500';
  }
}
