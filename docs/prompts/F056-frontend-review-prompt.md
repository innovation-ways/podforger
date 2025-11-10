# Code Review Prompt: F056 - Recent Episodes Module (Frontend)

**Feature ID**: F056
**Design Document**: `docs/design/F056-Recent-Episodes-Frontend.md`
**Implementation Report**: `docs/reports/F056-frontend-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: Recent Episodes Module (Frontend)
**Design Document**: `docs/design/F056-Recent-Episodes-Frontend.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [x] Design document: `docs/design/F056-Recent-Episodes-Frontend.md`
- [x] Implementation report: `docs/reports/F056-frontend-implementation-report.md`
- [x] Backend design: `docs/design/F056-Recent-Episodes-Backend.md` (for API contract)
- [x] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [x] `CLAUDE.md` (PodForger coding guidelines)

**Understand**:
- Frontend replaces mock data with real API integration
- 3 new API endpoints consumed (from backend)
- Smart empty state logic (has podcasts vs no podcasts)
- Enhanced episode cards with full info display
- New /dashboard/episodes page with filtering
- Test coverage must be ≥ 80%

---

## Review Stages

### Stage 1: Component Implementation Verification ⚠️ CRITICAL

**Check**: Design doc Section 8.2 lists required components.

#### 1.1 Core Components Checklist

**Commands**:
```bash
cd frontend

# Find modified components
ls -la components/dashboard/RecentEpisodesSection.tsx
ls -la components/dashboard/EpisodeRow.tsx
ls -la components/dashboard/NoEpisodesEmptyState.tsx

# Find new components
ls -la components/episodes/EpisodeDetailSlideOver.tsx
ls -la components/episodes/EpisodeFilters.tsx
ls -la app/\(dashboard\)/dashboard/episodes/page.tsx
```

**Checklist**:
- [ ] RecentEpisodesSection modified (uses real useDashboardData hook)
- [ ] EpisodeRow modified (enhanced with podcast info, description, status badge)
- [ ] NoEpisodesEmptyState modified (smart hasPodcasts logic)
- [ ] EpisodeDetailSlideOver created (slide-over panel)
- [ ] EpisodeFilters created (podcast, date, status filters)
- [ ] AllEpisodesPage created (/dashboard/episodes route)

**Critical Issues** (FAIL if found):
- ❌ Required component missing
- ❌ Component still uses mock data
- ❌ useMockDashboardData still referenced

---

#### 1.2 Hook Implementation Checklist

**Commands**:
```bash
# Find new hooks
ls -la frontend/lib/hooks/useDashboardData.ts
ls -la frontend/lib/hooks/useEpisodesData.ts

# Search for mock data usage
rg "useMockDashboardData" frontend/components/
```

**Checklist**:
- [ ] useDashboardData hook created
- [ ] useEpisodesData hook created
- [ ] useMockDashboardData NOT used in RecentEpisodesSection
- [ ] Both hooks use React Query
- [ ] Proper stale time configured (30s episodes, 5min podcast count)
- [ ] JWT token included in all requests
- [ ] Error handling implemented

**Critical Issues**:
- ❌ Mock data hook still used
- ❌ React Query not used
- ❌ Authentication header missing

---

#### 1.3 TypeScript Types Verification

**Commands**:
```bash
# Find type definitions
ls -la frontend/types/episode.ts

# View type file
cat frontend/types/episode.ts

# Check for 'any' types
rg ":\s*any" frontend/lib/hooks/useDashboardData.ts frontend/lib/hooks/useEpisodesData.ts
rg ":\s*any" frontend/components/episodes/ frontend/components/dashboard/
```

**Checklist**:
- [ ] Type file exists: frontend/types/episode.ts
- [ ] RecentEpisode interface defined with all 18 fields
- [ ] EpisodeListResponse interface defined
- [ ] EpisodeFilters interface defined
- [ ] PodcastCountResponse interface defined
- [ ] No `any` types used (except in tests)
- [ ] All component props typed
- [ ] All hook return types typed

**Critical Issues**:
- ❌ Type definitions missing
- ❌ `any` types used in production code
- ❌ Props not typed

---

### Stage 1 Summary

**Component Implementation Review**: [ ] PASS  [ ] FAIL

**Critical Issues**: [List any]

---

## Stage 2: API Integration Verification ⚠️ CRITICAL

#### 2.1 API Endpoint URLs

**Commands**:
```bash
cd frontend

# Search for API endpoint usage
rg "/api/v1/episodes/recent" lib/hooks/
rg "/api/v1/episodes" lib/hooks/
rg "/api/v1/podcasts/count" lib/hooks/
```

**Checklist**:
- [ ] GET /api/v1/episodes/recent used with ?limit=5
- [ ] GET /api/v1/episodes used with query params (page, per_page, podcast_id, status, date_from, date_to)
- [ ] GET /api/v1/podcasts/count used
- [ ] All URLs match backend design doc exactly
- [ ] Authorization header included: `Bearer ${token}`

**Critical Issues**:
- ❌ Wrong API endpoint URL
- ❌ Missing query parameters
- ❌ Authorization header missing

---

#### 2.2 Response Schema Validation

**Manual Review**: Check API response handling

**Commands**:
```bash
# View useDashboardData implementation
cat frontend/lib/hooks/useDashboardData.ts

# View useEpisodesData implementation
cat frontend/lib/hooks/useEpisodesData.ts
```

**Checklist**:
- [ ] useDashboardData expects `{total: number, items: RecentEpisode[]}`
- [ ] useEpisodesData expects `{total: number, page: number, per_page: number, items: RecentEpisode[]}`
- [ ] Podcast count expects `{count: number, has_podcasts: boolean}`
- [ ] Each RecentEpisode has all 18 fields from design doc
- [ ] Response parsing handles null values (podcast_cover_url, audio_file_path, etc.)

**Critical Issues**:
- ❌ Response schema doesn't match backend
- ❌ Missing required fields

---

#### 2.3 React Query Configuration

**Manual Review**: Verify React Query setup

**Checklist**:
- [ ] Episodes query has staleTime: 30000 (30 seconds)
- [ ] Podcast count query has staleTime: 300000 (5 minutes)
- [ ] Queries have enabled: !!token (don't run without auth)
- [ ] Query keys are unique and descriptive
- [ ] refetch functions exposed for manual updates

**Critical Issues**:
- ❌ Incorrect stale time
- ❌ Queries run without authentication

---

### Stage 2 Summary

**API Integration Review**: [ ] PASS  [ ] FAIL

**Critical Issues**: [List any]

---

## Stage 3: TDD Compliance ⚠️ CRITICAL

#### 3.1 Test Execution

**Commands**:
```bash
cd frontend

# Run all tests
npm run test

# Check for failures
npm run test 2>&1 | grep "FAIL"

# Check for skipped
npm run test 2>&1 | grep "SKIP"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests
- [ ] Tests execute in < 60 seconds

**Critical Issues**:
- ❌ Any tests failing
- ❌ Tests skipped without justification

---

#### 3.2 Test Coverage

**Commands**:
```bash
cd frontend

# Run coverage report
npm run test:coverage

# Check overall coverage
npm run test:coverage 2>&1 | grep "All files"
```

**Checklist**:
- [ ] Overall coverage ≥ 80%
- [ ] useDashboardData tested (6 tests: fetch, loading, error, refetch, auth, no token)
- [ ] useEpisodesData tested (8 tests: filters, pagination, loading, error)
- [ ] RecentEpisodesSection tested (6 tests: loading, data, empty states, view all link)
- [ ] EpisodeRow tested (12 tests: all display elements, interactions)
- [ ] NoEpisodesEmptyState tested (2 tests: has podcasts vs no podcasts)
- [ ] EpisodeStatusBadge tested (4 tests: display, color, icon, click)
- [ ] EpisodeFilters tested (6 tests: filter inputs, apply, clear)
- [ ] AllEpisodesPage tested (5 tests: list, filters, pagination, empty state)

**Coverage Breakdown**:
- Component tests: ≥ 35 tests
- Hook tests: ≥ 14 tests
- **Total**: ≥ 49 tests

**Critical Issues**:
- ❌ Coverage < 80%
- ❌ Core components not tested
- ❌ Hooks not tested

---

#### 3.3 Test Quality Review

**Manual Review**: Check test implementation

**Commands**:
```bash
# View hook tests
cat frontend/lib/hooks/__tests__/useDashboardData.test.ts
cat frontend/lib/hooks/__tests__/useEpisodesData.test.ts

# View component tests
ls frontend/components/dashboard/__tests__/
ls frontend/components/episodes/__tests__/
```

**Checklist**:
- [ ] Tests follow Arrange-Act-Assert pattern
- [ ] Mocks used for fetch/API calls
- [ ] Loading states tested
- [ ] Error states tested
- [ ] User interactions tested (clicks, form inputs)
- [ ] Accessibility tested (ARIA labels, keyboard nav)

**Critical Issues**:
- ❌ Tests don't cover error cases
- ❌ No loading state tests
- ❌ No interaction tests

---

### Stage 3 Summary

**TDD Compliance Review**: [ ] PASS  [ ] FAIL

**Test Coverage**: XX%

**Critical Issues**: [List any]

---

## Stage 4: Security Review ⚠️ HIGH

#### 4.1 Security Scan

**Commands**:
```bash
cd frontend

# Run npm audit
npm audit --production

# Check for high/critical
npm audit --production | grep "high\|critical"
```

**Checklist**:
- [ ] No CRITICAL severity vulnerabilities
- [ ] No HIGH severity vulnerabilities
- [ ] Dependencies up to date

**Critical Issues**:
- ❌ CRITICAL vulnerability found

**High Issues**:
- 🟠 HIGH vulnerability found

---

#### 4.2 XSS Prevention Check

**Commands**:
```bash
# Search for dangerouslySetInnerHTML
rg "dangerouslySetInnerHTML" frontend/components/

# Search for innerHTML
rg "innerHTML" frontend/components/

# Search for eval
rg "eval\(" frontend/
```

**Checklist**:
- [ ] No dangerouslySetInnerHTML with user data
- [ ] No innerHTML with user data
- [ ] No eval() usage
- [ ] All user text rendered via React (automatic escaping)

**Critical Issues**:
- ❌ XSS vulnerability (dangerouslySetInnerHTML with user content)

---

#### 4.3 Authorization Check

**Manual Review**: Verify auth protection

**Check**:
```typescript
// In useDashboardData:
const { token } = useAuth();  // Must get token from auth context

// In query config:
enabled: !!token,  // Don't run without token

// In fetch:
headers: { 'Authorization': `Bearer ${token}` }  // Must send token
```

**Checklist**:
- [ ] All API calls require authentication
- [ ] Hooks don't run without token (enabled: !!token)
- [ ] Authorization header sent with every request
- [ ] Token retrieved from secure auth context (not localStorage directly)

**Critical Issues**:
- ❌ API calls made without authentication
- ❌ Token stored insecurely

---

### Stage 4 Summary

**Security Review**: [ ] PASS  [ ] FAIL

**Critical Issues**: [List any]

---

## Stage 5: TypeScript & Linting ⚠️ HIGH

#### 5.1 TypeScript Type Checking

**Commands**:
```bash
cd frontend

# Run TypeScript compiler check
npx tsc --noEmit

# Check for errors
npx tsc --noEmit 2>&1 | grep "error TS"
```

**Checklist**:
- [ ] No TypeScript errors
- [ ] All props typed
- [ ] All function return types specified
- [ ] No implicit any

**High Issues**:
- 🟠 TypeScript errors found

---

#### 5.2 Linting

**Commands**:
```bash
cd frontend

# Run ESLint
npm run lint

# Check for errors
npm run lint 2>&1 | grep "error"
```

**Checklist**:
- [ ] ESLint passes (0 errors)
- [ ] No unused variables
- [ ] No console.log statements
- [ ] Consistent code style

**Medium Issues**:
- 🟡 Linting errors found

---

### Stage 5 Summary

**TypeScript & Linting Review**: [ ] PASS  [ ] ACCEPTABLE

**Issues**: [List any]

---

## Stage 6: Accessibility Review 📊 MEDIUM

#### 6.1 ARIA Labels Check

**Commands**:
```bash
# Search for buttons without labels
rg "Button" frontend/components/dashboard/EpisodeRow.tsx -A 2 -B 2
rg "Button" frontend/components/episodes/EpisodeFilters.tsx -A 2 -B 2
```

**Checklist**:
- [ ] Play button has aria-label describing episode
- [ ] Status badge button has aria-label
- [ ] Filter buttons have descriptive labels
- [ ] Icon-only buttons have aria-label

**Example GOOD**:
```typescript
<Button aria-label={`Play ${episode.title}`}>
  <PlayIcon />
</Button>
```

**Example BAD**:
```typescript
<Button>  {/* Missing aria-label */}
  <PlayIcon />
</Button>
```

**Medium Issues**:
- 🟡 Missing aria-labels

---

#### 6.2 Keyboard Navigation

**Manual Review**: Check keyboard accessibility

**Checklist**:
- [ ] All interactive elements keyboard accessible (Tab navigation)
- [ ] Slide-over panel closable with ESC key
- [ ] Filters operable with keyboard
- [ ] Focus management in slide-over (trap focus when open)
- [ ] No keyboard traps

**Medium Issues**:
- 🟡 Keyboard navigation issues

---

#### 6.3 Color Contrast

**Manual Review**: Check WCAG AA compliance

**Checklist**:
- [ ] Status badge colors meet WCAG AA contrast ratio
- [ ] Text readable on backgrounds
- [ ] Focus indicators visible

**Medium Issues**:
- 🟡 Color contrast issues

---

### Stage 6 Summary

**Accessibility Review**: [ ] GOOD  [ ] ACCEPTABLE

**Issues**: [List any]

---

## Stage 7: Code Quality Review 📊 MEDIUM

#### 7.1 Component Structure

**Manual Review**: Check component organization

**Checklist**:
- [ ] Components follow single responsibility principle
- [ ] Reusable logic extracted to hooks
- [ ] No duplicate code
- [ ] Props destructured cleanly
- [ ] Early returns for error/loading states

**Medium Issues**:
- 🟡 Code organization issues

---

#### 7.2 Naming Conventions

**Manual Review**: Check naming consistency

**Checklist**:
- [ ] Components: PascalCase
- [ ] Functions/variables: camelCase
- [ ] Files: kebab-case or PascalCase (consistent)
- [ ] Descriptive names (no single letters except loop counters)

**Medium Issues**:
- 🟡 Naming inconsistencies

---

### Stage 7 Summary

**Code Quality Review**: [ ] GOOD  [ ] ACCEPTABLE

**Issues**: [List any]

---

## Stage 8: Performance Review 📊 MEDIUM

#### 8.1 React Query Optimization

**Manual Review**: Check caching strategy

**Checklist**:
- [ ] Appropriate stale times set
- [ ] Query keys structured for granular invalidation
- [ ] Unnecessary refetches avoided
- [ ] Loading states prevent flickering

**Medium Issues**:
- 🟡 Performance optimizations needed

---

#### 8.2 Component Optimization

**Manual Review**: Check render optimization

**Checklist**:
- [ ] No unnecessary re-renders
- [ ] Large lists use virtualization (if >100 items)
- [ ] Images lazy loaded

**Medium Issues**:
- 🟡 Performance issues found

---

### Stage 8 Summary

**Performance Review**: [ ] GOOD  [ ] ACCEPTABLE

---

## Final Review Decision

### Review Summary

**Stage 1: Component Implementation**: [ ] PASS  [ ] FAIL
**Stage 2: API Integration**: [ ] PASS  [ ] FAIL
**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL
**Stage 4: Security**: [ ] PASS  [ ] FAIL
**Stage 5: TypeScript & Linting**: [ ] PASS  [ ] ACCEPTABLE
**Stage 6: Accessibility**: [ ] GOOD  [ ] ACCEPTABLE
**Stage 7: Code Quality**: [ ] GOOD  [ ] ACCEPTABLE
**Stage 8: Performance**: [ ] GOOD  [ ] ACCEPTABLE

### Issues Found

**CRITICAL Issues** (must fix):
1. [Issue]

**HIGH Issues** (should fix):
1. [Issue]

**MEDIUM Issues** (can defer):
1. [Issue]

### Test Coverage

**Total Tests**: XX
**Coverage**: XX%

### PASS/FAIL Decision

**Decision**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain]

**Blocking Issues**: [List critical/high issues that must be fixed before merge]

**Non-Blocking Issues**: [List medium issues that can be addressed in follow-up]

---

## Output: Code Review Report

Generate report at: `docs/reports/F056-frontend-code-review-report.md`

**Include**:
- All stage summaries
- All issues categorized by severity
- PASS/FAIL decision
- Test coverage percentage
- Test count breakdown
- Recommendations for improvements
- Accessibility audit results

---

**Review Prompt End**
