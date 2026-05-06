/**
 * React Query hooks for User Notifications (DD-F060)
 *
 * Handles notification fetching, mutations, and real-time updates.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { notificationsApi } from '@/lib/api/notifications';
import type {
  NotificationListResponse,
  NotificationQueryParams,
} from '@/lib/api/notifications';

// ============================================================================
// Notification Hooks
// ============================================================================

/**
 * Fetch notifications for current user
 */
export function useNotifications(params?: NotificationQueryParams) {
  return useQuery({
    queryKey: ['notifications', params],
    queryFn: async (): Promise<NotificationListResponse> => {
      return notificationsApi.list(params);
    },
    staleTime: 1000 * 30, // Cache for 30 seconds
  });
}

/**
 * Fetch unread notification count
 * Polls every 60 seconds for real-time badge updates
 *
 * DD-F060: Includes error backoff to prevent excessive retries on failure
 */
export function useUnreadNotificationCount(enabled = true) {
  return useQuery({
    queryKey: ['notifications', 'unread-count'],
    queryFn: async () => {
      return notificationsApi.getUnreadCount();
    },
    enabled,
    staleTime: 1000 * 30, // Cache for 30 seconds
    refetchInterval: 1000 * 60, // Poll every 60 seconds
    refetchIntervalInBackground: false, // Don't poll when tab is hidden
    // DD-F060: Error backoff configuration
    retry: 3, // Retry up to 3 times on failure
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000), // Exponential backoff: 1s, 2s, 4s... max 30s
    refetchOnWindowFocus: false, // Don't refetch on window focus to reduce load
  });
}

/**
 * Mark a notification as read
 */
export function useMarkNotificationRead() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (notificationId: number) => {
      return notificationsApi.markAsRead(notificationId);
    },
    onSuccess: () => {
      // Invalidate both notification lists and unread count
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
    },
    onError: (error: Error) => {
      toast.error(`Failed to mark notification as read: ${error.message}`);
    },
  });
}

/**
 * Mark all notifications as read
 */
export function useMarkAllNotificationsRead() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      return notificationsApi.markAllAsRead();
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      toast.success(`Marked ${data.marked_count} notification(s) as read`);
    },
    onError: (error: Error) => {
      toast.error(`Failed to mark notifications as read: ${error.message}`);
    },
  });
}

/**
 * Delete a notification
 */
export function useDeleteNotification() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (notificationId: number) => {
      return notificationsApi.delete(notificationId);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      toast.success('Notification deleted');
    },
    onError: (error: Error) => {
      toast.error(`Failed to delete notification: ${error.message}`);
    },
  });
}

// ============================================================================
// Notification Type Helpers
// ============================================================================

/**
 * Get icon name for notification type
 */
export function getNotificationIcon(type: string): string {
  switch (type) {
    case 'schedule_paused':
      return 'pause-circle';
    case 'quota_insufficient':
      return 'alert-circle';
    case 'episode_completed':
      return 'check-circle';
    case 'episode_failed':
      return 'x-circle';
    case 'info':
      return 'info'; // DD-F060: Info notification type
    default:
      return 'bell';
  }
}

/**
 * Get color class for notification type
 */
export function getNotificationColor(type: string): string {
  switch (type) {
    case 'schedule_paused':
      return 'text-yellow-500';
    case 'quota_insufficient':
      return 'text-orange-500';
    case 'episode_completed':
      return 'text-green-500';
    case 'episode_failed':
      return 'text-red-500';
    case 'info':
      return 'text-blue-500'; // DD-F060: Info notification type
    default:
      return 'text-gray-500';
  }
}

/**
 * Get human-readable label for notification type
 */
export function getNotificationTypeLabel(type: string): string {
  switch (type) {
    case 'schedule_paused':
      return 'Schedule Paused';
    case 'quota_insufficient':
      return 'Quota Issue';
    case 'episode_completed':
      return 'Episode Ready';
    case 'episode_failed':
      return 'Episode Failed';
    case 'info':
      return 'Information'; // DD-F060: Info notification type
    default:
      return 'Notification';
  }
}
