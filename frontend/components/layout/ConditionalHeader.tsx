'use client';

import { usePathname } from 'next/navigation';
import { PublicHeader } from './PublicHeader';

export function ConditionalHeader() {
  const pathname = usePathname();

  // Hide header for admin routes (React-Admin has its own navigation)
  const isAdmin = pathname.startsWith('/admin');
  if (isAdmin) {
    return null;
  }

  // Hide header for auth routes (auth layout has its own header with logo)
  const isAuthRoute = pathname.startsWith('/login') ||
                      pathname.startsWith('/register') ||
                      pathname.startsWith('/reset-password') ||
                      pathname.startsWith('/auth');
  if (isAuthRoute) {
    return null;
  }

  // Hide header for dashboard and protected routes (Sidebar handles navigation)
  const isProtectedRoute = pathname.startsWith('/dashboard') ||
                          pathname.startsWith('/podcasts') ||
                          pathname.startsWith('/episodes');
  if (isProtectedRoute) {
    return null;
  }

  return <PublicHeader />;
}
