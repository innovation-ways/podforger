import { NextRequest, NextResponse } from 'next/server';
import { getToken } from 'next-auth/jwt';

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
  // SERVER-SIDE ROUTE: Use BACKEND_URL for server-to-server communication within Docker network
  // This is critical for E2E tests where the frontend container needs to call e2e-backend:8000
  // Falls back to NEXT_PUBLIC_API_URL for local development outside Docker
  const backendUrl = process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
  // Remove /api/v1 suffix if present
  const apiBaseUrl = backendUrl.replace(/\/api\/v1$/, '');

  // FIX: Use getToken() instead of getServerSession() to directly access JWT token
  // getServerSession doesn't properly pass accessToken in all scenarios
  const token = await getToken({
    req: request,
    secret: process.env.NEXTAUTH_SECRET,
  });

  // F071 FIX: Use Bearer token (FastAPI JWT) instead of encrypted NextAuth cookie
  // The NextAuth session cookie is JWE encrypted and can't be decoded by the backend.
  // The token.accessToken contains the FastAPI JWT which the backend can validate.
  const headers: HeadersInit = {};

  if (token?.accessToken) {
    headers['Authorization'] = `Bearer ${token.accessToken}`;
  }

  try {
    // Fetch the cover image from the backend
    // Note: credentials not needed since we're using Bearer token
    const response = await fetch(`${apiBaseUrl}/api/v1/podcasts/${id}/cover`, {
      headers,
      cache: 'no-store',
    });

    if (!response.ok) {
      // Forward error details for debugging
      const errorText = await response.text().catch(() => 'Unknown error');
      console.error(`[Cover Proxy] Backend error ${response.status}:`, errorText);
      return new NextResponse(errorText, {
        status: response.status,
        headers: { 'Content-Type': 'text/plain' }
      });
    }

    // Get the image data and content type
    const imageBuffer = await response.arrayBuffer();
    const contentType = response.headers.get('content-type') || 'image/png';
    const cacheControl = response.headers.get('cache-control') || 'public, max-age=86400';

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
