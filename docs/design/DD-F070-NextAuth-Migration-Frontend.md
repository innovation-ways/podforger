# DD-F070 - NextAuth.js Migration: Frontend Component

**Feature ID**: F070
**Version**: 1.0
**Last Updated**: 2025-12-03
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human
**Workflow**: Workflow A - Full Pipeline (contract changes)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Full Pipeline (9 phases)
- **Agent Responsible**: Design Architect Agent (Phase 1)
- **Contract-First Development**: OpenAPI contracts defined BEFORE implementation
- **Expected Outputs**:
  - This design document
  - Updated frontend TypeScript types
  - NextAuth.js configuration
  - Updated API client

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Agent Prompts: `docs/prompts/agents/`
- Related Backend Document: `docs/design/DD-F070-NextAuth-Migration-Backend.md`

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Implementation Details](#4-implementation-details)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Rollback Plan](#8-rollback-plan)
9. [Acceptance Criteria](#9-acceptance-criteria)
10. [Definition of Done](#10-definition-of-done)

---

## 1. Overview

### Feature Summary

This feature implements NextAuth.js on the Next.js frontend to replace the current localStorage-based JWT authentication. The implementation includes:

1. **NextAuth.js Route Handler** - Manages authentication flows with httpOnly cookies
2. **Credentials Provider** - Email/password login via FastAPI backend
3. **Google OAuth Provider** - Social login with automatic account creation
4. **Updated Auth Hooks** - Replace `useAuth()` to use NextAuth.js `useSession()`
5. **Updated API Client** - Remove Authorization header, use `credentials: 'include'`
6. **Protected Route Handling** - Automatic redirects for unauthenticated users

**Security Problem Being Solved**:
```javascript
// CURRENT VULNERABILITY: XSS can steal tokens
const token = localStorage.getItem('access_token');
```

**Solution**: NextAuth.js stores JWT in httpOnly cookies, inaccessible to JavaScript.

### Feature ID
- **ID**: F070
- **Phase**: Pre-Launch Security
- **Priority**: CRITICAL (Blocking production launch)
- **Effort Estimate**: Large (3-4 days total, ~2 days frontend)

### Dependencies
- **Depends On**: None
- **Blocks**:
  - Security Audit (Week 4)
  - Production Launch

### Affected Modules
- [ ] Backend (Python/FastAPI) - See `DD-F070-NextAuth-Migration-Backend.md`
- [x] Frontend (Next.js/React)
- [ ] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Backend Design**: `docs/design/DD-F070-NextAuth-Migration-Backend.md`
- **Original Prompt**: `docs/prompts/NEXTAUTH_MIGRATION_AGENT_PROMPT.md`

---

## 2. Database Changes

### Schema Changes Required
- [ ] **NO** - No frontend database changes (see Backend document)

---

## 3. API Changes

### API Changes Required
- [x] **YES** - API client and auth hooks will be completely rewritten

---

### 3.1 Files to Remove localStorage Usage

**Current Files Using localStorage for JWT**:

| File | Line(s) | Current Usage |
|------|---------|---------------|
| `frontend/lib/hooks/useAuth.ts` | 26, 71, 109, 137 | Get/set `access_token` |
| `frontend/lib/api/client.ts` | 27 | Get token for Authorization header |
| `frontend/components/episodes/UnifiedAudioPlayer.tsx` | 251 | Get token for audio requests |
| `frontend/components/episodes/WaveformAudioPlayer.tsx` | 138 | Get token for audio requests |
| `frontend/lib/hooks/usePodcasts.ts` | 183, 225 | Get token for API calls |
| `frontend/lib/hooks/useRecentEpisodes.ts` | 28 | Check if token exists |
| `frontend/src/services/audioService.ts` | 17 | Get token for audio API |

**Action**: ALL localStorage JWT references must be removed and replaced with:
- `useSession()` hook for client components
- `getServerSession()` for server components
- `credentials: 'include'` for fetch requests

---

### 3.2 NextAuth.js API Routes

**New Route Handler**: `frontend/app/api/auth/[...nextauth]/route.ts`

This creates the following automatic routes:

| Route | Method | Description |
|-------|--------|-------------|
| `/api/auth/signin` | GET/POST | Sign-in page and handler |
| `/api/auth/signout` | GET/POST | Sign-out handler |
| `/api/auth/session` | GET | Get current session |
| `/api/auth/callback/credentials` | POST | Credentials provider callback |
| `/api/auth/callback/google` | GET | Google OAuth callback |
| `/api/auth/csrf` | GET | CSRF token |

---

### 3.3 API Client Changes

**Current** (`frontend/lib/api/client.ts`):
```typescript
// Gets token from localStorage, adds to Authorization header
const token = typeof window !== 'undefined'
  ? localStorage.getItem('access_token')
  : null;
headers['Authorization'] = `Bearer ${token}`;
```

**New**:
```typescript
// No Authorization header needed - cookies sent automatically
const response = await fetch(url, {
  ...options,
  credentials: 'include',  // Send httpOnly cookies
});
```

---

## 4. Implementation Details

### 4.1 Files to Create

| File | Purpose |
|------|---------|
| `frontend/app/api/auth/[...nextauth]/route.ts` | NextAuth.js route handler |
| `frontend/lib/auth/config.ts` | NextAuth.js configuration |
| `frontend/lib/auth/providers.ts` | Auth providers (Credentials, Google) |
| `frontend/app/providers.tsx` | SessionProvider wrapper |
| `frontend/app/(auth)/auth/signin/page.tsx` | Custom sign-in page |
| `frontend/app/(auth)/auth/signout/page.tsx` | Custom sign-out page |
| `frontend/app/(auth)/auth/error/page.tsx` | Auth error page |
| `frontend/app/(auth)/auth/reset-password/page.tsx` | Password reset page |
| `frontend/middleware.ts` | Route protection middleware |

### 4.2 Files to Modify

| File | Changes |
|------|---------|
| `frontend/lib/hooks/useAuth.ts` | Rewrite to use `useSession()` |
| `frontend/lib/api/client.ts` | Remove Authorization header, add `credentials: 'include'` |
| `frontend/app/layout.tsx` | Wrap with `SessionProvider` |
| `frontend/components/episodes/UnifiedAudioPlayer.tsx` | Remove localStorage token access |
| `frontend/components/episodes/WaveformAudioPlayer.tsx` | Remove localStorage token access |
| `frontend/lib/hooks/usePodcasts.ts` | Remove localStorage token access |
| `frontend/lib/hooks/useRecentEpisodes.ts` | Use `useSession()` instead |
| `frontend/src/services/audioService.ts` | Use `credentials: 'include'` |
| `frontend/lib/api/endpoints.ts` | Update auth endpoints |

### 4.3 Files to Delete

| File | Reason |
|------|--------|
| None | All files will be modified, not deleted |

---

### 4.4 NextAuth.js Configuration

**File**: `frontend/app/api/auth/[...nextauth]/route.ts`

```typescript
import NextAuth, { type NextAuthOptions } from 'next-auth';
import CredentialsProvider from 'next-auth/providers/credentials';
import GoogleProvider from 'next-auth/providers/google';

export const authOptions: NextAuthOptions = {
  providers: [
    CredentialsProvider({
      name: 'Credentials',
      credentials: {
        email: { label: "Email", type: "email" },
        password: { label: "Password", type: "password" }
      },
      async authorize(credentials) {
        if (!credentials?.email || !credentials?.password) {
          return null;
        }

        // Call FastAPI backend to validate credentials
        const response = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL}/auth/jwt/login`,
          {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: new URLSearchParams({
              username: credentials.email,
              password: credentials.password,
            }),
          }
        );

        if (!response.ok) {
          return null;
        }

        // Fetch user details
        const userResponse = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL}/auth/me`,
          {
            headers: {
              'Authorization': `Bearer ${(await response.json()).access_token}`,
            },
          }
        );

        if (!userResponse.ok) {
          return null;
        }

        const user = await userResponse.json();

        return {
          id: String(user.id),
          email: user.email,
          name: `${user.first_name || ''} ${user.last_name || ''}`.trim(),
          tier: user.tier || 'free',
          isVerified: user.is_verified,
          role: user.role,
        };
      }
    }),
    GoogleProvider({
      clientId: process.env.GOOGLE_CLIENT_ID!,
      clientSecret: process.env.GOOGLE_CLIENT_SECRET!,
      authorization: {
        params: {
          prompt: "consent",
          access_type: "offline",
          response_type: "code"
        }
      }
    })
  ],
  session: {
    strategy: 'jwt',
    maxAge: 30 * 24 * 60 * 60,  // 30 days
  },
  cookies: {
    sessionToken: {
      name: 'podforger-session',
      options: {
        httpOnly: true,
        sameSite: 'lax',
        path: '/',
        secure: process.env.NODE_ENV === 'production',
      }
    }
  },
  pages: {
    signIn: '/auth/signin',
    signOut: '/auth/signout',
    error: '/auth/error',
  },
  callbacks: {
    async jwt({ token, user, account }) {
      // Initial sign-in: add user data to token
      if (user) {
        token.id = user.id;
        token.tier = user.tier;
        token.isVerified = user.isVerified;
        token.role = user.role;
      }
      return token;
    },
    async session({ session, token }) {
      // Add custom fields to session
      if (session.user) {
        session.user.id = token.id as string;
        session.user.tier = token.tier as string;
        session.user.isVerified = token.isVerified as boolean;
        session.user.role = token.role as string;
      }
      return session;
    },
    async signIn({ user, account, profile }) {
      // Handle Google OAuth: create/link user in backend
      if (account?.provider === 'google' && profile) {
        try {
          const response = await fetch(
            `${process.env.NEXT_PUBLIC_API_URL}/api/v1/auth/oauth/google`,
            {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                email: profile.email,
                name: profile.name,
                picture: profile.image,
                sub: profile.sub,
              }),
            }
          );

          if (!response.ok) {
            return false;
          }

          const backendUser = await response.json();
          // Update user object with backend data
          user.id = String(backendUser.id);
          user.tier = backendUser.tier;
          user.isVerified = backendUser.is_verified;
          user.role = backendUser.role || 'user';
        } catch (error) {
          console.error('Google OAuth backend sync failed:', error);
          return false;
        }
      }
      return true;
    }
  },
  events: {
    async signIn({ user, account, profile, isNewUser }) {
      // Log successful login (could call audit endpoint)
      console.log(`User ${user.email} signed in via ${account?.provider}`);
    },
    async signOut({ token }) {
      // Log signout
      console.log(`User signed out`);
    }
  }
};

const handler = NextAuth(authOptions);
export { handler as GET, handler as POST };
```

---

### 4.5 Updated useAuth Hook

**File**: `frontend/lib/hooks/useAuth.ts`

```typescript
'use client';

import { useSession, signIn as nextAuthSignIn, signOut as nextAuthSignOut } from 'next-auth/react';
import { useRouter } from 'next/navigation';

export interface User {
  id: string;
  email: string;
  name?: string;
  tier: string;
  isVerified: boolean;
  role: string;
}

export function useAuth() {
  const { data: session, status } = useSession();
  const router = useRouter();

  const signIn = async (email: string, password: string): Promise<{ ok: boolean; error?: string }> => {
    const result = await nextAuthSignIn('credentials', {
      email,
      password,
      redirect: false,
    });

    if (result?.error) {
      return { ok: false, error: result.error };
    }

    if (result?.ok) {
      router.push('/dashboard');
      return { ok: true };
    }

    return { ok: false, error: 'Unknown error' };
  };

  const signInWithGoogle = async (): Promise<void> => {
    await nextAuthSignIn('google', {
      callbackUrl: '/dashboard',
    });
  };

  const signOut = async (): Promise<void> => {
    await nextAuthSignOut({
      redirect: false,
    });
    router.push('/login');
  };

  return {
    user: session?.user as User | undefined,
    isAuthenticated: !!session?.user,
    isLoading: status === 'loading',
    signIn,
    signInWithGoogle,
    signOut,
  };
}

// For server components
export { getServerSession } from 'next-auth';
export { authOptions } from '@/app/api/auth/[...nextauth]/route';
```

---

### 4.6 Updated API Client

**File**: `frontend/lib/api/client.ts`

```typescript
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export class ApiError extends Error {
  constructor(
    public status: number,
    public statusText: string,
    message?: string
  ) {
    super(message || statusText);
    this.name = 'ApiError';
  }
}

export async function apiClient<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;

  try {
    const response = await fetch(url, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options?.headers,
      },
      credentials: 'include',  // Send httpOnly cookies automatically
    });

    if (!response.ok) {
      // Handle 401 Unauthorized - session expired
      if (response.status === 401) {
        // Redirect to login on client side
        if (typeof window !== 'undefined') {
          window.location.href = '/auth/signin?callbackUrl=' +
            encodeURIComponent(window.location.pathname);
        }
        throw new ApiError(401, 'Unauthorized', 'Session expired. Please log in again.');
      }

      const errorData = await response.json().catch(() => ({}));
      let errorMessage = errorData.detail || response.statusText;

      // Handle validation errors
      if (Array.isArray(errorData.detail)) {
        errorMessage = errorData.detail
          .map((err: any) => err.msg || err.message)
          .join(', ');
      }

      throw new ApiError(response.status, response.statusText, errorMessage);
    }

    // Handle empty responses
    const contentType = response.headers.get('content-type');
    if (response.status === 204 || !contentType?.includes('application/json')) {
      return {} as T;
    }

    return response.json();
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    throw new Error(`Failed to connect to server: ${url}`);
  }
}
```

---

### 4.7 SessionProvider Setup

**File**: `frontend/app/providers.tsx`

```typescript
'use client';

import { SessionProvider } from 'next-auth/react';
import { ReactNode } from 'react';

interface ProvidersProps {
  children: ReactNode;
}

export function Providers({ children }: ProvidersProps) {
  return (
    <SessionProvider
      refetchInterval={5 * 60}  // Refetch session every 5 minutes
      refetchOnWindowFocus={true}  // Refetch when window regains focus
    >
      {children}
    </SessionProvider>
  );
}
```

**Update**: `frontend/app/layout.tsx`

```typescript
import { Providers } from './providers';

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <Providers>
          {children}
        </Providers>
      </body>
    </html>
  );
}
```

---

### 4.8 Route Protection Middleware

**File**: `frontend/middleware.ts`

```typescript
import { withAuth } from 'next-auth/middleware';
import { NextResponse } from 'next/server';

export default withAuth(
  function middleware(req) {
    // Custom middleware logic if needed
    return NextResponse.next();
  },
  {
    callbacks: {
      authorized: ({ token, req }) => {
        // Public routes that don't require auth
        const publicPaths = [
          '/',
          '/login',
          '/register',
          '/auth/signin',
          '/auth/signout',
          '/auth/error',
          '/auth/reset-password',
          '/api/auth',
          '/library',  // Public library
        ];

        const isPublicPath = publicPaths.some(path =>
          req.nextUrl.pathname === path ||
          req.nextUrl.pathname.startsWith('/api/auth/') ||
          req.nextUrl.pathname.startsWith('/library/')
        );

        if (isPublicPath) {
          return true;
        }

        // All other routes require authentication
        return !!token;
      },
    },
    pages: {
      signIn: '/auth/signin',
    },
  }
);

export const config = {
  matcher: [
    /*
     * Match all request paths except:
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     * - public folder
     */
    '/((?!_next/static|_next/image|favicon.ico|public/).*)',
  ],
};
```

---

### 4.9 Custom Sign-In Page

**File**: `frontend/app/(auth)/auth/signin/page.tsx`

```typescript
'use client';

import { useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { signIn } from 'next-auth/react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Separator } from '@/components/ui/separator';
import Link from 'next/link';

export default function SignInPage() {
  const searchParams = useSearchParams();
  const callbackUrl = searchParams.get('callbackUrl') || '/dashboard';
  const error = searchParams.get('error');

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const handleCredentialsSignIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setFormError(null);

    const result = await signIn('credentials', {
      email,
      password,
      redirect: false,
      callbackUrl,
    });

    if (result?.error) {
      setFormError('Invalid email or password');
      setIsLoading(false);
    } else if (result?.ok) {
      window.location.href = callbackUrl;
    }
  };

  const handleGoogleSignIn = () => {
    signIn('google', { callbackUrl });
  };

  return (
    <div className="flex min-h-screen items-center justify-center">
      <Card className="w-full max-w-md">
        <CardHeader className="space-y-1">
          <CardTitle className="text-2xl font-bold">Sign in</CardTitle>
          <CardDescription>
            Choose your preferred sign-in method
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {(error || formError) && (
            <Alert variant="destructive">
              <AlertDescription>
                {formError || 'An error occurred. Please try again.'}
              </AlertDescription>
            </Alert>
          )}

          <Button
            variant="outline"
            className="w-full"
            onClick={handleGoogleSignIn}
          >
            <svg className="mr-2 h-4 w-4" viewBox="0 0 24 24">
              {/* Google icon SVG */}
            </svg>
            Continue with Google
          </Button>

          <div className="relative">
            <div className="absolute inset-0 flex items-center">
              <Separator className="w-full" />
            </div>
            <div className="relative flex justify-center text-xs uppercase">
              <span className="bg-background px-2 text-muted-foreground">
                Or continue with
              </span>
            </div>
          </div>

          <form onSubmit={handleCredentialsSignIn} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                placeholder="name@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="password">Password</Label>
                <Link
                  href="/auth/reset-password"
                  className="text-sm text-muted-foreground hover:underline"
                >
                  Forgot password?
                </Link>
              </div>
              <Input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            <Button type="submit" className="w-full" disabled={isLoading}>
              {isLoading ? 'Signing in...' : 'Sign in'}
            </Button>
          </form>

          <p className="text-center text-sm text-muted-foreground">
            Don't have an account?{' '}
            <Link href="/register" className="underline hover:text-primary">
              Sign up
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
```

---

### 4.10 TypeScript Type Declarations

**File**: `frontend/types/next-auth.d.ts`

```typescript
import { DefaultSession, DefaultUser } from 'next-auth';
import { JWT, DefaultJWT } from 'next-auth/jwt';

declare module 'next-auth' {
  interface Session {
    user: {
      id: string;
      tier: string;
      isVerified: boolean;
      role: string;
    } & DefaultSession['user'];
  }

  interface User extends DefaultUser {
    tier: string;
    isVerified: boolean;
    role: string;
  }
}

declare module 'next-auth/jwt' {
  interface JWT extends DefaultJWT {
    id: string;
    tier: string;
    isVerified: boolean;
    role: string;
  }
}
```

---

### 4.11 Environment Variables

**Add to** `.env.local`:

```bash
# NextAuth.js Configuration
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=<generate-with-openssl-rand-base64-32>

# Google OAuth
GOOGLE_CLIENT_ID=<from-google-cloud-console>
GOOGLE_CLIENT_SECRET=<from-google-cloud-console>

# API URL (existing)
NEXT_PUBLIC_API_URL=http://localhost:8000
```

**Add to** `.env.example`:

```bash
# NextAuth.js Configuration
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=your-secret-key-at-least-32-characters

# Google OAuth
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
```

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 80%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `frontend/tests/unit/hooks/useAuth.test.ts`

```typescript
import { renderHook, waitFor } from '@testing-library/react';
import { useAuth } from '@/lib/hooks/useAuth';
import { SessionProvider } from 'next-auth/react';

// Mock NextAuth
jest.mock('next-auth/react', () => ({
  useSession: jest.fn(),
  signIn: jest.fn(),
  signOut: jest.fn(),
  SessionProvider: ({ children }) => children,
}));

describe('useAuth', () => {
  it('returns user when session exists', async () => {
    const mockSession = {
      user: {
        id: '123',
        email: 'test@example.com',
        name: 'Test User',
        tier: 'free',
        isVerified: true,
        role: 'user',
      },
    };

    (useSession as jest.Mock).mockReturnValue({
      data: mockSession,
      status: 'authenticated',
    });

    const { result } = renderHook(() => useAuth());

    expect(result.current.user).toEqual(mockSession.user);
    expect(result.current.isAuthenticated).toBe(true);
    expect(result.current.isLoading).toBe(false);
  });

  it('returns null when no session', () => {
    (useSession as jest.Mock).mockReturnValue({
      data: null,
      status: 'unauthenticated',
    });

    const { result } = renderHook(() => useAuth());

    expect(result.current.user).toBeUndefined();
    expect(result.current.isAuthenticated).toBe(false);
  });

  it('shows loading state during session fetch', () => {
    (useSession as jest.Mock).mockReturnValue({
      data: null,
      status: 'loading',
    });

    const { result } = renderHook(() => useAuth());

    expect(result.current.isLoading).toBe(true);
  });
});
```

---

### 5.2 Integration Tests (E2E)

**Test File**: `frontend/tests/e2e/specs/auth-nextauth.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('NextAuth.js Authentication', () => {
  test('login with email/password', async ({ page }) => {
    await page.goto('/auth/signin');

    await page.fill('input[id="email"]', 'test@example.com');
    await page.fill('input[id="password"]', 'password123');
    await page.click('button[type="submit"]');

    // Should redirect to dashboard
    await expect(page).toHaveURL('/dashboard');

    // Should see user's name in navigation
    await expect(page.locator('nav')).toContainText('Test');
  });

  test('session persists across page refresh', async ({ page }) => {
    // Login first
    await page.goto('/auth/signin');
    await page.fill('input[id="email"]', 'test@example.com');
    await page.fill('input[id="password"]', 'password123');
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL('/dashboard');

    // Refresh page
    await page.reload();

    // Should still be logged in
    await expect(page).toHaveURL('/dashboard');
  });

  test('logout clears session', async ({ page }) => {
    // Login first
    await page.goto('/auth/signin');
    await page.fill('input[id="email"]', 'test@example.com');
    await page.fill('input[id="password"]', 'password123');
    await page.click('button[type="submit"]');

    // Logout
    await page.click('button:has-text("Sign out")');

    // Should redirect to login
    await expect(page).toHaveURL('/auth/signin');

    // Should not have session cookie
    const cookies = await page.context().cookies();
    const sessionCookie = cookies.find(c => c.name === 'podforger-session');
    expect(sessionCookie).toBeUndefined();
  });

  test('protected page redirects to login', async ({ page }) => {
    await page.goto('/dashboard/podcasts');

    // Should redirect to login
    await expect(page).toHaveURL(/\/auth\/signin/);
  });

  test('no localStorage token after login', async ({ page }) => {
    await page.goto('/auth/signin');
    await page.fill('input[id="email"]', 'test@example.com');
    await page.fill('input[id="password"]', 'password123');
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL('/dashboard');

    // Check localStorage is empty of JWT tokens
    const token = await page.evaluate(() =>
      localStorage.getItem('access_token')
    );
    expect(token).toBeNull();
  });

  test('session cookie is httpOnly', async ({ page }) => {
    await page.goto('/auth/signin');
    await page.fill('input[id="email"]', 'test@example.com');
    await page.fill('input[id="password"]', 'password123');
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL('/dashboard');

    const cookies = await page.context().cookies();
    const sessionCookie = cookies.find(c => c.name === 'podforger-session');

    expect(sessionCookie).toBeDefined();
    expect(sessionCookie?.httpOnly).toBe(true);
    expect(sessionCookie?.sameSite).toBe('Lax');
  });
});
```

---

## 6. Security Considerations

### Security Requirements
- [x] **httpOnly Cookies**: JWT inaccessible to JavaScript
- [x] **SameSite=lax**: CSRF protection
- [x] **Secure=true**: HTTPS only in production
- [x] **No localStorage**: Zero JWT tokens in client storage

### 6.1 Security Verification Checklist

- [ ] `grep -r "localStorage" frontend/` returns ZERO JWT-related matches
- [ ] Session cookie has `httpOnly=true`
- [ ] Session cookie has `sameSite=lax`
- [ ] Session cookie has `secure=true` (production)
- [ ] All API calls use `credentials: 'include'`
- [ ] Protected routes redirect to login

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Login Flow | < 2s | E2E test timing |
| Session Check | < 100ms | useSession() response |
| OAuth Redirect | < 3s | E2E test timing |
| Page Load (authenticated) | < 500ms | Lighthouse |

---

## 8. Rollback Plan

### Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Restore localStorage Auth**
- Revert `useAuth.ts` to use localStorage
- Revert `client.ts` to use Authorization header
- Remove NextAuth.js routes

**Step 3: Verify Application**
```bash
npm run build
npm run test
```

---

## 9. Acceptance Criteria

### Functional Criteria
- [ ] Users can login with email/password
- [ ] Users can login with Google OAuth
- [ ] Session persists across browser tabs
- [ ] Session persists after page refresh
- [ ] Logout clears session immediately
- [ ] Protected pages redirect to login
- [ ] Callback URL preserved after login

### Security Criteria
- [ ] No JWT tokens in localStorage
- [ ] Session cookie is httpOnly
- [ ] Session cookie has SameSite=lax
- [ ] All API calls include credentials

---

## 10. Definition of Done

### Code Quality
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (unit + E2E)
- [ ] Test coverage ≥ 80% for auth code
- [ ] No ESLint errors
- [ ] No TypeScript errors
- [ ] No console.log statements in production code

### Documentation
- [ ] This design document complete
- [ ] TypeScript types documented
- [ ] Environment variables documented
- [ ] README updated with auth setup instructions

### Security
- [ ] Zero localStorage JWT references
- [ ] httpOnly cookies verified
- [ ] E2E security tests pass

### Code Review
- [ ] Implementation report generated
- [ ] Code review PASSED
- [ ] All review issues resolved

---

## Cross-References

### Related Documents
- **Backend Design**: `docs/design/DD-F070-NextAuth-Migration-Backend.md`
- **Implementation Prompt**: `docs/prompts/F070-frontend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F070-frontend-review-prompt.md`
- **Agent Launch**: `docs/prompts/F070-agent-launch.md`

### Git Branch
- **Branch Name**: `feature/F070-nextauth-migration`

---

**Document End**
