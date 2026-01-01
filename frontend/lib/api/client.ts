/**
 * API Client
 *
 * F070: NextAuth.js Migration
 *
 * HTTP client for communicating with the FastAPI backend.
 * Authentication is handled via NextAuth session with FastAPI access token.
 *
 * Flow:
 * 1. NextAuth stores FastAPI access_token in session
 * 2. apiClient fetches session via /api/auth/session endpoint
 * 3. Access token is sent as Bearer token to FastAPI backend
 *
 * Note: We fetch session directly from /api/auth/session instead of using
 * getSession() from next-auth/react because getSession() requires SessionProvider
 * context which may not be available in all parts of the app (e.g., admin panel).
 */

// Note: Environment variables with NEXT_PUBLIC_ prefix are inlined at build time
// Using a function to ensure consistent access across the codebase
export function getApiBaseUrl(): string {
  // In browser context, use the local proxy to avoid CORS issues
  // The proxy at /api/v1/[...path] forwards requests to the backend
  if (typeof window !== 'undefined') {
    return '/api/v1';
  }
  // In server context (SSR, API routes), use direct backend URL
  return process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
}

// For static exports and constants, use the direct backend URL
// These are used for constructing absolute URLs (like image sources)
const DIRECT_API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
export const API_BASE_URL = DIRECT_API_BASE_URL;
// Auth endpoints are at root level, not under /api/v1
const AUTH_BASE_URL = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
// Backend host without /api/v1 path (for constructing absolute URLs)
export function getBackendHost(): string {
  return DIRECT_API_BASE_URL.replace(/\/api\/v1\/?$/, '');
}
export const BACKEND_HOST = getBackendHost();

/**
 * Helper function to get NextAuth session via API endpoint
 * This avoids the need for SessionProvider context
 */
async function getNextAuthSession(): Promise<{ accessToken?: string } | null> {
  try {
    const response = await fetch('/api/auth/session');
    if (response.ok) {
      const session = await response.json();
      // Check if session has user data (empty session returns {})
      if (session && session.user) {
        return session;
      }
    }
    return null;
  } catch {
    return null;
  }
}

/**
 * Custom API Error class
 *
 * Provides structured error information from API responses.
 */
export class ApiError extends Error {
  constructor(
    public status: number,
    public statusText: string,
    message?: string
  ) {
    super(message || statusText);
    this.name = 'ApiError';
  }
}

/**
 * API Client Function
 *
 * Makes HTTP requests to the backend API with automatic cookie-based authentication.
 *
 * Features:
 * - Automatic session cookie handling via credentials: 'include'
 * - No localStorage access (security improvement)
 * - Structured error handling
 * - JSON request/response handling
 * - Support for form data uploads
 *
 * @param endpoint - API endpoint path (e.g., '/podcasts')
 * @param options - Fetch request options
 * @returns Parsed JSON response
 * @throws ApiError on non-2xx responses
 */
export async function apiClient<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  // Only auth endpoints go to root URL, all others (including /users) go to /api/v1
  const isAuthEndpoint = endpoint.startsWith('/auth');
  // Use dynamic getApiBaseUrl() to get the appropriate URL based on environment
  const baseUrl = isAuthEndpoint ? AUTH_BASE_URL : getApiBaseUrl();
  const url = `${baseUrl}${endpoint}`;

  try {
    // Build headers object from options
    const customHeaders = options?.headers || {};
    const headers: Record<string, string> = {};

    // Copy custom headers
    if (customHeaders instanceof Headers) {
      customHeaders.forEach((value, key) => {
        headers[key] = value;
      });
    } else if (Array.isArray(customHeaders)) {
      customHeaders.forEach(([key, value]) => {
        headers[key] = value;
      });
    } else {
      Object.assign(headers, customHeaders);
    }

    // Only set Content-Type if not already set and body is not FormData
    // For FormData, browser needs to set Content-Type with boundary automatically
    const hasContentType = Object.keys(headers).some(
      (key) => key.toLowerCase() === 'content-type'
    );
    const isFormData = options?.body instanceof FormData;
    if (!hasContentType && !isFormData) {
      headers['Content-Type'] = 'application/json';
    }

    // Get the access token from NextAuth session for FastAPI authentication
    // This token was obtained during login and stored in the session
    if (typeof window !== 'undefined') {
      const session = await getNextAuthSession();
      if (session?.accessToken) {
        headers['Authorization'] = `Bearer ${session.accessToken}`;
      }
    }

    // DEBUG: Log body for POST requests
    if (options?.method === 'POST' && options?.body) {
      console.log('[apiClient] POST body:', typeof options.body === 'string' ? options.body.substring(0, 200) : 'non-string body');
    }

    const response = await fetch(url, {
      ...options,
      headers,
      credentials: 'include', // Also include cookies for CORS
    });

    if (!response.ok) {
      // Handle 401 Unauthorized - session expired or not authenticated
      if (response.status === 401) {
        // F071 FIX: Don't redirect on 401 for protected pages during session hydration
        // Middleware already verified authentication, so 401 during initial load is just
        // a timing issue where API client session hasn't hydrated yet.
        // Only redirect if we're on an auth page OR if this is a legitimate session expiry.
        if (typeof window !== 'undefined') {
          const currentPath = window.location.pathname;
          const isAuthPage = currentPath.startsWith('/auth/') ||
                            currentPath === '/login' ||
                            currentPath === '/register' ||
                            currentPath === '/reset-password' ||
                            currentPath === '/forgot-password';

          // Don't redirect on protected pages - middleware handles auth
          // This prevents redirect loops during session hydration
          const isProtectedPage = currentPath.startsWith('/dashboard') ||
                                  currentPath.startsWith('/podcasts') ||
                                  currentPath.startsWith('/usage') ||
                                  currentPath.startsWith('/admin');

          // Don't redirect on public pages that don't require authentication
          // These pages should be accessible without login
          const isPublicPage = currentPath === '/' ||
                               currentPath === '/privacy' ||
                               currentPath === '/terms' ||
                               currentPath === '/cookies' ||
                               currentPath === '/about' ||
                               currentPath === '/blog' ||
                               currentPath === '/contact' ||
                               currentPath === '/careers' ||
                               currentPath === '/library';

          if (!isAuthPage && !isProtectedPage && !isPublicPage) {
            const callbackUrl = encodeURIComponent(currentPath);
            window.location.href = `/auth/signin?callbackUrl=${callbackUrl}`;
          }
        }
        throw new ApiError(
          401,
          'Unauthorized',
          'Session expired. Please log in again.'
        );
      }

      const errorData = await response.json().catch(() => ({}));

      // Handle email verification required error (403 with email_not_verified)
      if (
        response.status === 403 &&
        typeof errorData.detail === 'object' &&
        errorData.detail?.error === 'email_not_verified'
      ) {
        // Dispatch custom event to show verification modal
        if (typeof window !== 'undefined') {
          window.dispatchEvent(
            new CustomEvent('show-verification-modal', {
              detail: {
                userEmail: errorData.detail.user_email,
              },
            })
          );
        }
      }

      // Handle FastAPI validation errors (detail is an array)
      let errorMessage = errorData.message || response.statusText;
      if (Array.isArray(errorData.detail)) {
        // Format validation errors
        errorMessage = errorData.detail
          .map((err: { msg?: string; message?: string }) => err.msg || err.message)
          .join(', ');
      } else if (typeof errorData.detail === 'string') {
        errorMessage = errorData.detail;
      } else if (typeof errorData.detail === 'object' && errorData.detail?.message) {
        errorMessage = errorData.detail.message;
      }

      throw new ApiError(response.status, response.statusText, errorMessage);
    }

    // Handle empty responses (e.g., 204 No Content from logout endpoint)
    const contentType = response.headers.get('content-type');
    if (response.status === 204 || !contentType?.includes('application/json')) {
      return {} as T;
    }

    return response.json();
  } catch (error) {
    // Re-throw ApiError instances
    if (error instanceof ApiError) {
      throw error;
    }
    // Network or fetch error - only log if not a typical fetch failure during initial load
    // TanStack Query will retry these automatically, so we don't need to spam the console
    const errorMessage = error instanceof Error ? error.message : String(error);
    const isNetworkError = errorMessage.includes('Failed to fetch') || errorMessage.includes('NetworkError');

    if (!isNetworkError) {
      console.error('API Client Error:', {
        url,
        error: errorMessage,
        errorType: error?.constructor?.name,
        stack: error instanceof Error ? error.stack : undefined
      });
    }

    throw new Error(
      `Failed to connect to server. Please check if the API is running at ${baseUrl}`
    );
  }
}
