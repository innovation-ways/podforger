/**
 * Authentication Providers
 *
 * F070: NextAuth.js Migration
 *
 * Wraps the application with NextAuth.js SessionProvider for
 * client-side session access via useSession() hook.
 */

'use client';

import { SessionProvider } from 'next-auth/react';
import { ReactNode } from 'react';

interface AuthProvidersProps {
  children: ReactNode;
}

/**
 * AuthProviders Component
 *
 * Provides NextAuth.js session context to all child components.
 *
 * Features:
 * - Session refetch every 5 minutes for token freshness
 * - Session refetch when window regains focus
 *
 * @param children - Child components that need session access
 */
export function AuthProviders({ children }: AuthProvidersProps) {
  return (
    <SessionProvider
      // Refetch session every 5 minutes to keep it fresh
      refetchInterval={5 * 60}
      // Refetch when window regains focus (user returns to tab)
      refetchOnWindowFocus={true}
    >
      {children}
    </SessionProvider>
  );
}
