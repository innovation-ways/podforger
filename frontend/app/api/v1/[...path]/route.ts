/**
 * Catch-all API Proxy Route
 *
 * Proxies all /api/v1/* requests to the backend server.
 * This solves CORS issues and WSL2 networking issues where the browser
 * can't directly reach the backend server.
 *
 * The proxy:
 * 1. Receives requests at /api/v1/[path]
 * 2. Forwards them to the backend at NEXT_PUBLIC_API_URL
 * 3. Returns the backend response to the client
 */

import { NextRequest, NextResponse } from 'next/server';
import { getServerSession } from 'next-auth/next';
import { authOptions } from '@/lib/auth-config';

// Force dynamic rendering - disable Next.js route caching
export const dynamic = 'force-dynamic';

// Get the backend API URL from environment
// BACKEND_URL is for server-side calls (inside Docker containers)
// NEXT_PUBLIC_API_URL is for client-side calls (browser)
const BACKEND_URL = process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

// Strip trailing /api/v1 if present to get the base URL
const BACKEND_BASE = BACKEND_URL.replace(/\/api\/v1\/?$/, '');

/**
 * Proxy handler that forwards requests to the backend
 */
async function proxyToBackend(
  request: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  // Await the params promise in Next.js 16
  const resolvedParams = await params;
  const path = resolvedParams.path?.join('/') || '';

  // Construct the backend URL
  const backendUrl = `${BACKEND_BASE}/api/v1/${path}`;

  // Get query string
  const queryString = request.nextUrl.search;
  const fullUrl = `${backendUrl}${queryString}`;

  // Get session for authentication
  const session = await getServerSession(authOptions);

  // Build headers to forward
  const headers: Record<string, string> = {
    'Content-Type': request.headers.get('content-type') || 'application/json',
  };

  // Add authorization header if session has access token
  if (session?.accessToken) {
    headers['Authorization'] = `Bearer ${session.accessToken}`;
  }

  // Copy relevant headers from the original request
  const forwardHeaders = [
    'accept',
    'accept-language',
    'cache-control',
    'x-request-id',
  ];
  for (const header of forwardHeaders) {
    const value = request.headers.get(header);
    if (value) {
      headers[header] = value;
    }
  }

  try {
    // Prepare fetch options
    // Don't follow redirects automatically - forward them to the client
    // This is important for endpoints that redirect to static assets
    const fetchOptions: RequestInit = {
      method: request.method,
      headers,
      redirect: 'manual',
    };

    // Add body for non-GET requests
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      const contentType = request.headers.get('content-type') || '';

      if (contentType.includes('multipart/form-data')) {
        // For form data, don't set Content-Type (let fetch set it with boundary)
        delete headers['Content-Type'];
        fetchOptions.body = await request.blob();
      } else {
        // Clone the request to read body without consuming it
        const bodyText = await request.text();
        console.error(`[API Proxy] ${request.method} ${path}`);
        console.error(`[API Proxy] Request headers:`, JSON.stringify(Object.fromEntries(request.headers)));
        console.error(`[API Proxy] Body length: ${bodyText.length}`);
        console.error(`[API Proxy] Body content: ${bodyText || '(empty)'}`);
        fetchOptions.body = bodyText;
      }
    }

    // Make the request to the backend
    const response = await fetch(fullUrl, fetchOptions);

    // Get response body as buffer to handle binary responses
    const responseBuffer = await response.arrayBuffer();

    // Build response headers
    const responseHeaders = new Headers();
    const headersToForward = [
      'content-type',
      'content-disposition',
      'content-length',
      'location', // Forward redirect location for 3xx responses
      'x-request-id',
      'x-ratelimit-limit',
      'x-ratelimit-remaining',
      'x-ratelimit-reset',
      'retry-after',
    ];

    for (const header of headersToForward) {
      const value = response.headers.get(header);
      if (value) {
        responseHeaders.set(header, value);
      }
    }

    return new NextResponse(responseBuffer, {
      status: response.status,
      statusText: response.statusText,
      headers: responseHeaders,
    });
  } catch (error) {
    console.error('[API Proxy] Error:', error);

    // Return appropriate error response
    const errorMessage = error instanceof Error ? error.message : 'Unknown error';

    if (errorMessage.includes('ECONNREFUSED') || errorMessage.includes('Failed to fetch')) {
      return NextResponse.json(
        { detail: 'Backend server is not available' },
        { status: 503 }
      );
    }

    return NextResponse.json(
      { detail: `Proxy error: ${errorMessage}` },
      { status: 502 }
    );
  }
}

// Export handlers for all HTTP methods
export const GET = proxyToBackend;
export const POST = proxyToBackend;
export const PUT = proxyToBackend;
export const PATCH = proxyToBackend;
export const DELETE = proxyToBackend;
export const OPTIONS = proxyToBackend;
