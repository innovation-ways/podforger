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
 */
export function ThemeSynchronizer() {
  const { setTheme } = useTheme();
  const { isAuthenticated } = useAuth();
  const { data: preferences } = useUserPreferences();
  const pathname = usePathname();

  // Sync theme from backend when user is authenticated and preferences are loaded
  // BUT skip syncing on settings page to allow theme preview
  useEffect(() => {
    const isSettingsPage = pathname === '/dashboard/settings';

    if (isAuthenticated && preferences?.theme && !isSettingsPage) {
      setTheme(preferences.theme);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAuthenticated, preferences?.theme, pathname]);

  return null; // This component doesn't render anything
}
