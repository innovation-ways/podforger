# F071 Frontend Implementation Prompt

**Feature**: NextAuth Authentication Cleanup - Remove Legacy FastAPI-Users
**Phase**: Frontend Implementation (Phases 4, 6)
**Workflow**: Workflow A - Full Pipeline

---

## Your Role

You are an AI Frontend Developer Agent implementing the frontend component of the NextAuth authentication cleanup for PodForger (Feature F071).

## Your Task

1. Create an API proxy for the admin panel (React-Admin) to forward requests with cookies
2. Remove Bearer token logic from admin data provider and auth provider
3. Remove `accessToken` from NextAuth session
4. Implement admin user redirect logic (admin → /admin, regular → /dashboard)

---

## MANDATORY: Read These Documents First

Before writing ANY code, read these documents completely:

1. **Design Document**: `docs/design/DD-F071-NextAuth-Cleanup.md` (Sections 3.2, 4.4, 4.6, 5)
2. **Current Auth Provider**: `frontend/src/admin/authProvider.ts`
3. **Current Data Provider**: `frontend/src/admin/dataProvider.ts`
4. **NextAuth Config**: `frontend/app/api/auth/[...nextauth]/route.ts`
5. **NextAuth Types**: `frontend/types/next-auth.d.ts`
6. **CLAUDE.md** for project conventions

---

## Implementation Requirements

### TDD for Frontend

1. Write E2E tests using Playwright
2. Write unit tests using Jest/Testing Library
3. Verify no `accessToken` in session
4. Verify no Bearer token in requests

### Type Safety

- `npm run type-check` must pass
- `npm run lint` must pass

---

## Phase 4: Create Admin API Proxy

### Step 4.1: Create API Route Handler

**Create file**: `frontend/app/api/admin/[...path]/route.ts`

```typescript
/**
 * Admin API Proxy Route Handler
 *
 * F071: Forwards admin panel requests to FastAPI backend with cookies.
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
```

### Step 4.2: Update Data Provider

**File**: `frontend/src/admin/dataProvider.ts`

```typescript
/**
 * React-Admin Data Provider
 *
 * F071: Updated to use local API proxy instead of direct backend calls.
 * No more Bearer tokens - authentication via httpOnly cookies.
 */

import { DataProvider, fetchUtils } from 'react-admin';
import queryString from 'query-string';

// BEFORE: Direct backend URL
// const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

// AFTER: Use local proxy (F071)
const apiUrl = '/api';

interface HttpClientOptions {
  headers?: Headers;
  method?: string;
  body?: string;
}

/**
 * HTTP client for admin requests.
 *
 * F071: Removed Bearer token logic. Cookies are sent automatically
 * via credentials: 'include'.
 */
const httpClient = async (url: string, options: HttpClientOptions = {}) => {
  if (!options.headers) {
    options.headers = new Headers({ Accept: 'application/json' });
  }

  // REMOVED (F071): Bearer token logic
  // const session = await getNextAuthSession();
  // if (session?.accessToken) {
  //   options.headers.set('Authorization', `Bearer ${session.accessToken}`);
  // }

  return fetchUtils.fetchJson(url, {
    ...options,
    credentials: 'include', // Cookies sent automatically
  });
};

// ... rest of data provider (unchanged) ...
```

**Changes Summary**:

1. Change `apiUrl` from `process.env.NEXT_PUBLIC_API_URL + '/api/v1'` to `'/api'`
2. Remove `getNextAuthSession()` function import/call
3. Remove Bearer token header setting
4. Keep `credentials: 'include'`

### Step 4.3: Update Auth Provider

**File**: `frontend/src/admin/authProvider.ts`

```typescript
/**
 * React-Admin Auth Provider
 *
 * F071: NextAuth.js Migration Cleanup
 * Uses NextAuth session for authentication - NO Bearer tokens.
 * Session validated server-side by API proxy.
 */

import { AuthProvider } from 'react-admin';

/**
 * Helper function to get NextAuth session via API endpoint
 */
async function getNextAuthSession(): Promise<{
  user?: { role?: string; isSuperuser?: boolean };
} | null> {
  try {
    const response = await fetch('/api/auth/session');
    if (response.ok) {
      const session = await response.json();
      if (session && session.user) {
        return session;
      }
    }
    return null;
  } catch {
    return null;
  }
}

// REMOVED (F071): getAuthHeaders function - no longer needed

export const authProvider: AuthProvider = {
  /**
   * Called when user attempts to log in.
   * Redirects to NextAuth sign-in page.
   */
  login: async () => {
    window.location.href = '/auth/signin?callbackUrl=/admin';
    return Promise.resolve();
  },

  /**
   * Called when user clicks logout.
   */
  logout: async () => {
    window.location.href = '/api/auth/signout?callbackUrl=/';
    return Promise.resolve();
  },

  /**
   * Called when API returns 401 or 403.
   */
  checkError: async ({ status }: { status: number }) => {
    if (status === 401 || status === 403) {
      return Promise.reject();
    }
    return Promise.resolve();
  },

  /**
   * Called when user navigates to protected page.
   * Validates session and checks admin role.
   */
  checkAuth: async () => {
    const session = await getNextAuthSession();

    if (!session?.user) {
      return Promise.reject();
    }

    // Check admin role from session
    const userRole = session.user.role as string;
    const isSuperuser = session.user.isSuperuser;

    if (userRole !== 'admin' && userRole !== 'superadmin' && !isSuperuser) {
      return Promise.reject({ message: 'Admin access required' });
    }

    return Promise.resolve();
  },

  /**
   * Called to get user identity.
   */
  getIdentity: async () => {
    const session = await getNextAuthSession();

    if (!session?.user) {
      return Promise.reject();
    }

    return Promise.resolve({
      id: (session.user as any).id || 'unknown',
      fullName: (session.user as any).email || 'Admin User',
      avatar: undefined,
    });
  },

  /**
   * Called to get user permissions.
   */
  getPermissions: async () => {
    const session = await getNextAuthSession();

    if (!session?.user) {
      return Promise.reject();
    }

    return Promise.resolve(session.user.role);
  },
};
```

**Changes Summary**:

1. Remove `getAuthHeaders()` function entirely
2. Remove `currentUser` variable and `/api/v1/users/me` fetch
3. Simplify `checkAuth` to only check session
4. Remove `accessToken` references

---

## Phase 6: Remove `accessToken` from Session

### Step 6.1: Update NextAuth Configuration

**File**: `frontend/app/api/auth/[...nextauth]/route.ts`

Find the callbacks section and update:

```typescript
callbacks: {
  async jwt({ token, user }) {
    if (user) {
      token.userId = user.id;
      token.role = user.role;
      token.isSuperuser = user.isSuperuser;
      // REMOVED (F071): token.accessToken = ...
    }
    return token;
  },

  async session({ session, token }) {
    if (session.user) {
      (session.user as any).id = token.userId as string;
      (session.user as any).role = token.role as string;
      (session.user as any).isSuperuser = token.isSuperuser as boolean;
    }
    // REMOVED (F071): session.accessToken = ...
    return session;
  },

  async redirect({ url, baseUrl }) {
    // Handle post-login redirect
    if (url.startsWith(baseUrl)) {
      return url;
    }
    return baseUrl;
  },
},
```

### Step 6.2: Update TypeScript Types

**File**: `frontend/types/next-auth.d.ts`

```typescript
import 'next-auth';
import { DefaultSession } from 'next-auth';

declare module 'next-auth' {
  interface Session {
    user: {
      id: string;
      role: string;
      isSuperuser: boolean;
    } & DefaultSession['user'];
    // REMOVED (F071): accessToken: string;
  }

  interface User {
    id: string;
    role: string;
    isSuperuser: boolean;
  }
}

declare module 'next-auth/jwt' {
  interface JWT {
    userId: string;
    role: string;
    isSuperuser: boolean;
    // REMOVED (F071): accessToken: string;
  }
}
```

### Step 6.3: Search and Remove `accessToken` References

Search the codebase for any remaining `accessToken` references:

```bash
grep -r "accessToken" frontend/
grep -r "session\.accessToken" frontend/
```

Update or remove any found references.

---

## Admin User Redirect Logic

### Step: Update Sign-In Page

**File**: `frontend/app/(auth)/auth/signin/page.tsx`

After successful login, redirect based on role:

```typescript
'use client';

import { signIn, getSession } from 'next-auth/react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useState } from 'react';

export default function SignInPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const callbackUrl = searchParams.get('callbackUrl');
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);

    const result = await signIn('credentials', {
      redirect: false,
      email: formData.get('email'),
      password: formData.get('password'),
    });

    if (result?.error) {
      setError('Invalid email or password');
      return;
    }

    if (result?.ok) {
      // Get updated session with user role
      const session = await getSession();
      const userRole = (session?.user as any)?.role;
      const isSuperuser = (session?.user as any)?.isSuperuser;

      // Determine redirect URL
      let redirectUrl = callbackUrl || '/dashboard';

      // Admin users go to /admin (unless specific callback provided)
      if (!callbackUrl) {
        if (userRole === 'admin' || userRole === 'superadmin' || isSuperuser) {
          redirectUrl = '/admin';
        }
      }

      router.push(redirectUrl);
    }
  };

  // ... rest of component
}
```

---

## Test Requirements

### E2E Tests

**Create file**: `frontend/tests/e2e/specs/admin-proxy.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Admin Panel API Proxy (F071)', () => {
  test.beforeEach(async ({ page }) => {
    // Login as admin user
    await page.goto('/auth/signin');
    await page.fill('[name="email"]', 'admin@example.com');
    await page.fill('[name="password"]', 'adminpassword');
    await page.click('button[type="submit"]');

    // Wait for redirect to admin
    await page.waitForURL('/admin');
  });

  test('admin panel loads without Bearer token', async ({ page }) => {
    // Navigate to admin users page
    await page.goto('/admin/users');

    // Verify page loaded
    await expect(page.locator('text=Users')).toBeVisible();

    // Verify no Authorization header in network requests
    const requests: string[] = [];
    page.on('request', (request) => {
      const authHeader = request.headers()['authorization'];
      if (authHeader) {
        requests.push(`${request.url()}: ${authHeader}`);
      }
    });

    // Trigger a data fetch
    await page.reload();
    await page.waitForLoadState('networkidle');

    // No Bearer tokens should be found
    expect(requests.filter(r => r.includes('Bearer'))).toHaveLength(0);
  });

  test('admin requests use proxy URL', async ({ page }) => {
    const proxyRequests: string[] = [];

    page.on('request', (request) => {
      if (request.url().includes('/api/admin/')) {
        proxyRequests.push(request.url());
      }
    });

    await page.goto('/admin/users');
    await page.waitForLoadState('networkidle');

    // Verify requests go through proxy
    expect(proxyRequests.length).toBeGreaterThan(0);
    expect(proxyRequests.every(url => url.startsWith('http://localhost:3000/api/admin/'))).toBe(true);
  });

  test('non-admin user cannot access admin panel', async ({ page }) => {
    // Logout
    await page.goto('/api/auth/signout');

    // Login as regular user
    await page.goto('/auth/signin');
    await page.fill('[name="email"]', 'user@example.com');
    await page.fill('[name="password"]', 'userpassword');
    await page.click('button[type="submit"]');

    // Try to access admin
    await page.goto('/admin');

    // Should be redirected or see error
    const url = page.url();
    expect(url).not.toContain('/admin');
  });
});
```

**Create file**: `frontend/tests/e2e/specs/admin-redirect.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Admin User Redirect (F071)', () => {
  test('admin user redirects to /admin after login', async ({ page }) => {
    await page.goto('/auth/signin');
    await page.fill('[name="email"]', 'admin@example.com');
    await page.fill('[name="password"]', 'adminpassword');
    await page.click('button[type="submit"]');

    // Should redirect to admin
    await page.waitForURL('/admin');
    expect(page.url()).toContain('/admin');
  });

  test('regular user redirects to /dashboard after login', async ({ page }) => {
    await page.goto('/auth/signin');
    await page.fill('[name="email"]', 'user@example.com');
    await page.fill('[name="password"]', 'userpassword');
    await page.click('button[type="submit"]');

    // Should redirect to dashboard
    await page.waitForURL('/dashboard');
    expect(page.url()).toContain('/dashboard');
  });

  test('callback URL overrides role-based redirect', async ({ page }) => {
    await page.goto('/auth/signin?callbackUrl=/dashboard/podcasts');
    await page.fill('[name="email"]', 'admin@example.com');
    await page.fill('[name="password"]', 'adminpassword');
    await page.click('button[type="submit"]');

    // Should honor callback URL
    await page.waitForURL('/dashboard/podcasts');
    expect(page.url()).toContain('/dashboard/podcasts');
  });
});
```

### Unit Tests

**Create file**: `frontend/tests/unit/admin/authProvider.test.ts`

```typescript
import { authProvider } from '@/src/admin/authProvider';

// Mock fetch
global.fetch = jest.fn();

describe('authProvider (F071)', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('checkAuth', () => {
    it('should resolve for admin user', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({
          user: { role: 'admin', isSuperuser: false },
        }),
      });

      await expect(authProvider.checkAuth({})).resolves.toBeUndefined();
    });

    it('should reject for non-admin user', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({
          user: { role: 'user', isSuperuser: false },
        }),
      });

      await expect(authProvider.checkAuth({})).rejects.toEqual({
        message: 'Admin access required',
      });
    });

    it('should not use Bearer token', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({
          user: { role: 'admin' },
        }),
      });

      await authProvider.checkAuth({});

      // Verify no Authorization header
      const fetchCalls = (global.fetch as jest.Mock).mock.calls;
      fetchCalls.forEach(([url, options]) => {
        expect(options?.headers?.Authorization).toBeUndefined();
      });
    });
  });
});
```

---

## Success Criteria

### Security Verification

1. **No Bearer Tokens**: Network requests from admin panel contain no `Authorization: Bearer` headers
2. **Cookie-Only Auth**: All authentication via httpOnly session cookies
3. **No accessToken in Session**: `session.accessToken` does not exist

### Verification Commands

```bash
# Check for accessToken references
grep -r "accessToken" frontend/src/
grep -r "session.accessToken" frontend/

# Should return NO results

# Check for Bearer token in auth/data providers
grep -r "Bearer" frontend/src/admin/

# Should return NO results
```

### Test Requirements

- [ ] All E2E tests pass
- [ ] All unit tests pass
- [ ] `npm run type-check` passes
- [ ] `npm run lint` passes

### Verification Checklist

- [ ] API proxy created at `frontend/app/api/admin/[...path]/route.ts`
- [ ] Data provider uses `/api` URL (not direct backend)
- [ ] Data provider has no Bearer token logic
- [ ] Auth provider has no `getAuthHeaders` function
- [ ] Auth provider has no `/api/v1/users/me` fetch
- [ ] NextAuth config has no `accessToken` in callbacks
- [ ] TypeScript types have no `accessToken` property
- [ ] Admin user redirects to `/admin` after login
- [ ] Regular user redirects to `/dashboard` after login
- [ ] No `accessToken` references in codebase

---

## Output

When complete, generate an implementation report at:
`docs/reports/F071-frontend-implementation-report.md`

Include:
- Files created/modified
- Test results
- Security verification results (no Bearer tokens, no accessToken)
- Any blockers or decisions made

---

## Important Notes

1. **Backend must be done first** - Ensure F071 backend implementation is complete
2. **Test the proxy** - Verify admin panel works through proxy before removing Bearer
3. **Check admin login flow** - Verify admin redirect works
4. **Run full test suite** - Don't break existing functionality

Begin by reading the design document, then proceed with implementation starting with Phase 4.
