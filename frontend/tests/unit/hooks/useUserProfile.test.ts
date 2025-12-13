/**
 * Unit tests for useUserProfile hooks
 *
 * Tests the React Query hooks for user profile and preferences management.
 * Focuses on proper handling of API responses with camelCase field names.
 *
 * @see DD-17 User Profile Management
 */

import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SessionProvider } from 'next-auth/react';
import React from 'react';
import {
  useUserPreferences,
  useUpdateUserPreferences,
  userProfileKeys,
} from '@/lib/hooks/useUserProfile';

// Mock next-auth/react
jest.mock('next-auth/react', () => ({
  useSession: jest.fn(() => ({
    data: { user: { email: 'test@example.com' } },
    status: 'authenticated',
  })),
  SessionProvider: ({ children }: { children: React.ReactNode }) => children,
}));

// Mock the API functions
jest.mock('@/lib/api/userProfile', () => ({
  getUserPreferences: jest.fn(),
  updateUserPreferences: jest.fn(),
  getUserProfile: jest.fn(),
  updateUserProfile: jest.fn(),
  getAvatarInfo: jest.fn(),
  uploadAvatar: jest.fn(),
  deleteAvatar: jest.fn(),
}));

import {
  getUserPreferences,
  updateUserPreferences,
} from '@/lib/api/userProfile';

const mockGetUserPreferences = getUserPreferences as jest.MockedFunction<typeof getUserPreferences>;
const mockUpdateUserPreferences = updateUserPreferences as jest.MockedFunction<typeof updateUserPreferences>;

/**
 * Creates a wrapper with QueryClient and SessionProvider
 */
function createWrapper() {
  const queryClient = new QueryClient({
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

  return ({ children }: { children: React.ReactNode }) => (
    <SessionProvider session={null}>
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    </SessionProvider>
  );
}

describe('useUserPreferences', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should return preferences with camelCase field names', async () => {
    // Mock API response with camelCase fields (as the API returns)
    const mockPreferences = {
      preferenceId: 1,
      userId: 5,
      theme: 'dark' as const,
      emailOnEpisodeComplete: true,
      emailOnEpisodeError: true,
      emailOnPodcastInvite: true,
      emailWeeklyDigest: false,
      emailMarketing: false,
      createdDate: '2025-01-01T00:00:00Z',
      updatedDate: '2025-01-01T00:00:00Z',
    };

    mockGetUserPreferences.mockResolvedValue(mockPreferences);

    const { result } = renderHook(() => useUserPreferences(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    // Verify camelCase fields are accessible
    expect(result.current.data?.emailOnEpisodeComplete).toBe(true);
    expect(result.current.data?.emailOnEpisodeError).toBe(true);
    expect(result.current.data?.emailOnPodcastInvite).toBe(true);
    expect(result.current.data?.emailWeeklyDigest).toBe(false);
    expect(result.current.data?.emailMarketing).toBe(false);
    expect(result.current.data?.theme).toBe('dark');
  });

  it('should handle undefined preferences gracefully', async () => {
    mockGetUserPreferences.mockResolvedValue(undefined as any);

    const { result } = renderHook(() => useUserPreferences(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    // Access should not throw, even if data is undefined
    expect(result.current.data?.emailWeeklyDigest).toBeUndefined();
  });

  it('should handle API errors', async () => {
    mockGetUserPreferences.mockRejectedValue(new Error('API Error'));

    const { result } = renderHook(() => useUserPreferences(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });

    expect(result.current.error).toBeDefined();
  });

  it('should not fetch when shouldFetch is false', async () => {
    const { result } = renderHook(() => useUserPreferences(false), {
      wrapper: createWrapper(),
    });

    // Should not call the API
    expect(mockGetUserPreferences).not.toHaveBeenCalled();
    expect(result.current.data).toBeUndefined();
  });
});

describe('useUpdateUserPreferences', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should update preferences with snake_case input', async () => {
    const updatedPreferences = {
      preferenceId: 1,
      userId: 5,
      theme: 'dark' as const,
      emailOnEpisodeComplete: true,
      emailOnEpisodeError: true,
      emailOnPodcastInvite: true,
      emailWeeklyDigest: true,
      emailMarketing: false,
      createdDate: '2025-01-01T00:00:00Z',
      updatedDate: '2025-01-01T00:00:00Z',
    };

    mockUpdateUserPreferences.mockResolvedValue(updatedPreferences);

    const { result } = renderHook(() => useUpdateUserPreferences(), {
      wrapper: createWrapper(),
    });

    // Call mutate with snake_case (as the settings page does)
    await result.current.mutateAsync({
      email_weekly_digest: true,
    });

    expect(mockUpdateUserPreferences).toHaveBeenCalledWith({
      email_weekly_digest: true,
    });
  });

  it('should update preferences with camelCase input', async () => {
    const updatedPreferences = {
      preferenceId: 1,
      userId: 5,
      theme: 'light' as const,
      emailOnEpisodeComplete: false,
      emailOnEpisodeError: true,
      emailOnPodcastInvite: true,
      emailWeeklyDigest: true,
      emailMarketing: true,
      createdDate: '2025-01-01T00:00:00Z',
      updatedDate: '2025-01-01T00:00:00Z',
    };

    mockUpdateUserPreferences.mockResolvedValue(updatedPreferences);

    const { result } = renderHook(() => useUpdateUserPreferences(), {
      wrapper: createWrapper(),
    });

    // Call mutate with camelCase
    await result.current.mutateAsync({
      emailOnEpisodeComplete: false,
      emailWeeklyDigest: true,
      emailMarketing: true,
    } as any);

    expect(mockUpdateUserPreferences).toHaveBeenCalled();
  });

  it('should handle mutation errors', async () => {
    mockUpdateUserPreferences.mockRejectedValue(new Error('Update failed'));

    const { result } = renderHook(() => useUpdateUserPreferences(), {
      wrapper: createWrapper(),
    });

    await expect(
      result.current.mutateAsync({ theme: 'dark' })
    ).rejects.toThrow('Update failed');
  });
});

describe('userProfileKeys', () => {
  it('should have correct query keys', () => {
    expect(userProfileKeys.profile).toEqual(['user', 'profile']);
    expect(userProfileKeys.preferences).toEqual(['user', 'preferences']);
    expect(userProfileKeys.avatar).toEqual(['user', 'avatar']);
  });
});
