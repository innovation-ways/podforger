/**
 * Feedback API Client (F080)
 *
 * Provides type-safe API functions for feedback submission.
 */

import { apiClient } from './client';
import type {
  FeedbackCreate,
  FeedbackSubmitResponse,
  FeedbackListResponse,
} from '@/src/types/api/feedback.generated';

/**
 * Feedback API endpoints
 */
export const FEEDBACK_ENDPOINTS = {
  SUBMIT: '/feedback',
  MY_SUBMISSIONS: '/feedback/my',
} as const;

/**
 * Submit feedback (public endpoint - works for both anonymous and authenticated users)
 *
 * @param data - Feedback data to submit
 * @returns Feedback submission response with ID
 */
export async function submitFeedback(data: FeedbackCreate): Promise<FeedbackSubmitResponse> {
  return apiClient<FeedbackSubmitResponse>(FEEDBACK_ENDPOINTS.SUBMIT, {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

/**
 * Get current user's feedback submissions
 *
 * @param limit - Number of items per page (default: 20)
 * @param offset - Offset for pagination (default: 0)
 * @returns Paginated list of user's feedback submissions
 */
export async function getMyFeedback(
  limit = 20,
  offset = 0
): Promise<FeedbackListResponse> {
  const params = new URLSearchParams({
    limit: limit.toString(),
    offset: offset.toString(),
  });
  return apiClient<FeedbackListResponse>(`${FEEDBACK_ENDPOINTS.MY_SUBMISSIONS}?${params}`, {
    method: 'GET',
  });
}

/**
 * Feedback API object for convenience
 */
export const feedbackApi = {
  submit: submitFeedback,
  getMySubmissions: getMyFeedback,
};
