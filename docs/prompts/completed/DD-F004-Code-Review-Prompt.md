# DD-F004 Code Review Prompt: Podcast Management & CRUD

**Module**: Frontend Module 4 - Podcast Management & CRUD
**Review Type**: Comprehensive Full-Stack Review (Frontend + Backend + Database)
**Standards**: WCAG 2.1 AA, TypeScript 5.3+, Next.js 15, Python 3.11+, FastAPI, TDD Compliance

---

## Overview

You are conducting a comprehensive code review of **Module 4: Podcast Management & CRUD** for PodForger. This review verifies:
- Database schema correctness and integrity
- Backend API implementation and security
- Frontend component quality and accessibility
- TDD compliance (tests first, 80%+ coverage)
- Full-stack integration and data flow

**CRITICAL**: At the end of this review, you MUST generate a comprehensive report in:

`docs/reports/DD-F004-CODE-REVIEW-REPORT.md`

---

## Required Reading

1. **`CLAUDE.md`** - PodForger quality standards, TDD requirements
2. **`docs/design/DD-F004-Podcast-Management.md`** - Complete specification
3. **`docs/prompts/DD-F004-Implementation-Prompt.md`** - Implementation guide
4. **`docs/db_datamodel.md`** - Database schema reference
5. **`docs/api-design.md`** - API standards

---

## Review Checklist

### 1. Database Schema Review

#### 1.1 Migrations

**Files to Check**:
- `backend/database/migrations/019_add_content_areas.py`

**Verification**:
- [ ] Migration file exists
- [ ] `content_areas` table created with all columns
- [ ] `podcast_content_areas` junction table created
- [ ] `content_area_rss_sources` junction table created
- [ ] Foreign keys defined with CASCADE delete
- [ ] Indexes created for join performance
- [ ] `podcasts` table updated with new columns (cover_image_url, status, archived_at)
- [ ] Check constraint added for status field
- [ ] Seed data for 6 content areas inserted
- [ ] Migration is reversible (downgrade works)

**Test Migration**:
```bash
# Apply migration
alembic upgrade head

# Verify tables
psql -d podforger_dev -c "\d content_areas"
psql -d podforger_dev -c "\d podcast_content_areas"
psql -d podforger_dev -c "SELECT COUNT(*) FROM content_areas WHERE is_active = true;"
# Expected: 6 rows

# Rollback test
alembic downgrade -1
alembic upgrade head
```

#### 1.2 SQLAlchemy Models

**Files to Check**:
- `backend/app/models/content_area.py`
- `backend/app/models/podcast.py` (updates)

**Verification**:
- [ ] `ContentArea` model matches table schema
- [ ] Relationships defined (`podcasts`, `rss_sources`)
- [ ] `Podcast` model updated with new fields
- [ ] `content_areas` relationship added to Podcast
- [ ] Type hints correct
- [ ] No missing columns

---

### 2. Backend API Review

#### 2.1 Content Areas API

**File**: `backend/app/api/v1/content_areas.py`

**Checklist**:
- [ ] `GET /api/v1/content-areas` endpoint implemented
- [ ] Returns only active content areas
- [ ] Ordered by display_order
- [ ] `GET /api/v1/content-areas/{id}` endpoint implemented
- [ ] Returns 404 for non-existent ID
- [ ] No authentication required (public data)
- [ ] Response schema correct (ContentAreaResponse)

**Test Endpoints**:
```bash
curl http://localhost:8000/api/v1/content-areas
# Expected: Array of 6 active content areas

curl http://localhost:8000/api/v1/content-areas/1
# Expected: Single content area object

curl http://localhost:8000/api/v1/content-areas/999
# Expected: 404 Not Found
```

#### 2.2 Podcasts API

**File**: `backend/app/api/v1/podcasts.py`

**Checklist**:
- [ ] `POST /api/v1/podcasts/upload-cover` implemented
- [ ] Validates file type (jpg/png/webp)
- [ ] Validates file size (max 5MB)
- [ ] Returns permanent URL
- [ ] Requires authentication
- [ ] `POST /api/v1/podcasts` creates podcast with content areas
- [ ] Validates content area count (1-5)
- [ ] Validates unique title per user
- [ ] Creates `podcast_content_areas` associations
- [ ] `GET /api/v1/podcasts` lists user's podcasts
- [ ] Supports optional status filter
- [ ] Requires authentication
- [ ] `GET /api/v1/podcasts/{id}` returns full podcast details
- [ ] Includes episode statistics
- [ ] Loads content areas with selectinload
- [ ] Ownership check (user can only access own podcasts)
- [ ] `PUT /api/v1/podcasts/{id}` updates podcast
- [ ] Updates content area associations
- [ ] Ownership check
- [ ] `PATCH /api/v1/podcasts/{id}/status` toggles status
- [ ] Sets archived_at when archiving
- [ ] Clears archived_at when reactivating
- [ ] `DELETE /api/v1/podcasts/{id}` deletes podcast
- [ ] Cascades to related records
- [ ] Ownership check

**Security Review**:
- [ ] All podcast endpoints require authentication
- [ ] Users cannot access other users' podcasts
- [ ] SQL injection protected (using ORM)
- [ ] File upload path traversal prevented
- [ ] MIME type validation on uploads
- [ ] Rate limiting on upload endpoint (recommended)

#### 2.3 Backend Tests

**Files to Check**:
- `backend/tests/test_content_areas.py`
- `backend/tests/test_podcasts.py`

**Verification**:
- [ ] All backend tests exist
- [ ] Tests written before implementation (TDD evidence)
- [ ] Content area tests: get list, get by ID
- [ ] Podcast tests: create, list, get detail, update, delete
- [ ] Upload cover image test with real image file
- [ ] Content area validation tests (1-5 limit)
- [ ] Unique title validation test
- [ ] Status toggle test
- [ ] Ownership enforcement tests
- [ ] All tests passing

**Run Backend Tests**:
```bash
cd backend
pytest tests/test_content_areas.py -v
pytest tests/test_podcasts.py -v
# Expected: 100% pass rate

# Check coverage
pytest --cov=app tests/ --cov-report=term-missing
# Expected: ≥80% coverage
```

---

### 3. Frontend Components Review

#### 3.1 Podcast List Page

**Files**:
- `frontend/app/podcasts/page.tsx`
- `frontend/components/podcasts/PodcastCard.tsx`
- `frontend/components/podcasts/PodcastGrid.tsx`
- `frontend/components/podcasts/NoPodcastsEmptyState.tsx`

**Checklist**:
- [ ] Podcast list page displays header with "Create Podcast" button
- [ ] Filter tabs (All, Active, Archived) functional
- [ ] PodcastCard shows cover image, title, episode count, status badge
- [ ] PodcastGrid responsive (1 col mobile, 2 col tablet, 3 col desktop)
- [ ] Click card navigates to detail page
- [ ] Empty state displays when no podcasts
- [ ] Loading state with skeleton cards
- [ ] Dark mode colors correct
- [ ] All `data-testid` attributes present

**Manual Testing**:
1. Navigate to `/podcasts`
2. Verify all elements render
3. Click filter tabs - verify podcasts filter
4. Click podcast card - verify navigation
5. Resize window - verify responsive grid

#### 3.2 Create Wizard - Step 1

**Files**:
- `frontend/app/podcasts/new/page.tsx`
- `frontend/components/podcasts/CreatePodcastWizard.tsx`
- `frontend/components/podcasts/wizard/Step1BasicInfo.tsx`
- `frontend/components/podcasts/wizard/WizardProgress.tsx`
- `frontend/components/podcasts/CoverImageUpload.tsx`

**Checklist**:
- [ ] Wizard orchestrator manages state correctly
- [ ] Progress indicator shows "Step 1 of 5"
- [ ] Title field: required, 3-100 chars
- [ ] Description field: required, 10-500 chars, character count displayed
- [ ] Language select: required, options present
- [ ] Cover image upload: validates type and size
- [ ] Preview displays after image selection
- [ ] Remove button works on preview
- [ ] "Next" button disabled if validation fails
- [ ] Error messages displayed correctly
- [ ] "Back" button disabled on step 1
- [ ] "Cancel" button shows confirmation dialog
- [ ] "Save Draft" button functional
- [ ] Form state persists when navigating back

**Validation Tests**:
```typescript
// Try invalid inputs
title: "ab" // Too short
description: "short" // Too short
language: "" // Empty
coverImage: 10MB_file // Too large

// Verify error messages appear
// Verify "Next" button disabled
```

#### 3.3 Create Wizard - Step 2

**File**: `frontend/components/podcasts/wizard/Step2EpisodeConfig.tsx`

**Checklist**:
- [ ] Duration select: options 10-60 minutes
- [ ] Segment mix checkboxes: all 4 segments (intro, news, topics, outro)
- [ ] At least one segment must be selected (validation)
- [ ] Frequency radio buttons: daily, weekly, manual
- [ ] Publication schedule conditional rendering (daily/weekly only)
- [ ] Day of week select visible for weekly
- [ ] Time input functional
- [ ] Default time: 09:00
- [ ] Validation enforces schedule for daily/weekly
- [ ] Navigation works (Back/Next)

#### 3.4 Create Wizard - Step 3

**Files**:
- `frontend/components/podcasts/wizard/Step3Casters.tsx`
- Caster card sub-component

**Checklist**:
- [ ] Casters fetched from API
- [ ] Loading state during fetch
- [ ] Host caster selection (radio buttons, exactly 1)
- [ ] Guest caster selection (checkboxes, optional)
- [ ] CasterCard shows avatar, name, voice description
- [ ] Selected caster highlighted with ring
- [ ] Role badge displayed ("Host" or "Guest")
- [ ] Validation: host required
- [ ] Error message if no host selected

#### 3.5 Create Wizard - Step 4

**Files**:
- `frontend/components/podcasts/wizard/Step4ContentAreas.tsx`
- `frontend/components/podcasts/ContentAreaCard.tsx`

**Checklist**:
- [ ] Content areas fetched from API
- [ ] Loading state during fetch
- [ ] ContentAreaCard shows icon, name, description
- [ ] Selected areas highlighted with ring
- [ ] Selection counter displays "Selected: X/5"
- [ ] Maximum 5 selections enforced (6th card disabled)
- [ ] Minimum 1 selection enforced (validation error if 0)
- [ ] Icons display correctly (tech, gardening, home, finance, health, business)
- [ ] Click to toggle selection
- [ ] Validation errors displayed

#### 3.6 Create Wizard - Step 5

**File**: `frontend/components/podcasts/wizard/Step5Review.tsx`

**Checklist**:
- [ ] All sections summarized: Basic Info, Episode Config, Casters, Content Areas
- [ ] Cover image preview displays
- [ ] All field values displayed correctly
- [ ] "Edit" button on each section navigates back to that step
- [ ] Edited values preserved when returning to review
- [ ] "Save Draft" button creates draft podcast (status = 'draft')
- [ ] "Create & Activate Podcast" button creates active podcast
- [ ] Loading state during submission
- [ ] Success toast on completion
- [ ] Redirect to podcast list after success
- [ ] Error toast on failure

**Test Complete Flow**:
1. Fill all 5 steps with valid data
2. Upload cover image
3. Review summary - verify all fields correct
4. Click "Edit" on Step 2 - verify navigation
5. Change duration, click "Next" through steps
6. Review - verify duration updated
7. Submit - verify success redirect

#### 3.7 Podcast Detail Page

**Files**:
- `frontend/app/podcasts/[id]/page.tsx`
- `frontend/components/podcasts/PodcastDetailHeader.tsx`
- `frontend/components/podcasts/PodcastStats.tsx`

**Checklist**:
- [ ] Header shows cover image, title, description, status badge
- [ ] Metadata displayed: language, creation date, status
- [ ] Episode statistics card: total, published, draft, generating counts
- [ ] Content areas displayed as tags/pills
- [ ] Caster list with avatars (host + guests)
- [ ] Episode configuration section
- [ ] "Edit Podcast" button navigates to edit page
- [ ] "View Episodes" button navigates to episodes page
- [ ] "Archive" button shows confirmation dialog
- [ ] Status toggle works (active ↔ archived)
- [ ] "Delete" button shows warning dialog
- [ ] Delete cascade warning displayed
- [ ] Delete redirects to podcast list

**Test Status Toggle**:
1. Click "Archive" - verify dialog
2. Confirm - verify status badge changes to "Archived"
3. Click "Activate" - verify dialog
4. Confirm - verify status badge changes to "Active"

#### 3.8 Edit Functionality

**File**: `frontend/app/podcasts/[id]/edit/page.tsx`

**Checklist**:
- [ ] Edit page reuses CreatePodcastWizard component
- [ ] Wizard pre-filled with existing podcast data
- [ ] Cover image displays current image
- [ ] All 5 steps editable
- [ ] Validation same as create
- [ ] Submit button says "Update Podcast" (not "Create")
- [ ] Update mutation called instead of create
- [ ] Success toast: "Podcast updated successfully"
- [ ] Redirect to podcast detail page after update

---

### 4. TypeScript & Validation

#### 4.1 Type Definitions

**File**: `frontend/lib/types/podcast.ts`

**Checklist**:
- [ ] `Podcast` interface complete
- [ ] `ContentArea` interface complete
- [ ] `WizardFormData` interface matches all wizard steps
- [ ] All fields typed correctly
- [ ] Optional fields marked with `?`
- [ ] Enums for status, frequency

#### 4.2 Zod Schemas

**File**: `frontend/lib/validation/podcast-schemas.ts`

**Checklist**:
- [ ] `basicInfoSchema` validates title, description, language
- [ ] `episodeConfigSchema` validates duration, segments, frequency
- [ ] Refine function enforces at least one segment
- [ ] Refine function enforces schedule for weekly frequency
- [ ] `castersSchema` validates host required
- [ ] `contentAreasSchema` validates 1-5 areas
- [ ] `completePodcastSchema` combines all steps
- [ ] `validateStep()` function works for all steps
- [ ] Error messages user-friendly

**Test Validation**:
```typescript
// Test each schema with invalid data
const result = basicInfoSchema.safeParse({
  title: "ab", // Too short
  description: "", // Empty
  language: ""
});

// Verify errors returned
expect(result.success).toBe(false);
expect(result.error.errors).toContainEqual({ message: "Title must be at least 3 characters" });
```

---

### 5. TanStack Query Hooks

**File**: `frontend/lib/hooks/usePodcasts.ts`

**Checklist**:
- [ ] `usePodcasts(filters)` fetches list
- [ ] `usePodcast(id)` fetches single podcast
- [ ] `useCreatePodcast()` creates with file upload
- [ ] Cover image uploaded first if provided
- [ ] Podcast created with coverImageUrl
- [ ] `useUpdatePodcast(id)` updates with file upload
- [ ] Handles keeping existing image or uploading new
- [ ] `useTogglePodcastStatus(id)` patches status
- [ ] `useDeletePodcast()` deletes with confirmation
- [ ] All mutations invalidate queries on success
- [ ] Toast notifications on success/error
- [ ] Error handling for all mutations

**File**: `frontend/lib/hooks/useContentAreas.ts`

**Checklist**:
- [ ] `useContentAreas()` fetches all active areas
- [ ] `useContentArea(id)` fetches single area
- [ ] Caching (staleTime: 10 minutes)

**File**: `frontend/lib/hooks/useCasters.ts`

**Checklist**:
- [ ] `useCasters()` fetches all casters
- [ ] `useCaster(id)` fetches single caster
- [ ] Caching (staleTime: 5 minutes)

---

### 6. Playwright E2E Tests

#### 6.1 Test Coverage

**Expected Test Files** (28 total tests):
- `tests/e2e/podcasts-list.spec.ts` (8 tests)
- `tests/e2e/podcast-wizard-step1.spec.ts` (5 tests)
- `tests/e2e/podcast-wizard-complete.spec.ts` (8 tests)
- `tests/e2e/podcast-detail.spec.ts` (7 tests)

**Run All Tests**:
```bash
npx playwright test tests/e2e/podcast*.spec.ts
# Expected: 28/28 passing
```

#### 6.2 Test Quality Review

**Checklist**:
- [ ] All 28 tests exist
- [ ] Tests written BEFORE implementation (TDD evidence)
- [ ] Tests use proper data-testid attributes
- [ ] Tests cover happy path
- [ ] Tests cover error cases
- [ ] Tests cover edge cases (0 podcasts, max content areas, etc.)
- [ ] Tests verify navigation
- [ ] Tests verify form validation
- [ ] Tests verify data persistence
- [ ] No flaky tests (run 3x, all pass)

**Common Issues to Check**:
- Hardcoded waits (avoid `waitForTimeout`, use `waitForSelector`)
- Missing cleanup (delete test data after tests)
- Race conditions (ensure proper waits)
- Missing test isolation (each test independent)

---

### 7. Accessibility Compliance

#### 7.1 Keyboard Navigation

**Test Steps**:
1. Navigate to podcast list page
2. Press Tab repeatedly
3. Verify:
   - [ ] Can tab to filter tabs
   - [ ] Can tab to Create button
   - [ ] Can tab to each podcast card
   - [ ] Enter key activates buttons
   - [ ] Focus indicators visible (2px outline)
   - [ ] No keyboard traps

**Wizard Navigation**:
1. Navigate to create wizard
2. Press Tab through all form fields
3. Verify:
   - [ ] All inputs reachable via keyboard
   - [ ] Radio buttons and checkboxes keyboard accessible
   - [ ] File upload triggerable via keyboard
   - [ ] Back/Next/Save Draft buttons reachable

#### 7.2 ARIA Labels

**Checklist**:
- [ ] Form fields have associated labels
- [ ] Required fields marked with aria-required
- [ ] Error messages linked with aria-describedby
- [ ] Icon-only buttons have aria-label
- [ ] Status badges readable by screen reader
- [ ] Wizard progress has aria-current="step"
- [ ] File upload area has aria-label

**Screen Reader Test**:
- Enable screen reader (NVDA/JAWS/VoiceOver)
- Navigate podcast list
- Verify announcements clear and meaningful

#### 7.3 Color Contrast

**Tool**: Use axe DevTools or Lighthouse

**Checklist**:
- [ ] Text contrast ≥4.5:1 (normal text)
- [ ] Text contrast ≥3:1 (large text)
- [ ] Button contrast ≥3:1
- [ ] Status badge contrast ≥3:1
- [ ] Focus indicators ≥3:1
- [ ] Dark mode contrast compliant

**Run Accessibility Audit**:
```bash
# Lighthouse audit
npm run lighthouse -- --url=http://localhost:3000/podcasts

# axe DevTools
# Manual: Open browser DevTools → axe tab → Analyze
```

---

### 8. Responsive Design

#### 8.1 Mobile (375px)

**Test Steps**:
1. Resize browser to 375px width
2. Verify:
   - [ ] Podcast grid: 1 column
   - [ ] Cards stack vertically
   - [ ] Text readable (min 16px)
   - [ ] Touch targets ≥44x44px
   - [ ] Wizard fits on screen
   - [ ] No horizontal scroll

#### 8.2 Tablet (768px)

**Test Steps**:
1. Resize to 768px width
2. Verify:
   - [ ] Podcast grid: 2 columns
   - [ ] Wizard: 2-column layout where appropriate
   - [ ] Comfortable spacing

#### 8.3 Desktop (1024px+)

**Test Steps**:
1. Resize to 1280px width
2. Verify:
   - [ ] Podcast grid: 3 columns
   - [ ] Wizard centered with max-width
   - [ ] Detail page uses available space well

---

### 9. Dark Mode

**Test Steps**:
1. Toggle dark mode
2. Verify colors match mockup:
   - [ ] Background: slate-900
   - [ ] Cards: slate-800
   - [ ] Text: white/gray-300
   - [ ] Status badges: appropriate dark variants
   - [ ] Borders: subtle gray
   - [ ] No readability issues

**Check All Pages**:
- [ ] Podcast list dark mode
- [ ] Create wizard dark mode
- [ ] Podcast detail dark mode

---

### 10. Performance Review

#### 10.1 Bundle Size

```bash
npm run build
npm run analyze

# Check bundle size report
# Verify no unnecessary dependencies
```

**Checklist**:
- [ ] No duplicate dependencies
- [ ] Code splitting working (separate chunks for wizard)
- [ ] Images optimized (Next.js Image component)
- [ ] Lazy loading for heavy components

#### 10.2 Network Requests

**Use Browser DevTools Network Tab**:
- [ ] API calls debounced where appropriate
- [ ] No redundant API requests
- [ ] Pagination or infinite scroll for large lists (if implemented)
- [ ] Cover image upload shows progress

#### 10.3 Load Times

**Test**:
- [ ] Podcast list loads < 1 second
- [ ] Wizard step transitions instant
- [ ] Detail page loads < 1 second
- [ ] No layout shift during load

---

## Final Approval Checklist

### Critical Requirements (Must Pass)

**Backend**:
- [ ] All 3 database tables created correctly
- [ ] All 6 content areas seeded
- [ ] Backend tests: 100% pass rate
- [ ] Coverage: ≥80%
- [ ] All API endpoints functional
- [ ] Security: authentication, authorization, validation

**Frontend**:
- [ ] All 28 Playwright tests passing
- [ ] TypeScript compilation: 0 errors
- [ ] ESLint: 0 errors
- [ ] Podcast list page complete
- [ ] 5-step wizard functional
- [ ] Podcast detail page complete
- [ ] Edit functionality working
- [ ] Cover image upload working

**Integration**:
- [ ] Full create flow works end-to-end
- [ ] Edit updates backend correctly
- [ ] Delete cascades properly
- [ ] Status toggle persists
- [ ] Content areas mapped correctly

### Important Requirements (Should Pass)

- [ ] Accessibility: keyboard nav, ARIA labels, color contrast
- [ ] Responsive: 375px-1920px tested
- [ ] Dark mode: all pages working
- [ ] Performance: no obvious bottlenecks
- [ ] No console errors or warnings

### Nice-to-Have

- [ ] Loading states smooth
- [ ] Animations polished
- [ ] Error messages helpful
- [ ] Empty states engaging

---

## Approval Decision

- [ ] **APPROVED**: All critical requirements met, ready for production
- [ ] **APPROVED WITH MINOR FIXES**: Critical requirements met, minor issues documented
- [ ] **REJECTED**: Critical issues found, must fix before approval

---

## Code Review Report Generation

**CRITICAL**: Generate comprehensive report in:

`docs/reports/DD-F004-CODE-REVIEW-REPORT.md`

### Report Structure

```markdown
# DD-F004 Code Review Report: Podcast Management & CRUD

**Review Date**: [Date]
**Reviewer**: [Your Name/AI Agent]
**Status**: [APPROVED / APPROVED WITH MINOR FIXES / REJECTED]

## Executive Summary

[2-3 paragraphs overview]

- **Overall Assessment**: [PASS / CONDITIONAL PASS / FAIL]
- **Critical Issues**: [Count]
- **Important Issues**: [Count]
- **Minor Issues**: [Count]

---

## Database Review

### Schema Migrations
**Status**: ✅ PASS / ❌ FAIL
**Details**: [Results of migration tests]

### SQLAlchemy Models
**Status**: ✅ PASS / ❌ FAIL
**Issues**: [List or "None"]

---

## Backend API Review

### Content Areas API
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues**: [List or "None"]

### Podcasts API
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues**: [List or "None"]

### Backend Tests
**Status**: ✅ PASS / ❌ FAIL
**Coverage**: [X%]
**Details**: [Test results]

---

## Frontend Components Review

### Podcast List Page
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues**: [List or "None"]

### Create Wizard - Step 1
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues**: [List or "None"]

[... Continue for all wizard steps ...]

### Podcast Detail Page
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues**: [List or "None"]

---

## Testing Review

### Playwright E2E Tests
**Status**: ✅ 28/28 PASS / ❌ X/28 PASS
**Details**:
- Podcast List Tests (8): [PASS/FAIL]
- Wizard Step 1 Tests (5): [PASS/FAIL]
- Wizard Complete Tests (8): [PASS/FAIL]
- Detail Page Tests (7): [PASS/FAIL]

---

## Quality Assessment

### Functional Requirements
- [ ] Create podcast via wizard (all 5 steps)
- [ ] List podcasts with filtering
- [ ] View podcast details
- [ ] Edit existing podcast
- [ ] Toggle podcast status
- [ ] Delete podcast
- [ ] Upload cover image

**Status**: [X/7 requirements met]

### Non-Functional Requirements

#### Accessibility
- [ ] Keyboard navigation
- [ ] ARIA labels
- [ ] Color contrast
- [ ] Screen reader support

**Status**: [X/4 requirements met]

#### Responsive Design
- [ ] Mobile (375px)
- [ ] Tablet (768px)
- [ ] Desktop (1024px+)

**Status**: [X/3 requirements met]

#### Code Quality
- [ ] TypeScript strict mode
- [ ] No duplication (DRY)
- [ ] Components follow SRP
- [ ] No console errors

**Status**: [X/4 requirements met]

---

## Issues Found

### Critical Issues
[List with file:line, description, fix]

### Important Issues
[List]

### Minor Issues
[List]

---

## Security Assessment

- [ ] Authentication enforced on all podcast endpoints
- [ ] Ownership checks prevent unauthorized access
- [ ] File upload validates type and size
- [ ] SQL injection protected (ORM)
- [ ] XSS prevention (React escaping)

**Status**: [PASS / ISSUES FOUND]

---

## Performance Assessment

- [ ] Bundle size reasonable
- [ ] No redundant API calls
- [ ] Images optimized
- [ ] Load times acceptable

**Status**: [PASS / ISSUES FOUND]

---

## Recommendations

### Immediate Actions Required
[Must-do items for APPROVED status]

### Suggested Improvements
[Nice-to-have improvements]

### Future Enhancements
[Deferred features from DD-F004 spec]

---

## Approval Decision

**Status**: [APPROVED / APPROVED WITH MINOR FIXES / REJECTED]

**Justification**: [Explain decision with evidence]

---

## Reviewer Signature

**Reviewed By**: [Your Name/AI Agent]
**Date**: [Date]

---

**END OF CODE REVIEW REPORT**
```

---

## Next Steps

1. **If APPROVED**: Proceed to Module 5 (Episode Details & Audio Playback)
2. **If APPROVED WITH MINOR FIXES**: Document fixes, address before Module 5
3. **If REJECTED**: Fix critical issues, request re-review

---

**IMPORTANT**: This review ensures Module 4 meets PodForger quality standards and establishes a solid foundation for podcast management.

**END OF DD-F004 CODE REVIEW PROMPT**
