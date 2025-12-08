/**
 * Public Podcasts API Proxy Route
 * F083: Public Library Subscriptions
 *
 * Proxies requests to the FastAPI backend for public podcasts.
 * No authentication required for these endpoints.
 */

import { NextRequest, NextResponse } from 'next/server';

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

/**
 * Proxy GET requests for public podcasts list
 */
export async function GET(request: NextRequest) {
  try {
    // Forward query parameters
    const searchParams = request.nextUrl.searchParams.toString();
    const targetUrl = `${BACKEND_URL}/podcasts/public${searchParams ? `?${searchParams}` : ''}`;

    console.log('[Public Podcasts Proxy] GET:', targetUrl);

    const response = await fetch(targetUrl, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      console.log('[Public Podcasts Proxy] Backend error:', response.status);
      return NextResponse.json(
        { error: 'Failed to fetch public podcasts', detail: response.statusText },
        { status: response.status }
      );
    }

    const data = await response.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error('[Public Podcasts Proxy] Error:', error);
    return NextResponse.json(
      { error: 'Bad Gateway', detail: 'Backend request failed' },
      { status: 502 }
    );
  }
}
