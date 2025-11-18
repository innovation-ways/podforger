'use client';

import { useMutation } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { USER_ENDPOINTS } from '@/lib/api/endpoints';
import type {
  EmailChangeRequest,
  EmailChangeResponse,
  EmailVerificationResponse,
} from '@/lib/api/types';

/**
 * Request email change mutation.
 * Sends verification emails to both old and new email addresses.
 */
export function useRequestEmailChange() {
  return useMutation({
    mutationFn: async (data: EmailChangeRequest) => {
      return apiClient<EmailChangeResponse>(USER_ENDPOINTS.CHANGE_EMAIL, {
        method: 'POST',
        body: JSON.stringify(data),
      });
    },
  });
}

/**
 * Verify email change mutation.
 * Confirms the new email address using token from verification email.
 */
export function useVerifyEmailChange() {
  return useMutation({
    mutationFn: async (token: string) => {
      return apiClient<EmailVerificationResponse>(USER_ENDPOINTS.VERIFY_EMAIL_CHANGE(token), {
        method: 'GET',
      });
    },
  });
}

/**
 * Cancel email change mutation.
 * Cancels pending email change using token from old email notification.
 */
export function useCancelEmailChange() {
  return useMutation({
    mutationFn: async (token: string) => {
      return apiClient<{ message: string }>(USER_ENDPOINTS.CANCEL_EMAIL_CHANGE(token), {
        method: 'GET',
      });
    },
  });
}
