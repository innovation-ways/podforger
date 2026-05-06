'use client';

import { useAuth } from '@/lib/hooks/useAuth';
import { LoadingSpinner } from '@/components/shared/LoadingSpinner';

interface ProtectedRouteProps {
  children: React.ReactNode;
}

/**
 * Protected Route Component
 *
 * F071 FIX: Removed aggressive client-side redirect that was causing login loops.
 * Now trusts server-side middleware for authentication protection.
 *
 * Middleware already blocks unauthenticated users, so if this component renders,
 * the user IS authenticated. We just need to wait for the session to hydrate on
 * the client side before showing the UI.
 */
export function ProtectedRoute({ children }: ProtectedRouteProps) {
  const { isLoading } = useAuth();

  // Show loading spinner while session hydrates from the cookie
  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <LoadingSpinner />
      </div>
    );
  }

  // Session has hydrated, render the protected content
  // Note: If user wasn't authenticated, middleware would have redirected before this
  return <>{children}</>;
}
