'use client';

import { Bell, CheckCheck, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { NotificationItem } from './NotificationItem';
import {
  useNotifications,
  useMarkNotificationRead,
  useMarkAllNotificationsRead,
  useDeleteNotification,
} from '@/lib/hooks/useNotifications';
import type { NotificationQueryParams } from '@/lib/api/notifications';

interface NotificationListProps {
  /** Filter params */
  params?: NotificationQueryParams;
  /** Maximum height for scroll area */
  maxHeight?: string;
  /** Show compact items */
  compact?: boolean;
  /** Show the "mark all read" button */
  showMarkAllRead?: boolean;
  /** Callback when clicking a notification */
  onNotificationClick?: () => void;
}

/**
 * List of notifications with loading, empty, and error states
 */
export function NotificationList({
  params,
  maxHeight = '400px',
  compact = false,
  showMarkAllRead = true,
  onNotificationClick,
}: NotificationListProps) {
  const { data, isLoading, error } = useNotifications(params);
  const markReadMutation = useMarkNotificationRead();
  const markAllReadMutation = useMarkAllNotificationsRead();
  const deleteMutation = useDeleteNotification();

  const handleMarkRead = (id: number) => {
    markReadMutation.mutate(id);
    onNotificationClick?.();
  };

  const handleDelete = (id: number) => {
    deleteMutation.mutate(id);
  };

  const handleMarkAllRead = () => {
    markAllReadMutation.mutate();
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-8">
        <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-8 text-gray-500 dark:text-gray-400">
        <p>Failed to load notifications</p>
        <p className="text-sm mt-1">{error.message}</p>
      </div>
    );
  }

  const notifications = data?.notifications || [];
  const hasUnread = (data?.unread_count || 0) > 0;

  if (notifications.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-8 text-gray-500 dark:text-gray-400">
        <Bell className="w-10 h-10 mb-3 opacity-50" />
        <p className="font-medium">No notifications</p>
        <p className="text-sm mt-1">You&apos;re all caught up!</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col">
      {showMarkAllRead && hasUnread && (
        <div className="flex justify-end px-3 py-2 border-b border-gray-200 dark:border-gray-700">
          <Button
            variant="ghost"
            size="sm"
            onClick={handleMarkAllRead}
            disabled={markAllReadMutation.isPending}
            className="text-xs text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-100"
          >
            {markAllReadMutation.isPending ? (
              <Loader2 className="w-3 h-3 mr-1 animate-spin" />
            ) : (
              <CheckCheck className="w-3 h-3 mr-1" />
            )}
            Mark all as read
          </Button>
        </div>
      )}

      <ScrollArea style={{ maxHeight }}>
        <div className="divide-y divide-gray-100 dark:divide-gray-800">
          {notifications.map((notification) => (
            <NotificationItem
              key={notification.notification_id}
              notification={notification}
              onMarkRead={handleMarkRead}
              onDelete={compact ? undefined : handleDelete}
              compact={compact}
            />
          ))}
        </div>
      </ScrollArea>

      {data && data.total > notifications.length && (
        <div className="px-3 py-2 border-t border-gray-200 dark:border-gray-700 text-center">
          <p className="text-xs text-gray-500 dark:text-gray-400">
            Showing {notifications.length} of {data.total} notifications
          </p>
        </div>
      )}
    </div>
  );
}
