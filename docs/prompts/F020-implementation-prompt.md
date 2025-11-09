# Implementation Prompt: F020 - Complete Phase 2 API Integration

**Feature ID**: F020
**Design Document**: `docs/design/F020-API-Integration.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** implementing F020: Complete Phase 2 API Integration.

**Design Document**: `docs/design/F020-API-Integration.md`

This is the **MOST CRITICAL** Phase 1 task. You will connect the existing frontend (88 components, 27 pages with mock data) to the fully functional backend (197 API endpoints).

---

## Critical Requirements for F020

### 🔴 CRITICAL: API Endpoint Alignment

**THIS IS YOUR #1 PRIORITY - F020's biggest risk is URL misalignment**

Before writing ANY code:
1. Extract ALL backend endpoints:
   ```bash
   cd backend && rg "@router\.(get|post|put|patch|delete)" app/api/ --no-heading > /tmp/backend-endpoints.txt
   ```

2. Extract ALL frontend API calls:
   ```bash
   cd frontend && rg "(fetch|axios)" --no-heading > /tmp/frontend-calls.txt
   ```

3. Create comparison table in implementation report
4. Fix mismatches BEFORE implementing

**Auto-Fail if**:
- ❌ Frontend calls `/podcasts` but backend has `/api/v1/podcasts`
- ❌ Frontend calls `/admin/test` but backend has `/api/v1/admin/test`
- ❌ Any URL mismatch between frontend and backend

---

### ✅ NO Database Changes

F020 does NOT change the database schema. Skip all database migration tasks.
- ❌ No Alembic migration needed
- ❌ No docs/db_datamodel.md update needed
- ❌ No seed data needed

---

### ✅ NO Backend API Changes

Backend already has 197 functional endpoints. Do NOT modify backend APIs.
- ❌ No new backend endpoints
- ❌ No changes to backend code (except maybe CORS config if needed)
- ✅ Only frontend code changes

---

## Implementation Workflow

### Step 1: API URL Alignment Verification (BEFORE CODING)

**MANDATORY FIRST STEP**

Extract and compare ALL URLs:

```bash
# Backend endpoints
cd backend
rg "@router\.get" app/api/ --no-heading -A 1 | grep "def " | head -20
rg "@router\.post" app/api/ --no-heading -A 1 | grep "def " | head -20

# Frontend calls (look for fetch, axios, api calls)
cd frontend  
rg "fetch\(" --no-heading | head -20
rg "axios\." --no-heading | head -20
```

Create table:
| Backend URL | Frontend URL | Match? | Fix Required |
|-------------|--------------|--------|--------------|
| /api/v1/podcasts | /api/v1/podcasts | ✅ | None |

Document in implementation report BEFORE Step 2.

---

### Step 2: Setup API Client Infrastructure

Create API client with auth:
- `frontend/lib/api/client.ts` - Base API client with axios
- `frontend/lib/api/auth.ts` - Auth API calls
- `frontend/lib/api/podcasts.ts` - Podcast API calls
- `frontend/lib/api/episodes.ts` - Episode API calls
- `frontend/lib/api/admin.ts` - Admin API calls

**Write tests FIRST for API client**:
```typescript
// frontend/tests/unit/api-client.test.ts
describe('API Client', () => {
  it('should add Authorization header when token exists', () => {
    // Test
  });

  it('should redirect to login on 401', () => {
    // Test
  });
});
```

---

### Step 3: Implement Auth Context

Create auth provider:
- `frontend/lib/auth/AuthProvider.tsx`
- `frontend/lib/auth/useAuth.ts`

**Write tests FIRST**:
```typescript
describe('AuthProvider', () => {
  it('should load user from token on mount', () => {
    // Test
  });
});
```

---

### Step 4: Replace Mock Data Page by Page

For each page (27 total):
1. Write test for page with real API
2. Remove mock data
3. Add TanStack Query hook
4. Handle loading state
5. Handle error state
6. Verify test passes

**Order of pages** (prioritize critical flows):
1. Login page
2. Register page
3. Podcasts list
4. Podcast create wizard
5. Episode list
6. Episode detail
7. Audio player
8. [Continue with remaining 20 pages...]

---

### Step 5: Verify Test Coverage

```bash
cd frontend
npm run test:coverage

# Must show ≥ 85% coverage
```

---

### Step 6: E2E Testing

Run full E2E test:
```bash
cd frontend
npm run e2e

# Test: Login → Create Podcast → Generate Episode → Play Audio
```

---

## F020-Specific Critical Checks

### Before Committing Code

- [ ] API URL alignment table created and verified (CRITICAL)
- [ ] All 27 pages use real APIs (no mock data remaining)
- [ ] JWT auth flow works (login → token → authenticated request)
- [ ] Error handling on all API calls
- [ ] Loading states on all API calls
- [ ] CORS works (no CORS errors in browser console)
- [ ] Audio player uses real MP3 URLs
- [ ] Admin pages work for admin users
- [ ] 401 redirects to login
- [ ] Test coverage ≥ 85%

---

## Forbidden Practices

❌ **NEVER**:
- Modify backend code (except CORS if needed)
- Create database migrations
- Skip API URL verification
- Leave mock data in any component
- Commit without E2E test passing
- Hardcode API URLs (use env vars)

---

## Success Criteria

✅ **F020 Complete When**:
- All pages use real backend APIs
- Authentication flow works end-to-end
- No mock data remaining
- URL alignment verified (table in report)
- Test coverage ≥ 85%
- E2E test passes
- No console errors

---

Start by reading the complete design document, then IMMEDIATELY create the URL alignment table before any coding.

