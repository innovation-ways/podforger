/**
 * useDeleteAccount Hook
 * F092: User Profile Deletion
 *
 * React Query mutation hook for account deletion functionality.
 * Handles the deletion flow with proper error handling and session cleanup.
 */

'use client';

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { signOut } from 'next-auth/react';
import { deleteAccount } from '@/lib/api/user-deletion';
import type { DeleteAccountResponse } from '@/src/types/api/user-deletion.generated';

// ============================================================================
// Types
// ============================================================================

interface DeleteAccountParams {
  /** User's current password for verification */
  password: string;
  /** Optional reason for leaving */
  reason?: string;
}

interface DeleteAccountError extends Error {
  status?: number;
  detail?: string | {
    error: string;
    message: string;
    subscription_end_date?: string;
  };
}

// ============================================================================
// Hook
// ============================================================================

/**
 * Hook for deleting user account
 *
 * Handles the complete deletion flow:
 * 1. Calls DELETE /users/me/account with password verification
 * 2. On success, clears all cached queries
 * 3. Signs out the user and redirects to sign-in page
 *
 * @returns Mutation result with delete function and state
 *
 * @example
 * const deleteAccount = useDeleteAccount();
 *
 * const handleDelete = () => {
 *   deleteAccount.mutate(
 *     { password: 'currentPassword', reason: 'Moving on' },
 *     {
 *       onSuccess: () => {
 *         // Redirect happens automatically
 *       },
 *       onError: (error) => {
 *         if (error.status === 401) {
 *           setPasswordError('Incorrect password');
 *         } else if (error.status === 400) {
 *           setBlockedError('Active subscription');
 *         }
 *       }
 *     }
 *   );
 * };
 */
export function useDeleteAccount() {
  const queryClient = useQueryClient();

  return useMutation<DeleteAccountResponse, DeleteAccountError, DeleteAccountParams>({
    mutationFn: async ({ password, reason }) => {
      return deleteAccount(password, reason);
    },
    onSuccess: async () => {
      // Clear all cached queries to prevent stale data
      queryClient.clear();

      // Sign out and redirect to sign-in page with deleted flag
      await signOut({
        callbackUrl: '/auth/signin?deleted=true',
        redirect: true,
      });
    },
    // Note: onError handling is left to the component for more control
    // over displaying specific error messages
  });
}

// ============================================================================
// Utility Functions
// ============================================================================

/**
 * Parse deletion error response for display
 *
 * @param error - Error from mutation
 * @returns Parsed error info for UI display
 */
export function parseDeleteAccountError(error: DeleteAccountError): {
  type: 'invalid_password' | 'active_subscription' | 'server_error' | 'unknown';
  message: string;
  subscriptionEndDate?: string;
} {
  // Check for status-based errors
  if (error.status === 401) {
    return {
      type: 'invalid_password',
      message: 'The password you entered is incorrect. Please try again.',
    };
  }

  if (error.status === 400) {
    // Check if it's a structured error with subscription info
    if (typeof error.detail === 'object' && error.detail?.subscription_end_date) {
      return {
        type: 'active_subscription',
        message: error.detail.message || 'You have an active subscription. Please cancel it first.',
        subscriptionEndDate: error.detail.subscription_end_date,
      };
    }

    // Generic 400 error
    const message = typeof error.detail === 'string'
      ? error.detail
      : (error.detail?.message || 'Cannot delete account at this time.');

    return {
      type: 'active_subscription',
      message,
    };
  }

  if (error.status === 500) {
    return {
      type: 'server_error',
      message: 'An error occurred while deleting your account. Please try again later.',
    };
  }

  // Unknown error
  return {
    type: 'unknown',
    message: error.message || 'An unexpected error occurred. Please try again.',
  };
}

/**
 * Validate deletion confirmation text
 *
 * @param text - User input text
 * @returns Whether the confirmation text matches
 */
export function isValidDeleteConfirmation(text: string): boolean {
  return text.trim().toUpperCase() === 'DELETE MY ACCOUNT';
}
