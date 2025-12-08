'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import Image from 'next/image';
import {
  Home,
  Mic,
  Plus,
  Library,
  Calendar,
  ChevronLeft,
  ChevronRight,
  User as UserIcon,
  Headphones,
  TrendingUp,
  LogOut,
  MessageSquare,
} from 'lucide-react';
import { toast } from 'sonner';
import { cn } from '@/lib/utils';
import { useAuth, useLogout } from '@/lib/hooks/useAuth';
import { useAvatarInfo } from '@/lib/hooks/useUserProfile';
import { useMonthlyStats } from '@/lib/hooks/useMonthlyStats';
import { useUnreadCount } from '@/lib/hooks/useSubscriptions';
import { FeedbackButton } from '@/components/feedback';

interface SidebarProps {
  className?: string;
}

interface NavItem {
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  disabled?: boolean;
  onClick?: (e: React.MouseEvent) => void;
  /** Show red notification dot (8px) */
  hasNotification?: boolean;
}

const MAIN_NAV_ITEMS: NavItem[] = [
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
    href: '/dashboard/schedules',
    icon: Calendar,
    label: 'Schedules',
  },
];

const SECONDARY_NAV_ITEMS: NavItem[] = [
  {
    href: '/dashboard/podcasts/new',
    icon: Plus,
    label: 'Create Podcast',
  },
  {
    href: '/dashboard/library',
    icon: Library,
    label: 'Library',
  },
];

// Bottom nav items removed - user profile section handles settings navigation

export function Sidebar({ className }: SidebarProps) {
  const pathname = usePathname();
  const { user } = useAuth();
  const { data: avatarInfo } = useAvatarInfo();
  const { data: monthlyStats, isLoading: statsLoading } = useMonthlyStats();
  const { data: unreadData } = useUnreadCount();
  const unreadCount = unreadData?.unreadCount ?? 0;
  const logout = useLogout();
  const [avatarBlobUrl, setAvatarBlobUrl] = useState<string | null>(null);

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

  // Fetch avatar as blob with authentication (required because avatar endpoint needs auth)
  // F070: Authentication is handled via httpOnly session cookies
  useEffect(() => {
    let isMounted = true;
    let blobUrl: string | null = null;

    async function fetchAvatarBlob() {
      if (!avatarInfo?.has_avatar || !avatarInfo.avatar_url) {
        if (blobUrl) {
          URL.revokeObjectURL(blobUrl);
        }
        setAvatarBlobUrl(null);
        return;
      }

      try {
        const backendUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
        const url = `${backendUrl}${avatarInfo.avatar_url}?t=${avatarInfo.avatar_updated_date || ''}`;

        // Authentication is handled via httpOnly session cookie (F070)
        const response = await fetch(url, {
          credentials: 'include', // Send httpOnly session cookie
        });

        if (!response.ok) {
          return;
        }

        const blob = await response.blob();

        if (isMounted) {
          blobUrl = URL.createObjectURL(blob);
          setAvatarBlobUrl(blobUrl);
        }
      } catch (error) {
        console.error('[Sidebar Avatar] Error fetching avatar:', error);
      }
    }

    fetchAvatarBlob();

    // Cleanup: revoke blob URL when component unmounts or avatar changes
    return () => {
      isMounted = false;
      if (blobUrl) {
        URL.revokeObjectURL(blobUrl);
      }
    };
  }, [avatarInfo?.has_avatar, avatarInfo?.avatar_url, avatarInfo?.avatar_updated_date]);

  const displayName = user?.firstName || user?.email?.split('@')[0] || 'User';

  return (
    <aside
      data-testid="sidebar"
      className={cn(
        'fixed left-0 top-0 bottom-0 z-40',
        'bg-sidebar border-r border-sidebar-border',
        'transition-all duration-300 ease-out',
        'hidden lg:flex flex-col',
        collapsed ? 'w-[72px]' : 'w-[280px]',
        className
      )}
    >
      {/* Logo Header */}
      <div className={cn(
        "h-16 flex items-center border-b border-sidebar-border px-4",
        collapsed && "justify-center"
      )}>
        <Link href="/dashboard" className="flex items-center gap-3 group">
          <div className="w-9 h-9 rounded-lg bg-primary flex items-center justify-center transition-all duration-300 group-hover:scale-105">
            <Headphones className="w-5 h-5 text-primary-foreground" />
          </div>
          {!collapsed && (
            <span className="text-lg font-semibold" style={{ fontFamily: 'var(--font-clash)' }}>
              PodForger
            </span>
          )}
        </Link>
      </div>

      {/* Main Navigation */}
      <nav className="flex-1 overflow-y-auto py-4">
        {/* Primary Nav Section */}
        <div className="px-3 mb-4">
          <ul className="space-y-1">
            {MAIN_NAV_ITEMS.map((item) => (
              <NavItem
                key={item.href}
                item={item}
                pathname={pathname}
                collapsed={collapsed}
              />
            ))}
          </ul>
        </div>

        {/* Divider */}
        <div className={cn(
          "mx-3 border-t border-sidebar-border mb-4",
          collapsed && "mx-4"
        )} />

        {/* Secondary Nav Section */}
        <div className="px-3 mb-4">
          {!collapsed && (
            <span className="text-[10px] font-medium text-muted-foreground uppercase tracking-wider px-3 mb-2 block">
              Create
            </span>
          )}
          <ul className="space-y-1">
            {SECONDARY_NAV_ITEMS.map((item) => (
              <NavItem
                key={item.href}
                item={{
                  ...item,
                  // Add red dot notification to Library when there are unread episodes
                  hasNotification: item.href === '/dashboard/library' && unreadCount > 0,
                }}
                pathname={pathname}
                collapsed={collapsed}
              />
            ))}
          </ul>
        </div>

        {/* Quick Stats - Only when expanded */}
        {!collapsed && (
          <div className="px-3 mb-4">
            <div className="p-4 rounded-xl glass">
              <div className="flex items-center gap-2 mb-3">
                <TrendingUp className="w-4 h-4 text-primary" />
                <span className="text-xs font-medium">This Month</span>
              </div>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">Podcasts</span>
                  <span className="font-medium">
                    {statsLoading ? '...' : (monthlyStats?.activePodcasts ?? 0)}
                  </span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">Episodes</span>
                  <span className="font-medium">
                    {statsLoading ? '...' : (monthlyStats?.episodesCount ?? 0)}
                  </span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">Minutes</span>
                  <span className="font-medium">
                    {statsLoading ? '...' : (monthlyStats?.totalMinutes ?? 0)}
                  </span>
                </div>
              </div>
            </div>
          </div>
        )}
      </nav>

      {/* Bottom Section */}
      <div className="mt-auto">
        {/* User Profile */}
        <div className={cn(
          "border-t border-sidebar-border p-3",
        )}>
          <Link
            href="/dashboard/settings"
            className={cn(
              'flex items-center gap-3 p-2 rounded-xl',
              'transition-all duration-200',
              'hover:bg-sidebar-accent',
              collapsed && 'justify-center'
            )}
            title={collapsed ? displayName : undefined}
          >
            {/* Avatar */}
            <div className="relative w-9 h-9 rounded-full overflow-hidden bg-sidebar-accent flex items-center justify-center shrink-0">
              {avatarBlobUrl ? (
                <Image
                  src={avatarBlobUrl}
                  alt={displayName}
                  fill
                  className="object-cover"
                  unoptimized={true}
                />
              ) : (
                <UserIcon className="w-4 h-4 text-muted-foreground" />
              )}
            </div>

            {/* User Info */}
            {!collapsed && (
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">
                  {displayName}
                </p>
                <p className="text-xs text-muted-foreground truncate">
                  {user?.email}
                </p>
              </div>
            )}
          </Link>
        </div>

        {/* Feedback Button */}
        <div className={cn(
          "px-3 pb-2",
          collapsed && "px-2"
        )}>
          <FeedbackButton
            variant="ghost"
            size={collapsed ? "icon" : "default"}
            className={cn(
              'w-full justify-start gap-3 px-3 py-2.5',
              'text-muted-foreground hover:text-foreground hover:bg-sidebar-accent',
              collapsed && 'justify-center px-2'
            )}
          >
            <MessageSquare className="w-5 h-5 shrink-0" />
            {!collapsed && (
              <span className="text-sm font-medium">Send Feedback</span>
            )}
          </FeedbackButton>
        </div>

        {/* Logout Button */}
        <div className={cn(
          "px-3 pb-2",
          collapsed && "px-2"
        )}>
          <button
            onClick={() => logout.mutate()}
            disabled={logout.isPending}
            className={cn(
              'w-full flex items-center gap-3 px-3 py-2.5 rounded-lg',
              'transition-all duration-200',
              'text-muted-foreground hover:text-red-500 hover:bg-red-500/10',
              collapsed && 'justify-center px-2',
              logout.isPending && 'opacity-50 cursor-not-allowed'
            )}
            aria-label="Log out"
            title={collapsed ? 'Log out' : undefined}
            data-testid="sidebar-logout-button"
          >
            <LogOut className="w-5 h-5 shrink-0" />
            {!collapsed && (
              <span className="text-sm font-medium">
                {logout.isPending ? 'Logging out...' : 'Log out'}
              </span>
            )}
          </button>
        </div>

        {/* Collapse Toggle */}
        <div className={cn(
          "border-t border-sidebar-border p-2",
          collapsed ? "flex justify-center" : "flex justify-end px-3"
        )}>
          <button
            onClick={toggleCollapsed}
            className={cn(
              "p-2 rounded-lg transition-all duration-200",
              "text-muted-foreground hover:text-foreground",
              "hover:bg-sidebar-accent"
            )}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? (
              <ChevronRight className="w-4 h-4" />
            ) : (
              <ChevronLeft className="w-4 h-4" />
            )}
          </button>
        </div>
      </div>
    </aside>
  );
}

interface NavItemProps {
  item: NavItem;
  pathname: string;
  collapsed: boolean;
}

function NavItem({ item, pathname, collapsed }: NavItemProps) {
  // For exact matches (like /dashboard), only highlight when pathname exactly matches
  // For other routes, also match child paths (e.g., /dashboard/podcasts/123 matches /dashboard/podcasts)
  const isExactMatchOnly = item.href === '/' || item.href === '#' || item.href === '/dashboard';
  const isActive = isExactMatchOnly
    ? pathname === item.href
    : pathname === item.href || pathname.startsWith(item.href + '/');

  const Icon = item.icon;

  return (
    <li>
      <Link
        href={item.href}
        className={cn(
          'relative flex items-center gap-3 px-3 py-2.5 rounded-lg',
          'transition-all duration-200',
          'group',
          isActive
            ? 'bg-sidebar-accent text-sidebar-primary'
            : 'text-muted-foreground hover:text-foreground hover:bg-sidebar-accent/50',
          item.disabled && 'opacity-50 cursor-not-allowed',
          collapsed && 'justify-center px-2'
        )}
        aria-current={isActive ? 'page' : undefined}
        title={collapsed ? item.label : undefined}
        onClick={(e) => {
          if (item.disabled && item.onClick) {
            item.onClick(e);
          }
        }}
      >
        {/* Active Indicator */}
        {isActive && (
          <div className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-primary rounded-r-full" />
        )}

        {/* Icon with notification dot */}
        <div className="relative">
          <Icon className={cn(
            "w-5 h-5 shrink-0 transition-transform duration-200",
            !collapsed && "group-hover:scale-110"
          )} />
          {/* Red notification dot (8px as per spec) */}
          {item.hasNotification && (
            <span
              className="absolute -top-1 -right-1 h-2 w-2 rounded-full bg-red-500"
              aria-label="New episodes available"
            />
          )}
        </div>

        {!collapsed && (
          <span className="text-sm font-medium">
            {item.label}
          </span>
        )}
      </Link>
    </li>
  );
}
