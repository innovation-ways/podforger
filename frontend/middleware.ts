/**
 * Next.js Middleware
 * Handles server-side redirects and route rewrites
 *
 * Note: The episode query parameter redirect was removed as navigation
 * now goes directly to /podcasts/:id/episodes/:episodeId
 */

import { NextResponse } from 'next/server'
import type { NextRequest } from 'next/server'

export function middleware(request: NextRequest) {
  // Currently no active redirects - middleware kept for future use
  return NextResponse.next()
}

export const config = {
  matcher: [
    // Matcher kept minimal - add paths as needed
    '/dashboard/:path*',
  ],
}
