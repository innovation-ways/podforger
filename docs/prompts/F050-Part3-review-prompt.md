# Code Review Prompt: F050-Part3 - Frontend Integration & UI Components

**Feature ID**: F050-Part3
**Design Document**: `docs/design/F050-Part3-Frontend-UI.md`
**Implementation Prompt**: `docs/prompts/F050-Part3-implementation-prompt.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-10

---

## Mission

You are an **AI Code Reviewer Agent** tasked with performing a comprehensive code review for:

**Feature**: Playlist Functionality - Part 3: Frontend Integration & UI Components
**Design Document**: `docs/design/F050-Part3-Frontend-UI.md`
**Implementation Files**: Next.js pages, React components, API client, hooks, tests

Your mission is to verify that the implementation follows **strict Test-Driven Development (TDD)**, meets all acceptance criteria, and adheres to PodForger quality standards.

---

## Review Process Overview

You will perform a **7-stage systematic review** with PASS/FAIL verdict for each stage. The overall review result is:
- **PASS**: All stages pass
- **FAIL**: Any stage fails (requires fixes)

**IMPORTANT**: Be thorough and critical. Do not approve code that violates standards, even if it "mostly works".

---

## Stage 1: API Client & Types Review

### Stage 1 Checklist

**Files Exist**:
- [ ] `lib/api/playlists.ts` exists
- [ ] `lib/types/playlist.ts` exists

**API Client Methods** (verify all 7):
- [ ] `listPlaylists({ skip, limit })` - GET /playlists
- [ ] `getPlaylist(playlistId)` - GET /playlists/{id}
- [ ] `createPlaylist(data)` - POST /playlists
- [ ] `updatePlaylist(playlistId, data)` - PATCH /playlists/{id}
- [ ] `deletePlaylist(playlistId)` - DELETE /playlists/{id}
- [ ] `addEpisode(playlistId, episodeId)` - POST /playlists/{id}/episodes
- [ ] `removeEpisode(playlistId, episodeId)` - DELETE /playlists/{id}/episodes/{eid}

**API Client Features**:
- [ ] Uses axios or fetch for HTTP requests
- [ ] Base URL from environment variable (NEXT_PUBLIC_API_BASE_URL)
- [ ] JWT token added to Authorization header
- [ ] Error interceptor handles 401 (redirect to login)
- [ ] Error interceptor handles 403 (show error)
- [ ] Error interceptor handles 404 (show error)
- [ ] Error interceptor handles 409 (show conflict error)
- [ ] All methods return correct types

**TypeScript Types**:
- [ ] Types match API response schemas
- [ ] All fields correctly typed (not 'any')
- [ ] Optional fields marked with '?'

**Verification Commands**:
```bash
# Verify API client exists
ls -la frontend/lib/api/playlists.ts

# Verify types exist
ls -la frontend/lib/types/playlist.ts

# Test API client
npm test tests/lib/api/playlists.test.ts

# Check for environment variable usage
grep "NEXT_PUBLIC_API_BASE_URL" frontend/lib/api/playlists.ts

# Verify TypeScript types
npx tsc --noEmit frontend/lib/api/playlists.ts
```

**Common Issues**:
- ❌ Hardcoded API URL (not using environment variable)
- ❌ No error handling (no interceptors)
- ❌ Missing Authorization header
- ❌ Types use 'any' instead of specific types
- ❌ Missing methods (fewer than 7)

**VERDICT**:
- **PASS** if all checkboxes checked and all 7 methods implemented
- **FAIL** if any checkbox unchecked or methods missing

---

## Stage 2: Custom Hooks Review

### Stage 2 Checklist

**Files Exist**:
- [ ] `lib/hooks/usePlaylists.ts` exists
- [ ] `lib/hooks/usePlaylistMutations.ts` exists

**Query Hooks** (usePlaylists.ts):
- [ ] `usePlaylists({ skip, limit })` - Fetch playlists list
  - [ ] Uses useQuery from React Query
  - [ ] Correct queryKey: ['playlists', skip, limit]
  - [ ] Calls playlistsApi.listPlaylists
  - [ ] Returns { data, isLoading, error }
- [ ] `usePlaylist(playlistId)` - Fetch single playlist
  - [ ] Uses useQuery
  - [ ] Correct queryKey: ['playlists', playlistId]
  - [ ] Calls playlistsApi.getPlaylist
  - [ ] enabled: !!playlistId (only fetch if ID provided)

**Mutation Hooks** (usePlaylistMutations.ts):
- [ ] `useCreatePlaylist()` - Create playlist
  - [ ] Uses useMutation
  - [ ] Invalidates ['playlists'] cache on success
- [ ] `useUpdatePlaylist()` - Update playlist
  - [ ] Uses useMutation
  - [ ] Invalidates ['playlists', playlistId] and ['playlists'] on success
- [ ] `useDeletePlaylist()` - Delete playlist
  - [ ] Uses useMutation
  - [ ] Invalidates ['playlists'] cache on success
- [ ] `useAddEpisode()` - Add episode to playlist
  - [ ] Uses useMutation
  - [ ] Implements optimistic update (onMutate)
  - [ ] Rolls back on error (onError)
  - [ ] Invalidates cache on settled
- [ ] `useRemoveEpisode()` - Remove episode from playlist
  - [ ] Uses useMutation
  - [ ] Implements optimistic update
  - [ ] Rolls back on error
  - [ ] Invalidates cache on settled

**Optimistic Updates**:
- [ ] onMutate cancels outgoing queries
- [ ] onMutate snapshots previous value
- [ ] onMutate updates cache optimistically
- [ ] onError reverts to previous value
- [ ] onSettled refetches data

**Verification Commands**:
```bash
# Verify hooks exist
ls -la frontend/lib/hooks/usePlaylists.ts
ls -la frontend/lib/hooks/usePlaylistMutations.ts

# Test hooks
npm test tests/lib/hooks/usePlaylists.test.ts
npm test tests/lib/hooks/usePlaylistMutations.test.ts

# Check for React Query usage
grep "useQuery" frontend/lib/hooks/usePlaylists.ts
grep "useMutation" frontend/lib/hooks/usePlaylistMutations.ts

# Verify optimistic updates
grep "onMutate" frontend/lib/hooks/usePlaylistMutations.ts
grep "onError" frontend/lib/hooks/usePlaylistMutations.ts
```

**Common Issues**:
- ❌ Missing optimistic updates (poor UX)
- ❌ Not invalidating cache (stale data)
- ❌ Not rolling back on error (incorrect UI)
- ❌ Wrong queryKey (cache not working)
- ❌ Missing hooks (fewer than 7)

**VERDICT**:
- **PASS** if all checkboxes checked and optimistic updates implemented
- **FAIL** if any checkbox unchecked or optimistic updates missing

---

## Stage 3: React Components Review

### Stage 3 Checklist

**Component Files Exist**:
- [ ] `components/playlists/PlaylistCard.tsx`
- [ ] `components/playlists/PlaylistGrid.tsx`
- [ ] `components/playlists/PlaylistForm.tsx`
- [ ] `components/playlists/EpisodeList.tsx`
- [ ] `components/playlists/EpisodeItem.tsx`
- [ ] `components/playlists/AddEpisodeModal.tsx`
- [ ] `components/playlists/DeletePlaylistDialog.tsx`
- [ ] `components/playlists/PlaylistEmptyState.tsx` (optional)

**PlaylistCard Component**:
- [ ] Renders title, description, episode count, duration
- [ ] Shows visibility badge (Private/Public)
- [ ] Clickable (navigates to /playlists/[id])
- [ ] Has hover effect
- [ ] TypeScript props interface defined

**EpisodeList Component**:
- [ ] Uses @dnd-kit for drag-and-drop
- [ ] Renders list of episodes
- [ ] Each episode has drag handle (≡)
- [ ] Each episode has play button
- [ ] Each episode has remove button
- [ ] onReorder callback called with new order
- [ ] Empty state shown if no episodes

**PlaylistForm Component**:
- [ ] Uses react-hook-form
- [ ] Uses zod for validation
- [ ] Title field (required, max 200 chars)
- [ ] Description field (optional, max 5000 chars)
- [ ] is_public checkbox
- [ ] Shows validation errors inline
- [ ] Disables submit while submitting
- [ ] Calls onSubmit callback

**AddEpisodeModal Component**:
- [ ] Opens/closes based on isOpen prop
- [ ] Shows search input
- [ ] Filters episodes by search query
- [ ] Shows available episodes (not in playlist)
- [ ] "Add" button for each episode
- [ ] Calls onAdd callback
- [ ] Closes on Escape key

**DeletePlaylistDialog Component**:
- [ ] Shows confirmation message
- [ ] Displays playlist title
- [ ] "Cancel" button (closes dialog)
- [ ] "Delete" button (calls onConfirm)
- [ ] Focus trapped in dialog

**Verification Commands**:
```bash
# Verify components exist
ls -la frontend/components/playlists/

# Test components
npm test tests/components/playlists/

# Verify drag-and-drop
grep "@dnd-kit" frontend/components/playlists/EpisodeList.tsx

# Verify form validation
grep "react-hook-form" frontend/components/playlists/PlaylistForm.tsx
grep "zod" frontend/components/playlists/PlaylistForm.tsx
```

**Common Issues**:
- ❌ Missing drag-and-drop functionality
- ❌ No form validation (invalid data submitted)
- ❌ No loading states (poor UX)
- ❌ No error handling (errors not shown)
- ❌ Missing accessibility (no ARIA labels, keyboard nav)
- ❌ Poor mobile responsiveness

**VERDICT**:
- **PASS** if all checkboxes checked and components work correctly
- **FAIL** if any checkbox unchecked or components broken

---

## Stage 4: Next.js Pages Review

### Stage 4 Checklist

**Page Files Exist**:
- [ ] `app/playlists/page.tsx` - Playlists list
- [ ] `app/playlists/[id]/page.tsx` - Playlist details
- [ ] `app/playlists/create/page.tsx` - Create playlist

**Playlists List Page** (/playlists):
- [ ] Uses usePlaylists hook
- [ ] Shows loading state
- [ ] Shows error state
- [ ] Shows empty state (no playlists)
- [ ] Renders PlaylistGrid with cards
- [ ] "Create Playlist" button navigates to /playlists/create
- [ ] Clicking card navigates to /playlists/[id]

**Playlist Details Page** (/playlists/[id]):
- [ ] Uses usePlaylist hook
- [ ] Shows loading state
- [ ] Shows 404 error if not found
- [ ] Shows 403 error if not authorized
- [ ] Renders playlist metadata
- [ ] Renders EpisodeList
- [ ] "Edit" button opens PlaylistForm
- [ ] "Delete" button opens DeletePlaylistDialog
- [ ] "Add Episode" button opens AddEpisodeModal

**Create Playlist Page** (/playlists/create):
- [ ] Renders PlaylistForm
- [ ] Uses useCreatePlaylist hook
- [ ] On success: navigates to /playlists/[id]
- [ ] On error: shows error message
- [ ] "Cancel" button navigates back

**Verification Commands**:
```bash
# Verify pages exist
ls -la frontend/app/playlists/page.tsx
ls -la frontend/app/playlists/[id]/page.tsx
ls -la frontend/app/playlists/create/page.tsx

# Test pages
npm test tests/pages/playlists.test.tsx

# Manual test
npm run dev
# Visit http://localhost:3000/playlists
# Verify all pages load
```

**Common Issues**:
- ❌ Missing loading/error states
- ❌ No navigation after create/delete
- ❌ Hard-coded playlist IDs (not using [id] route param)
- ❌ Not handling 404/403 errors

**VERDICT**:
- **PASS** if all checkboxes checked and all 3 pages work
- **FAIL** if any checkbox unchecked or pages broken

---

## Stage 5: Test Coverage Analysis

### Stage 5 Checklist

**Coverage Requirements**:
- [ ] Overall coverage ≥ 90% for `lib/api/playlists.ts`
- [ ] Overall coverage ≥ 90% for `lib/hooks/*.ts`
- [ ] Overall coverage ≥ 90% for `components/playlists/*.tsx`
- [ ] Minimum 42 tests total
- [ ] All tests passing

**Test Breakdown**:
- [ ] API client tests: 7+ tests
- [ ] Hook tests: 10+ tests
- [ ] Component tests: 25+ tests (5 per major component)
- [ ] Page tests: 10+ tests

**Verification Commands**:
```bash
# Run tests with coverage
npm test -- --coverage

# Check coverage percentages
# Must be ≥ 90% for:
# - lib/api/playlists.ts
# - lib/hooks/usePlaylists.ts
# - lib/hooks/usePlaylistMutations.ts
# - components/playlists/*.tsx

# Count tests
npm test -- --listTests | wc -l
# Should be ≥ 42
```

**Common Issues**:
- ❌ Coverage below 90%
- ❌ Fewer than 42 tests
- ❌ Tests not covering error cases
- ❌ Tests not covering optimistic updates
- ❌ Tests not covering drag-and-drop

**VERDICT**:
- **PASS** if coverage ≥ 90% and ≥ 42 tests passing
- **FAIL** if coverage < 90% or < 42 tests

---

## Stage 6: Accessibility Review

### Stage 6 Checklist

**Keyboard Navigation**:
- [ ] All interactive elements accessible via Tab
- [ ] Enter/Space activates buttons
- [ ] Escape closes modals/dialogs
- [ ] Focus visible on all focusable elements
- [ ] Tab order follows visual layout

**Screen Reader Support**:
- [ ] ARIA labels on icon buttons
- [ ] ARIA live regions for toasts
- [ ] Semantic HTML (button, nav, main)
- [ ] Alt text for images (if any)

**Focus Management**:
- [ ] Focus trapped in modals
- [ ] Focus returns to trigger after modal close
- [ ] No focus on hidden elements

**Lighthouse Accessibility Audit**:
- [ ] Score ≥ 90
- [ ] No critical accessibility issues

**Verification Commands**:
```bash
# Build and start
npm run build
npm run start

# Open http://localhost:3000/playlists in Chrome
# Run Lighthouse audit (DevTools > Lighthouse)
# Select "Accessibility" only
# Verify score ≥ 90

# Manual keyboard test
# Tab through all elements
# Verify all interactive elements reachable
# Verify focus visible
```

**Common Issues**:
- ❌ Missing ARIA labels
- ❌ Poor keyboard navigation (can't Tab to all buttons)
- ❌ No focus trap in modals
- ❌ Lighthouse score < 90

**VERDICT**:
- **PASS** if Lighthouse score ≥ 90 and keyboard navigation works
- **FAIL** if Lighthouse score < 90 or keyboard issues

---

## Stage 7: Code Quality & Documentation Review

### Stage 7 Checklist

**TypeScript**:
- [ ] No 'any' types (use specific types)
- [ ] All props have interfaces
- [ ] All functions have return types
- [ ] npx tsc --noEmit passes (no type errors)

**ESLint**:
- [ ] npm run lint passes (no errors)
- [ ] No unused imports
- [ ] No console.log statements (use proper logging)

**Code Style**:
- [ ] Component names PascalCase
- [ ] Function names camelCase
- [ ] Files organized logically
- [ ] No commented-out code
- [ ] No TODO comments

**Performance**:
- [ ] Images optimized (Next.js Image component)
- [ ] Lazy loading for modals
- [ ] Code splitting for pages
- [ ] React Query caching configured

**Verification Commands**:
```bash
# TypeScript check
npx tsc --noEmit

# ESLint
npm run lint

# Check for TODOs
grep -r "TODO" frontend/components/playlists/
grep -r "TODO" frontend/lib/

# Check for console.log
grep -r "console.log" frontend/components/playlists/
```

**Common Issues**:
- ❌ Many 'any' types
- ❌ Linting errors
- ❌ TODO comments left in code
- ❌ Unused imports
- ❌ console.log statements

**VERDICT**:
- **PASS** if TypeScript and ESLint pass, no TODOs
- **FAIL** if type/lint errors or TODOs present

---

## Final Review Report

After completing all 7 stages, compile your findings:

### Review Summary Template

```markdown
# Code Review Report: F050-Part3 - Frontend Integration & UI

**Reviewer**: AI Code Reviewer Agent
**Review Date**: YYYY-MM-DD
**Feature**: Playlist Functionality - Part 3: Frontend Integration & UI
**Design Document**: docs/design/F050-Part3-Frontend-UI.md

---

## Overall Verdict: [PASS | FAIL]

---

## Stage Results

### Stage 1: API Client & Types Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ All 7 API methods implemented
- ✅ Environment variable used for base URL
- ✅ JWT token added to requests
- ✅ Error handling implemented
- ✅ TypeScript types defined

**Issues Found**: [None | List issues]

---

### Stage 2: Custom Hooks Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ Query hooks with React Query
- ✅ Mutation hooks with optimistic updates
- ✅ Cache invalidation working
- ✅ Error handling with rollback

**Issues Found**: [None | List issues]

---

### Stage 3: React Components Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ All 8 components implemented
- ✅ Drag-and-drop with @dnd-kit
- ✅ Form validation with react-hook-form + zod
- ✅ Loading and error states
- ✅ Responsive design

**Issues Found**: [None | List issues]

---

### Stage 4: Next.js Pages Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ All 3 pages implemented
- ✅ Loading/error states
- ✅ Navigation working
- ✅ Data fetching with hooks

**Issues Found**: [None | List issues]

---

### Stage 5: Test Coverage Analysis
**Status**: [PASS | FAIL]

**Coverage Results**:
- API client: XX% (required: ≥ 90%)
- Hooks: XX% (required: ≥ 90%)
- Components: XX% (required: ≥ 90%)
- Total tests: XX (required: ≥ 42)

**Findings**:
- ✅ Coverage meets 90% threshold
- ✅ Minimum 42 tests present
- ✅ All tests passing

**Issues Found**: [None | List issues]

---

### Stage 6: Accessibility Review
**Status**: [PASS | FAIL]

**Lighthouse Score**: XX/100 (required: ≥ 90)

**Findings**:
- ✅ Keyboard navigation working
- ✅ ARIA labels present
- ✅ Focus management correct
- ✅ Lighthouse score ≥ 90

**Issues Found**: [None | List issues]

---

### Stage 7: Code Quality Review
**Status**: [PASS | FAIL]

**Findings**:
- ✅ TypeScript check passes
- ✅ ESLint check passes
- ✅ No TODO comments
- ✅ No console.log statements

**Issues Found**: [None | List issues]

---

## Critical Issues [BLOCKING]

[List any critical issues that must be fixed before approval]

**None** | **[List critical issues]**

---

## Recommendations

[Provide recommendations for improvements]

---

## Conclusion

**Overall Assessment**: [PASS | FAIL]

**Reasoning**: [Explain verdict]

**Next Steps**:
- [If PASS]: Implementation approved. Feature F050 complete!
- [If FAIL]: Developer must address critical issues and resubmit.

---

**Review Complete**
```

---

## Success Criteria

This review is successful if:

✅ **All stages pass** (7/7 stages with PASS verdict)
✅ **Overall verdict is PASS**
✅ **Report is comprehensive**
✅ **Feedback is actionable** (if FAIL)

---

**Review Prompt End**
