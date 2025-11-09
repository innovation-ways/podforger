# Implementation Prompt: F034-Part3 - Frontend Search UI & E2E Tests

**Feature ID**: F034-Part3
**Design Document**: `docs/design/F034-Part3-Frontend-UI-E2E.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

Implement user-facing search UI with autocomplete, filters, and comprehensive E2E tests.

**Prerequisites**:
- F034-Part1 complete (SearchService)
- F034-Part2 complete (API endpoints)

---

## Critical Requirements

### 1. Components (7 components)

**REQUIRED**:
- [ ] `SearchBar` - Input with real-time autocomplete (debounced 300ms)
- [ ] `SearchFilters` - Type, podcast, sort filters
- [ ] `SearchResults` - Paginated results list
- [ ] `SearchResultItem` - Individual result card (type-specific display)
- [ ] `SearchEmptyState` - No results found
- [ ] `SearchLoadingState` - Loading skeleton
- [ ] Search page route: `/search`

---

### 2. Features

**REQUIRED**:
- [ ] Real-time autocomplete (fetch suggestions on keypress)
- [ ] Result highlighting (render `<mark>` tags safely with DOMPurify)
- [ ] URL parameters (q, type, podcast_id, sort, page)
- [ ] Browser history (shareable URLs)
- [ ] Keyboard navigation (↑↓ arrows in autocomplete, Tab navigation)
- [ ] Mobile responsive (collapsible filters on mobile)
- [ ] Accessibility (WCAG 2.1 AA - ARIA labels, screen reader support)

---

### 3. Tests

**REQUIRED (30+ tests total)**:
- [ ] 20+ Frontend unit tests (React Testing Library)
  - SearchBar: autocomplete, keyboard nav, clear button
  - SearchFilters: filter changes, mobile drawer
  - SearchResults: loading, empty, pagination
  - SearchResultItem: type-specific display, highlighting
- [ ] 10+ E2E tests (Playwright)
  - Complete search flow (type → results → click)
  - Autocomplete suggestions
  - Filter changes (type, sort)
  - Pagination
  - Highlighting verification
  - Mobile responsive
  - Keyboard navigation
  - Empty state
  - Rate limiting error
  - Shareable URLs

---

### 4. API Integration

**REQUIRED**:
- [ ] API client: `lib/api/search.ts`
  - `searchContent(params)` → calls GET /api/v1/search
  - `getSearchSuggestions(query)` → calls GET /api/v1/search/suggestions
  - `getSearchHistory()` → calls GET /api/v1/search/history
- [ ] Error handling:
  - 429 (rate limit) → Show "Please wait" message
  - 400 (validation) → Show "Invalid query" message
  - 500 (server error) → Show "Search failed" message

---

### 5. Security

**REQUIRED**:
- [ ] Sanitize highlighted HTML with DOMPurify (only allow `<mark>` tags)
- [ ] Limit query length in frontend (500 chars)
- [ ] Handle rate limiting gracefully (429 response)

---

### 6. Performance

**REQUIRED**:
- [ ] Debounce autocomplete (300ms)
- [ ] Lazy load cover images (Intersection Observer)
- [ ] Dynamic import DOMPurify (reduce bundle size)
- [ ] Lighthouse score > 90

---

## Implementation Workflow

```bash
# Step 1: Create branch
git checkout -b feature/F034-part3-frontend-ui-e2e

# Step 2: Write tests (RED)
# Unit tests first
mkdir -p frontend/__tests__/search
touch frontend/__tests__/search/SearchBar.test.tsx
touch frontend/__tests__/search/SearchFilters.test.tsx
touch frontend/__tests__/search/SearchResults.test.tsx
touch frontend/__tests__/search/SearchResultItem.test.tsx

# E2E tests
mkdir -p frontend/e2e
touch frontend/e2e/search.spec.ts

# Step 3: Implement components (GREEN)
mkdir -p frontend/components/search
touch frontend/components/search/SearchBar.tsx
touch frontend/components/search/SearchFilters.tsx
touch frontend/components/search/SearchResults.tsx
touch frontend/components/search/SearchResultItem.tsx
touch frontend/components/search/SearchEmptyState.tsx
touch frontend/components/search/SearchLoadingState.tsx

# Step 4: Create search page
mkdir -p frontend/app/search
touch frontend/app/search/page.tsx

# Step 5: Create API client
mkdir -p frontend/lib/api
touch frontend/lib/api/search.ts

# Step 6: Create types
mkdir -p frontend/types
touch frontend/types/search.ts

# Step 7: Create custom hook
mkdir -p frontend/hooks
touch frontend/hooks/useSearch.ts

# Step 8: Run tests
npm test -- search
npm run test:e2e -- search.spec.ts

# Step 9: Check coverage
npm test -- --coverage

# Step 10: Run linting
npm run lint

# Step 11: Run Lighthouse
npm run lighthouse

# Step 12: Commit
git add .
git commit -m "Implement F034-Part3: Frontend Search UI & E2E Tests

- Add 7 search components (SearchBar, SearchFilters, SearchResults, etc.)
- Implement /search page route with URL parameters
- Add real-time autocomplete with debouncing
- Add result highlighting with DOMPurify sanitization
- Add keyboard navigation and accessibility (WCAG 2.1 AA)
- Add mobile responsive design
- Add 20+ unit tests with React Testing Library
- Add 10+ E2E tests with Playwright
- Test coverage: 85%+
- Lighthouse score: 94

Tests: 30+ tests, 100% pass
Coverage: 85%
Lighthouse: 94
Accessibility: WCAG 2.1 AA
"
```

---

## Files to Create

**Components**:
- `frontend/components/search/SearchBar.tsx`
- `frontend/components/search/SearchFilters.tsx`
- `frontend/components/search/SearchResults.tsx`
- `frontend/components/search/SearchResultItem.tsx`
- `frontend/components/search/SearchEmptyState.tsx`
- `frontend/components/search/SearchLoadingState.tsx`

**Pages**:
- `frontend/app/search/page.tsx`

**API/Hooks/Types**:
- `frontend/lib/api/search.ts`
- `frontend/hooks/useSearch.ts`
- `frontend/types/search.ts`

**Tests**:
- `frontend/__tests__/search/SearchBar.test.tsx`
- `frontend/__tests__/search/SearchFilters.test.tsx`
- `frontend/__tests__/search/SearchResults.test.tsx`
- `frontend/__tests__/search/SearchResultItem.test.tsx`
- `frontend/e2e/search.spec.ts`

**Reports**:
- `docs/reports/F034-Part3-implementation-report.md`

---

## Success Criteria

✅ All 30+ tests pass
✅ Test coverage ≥ 80%
✅ No linting errors
✅ No TypeScript errors
✅ Lighthouse score > 90
✅ WCAG 2.1 AA compliant
✅ Mobile responsive (works on 375px)
✅ Keyboard accessible
✅ Autocomplete works
✅ Highlighting works
✅ Filters work
✅ Pagination works
✅ API integration complete

---

**Prompt End**
