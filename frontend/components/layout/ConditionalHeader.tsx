'use client';

import { usePathname } from 'next/navigation';
import { PublicHeader } from './PublicHeader';
import { AuthenticatedHeader } from './AuthenticatedHeader';

export function ConditionalHeader() {
  const pathname = usePathname();

  // Hide header for admin routes (React-Admin has its own navigation)
  const isAdmin = pathname.startsWith('/admin');
  if (isAdmin) {
    return null;
  }

  // Show AuthenticatedHeader for dashboard and protected routes
  const isProtectedRoute = pathname.startsWith('/dashboard') ||
                          pathname.startsWith('/podcasts') ||
                          pathname.startsWith('/episodes');
  if (isProtectedRoute) {
    return <AuthenticatedHeader />;
  }

  return <PublicHeader />;
}
