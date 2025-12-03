'use client';

import { useEffect } from 'react';
import { useTheme } from 'next-themes';
import { usePathname } from 'next/navigation';
import { useAuth } from '@/lib/hooks/useAuth';
import { useUserPreferences } from '@/lib/hooks/useUserProfile';

/**
 * ThemeSynchronizer
 *
 * Synchronizes the user's theme preference from the backend with next-themes.
 * This ensures the user's saved theme is applied across all pages on login.
 *
 * Note: Disabled on settings page to allow theme preview without saving.
 * Also disabled on auth pages to prevent API calls that would fail without auth.
 */
export function ThemeSynchronizer() {
  const { setTheme } = useTheme();
  const { isAuthenticated } = useAuth();
  const pathname = usePathname();

  // Don't fetch preferences on auth pages - user isn't logged in yet
  const isAuthPage = pathname.startsWith('/auth/') ||
                     pathname === '/login' ||
                     pathname === '/register' ||
                     pathname === '/reset-password' ||
                     pathname === '/forgot-password' ||
                     pathname === '/';

  // Only fetch preferences when authenticated AND not on auth pages
  const shouldFetchPreferences = isAuthenticated && !isAuthPage;
  const { data: preferences } = useUserPreferences(shouldFetchPreferences);

  // Sync theme from backend when user is authenticated and preferences are loaded
  // BUT skip syncing on settings page to allow theme preview
  useEffect(() => {
    const isSettingsPage = pathname === '/dashboard/settings';

    if (isAuthenticated && preferences?.theme && !isSettingsPage && !isAuthPage) {
      setTheme(preferences.theme);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAuthenticated, preferences?.theme, pathname, isAuthPage]);

  return null; // This component doesn't render anything
}
