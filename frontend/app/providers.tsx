/**
 * Application Providers
 *
 * F070: NextAuth.js Migration
 * F107: Episode Generation Progress Feedback
 *
 * Wraps the application with:
 * - NextAuth.js SessionProvider for client-side session access
 * - EpisodeGenerationProvider for tracking manual episode generation progress
 */

'use client';

import { SessionProvider } from 'next-auth/react';
import { ReactNode } from 'react';
import { EpisodeGenerationProvider } from '@/lib/contexts/EpisodeGenerationContext';

interface AuthProvidersProps {
  children: ReactNode;
}

/**
 * AuthProviders Component
 *
 * Provides NextAuth.js session context and episode generation tracking
 * to all child components.
 *
 * Features:
 * - Session refetch every 5 minutes for token freshness
 * - Session refetch when window regains focus
 * - Episode generation progress tracking with sessionStorage persistence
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
      <EpisodeGenerationProvider>{children}</EpisodeGenerationProvider>
    </SessionProvider>
  );
}
