'use client';

import { useEffect } from 'react';
import { useTheme } from 'next-themes';
import { useAuth } from '@/lib/hooks/useAuth';
import { useUserPreferences } from '@/lib/hooks/useUserProfile';

/**
 * ThemeSynchronizer
 *
 * Synchronizes the user's theme preference from the backend with next-themes.
 * This ensures the user's saved theme is applied across all pages on login.
 */
export function ThemeSynchronizer() {
  const { setTheme } = useTheme();
  const { isAuthenticated } = useAuth();
  const { data: preferences } = useUserPreferences();

  // Sync theme from backend when user is authenticated and preferences are loaded
  useEffect(() => {
    if (isAuthenticated && preferences?.theme) {
      setTheme(preferences.theme);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAuthenticated, preferences?.theme]);

  return null; // This component doesn't render anything
}
