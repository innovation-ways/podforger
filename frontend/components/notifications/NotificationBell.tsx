'use client';

import { Bell } from 'lucide-react';
import Link from 'next/link';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { NotificationList } from './NotificationList';
import { useUnreadNotificationCount } from '@/lib/hooks/useNotifications';
import { cn } from '@/lib/utils';
import { useState } from 'react';

interface NotificationBellProps {
  className?: string;
}

/**
 * Notification bell icon with unread count badge and dropdown
 */
export function NotificationBell({ className }: NotificationBellProps) {
  const [open, setOpen] = useState(false);
  const { data, isLoading } = useUnreadNotificationCount(true);

  const unreadCount = data?.unread_count || 0;
  const hasUnread = unreadCount > 0;

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          className={cn('relative', className)}
          data-testid="notification-bell"
          aria-label={
            hasUnread
              ? `${unreadCount} unread notification${unreadCount > 1 ? 's' : ''}`
              : 'Notifications'
          }
        >
          <Bell className="h-5 w-5" />
          {hasUnread && !isLoading && (
            <Badge
              variant="destructive"
              className="absolute -top-1 -right-1 h-5 min-w-[20px] flex items-center justify-center p-0 text-xs"
              data-testid="unread-count"
            >
              {unreadCount > 99 ? '99+' : unreadCount}
            </Badge>
          )}
        </Button>
      </PopoverTrigger>
      <PopoverContent
        className="w-80 p-0"
        align="end"
        sideOffset={8}
      >
        <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200 dark:border-gray-700">
          <h3 className="font-semibold text-sm">Notifications</h3>
          {hasUnread && (
            <span className="text-xs text-gray-500 dark:text-gray-400">
              {unreadCount} unread
            </span>
          )}
        </div>

        <NotificationList
          params={{ limit: 5 }}
          maxHeight="320px"
          compact={true}
          showMarkAllRead={true}
          onNotificationClick={() => setOpen(false)}
        />

        <div className="px-3 py-2 border-t border-gray-200 dark:border-gray-700">
          <Link
            href="/dashboard/notifications"
            className="block w-full text-center text-sm text-purple-600 dark:text-purple-400 hover:underline"
            onClick={() => setOpen(false)}
          >
            View all notifications
          </Link>
        </div>
      </PopoverContent>
    </Popover>
  );
}
