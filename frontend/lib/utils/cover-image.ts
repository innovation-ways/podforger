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

// ============================================================================
// F113: Content Area Default Cover Utilities
// ============================================================================

/**
 * Constructs the URL for a default cover image based on filename.
 * Returns null if filename is null, undefined, or empty.
 *
 * @param filename - The default cover filename from content area (e.g., "tech_ai.png")
 * @returns The full path URL or null
 */
export function getDefaultCoverUrl(filename: string | null | undefined): string | null {
  if (!filename) {
    return null;
  }
  return `/assets/podcast_covers/${filename}`;
}

/**
 * Fetches an image from a URL and converts it to a base64 data URL.
 * Used for converting static default cover images to uploadable format.
 *
 * @param url - The URL of the image to fetch
 * @returns Promise resolving to a base64 data URL string
 * @throws Error if the fetch fails or image cannot be read
 */
export async function fetchImageAsBase64(url: string): Promise<string> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Failed to fetch image: ${response.status}`);
  }

  const blob = await response.blob();
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onloadend = () => {
      if (typeof reader.result === 'string') {
        resolve(reader.result);
      } else {
        reject(new Error('Failed to read image as base64'));
      }
    };
    reader.onerror = () => reject(new Error('FileReader error'));
    reader.readAsDataURL(blob);
  });
}

/**
 * Fetches the default cover image with fallback support.
 * If the primary URL fails, attempts to fetch the generic fallback.
 *
 * @param primaryUrl - The primary default cover URL to try
 * @param fallbackUrl - Optional fallback URL (defaults to generic default)
 * @returns Promise resolving to base64 data URL or null if all fail
 */
export async function fetchDefaultCoverWithFallback(
  primaryUrl: string | null,
  fallbackUrl: string = '/assets/podcast_covers/default.png'
): Promise<string | null> {
  if (!primaryUrl) {
    // No primary URL, try fallback
    try {
      return await fetchImageAsBase64(fallbackUrl);
    } catch {
      console.warn('Failed to load fallback cover image');
      return null;
    }
  }

  try {
    return await fetchImageAsBase64(primaryUrl);
  } catch (error) {
    console.warn(`Failed to load default cover from ${primaryUrl}, trying fallback`);
    try {
      return await fetchImageAsBase64(fallbackUrl);
    } catch {
      console.warn('Failed to load fallback cover image');
      return null;
    }
  }
}
