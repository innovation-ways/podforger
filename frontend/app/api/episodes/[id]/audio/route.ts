/**
 * Audio Streaming Proxy Route Handler
 *
 * Proxies audio streaming requests to the FastAPI backend with Bearer token authentication.
 * This solves the cross-origin authentication issue where <audio> elements cannot send
 * custom Authorization headers to different origins.
 *
 * URL: /api/episodes/[id]/audio
 * Proxies to: NEXT_PUBLIC_API_URL/episodes/[id]/audio
 */

import { getServerSession } from 'next-auth';
import { NextRequest, NextResponse } from 'next/server';

// Import authOptions dynamically to avoid circular dependency issues
async function getAuthOptions() {
  const { authOptions } = await import('@/app/api/auth/[...nextauth]/route');
  return authOptions;
}

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params;

  // 1. Check NextAuth session (optional for public episodes)
  const authOptions = await getAuthOptions();
  const session = await getServerSession(authOptions);

  // 2. Build target URL
  const targetUrl = `${BACKEND_URL}/episodes/${id}/audio`;

  // 3. Build request headers
  const headers: HeadersInit = {};

  // 4. Add Bearer token if authenticated (backend will check episode.is_public)
  if (session?.user) {
    const accessToken = (session as any).accessToken as string | undefined;
    if (accessToken) {
      headers['Authorization'] = `Bearer ${accessToken}`;
    }
  }
  // If no session, backend will allow access only if episode.is_public is true

  // 5. Forward Range header for seeking support
  const rangeHeader = request.headers.get('range');
  if (rangeHeader) {
    headers['Range'] = rangeHeader;
  }

  try {
    // 6. Fetch audio from backend
    const response = await fetch(targetUrl, {
      method: 'GET',
      headers,
    });

    if (!response.ok) {
      console.error(`[AudioProxy] Backend error: ${response.status} for episode ${id}`);
      return new NextResponse(null, { status: response.status });
    }

    // 7. Get the audio stream and headers
    const audioBuffer = await response.arrayBuffer();
    const contentType = response.headers.get('content-type') || 'audio/mpeg';
    const contentLength = response.headers.get('content-length');
    const contentRange = response.headers.get('content-range');
    const acceptRanges = response.headers.get('accept-ranges');

    // 8. Build response headers
    const responseHeaders: Record<string, string> = {
      'Content-Type': contentType,
    };

    if (contentLength) {
      responseHeaders['Content-Length'] = contentLength;
    }
    if (contentRange) {
      responseHeaders['Content-Range'] = contentRange;
    }
    if (acceptRanges) {
      responseHeaders['Accept-Ranges'] = acceptRanges;
    }

    // 9. Return the audio stream
    return new NextResponse(audioBuffer, {
      status: response.status,
      headers: responseHeaders,
    });
  } catch (error) {
    console.error('[AudioProxy] Error:', error);
    return new NextResponse('Internal Server Error', { status: 500 });
  }
}
