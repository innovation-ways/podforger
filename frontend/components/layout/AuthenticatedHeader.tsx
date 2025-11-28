'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Mic, Menu, X, ChevronDown, LogOut, Home, Plus, Bell, Calendar } from 'lucide-react';
import { NotificationBell } from '@/components/notifications/NotificationBell';
import { toast } from 'sonner';
import { useAuth, useLogout } from '@/lib/hooks/useAuth';
import { useAvatarInfo } from '@/lib/hooks/useUserProfile';
import { ThemeToggle } from '@/components/shared/ThemeToggle';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { cn } from '@/lib/utils';

interface AuthenticatedHeaderProps {
  className?: string;
}

export function AuthenticatedHeader({ className }: AuthenticatedHeaderProps) {
  const { user } = useAuth();
  const { data: avatarInfo } = useAvatarInfo();
  const { mutateAsync: logout } = useLogout();
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [avatarBlobUrl, setAvatarBlobUrl] = useState<string | null>(null);

  // Fetch avatar as blob with authentication
  useEffect(() => {
    let isMounted = true;
    let blobUrl: string | null = null;

    async function fetchAvatarBlob() {
      console.log('[Header Avatar] Starting fetch, avatarInfo:', {
        has_avatar: avatarInfo?.has_avatar,
        avatar_url: avatarInfo?.avatar_url,
        avatar_updated_date: avatarInfo?.avatar_updated_date
      });

      if (!avatarInfo?.has_avatar || !avatarInfo.avatar_url) {
        console.log('[Header Avatar] No avatar to fetch');
        if (blobUrl) URL.revokeObjectURL(blobUrl);
        setAvatarBlobUrl(null);
        return;
      }

      try {
        const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
        if (!token) {
          console.error('[Header Avatar] No auth token found');
          return;
        }

        const backendUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
        const url = `${backendUrl}${avatarInfo.avatar_url}?t=${avatarInfo.avatar_updated_date || ''}`;
        console.log('[Header Avatar] Fetching from URL:', url);

        const response = await fetch(url, {
          headers: { 'Authorization': `Bearer ${token}` },
          credentials: 'include'
        });

        console.log('[Header Avatar] Response status:', response.status, response.statusText);

        if (response.ok && isMounted) {
          const blob = await response.blob();
          console.log('[Header Avatar] Blob received, size:', blob.size, 'type:', blob.type);
          blobUrl = URL.createObjectURL(blob);
          console.log('[Header Avatar] Blob URL created:', blobUrl);
          setAvatarBlobUrl(blobUrl);
        }
      } catch (error) {
        console.error('[Header Avatar] Error:', error);
      }
    }

    fetchAvatarBlob();

    return () => {
      isMounted = false;
      if (blobUrl) {
        console.log('[Header Avatar] Cleaning up blob URL:', blobUrl);
        URL.revokeObjectURL(blobUrl);
      }
    };
  }, [avatarInfo?.has_avatar, avatarInfo?.avatar_url, avatarInfo?.avatar_updated_date]);

  const displayName = user?.first_name || user?.email?.split('@')[0] || 'User';
  const initials = user?.first_name
    ? user.first_name[0].toUpperCase()
    : user?.email?.[0].toUpperCase() || 'U';

  const handleLogout = async () => {
    try {
      await logout();
      toast.success('Logged out successfully');
    } catch {
      toast.error('Failed to log out');
    }
  };

  return (
    <header
      className={cn(
        'sticky top-0 z-50 bg-white/80 dark:bg-gray-900/80 backdrop-blur-md border-b border-gray-200 dark:border-gray-800',
        className
      )}
    >
      <nav className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
        {/* Logo */}
        <Link href="/dashboard" className="flex items-center gap-2">
          <Mic className="w-6 h-6 text-purple-600 dark:text-purple-400" />
          <span className="text-xl font-bold">PodForger</span>
        </Link>

        {/* Desktop Navigation */}
        <div className="hidden md:flex items-center gap-6">
          <Link
            href="/dashboard"
            className={cn(
              'flex items-center gap-2 text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
              pathname === '/dashboard' && 'text-purple-600 dark:text-purple-400'
            )}
          >
            <Home className="w-4 h-4" />
            <span>Home</span>
          </Link>
          <Link
            href="/dashboard/podcasts"
            className={cn(
              'flex items-center gap-2 text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
              pathname.startsWith('/dashboard/podcasts') &&
                'text-purple-600 dark:text-purple-400'
            )}
          >
            <Mic className="w-4 h-4" />
            <span>My Podcasts</span>
          </Link>
          <Link
            href="/dashboard/schedules"
            className={cn(
              'flex items-center gap-2 text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
              pathname === '/dashboard/schedules' &&
                'text-purple-600 dark:text-purple-400'
            )}
          >
            <Calendar className="w-4 h-4" />
            <span>Schedules</span>
          </Link>
          <Link
            href="/dashboard/podcasts/new"
            className={cn(
              'flex items-center gap-2 text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
              pathname === '/dashboard/podcasts/new' &&
                'text-purple-600 dark:text-purple-400'
            )}
          >
            <Plus className="w-4 h-4" />
            <span>Create Podcast</span>
          </Link>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-4">
          <NotificationBell className="hidden md:flex" />
          <ThemeToggle />

          {/* Profile Menu (Desktop) */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="ghost"
                size="sm"
                className="hidden md:flex items-center gap-2"
              >
                <Avatar className="w-8 h-8">
                  {avatarBlobUrl && (
                    <AvatarImage
                      src={avatarBlobUrl}
                      alt={displayName}
                      className="object-cover"
                    />
                  )}
                  <AvatarFallback className="bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400">
                    {initials}
                  </AvatarFallback>
                </Avatar>
                <span className="text-sm">{displayName}</span>
                <ChevronDown className="w-4 h-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuLabel>My Account</DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem asChild>
                <Link href="/dashboard/settings">Settings</Link>
              </DropdownMenuItem>
              <DropdownMenuItem asChild>
                <Link href="/dashboard/settings/billing">Billing</Link>
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={handleLogout}>
                <LogOut className="w-4 h-4 mr-2" />
                Log Out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>

          {/* Mobile Menu Button */}
          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label="Toggle menu"
          >
            {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </Button>
        </div>
      </nav>

      {/* Mobile Menu */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900">
          <div className="px-4 py-4 space-y-4">
            <Link
              href="/dashboard"
              className={cn(
                'flex items-center gap-2 text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
                pathname === '/dashboard' && 'text-purple-600 dark:text-purple-400'
              )}
              onClick={() => setMobileMenuOpen(false)}
            >
              <Home className="w-4 h-4" />
              <span>Home</span>
            </Link>
            <Link
              href="/dashboard/podcasts"
              className={cn(
                'flex items-center gap-2 text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
                pathname.startsWith('/dashboard/podcasts') &&
                  'text-purple-600 dark:text-purple-400'
              )}
              onClick={() => setMobileMenuOpen(false)}
            >
              <Mic className="w-4 h-4" />
              <span>My Podcasts</span>
            </Link>
            <Link
              href="/dashboard/schedules"
              className={cn(
                'flex items-center gap-2 text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
                pathname === '/dashboard/schedules' &&
                  'text-purple-600 dark:text-purple-400'
              )}
              onClick={() => setMobileMenuOpen(false)}
            >
              <Calendar className="w-4 h-4" />
              <span>Schedules</span>
            </Link>
            <Link
              href="/dashboard/podcasts/new"
              className={cn(
                'flex items-center gap-2 text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
                pathname === '/dashboard/podcasts/new' &&
                  'text-purple-600 dark:text-purple-400'
              )}
              onClick={() => setMobileMenuOpen(false)}
            >
              <Plus className="w-4 h-4" />
              <span>Create Podcast</span>
            </Link>
            <Link
              href="/dashboard/notifications"
              className={cn(
                'flex items-center gap-2 text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
                pathname === '/dashboard/notifications' &&
                  'text-purple-600 dark:text-purple-400'
              )}
              onClick={() => setMobileMenuOpen(false)}
            >
              <Bell className="w-4 h-4" />
              <span>Notifications</span>
            </Link>

            <div className="pt-4 border-t border-gray-200 dark:border-gray-800">
              <div className="flex items-center gap-3 mb-3">
                <Avatar className="w-10 h-10">
                  {avatarBlobUrl && (
                    <AvatarImage
                      src={avatarBlobUrl}
                      alt={displayName}
                      className="object-cover"
                    />
                  )}
                  <AvatarFallback className="bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400">
                    {initials}
                  </AvatarFallback>
                </Avatar>
                <div>
                  <div className="text-sm font-medium">{displayName}</div>
                  <div className="text-xs text-gray-600 dark:text-gray-400">{user?.email}</div>
                </div>
              </div>
              <Button variant="outline" className="w-full" onClick={handleLogout}>
                <LogOut className="w-4 h-4 mr-2" />
                Log Out
              </Button>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
