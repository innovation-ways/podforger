/**
 * NotificationRow Component Tests
 * F097: Episode Completion Notifications
 *
 * Tests for the notification row component with Pro feature gating
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import React from 'react';

// Import the page component which contains NotificationRow
// We'll test it through integration since NotificationRow is not exported
import SettingsPage from '@/app/(dashboard)/dashboard/settings/page';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock the hooks
vi.mock('@/lib/hooks/useAuth', () => ({
  useAuth: vi.fn(() => ({
    user: {
      email: 'test@example.com',
      isActive: true,
      isSuperuser: false,
    },
    isLoading: false,
  })),
}));

vi.mock('@/lib/hooks/useUserProfile', () => ({
  useUserProfile: vi.fn(() => ({
    data: {
      email: 'test@example.com',
      firstName: 'Test',
      lastName: 'User',
      timezone: 'UTC',
      country: 'US',
      preferredLanguage: 'en',
    },
    isLoading: false,
  })),
  useUpdateUserProfile: vi.fn(() => ({
    mutateAsync: vi.fn(),
    isPending: false,
  })),
  useUserPreferences: vi.fn(() => ({
    data: {
      theme: 'dark',
      emailOnEpisodeComplete: true,
      emailOnEpisodeError: true,
      emailOnPodcastInvite: true,
      emailWeeklyDigest: false,
      emailMarketing: false,
    },
    isLoading: false,
  })),
  useUpdateUserPreferences: vi.fn(() => ({
    mutateAsync: vi.fn(),
    isPending: false,
  })),
  useUploadAvatar: vi.fn(() => ({
    mutateAsync: vi.fn(),
    isPending: false,
  })),
  useDeleteAvatar: vi.fn(() => ({
    mutateAsync: vi.fn(),
    isPending: false,
  })),
  useAvatarInfo: vi.fn(() => ({
    data: null,
  })),
}));

vi.mock('@/lib/hooks/useUserTier', () => ({
  useUserTier: vi.fn(() => ({
    tier: 'free',
    isPro: false,
    isFree: true,
    isCreator: false,
    canPublishPublicly: false,
    isLoading: false,
    error: null,
  })),
}));

vi.mock('next-themes', () => ({
  useTheme: vi.fn(() => ({
    theme: 'dark',
    setTheme: vi.fn(),
  })),
}));

vi.mock('next/navigation', () => ({
  useRouter: vi.fn(() => ({
    push: vi.fn(),
  })),
}));

describe('NotificationRow with Pro Feature Gate', () => {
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
        queries: { retry: false },
        mutations: { retry: false },
      },
    });
    vi.clearAllMocks();
  });

  describe('Free User', () => {
    beforeEach(() => {
      const { useUserTier } = require('@/lib/hooks/useUserTier');
      vi.mocked(useUserTier).mockReturnValue({
        tier: 'free',
        isPro: false,
        isFree: true,
        isCreator: false,
        canPublishPublicly: false,
        isLoading: false,
        error: null,
      });
    });

    it('renders disabled toggle with PRO badge for email notifications', () => {
      render(<SettingsPage />, { wrapper: createWrapper() });

      // Find the episode complete notification toggle
      const toggleSwitch = screen.getByTestId('notification-episode-complete-switch');

      // Assert it's disabled
      expect(toggleSwitch).toBeDisabled();

      // Assert PRO badge is visible
      const notificationRow = screen.getByTestId('notification-episode-complete');
      expect(notificationRow).toHaveTextContent('PRO');
    });

    it('shows upgrade message for free users on episode complete', () => {
      render(<SettingsPage />, { wrapper: createWrapper() });

      // Check description text includes upgrade message
      expect(screen.getByText('Upgrade to Pro to receive email notifications')).toBeInTheDocument();
    });

    it('applies reduced opacity styling for pro features', () => {
      render(<SettingsPage />, { wrapper: createWrapper() });

      const notificationRow = screen.getByTestId('notification-episode-complete');

      // Check for opacity-60 class
      expect(notificationRow).toHaveClass('opacity-60');
    });

    it('does not trigger onCheckedChange when toggle is clicked (disabled)', async () => {
      const user = userEvent.setup();
      const { useUpdateUserPreferences } = require('@/lib/hooks/useUserProfile');
      const mockMutateAsync = vi.fn();
      vi.mocked(useUpdateUserPreferences).mockReturnValue({
        mutateAsync: mockMutateAsync,
        isPending: false,
      });

      render(<SettingsPage />, { wrapper: createWrapper() });

      const toggleSwitch = screen.getByTestId('notification-episode-complete-switch');

      // Try to click the disabled toggle
      await user.click(toggleSwitch);

      // Mutation should not be called
      expect(mockMutateAsync).not.toHaveBeenCalled();
    });

    it('keeps marketing toggle enabled for free users', () => {
      render(<SettingsPage />, { wrapper: createWrapper() });

      const marketingToggle = screen.getByTestId('notification-marketing-switch');

      // Marketing toggle should be enabled
      expect(marketingToggle).not.toBeDisabled();

      // No PRO badge for marketing
      const marketingRow = screen.getByTestId('notification-marketing');
      expect(marketingRow).not.toHaveTextContent('PRO');
    });
  });

  describe('Pro User', () => {
    beforeEach(() => {
      const { useUserTier } = require('@/lib/hooks/useUserTier');
      vi.mocked(useUserTier).mockReturnValue({
        tier: 'pro',
        isPro: true,
        isFree: false,
        isCreator: false,
        canPublishPublicly: true,
        isLoading: false,
        error: null,
      });
    });

    it('renders enabled toggle for pro users', () => {
      render(<SettingsPage />, { wrapper: createWrapper() });

      const toggleSwitch = screen.getByTestId('notification-episode-complete-switch');

      // Assert it's enabled
      expect(toggleSwitch).not.toBeDisabled();
    });

    it('does not show PRO badge for pro users', () => {
      render(<SettingsPage />, { wrapper: createWrapper() });

      const notificationRow = screen.getByTestId('notification-episode-complete');

      // PRO badge should not be visible
      expect(notificationRow).not.toHaveTextContent('PRO');
    });

    it('shows normal description for pro users', () => {
      render(<SettingsPage />, { wrapper: createWrapper() });

      // Check description text is normal (not upgrade message)
      expect(screen.getByText('Email when an episode finishes generating')).toBeInTheDocument();
      expect(screen.queryByText('Upgrade to Pro to receive email notifications')).not.toBeInTheDocument();
    });

    it('does not apply reduced opacity for pro users', () => {
      render(<SettingsPage />, { wrapper: createWrapper() });

      const notificationRow = screen.getByTestId('notification-episode-complete');

      // Should not have opacity-60 class
      expect(notificationRow).not.toHaveClass('opacity-60');
    });

    it('allows pro user to toggle email notification setting', async () => {
      const user = userEvent.setup();
      const { useUpdateUserPreferences } = require('@/lib/hooks/useUserProfile');
      const mockMutateAsync = vi.fn().mockResolvedValue({});
      vi.mocked(useUpdateUserPreferences).mockReturnValue({
        mutateAsync: mockMutateAsync,
        isPending: false,
      });

      render(<SettingsPage />, { wrapper: createWrapper() });

      const toggleSwitch = screen.getByTestId('notification-episode-complete-switch');

      // Click to toggle
      await user.click(toggleSwitch);

      // Mutation should be called with correct payload
      expect(mockMutateAsync).toHaveBeenCalledWith({ email_on_episode_complete: false });
    });
  });

  describe('All Email Toggles (Episode Error, Podcast Invite, Weekly Digest)', () => {
    it('disables all email toggles for free users', () => {
      const { useUserTier } = require('@/lib/hooks/useUserTier');
      vi.mocked(useUserTier).mockReturnValue({
        tier: 'free',
        isPro: false,
        isFree: true,
        isCreator: false,
        canPublishPublicly: false,
        isLoading: false,
        error: null,
      });

      render(<SettingsPage />, { wrapper: createWrapper() });

      // Episode Error
      expect(screen.getByTestId('notification-episode-error-switch')).toBeDisabled();

      // Podcast Invite
      expect(screen.getByTestId('notification-podcast-invite-switch')).toBeDisabled();

      // Weekly Digest
      expect(screen.getByTestId('notification-weekly-digest-switch')).toBeDisabled();
    });

    it('enables all email toggles for pro users', () => {
      const { useUserTier } = require('@/lib/hooks/useUserTier');
      vi.mocked(useUserTier).mockReturnValue({
        tier: 'pro',
        isPro: true,
        isFree: false,
        isCreator: false,
        canPublishPublicly: true,
        isLoading: false,
        error: null,
      });

      render(<SettingsPage />, { wrapper: createWrapper() });

      // Episode Error
      expect(screen.getByTestId('notification-episode-error-switch')).not.toBeDisabled();

      // Podcast Invite
      expect(screen.getByTestId('notification-podcast-invite-switch')).not.toBeDisabled();

      // Weekly Digest
      expect(screen.getByTestId('notification-weekly-digest-switch')).not.toBeDisabled();
    });
  });
});
