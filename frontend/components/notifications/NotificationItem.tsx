'use client';

import { formatDistanceToNow } from 'date-fns';
import Link from 'next/link';
import {
  Bell,
  PauseCircle,
  AlertCircle,
  CheckCircle,
  XCircle,
  Trash2,
  Mail,
  MailOpen,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import type { NotificationRead } from '@/lib/api/notifications';

interface NotificationItemProps {
  notification: NotificationRead;
  onMarkRead?: (id: number) => void;
  onMarkUnread?: (id: number) => void;
  onDelete?: (id: number) => void;
  compact?: boolean;
}

/**
 * Get the appropriate icon for a notification type
 */
function NotificationIcon({
  type,
  className,
}: {
  type: string;
  className?: string;
}) {
  const iconClass = cn('w-5 h-5', className);

  switch (type) {
    case 'schedule_paused':
      return <PauseCircle className={cn(iconClass, 'text-yellow-500')} />;
    case 'quota_insufficient':
      return <AlertCircle className={cn(iconClass, 'text-orange-500')} />;
    case 'episode_completed':
      return <CheckCircle className={cn(iconClass, 'text-green-500')} />;
    case 'episode_failed':
      return <XCircle className={cn(iconClass, 'text-red-500')} />;
    default:
      return <Bell className={cn(iconClass, 'text-blue-500')} />;
  }
}

/**
 * Single notification item component
 *
 * Design:
 * - Only title and description are clickable links (not entire card)
 * - Action buttons (mark read/unread, delete) work independently
 * - Visual distinction between read and unread states
 */
export function NotificationItem({
  notification,
  onMarkRead,
  onMarkUnread,
  onDelete,
  compact = false,
}: NotificationItemProps) {
  const timeAgo = notification.created_date
    ? formatDistanceToNow(new Date(notification.created_date), { addSuffix: true })
    : '';

  const handleToggleRead = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (notification.is_read && onMarkUnread) {
      onMarkUnread(notification.notification_id);
    } else if (!notification.is_read && onMarkRead) {
      onMarkRead(notification.notification_id);
    }
  };

  const handleDelete = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (onDelete) {
      onDelete(notification.notification_id);
    }
  };

  // Clickable content (title and description) - only these link to action_url
  const clickableContent = (
    <div className="flex-1 min-w-0">
      <h4
        className={cn(
          'text-sm font-medium',
          notification.is_read
            ? 'text-gray-700 dark:text-gray-300'
            : 'text-gray-900 dark:text-white',
          notification.action_url && 'hover:text-primary hover:underline cursor-pointer'
        )}
      >
        {notification.title}
      </h4>

      {!compact && (
        <p
          className={cn(
            'text-sm text-gray-600 dark:text-gray-400 mt-0.5 line-clamp-2',
            notification.action_url && 'hover:text-gray-900 dark:hover:text-gray-200 cursor-pointer'
          )}
        >
          {notification.message}
        </p>
      )}
    </div>
  );

  return (
    <div
      className={cn(
        'flex items-start gap-3 p-3 rounded-lg transition-all duration-200',
        notification.is_read
          ? 'bg-transparent hover:bg-gray-50 dark:hover:bg-gray-800/50'
          : 'bg-primary/5 dark:bg-primary/10 border-l-2 border-primary hover:bg-primary/10 dark:hover:bg-primary/15'
      )}
      data-testid="notification-item"
      data-unread={!notification.is_read}
    >
      {/* Icon */}
      <div className="flex-shrink-0 mt-0.5">
        <NotificationIcon type={notification.notification_type} />
      </div>

      {/* Main content area with title/description as link */}
      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between gap-2">
          {/* Title and message - only these are clickable */}
          {notification.action_url ? (
            <Link
              href={notification.action_url}
              className="flex-1 min-w-0 group"
              onClick={() => {
                // Mark as read when clicking the link
                if (!notification.is_read && onMarkRead) {
                  onMarkRead(notification.notification_id);
                }
              }}
            >
              {clickableContent}
            </Link>
          ) : (
            clickableContent
          )}

          {/* Action buttons - separate from link */}
          {!compact && (
            <div className="flex items-center gap-1 flex-shrink-0">
              {/* Mark as Read/Unread button */}
              {(onMarkRead || onMarkUnread) && (
                <Button
                  variant="ghost"
                  size="icon"
                  className={cn(
                    'h-7 w-7',
                    notification.is_read
                      ? 'text-gray-400 hover:text-blue-500'
                      : 'text-primary hover:text-primary/80'
                  )}
                  onClick={handleToggleRead}
                  aria-label={notification.is_read ? 'Mark as unread' : 'Mark as read'}
                  title={notification.is_read ? 'Mark as unread' : 'Mark as read'}
                >
                  {notification.is_read ? (
                    <Mail className="w-4 h-4" />
                  ) : (
                    <MailOpen className="w-4 h-4" />
                  )}
                </Button>
              )}

              {/* Delete button */}
              {onDelete && (
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-7 w-7 text-gray-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20"
                  onClick={handleDelete}
                  aria-label="Delete notification"
                  title="Delete notification"
                >
                  <Trash2 className="w-4 h-4" />
                </Button>
              )}
            </div>
          )}
        </div>

        {/* Timestamp */}
        <p className="text-xs text-gray-500 dark:text-gray-500 mt-1.5">
          {timeAgo}
        </p>
      </div>

      {/* Unread indicator dot */}
      {!notification.is_read && (
        <div className="flex-shrink-0 mt-2">
          <span className="inline-block w-2 h-2 rounded-full bg-primary" />
        </div>
      )}
    </div>
  );
}
