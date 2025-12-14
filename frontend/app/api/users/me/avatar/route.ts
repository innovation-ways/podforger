/**
 * Avatar Proxy Route Handler
 *
 * Proxies avatar requests to the FastAPI backend with Bearer token authentication.
 * This solves the cross-origin authentication issue where direct fetch to backend
 * cannot use NextAuth session cookies.
 *
 * URL: /api/users/me/avatar
 * Proxies to: NEXT_PUBLIC_API_URL/users/me/avatar
 */

import { getServerSession } from 'next-auth';
import { NextRequest, NextResponse } from 'next/server';

// Import authOptions dynamically to avoid circular dependency issues
async function getAuthOptions() {
  const { authOptions } = await import('@/app/api/auth/[...nextauth]/route');
  return authOptions;
}

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export async function GET(request: NextRequest) {
  // 1. Validate NextAuth session
  const authOptions = await getAuthOptions();
  const session = await getServerSession(authOptions);

  if (!session?.user) {
    return new NextResponse('Unauthorized', { status: 401 });
  }

  // 2. Get access token from session
  const accessToken = (session as any).accessToken as string | undefined;

  if (!accessToken) {
    console.error('[AvatarProxy] No access token in session');
    return new NextResponse('Unauthorized - No access token', { status: 401 });
  }

  // 3. Get cache-busting timestamp from query
  const { searchParams } = new URL(request.url);
  const timestamp = searchParams.get('t') || '';

  // 4. Build target URL
  const targetUrl = `${BACKEND_URL}/users/me/avatar${timestamp ? `?t=${timestamp}` : ''}`;

  try {
    // 5. Fetch avatar from backend with Bearer token
    const response = await fetch(targetUrl, {
      headers: {
        'Authorization': `Bearer ${accessToken}`,
      },
    });

    if (!response.ok) {
      return new NextResponse('Avatar not found', { status: response.status });
    }

    // 6. Get content type and body
    const contentType = response.headers.get('content-type') || 'image/jpeg';
    const body = await response.arrayBuffer();

    // 7. Return the avatar with appropriate headers
    return new NextResponse(body, {
      status: 200,
      headers: {
        'Content-Type': contentType,
        'Cache-Control': 'private, max-age=3600', // Cache for 1 hour
      },
    });
  } catch (error) {
    console.error('[AvatarProxy] Error fetching avatar:', error);
    return new NextResponse('Internal Server Error', { status: 500 });
  }
}
