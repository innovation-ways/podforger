# F020 - Complete Phase 2 API Integration

**Feature ID**: F020
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Human Developer

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary
Connect the existing PodForger frontend (88 components, 27 pages) to the fully functional backend (197 API endpoints, 38 services). Currently, the frontend uses mock data throughout. This feature will replace all mock data with real API calls, implement JWT authentication flow, ensure proper error handling, and validate that frontend/backend URLs are perfectly aligned.

This is the **most critical** Phase 1 task - nothing else functions without this integration. Once complete, users will be able to create podcasts, generate episodes, and listen to audio through a fully functional web application.

### Feature ID
- **ID**: F020
- **Phase**: Phase 1 - Foundation
- **Priority**: CRITICAL
- **Effort Estimate**: Large (5-8 days)

### Dependencies
- **Depends On**: None (this is the foundation)
- **Blocks**:
  - F021: Email Verification (needs working auth system)
  - F022: Rate Limiting (needs API calls to rate limit)
  - F023: CAPTCHA (needs registration flow)
  - F024: Mobile Design (needs working features to test)
  - ALL Phase 2+ features (everything depends on this)

### Affected Modules
- [x] Backend (Python/FastAPI) - Minor changes for error responses, CORS
- [x] Frontend (Next.js/React) - Major changes, all API integrations
- [ ] Database (PostgreSQL) - No schema changes
- [ ] TTS Service - Not affected
- [ ] Task Queue / Worker - Not affected
- [ ] Documentation Only - Yes, update API alignment docs

### Related Documents
- **Functional Requirements**: `docs/design/Future_Enhancements_Phase1_overview.md` (F020 section)
- **API Design**: `docs/api-design.md` (will be used for verification)
- **Database Schema**: `docs/db_datamodel.md` (no changes)

---

## 2. Database Changes

### Schema Changes Required
- [ ] **YES** - Database schema will be modified
- [x] **NO** - No database changes (skip to Section 3)

**Justification**: Backend is already complete with 197 endpoints and full database schema. This task only connects existing frontend to existing backend - no new tables or columns needed.

---

## 3. API Changes

### API Changes Required
- [ ] **YES** - API endpoints will be added/modified
- [x] **NO** - No API changes, using existing 197 endpoints

**Justification**: Backend endpoints already exist and are fully functional. This task focuses on **frontend integration** with existing APIs and **verification that URLs match**.

---

### 3.1 Existing Endpoints to Integrate

The following existing backend endpoints will be connected to frontend:

#### Authentication Endpoints (Already Implemented)

| Method | Backend URL | Frontend Component | Purpose |
|--------|-------------|-------------------|---------|
| POST | /api/v1/auth/register | app/register/page.tsx | User registration |
| POST | /api/v1/auth/login | app/login/page.tsx | User login (JWT) |
| POST | /api/v1/auth/logout | N/A (client-side) | Token removal |
| POST | /api/v1/auth/forgot-password | app/forgot-password/page.tsx | Password reset request |
| POST | /api/v1/auth/reset-password | app/reset-password/page.tsx | Password reset completion |
| GET | /api/v1/auth/me | lib/auth.ts | Get current user |

#### Podcast Endpoints (Already Implemented)

| Method | Backend URL | Frontend Component | Purpose |
|--------|-------------|-------------------|---------|
| POST | /api/v1/podcasts | app/podcasts/create/page.tsx | Create podcast |
| GET | /api/v1/podcasts | app/podcasts/page.tsx | List user's podcasts |
| GET | /api/v1/podcasts/{id} | app/podcasts/[id]/page.tsx | Get podcast details |
| PATCH | /api/v1/podcasts/{id} | app/podcasts/[id]/edit/page.tsx | Update podcast |
| DELETE | /api/v1/podcasts/{id} | app/podcasts/[id]/page.tsx | Delete podcast |
| PATCH | /api/v1/podcasts/{id}/publish | app/podcasts/[id]/page.tsx | Publish podcast |

#### Episode Endpoints (Already Implemented)

| Method | Backend URL | Frontend Component | Purpose |
|--------|-------------|-------------------|---------|
| GET | /api/v1/episodes | app/episodes/page.tsx | List episodes |
| GET | /api/v1/episodes/{id} | app/episodes/[id]/page.tsx | Get episode details |
| POST | /api/v1/episodes/generate | app/episodes/generate/page.tsx | Generate new episode |
| DELETE | /api/v1/episodes/{id} | app/episodes/[id]/page.tsx | Delete episode |
| GET | /api/v1/episodes/{id}/audio | Audio player component | Stream audio file |

#### Admin Endpoints (Already Implemented)

| Method | Backend URL | Frontend Component | Purpose |
|--------|-------------|-------------------|---------|
| GET | /api/v1/admin/rss-sources | app/admin/rss-sources/page.tsx | List RSS sources |
| POST | /api/v1/admin/rss-sources | app/admin/rss-sources/create.tsx | Create RSS source |
| GET | /api/v1/admin/casters | app/admin/casters/page.tsx | List casters |
| POST | /api/v1/admin/casters | app/admin/casters/create.tsx | Create caster |
| GET | /api/v1/admin/users | app/admin/users/page.tsx | List users |

**Total Endpoints to Integrate**: ~40+ primary endpoints across 27 pages

---

### 3.2 Frontend/Backend URL Alignment Verification

**CRITICAL**: This task requires exhaustive verification that frontend API calls match backend endpoints exactly.

**Verification Process**:
1. Extract all backend endpoints: `rg "@router\.(get|post|put|patch|delete)" backend/app/api/`
2. Extract all frontend API calls: `rg "(fetch|axios|api\.)" frontend/`
3. Create comparison table (see Implementation Details section 8.2)
4. Fix any mismatches BEFORE implementation

**Known Potential Mismatches** (to verify during implementation):
- Frontend might call `/podcasts` but backend has `/api/v1/podcasts`
- Frontend might use `/admin/test` but backend has `/api/v1/admin/test`
- Path parameters might differ (`{id}` vs `{podcast_id}`)

---

### 3.3 docs/api-design.md Verification

**Checklist**:
- [x] `docs/api-design.md` exists and is comprehensive
- [ ] All endpoints documented (verify during implementation)
- [ ] Request/response schemas match actual implementation
- [ ] Authentication requirements documented
- [ ] Authorization requirements documented

**Action Required**: During implementation, verify every endpoint against `docs/api-design.md`. If mismatches found, UPDATE the documentation to reflect actual backend implementation.

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **YES** - Seed data or configuration needed
- [x] **NO** - No new seed data required

**Justification**: All necessary seed data already exists in database (podcasts, casters, RSS sources, LLM configs). This task only connects frontend to existing data.

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `frontend/tests/unit/api-integration.test.ts`

**Test Cases Required**:

#### Test Case 1: JWT Token Management
```typescript
describe('JWT Token Management', () => {
  it('should store token in localStorage after login', () => {
    // Mock successful login response
    const mockResponse = { access_token: 'test-token', user: {...} };

    // Call login function
    await login({ email: 'test@example.com', password: 'password' });

    // Verify token stored
    expect(localStorage.getItem('access_token')).toBe('test-token');
  });

  it('should include token in Authorization header', () => {
    // Set token
    localStorage.setItem('access_token', 'test-token');

    // Make authenticated request
    const request = createAuthenticatedRequest('/api/v1/podcasts');

    // Verify header
    expect(request.headers.Authorization).toBe('Bearer test-token');
  });

  it('should redirect to login on 401 Unauthorized', () => {
    // Mock 401 response
    fetchMock.mockResponseOnce('', { status: 401 });

    // Make request
    await apiClient.get('/api/v1/podcasts');

    // Verify redirect
    expect(mockRouter.push).toHaveBeenCalledWith('/login');
  });
});
```

#### Test Case 2: API Error Handling
```typescript
describe('API Error Handling', () => {
  it('should display user-friendly error for 400 Bad Request', () => {
    // Mock error response
    fetchMock.mockResponseOnce(
      JSON.stringify({ detail: 'Invalid podcast data' }),
      { status: 400 }
    );

    // Call API
    await createPodcast({ title: '' }); // Invalid

    // Verify error displayed
    expect(screen.getByText('Invalid podcast data')).toBeInTheDocument();
  });

  it('should display generic error for 500 Server Error', () => {
    // Mock server error
    fetchMock.mockResponseOnce('', { status: 500 });

    // Call API
    await createPodcast({ title: 'Test' });

    // Verify generic error
    expect(screen.getByText('Something went wrong')).toBeInTheDocument();
  });
});
```

#### Test Case 3: Loading States
```typescript
describe('Loading States', () => {
  it('should show loading spinner during API call', async () => {
    // Mock delayed response
    fetchMock.mockResponseOnce(() =>
      new Promise(resolve => setTimeout(() => resolve({ body: '[]' }), 100))
    );

    // Render component
    render(<PodcastList />);

    // Verify loading state
    expect(screen.getByText('Loading...')).toBeInTheDocument();

    // Wait for completion
    await waitFor(() => {
      expect(screen.queryByText('Loading...')).not.toBeInTheDocument();
    });
  });
});
```

**Additional Test Cases**:
- [ ] Test successful podcast creation
- [ ] Test podcast list fetching
- [ ] Test episode detail fetching
- [ ] Test audio playback URL retrieval
- [ ] Test form validation before API call
- [ ] Test optimistic UI updates
- [ ] Test refresh token flow (if implemented)

---

### 5.2 Integration Tests

**Test File**: `frontend/tests/integration/api-integration.integration.test.ts`

**Test Cases Required**:
- [ ] Test full authentication flow (register → login → authenticated request)
- [ ] Test podcast creation flow end-to-end
- [ ] Test episode generation flow
- [ ] Test admin CRUD operations
- [ ] Test error recovery (retry failed requests)

---

### 5.3 Frontend Tests

**Test Files**: Multiple component test files

**Test Cases Required**:
- [ ] `app/podcasts/create/page.test.tsx`: Test podcast wizard with API integration
- [ ] `app/episodes/[id]/page.test.tsx`: Test episode detail with real data
- [ ] `components/AudioPlayer.test.tsx`: Test audio player with real MP3 URLs
- [ ] `app/login/page.test.tsx`: Test login form with API
- [ ] `app/admin/rss-sources/page.test.tsx`: Test admin UI with API

---

### 5.4 E2E Tests

**Test File**: `frontend/e2e/api-integration.spec.ts`

**User Flow to Test**:
1. User visits landing page
2. User clicks "Sign Up"
3. User fills registration form
4. User logs in with credentials
5. User creates a podcast via wizard
6. User generates an episode
7. User views episode detail and plays audio
8. User logs out

**E2E Test Coverage**:
- [ ] Authentication flow works end-to-end
- [ ] Podcast creation works with backend
- [ ] Episode generation triggers backend job
- [ ] Audio player plays real MP3 files
- [ ] Admin actions work (if admin user)

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (JWT tokens)
- [x] **Authorization Required**: Yes (user roles, resource ownership)
- [x] **Input Validation**: Yes (frontend + backend validation)
- [x] **Output Sanitization**: Yes (React escapes by default)

---

### 6.1 Input Validation

**Fields to Validate** (Frontend):
| Field | Validation Rules |
|-------|------------------|
| email | Valid email format, max 255 chars |
| password | Min 8 chars, complexity requirements |
| podcast_title | Required, max 255 chars, no HTML |
| podcast_description | Max 5000 chars, no script tags |

**Validation Implementation**:
- Frontend: Use Zod schemas for form validation
- Backend: Already has Pydantic validation (no changes needed)
- Display validation errors inline (per field)

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: Backend uses SQLAlchemy ORM (already protected)
- [x] **XSS Prevention**: React escapes output by default
- [x] **CSRF Prevention**: JWT tokens in headers (not cookies) prevents CSRF
- [x] **Authentication**: JWT tokens validated on backend
- [x] **Authorization**: Backend checks user ownership of resources
- [ ] **Secrets Management**: Ensure API base URL in env vars (not hardcoded)
- [ ] **Rate Limiting**: Will be added in F022 (out of scope for F020)
- [x] **HTTPS Only**: Production will use HTTPS (dev uses HTTP)

**Actions Required**:
- Store API base URL in environment variable: `NEXT_PUBLIC_API_URL`
- Never commit `.env.local` with real credentials
- Use `NEXT_PUBLIC_` prefix for client-side env vars

---

### 6.3 Security Scanning

**Tools to Run**:
- [x] `bandit -r backend/` (backend already scanned)
- [ ] `npm audit` (frontend dependencies) - run during implementation
- [ ] Manual review of authentication flow

**Expected Result**: No HIGH or CRITICAL severity issues in frontend

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Initial Page Load | < 2s | Lighthouse |
| API Response Time (frontend perspective) | < 1s | Browser DevTools Network |
| Time to Interactive | < 3s | Lighthouse |
| First Contentful Paint | < 1s | Lighthouse |

---

### 7.1 Frontend Performance

**Optimization Strategies**:
- [ ] Use TanStack Query for data fetching (caching, deduplication)
- [ ] Implement optimistic UI updates (instant feedback)
- [ ] Use React.lazy() for code splitting
- [ ] Prefetch data on hover (next.js Link prefetch)
- [ ] Cache GET requests with stale-while-revalidate

**TanStack Query Configuration**:
```typescript
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5 minutes
      cacheTime: 10 * 60 * 1000, // 10 minutes
      retry: 1, // Retry failed requests once
      refetchOnWindowFocus: false, // Don't refetch on tab focus
    },
  },
});
```

---

### 7.2 API Call Optimization

**Strategies**:
- Use batch requests where possible (e.g., fetch multiple episodes in one call)
- Implement pagination for lists (podcasts, episodes)
- Use query parameters for filtering (don't fetch all data)
- Cancel in-flight requests on component unmount (prevent memory leaks)

---

## 8. Implementation Details

### 8.1 Frontend Implementation

**Files to Create/Modify**:

**New Files**:
- `frontend/lib/api/client.ts` - API client with auth headers
- `frontend/lib/api/auth.ts` - Authentication API calls
- `frontend/lib/api/podcasts.ts` - Podcast API calls
- `frontend/lib/api/episodes.ts` - Episode API calls
- `frontend/lib/api/admin.ts` - Admin API calls
- `frontend/lib/auth/AuthProvider.tsx` - Auth context provider
- `frontend/lib/auth/useAuth.ts` - Auth hook
- `frontend/lib/auth/ProtectedRoute.tsx` - Route protection component
- `frontend/middleware.ts` - Next.js middleware for auth

**Modified Files** (replace mock data):
- `frontend/app/podcasts/page.tsx` - Use real API
- `frontend/app/podcasts/create/page.tsx` - Submit to real API
- `frontend/app/podcasts/[id]/page.tsx` - Fetch real data
- `frontend/app/episodes/page.tsx` - Use real API
- `frontend/app/episodes/[id]/page.tsx` - Fetch real data
- `frontend/components/AudioPlayer.tsx` - Use real audio URLs
- `frontend/app/admin/**/*.tsx` - All admin pages use real API
- [All 27 pages need to be updated]

---

### 8.2 API Client Implementation

#### Core API Client
```typescript
// frontend/lib/api/client.ts
import axios, { AxiosInstance, AxiosError } from 'axios';
import { useRouter } from 'next/navigation';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

class APIClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 30000, // 30 seconds
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor: Add auth token
    this.client.interceptors.request.use(
      (config) => {
        const token = localStorage.getItem('access_token');
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor: Handle errors
    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        if (error.response?.status === 401) {
          // Unauthorized - clear token and redirect to login
          localStorage.removeItem('access_token');
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    );
  }

  // GET request
  async get<T>(url: string, params?: any): Promise<T> {
    const response = await this.client.get<T>(url, { params });
    return response.data;
  }

  // POST request
  async post<T>(url: string, data?: any): Promise<T> {
    const response = await this.client.post<T>(url, data);
    return response.data;
  }

  // PUT request
  async put<T>(url: string, data?: any): Promise<T> {
    const response = await this.client.put<T>(url, data);
    return response.data;
  }

  // PATCH request
  async patch<T>(url: string, data?: any): Promise<T> {
    const response = await this.client.patch<T>(url, data);
    return response.data;
  }

  // DELETE request
  async delete<T>(url: string): Promise<T> {
    const response = await this.client.delete<T>(url);
    return response.data;
  }
}

export const apiClient = new APIClient();
```

---

#### Authentication API
```typescript
// frontend/lib/api/auth.ts
import { apiClient } from './client';

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  is_admin: boolean;
}

export const authAPI = {
  // Login
  async login(data: LoginRequest): Promise<AuthResponse> {
    const response = await apiClient.post<AuthResponse>('/api/v1/auth/login', data);
    // Store token
    localStorage.setItem('access_token', response.access_token);
    return response;
  },

  // Register
  async register(data: RegisterRequest): Promise<AuthResponse> {
    const response = await apiClient.post<AuthResponse>('/api/v1/auth/register', data);
    // Store token
    localStorage.setItem('access_token', response.access_token);
    return response;
  },

  // Logout
  logout(): void {
    localStorage.removeItem('access_token');
  },

  // Get current user
  async getCurrentUser(): Promise<User> {
    return apiClient.get<User>('/api/v1/auth/me');
  },

  // Forgot password
  async forgotPassword(email: string): Promise<void> {
    await apiClient.post('/api/v1/auth/forgot-password', { email });
  },

  // Reset password
  async resetPassword(token: string, newPassword: string): Promise<void> {
    await apiClient.post('/api/v1/auth/reset-password', { token, new_password: newPassword });
  },
};
```

---

#### Podcast API
```typescript
// frontend/lib/api/podcasts.ts
import { apiClient } from './client';

export interface Podcast {
  id: number;
  title: string;
  description: string;
  language: string;
  cover_image?: string;
  is_public: boolean;
  created_at: string;
}

export interface PodcastCreateRequest {
  title: string;
  description: string;
  language: string;
  cover_image_data?: string;
  // ... other fields from wizard
}

export const podcastsAPI = {
  // List podcasts
  async list(params?: { page?: number; limit?: number }): Promise<Podcast[]> {
    return apiClient.get<Podcast[]>('/api/v1/podcasts', params);
  },

  // Get podcast by ID
  async get(id: number): Promise<Podcast> {
    return apiClient.get<Podcast>(`/api/v1/podcasts/${id}`);
  },

  // Create podcast
  async create(data: PodcastCreateRequest): Promise<Podcast> {
    return apiClient.post<Podcast>('/api/v1/podcasts', data);
  },

  // Update podcast
  async update(id: number, data: Partial<PodcastCreateRequest>): Promise<Podcast> {
    return apiClient.patch<Podcast>(`/api/v1/podcasts/${id}`, data);
  },

  // Delete podcast
  async delete(id: number): Promise<void> {
    await apiClient.delete(`/api/v1/podcasts/${id}`);
  },

  // Publish/unpublish
  async togglePublish(id: number, isPublic: boolean): Promise<Podcast> {
    return apiClient.patch<Podcast>(`/api/v1/podcasts/${id}/publish`, { is_public: isPublic });
  },
};
```

---

### 8.3 Auth Context Provider
```typescript
// frontend/lib/auth/AuthProvider.tsx
'use client';

import React, { createContext, useContext, useState, useEffect } from 'react';
import { authAPI, User } from '../api/auth';

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (data: any) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Load user on mount
  useEffect(() => {
    const loadUser = async () => {
      const token = localStorage.getItem('access_token');
      if (token) {
        try {
          const currentUser = await authAPI.getCurrentUser();
          setUser(currentUser);
        } catch (error) {
          // Token invalid, clear it
          localStorage.removeItem('access_token');
        }
      }
      setIsLoading(false);
    };

    loadUser();
  }, []);

  const login = async (email: string, password: string) => {
    const response = await authAPI.login({ email, password });
    setUser(response.user);
  };

  const register = async (data: any) => {
    const response = await authAPI.register(data);
    setUser(response.user);
  };

  const logout = () => {
    authAPI.logout();
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: !!user,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
}
```

---

### 8.4 TanStack Query Integration

**Replace mock data in pages with TanStack Query**:

```typescript
// Example: frontend/app/podcasts/page.tsx
'use client';

import { useQuery } from '@tanstack/react-query';
import { podcastsAPI } from '@/lib/api/podcasts';

export default function PodcastsPage() {
  const { data: podcasts, isLoading, error } = useQuery({
    queryKey: ['podcasts'],
    queryFn: () => podcastsAPI.list(),
  });

  if (isLoading) return <div>Loading podcasts...</div>;
  if (error) return <div>Error loading podcasts</div>;

  return (
    <div>
      <h1>My Podcasts</h1>
      {podcasts?.map((podcast) => (
        <PodcastCard key={podcast.id} podcast={podcast} />
      ))}
    </div>
  );
}
```

---

### 8.5 URL Alignment Verification Table

**CRITICAL TASK**: Before implementation, create comprehensive table comparing all URLs.

**Process**:
1. Run: `cd backend && rg "@router\.(get|post|put|patch|delete)" --no-heading`
2. Run: `cd frontend && rg "(fetch|axios|api\.)" --no-heading`
3. Create table in implementation report

**Example Table Format**:
| Backend URL | Frontend Call Location | Match? | Action Required |
|-------------|------------------------|--------|-----------------|
| /api/v1/podcasts | lib/api/podcasts.ts:15 | ✅ YES | None |
| /api/v1/podcasts/{id} | lib/api/podcasts.ts:20 | ✅ YES | None |
| /api/v1/admin/test | app/admin/test/page.tsx:10 | ❌ NO (missing /api/v1) | FIX FRONTEND |

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Authentication flow completely broken (users cannot login)
- [ ] Critical API endpoints return 500 errors consistently
- [ ] Frontend crashes on load
- [ ] Data corruption detected

---

### 9.1 Rollback Steps

**Step 1: Revert Frontend Code**
```bash
# Find commit before F020 implementation
git log --oneline

# Revert to previous commit
git revert <commit-sha>
git push origin main
```

**Step 2: Verify Frontend Works**
```bash
# Frontend should work with mock data again
cd frontend
npm run dev

# Test in browser
open http://localhost:3000
```

**Step 3: No Database Rollback Needed**
- No database changes were made
- Backend remains functional

**Step 4: Verify Application**
```bash
# Check application health
curl http://localhost:8000/health

# Verify frontend loads
curl http://localhost:3000
```

---

### 9.2 Rollback Testing

- [x] Rollback procedure documented above
- [ ] Rollback tested in staging environment (test during implementation)
- [ ] Rollback script created: N/A (simple git revert)
- [ ] Team notified of rollback procedure

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [ ] User can register a new account
- [ ] User can login with email/password
- [ ] User can logout
- [ ] Authenticated user can create a podcast via wizard
- [ ] Authenticated user can view their podcast list
- [ ] Authenticated user can edit a podcast
- [ ] Authenticated user can delete a podcast
- [ ] Authenticated user can generate an episode
- [ ] Authenticated user can view episode details
- [ ] Authenticated user can play audio from episode
- [ ] Admin user can access admin dashboard
- [ ] Admin user can manage RSS sources
- [ ] Admin user can manage casters
- [ ] Admin user can view all users
- [ ] Unauthenticated users are redirected to login
- [ ] Token expiration handled gracefully (redirect to login)
- [ ] Error messages displayed for API failures
- [ ] Loading states shown during API calls

### Technical Criteria
- [ ] All frontend API calls use real backend endpoints
- [ ] No mock data remaining in codebase
- [ ] Frontend URLs match backend URLs exactly (verified)
- [ ] JWT tokens stored and sent correctly
- [ ] CORS configured correctly (no CORS errors)
- [ ] All API calls include proper error handling
- [ ] All API calls show loading states
- [ ] Optimistic UI updates where appropriate

### Testing Criteria
- [ ] All unit tests pass
- [ ] All integration tests pass
- [ ] All E2E tests pass
- [ ] Test coverage ≥ 85%
- [ ] Manual testing completed on all pages

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (ESLint passes)
- [ ] No type errors (TypeScript compiles with no errors)
- [ ] No security vulnerabilities (npm audit clean)

### Documentation ✅
- [ ] This design document complete
- [ ] API changes documented in `docs/api-design.md` (verified, not changed)
- [ ] DB changes documented in `docs/db_datamodel.md` (N/A - no changes)
- [ ] `CLAUDE.md` updated (if new patterns introduced)
- [ ] Code comments added for complex logic
- [ ] JSDoc comments added for all exported functions

### Database (if applicable) ✅
- [ ] Alembic migration created and tested (N/A - no DB changes)
- [ ] Migration rollback (`downgrade`) tested (N/A)
- [ ] `docs/db_datamodel.md` updated with new schema (N/A)
- [ ] Test database schema updated (N/A)
- [ ] Seed data created and tested (N/A)

### API Alignment (if applicable) ✅
- [ ] Backend endpoints match frontend calls (**CRITICAL** - must verify)
- [ ] `docs/api-design.md` verified (not changed, just verified)
- [ ] Request/response schemas match
- [ ] OpenAPI schema validated (FastAPI auto-generates)

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met (page load < 2s)
- [ ] Security requirements met (JWT auth working)

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F020-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F020-review-prompt.md`
- **Agent Launch**: `docs/prompts/F020-agent-launch.md`
- **Implementation Report**: `docs/reports/F020-implementation-report.md` (to be generated)
- **Code Review Report**: `docs/reports/F020-code-review-report.md` (to be generated)

### Related Features
- **Depends On**: None
- **Blocks**: F021, F022, F023, F024, and all Phase 2+ features
- **Related**: None (this is the foundation)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F020-api-integration`
- **Git Commits**: TBD

---

**Document End**

**Created by**: AI Designer Agent
**Date**: 2025-11-09
**Estimated Implementation Time**: 5-8 days
