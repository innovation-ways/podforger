/**
 * Public Podcast Detail API Proxy Route
 * F083: Public Library Subscriptions
 *
 * Proxies requests to the FastAPI backend for a single public podcast.
 * No authentication required for these endpoints.
 */

import { NextRequest, NextResponse } from 'next/server';

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

interface RouteParams {
  params: Promise<{ id: string }>;
}

/**
 * Proxy GET requests for a single public podcast
 */
export async function GET(request: NextRequest, { params }: RouteParams) {
  try {
    const { id } = await params;
    const targetUrl = `${BACKEND_URL}/public/podcasts/${id}`;

    console.log('[Public Podcast Detail Proxy] GET:', targetUrl);

    const response = await fetch(targetUrl, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      console.log('[Public Podcast Detail Proxy] Backend error:', response.status);
      return NextResponse.json(
        { error: 'Failed to fetch public podcast', detail: response.statusText },
        { status: response.status }
      );
    }

    const data = await response.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error('[Public Podcast Detail Proxy] Error:', error);
    return NextResponse.json(
      { error: 'Bad Gateway', detail: 'Backend request failed' },
      { status: 502 }
    );
  }
}
