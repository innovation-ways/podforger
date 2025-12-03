# F070 Frontend Implementation Prompt

**Feature**: NextAuth.js Migration - Frontend Component
**Design Document**: `docs/design/DD-F070-NextAuth-Migration-Frontend.md`
**Workflow**: Workflow A - Full Pipeline (Phase 3: Implementation)

---

## Agent Instructions

You are an **AI Frontend Developer Agent** implementing NextAuth.js for the PodForger Next.js application.

### Primary Objective
Replace the current localStorage JWT authentication with NextAuth.js session-based authentication using httpOnly cookies. This eliminates XSS token theft vulnerabilities.

---

## MANDATORY: Read These Documents First

Before writing ANY code, you MUST read and understand:

1. **Design Document**: `docs/design/DD-F070-NextAuth-Migration-Frontend.md` - Complete technical specification
2. **Backend Design**: `docs/design/DD-F070-NextAuth-Migration-Backend.md` - Backend API contracts
3. **CLAUDE.md**: Project conventions and standards
4. **Current Auth Implementation**:
   - `frontend/lib/hooks/useAuth.ts` - Current auth hook
   - `frontend/lib/api/client.ts` - Current API client
   - `frontend/lib/api/endpoints.ts` - Auth endpoints

---

## Implementation Requirements

### Phase 1: Install Dependencies

```bash
cd frontend
npm install next-auth@4
npm install -D @types/next-auth
```

Note: Use NextAuth v4 for Next.js 16 App Router compatibility.

---

### Phase 2: NextAuth.js Route Handler (TDD)

**Create**: `frontend/app/api/auth/[...nextauth]/route.ts`

**Tests First** (`frontend/tests/unit/auth/nextauth-config.test.ts`):
```typescript
import { authOptions } from '@/app/api/auth/[...nextauth]/route';

describe('NextAuth Configuration', () => {
  it('has credentials provider configured', () => {
    const providers = authOptions.providers;
    const credentialsProvider = providers.find(p => p.id === 'credentials');
    expect(credentialsProvider).toBeDefined();
  });

  it('has google provider configured', () => {
    const providers = authOptions.providers;
    const googleProvider = providers.find(p => p.id === 'google');
    expect(googleProvider).toBeDefined();
  });

  it('uses jwt session strategy', () => {
    expect(authOptions.session?.strategy).toBe('jwt');
  });

  it('sets 30-day session max age', () => {
    expect(authOptions.session?.maxAge).toBe(30 * 24 * 60 * 60);
  });

  it('configures httpOnly session cookie', () => {
    expect(authOptions.cookies?.sessionToken?.options?.httpOnly).toBe(true);
  });

  it('configures sameSite lax cookie', () => {
    expect(authOptions.cookies?.sessionToken?.options?.sameSite).toBe('lax');
  });

  it('names cookie podforger-session', () => {
    expect(authOptions.cookies?.sessionToken?.name).toBe('podforger-session');
  });
});
```

**Implementation** (see Design Document Section 4.4 for full code):
- Credentials provider calling FastAPI `/auth/jwt/login`
- Google provider for OAuth
- JWT session strategy with 30-day expiration
- httpOnly cookie named `podforger-session`
- Custom callbacks for JWT and session enrichment
- SignIn callback for Google OAuth backend sync

---

### Phase 3: TypeScript Type Declarations

**Create**: `frontend/types/next-auth.d.ts`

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

### Phase 4: SessionProvider Setup

**Create**: `frontend/app/providers.tsx`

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
      refetchInterval={5 * 60}
      refetchOnWindowFocus={true}
    >
      {children}
    </SessionProvider>
  );
}
```

**Modify**: `frontend/app/layout.tsx`

Wrap children with `<Providers>`:
```typescript
import { Providers } from './providers';

export default function RootLayout({ children }) {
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

### Phase 5: Update useAuth Hook (TDD)

**Rewrite**: `frontend/lib/hooks/useAuth.ts`

**Tests First** (`frontend/tests/unit/hooks/useAuth.test.ts`):
```typescript
import { renderHook, act } from '@testing-library/react';
import { useSession, signIn, signOut } from 'next-auth/react';
import { useAuth } from '@/lib/hooks/useAuth';

// Mock NextAuth
jest.mock('next-auth/react', () => ({
  useSession: jest.fn(),
  signIn: jest.fn(),
  signOut: jest.fn(),
}));

// Mock router
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
  }),
}));

describe('useAuth', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('returns user when session exists', () => {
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
  });

  it('returns undefined user when no session', () => {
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

  it('signIn calls nextAuthSignIn with credentials', async () => {
    (signIn as jest.Mock).mockResolvedValue({ ok: true, error: null });
    (useSession as jest.Mock).mockReturnValue({
      data: null,
      status: 'unauthenticated',
    });

    const { result } = renderHook(() => useAuth());

    await act(async () => {
      await result.current.signIn('test@example.com', 'password123');
    });

    expect(signIn).toHaveBeenCalledWith('credentials', {
      email: 'test@example.com',
      password: 'password123',
      redirect: false,
    });
  });

  it('signOut calls nextAuthSignOut', async () => {
    (signOut as jest.Mock).mockResolvedValue(undefined);
    (useSession as jest.Mock).mockReturnValue({
      data: { user: { id: '123' } },
      status: 'authenticated',
    });

    const { result } = renderHook(() => useAuth());

    await act(async () => {
      await result.current.signOut();
    });

    expect(signOut).toHaveBeenCalledWith({ redirect: false });
  });

  it('does not access localStorage', () => {
    const localStorageSpy = jest.spyOn(Storage.prototype, 'getItem');

    (useSession as jest.Mock).mockReturnValue({
      data: null,
      status: 'unauthenticated',
    });

    renderHook(() => useAuth());

    expect(localStorageSpy).not.toHaveBeenCalled();
  });
});
```

**Implementation** (see Design Document Section 4.5):
- Replace localStorage logic with `useSession()`
- Implement `signIn()` using `nextAuthSignIn('credentials', ...)`
- Implement `signInWithGoogle()` using `nextAuthSignIn('google', ...)`
- Implement `signOut()` using `nextAuthSignOut()`

---

### Phase 6: Update API Client (TDD)

**Rewrite**: `frontend/lib/api/client.ts`

**Tests First** (`frontend/tests/unit/api/client.test.ts`):
```typescript
import { apiClient, ApiError } from '@/lib/api/client';

// Mock fetch
global.fetch = jest.fn();

describe('apiClient', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('includes credentials: include in fetch options', async () => {
    (fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ data: 'test' }),
      headers: new Headers({ 'content-type': 'application/json' }),
    });

    await apiClient('/test');

    expect(fetch).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        credentials: 'include',
      })
    );
  });

  it('does not include Authorization header', async () => {
    (fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({}),
      headers: new Headers({ 'content-type': 'application/json' }),
    });

    await apiClient('/test');

    const fetchCall = (fetch as jest.Mock).mock.calls[0];
    const headers = fetchCall[1].headers;
    expect(headers['Authorization']).toBeUndefined();
  });

  it('does not access localStorage', async () => {
    const localStorageSpy = jest.spyOn(Storage.prototype, 'getItem');

    (fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({}),
      headers: new Headers({ 'content-type': 'application/json' }),
    });

    await apiClient('/test');

    expect(localStorageSpy).not.toHaveBeenCalled();
  });

  it('handles 401 by redirecting to signin', async () => {
    const originalLocation = window.location;
    delete (window as any).location;
    window.location = { href: '' } as Location;

    (fetch as jest.Mock).mockResolvedValue({
      ok: false,
      status: 401,
      statusText: 'Unauthorized',
      json: () => Promise.resolve({ detail: 'Not authenticated' }),
    });

    await expect(apiClient('/test')).rejects.toThrow(ApiError);
    expect(window.location.href).toContain('/auth/signin');

    window.location = originalLocation;
  });
});
```

**Implementation** (see Design Document Section 4.6):
- Remove ALL localStorage access
- Remove Authorization header
- Add `credentials: 'include'` to all fetch calls
- Handle 401 with redirect to `/auth/signin`

---

### Phase 7: Remove localStorage from Components

**Files to Modify**:

1. `frontend/components/episodes/UnifiedAudioPlayer.tsx` (line 251)
2. `frontend/components/episodes/WaveformAudioPlayer.tsx` (line 138)
3. `frontend/lib/hooks/usePodcasts.ts` (lines 183, 225)
4. `frontend/lib/hooks/useRecentEpisodes.ts` (line 28)
5. `frontend/src/services/audioService.ts` (line 17)

**For Each File**:
1. Remove `localStorage.getItem('access_token')`
2. Remove Authorization header construction
3. Use `credentials: 'include'` instead
4. For hooks that check authentication, use `useSession()` instead

**Example Transform**:
```typescript
// BEFORE (UnifiedAudioPlayer.tsx:251)
const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
const headers = token ? { Authorization: `Bearer ${token}` } : {};

// AFTER
// No token needed - cookies sent automatically with credentials: 'include'
const response = await fetch(audioUrl, { credentials: 'include' });
```

---

### Phase 8: Route Protection Middleware

**Create/Update**: `frontend/middleware.ts`

**Tests** (`frontend/tests/unit/middleware.test.ts`):
```typescript
import { NextRequest, NextResponse } from 'next/server';

describe('Auth Middleware', () => {
  it('allows public routes without auth', () => {
    const publicPaths = ['/', '/login', '/register', '/library'];
    // Test each path allows access
  });

  it('redirects protected routes to signin', () => {
    const protectedPaths = ['/dashboard', '/dashboard/podcasts', '/settings'];
    // Test each path redirects without token
  });

  it('allows protected routes with valid session', () => {
    // Test with mock session
  });
});
```

---

### Phase 9: Custom Auth Pages

**Create**:
- `frontend/app/(auth)/auth/signin/page.tsx`
- `frontend/app/(auth)/auth/signout/page.tsx`
- `frontend/app/(auth)/auth/error/page.tsx`
- `frontend/app/(auth)/auth/reset-password/page.tsx`

See Design Document Section 4.9 for sign-in page implementation.

---

### Phase 10: E2E Tests

**Create**: `frontend/tests/e2e/specs/auth-nextauth.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('NextAuth.js Authentication', () => {
  test('login with email/password redirects to dashboard', async ({ page }) => {
    await page.goto('/auth/signin');
    await page.fill('input[id="email"]', 'demo@podforger.com');
    await page.fill('input[id="password"]', 'demo123');
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL('/dashboard');
  });

  test('session cookie is httpOnly', async ({ page }) => {
    await page.goto('/auth/signin');
    await page.fill('input[id="email"]', 'demo@podforger.com');
    await page.fill('input[id="password"]', 'demo123');
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL('/dashboard');

    const cookies = await page.context().cookies();
    const sessionCookie = cookies.find(c => c.name === 'podforger-session');
    expect(sessionCookie?.httpOnly).toBe(true);
  });

  test('no localStorage tokens after login', async ({ page }) => {
    await page.goto('/auth/signin');
    await page.fill('input[id="email"]', 'demo@podforger.com');
    await page.fill('input[id="password"]', 'demo123');
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL('/dashboard');

    const token = await page.evaluate(() => localStorage.getItem('access_token'));
    expect(token).toBeNull();
  });

  test('protected route redirects to signin', async ({ page }) => {
    await page.goto('/dashboard/podcasts');
    await expect(page).toHaveURL(/\/auth\/signin/);
  });

  test('logout clears session cookie', async ({ page }) => {
    // Login first
    await page.goto('/auth/signin');
    await page.fill('input[id="email"]', 'demo@podforger.com');
    await page.fill('input[id="password"]', 'demo123');
    await page.click('button[type="submit"]');

    // Logout
    await page.click('[data-testid="user-menu"]');
    await page.click('[data-testid="logout-button"]');

    const cookies = await page.context().cookies();
    const sessionCookie = cookies.find(c => c.name === 'podforger-session');
    expect(sessionCookie).toBeUndefined();
  });

  test('session persists across page refresh', async ({ page }) => {
    await page.goto('/auth/signin');
    await page.fill('input[id="email"]', 'demo@podforger.com');
    await page.fill('input[id="password"]', 'demo123');
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL('/dashboard');

    await page.reload();
    await expect(page).toHaveURL('/dashboard');
  });
});
```

---

## File Checklist

### Files to Create
- [ ] `frontend/app/api/auth/[...nextauth]/route.ts`
- [ ] `frontend/lib/auth/config.ts` (optional, can inline in route)
- [ ] `frontend/app/providers.tsx`
- [ ] `frontend/types/next-auth.d.ts`
- [ ] `frontend/app/(auth)/auth/signin/page.tsx`
- [ ] `frontend/app/(auth)/auth/signout/page.tsx`
- [ ] `frontend/app/(auth)/auth/error/page.tsx`
- [ ] `frontend/app/(auth)/auth/reset-password/page.tsx`
- [ ] `frontend/tests/unit/hooks/useAuth.test.ts`
- [ ] `frontend/tests/unit/api/client.test.ts`
- [ ] `frontend/tests/e2e/specs/auth-nextauth.spec.ts`

### Files to Modify
- [ ] `frontend/lib/hooks/useAuth.ts` - Complete rewrite
- [ ] `frontend/lib/api/client.ts` - Remove Authorization header
- [ ] `frontend/app/layout.tsx` - Add SessionProvider
- [ ] `frontend/middleware.ts` - Add auth protection
- [ ] `frontend/components/episodes/UnifiedAudioPlayer.tsx` - Remove localStorage
- [ ] `frontend/components/episodes/WaveformAudioPlayer.tsx` - Remove localStorage
- [ ] `frontend/lib/hooks/usePodcasts.ts` - Remove localStorage
- [ ] `frontend/lib/hooks/useRecentEpisodes.ts` - Remove localStorage
- [ ] `frontend/src/services/audioService.ts` - Remove localStorage
- [ ] `frontend/.env.example` - Add NEXTAUTH_* variables

---

## Security Verification

After implementation, run this verification:

```bash
# Check for any remaining localStorage JWT references
grep -r "localStorage" frontend/lib --include="*.ts" --include="*.tsx" | grep -v "theme\|sidebar\|draft"

# Should return ZERO results related to tokens/JWT
```

---

## TDD Workflow

**MANDATORY**: Follow RED-GREEN-REFACTOR:

1. **RED**: Write failing test
2. **GREEN**: Write minimal code to pass
3. **REFACTOR**: Clean up

```bash
# Unit tests
npm run test:unit -- --watch

# E2E tests (requires backend running)
npm run test:e2e

# Type check
npm run type-check

# Lint
npm run lint
```

---

## Success Criteria

- [ ] All unit tests pass
- [ ] All E2E tests pass
- [ ] `npm run type-check` passes
- [ ] `npm run lint` passes
- [ ] Zero localStorage JWT references
- [ ] Session cookie is httpOnly
- [ ] Protected routes redirect to login
- [ ] Login flow completes in <2s

---

## Output Requirements

Upon completion, generate:
1. **Implementation Report**: `docs/reports/F070-frontend-implementation-report.md`
2. Include:
   - Files created/modified
   - Test results summary
   - localStorage verification results
   - Cookie verification results
   - Any blockers or decisions made

---

**END OF IMPLEMENTATION PROMPT**
