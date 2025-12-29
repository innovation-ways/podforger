/**
 * Next.js Middleware
 *
 * F070: NextAuth.js Migration
 *
 * Handles server-side authentication and route protection.
 * Unauthenticated users are redirected to the sign-in page.
 *
 * Public routes (no auth required):
 * - / (landing page)
 * - /login, /register
 * - /auth/* (NextAuth routes)
 * - /api/auth/* (NextAuth API routes)
 * - /privacy, /terms, /cookies (legal pages)
 *
 * Protected routes (auth required):
 * - /dashboard/* (including /dashboard/library)
 */

import { getToken } from 'next-auth/jwt';
import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

/**
 * Check if a path is public (no authentication required)
 */
function isPublicPath(pathname: string): boolean {
  // Public routes that don't require authentication (exact match)
  const publicPaths = [
    '/',
    '/login',
    '/register',
    '/auth/signin',
    '/auth/signout',
    '/auth/error',
    '/auth/reset-password',
    '/forgot-password',
    '/reset-password',
    '/verify-email',
    // Legal pages - must be publicly accessible
    '/privacy',
    '/terms',
    '/cookies',
    // Company pages - publicly accessible
    '/about',
    '/contact',
  ];

  if (publicPaths.includes(pathname)) {
    return true;
  }

  // Public path prefixes
  const publicPrefixes = [
    '/api/auth/', // NextAuth API routes - MUST be public
    '/api/auth', // Also match /api/auth without trailing slash
    '/api/test-auth', // Test auth endpoint (temporary debug)
    '/api/podcasts/', // Podcast cover image proxy - handles own auth
    '/api/casters/', // Caster voice samples - proxied via next.config.ts rewrites
    '/_next/', // Next.js internals
    '/favicon', // Favicon
    '/images/', // Public images
    '/assets/', // Public assets (logos, icons)
    '/api/public/', // Public API endpoints
    '/api/v1/public/', // Public API v1 endpoints (no auth required)
    // NOTE: /library removed - now requires authentication at /dashboard/library
  ];

  return publicPrefixes.some((prefix) => pathname.startsWith(prefix));
}

export async function middleware(req: NextRequest) {
  const { pathname } = req.nextUrl;

  // Allow public routes without any auth check
  if (isPublicPath(pathname)) {
    return NextResponse.next();
  }

  // Get the token using NextAuth's getToken
  const token = await getToken({
    req,
    secret: process.env.NEXTAUTH_SECRET,
  });

  console.log('[Middleware]', pathname, 'token:', token ? `exists (role: ${token.role})` : 'null');

  // If no token and trying to access protected route, redirect to signin
  if (!token) {
    console.log('[Middleware] No token, redirecting to signin');
    const signInUrl = new URL('/auth/signin', req.url);
    signInUrl.searchParams.set('callbackUrl', pathname);
    return NextResponse.redirect(signInUrl);
  }

  // Check for admin routes - require admin role
  const isAdminRoute = pathname.startsWith('/admin');
  if (isAdminRoute && token.role !== 'admin' && token.role !== 'superadmin') {
    console.log('[Middleware] Admin route but no admin role, redirecting to dashboard');
    return NextResponse.redirect(new URL('/dashboard', req.url));
  }

  console.log('[Middleware] Allowing access to', pathname);
  return NextResponse.next();
}

/**
 * Matcher Configuration
 *
 * Defines which routes the middleware should run on.
 * Excludes static files and images for performance.
 */
export const config = {
  matcher: [
    /*
     * Match all request paths except:
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     * - public folder static assets
     */
    '/((?!_next/static|_next/image|favicon.ico|public/).*)',
  ],
};
