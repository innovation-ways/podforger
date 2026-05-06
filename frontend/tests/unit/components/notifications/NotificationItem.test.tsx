/**
 * Unit Tests for NotificationItem Component
 *
 * Tests the notification item styling to ensure consistent green theming
 * is maintained for unread indicators and hover effects.
 */

import { render, screen, fireEvent } from '@testing-library/react';
import { describe, expect, test, vi } from 'vitest';
import { NotificationItem } from '@/components/notifications/NotificationItem';
import type { NotificationRead } from '@/lib/api/notifications';

// Mock Next.js Link
vi.mock('next/link', () => ({
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

describe('NotificationItem Component', () => {
  const baseNotification: NotificationRead = {
    notification_id: 1,
    user_id: 1,
    notification_type: 'episode_completed',
    title: 'Episode Generated',
    message: 'Your episode has been generated successfully.',
    is_read: false,
    action_url: null,
    created_date: new Date().toISOString(),
    related_entity_type: null,
    related_entity_id: null,
  };

  describe('Unread Notification Styling', () => {
    test('unread notification has green-themed background', () => {
      render(<NotificationItem notification={baseNotification} />);

      const container = screen.getByText('Episode Generated').closest('div');
      // Should have primary color background for unread state
      expect(container?.className).toMatch(/bg-primary/);
    });

    test('unread notification has left border with primary color', () => {
      render(<NotificationItem notification={baseNotification} />);

      const container = screen.getByText('Episode Generated').closest('div');
      expect(container?.className).toMatch(/border-l-2/);
      expect(container?.className).toMatch(/border-primary/);
    });

    test('unread indicator dot uses primary color', () => {
      render(<NotificationItem notification={baseNotification} />);

      const dot = document.querySelector('.rounded-full');
      expect(dot?.className).toMatch(/bg-primary/);
    });

    test('unread indicator has pulse animation', () => {
      render(<NotificationItem notification={baseNotification} />);

      const dot = document.querySelector('.rounded-full');
      expect(dot?.className).toMatch(/animate-pulse/);
    });
  });

  describe('Read Notification Styling', () => {
    test('read notification has transparent background', () => {
      const readNotification = { ...baseNotification, is_read: true };
      render(<NotificationItem notification={readNotification} />);

      const container = screen.getByText('Episode Generated').closest('div');
      expect(container?.className).toMatch(/bg-transparent/);
    });

    test('read notification does not show unread dot', () => {
      const readNotification = { ...baseNotification, is_read: true };
      render(<NotificationItem notification={readNotification} />);

      const dot = document.querySelector('.rounded-full.bg-primary');
      expect(dot).toBeNull();
    });
  });

  describe('Interactive Styling', () => {
    test('notification with action_url has hover effects', () => {
      const actionNotification = {
        ...baseNotification,
        action_url: '/dashboard/episodes/1',
      };
      render(<NotificationItem notification={actionNotification} />);

      const container = screen.getByText('Episode Generated').closest('div');
      expect(container?.className).toMatch(/cursor-pointer/);
      expect(container?.className).toMatch(/hover:bg-primary/);
    });

    test('notification with action_url has green glow on hover in dark mode', () => {
      const actionNotification = {
        ...baseNotification,
        action_url: '/dashboard/episodes/1',
      };
      render(<NotificationItem notification={actionNotification} />);

      const container = screen.getByText('Episode Generated').closest('div');
      // Should have dark mode hover shadow with green glow (rgba(29,185,84,x))
      expect(container?.className).toMatch(/dark:hover:shadow/);
    });
  });

  describe('Interaction Handlers', () => {
    test('calls onMarkRead when unread notification is clicked', () => {
      const onMarkRead = vi.fn();
      render(
        <NotificationItem
          notification={baseNotification}
          onMarkRead={onMarkRead}
        />
      );

      const container = screen.getByText('Episode Generated').closest('div');
      fireEvent.click(container!);

      expect(onMarkRead).toHaveBeenCalledWith(baseNotification.notification_id);
    });

    test('does not call onMarkRead for already read notification', () => {
      const onMarkRead = vi.fn();
      const readNotification = { ...baseNotification, is_read: true };
      render(
        <NotificationItem
          notification={readNotification}
          onMarkRead={onMarkRead}
        />
      );

      const container = screen.getByText('Episode Generated').closest('div');
      fireEvent.click(container!);

      expect(onMarkRead).not.toHaveBeenCalled();
    });

    test('calls onDelete when delete button is clicked', () => {
      const onDelete = vi.fn();
      render(
        <NotificationItem
          notification={baseNotification}
          onDelete={onDelete}
          compact={false}
        />
      );

      const deleteButton = screen.getByRole('button', { name: /delete/i });
      fireEvent.click(deleteButton);

      expect(onDelete).toHaveBeenCalledWith(baseNotification.notification_id);
    });
  });

  describe('Transition Classes', () => {
    test('has transition-all for smooth animations', () => {
      render(<NotificationItem notification={baseNotification} />);

      const container = screen.getByText('Episode Generated').closest('div');
      expect(container?.className).toMatch(/transition-all/);
    });

    test('has duration-300 for consistent timing', () => {
      render(<NotificationItem notification={baseNotification} />);

      const container = screen.getByText('Episode Generated').closest('div');
      expect(container?.className).toMatch(/duration-300/);
    });
  });

  describe('Notification Types', () => {
    const notificationTypes = [
      { type: 'schedule_paused', icon: 'PauseCircle', color: 'yellow' },
      { type: 'quota_insufficient', icon: 'AlertCircle', color: 'orange' },
      { type: 'episode_completed', icon: 'CheckCircle', color: 'green' },
      { type: 'episode_failed', icon: 'XCircle', color: 'red' },
    ] as const;

    notificationTypes.forEach(({ type, color }) => {
      test(`${type} notification has ${color} icon color`, () => {
        const notification = {
          ...baseNotification,
          notification_type: type,
        };
        render(<NotificationItem notification={notification} />);

        // The component should render an icon with the appropriate color
        const iconContainer = document.querySelector(`[class*="text-${color}"]`);
        expect(iconContainer).toBeTruthy();
      });
    });
  });
});
