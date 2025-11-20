/**
 * Next.js Middleware
 * Handles server-side redirects and route rewrites
 */

import { NextResponse } from 'next/server'
import type { NextRequest } from 'next/server'

export function middleware(request: NextRequest) {
  const url = request.nextUrl.clone()

  // Handle episode query parameter redirect
  // When accessing /dashboard/podcasts/:id?episode=:episodeId
  // Redirect to /dashboard/podcasts/:id/episodes/:episodeId
  const episodeParam = url.searchParams.get('episode')

  if (episodeParam && url.pathname.match(/^\/dashboard\/podcasts\/\d+$/)) {
    // Extract podcast ID from path
    const pathParts = url.pathname.split('/')
    const podcastId = pathParts[pathParts.length - 1]

    // Build redirect URL
    const redirectUrl = new URL(
      `/dashboard/podcasts/${podcastId}/episodes/${episodeParam}`,
      request.url
    )

    // Preserve any other query parameters (except 'episode')
    url.searchParams.delete('episode')
    url.searchParams.forEach((value, key) => {
      redirectUrl.searchParams.set(key, value)
    })

    // Perform redirect
    return NextResponse.redirect(redirectUrl)
  }

  return NextResponse.next()
}

export const config = {
  matcher: [
    '/dashboard/podcasts/:id*',
  ],
}
