# How to Execute User Details Enhancement Code Review

## Quick Start

To execute the code review, use the code-reviewer agent with the comprehensive prompt:

```bash
# From the project root
claude code-review @docs/prompts/USER-DETAILS-ENHANCEMENT-Code-Review-Prompt.md
```

Or use the Task tool to launch the code-reviewer agent:

```
Please review the User Details Enhancement implementation using the prompt at docs/prompts/USER-DETAILS-ENHANCEMENT-Code-Review-Prompt.md.

Write the review report to docs/reports/USER-DETAILS-ENHANCEMENT-CODE-REVIEW-REPORT.md.

Focus on:
1. Database migration safety (data preservation)
2. Avatar upload security (file validation, size limits)
3. Frontend-backend integration completeness
4. Theme system implementation correctness
5. Test coverage adequacy

Time estimate: 4-6 hours for thorough review.
```

## What the Reviewer Will Check

### Backend (40% of review time)
1. **Database Migration** - Data preservation during full_name split
2. **Models** - User and UserPreference relationships
3. **Schemas** - Validation rules for country/language codes
4. **Service Layer** - Avatar processing with Pillow, preferences management
5. **API Endpoints** - Authentication, multipart form data, error handling

### Frontend (35% of review time)
1. **Types & API Client** - TypeScript interfaces, API integration
2. **React Query Hooks** - Cache management, mutations
3. **Theme Context** - System preference detection, dark mode application
4. **Settings Page UI** - All form sections, avatar upload flow
5. **Navigation** - Sidebar and header avatar display

### Documentation (10% of review time)
1. **db_datamodel.md** - Updated schemas
2. **CLAUDE.md** - Common pitfalls notes

### Cross-Cutting (15% of review time)
1. **Security** - Avatar upload validation, authentication
2. **Performance** - Database queries, caching strategy
3. **Error Handling** - User-facing messages, edge cases
4. **Test Coverage** - Unit and integration tests

## Files to Review

### Critical Files (Must Review)
```
backend/alembic/versions/2025_11_06_0831_0208a9ac0c9a_split_name_add_user_details_and_.py
backend/app/models/user.py
backend/app/models/user_preference.py
backend/app/services/user_profile_service.py
backend/app/api/v1/user_profile.py
frontend/lib/contexts/ThemeContext.tsx
frontend/app/(dashboard)/dashboard/settings/page.tsx
```

### Important Files (Should Review)
```
backend/app/schemas/user.py
backend/app/schemas/user_preference.py
frontend/lib/api/types.ts
frontend/lib/api/userProfile.ts
frontend/lib/hooks/useUserProfile.ts
frontend/components/layout/Sidebar.tsx
frontend/components/layout/AuthenticatedHeader.tsx
```

### Documentation (Must Verify)
```
docs/db_datamodel.md (lines 1-10, 801-872)
CLAUDE.md (lines 122-131)
```

## Key Review Concerns

### 🔴 Critical Issues to Watch For

1. **Data Loss in Migration**
   - full_name split must preserve all existing data
   - Migration must be reversible

2. **Avatar Security**
   - File size validation (5MB max)
   - Image verification with Pillow
   - No arbitrary file upload

3. **Authentication Bypass**
   - All endpoints require auth
   - Users only access own data

4. **Database Integrity**
   - Foreign keys with CASCADE
   - UNIQUE constraint on user_preferences.user_id

### 🟡 Important Issues to Check

1. **Avatar Processing**
   - Crop to square correctly
   - Resize to 512x512 exactly
   - JPEG conversion with quality=85

2. **Theme System**
   - System preference detection works
   - Dark class applied to document
   - Event listener cleanup

3. **Form Validation**
   - Country code: 2 uppercase letters
   - Email format validation
   - File type validation

4. **Cache Management**
   - React Query invalidation
   - Avatar cache busting with timestamp
   - Stale time appropriate (5 min)

### 🟢 Nice-to-Have Checks

1. **Code Quality**
   - Consistent naming conventions
   - Proper TypeScript types
   - Clear error messages

2. **User Experience**
   - Loading states during operations
   - Success/error toast notifications
   - Form reset after submit

3. **Performance**
   - No N+1 queries
   - Efficient image processing
   - Minimal re-renders

## Expected Test Commands

The reviewer should verify these commands work:

### Backend Tests
```bash
# Service tests
docker-compose exec backend pytest tests/unit/services/test_user_profile_service.py -v

# API tests
docker-compose exec backend pytest tests/integration/api/test_user_profile_api.py -v

# Migration test
docker-compose exec backend alembic upgrade head
docker-compose exec backend alembic current
docker-compose exec backend alembic downgrade -1
docker-compose exec backend alembic upgrade head
```

### Frontend Tests
```bash
# Type checking
cd frontend && npx tsc --noEmit

# Component tests (if they exist)
cd frontend && npm test -- settings

# Build verification
cd frontend && npm run build
```

### Manual Testing
```bash
# API endpoint testing
curl -X GET http://localhost:8000/users/me/profile -H "Authorization: Bearer TOKEN"
curl -X POST http://localhost:8000/users/me/avatar -H "Authorization: Bearer TOKEN" -F "file=@test.jpg"
```

## Review Report Format

The reviewer will generate a report at:
`docs/reports/USER-DETAILS-ENHANCEMENT-CODE-REVIEW-REPORT.md`

Expected sections:
1. **Executive Summary** - Overall assessment, recommendation
2. **Detailed Findings** - Category-by-category results
3. **Security Analysis** - Authentication, avatar security, data validation
4. **Performance Analysis** - Database queries, caching, image processing
5. **Test Coverage** - Current coverage, missing tests
6. **Documentation Quality** - Completeness and accuracy
7. **Migration Safety** - Data preservation, rollback plan
8. **Action Items** - Required fixes, recommendations, future work

## Review Outcomes

### ✅ APPROVE
- 0 critical issues
- 80%+ test coverage
- All security checks pass
- Documentation complete

### ⚠️ CONDITIONAL APPROVE
- Minor issues only
- 70-80% test coverage
- Security acceptable with notes
- Action items for post-merge

### ❌ REJECT
- Any critical issues found
- <70% test coverage
- Security vulnerabilities
- Data loss risk in migration

## Post-Review Actions

After review completion:

1. **If Approved**:
   - Merge feature branch
   - Run migration on staging
   - Monitor for errors
   - Deploy to production

2. **If Conditional**:
   - Fix required items
   - Re-review critical sections
   - Merge with tracking

3. **If Rejected**:
   - Address critical issues
   - Request full re-review
   - Do not merge

## Estimation

- **Review Time**: 4-6 hours
- **Fix Time** (if issues): 2-8 hours depending on severity
- **Re-review Time**: 1-2 hours

Total: 7-16 hours for complete review cycle

## Questions During Review

If the reviewer has questions:
1. Check CLAUDE.md for conventions
2. Check db_datamodel.md for schema details
3. Check existing similar implementations (user auth endpoints)
4. Ask clarifying questions in review report

## Success Criteria

Review is complete when:
- [ ] All checklist items verified
- [ ] Security concerns addressed
- [ ] Test coverage assessed
- [ ] Documentation verified
- [ ] Report generated with clear recommendation
- [ ] Action items prioritized by severity
