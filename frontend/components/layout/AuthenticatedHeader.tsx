'use client';

import { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Mic, Menu, X, ChevronDown, LogOut, User as UserIcon } from 'lucide-react';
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

  const avatarUrl = avatarInfo?.has_avatar ? avatarInfo.avatar_url : null;
  const displayName = user?.first_name || user?.email?.split('@')[0] || 'User';
  const initials = user?.first_name
    ? user.first_name[0].toUpperCase()
    : user?.email?.[0].toUpperCase() || 'U';

  const handleLibraryClick = (e: React.MouseEvent) => {
    e.preventDefault();
    toast.info('Podcast Library coming soon!');
  };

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
              'text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
              pathname === '/dashboard' && 'text-purple-600 dark:text-purple-400'
            )}
          >
            Dashboard
          </Link>
          <Link
            href="/dashboard/podcasts"
            className={cn(
              'text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
              pathname.startsWith('/dashboard/podcasts') &&
                'text-purple-600 dark:text-purple-400'
            )}
          >
            My Podcasts
          </Link>
          <Link
            href="#"
            onClick={handleLibraryClick}
            className="text-sm font-medium text-gray-400 dark:text-gray-600 cursor-not-allowed"
          >
            Library <span className="text-xs">(Coming Soon)</span>
          </Link>
          <Link
            href="/dashboard/settings"
            className={cn(
              'text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
              pathname.startsWith('/dashboard/settings') &&
                'text-purple-600 dark:text-purple-400'
            )}
          >
            Settings
          </Link>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-4">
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
                  {avatarUrl && <AvatarImage src={avatarUrl} alt={displayName} />}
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
                'block text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
                pathname === '/dashboard' && 'text-purple-600 dark:text-purple-400'
              )}
              onClick={() => setMobileMenuOpen(false)}
            >
              Dashboard
            </Link>
            <Link
              href="/dashboard/podcasts"
              className={cn(
                'block text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
                pathname.startsWith('/dashboard/podcasts') &&
                  'text-purple-600 dark:text-purple-400'
              )}
              onClick={() => setMobileMenuOpen(false)}
            >
              My Podcasts
            </Link>
            <button
              onClick={(e) => {
                handleLibraryClick(e);
                setMobileMenuOpen(false);
              }}
              className="block w-full text-left text-sm font-medium text-gray-400 dark:text-gray-600"
            >
              Library (Coming Soon)
            </button>
            <Link
              href="/dashboard/settings"
              className={cn(
                'block text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400 transition-colors',
                pathname.startsWith('/dashboard/settings') &&
                  'text-purple-600 dark:text-purple-400'
              )}
              onClick={() => setMobileMenuOpen(false)}
            >
              Settings
            </Link>

            <div className="pt-4 border-t border-gray-200 dark:border-gray-800">
              <div className="flex items-center gap-3 mb-3">
                <Avatar className="w-10 h-10">
                  {avatarUrl && <AvatarImage src={avatarUrl} alt={displayName} />}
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
