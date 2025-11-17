'use client';

import { useEffect, useCallback } from 'react';
import { usePathname } from 'next/navigation';

/**
 * Hook to guard navigation when there are unsaved changes
 *
 * Note: This provides browser-level protection (beforeunload) but Next.js App Router
 * doesn't provide a built-in way to block client-side navigation.
 * The parent component should handle showing confirmation dialogs before navigation.
 *
 * @param hasUnsavedChanges - Whether there are unsaved changes
 * @param message - Optional custom message
 */
export function useNavigationGuard(
  hasUnsavedChanges: boolean,
  message: string = 'You have unsaved changes. Are you sure you want to leave?'
) {
  const pathname = usePathname();

  // Warn on browser close/refresh
  useEffect(() => {
    const handleBeforeUnload = (e: BeforeUnloadEvent) => {
      if (hasUnsavedChanges) {
        e.preventDefault();
        e.returnValue = message;
        return message;
      }
    };

    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [hasUnsavedChanges, message]);

  // Track pathname changes to detect navigation
  const lastPathname = useCallback(() => pathname, [pathname]);

  return { lastPathname };
}
