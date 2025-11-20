# F026: Public Library Browsing Page - Agent Prompts

**Status**: Draft
**Version**: 1.0
**Last Updated**: 2025-11-20
**Feature ID**: F026
**Purpose**: Implementation and code review prompts for AI agents

---

## Overview

This document contains comprehensive prompts for AI agents to implement and review the F026 Public Library Browsing Page feature. Each prompt is designed to be self-contained and includes all necessary context for autonomous execution.

**Workflow**: Workflow B (Fast Track) - 6 phases, 85-130 minutes

**Design Documents**:
- Overview: `DD-F026-Overview.md`
- Database: `DD-F026-Database.md`
- Backend: `DD-F026-Backend.md`
- Frontend: `DD-F026-Frontend.md`

---

## 1. Backend Implementation Prompt

**Agent Type**: Backend Implementation Agent
**Estimated Duration**: 30-40 minutes
**Deliverable**: Backend endpoint with tests (80%+ coverage)

### Prompt:

```markdown
# Task: Implement F026 Public Library Backend Endpoint

You are tasked with implementing the backend API endpoint for the F026 Public Library Browsing Page feature using Test-Driven Development (TDD).

## Context

**Feature**: Public Library Browsing Page (F026)
**Workflow**: Workflow B (Fast Track)
**Test Coverage Requirement**: 80%+ for all modules
**Dependencies**: F025 (Public/Private Episode Publishing - verify is_public field exists)

## Design Documents

Read the following design documents before starting:
1. `docs/design/DD-F026-Overview.md` - Feature overview and business logic
2. `docs/design/DD-F026-Database.md` - Database schema and queries
3. `docs/design/DD-F026-Backend.md` - Complete backend specification with code examples

## Requirements

### Endpoint Specification

**Create**: `GET /api/v1/episodes/public`

**Parameters**:
- `content_area` (optional string): Content area slug filter
- `page` (integer, default=1, min=1): Page number
- `per_page` (integer, default=20, min=1, max=50): Episodes per page

**Response**: Paginated list of public episodes with nested podcast and creator data

**Business Logic**:
1. Require authentication (JWT token)
2. Filter: `status = 'completed'`, `is_active = true`
3. Filter: `is_public = true` (if F025 migration exists - verify first)
4. Filter by content_area if provided (validate slug exists)
5. Join: episodes → podcasts → users
6. Join: episodes → podcasts → podcast_content_areas → content_areas
7. Sort: `published_date DESC` (most recent first)
8. Paginate: 20 episodes per page (max 50)
9. Convert `cover_image` BYTEA to Base64 data URL
10. Return: items, total, page, per_page, pages, has_next, has_prev

### TDD Implementation Steps (Red-Green-Refactor)

**Phase 1: RED - Write Failing Tests (10 min)**

Create test file: `backend/tests/unit/api/v1/test_episodes_public.py`

Write 7 failing unit tests:
1. `test_list_public_episodes_success` - Basic success case with 3 episodes
2. `test_list_public_episodes_pagination` - Verify pagination metadata (page 2 of 3)
3. `test_list_public_episodes_filter_by_content_area` - Filter by "technology"
4. `test_list_public_episodes_content_area_not_found` - 404 for invalid slug
5. `test_list_public_episodes_empty_results` - Handle zero episodes gracefully
6. `test_list_public_episodes_sorting_by_published_date_desc` - Verify DESC sort
7. `test_list_public_episodes_cover_image_base64_conversion` - Base64 encoding

**Phase 2: GREEN - Implement Endpoint (15 min)**

File: `backend/app/api/v1/episodes.py`

1. Add route: `@router.get("/public", response_model=PublicEpisodeListResponse)`
2. Implement query logic:
   - Use SQLAlchemy async with `joinedload()` and `selectinload()`
   - Prevent N+1 queries
   - Validate content_area exists before filtering
   - Calculate pagination metadata
   - Convert cover_image BYTEA to Base64
   - Concatenate first_name + last_name for full_name
3. Add Pydantic schemas in `backend/app/schemas/episode.py`:
   - `PublicEpisodeItem` - Episode with nested data
   - `PublicEpisodeListResponse` - Paginated response

**Phase 3: REFACTOR - Optimize & Clean (5 min)**

1. Extract query logic to service layer (optional)
2. Add type hints to all functions
3. Add docstrings with examples
4. Optimize joins and query performance
5. Ensure all tests pass

**Phase 4: Integration Tests (10 min)**

Create: `backend/tests/integration/api/v1/test_episodes_public_integration.py`

Write 3 integration tests with real database:
1. `test_list_public_episodes_full_workflow` - Create user, podcast, episodes, fetch
2. `test_list_public_episodes_content_area_filtering` - Real junction table query
3. `test_list_public_episodes_authentication_required` - 401 without token

## Files to Create/Modify

**Create**:
- `backend/tests/unit/api/v1/test_episodes_public.py` (unit tests)
- `backend/tests/integration/api/v1/test_episodes_public_integration.py` (integration tests)

**Modify**:
- `backend/app/api/v1/episodes.py` - Add new endpoint
- `backend/app/schemas/episode.py` - Add PublicEpisodeItem and PublicEpisodeListResponse schemas

## Verification Steps

Before marking complete:
1. ✅ All unit tests pass (7 tests)
2. ✅ All integration tests pass (3 tests)
3. ✅ Test coverage >= 80% for new code
4. ✅ Type checking passes: `mypy backend/app/api/v1/episodes.py`
5. ✅ Linting passes: `ruff check backend/app/api/v1/episodes.py`
6. ✅ Manual test: `curl http://localhost:8000/api/v1/episodes/public`

## Expected Output

Provide:
1. Summary of implementation
2. Test results (pass/fail for each test)
3. Code coverage report
4. Any issues encountered and how they were resolved

## Important Notes

- **F025 Dependency**: Check if `episodes.is_public` field exists. If not, document this and use only `status` and `is_active` filters
- **N+1 Prevention**: Use `joinedload()` and `selectinload()` for all relationships
- **Error Handling**: Return proper HTTP status codes (400, 401, 404, 500)
- **Security**: Validate all user inputs, use parameterized queries
- **Performance**: Target <100ms response time for 20 episodes
```

---

## 2. Backend Code Review Prompt

**Agent Type**: Code Reviewer Agent
**Estimated Duration**: 15-20 minutes
**Deliverable**: Code review report with required fixes

### Prompt:

```markdown
# Task: Code Review F026 Backend Implementation

You are tasked with performing a comprehensive code review of the F026 Public Library backend endpoint implementation.

## Context

**Feature**: F026 Public Library Browsing Page
**Workflow**: Workflow B (Fast Track)
**Files to Review**:
- `backend/app/api/v1/episodes.py` - New endpoint
- `backend/app/schemas/episode.py` - New schemas
- `backend/tests/unit/api/v1/test_episodes_public.py` - Unit tests
- `backend/tests/integration/api/v1/test_episodes_public_integration.py` - Integration tests

## Design Documents

Review against specifications in:
1. `docs/design/DD-F026-Backend.md` - Backend API specification
2. `docs/design/DD-F026-Database.md` - Database query patterns

## Review Checklist

### 1. Architecture Review (30% weight)

**Contract Compliance**:
- [ ] Endpoint matches OpenAPI spec: `GET /api/v1/episodes/public`
- [ ] Request parameters match spec (content_area, page, per_page)
- [ ] Response format matches PublicEpisodeListResponse schema
- [ ] HTTP status codes correct (200, 400, 401, 404, 500)

**SOLID Principles**:
- [ ] Single Responsibility: Endpoint only handles HTTP, logic in services
- [ ] Dependency Inversion: Uses dependency injection for database session
- [ ] Interface Segregation: Pydantic schemas are focused and minimal

**Code Organization**:
- [ ] Route handler is clean and readable (<50 lines)
- [ ] Business logic properly separated
- [ ] Schemas in correct file (`backend/app/schemas/episode.py`)

### 2. Security Review (30% weight)

**SQL Injection**:
- [ ] All queries use SQLAlchemy ORM (no raw SQL)
- [ ] Parameters are properly bound
- [ ] No string concatenation in queries

**Access Control**:
- [ ] JWT authentication required (`Depends(get_current_user)`)
- [ ] No guest access allowed
- [ ] User email not exposed in response

**Input Validation**:
- [ ] Query parameters validated (page >= 1, per_page 1-50)
- [ ] Content area slug validated before use
- [ ] No user input directly in query without validation

**Data Exposure**:
- [ ] Only public episodes returned
- [ ] Only completed episodes returned
- [ ] Only active podcasts and episodes

### 3. Performance Review (20% weight)

**Query Optimization**:
- [ ] Uses `joinedload()` or `selectinload()` to prevent N+1 queries
- [ ] Pagination implemented correctly (LIMIT/OFFSET)
- [ ] Count query optimized (single query, not fetching all rows)
- [ ] No unnecessary database hits

**Response Time**:
- [ ] Target <100ms for 20 episodes achievable
- [ ] Efficient Base64 encoding (not repeated unnecessarily)
- [ ] Minimal data serialization overhead

**Potential Issues**:
- [ ] Check for N+1 query patterns
- [ ] Verify joins are not causing Cartesian products
- [ ] Ensure indexes are used (check EXPLAIN ANALYZE)

### 4. Code Quality Review (20% weight)

**Type Safety**:
- [ ] All functions have type hints
- [ ] Pydantic schemas have correct types
- [ ] No `Any` types without justification

**Error Handling**:
- [ ] HTTPException used for errors (not generic Exception)
- [ ] Error messages are clear and actionable
- [ ] All edge cases handled (empty results, invalid params)

**Code Style**:
- [ ] Follows PEP 8 conventions
- [ ] Docstrings for all public functions
- [ ] Variable names are descriptive
- [ ] No code duplication (DRY principle)

**Testing**:
- [ ] Unit test coverage >= 80%
- [ ] Integration tests cover happy path + error cases
- [ ] Tests are independent and idempotent
- [ ] Test names clearly describe what they test

## Review Process

1. **Read Design Documents**: Review DD-F026-Backend.md and DD-F026-Database.md
2. **Review Code**: Systematically check each file against checklist
3. **Run Tests**: Execute test suite and verify coverage
4. **Check Performance**: Review query patterns for N+1 issues
5. **Security Audit**: Verify authentication, authorization, input validation

## Output Format

Provide a structured code review report:

### Executive Summary
- Overall assessment: APPROVED / APPROVED WITH CHANGES / REJECTED
- Critical issues count
- Major issues count
- Minor issues count
- Code coverage: X%

### Critical Issues (Must Fix Before Merge)
1. **[CRITICAL] Title**: Description, location, impact, fix

### Major Issues (Should Fix Before Merge)
1. **[MAJOR] Title**: Description, location, impact, fix

### Minor Issues (Nice to Have)
1. **[MINOR] Title**: Description, location, suggestion

### Security Audit Results
- SQL Injection: PASS / FAIL
- Access Control: PASS / FAIL
- Input Validation: PASS / FAIL
- Data Exposure: PASS / FAIL

### Performance Analysis
- N+1 Queries: PASS / FAIL
- Query Efficiency: GOOD / ACCEPTABLE / NEEDS IMPROVEMENT
- Expected Response Time: <100ms / <200ms / >200ms

### Test Coverage Report
- Unit Tests: X% coverage
- Integration Tests: X tests, Y passed, Z failed
- Missing Coverage: [List uncovered lines/branches]

### Recommendations
1. Priority improvements
2. Future enhancements
3. Documentation needs

## Expected Outcome

Either:
1. **APPROVED**: Code meets all standards, ready to merge
2. **APPROVED WITH CHANGES**: Minor issues to address, not blocking
3. **REJECTED**: Critical issues found, requires rework before merge
```

---

## 3. Frontend Implementation Prompt

**Agent Type**: Frontend Implementation Agent
**Estimated Duration**: 40-60 minutes
**Deliverable**: Frontend page with tests (80%+ E2E coverage)

### Prompt:

```markdown
# Task: Implement F026 Public Library Frontend Page

You are tasked with implementing the frontend Public Library page using Test-Driven Development (TDD) and the Audio-First Editorial design aesthetic.

## Context

**Feature**: F026 Public Library Browsing Page
**Workflow**: Workflow B (Fast Track)
**Design Aesthetic**: Audio-First Editorial Minimalism
**Test Coverage Requirement**: E2E tests for critical user flows
**Tech Stack**: Next.js 16, React 19, TypeScript, TanStack Query, Tailwind CSS 4, shadcn/ui

## Design Documents

Read the following design documents before starting:
1. `docs/design/DD-F026-Overview.md` - Feature overview
2. `docs/design/DD-F026-Frontend.md` - Complete frontend design specification with code examples

## Requirements

### Page Specification

**Create**: `/library` page at `app/library/page.tsx`

**Features**:
1. Hero header with animated waveform background
2. Content area filter sidebar (sticky)
3. Episode grid with asymmetric layout (first episode featured)
4. Inline audio player (sticky at top when playing)
5. Infinite scroll with "Load More" button
6. Smooth animations and transitions

### Components to Create

1. **Waveform Component** (`components/library/Waveform.tsx`)
   - Canvas-based audio waveform visualization
   - Animated or static mode
   - Customizable color and height

2. **EnhancedEpisodeCard Component** (`components/library/EnhancedEpisodeCard.tsx`)
   - Reuses core EpisodeCard structure
   - Adds waveform background on hover
   - Featured variant (larger, more detail)
   - Play button with hover effects
   - Gradient accent line on hover

3. **ContentAreaFilter Component** (`components/library/ContentAreaFilter.tsx`)
   - Sidebar with filter options
   - Active filter indicator
   - Episode count badges
   - Decorative waveform at bottom

4. **LibraryPage Component** (`app/library/page.tsx`)
   - Main page layout
   - Integrates all components
   - Handles state management (TanStack Query)
   - URL parameter synchronization

### Design System Implementation

**Colors**: Implement dark theme with audio visualizer accents
```css
--color-bg-primary: #0a0a0f
--color-bg-tertiary: #1e1e28
--color-accent-primary: #6366f1 (indigo)
--color-accent-secondary: #8b5cf6 (purple)
--color-accent-tertiary: #ec4899 (pink)
```

**Typography**: Distinctive serif + refined sans
```css
--font-display: 'Cormorant Garamond', Georgia, serif
--font-body: 'Sora', system-ui, sans-serif
```

**Animations**: Smooth, audio-inspired
- Page load with staggered card entrance
- Hover effects with glow and scale
- Waveform animation on canvas

### TDD Implementation Steps

**Phase 1: RED - Write Failing E2E Tests (15 min)**

Create: `frontend/tests/e2e/specs/public-library.spec.ts`

Write 5 E2E tests:
1. `test_library_page_loads_and_displays_episodes` - Verify 20 episodes load
2. `test_content_area_filtering_works` - Select filter, verify results
3. `test_audio_player_appears_on_play_click` - Click play, verify player
4. `test_load_more_button_loads_next_page` - Pagination works
5. `test_episode_title_navigates_to_detail` - Click title, verify navigation

**Phase 2: GREEN - Implement Components (30 min)**

1. Create Waveform component with canvas animation
2. Create EnhancedEpisodeCard with all features
3. Create ContentAreaFilter sidebar
4. Create LibraryPage with layout and state management
5. Implement API client function: `fetchPublicEpisodes()`
6. Add TypeScript types for PublicEpisodeItem

**Phase 3: REFACTOR - Polish & Optimize (15 min)**

1. Add loading states (skeleton screens)
2. Add error boundaries
3. Optimize re-renders (React.memo, useMemo)
4. Add smooth transitions
5. Ensure responsive design works (mobile, tablet, desktop)
6. Verify accessibility (WCAG AA)

## Files to Create/Modify

**Create**:
- `app/library/page.tsx` - Main library page
- `components/library/Waveform.tsx` - Waveform visualization
- `components/library/EnhancedEpisodeCard.tsx` - Enhanced episode card
- `components/library/ContentAreaFilter.tsx` - Filter sidebar
- `lib/api/episodes.ts` - Add `fetchPublicEpisodes()` function
- `lib/types/episode.ts` - Add PublicEpisodeItem type
- `tests/e2e/specs/public-library.spec.ts` - E2E tests

**Modify**:
- `app/globals.css` - Add design system CSS variables
- `tailwind.config.ts` - Add custom colors and fonts

## Verification Steps

Before marking complete:
1. ✅ All E2E tests pass (5 tests)
2. ✅ Page loads without errors
3. ✅ Filtering works correctly
4. ✅ Audio player integrates properly
5. ✅ Responsive on mobile/tablet/desktop
6. ✅ Accessibility audit passes (axe-core)
7. ✅ Performance: First Contentful Paint <1.5s
8. ✅ No console errors or warnings

## Expected Output

Provide:
1. Summary of implementation
2. E2E test results
3. Screenshots of key states (desktop + mobile)
4. Accessibility audit results
5. Performance metrics (Lighthouse)
6. Any design deviations or improvements made

## Important Notes

- **Reuse Existing Components**: Use existing EpisodeCard and InlineAudioPlayer as base
- **Design Fidelity**: Follow DD-F026-Frontend.md design specifications closely
- **Accessibility**: WCAG 2.1 AA compliance required
- **Performance**: Optimize images, lazy load components
- **State Management**: Use TanStack Query for server state, React state for UI
```

---

## 4. Frontend Code Review Prompt

**Agent Type**: Code Reviewer Agent
**Estimated Duration**: 15-20 minutes
**Deliverable**: Frontend code review report

### Prompt:

```markdown
# Task: Code Review F026 Frontend Implementation

You are tasked with performing a comprehensive code review of the F026 Public Library frontend implementation.

## Context

**Feature**: F026 Public Library Browsing Page
**Design Aesthetic**: Audio-First Editorial Minimalism
**Files to Review**:
- `app/library/page.tsx` - Main page
- `components/library/Waveform.tsx`
- `components/library/EnhancedEpisodeCard.tsx`
- `components/library/ContentAreaFilter.tsx`
- `lib/api/episodes.ts`
- `tests/e2e/specs/public-library.spec.ts`

## Design Documents

Review against specifications in:
1. `docs/design/DD-F026-Frontend.md` - Complete design specification

## Review Checklist

### 1. Design Fidelity (30% weight)

**Visual Design**:
- [ ] Color system matches specification (dark theme, indigo/purple/pink accents)
- [ ] Typography uses Cormorant Garamond + Sora fonts
- [ ] Spacing follows 8px grid system
- [ ] Border radius values match design tokens

**Layout**:
- [ ] Asymmetric grid implemented (first episode featured)
- [ ] Content area filter is sticky
- [ ] Responsive breakpoints work correctly
- [ ] Page layout matches design mockup

**Components**:
- [ ] Waveform component renders correctly
- [ ] EnhancedEpisodeCard has all features (hover, featured variant)
- [ ] ContentAreaFilter matches design
- [ ] InlineAudioPlayer integrates properly

**Animations**:
- [ ] Page load animation with staggered cards
- [ ] Hover effects smooth and performant
- [ ] Waveform animates on hover
- [ ] Transitions are 250-350ms cubic-bezier

### 2. Code Quality (30% weight)

**TypeScript**:
- [ ] All components have proper TypeScript types
- [ ] No `any` types without justification
- [ ] Props interfaces are well-defined
- [ ] API response types match backend

**React Best Practices**:
- [ ] Hooks used correctly (useEffect, useState, useQuery)
- [ ] No unnecessary re-renders (React.memo, useMemo)
- [ ] Component composition is logical
- [ ] State management is appropriate (TanStack Query for server, React state for UI)

**Code Style**:
- [ ] Components are focused and single-purpose
- [ ] File structure is organized and logical
- [ ] Naming conventions are consistent
- [ ] No code duplication

**Error Handling**:
- [ ] Loading states implemented
- [ ] Error boundaries in place
- [ ] Empty states handled gracefully
- [ ] Network errors displayed to user

### 3. Accessibility (20% weight)

**WCAG 2.1 AA Compliance**:
- [ ] Color contrast >= 4.5:1 for text
- [ ] All interactive elements keyboard accessible
- [ ] Focus indicators visible and clear
- [ ] ARIA labels on all interactive elements
- [ ] Screen reader friendly

**Semantic HTML**:
- [ ] Proper heading hierarchy (h1 → h2 → h3)
- [ ] Landmarks used correctly (header, main, aside)
- [ ] Lists use <ul>/<ol> elements
- [ ] Buttons vs links used appropriately

**Keyboard Navigation**:
- [ ] Tab order is logical
- [ ] Enter/Space trigger actions
- [ ] Escape closes modals/players
- [ ] Focus trap in modals

### 4. Performance (20% weight)

**Rendering Performance**:
- [ ] First Contentful Paint < 1.5s
- [ ] Largest Contentful Paint < 2.5s
- [ ] No layout shifts (CLS < 0.1)
- [ ] Smooth 60fps animations

**Optimization**:
- [ ] Images optimized with Next.js Image
- [ ] Code splitting implemented
- [ ] Lazy loading for below-fold content
- [ ] TanStack Query caching configured

**Bundle Size**:
- [ ] No large unused dependencies
- [ ] Tree-shaking working correctly
- [ ] Dynamic imports for heavy components

## Review Process

1. **Read Design Document**: Review DD-F026-Frontend.md thoroughly
2. **Visual Review**: Compare implementation against design mockups
3. **Code Review**: Systematically check each component
4. **Accessibility Test**: Run axe-core and manual keyboard navigation
5. **Performance Test**: Run Lighthouse audit

## Output Format

Provide a structured code review report:

### Executive Summary
- Overall assessment: APPROVED / APPROVED WITH CHANGES / REJECTED
- Design fidelity: EXCELLENT / GOOD / NEEDS IMPROVEMENT
- Code quality: EXCELLENT / GOOD / NEEDS IMPROVEMENT
- Accessibility: PASS / FAIL
- Performance score: X/100 (Lighthouse)

### Critical Issues (Must Fix)
1. **[CRITICAL] Title**: Description, location, fix

### Major Issues (Should Fix)
1. **[MAJOR] Title**: Description, location, fix

### Minor Issues (Nice to Have)
1. **[MINOR] Title**: Description, suggestion

### Design Review
- Color system: MATCHES / DEVIATES
- Typography: MATCHES / DEVIATES
- Layout: MATCHES / DEVIATES
- Animations: EXCELLENT / GOOD / NEEDS WORK

### Accessibility Audit
- Color contrast: PASS / FAIL
- Keyboard navigation: PASS / FAIL
- Screen reader: PASS / FAIL
- ARIA labels: COMPLETE / INCOMPLETE

### Performance Metrics
- First Contentful Paint: Xms
- Largest Contentful Paint: Xms
- Cumulative Layout Shift: X
- Time to Interactive: Xms

### Test Coverage
- E2E tests: X tests, Y passed, Z failed
- Critical flows covered: YES / NO

### Recommendations
1. Immediate fixes required
2. Future enhancements
3. Performance optimizations

## Expected Outcome

Either:
1. **APPROVED**: Code meets all standards, ready to merge
2. **APPROVED WITH CHANGES**: Minor issues to address
3. **REJECTED**: Critical issues, requires rework
```

---

## 5. Integration Testing Prompt

**Agent Type**: Integration Fixer Agent
**Estimated Duration**: 20-30 minutes (if needed)
**Deliverable**: End-to-end integration validation

### Prompt:

```markdown
# Task: F026 Integration Validation and Auto-Fix

You are tasked with validating the complete F026 Public Library feature end-to-end and fixing any integration issues.

## Context

**Feature**: F026 Public Library Browsing Page
**Components**: Backend API + Frontend Page
**Workflow**: Workflow B (Fast Track) - Integration Validation Phase

## Integration Tests

### 1. Backend-Frontend Integration

**Test**: Backend API → Frontend Consumption

Steps:
1. Start backend server: `cd backend && uvicorn main:app`
2. Start frontend server: `cd frontend && npm run dev`
3. Navigate to `http://localhost:3000/library`
4. Verify episodes load from backend
5. Verify pagination works
6. Verify content area filtering works
7. Verify audio player works

**Expected**:
- Episodes display correctly
- Pagination metadata accurate
- Filters update results
- Audio plays without errors

### 2. Authentication Integration

**Test**: JWT token handling

Steps:
1. Login as test user
2. Navigate to /library
3. Verify JWT token sent in request headers
4. Logout
5. Verify redirect to login (if auth required)

**Expected**:
- Authenticated requests succeed
- Unauthenticated requests fail with 401

### 3. Error Handling Integration

**Test**: Backend errors displayed in frontend

Steps:
1. Simulate backend error (invalid content area)
2. Verify frontend displays error message
3. Simulate network error (disconnect backend)
4. Verify frontend shows connection error
5. Reconnect and verify recovery

**Expected**:
- Error messages are user-friendly
- User can retry failed requests
- Loading states work correctly

### 4. Performance Integration

**Test**: End-to-end performance

Steps:
1. Create 100+ test episodes in database
2. Load /library page
3. Measure:
   - Time to First Contentful Paint
   - Time to Interactive
   - API response time
   - Smooth scrolling (60fps)

**Expected**:
- FCP < 1.5s
- TTI < 2.5s
- API response < 200ms
- No frame drops on scroll

## Auto-Fix Strategy

If integration issues found:

### Backend Issues
1. **API Response Format Mismatch**:
   - Compare actual response to schema
   - Fix backend response or frontend types
   - Re-test

2. **Query Performance Issues**:
   - Run EXPLAIN ANALYZE on slow queries
   - Add indexes if needed
   - Optimize joins

3. **Authentication Errors**:
   - Verify JWT token generation
   - Check token expiration
   - Validate middleware

### Frontend Issues
1. **Data Fetching Errors**:
   - Check TanStack Query configuration
   - Verify API client baseURL
   - Check error handling

2. **Rendering Errors**:
   - Verify null checks for optional fields
   - Check loading states
   - Validate prop types

3. **Performance Issues**:
   - Add React.memo to expensive components
   - Lazy load heavy components
   - Optimize images

## Verification Checklist

- [ ] Backend API returns correct data format
- [ ] Frontend displays episodes correctly
- [ ] Pagination works end-to-end
- [ ] Content area filtering works
- [ ] Audio player plays episodes
- [ ] Authentication required and enforced
- [ ] Error states display properly
- [ ] Loading states work
- [ ] Performance meets targets
- [ ] Mobile responsive works
- [ ] Accessibility standards met

## Output Format

Provide integration test report:

### Integration Test Results
1. **Backend-Frontend**: PASS / FAIL
2. **Authentication**: PASS / FAIL
3. **Error Handling**: PASS / FAIL
4. **Performance**: PASS / FAIL

### Issues Found
1. **[ISSUE] Title**: Description, impact, fix applied

### Auto-Fixes Applied
1. **[FIX] Title**: What was fixed, how, verification

### Manual Intervention Required
1. **[MANUAL] Title**: Issue description, why auto-fix not possible

### Final Status
- Overall: PASS / FAIL
- Ready for deployment: YES / NO
- Follow-up needed: List actions
```

---

## 6. Summary

This document provides comprehensive prompts for AI agents to implement and review the F026 Public Library Browsing Page feature.

**Workflow Phases**:
1. Backend Implementation (30-40 min) - TDD approach
2. Backend Code Review (15-20 min) - Security, performance, quality
3. Frontend Implementation (40-60 min) - Design-driven TDD
4. Frontend Code Review (15-20 min) - Design fidelity, accessibility
5. Integration Testing (20-30 min) - End-to-end validation

**Total Estimated Time**: 120-170 minutes (2-3 hours)

**Success Criteria**:
- ✅ All tests pass (unit, integration, E2E)
- ✅ Code coverage >= 80%
- ✅ Design matches DD-F026-Frontend.md
- ✅ Accessibility: WCAG 2.1 AA compliant
- ✅ Performance: Lighthouse score >= 90
- ✅ Security: No SQL injection, proper auth
- ✅ Integration: Backend ↔ Frontend works seamlessly

---

**Document Version**: 1.0
**Approved By**: [Pending]
**Date**: 2025-11-20
**Lines**: ~750
