import { NextRequest, NextResponse } from 'next/server';
import { getServerSession } from 'next-auth';
import { authOptions } from '@/app/api/auth/[...nextauth]/route';

/**
 * Proxy route for podcast cover images.
 *
 * F071: NextAuth Authentication Cleanup
 * This route proxies cover image requests to the backend API using cookies.
 * This solves the cross-origin authentication issue where browsers don't send
 * cookies with <img> tag requests to different origins/ports.
 *
 * URL: /api/podcasts/[id]/cover
 * Proxies to: NEXT_PUBLIC_API_URL/api/v1/podcasts/[id]/cover
 */
export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params;
  // NEXT_PUBLIC_API_URL includes /api/v1 suffix (e.g., http://localhost:8000/api/v1)
  // We need the base URL without the suffix for constructing the full path
  const apiUrlWithSuffix = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
  const apiBaseUrl = apiUrlWithSuffix.replace(/\/api\/v1$/, '');

  // Get the session to verify user is authenticated
  const session = await getServerSession(authOptions);

  // F071: Forward cookies from request (no Bearer token needed)
  const cookies = request.headers.get('cookie') || '';

  // Build headers for backend request
  const headers: HeadersInit = {
    'Cookie': cookies,
  };

  if (session?.user) {
    console.log(`[CoverProxy] Using cookies for podcast ${id}, user: ${session.user?.email}`);
  } else {
    console.log(`[CoverProxy] No session found for podcast ${id}`);
  }

  try {
    // Fetch the cover image from the backend
    const response = await fetch(`${apiBaseUrl}/api/v1/podcasts/${id}/cover`, {
      headers,
      credentials: 'include',
      // Don't cache at fetch level - let backend control caching
      cache: 'no-store',
    });

    if (!response.ok) {
      // Return a 404 or appropriate error
      return new NextResponse(null, { status: response.status });
    }

    // Get the image data and content type
    const imageBuffer = await response.arrayBuffer();
    const contentType = response.headers.get('content-type') || 'image/png';
    const cacheControl = response.headers.get('cache-control') || 'public, max-age=86400';
    console.log(`[CoverProxy] Got image for podcast ${id}: ${imageBuffer.byteLength} bytes, ${contentType}`);

    // Return the image with appropriate headers
    return new NextResponse(imageBuffer, {
      status: 200,
      headers: {
        'Content-Type': contentType,
        'Cache-Control': cacheControl,
        'Content-Length': imageBuffer.byteLength.toString(),
      },
    });
  } catch (error) {
    console.error('Error proxying cover image:', error);
    return new NextResponse(null, { status: 500 });
  }
}
