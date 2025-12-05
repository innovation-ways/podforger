# DD-F071: NextAuth Authentication Cleanup - Remove Legacy FastAPI-Users

**Feature ID**: F071
**Title**: NextAuth Authentication Cleanup - Remove Legacy FastAPI-Users
**Status**: DRAFT
**Priority**: CRITICAL (Security - Dual Authentication Attack Surface)
**Workflow**: Workflow A (Full Pipeline)
**Created**: 2025-12-04
**Author**: Claude Code

---

## 1. Executive Summary

### 1.1 Problem Statement

After migrating from FastAPI-Users to NextAuth.js (F070), the PodForger codebase retains legacy authentication code that creates a dual authentication pathway. This increases the attack surface and introduces security risks:

1. **13 endpoints** in `backend/app/api/routes/users.py` use legacy `current_active_user` dependency
2. **16 admin files** use `require_admin` which chains to `current_active_user`
3. The hybrid `get_current_user` in `dependencies.py` falls back to Bearer tokens
4. Admin panel sends `session.accessToken` as Bearer token instead of using cookies
5. FastAPI-Users authentication backend remains active

### 1.2 Security Risk Assessment

| Risk | Severity | Description |
|------|----------|-------------|
| Dual Auth Codepaths | **CRITICAL** | Two authentication methods increase attack surface |
| Bearer Token Exposure | **HIGH** | Bearer tokens in requests can be intercepted/logged |
| Session Token in Client | **MEDIUM** | `accessToken` exposed to JavaScript (XSS risk) |
| Legacy Code Maintenance | **LOW** | Dead code creates confusion and maintenance burden |

### 1.3 Solution Overview

Complete removal of all FastAPI-Users authentication traces and implement pure NextAuth.js cookie-based authentication:

1. **Phase 1**: Migrate `users.py` endpoints to use `get_current_user`
2. **Phase 2**: Update `permissions.py` to use `get_current_user`
3. **Phase 3**: Remove Bearer token fallback from `get_current_user`
4. **Phase 4**: Create API proxy for admin panel (cookie forwarding)
5. **Phase 5**: Remove FastAPI-Users code completely
6. **Phase 6**: Remove `accessToken` from NextAuth session

### 1.4 Breaking Changes

**⚠️ BREAKING CHANGE**: This is a big-bang migration. After implementation:
- Bearer token authentication will no longer work
- All API clients must use cookies (browser) or be updated
- Admin panel will route through Next.js API proxy

---

## 2. Current State Analysis

### 2.1 Authentication Architecture (Current)

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CURRENT STATE (Hybrid)                        │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Browser Request                                                     │
│       │                                                              │
│       ▼                                                              │
│  ┌─────────────────┐                                                │
│  │ get_current_user │ (dependencies.py:118)                         │
│  └────────┬────────┘                                                │
│           │                                                          │
│           ├──────────────────────────────────────────┐              │
│           │ Try NextAuth Cookie                       │              │
│           ▼                                           │              │
│  ┌─────────────────┐                                 │              │
│  │ get_session_    │                                 │              │
│  │ cookie()        │                                 │              │
│  └────────┬────────┘                                 │              │
│           │                                           │              │
│           │ Cookie Found?                            │              │
│           │                                           │              │
│     ┌─────┴─────┐                                   │              │
│     │Yes        │No                                  │              │
│     ▼           ▼                                    │              │
│  ┌──────┐   ┌──────────────────┐                   │              │
│  │ Auth │   │ Fall back to     │  ← SECURITY RISK  │              │
│  │ OK   │   │ Bearer Token     │                    │              │
│  └──────┘   └──────────────────┘                   │              │
│                                                      │              │
├─────────────────────────────────────────────────────┼──────────────┤
│                                                      │              │
│  BYPASS PATH (users.py, permissions.py)             │              │
│       │                                              │              │
│       ▼                                              │              │
│  ┌─────────────────────┐                            │              │
│  │ current_active_user │ (FastAPI-Users)            │              │
│  └────────┬────────────┘                            │              │
│           │                                          │              │
│           ▼                                          │              │
│  ┌─────────────────┐                                │              │
│  │ Bearer Token    │  ← LEGACY CODE                 │              │
│  │ ONLY            │                                 │              │
│  └─────────────────┘                                │              │
│                                                      │              │
└─────────────────────────────────────────────────────┴──────────────┘
```

### 2.2 Files Using Legacy `current_active_user`

#### 2.2.1 `backend/app/api/routes/users.py` - 13 Endpoints

| Line | Endpoint | Method | Description |
|------|----------|--------|-------------|
| 30 | `/users/me` | GET | Get current user with preferences |
| 53 | `/users/me/profile` | GET | Get user profile |
| 76 | `/users/me/profile` | PATCH | Update user profile |
| 118 | `/users/me/preferences` | GET | Get user preferences |
| 147 | `/users/me/preferences` | PATCH | Update user preferences |
| 173 | `/users/me/activity` | GET | Get user activity stats |
| 215 | `/users/me/schedules` | GET | Get user schedules (DD-F060) |
| 323 | `/users/me/avatar` | POST | Upload user avatar |
| 383 | `/users/me/avatar` | GET | Get user avatar |
| 412 | `/users/me/avatar/info` | GET | Get avatar metadata |
| 434 | `/users/me/avatar` | DELETE | Delete user avatar |
| 469 | `/users/me/change-email` | POST | Request email change |
| 588 | Router include | N/A | FastAPI-Users router inclusion |

#### 2.2.2 `backend/app/auth/permissions.py` - 2 Dependencies

| Line | Function | Impact |
|------|----------|--------|
| 13 | `require_admin()` | Uses `current_active_user`, affects 16 admin files |
| 56 | `require_podcast_access()` | Uses `current_active_user` |

### 2.3 Files Importing `require_admin`

These 16 files will be automatically fixed when `permissions.py` is updated:

| File | Admin Endpoint Prefix |
|------|----------------------|
| `backend/app/api/admin.py` | `/admin` |
| `backend/app/api/v1/admin_schedules.py` | `/api/v1/admin/schedules` |
| `backend/app/api/v1/webhooks.py` | `/api/v1/webhooks` |
| `backend/app/api/v1/admin/analytics.py` | `/api/v1/admin/analytics` |
| `backend/app/api/v1/admin/audit_security.py` | `/api/v1/admin/audit-security` |
| `backend/app/api/v1/admin/casters.py` | `/api/v1/admin/casters` |
| `backend/app/api/v1/admin/dashboard.py` | `/api/v1/admin/dashboard` |
| `backend/app/api/v1/admin/episodes.py` | `/api/v1/admin/episodes` |
| `backend/app/api/v1/admin/launch_processes.py` | `/api/v1/admin/launch-processes` |
| `backend/app/api/v1/admin/llm_configs.py` | `/api/v1/admin/llm-configs` |
| `backend/app/api/v1/admin/podcasts.py` | `/api/v1/admin/podcasts` |
| `backend/app/api/v1/admin/quota.py` | `/api/v1/admin/quota` |
| `backend/app/api/v1/admin/rss_sources.py` | `/api/v1/admin/rss-sources` |
| `backend/app/api/v1/admin/task_queue.py` | `/api/v1/admin/task-queue` |
| `backend/app/api/v1/admin/tiers.py` | `/api/v1/admin/tiers` |
| `backend/app/api/v1/admin/users.py` | `/api/v1/admin/users` |

### 2.4 Admin Panel Authentication (Frontend)

**Current Implementation** (`frontend/src/admin/authProvider.ts`):

```typescript
// CURRENT: Sends Bearer token from session
async function getAuthHeaders(): Promise<HeadersInit> {
  const session = await getNextAuthSession();
  const headers: HeadersInit = { 'Content-Type': 'application/json' };
  if (session?.accessToken) {
    headers['Authorization'] = `Bearer ${session.accessToken}`;  // ← REMOVE
  }
  return headers;
}
```

**Current Implementation** (`frontend/src/admin/dataProvider.ts`):

```typescript
// CURRENT: Adds Bearer token to all requests
const httpClient = async (url: string, options: HttpClientOptions = {}) => {
  // ...
  const session = await getNextAuthSession();
  if (session?.accessToken) {
    options.headers.set('Authorization', `Bearer ${session.accessToken}`);  // ← REMOVE
  }
  return fetchUtils.fetchJson(url, {
    ...options,
    credentials: 'include',  // Already includes cookies!
  });
};
```

---

## 3. Target State Architecture

### 3.1 Pure NextAuth Cookie Authentication

```
┌─────────────────────────────────────────────────────────────────────┐
│                        TARGET STATE (Pure Cookie)                    │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Browser Request                                                     │
│       │                                                              │
│       │  Cookie: podforger-session=eyJ...                           │
│       ▼                                                              │
│  ┌─────────────────────────────────────────────┐                    │
│  │           get_current_user_nextauth          │                    │
│  │           (dependencies.py)                  │                    │
│  └────────────────────┬────────────────────────┘                    │
│                       │                                              │
│                       ▼                                              │
│  ┌─────────────────────────────────────────────┐                    │
│  │           get_session_cookie()               │                    │
│  │           (nextauth.py)                      │                    │
│  └────────────────────┬────────────────────────┘                    │
│                       │                                              │
│                       ▼                                              │
│  ┌─────────────────────────────────────────────┐                    │
│  │           validate_session_cookie()          │                    │
│  │           (JWT decode with NEXTAUTH_SECRET)  │                    │
│  └────────────────────┬────────────────────────┘                    │
│                       │                                              │
│                       ▼                                              │
│  ┌─────────────────────────────────────────────┐                    │
│  │           User object returned               │                    │
│  └─────────────────────────────────────────────┘                    │
│                                                                      │
│  ✅ Single authentication path                                       │
│  ✅ No Bearer token fallback                                         │
│  ✅ httpOnly cookie (XSS immune)                                     │
│  ✅ No accessToken in session                                        │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 3.2 Admin Panel API Proxy Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                     ADMIN PANEL API PROXY                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  React-Admin                                                         │
│       │                                                              │
│       │  POST /api/admin/users (no Authorization header)            │
│       │  Cookie: next-auth.session-token=xxx (httpOnly, auto-sent)  │
│       ▼                                                              │
│  ┌─────────────────────────────────────────────┐                    │
│  │  Next.js API Route                           │                    │
│  │  /app/api/admin/[...path]/route.ts          │                    │
│  │                                              │                    │
│  │  1. getServerSession() - validate session    │                    │
│  │  2. Check admin role                         │                    │
│  │  3. Forward to FastAPI with cookie           │                    │
│  └────────────────────┬────────────────────────┘                    │
│                       │                                              │
│                       │  Forward request with cookie header          │
│                       │  Cookie: podforger-session=eyJ...           │
│                       ▼                                              │
│  ┌─────────────────────────────────────────────┐                    │
│  │           FastAPI Backend                    │                    │
│  │           /api/v1/admin/*                    │                    │
│  └─────────────────────────────────────────────┘                    │
│                                                                      │
│  ✅ No Bearer token in JavaScript                                    │
│  ✅ Cookie forwarded server-side                                     │
│  ✅ Session validated by Next.js first                               │
│  ✅ Admin role checked before forwarding                             │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 4. Implementation Phases

### 4.1 Phase 1: Migrate `users.py` Endpoints

**Objective**: Replace all `current_active_user` dependencies with `get_current_user`

**Files to Modify**:
- `backend/app/api/routes/users.py`

**Changes Required**:

```python
# BEFORE (Line 11)
from app.auth import fastapi_users, current_active_user

# AFTER
from app.api.dependencies import get_current_user
```

**Endpoint Migrations** (13 endpoints):

| Line | Current | Target |
|------|---------|--------|
| 30 | `user: User = Depends(current_active_user)` | `user: User = Depends(get_current_user)` |
| 53 | `user: User = Depends(current_active_user)` | `user: User = Depends(get_current_user)` |
| 76 | `user: User = Depends(current_active_user)` | `user: User = Depends(get_current_user)` |
| 118 | `user: User = Depends(current_active_user)` | `user: User = Depends(get_current_user)` |
| 147 | `user: User = Depends(current_active_user)` | `user: User = Depends(get_current_user)` |
| 173 | `user: User = Depends(current_active_user)` | `user: User = Depends(get_current_user)` |
| 215 | `user: User = Depends(current_active_user)` | `user: User = Depends(get_current_user)` |
| 323 | `user: User = Depends(current_active_user)` | `user: User = Depends(get_current_user)` |
| 383 | `user: User = Depends(current_active_user)` | `user: User = Depends(get_current_user)` |
| 412 | `user: User = Depends(current_active_user)` | `user: User = Depends(get_current_user)` |
| 434 | `user: User = Depends(current_active_user)` | `user: User = Depends(get_current_user)` |
| 469 | `user: User = Depends(current_active_user)` | `user: User = Depends(get_current_user)` |

**Remove FastAPI-Users Router** (Line 588):
```python
# REMOVE THESE LINES (588-590)
router.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),
)
```

**Add Request Parameter** where needed:
```python
# Functions need Request object for cookie access
from fastapi import Request

@router.get("/me", response_model=UserRead)
async def get_current_user_with_preferences(
    request: Request,  # ADD THIS
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
```

**Tests Required**:
- `backend/tests/unit/api/routes/test_users.py` - Update mocks
- `backend/tests/integration/api/test_users_api.py` - Cookie-based auth tests

### 4.2 Phase 2: Update `permissions.py`

**Objective**: Replace `current_active_user` with `get_current_user` in permission dependencies

**Files to Modify**:
- `backend/app/auth/permissions.py`

**Changes Required**:

```python
# BEFORE (Line 8)
from app.auth import current_active_user

# AFTER
from app.api.dependencies import get_current_user
```

**Dependency Updates**:

```python
# BEFORE (Line 12-14)
async def require_admin(
    user: Annotated[User, Depends(current_active_user)],
    session: Annotated[AsyncSession, Depends(get_db)]
) -> User:

# AFTER - Add Request for cookie access
from fastapi import Request

async def require_admin(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    """Require user to have admin role."""
    from app.api.dependencies import get_current_user

    # Get user from NextAuth cookie
    user = await get_current_user(request, session)

    # ... rest of admin check logic ...
```

```python
# BEFORE (Line 54-58)
async def require_podcast_access(
    podcast_id: int,
    user: Annotated[User, Depends(current_active_user)],
    session: Annotated[AsyncSession, Depends(get_db)]
) -> User:

# AFTER
async def require_podcast_access(
    podcast_id: int,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)]
) -> User:
    from app.api.dependencies import get_current_user
    user = await get_current_user(request, session)
    # ... rest of logic ...
```

**Impact**: This automatically fixes all 16 admin files that import `require_admin`

**Tests Required**:
- `backend/tests/unit/auth/test_permissions.py` - Update all mocks

### 4.3 Phase 3: Remove Bearer Token Fallback

**Objective**: Remove legacy Bearer token authentication from hybrid `get_current_user`

**Files to Modify**:
- `backend/app/api/dependencies.py`

**Changes Required**:

```python
# BEFORE: get_current_user (lines 118-224) has Bearer fallback
async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    """Hybrid authentication..."""
    # Try NextAuth cookie first
    # ...
    # Fall back to Bearer token  ← REMOVE THIS ENTIRE BLOCK
    # ...

# AFTER: Pure cookie authentication
async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Get current user from NextAuth.js session cookie.

    This dependency reads the JWT from the 'podforger-session' httpOnly cookie.
    Bearer token authentication is no longer supported.
    """
    from app.core.nextauth import get_session_cookie, validate_session_cookie

    cookie = get_session_cookie(request)
    if not cookie:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. No session cookie found."
        )

    payload = validate_session_cookie(cookie)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session token: missing user identifier"
        )

    result = await db.execute(
        select(User).where(User.id == int(user_id))
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )

    return user
```

**Remove Duplicate Function**:
- Remove `get_current_user_nextauth` (lines 24-86) - now redundant
- Keep single `get_current_user` with pure cookie logic

**Tests Required**:
- `backend/tests/unit/api/test_dependencies.py` - Remove Bearer tests
- `backend/tests/integration/api/test_auth.py` - Verify Bearer fails

### 4.4 Phase 4: Create Admin API Proxy

**Objective**: Create Next.js API routes that forward admin requests with cookies

**Files to Create**:
- `frontend/app/api/admin/[...path]/route.ts`

**Implementation**:

```typescript
// frontend/app/api/admin/[...path]/route.ts
import { getServerSession } from 'next-auth';
import { authOptions } from '@/app/api/auth/[...nextauth]/route';
import { NextRequest, NextResponse } from 'next/server';

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

async function proxyRequest(
  request: NextRequest,
  method: string
): Promise<NextResponse> {
  // 1. Validate session
  const session = await getServerSession(authOptions);

  if (!session?.user) {
    return NextResponse.json(
      { error: 'Unauthorized' },
      { status: 401 }
    );
  }

  // 2. Check admin role
  const userRole = session.user.role as string;
  if (userRole !== 'admin' && userRole !== 'superadmin' && !session.user.isSuperuser) {
    return NextResponse.json(
      { error: 'Admin access required' },
      { status: 403 }
    );
  }

  // 3. Build target URL
  const path = request.nextUrl.pathname.replace('/api/admin/', '');
  const searchParams = request.nextUrl.search;
  const targetUrl = `${BACKEND_URL}/api/v1/admin/${path}${searchParams}`;

  // 4. Forward cookies
  const cookies = request.headers.get('cookie') || '';

  // 5. Build request options
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    'Cookie': cookies,
  };

  const fetchOptions: RequestInit = {
    method,
    headers,
    credentials: 'include',
  };

  // 6. Include body for POST/PUT/PATCH
  if (['POST', 'PUT', 'PATCH'].includes(method)) {
    const body = await request.text();
    if (body) {
      fetchOptions.body = body;
    }
  }

  // 7. Forward request
  try {
    const response = await fetch(targetUrl, fetchOptions);
    const data = await response.json();

    return NextResponse.json(data, {
      status: response.status,
      headers: {
        'Content-Range': response.headers.get('Content-Range') || '',
      },
    });
  } catch (error) {
    console.error('Admin proxy error:', error);
    return NextResponse.json(
      { error: 'Backend request failed' },
      { status: 502 }
    );
  }
}

export async function GET(request: NextRequest) {
  return proxyRequest(request, 'GET');
}

export async function POST(request: NextRequest) {
  return proxyRequest(request, 'POST');
}

export async function PUT(request: NextRequest) {
  return proxyRequest(request, 'PUT');
}

export async function PATCH(request: NextRequest) {
  return proxyRequest(request, 'PATCH');
}

export async function DELETE(request: NextRequest) {
  return proxyRequest(request, 'DELETE');
}
```

**Update Data Provider**:

```typescript
// frontend/src/admin/dataProvider.ts

// BEFORE
const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

// AFTER - Use local proxy
const apiUrl = '/api';  // Routes to Next.js API proxy

// REMOVE: Bearer token logic from httpClient
const httpClient = async (url: string, options: HttpClientOptions = {}) => {
  if (!options.headers) {
    options.headers = new Headers({ Accept: 'application/json' });
  }

  // REMOVE THIS BLOCK:
  // const session = await getNextAuthSession();
  // if (session?.accessToken) {
  //   options.headers.set('Authorization', `Bearer ${session.accessToken}`);
  // }

  return fetchUtils.fetchJson(url, {
    ...options,
    credentials: 'include',  // Cookies sent automatically
  });
};
```

**Update Auth Provider**:

```typescript
// frontend/src/admin/authProvider.ts

// REMOVE getAuthHeaders function entirely
// REMOVE Bearer token logic

// Update checkAuth to use session-only validation
checkAuth: async () => {
  const session = await getNextAuthSession();
  if (!session?.user) {
    return Promise.reject();
  }

  // Check admin role from session
  const userRole = session.user.role as string;
  if (userRole !== 'admin' && userRole !== 'superadmin') {
    return Promise.reject({ message: 'Admin access required' });
  }

  return Promise.resolve();
},
```

**Tests Required**:
- `frontend/tests/e2e/specs/admin-panel.spec.ts` - E2E tests for proxy

### 4.5 Phase 5: Remove FastAPI-Users Code

**Objective**: Delete all FastAPI-Users authentication code

**Files to Modify/Delete**:

| File | Action | Description |
|------|--------|-------------|
| `backend/app/auth/__init__.py` | Modify | Remove FastAPI-Users exports |
| `backend/app/auth/backend.py` | Delete | FastAPI-Users backend |
| `backend/app/auth/dependencies.py` | Delete | FastAPI-Users user manager |
| `backend/app/main.py` | Modify | Remove `/auth/jwt/login` route |

**`backend/app/auth/__init__.py` Changes**:

```python
# BEFORE
from fastapi_users import FastAPIUsers
from app.models.user import User
from app.auth.backend import auth_backend
from app.auth.dependencies import get_user_manager

fastapi_users = FastAPIUsers[User, int](get_user_manager, [auth_backend])
current_active_user = fastapi_users.current_user(active=True)
current_verified_user = fastapi_users.current_user(active=True, verified=True)
current_superuser = fastapi_users.current_user(active=True, superuser=True)

__all__ = [
    "fastapi_users",
    "auth_backend",
    "current_active_user",
    "current_verified_user",
    "current_superuser"
]

# AFTER
"""Authentication module - NextAuth.js only."""

# All authentication now handled via:
# - app.api.dependencies.get_current_user (cookie-based)
# - app.core.nextauth (JWT validation)

__all__ = []
```

**Keep `/auth/jwt/login` for NextAuth Credential Provider**:

The `/auth/jwt/login` endpoint is still needed by NextAuth.js CredentialsProvider for email/password login. This endpoint should be kept but renamed to clarify its purpose:

```python
# backend/app/api/routes/auth.py - Keep this endpoint
@router.post("/auth/jwt/login")
async def login_for_nextauth(
    credentials: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    Login endpoint for NextAuth.js CredentialsProvider.

    Called by NextAuth during signin to validate email/password
    and return user data for session creation.

    Note: This does NOT create a session - NextAuth handles that.
    """
    # Validate credentials
    user = await authenticate_user(db, credentials.username, credentials.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Return user data for NextAuth to create session
    return {
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "is_superuser": user.is_superuser,
    }
```

**Tests Required**:
- Verify all imports updated
- Verify `/auth/jwt/login` still works for NextAuth

### 4.6 Phase 6: Remove `accessToken` from Session

**Objective**: Remove access token from NextAuth session (no longer needed)

**Files to Modify**:
- `frontend/app/api/auth/[...nextauth]/route.ts`

**Changes Required**:

```typescript
// frontend/app/api/auth/[...nextauth]/route.ts

// BEFORE: Session includes accessToken
callbacks: {
  async jwt({ token, user }) {
    if (user) {
      token.userId = user.id;
      token.role = user.role;
      token.accessToken = generateAccessToken(user);  // ← REMOVE
    }
    return token;
  },
  async session({ session, token }) {
    session.user.id = token.userId;
    session.user.role = token.role;
    session.accessToken = token.accessToken;  // ← REMOVE
    return session;
  },
},

// AFTER: Session without accessToken
callbacks: {
  async jwt({ token, user }) {
    if (user) {
      token.userId = user.id;
      token.role = user.role;
      token.isSuperuser = user.isSuperuser;
    }
    return token;
  },
  async session({ session, token }) {
    session.user.id = token.userId as string;
    session.user.role = token.role as string;
    session.user.isSuperuser = token.isSuperuser as boolean;
    return session;
  },
},
```

**Update TypeScript Types**:

```typescript
// frontend/types/next-auth.d.ts

// BEFORE
declare module "next-auth" {
  interface Session {
    user: {
      id: string;
      role: string;
    };
    accessToken: string;  // ← REMOVE
  }
}

// AFTER
declare module "next-auth" {
  interface Session {
    user: {
      id: string;
      role: string;
      isSuperuser: boolean;
    };
  }
}
```

**Tests Required**:
- `frontend/tests/unit/hooks/useAuth.test.ts` - Update session mocks
- `frontend/tests/e2e/specs/auth-nextauth.spec.ts` - Verify no accessToken

---

## 5. Admin User Redirect Logic

**Requirement**: Admin users should be redirected to admin view after login, not the main dashboard.

**Implementation** (in NextAuth callbacks):

```typescript
// frontend/app/api/auth/[...nextauth]/route.ts

callbacks: {
  async redirect({ url, baseUrl }) {
    // If callback URL specified, use it
    if (url.startsWith(baseUrl)) {
      return url;
    }

    // Default redirect logic handled in signIn callback
    return baseUrl;
  },

  async signIn({ user }) {
    // After successful signin, role is available
    // Redirect handled via callbackUrl in frontend
    return true;
  },
},
```

```typescript
// frontend/app/(auth)/auth/signin/page.tsx

// After successful login, check role and redirect
const handleSignIn = async () => {
  const result = await signIn('credentials', {
    redirect: false,
    email,
    password,
  });

  if (result?.ok) {
    const session = await getSession();
    const userRole = session?.user?.role;

    // Redirect based on role
    if (userRole === 'admin' || userRole === 'superadmin') {
      router.push('/admin');
    } else {
      router.push('/dashboard');
    }
  }
};
```

---

## 6. Test Strategy

### 6.1 Unit Tests

| Test File | Tests Required |
|-----------|----------------|
| `backend/tests/unit/api/routes/test_users.py` | All 13 endpoints with cookie auth |
| `backend/tests/unit/auth/test_permissions.py` | `require_admin` with cookie auth |
| `backend/tests/unit/api/test_dependencies.py` | `get_current_user` without Bearer |
| `frontend/tests/unit/admin/authProvider.test.ts` | Session-only auth |
| `frontend/tests/unit/admin/dataProvider.test.ts` | Proxy URL, no Bearer |

### 6.2 Integration Tests

| Test File | Tests Required |
|-----------|----------------|
| `backend/tests/integration/api/test_users_api.py` | Full endpoint flow with cookies |
| `backend/tests/integration/api/test_admin_api.py` | Admin endpoints with cookies |
| `backend/tests/integration/api/test_auth_cookie.py` | Cookie-only auth verification |

### 6.3 E2E Tests

| Test File | Tests Required |
|-----------|----------------|
| `frontend/tests/e2e/specs/auth-cookie-only.spec.ts` | Verify no localStorage tokens |
| `frontend/tests/e2e/specs/admin-panel-proxy.spec.ts` | Admin panel via proxy |
| `frontend/tests/e2e/specs/admin-redirect.spec.ts` | Admin user redirect to /admin |

### 6.4 Security Verification Tests

```bash
# Verify no Bearer token acceptance
curl -X GET http://localhost:8000/api/v1/users/me \
  -H "Authorization: Bearer <valid_token>" \
  # Expected: 401 Unauthorized

# Verify cookie authentication works
curl -X GET http://localhost:8000/api/v1/users/me \
  -H "Cookie: podforger-session=<valid_cookie>" \
  # Expected: 200 OK with user data
```

---

## 7. Rollback Plan

### 7.1 Pre-Implementation Backup

```bash
# Create backup branch before starting
git checkout -b backup/pre-F071-cleanup
git push origin backup/pre-F071-cleanup

# Create database backup
pg_dump podforger > backup_pre_f071.sql
```

### 7.2 Rollback Steps

If critical issues discovered:

1. **Revert Git Changes**:
   ```bash
   git checkout main
   git revert --no-commit HEAD~<number_of_commits>
   git commit -m "Rollback F071: Revert to hybrid auth"
   ```

2. **Restore Bearer Token Fallback**:
   - Re-add Bearer token logic to `get_current_user`
   - Restore `current_active_user` imports

3. **Restore Admin Panel**:
   - Revert `dataProvider.ts` to use Bearer tokens
   - Revert `authProvider.ts` to include `getAuthHeaders`

---

## 8. Implementation Checklist

### Phase 1: Migrate `users.py`
- [ ] Update import from `current_active_user` to `get_current_user`
- [ ] Add `Request` parameter to all 13 endpoint functions
- [ ] Replace all 13 `Depends(current_active_user)` with `Depends(get_current_user)`
- [ ] Remove FastAPI-Users router inclusion (line 588-590)
- [ ] Write/update unit tests
- [ ] Write/update integration tests
- [ ] Run `ruff check` and `mypy`
- [ ] Verify all tests pass

### Phase 2: Update `permissions.py`
- [ ] Update import from `current_active_user` to `get_current_user`
- [ ] Modify `require_admin` to use `get_current_user`
- [ ] Modify `require_podcast_access` to use `get_current_user`
- [ ] Update unit tests
- [ ] Verify 16 admin files still work
- [ ] Run `ruff check` and `mypy`

### Phase 3: Remove Bearer Fallback
- [ ] Remove Bearer token fallback from `get_current_user`
- [ ] Remove duplicate `get_current_user_nextauth` function
- [ ] Update docstrings to indicate cookie-only auth
- [ ] Remove Bearer-related tests
- [ ] Add test verifying Bearer tokens are rejected

### Phase 4: Admin API Proxy
- [ ] Create `frontend/app/api/admin/[...path]/route.ts`
- [ ] Update `dataProvider.ts` to use proxy URL
- [ ] Remove Bearer token logic from `authProvider.ts`
- [ ] Remove `getAuthHeaders` function
- [ ] Write E2E tests for admin proxy
- [ ] Run `npm run type-check` and `npm run lint`

### Phase 5: Remove FastAPI-Users
- [ ] Delete `backend/app/auth/backend.py`
- [ ] Delete `backend/app/auth/dependencies.py`
- [ ] Update `backend/app/auth/__init__.py`
- [ ] Keep `/auth/jwt/login` for NextAuth
- [ ] Remove unused imports throughout codebase
- [ ] Run full test suite

### Phase 6: Remove `accessToken`
- [ ] Update NextAuth callbacks to remove `accessToken`
- [ ] Update TypeScript types
- [ ] Update any components using `session.accessToken`
- [ ] Write test verifying no `accessToken` in session
- [ ] Run `npm run type-check`

### Final Verification
- [ ] All backend tests pass (80%+ coverage)
- [ ] All frontend tests pass
- [ ] All E2E tests pass
- [ ] Security verification tests pass
- [ ] Manual testing complete
- [ ] Documentation updated

---

## 9. Acceptance Criteria

### 9.1 Security Requirements

1. **No Bearer Token Authentication**: `Authorization: Bearer <token>` returns 401
2. **Cookie-Only Authentication**: All auth via `podforger-session` httpOnly cookie
3. **No `accessToken` in Session**: `session.accessToken` does not exist
4. **Admin Proxy Working**: Admin panel routes through Next.js API proxy

### 9.2 Functional Requirements

1. **All `/users/me/*` Endpoints**: Work with cookie authentication
2. **All Admin Endpoints**: Work with cookie authentication via proxy
3. **Admin Redirect**: Admin users redirected to `/admin` after login
4. **Regular User Redirect**: Non-admin users redirected to `/dashboard`

### 9.3 Quality Requirements

1. **Test Coverage**: Backend ≥80%, Frontend ≥70%
2. **No Regressions**: All existing tests pass
3. **Type Safety**: `mypy` and `npm run type-check` pass
4. **Linting**: `ruff check` and `npm run lint` pass

---

## 10. References

- **F070 Design Document**: `docs/design/DD-F070-NextAuth-Migration-Backend.md`
- **F070 Frontend Design**: `docs/design/DD-F070-NextAuth-Migration-Frontend.md`
- **NextAuth.js Documentation**: https://next-auth.js.org/
- **OWASP Session Management**: https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html

---

**Document Version**: 1.0
**Last Updated**: 2025-12-04
**Lines**: ~900
