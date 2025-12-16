/**
 * User Profile API Functions
 *
 * API client functions for user profile, preferences, and avatar management.
 */

import { apiClient } from './client';
import { USER_ENDPOINTS } from './endpoints';
import type {
  User,
  UserUpdateRequest,
  UserPreferences,
  UserPreferencesUpdate,
  AvatarUploadResponse,
  AvatarInfoResponse,
} from './types';

// ============================================================================
// User Profile
// ============================================================================

export async function getUserProfile(): Promise<User> {
  return apiClient<User>(USER_ENDPOINTS.PROFILE);
}

export async function updateUserProfile(updates: UserUpdateRequest): Promise<User> {
  return apiClient<User>(USER_ENDPOINTS.UPDATE_PROFILE, {
    method: 'PATCH',
    body: JSON.stringify(updates),
  });
}

// ============================================================================
// Change Password
// ============================================================================

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

export interface ChangePasswordResponse {
  success: boolean;
  message: string;
}

export async function changePassword(
  currentPassword: string,
  newPassword: string
): Promise<ChangePasswordResponse> {
  return apiClient<ChangePasswordResponse>(USER_ENDPOINTS.CHANGE_PASSWORD, {
    method: 'POST',
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  });
}

// ============================================================================
// User Preferences
// ============================================================================

export async function getUserPreferences(): Promise<UserPreferences> {
  return apiClient<UserPreferences>(USER_ENDPOINTS.PREFERENCES);
}

export async function updateUserPreferences(
  updates: UserPreferencesUpdate
): Promise<UserPreferences> {
  return apiClient<UserPreferences>(USER_ENDPOINTS.PREFERENCES, {
    method: 'PATCH',
    body: JSON.stringify(updates),
  });
}

export async function replaceUserPreferences(
  preferences: Omit<UserPreferences, 'preference_id' | 'user_id' | 'created_date' | 'updated_date'>
): Promise<UserPreferences> {
  return apiClient<UserPreferences>(USER_ENDPOINTS.PREFERENCES, {
    method: 'PUT',
    body: JSON.stringify(preferences),
  });
}

// ============================================================================
// Avatar
// ============================================================================

export async function uploadAvatar(file: File): Promise<AvatarUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);

  return apiClient<AvatarUploadResponse>(USER_ENDPOINTS.AVATAR, {
    method: 'POST',
    body: formData,
    headers: {
      // Let browser set Content-Type with boundary for multipart/form-data
      // Don't set Content-Type manually
    } as HeadersInit,
  });
}

export async function getAvatarUrl(userId: number): Promise<string> {
  // Return the full backend URL for the avatar
  // The backend endpoint returns the image, not JSON
  const baseUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
  return `${baseUrl}${USER_ENDPOINTS.AVATAR}?t=${Date.now()}`; // Cache bust
}

export async function getAvatarInfo(): Promise<AvatarInfoResponse> {
  return apiClient<AvatarInfoResponse>(USER_ENDPOINTS.AVATAR_INFO);
}

export async function deleteAvatar(): Promise<{ success: boolean; message: string }> {
  return apiClient<{ success: boolean; message: string }>(USER_ENDPOINTS.AVATAR, {
    method: 'DELETE',
  });
}
