'use client';

import { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Home, Mic, Plus, Library, Settings, ChevronLeft, ChevronRight, User as UserIcon } from 'lucide-react';
import { toast } from 'sonner';
import { cn } from '@/lib/utils';
import { useAuth } from '@/lib/hooks/useAuth';
import { useAvatarInfo } from '@/lib/hooks/useUserProfile';
import Image from 'next/image';

interface SidebarProps {
  className?: string;
}

interface NavItem {
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  disabled?: boolean;
  onClick?: (e: React.MouseEvent) => void;
}

const NAV_ITEMS: NavItem[] = [
  {
    href: '/dashboard',
    icon: Home,
    label: 'Home',
  },
  {
    href: '/dashboard/podcasts',
    icon: Mic,
    label: 'My Podcasts',
  },
  {
    href: '/dashboard/podcasts/new',
    icon: Plus,
    label: 'Create Podcast',
  },
  {
    href: '#',
    icon: Library,
    label: 'Library',
    disabled: true,
    onClick: (e) => {
      e.preventDefault();
      toast.info('Podcast Library coming soon!');
    },
  },
  {
    href: '/dashboard/settings',
    icon: Settings,
    label: 'Settings',
  },
];

export function Sidebar({ className }: SidebarProps) {
  const pathname = usePathname();
  const { user } = useAuth();
  const { data: avatarInfo } = useAvatarInfo();

  // Load collapsed state from localStorage during initialization
  const [collapsed, setCollapsed] = useState(() => {
    if (typeof window === 'undefined') return false;
    const savedState = localStorage.getItem('sidebar-collapsed');
    return savedState === 'true';
  });

  // Save collapsed state to localStorage
  const toggleCollapsed = () => {
    const newState = !collapsed;
    setCollapsed(newState);
    localStorage.setItem('sidebar-collapsed', String(newState));
  };

  // Construct full avatar URL with cache busting using avatar_updated_date
  const backendUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
  const avatarUrl = avatarInfo?.has_avatar && avatarInfo.avatar_url
    ? `${backendUrl}${avatarInfo.avatar_url}?t=${avatarInfo.avatar_updated_date || ''}`
    : null;
  const displayName = user?.first_name || user?.email?.split('@')[0] || 'User';

  return (
    <aside
      data-testid="sidebar"
      className={cn(
        'fixed left-0 top-16 bottom-0 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 transition-all duration-300 hidden lg:block',
        collapsed ? 'w-16' : 'w-64',
        className
      )}
    >
      <div className="h-full flex flex-col relative">
        {/* Collapse/Expand Toggle Button */}
        <button
          onClick={toggleCollapsed}
          className="absolute -right-3 top-20 z-10 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-full p-1 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? (
            <ChevronRight className="w-4 h-4 text-slate-700 dark:text-white" />
          ) : (
            <ChevronLeft className="w-4 h-4 text-slate-700 dark:text-white" />
          )}
        </button>

        {/* Navigation Links */}
        <nav className="flex-1 px-3 py-6">
          <ul className="space-y-2">
            {NAV_ITEMS.map((item) => {
              const isActive =
                pathname === item.href ||
                (item.href !== '/' &&
                  item.href !== '#' &&
                  pathname.startsWith(item.href));
              const Icon = item.icon;

              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    className={cn(
                      'flex items-center gap-3 px-3 py-2 rounded-lg transition-colors',
                      isActive
                        ? 'bg-purple-600 dark:bg-purple-700 text-white'
                        : 'text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800',
                      item.disabled && 'opacity-50 cursor-not-allowed',
                      collapsed && 'justify-center'
                    )}
                    aria-current={isActive ? 'page' : undefined}
                    title={collapsed ? item.label : undefined}
                    onClick={(e) => {
                      if (item.disabled && item.onClick) {
                        item.onClick(e);
                      }
                    }}
                  >
                    <Icon className="w-5 h-5 shrink-0" />
                    {!collapsed && <span className="text-sm font-medium">{item.label}</span>}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>

        {/* User Profile Section */}
        <div className="px-3 py-4 border-t border-slate-200 dark:border-slate-800">
          <Link
            href="/dashboard/settings"
            className={cn(
              'flex items-center gap-3 px-3 py-2 rounded-lg transition-colors hover:bg-slate-100 dark:hover:bg-slate-800',
              collapsed && 'justify-center'
            )}
            title={collapsed ? displayName : undefined}
          >
            {/* Avatar */}
            <div className="relative w-8 h-8 rounded-full overflow-hidden bg-slate-200 dark:bg-slate-700 flex items-center justify-center shrink-0">
              {avatarUrl ? (
                <Image
                  src={avatarUrl}
                  alt={displayName}
                  fill
                  className="object-cover"
                  unoptimized={true}
                />
              ) : (
                <UserIcon className="w-4 h-4 text-slate-600 dark:text-slate-400" />
              )}
            </div>

            {/* User Name */}
            {!collapsed && (
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-slate-900 dark:text-white truncate">
                  {displayName}
                </p>
                <p className="text-xs text-slate-600 dark:text-slate-400 truncate">
                  {user?.email}
                </p>
              </div>
            )}
          </Link>
        </div>
      </div>
    </aside>
  );
}
