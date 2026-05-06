/**
 * Test Auth API Route
 *
 * Debug endpoint to test backend connectivity from Next.js server
 */

import { NextResponse } from 'next/server';

const BACKEND_AUTH_URL = process.env.NEXT_PUBLIC_AUTH_URL || process.env.AUTH_URL || 'http://localhost:8000';
const BACKEND_API_URL = process.env.NEXT_PUBLIC_API_URL || process.env.API_URL || 'http://localhost:8000/api/v1';

export async function POST(request: Request) {
  const body = await request.json();
  const { email, password } = body;

  console.log('[Test Auth] Starting test...');
  console.log('[Test Auth] BACKEND_AUTH_URL:', BACKEND_AUTH_URL);
  console.log('[Test Auth] BACKEND_API_URL:', BACKEND_API_URL);

  const loginUrl = `${BACKEND_AUTH_URL}/auth/jwt/login`;
  console.log('[Test Auth] Login URL:', loginUrl);

  try {
    // Step 1: Try to login
    const response = await fetch(loginUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({
        username: email,
        password: password,
      }),
    });

    console.log('[Test Auth] Login response status:', response.status);

    if (!response.ok) {
      const errorText = await response.text();
      console.log('[Test Auth] Login failed:', errorText);
      return NextResponse.json({
        success: false,
        step: 'login',
        status: response.status,
        error: errorText
      }, { status: 400 });
    }

    const authData = await response.json();
    console.log('[Test Auth] Got token:', authData.access_token?.substring(0, 20) + '...');

    // Step 2: Try to get user
    const userUrl = `${BACKEND_API_URL}/users/me`;
    console.log('[Test Auth] User URL:', userUrl);

    const userResponse = await fetch(userUrl, {
      headers: {
        Authorization: `Bearer ${authData.access_token}`,
      },
    });

    console.log('[Test Auth] User response status:', userResponse.status);

    if (!userResponse.ok) {
      const errorText = await userResponse.text();
      console.log('[Test Auth] User fetch failed:', errorText);
      return NextResponse.json({
        success: false,
        step: 'user',
        status: userResponse.status,
        error: errorText
      }, { status: 400 });
    }

    const user = await userResponse.json();
    console.log('[Test Auth] Got user:', user.email);

    return NextResponse.json({
      success: true,
      user: {
        id: user.id,
        email: user.email,
        firstName: user.firstName,
        lastName: user.lastName,
      }
    });

  } catch (error) {
    console.error('[Test Auth] Error:', error);
    return NextResponse.json({
      success: false,
      step: 'exception',
      error: String(error)
    }, { status: 500 });
  }
}

export async function GET() {
  return NextResponse.json({
    BACKEND_AUTH_URL,
    BACKEND_API_URL,
    env: {
      NEXT_PUBLIC_AUTH_URL: process.env.NEXT_PUBLIC_AUTH_URL,
      NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL,
      AUTH_URL: process.env.AUTH_URL,
      API_URL: process.env.API_URL,
    }
  });
}
