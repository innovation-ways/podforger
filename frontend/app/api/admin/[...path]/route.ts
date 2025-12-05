/**
 * Admin API Proxy Route Handler
 *
 * F071: NextAuth Authentication Cleanup
 * Forwards admin panel requests to FastAPI backend with cookies.
 * This eliminates the need for Bearer tokens in the admin panel.
 *
 * Request flow:
 * 1. React-Admin → /api/admin/* (this proxy)
 * 2. Proxy validates session via getServerSession()
 * 3. Proxy checks admin role
 * 4. Proxy forwards to FastAPI with cookies
 * 5. FastAPI validates cookie → responds
 */

import { getServerSession } from 'next-auth';
import { authOptions } from '@/app/api/auth/[...nextauth]/route';
import { NextRequest, NextResponse } from 'next/server';

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

/**
 * Proxy admin requests to FastAPI backend with cookie forwarding.
 */
async function proxyAdminRequest(
  request: NextRequest,
  method: string
): Promise<NextResponse> {
  // 1. Validate NextAuth session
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
  const path = request.nextUrl.pathname.replace('/api/admin/', '');
  const searchParams = request.nextUrl.search;
  const targetUrl = `${BACKEND_URL}/api/v1/admin/${path}${searchParams}`;

  // 4. Forward cookies from original request
  const cookies = request.headers.get('cookie') || '';

  // 5. Build request headers
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    'Cookie': cookies,
  };

  // Copy additional headers if needed
  const acceptHeader = request.headers.get('accept');
  if (acceptHeader) {
    headers['Accept'] = acceptHeader;
  }

  // 6. Build fetch options
  const fetchOptions: RequestInit = {
    method,
    headers,
    credentials: 'include',
  };

  // 7. Include request body for POST/PUT/PATCH/DELETE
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

  // 8. Forward request to backend
  try {
    const response = await fetch(targetUrl, fetchOptions);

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
  return proxyAdminRequest(request, 'GET');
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
