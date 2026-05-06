/**
 * Segment Audio Streaming Proxy Route Handler
 *
 * Proxies segment audio streaming requests to the FastAPI backend with Bearer token authentication.
 * This solves the cross-origin authentication issue where <audio> elements cannot send
 * custom Authorization headers to different origins.
 *
 * URL: /api/episodes/[id]/segments/[segmentId]/audio
 * Proxies to: NEXT_PUBLIC_API_URL/episodes/[id]/segments/[segmentId]/audio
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
  { params }: { params: Promise<{ id: string; segmentId: string }> }
) {
  const { id, segmentId } = await params;

  // 1. Validate NextAuth session
  const authOptions = await getAuthOptions();
  const session = await getServerSession(authOptions);

  if (!session?.user) {
    return new NextResponse('Unauthorized', { status: 401 });
  }

  // 2. Get access token from session
  const accessToken = (session as any).accessToken as string | undefined;

  if (!accessToken) {
    console.error('[SegmentAudioProxy] No access token in session');
    return new NextResponse('Unauthorized - No access token', { status: 401 });
  }

  // 3. Build target URL
  const targetUrl = `${BACKEND_URL}/episodes/${id}/segments/${segmentId}/audio`;

  // 4. Build request headers with Bearer token
  const headers: HeadersInit = {
    'Authorization': `Bearer ${accessToken}`,
  };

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
      console.error(`[SegmentAudioProxy] Backend error: ${response.status} for episode ${id} segment ${segmentId}`);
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
    console.error('[SegmentAudioProxy] Error:', error);
    return new NextResponse('Internal Server Error', { status: 500 });
  }
}
