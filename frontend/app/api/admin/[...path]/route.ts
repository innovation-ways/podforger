/**
 * Admin API Proxy Route Handler
 *
 * F071: NextAuth Authentication Cleanup
 * Forwards admin panel requests to FastAPI backend with Bearer token + cookies.
 *
 * Request flow:
 * 1. React-Admin or Launch Process dialogs → /api/admin/* (this proxy)
 * 2. Proxy validates session via getServerSession()
 * 3. Proxy checks admin role
 * 4. Proxy forwards to FastAPI with Bearer token + cookies
 * 5. FastAPI validates Bearer token (or falls back to cookie) → responds
 */

console.log('[Admin Proxy] Module loaded');

import { getServerSession } from 'next-auth';
import { NextRequest, NextResponse } from 'next/server';

// Import authOptions dynamically to avoid circular dependency issues
// that can cause 404 errors with Turbopack in Next.js 16
async function getAuthOptions() {
  const { authOptions } = await import('@/app/api/auth/[...nextauth]/route');
  return authOptions;
}

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

/**
 * Proxy admin requests to FastAPI backend with cookie forwarding.
 */
async function proxyAdminRequest(
  request: NextRequest,
  method: string
): Promise<NextResponse> {
  // 1. Validate NextAuth session
  const authOptions = await getAuthOptions();
  const session = await getServerSession(authOptions);

  if (!session?.user) {
    return NextResponse.json(
      { error: 'Unauthorized', detail: 'No valid session found' },
      { status: 401 }
    );
  }

  // 2. Check admin role
  const userRole = (session.user as any).role as string;
  const isSuperuser = (session.user as any).isSuperuser as boolean;

  if (userRole !== 'admin' && userRole !== 'superadmin' && !isSuperuser) {
    return NextResponse.json(
      { error: 'Forbidden', detail: 'Admin access required' },
      { status: 403 }
    );
  }

  // 3. Build target URL
  // /api/admin/users/123 → /api/v1/admin/users/123
  // Note: BACKEND_URL already includes /api/v1 (e.g., http://localhost:8000/api/v1)
  const path = request.nextUrl.pathname.replace('/api/admin/', '');
  const searchParams = request.nextUrl.search;
  const targetUrl = `${BACKEND_URL}/admin/${path}${searchParams}`;

  // 4. Forward cookies from original request
  const cookies = request.headers.get('cookie') || '';

  // 5. Get access token from session for Bearer auth (same as dataProvider)
  const accessToken = (session as any).accessToken as string | undefined;

  console.log('[Admin Proxy] Target URL:', targetUrl);
  console.log('[Admin Proxy] Cookies present:', cookies ? 'yes' : 'no');
  console.log('[Admin Proxy] Access token present:', accessToken ? 'yes' : 'no');

  // 6. Build request headers with Bearer token AND cookies
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    'Cookie': cookies,
  };

  // Add Bearer token if available (primary auth method for backend)
  if (accessToken) {
    headers['Authorization'] = `Bearer ${accessToken}`;
  }

  // Copy additional headers if needed
  const acceptHeader = request.headers.get('accept');
  if (acceptHeader) {
    headers['Accept'] = acceptHeader;
  }

  // 7. Build fetch options
  const fetchOptions: RequestInit = {
    method,
    headers,
    credentials: 'include',
  };

  // 8. Include request body for POST/PUT/PATCH/DELETE
  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    try {
      const body = await request.text();
      if (body) {
        fetchOptions.body = body;
      }
    } catch {
      // No body to forward
    }
  }

  // 9. Forward request to backend
  console.log('[Admin Proxy] Forwarding to:', targetUrl);
  console.log('[Admin Proxy] User:', session.user.email, 'Role:', userRole);
  try {
    const response = await fetch(targetUrl, fetchOptions);
    console.log('[Admin Proxy] Backend response status:', response.status);
    console.log('[Admin Proxy] Backend content-type:', response.headers.get('content-type'));

    // Handle non-JSON responses (like 204 No Content)
    const contentType = response.headers.get('content-type');
    if (!contentType?.includes('application/json')) {
      return new NextResponse(null, {
        status: response.status,
        headers: {
          'Content-Type': contentType || 'text/plain',
        },
      });
    }

    const data = await response.json();

    // Log error details for debugging
    if (response.status >= 400) {
      console.log('[Admin Proxy] Error response:', JSON.stringify(data));
    }

    // Build response with appropriate headers
    const responseHeaders: Record<string, string> = {};

    // Forward Content-Range for pagination
    const contentRange = response.headers.get('Content-Range');
    if (contentRange) {
      responseHeaders['Content-Range'] = contentRange;
    }

    // Forward X-Total-Count for React-Admin
    const totalCount = response.headers.get('X-Total-Count');
    if (totalCount) {
      responseHeaders['X-Total-Count'] = totalCount;
    }

    return NextResponse.json(data, {
      status: response.status,
      headers: responseHeaders,
    });
  } catch (error) {
    console.error('Admin proxy error:', error);
    return NextResponse.json(
      { error: 'Bad Gateway', detail: 'Backend request failed' },
      { status: 502 }
    );
  }
}

// HTTP Method Handlers
export async function GET(request: NextRequest) {
  console.log('[Admin Proxy] GET request received:', request.nextUrl.pathname);
  try {
    const result = await proxyAdminRequest(request, 'GET');
    console.log('[Admin Proxy] GET response status:', result.status);
    return result;
  } catch (error) {
    console.error('[Admin Proxy] GET error:', error);
    throw error;
  }
}

export async function POST(request: NextRequest) {
  return proxyAdminRequest(request, 'POST');
}

export async function PUT(request: NextRequest) {
  return proxyAdminRequest(request, 'PUT');
}

export async function PATCH(request: NextRequest) {
  return proxyAdminRequest(request, 'PATCH');
}

export async function DELETE(request: NextRequest) {
  return proxyAdminRequest(request, 'DELETE');
}
