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
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import type { NotificationRead } from '@/lib/api/notifications';

interface NotificationItemProps {
  notification: NotificationRead;
  onMarkRead?: (id: number) => void;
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
 */
export function NotificationItem({
  notification,
  onMarkRead,
  onDelete,
  compact = false,
}: NotificationItemProps) {
  const timeAgo = notification.created_date
    ? formatDistanceToNow(new Date(notification.created_date), { addSuffix: true })
    : '';

  const handleClick = () => {
    if (!notification.is_read && onMarkRead) {
      onMarkRead(notification.notification_id);
    }
  };

  const content = (
    <div
      className={cn(
        'flex items-start gap-3 p-3 rounded-lg transition-all duration-300',
        notification.is_read
          ? 'bg-transparent'
          : 'bg-primary/5 dark:bg-primary/10 border-l-2 border-primary',
        notification.action_url && 'cursor-pointer hover:bg-primary/10 dark:hover:bg-primary/15 hover:shadow-md dark:hover:shadow-[0_4px_20px_rgba(29,185,84,0.1)]'
      )}
      onClick={handleClick}
    >
      <div className="flex-shrink-0 mt-0.5">
        <NotificationIcon type={notification.notification_type} />
      </div>

      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between gap-2">
          <h4
            className={cn(
              'text-sm font-medium truncate',
              notification.is_read
                ? 'text-gray-700 dark:text-gray-300'
                : 'text-gray-900 dark:text-white'
            )}
          >
            {notification.title}
          </h4>
          {!compact && onDelete && (
            <Button
              variant="ghost"
              size="icon"
              className="h-6 w-6 flex-shrink-0 text-gray-400 hover:text-red-500"
              onClick={(e) => {
                e.stopPropagation();
                onDelete(notification.notification_id);
              }}
              aria-label="Delete notification"
            >
              <Trash2 className="w-4 h-4" />
            </Button>
          )}
        </div>

        {!compact && (
          <p className="text-sm text-gray-600 dark:text-gray-400 mt-0.5 line-clamp-2">
            {notification.message}
          </p>
        )}

        <p className="text-xs text-gray-500 dark:text-gray-500 mt-1">
          {timeAgo}
        </p>
      </div>

      {!notification.is_read && (
        <div className="flex-shrink-0 mt-2">
          <span className="inline-block w-2 h-2 rounded-full bg-primary animate-pulse" />
        </div>
      )}
    </div>
  );

  if (notification.action_url) {
    return (
      <Link href={notification.action_url} className="block">
        {content}
      </Link>
    );
  }

  return content;
}
