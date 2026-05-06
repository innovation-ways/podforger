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

  it('should update preferences with camelCase input (settings page format)', async () => {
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

    // Call mutate with camelCase (as the settings page does)
    await result.current.mutateAsync({
      emailWeeklyDigest: true,
    });

    expect(mockUpdateUserPreferences).toHaveBeenCalledWith({
      emailWeeklyDigest: true,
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

describe('Notification Preferences - snake_case conversion', () => {
  /**
   * These tests verify that notification preferences are updated with snake_case keys.
   * The settings page converts camelCase keys to snake_case before calling the API.
   * This is required because the backend Pydantic schema expects snake_case field names.
   *
   * Bug fix regression tests - see: notification toggle persistence issue
   */

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('should update emailWeeklyDigest with snake_case key (email_weekly_digest)', async () => {
    const mockResponse = {
      preferenceId: 1,
      userId: 5,
      theme: 'system' as const,
      emailOnEpisodeComplete: true,
      emailOnEpisodeError: true,
      emailOnPodcastInvite: true,
      emailWeeklyDigest: true,
      emailMarketing: false,
      createdDate: '2025-01-01T00:00:00Z',
      updatedDate: '2025-01-01T00:00:00Z',
    };

    mockUpdateUserPreferences.mockResolvedValue(mockResponse);

    const { result } = renderHook(() => useUpdateUserPreferences(), {
      wrapper: createWrapper(),
    });

    // Simulate the settings page sending snake_case key
    await result.current.mutateAsync({ email_weekly_digest: true } as any);

    expect(mockUpdateUserPreferences).toHaveBeenCalledWith({
      email_weekly_digest: true,
    });
  });

  it('should update emailOnEpisodeComplete with snake_case key (email_on_episode_complete)', async () => {
    const mockResponse = {
      preferenceId: 1,
      userId: 5,
      theme: 'system' as const,
      emailOnEpisodeComplete: false,
      emailOnEpisodeError: true,
      emailOnPodcastInvite: true,
      emailWeeklyDigest: false,
      emailMarketing: false,
      createdDate: '2025-01-01T00:00:00Z',
      updatedDate: '2025-01-01T00:00:00Z',
    };

    mockUpdateUserPreferences.mockResolvedValue(mockResponse);

    const { result } = renderHook(() => useUpdateUserPreferences(), {
      wrapper: createWrapper(),
    });

    // Simulate the settings page sending snake_case key
    await result.current.mutateAsync({ email_on_episode_complete: false } as any);

    expect(mockUpdateUserPreferences).toHaveBeenCalledWith({
      email_on_episode_complete: false,
    });
  });

  it('should update emailOnEpisodeError with snake_case key (email_on_episode_error)', async () => {
    const mockResponse = {
      preferenceId: 1,
      userId: 5,
      theme: 'system' as const,
      emailOnEpisodeComplete: true,
      emailOnEpisodeError: false,
      emailOnPodcastInvite: true,
      emailWeeklyDigest: false,
      emailMarketing: false,
      createdDate: '2025-01-01T00:00:00Z',
      updatedDate: '2025-01-01T00:00:00Z',
    };

    mockUpdateUserPreferences.mockResolvedValue(mockResponse);

    const { result } = renderHook(() => useUpdateUserPreferences(), {
      wrapper: createWrapper(),
    });

    await result.current.mutateAsync({ email_on_episode_error: false } as any);

    expect(mockUpdateUserPreferences).toHaveBeenCalledWith({
      email_on_episode_error: false,
    });
  });

  it('should update emailOnPodcastInvite with snake_case key (email_on_podcast_invite)', async () => {
    const mockResponse = {
      preferenceId: 1,
      userId: 5,
      theme: 'system' as const,
      emailOnEpisodeComplete: true,
      emailOnEpisodeError: true,
      emailOnPodcastInvite: false,
      emailWeeklyDigest: false,
      emailMarketing: false,
      createdDate: '2025-01-01T00:00:00Z',
      updatedDate: '2025-01-01T00:00:00Z',
    };

    mockUpdateUserPreferences.mockResolvedValue(mockResponse);

    const { result } = renderHook(() => useUpdateUserPreferences(), {
      wrapper: createWrapper(),
    });

    await result.current.mutateAsync({ email_on_podcast_invite: false } as any);

    expect(mockUpdateUserPreferences).toHaveBeenCalledWith({
      email_on_podcast_invite: false,
    });
  });

  it('should update emailMarketing with snake_case key (email_marketing)', async () => {
    const mockResponse = {
      preferenceId: 1,
      userId: 5,
      theme: 'system' as const,
      emailOnEpisodeComplete: true,
      emailOnEpisodeError: true,
      emailOnPodcastInvite: true,
      emailWeeklyDigest: false,
      emailMarketing: true,
      createdDate: '2025-01-01T00:00:00Z',
      updatedDate: '2025-01-01T00:00:00Z',
    };

    mockUpdateUserPreferences.mockResolvedValue(mockResponse);

    const { result } = renderHook(() => useUpdateUserPreferences(), {
      wrapper: createWrapper(),
    });

    await result.current.mutateAsync({ email_marketing: true } as any);

    expect(mockUpdateUserPreferences).toHaveBeenCalledWith({
      email_marketing: true,
    });
  });
});

/**
 * Helper function test - camelCase to snake_case conversion
 * This tests the same logic used in the settings page handleNotificationToggle function
 */
describe('camelCase to snake_case conversion', () => {
  const camelToSnake = (key: string) => key.replace(/([A-Z])/g, '_$1').toLowerCase();

  it('should convert emailOnEpisodeComplete to email_on_episode_complete', () => {
    expect(camelToSnake('emailOnEpisodeComplete')).toBe('email_on_episode_complete');
  });

  it('should convert emailOnEpisodeError to email_on_episode_error', () => {
    expect(camelToSnake('emailOnEpisodeError')).toBe('email_on_episode_error');
  });

  it('should convert emailOnPodcastInvite to email_on_podcast_invite', () => {
    expect(camelToSnake('emailOnPodcastInvite')).toBe('email_on_podcast_invite');
  });

  it('should convert emailWeeklyDigest to email_weekly_digest', () => {
    expect(camelToSnake('emailWeeklyDigest')).toBe('email_weekly_digest');
  });

  it('should convert emailMarketing to email_marketing', () => {
    expect(camelToSnake('emailMarketing')).toBe('email_marketing');
  });

  it('should handle theme (no uppercase letters) unchanged', () => {
    expect(camelToSnake('theme')).toBe('theme');
  });
});
