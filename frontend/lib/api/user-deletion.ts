/**
 * User Deletion API Client
 * F092: User Profile Deletion
 *
 * API client functions for account deletion functionality.
 */

import { apiClient } from './client';
import { USER_ENDPOINTS } from './endpoints';
import type {
  DeleteAccountRequest,
  DeleteAccountResponse,
} from '@/src/types/api/user-deletion.generated';

/**
 * Delete the current user's account
 *
 * This is a destructive operation that:
 * 1. Anonymizes user data (email, name, etc.)
 * 2. Removes podcasts, episodes, schedules
 * 3. Clears preferences and notifications
 * 4. Removes audio files
 * 5. Ends the session
 *
 * @param password - User's current password for verification
 * @param reason - Optional reason for leaving
 * @returns Success response with message
 * @throws ApiError with structured error detail for:
 *   - 400: Active subscription blocking deletion
 *   - 401: Invalid password
 *   - 500: Server error during deletion
 *
 * @example
 * try {
 *   await deleteAccount('currentPassword', 'Moving to another service');
 * } catch (error) {
 *   if (error.status === 400) {
 *     // Active subscription - show subscription end date
 *   } else if (error.status === 401) {
 *     // Invalid password
 *   }
 * }
 */
export async function deleteAccount(
  password: string,
  reason?: string
): Promise<DeleteAccountResponse> {
  const body: DeleteAccountRequest = { password };
  if (reason) {
    body.reason = reason;
  }

  return apiClient<DeleteAccountResponse>(USER_ENDPOINTS.DELETE_ACCOUNT, {
    method: 'DELETE',
    body: JSON.stringify(body),
  });
}

/**
 * User Deletion API namespace
 * Provides organized access to deletion functions
 */
export const userDeletionApi = {
  deleteAccount,
} as const;
