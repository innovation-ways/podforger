'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  getUserProfile,
  updateUserProfile,
  getUserPreferences,
  updateUserPreferences,
  uploadAvatar,
  getAvatarInfo,
  deleteAvatar,
} from '@/lib/api/userProfile';
import type {
  User,
  UserUpdateRequest,
  UserPreferences,
  UserPreferencesUpdate,
  AvatarUploadResponse,
} from '@/lib/api/types';

// Query key factory
export const userProfileKeys = {
  profile: ['user', 'profile'] as const,
  preferences: ['user', 'preferences'] as const,
  avatar: ['user', 'avatar'] as const,
};

// ============================================================================
// User Profile
// ============================================================================

export function useUserProfile() {
  return useQuery({
    queryKey: userProfileKeys.profile,
    queryFn: getUserProfile,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

export function useUpdateUserProfile() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (updates: UserUpdateRequest) => updateUserProfile(updates),
    onSuccess: (updatedUser) => {
      // Update both profile and auth caches
      queryClient.setQueryData(userProfileKeys.profile, updatedUser);
      queryClient.setQueryData(['auth', 'me'], updatedUser);
    },
  });
}

// ============================================================================
// User Preferences
// ============================================================================

export function useUserPreferences() {
  return useQuery({
    queryKey: userProfileKeys.preferences,
    queryFn: getUserPreferences,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

export function useUpdateUserPreferences() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (updates: UserPreferencesUpdate) => updateUserPreferences(updates),
    onSuccess: (updatedPreferences) => {
      queryClient.setQueryData(userProfileKeys.preferences, updatedPreferences);
    },
  });
}

// ============================================================================
// Avatar
// ============================================================================

export function useAvatarInfo() {
  return useQuery({
    queryKey: userProfileKeys.avatar,
    queryFn: getAvatarInfo,
    staleTime: 0, // Always refetch to ensure fresh avatar data
    gcTime: 0, // Don't cache avatar info to prevent stale data (was cacheTime in v4)
  });
}

export function useUploadAvatar() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (file: File) => uploadAvatar(file),
    onSuccess: () => {
      // Force immediate refetch by invalidating and refetching
      queryClient.invalidateQueries({ queryKey: userProfileKeys.avatar });
      queryClient.refetchQueries({ queryKey: userProfileKeys.avatar });
      queryClient.invalidateQueries({ queryKey: userProfileKeys.profile });
      queryClient.invalidateQueries({ queryKey: ['auth', 'me'] });
    },
  });
}

export function useDeleteAvatar() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: deleteAvatar,
    onSuccess: () => {
      // Force immediate refetch by invalidating and refetching
      queryClient.invalidateQueries({ queryKey: userProfileKeys.avatar });
      queryClient.refetchQueries({ queryKey: userProfileKeys.avatar });
      queryClient.invalidateQueries({ queryKey: userProfileKeys.profile });
      queryClient.invalidateQueries({ queryKey: ['auth', 'me'] });
    },
  });
}
