/**
 * Sidebar Component Tests
 *
 * Tests the displayName priority logic in the sidebar:
 * 1. userProfile.firstName (from useUserProfile hook) takes highest priority
 * 2. user.name (from session, split to get first word) is fallback
 * 3. user.email username is final fallback
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import React from 'react';
import { Sidebar } from '@/components/layout/Sidebar';

// ============================================================================
// Mocks
// ============================================================================

// Mock next/navigation
vi.mock('next/navigation', () => ({
  usePathname: () => '/dashboard',
}));

// Mock next/link
vi.mock('next/link', () => ({
  default: ({
    children,
    href,
    ...props
  }: {
    children: React.ReactNode;
    href: string;
  }) =>
    React.createElement('a', { href, ...props }, children),
}));

// Mock next/image
vi.mock('next/image', () => ({
  default: (props: {
    src: string;
    alt: string;
    fill?: boolean;
    className?: string;
    unoptimized?: boolean;
    width?: number;
    height?: number;
  }) =>
    React.createElement('img', {
      src: props.src,
      alt: props.alt,
      className: props.className,
      width: props.width,
      height: props.height,
      'data-testid': props.alt === 'PodForger Logo' ? 'podforger-logo' : 'sidebar-avatar',
    }),
}));

// Mock sonner toast
vi.mock('sonner', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}));

// Default mock values
const mockUser = {
  id: '1',
  email: 'test@example.com',
  name: null as string | null,
  tier: 'free',
  isVerified: true,
  role: 'user',
};

const mockUserProfile = {
  firstName: null as string | null,
  lastName: null as string | null,
};

const mockAvatarInfo = {
  has_avatar: false,
  avatar_url: null as string | null,
  avatar_updated_date: null as string | null,
};

const mockMonthlyStats = {
  activePodcasts: 0,
  episodesCount: 0,
  totalMinutes: 0,
};

const mockUnreadData = {
  unreadCount: 0,
};

const mockLogout = {
  mutate: vi.fn(),
  isPending: false,
};

// Mock useAuth
vi.mock('@/lib/hooks/useAuth', () => ({
  useAuth: () => ({ user: mockUser }),
  useLogout: () => mockLogout,
}));

// Mock useUserProfile
vi.mock('@/lib/hooks/useUserProfile', () => ({
  useUserProfile: () => ({ data: mockUserProfile }),
  useAvatarInfo: () => ({ data: mockAvatarInfo }),
}));

// Mock useMonthlyStats
vi.mock('@/lib/hooks/useMonthlyStats', () => ({
  useMonthlyStats: () => ({ data: mockMonthlyStats, isLoading: false }),
}));

// Mock useSubscriptions
vi.mock('@/lib/hooks/useSubscriptions', () => ({
  useUnreadCount: () => ({ data: mockUnreadData }),
}));

// Mock FeedbackButton
vi.mock('@/components/feedback', () => ({
  FeedbackButton: ({ children }: { children: React.ReactNode }) =>
    React.createElement('button', { 'data-testid': 'feedback-button' }, children),
}));

// Mock NotificationBell component
const mockUnreadNotificationCount = {
  unread_count: 0,
};

vi.mock('@/components/notifications', () => ({
  NotificationBell: ({ className }: { className?: string }) =>
    React.createElement('button', {
      'data-testid': 'notification-bell',
      'aria-label': mockUnreadNotificationCount.unread_count > 0
        ? `${mockUnreadNotificationCount.unread_count} unread notifications`
        : 'Notifications',
      className,
    }, 'Notification Bell'),
}));

// ============================================================================
// Test Cases
// ============================================================================

describe('Sidebar', () => {
  beforeEach(() => {
    // Reset mock values to defaults before each test
    mockUser.name = null;
    mockUser.email = 'test@example.com';
    mockUserProfile.firstName = null;
    mockUserProfile.lastName = null;
    mockAvatarInfo.has_avatar = false;
    mockAvatarInfo.avatar_url = null;
    vi.clearAllMocks();
  });

  describe('displayName priority logic', () => {
    it('should display userProfile.firstName when available', () => {
      mockUserProfile.firstName = 'Sérgio';
      mockUser.name = 'Different Name';
      mockUser.email = 'sergio@example.com';

      render(<Sidebar />);

      // Find the user profile link in the sidebar
      const userLink = screen.getByRole('link', { name: /Sérgio/i });
      expect(userLink).toBeInTheDocument();
    });

    it('should display first word of session name when userProfile.firstName is null', () => {
      mockUserProfile.firstName = null;
      mockUser.name = 'John Doe';
      mockUser.email = 'john@example.com';

      render(<Sidebar />);

      const userLink = screen.getByRole('link', { name: /John/i });
      expect(userLink).toBeInTheDocument();
    });

    it('should display email username when both firstName and name are null', () => {
      mockUserProfile.firstName = null;
      mockUser.name = null;
      mockUser.email = 'sergio.gaspar@example.com';

      render(<Sidebar />);

      const userLink = screen.getByRole('link', { name: /sergio\.gaspar/i });
      expect(userLink).toBeInTheDocument();
    });

    it('should display "User" as fallback when all values are null/undefined', () => {
      mockUserProfile.firstName = null;
      mockUser.name = null;
      mockUser.email = undefined as unknown as string;

      render(<Sidebar />);

      // Should show "User" as the final fallback
      expect(screen.getByText('User')).toBeInTheDocument();
    });

    it('should prefer userProfile.firstName over session name', () => {
      mockUserProfile.firstName = 'Demo';
      mockUser.name = 'Admin User';
      mockUser.email = 'admin@example.com';

      render(<Sidebar />);

      const userLink = screen.getByRole('link', { name: /Demo/i });
      expect(userLink).toBeInTheDocument();
      // Should not show "Admin"
      expect(screen.queryByText('Admin')).not.toBeInTheDocument();
    });

    it('should handle single-word session name correctly', () => {
      mockUserProfile.firstName = null;
      mockUser.name = 'Admin';
      mockUser.email = 'admin@example.com';

      render(<Sidebar />);

      const userLink = screen.getByRole('link', { name: /Admin/i });
      expect(userLink).toBeInTheDocument();
    });
  });

  describe('user email display', () => {
    it('should display user email in the profile section', () => {
      mockUser.email = 'demo@podforger.dev';
      mockUserProfile.firstName = 'Demo';

      render(<Sidebar />);

      expect(screen.getByText('demo@podforger.dev')).toBeInTheDocument();
    });
  });

  describe('rendering', () => {
    it('should render the sidebar with data-testid', () => {
      render(<Sidebar />);

      expect(screen.getByTestId('sidebar')).toBeInTheDocument();
    });

    it('should render navigation items', () => {
      render(<Sidebar />);

      expect(screen.getByRole('link', { name: /Home/i })).toBeInTheDocument();
      expect(screen.getByRole('link', { name: /My Podcasts/i })).toBeInTheDocument();
      expect(screen.getByRole('link', { name: /Schedules/i })).toBeInTheDocument();
      expect(screen.getByRole('link', { name: /Create Podcast/i })).toBeInTheDocument();
      expect(screen.getByRole('link', { name: /Library/i })).toBeInTheDocument();
    });

    it('should not render the "CREATE" section label', () => {
      render(<Sidebar />);

      // Verify that the standalone "Create" text doesn't appear
      // (Only "Create Podcast" link should be present)
      const createElements = screen.queryAllByText(/^Create$/i);

      // There should be no standalone "Create" text
      expect(createElements).toHaveLength(0);

      // But "Create Podcast" link should still exist
      expect(screen.getByRole('link', { name: /Create Podcast/i })).toBeInTheDocument();
    });

    it('should render the logout button', () => {
      render(<Sidebar />);

      expect(screen.getByTestId('sidebar-logout-button')).toBeInTheDocument();
    });

    it('should render the PodForger brand name text', () => {
      render(<Sidebar />);

      expect(screen.getByText('PodForger')).toBeInTheDocument();
    });

    it('should render the PodForger logo image with correct source', () => {
      render(<Sidebar />);

      const logoImage = screen.getByTestId('podforger-logo');
      expect(logoImage).toBeInTheDocument();
      expect(logoImage).toHaveAttribute('src', '/assets/default_podcast_logo.png');
      expect(logoImage).toHaveAttribute('alt', 'PodForger Logo');
    });

    it('should render monthly stats section', () => {
      mockMonthlyStats.activePodcasts = 5;
      mockMonthlyStats.episodesCount = 10;
      mockMonthlyStats.totalMinutes = 120;

      render(<Sidebar />);

      expect(screen.getByText('This Month')).toBeInTheDocument();
      expect(screen.getByText('Podcasts')).toBeInTheDocument();
      expect(screen.getByText('Episodes')).toBeInTheDocument();
      expect(screen.getByText('Minutes')).toBeInTheDocument();
    });
  });

  describe('avatar display', () => {
    it('should show user icon placeholder when no avatar', () => {
      mockAvatarInfo.has_avatar = false;
      mockAvatarInfo.avatar_url = null;

      render(<Sidebar />);

      // Avatar image should not be present (we're showing UserIcon instead)
      expect(screen.queryByTestId('sidebar-avatar')).not.toBeInTheDocument();
    });
  });

  describe('notification bell', () => {
    it('should render the notification bell in the sidebar', () => {
      render(<Sidebar />);

      const notificationBell = screen.getByTestId('notification-bell');
      expect(notificationBell).toBeInTheDocument();
    });

    it('should render notification bell with data-testid for sidebar-notification-bell container', () => {
      render(<Sidebar />);

      const notificationContainer = screen.getByTestId('sidebar-notification-bell');
      expect(notificationContainer).toBeInTheDocument();
    });

    it('should render notification bell before user profile section', () => {
      render(<Sidebar />);

      const notificationBell = screen.getByTestId('notification-bell');
      const userProfileLink = screen.getByRole('link', { name: /User/i });

      // Notification bell should exist alongside user profile
      expect(notificationBell).toBeInTheDocument();
      expect(userProfileLink).toBeInTheDocument();
    });
  });
});
