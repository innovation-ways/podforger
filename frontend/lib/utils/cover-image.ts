/**
 * Cover Image URL Utilities
 *
 * Provides consistent handling of podcast cover image URLs across the application.
 * Converts backend API paths to Next.js proxy routes for authentication.
 *
 * IMPORTANT: Private podcasts require authentication. We use the Next.js proxy
 * route (/api/podcasts/[id]/cover) which forwards the session cookie to the
 * backend. Direct backend URLs would not include auth cookies due to cross-origin.
 */

/**
 * Get the full URL for a podcast cover image.
 * Converts backend API paths to Next.js proxy routes.
 *
 * Backend returns: /api/v1/podcasts/{id}/cover?v={timestamp}
 * Proxy URL:       /api/podcasts/{id}/cover?v={timestamp}
 *
 * The proxy route (frontend/app/api/podcasts/[id]/cover/route.ts) forwards
 * the NextAuth session cookie to authenticate with the backend.
 *
 * @param coverImageUrl - The cover image URL from the backend API
 * @returns The processed URL suitable for use in <img> tags
 */
export function getCoverImageUrl(coverImageUrl: string | undefined | null): string | null {
  if (!coverImageUrl) {
    return null;
  }

  // If it's already an absolute URL pointing to our frontend, return as-is
  if (coverImageUrl.startsWith('http://localhost:3000') || coverImageUrl.startsWith('https://')) {
    return coverImageUrl;
  }

  // If it's a direct backend URL, convert to proxy route
  if (coverImageUrl.startsWith('http://localhost:8000')) {
    // Extract the path and convert to proxy route
    // http://localhost:8000/api/v1/podcasts/{id}/cover?v=123 -> /api/podcasts/{id}/cover?v=123
    const match = coverImageUrl.match(/\/api\/v1\/podcasts\/(\d+)\/cover(\?.*)?$/);
    if (match) {
      const podcastId = match[1];
      const queryString = match[2] || '';
      return `/api/podcasts/${podcastId}/cover${queryString}`;
    }
  }

  // Convert backend API path to Next.js proxy route
  // Backend: /api/v1/podcasts/{id}/cover?v=123 -> /api/podcasts/{id}/cover?v=123
  if (coverImageUrl.startsWith('/api/v1/podcasts/')) {
    // Extract podcast ID and query string
    const match = coverImageUrl.match(/\/api\/v1\/podcasts\/(\d+)\/cover(\?.*)?$/);
    if (match) {
      const podcastId = match[1];
      const queryString = match[2] || '';
      return `/api/podcasts/${podcastId}/cover${queryString}`;
    }
  }

  // Fallback to original path for other cases
  return coverImageUrl;
}

/**
 * Get cover image URL with a fallback placeholder.
 * Convenience wrapper for cases where a default image is needed.
 *
 * @param coverImageUrl - The cover image URL from the backend API
 * @param fallback - The fallback image path (defaults to placeholder)
 * @returns The processed URL or fallback
 */
export function getCoverImageUrlWithFallback(
  coverImageUrl: string | undefined | null,
  fallback: string = '/placeholder-podcast.png'
): string {
  return getCoverImageUrl(coverImageUrl) || fallback;
}
