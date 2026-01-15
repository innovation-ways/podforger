/**
 * Next.js Middleware
 *
 * F070: NextAuth.js Migration
 * Security Headers: HIGH priority security fix
 *
 * Handles server-side authentication and route protection.
 * Applies security headers to ALL responses.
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
 *
 * Security headers applied to all responses:
 * - X-Content-Type-Options: Prevents MIME sniffing
 * - X-Frame-Options: Prevents clickjacking
 * - X-XSS-Protection: Legacy XSS protection
 * - Referrer-Policy: Controls referrer information
 * - Permissions-Policy: Restricts browser features
 * - Content-Security-Policy: Controls resource loading
 */

import { getToken } from 'next-auth/jwt';
import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

// =============================================================================
// Security Headers Configuration
// =============================================================================

const isDev = process.env.NODE_ENV === 'development';
const isTest = process.env.NODE_ENV === 'test' || process.env.PLAYWRIGHT === 'true' || process.env.E2E_TEST === 'true';

/**
 * Static security headers applied to all responses
 */
const securityHeaders: Record<string, string> = {
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'X-XSS-Protection': '1; mode=block',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=(), interest-cohort=()',
};

/**
 * Content Security Policy directives
 * Configurable via environment variables for different environments
 */
function buildCSPDirectives(): Record<string, string[]> {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

  // Extract origin for CSP (CSP connect-src only supports origins, not paths)
  // e.g., 'http://localhost:8000/api/v1' -> 'http://localhost:8000'
  let apiOrigin: string;
  try {
    apiOrigin = new URL(apiUrl).origin;
  } catch (e) {
    // Fallback if URL parsing fails
    apiOrigin = 'http://localhost:8000';
  }

  // Parse additional CSP sources from environment
  const extraConnectSrc = process.env.CSP_EXTRA_CONNECT_SRC?.split(',').filter(Boolean) || [];
  const extraScriptSrc = process.env.CSP_EXTRA_SCRIPT_SRC?.split(',').filter(Boolean) || [];

  const directives: Record<string, string[]> = {
    'default-src': ["'self'"],
    'script-src': [
      "'self'",
      "'unsafe-inline'", // Required for Next.js inline scripts
      ...(isDev ? ["'unsafe-eval'"] : []), // Required for Next.js dev hot reload
      'https://js.stripe.com', // Stripe.js
      ...extraScriptSrc,
    ],
    'style-src': [
      "'self'",
      "'unsafe-inline'", // Required for Tailwind CSS and styled-jsx
      'https://api.fontshare.com', // Allow Fontshare stylesheets
    ],
    'img-src': [
      "'self'",
      'data:',
      'blob:',
      'https:', // Allow external images (podcast covers, avatars)
    ],
    'font-src': [
      "'self'",
      'https://api.fontshare.com', // Allow Fontshare stylesheets
      'https://cdn.fontshare.com',  // Allow Fontshare font files (.woff2, .woff, .ttf)
    ],
    'connect-src': [
      "'self'",
      apiOrigin, // Use origin only (not path) for CSP compatibility
      'https://api.stripe.com',
      'https://checkout.stripe.com',
      ...(isDev ? ['ws://localhost:3000', 'ws://localhost:3001'] : []), // WebSocket for HMR in dev
      ...(isTest || isDev ? ['http://localhost:8000', 'http://localhost:3000'] : []), // Explicit localhost for E2E tests
      ...extraConnectSrc,
    ],
    'frame-src': [
      "'self'",
      'https://js.stripe.com', // Stripe 3D Secure iframe
      'https://hooks.stripe.com', // Stripe webhooks
    ],
    'frame-ancestors': ["'none'"], // Prevent embedding in iframes (clickjacking protection)
    'base-uri': ["'self'"],
    'form-action': ["'self'"],
    'object-src': ["'none'"], // Prevent Flash/Java plugins
    'upgrade-insecure-requests': [], // Upgrade HTTP to HTTPS
  };

  return directives;
}

/**
 * Build CSP header string from directives
 */
function buildCSP(): string {
  const directives = buildCSPDirectives();
  return Object.entries(directives)
    .map(([key, values]) => {
      if (values.length === 0) {
        return key; // Directives like upgrade-insecure-requests have no values
      }
      return `${key} ${values.join(' ')}`;
    })
    .join('; ');
}

/**
 * Apply security headers to a response
 */
function applySecurityHeaders(response: NextResponse): NextResponse {
  // Apply static security headers
  Object.entries(securityHeaders).forEach(([key, value]) => {
    response.headers.set(key, value);
  });

  // Apply CSP header
  response.headers.set('Content-Security-Policy', buildCSP());

  return response;
}

// =============================================================================
// Route Configuration
// =============================================================================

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
    '/auth/verify', // Email verification page - users click link from email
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
    '/pricing', // Pricing page - public for conversion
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
    '/api/episodes/', // Episode audio proxy - handles own auth for public episodes
    '/api/casters/', // Caster voice samples - proxied via next.config.ts rewrites
    '/_next/', // Next.js internals
    '/favicon', // Favicon
    '/images/', // Public images
    '/assets/', // Public assets (logos, icons)
    '/api/public/', // Public API endpoints
    '/api/v1/public/', // Public API v1 endpoints (no auth required)
    '/api/v1/pricing', // Pricing endpoint - public for landing page
    // NOTE: /library removed - now requires authentication at /dashboard/library
  ];

  return publicPrefixes.some((prefix) => pathname.startsWith(prefix));
}

export async function middleware(req: NextRequest) {
  const { pathname } = req.nextUrl;

  // Allow public routes without any auth check
  // Security headers are still applied to public routes
  if (isPublicPath(pathname)) {
    const response = NextResponse.next();
    return applySecurityHeaders(response);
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
    const response = NextResponse.redirect(signInUrl);
    return applySecurityHeaders(response);
  }

  // Check for admin routes - require admin role
  const isAdminRoute = pathname.startsWith('/admin');
  if (isAdminRoute && token.role !== 'admin' && token.role !== 'superadmin') {
    console.log('[Middleware] Admin route but no admin role, redirecting to dashboard');
    const response = NextResponse.redirect(new URL('/dashboard', req.url));
    return applySecurityHeaders(response);
  }

  console.log('[Middleware] Allowing access to', pathname);
  const response = NextResponse.next();
  return applySecurityHeaders(response);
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
