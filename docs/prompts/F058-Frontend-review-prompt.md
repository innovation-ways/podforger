# Code Review Prompt: F058 - Enhanced Podcast View (Frontend)

**Feature ID**: F058
**Design Document**: `docs/design/F058-Frontend-Enhanced-Podcast-View.md`
**Implementation Report**: `docs/reports/F058-Frontend-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent (code-reviewer)
**Created**: 2025-11-11

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the frontend implementation of:

**Feature**: F058 - Enhanced Podcast View (Frontend UI Layer)
**Design Document**: `docs/design/F058-Frontend-Enhanced-Podcast-View.md`
**Implementation Prompt**: `docs/prompts/F058-Frontend-implementation-prompt.md`

Your mission is to thoroughly review the React/Next.js implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely (in order):

**Required Reading**:
- [ ] Design document: `docs/design/F058-Frontend-Enhanced-Podcast-View.md`
- [ ] Implementation prompt: `docs/prompts/F058-Frontend-implementation-prompt.md`
- [ ] Implementation report: `docs/reports/F058-Frontend-implementation-report.md`
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/frontend-architecture.md` (frontend patterns)
- [ ] Backend API spec: `docs/design/F058-Backend-Enhanced-Podcast-View.md` (API contracts)

**Understand**:
- What was supposed to be implemented? (Components, pages, E2E tests)
- What was actually implemented (per implementation report)?
- What are the critical verification points? (API alignment, accessibility, TDD)
- What are the acceptance criteria from design doc?

---

### 2. Review Process

You will review the code in **7 stages**, each with specific checklists and verification steps:

```
Stage 1: API URL Alignment Verification ⚠️ CRITICAL (Frontend ↔ Backend)
Stage 2: Component Tests (TDD) ⚠️ CRITICAL (85%+ coverage)
Stage 3: E2E Tests (Playwright) ⚠️ CRITICAL (Critical flows covered)
Stage 4: Accessibility Compliance ⚠️ HIGH (WCAG 2.1 AA)
Stage 5: Responsive Design 📊 MEDIUM (Mobile/Tablet/Desktop)
Stage 6: Code Quality Review 📊 MEDIUM
Stage 7: Performance Review 📊 MEDIUM (Core Web Vitals)
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: API URL Alignment Verification ⚠️ CRITICAL

### 1.1 Critical Importance

**WHY THIS IS CRITICAL**: Frontend/backend URL misalignment causes 404 errors and hours of debugging.

PodForger's recurring pain point:
- Frontend calls `/admin/test`
- Backend has `/api/v1/admin/test`
- Result: 404 errors, confusion, wasted time

**THIS REVIEW STAGE IS MANDATORY AND NON-NEGOTIABLE**

---

### 1.2 Extract Frontend API Calls

**Commands to Run**:
```bash
# Find all API calls in frontend
cd frontend
rg "api.*podcasts|/podcasts" lib/api/ app/ --no-heading

# Specific searches for F058 endpoints
rg "api/v1/podcasts/.*cover" lib/api/ --no-heading
rg "api/v1/casters/.*voice" lib/api/ --no-heading
rg "api/v1/episodes/.*segments" lib/api/ --no-heading
rg "api/v1/segments/.*audio" lib/api/ --no-heading

# Check API client/wrapper functions
cat lib/api/podcasts.ts
cat lib/api/episodes.ts
cat lib/api/casters.ts
```

**Document All Frontend API Calls**:

| # | Method | Frontend URL | File Location |
|---|--------|--------------|---------------|
| 1 | GET | `/api/v1/podcasts/${podcastId}` | lib/api/podcasts.ts:XX |
| 2 | PUT | `/api/v1/podcasts/${podcastId}` | lib/api/podcasts.ts:XX |
| 3 | POST | `/api/v1/podcasts/${podcastId}/cover` | lib/api/podcasts.ts:XX |
| 4 | GET | `/api/v1/podcasts/${podcastId}/cover` | lib/api/podcasts.ts:XX |
| 5 | GET | `/api/v1/casters/${casterId}/voice-sample` | lib/api/casters.ts:XX |
| 6 | GET | `/api/v1/episodes/${episodeId}/segments` | lib/api/episodes.ts:XX |
| 7 | GET | `/api/v1/segments/${segmentId}/audio` | lib/api/segments.ts:XX |
| 8 | PATCH | `/api/v1/episodes/${episodeId}/metadata` | lib/api/episodes.ts:XX |
| 9 | POST | `/api/v1/episodes/${episodeId}/share` | lib/api/episodes.ts:XX |
| 10 | DELETE | `/api/v1/podcasts/${podcastId}` | lib/api/podcasts.ts:XX |
| 11 | DELETE | `/api/v1/episodes/${episodeId}` | lib/api/episodes.ts:XX |

---

### 1.3 Compare Frontend vs Backend URLs

**Backend URLs** (from F058-Backend design doc):
1. `GET /api/v1/podcasts/{podcast_id}`
2. `PUT /api/v1/podcasts/{podcast_id}`
3. `POST /api/v1/podcasts/{podcast_id}/cover`
4. `GET /api/v1/podcasts/{podcast_id}/cover`
5. `GET /api/v1/casters/{caster_id}/voice-sample`
6. `GET /api/v1/episodes/{episode_id}/segments`
7. `GET /api/v1/segments/{segment_id}/audio`
8. `PATCH /api/v1/episodes/{episode_id}/metadata`
9. `POST /api/v1/episodes/{episode_id}/share`
10. `DELETE /api/v1/podcasts/{podcast_id}`
11. `DELETE /api/v1/episodes/{episode_id}`

**Create Comparison Table**:

| # | Backend URL | Frontend URL | Match? | Issue |
|---|-------------|--------------|--------|-------|
| 1 | /api/v1/podcasts/{podcast_id} | /api/v1/podcasts/${podcastId} | ✅/❌ | |
| 2 | /api/v1/podcasts/{podcast_id} | /api/v1/podcasts/${podcastId} | ✅/❌ | |
| 3 | /api/v1/podcasts/{podcast_id}/cover | /api/v1/podcasts/${podcastId}/cover | ✅/❌ | |
| 4 | /api/v1/podcasts/{podcast_id}/cover | /api/v1/podcasts/${podcastId}/cover | ✅/❌ | |
| 5 | /api/v1/casters/{caster_id}/voice-sample | /api/v1/casters/${casterId}/voice-sample | ✅/❌ | |
| 6 | /api/v1/episodes/{episode_id}/segments | /api/v1/episodes/${episodeId}/segments | ✅/❌ | |
| 7 | /api/v1/segments/{segment_id}/audio | /api/v1/segments/${segmentId}/audio | ✅/❌ | |
| 8 | /api/v1/episodes/{episode_id}/metadata | /api/v1/episodes/${episodeId}/metadata | ✅/❌ | |
| 9 | /api/v1/episodes/{episode_id}/share | /api/v1/episodes/${episodeId}/share | ✅/❌ | |
| 10 | /api/v1/podcasts/{podcast_id} | /api/v1/podcasts/${podcastId} | ✅/❌ | |
| 11 | /api/v1/episodes/{episode_id} | /api/v1/episodes/${episodeId} | ✅/❌ | |

**Checklist**:
- [ ] All 11 backend endpoints have matching frontend calls
- [ ] URLs match exactly (including `/api/v1` prefix)
- [ ] Path parameters consistent (`{podcast_id}` backend = `${podcastId}` frontend is OK)
- [ ] HTTP methods match (GET/POST/PUT/PATCH/DELETE)
- [ ] No extra `/` at start or end
- [ ] Hyphenation consistent (`voice-sample`, not `voiceSample` or `voice_sample`)

**Critical Issues** (FAIL if any found):
- ❌ **Frontend calls `/podcasts/${id}` but backend has `/api/v1/podcasts/{id}`** (missing /api/v1)
- ❌ **Frontend calls `/api/v1/podcast/${id}` but backend has `/api/v1/podcasts/{id}`** (missing 's')
- ❌ **HTTP method mismatch** (frontend POST, backend GET)
- ❌ **Path parameter name mismatch** (frontend /cover-image, backend /cover)
- ❌ **Frontend call exists but no backend endpoint**
- ❌ **Backend endpoint exists but no frontend call**

---

### 1.4 TypeScript Type Alignment

**Manual Review**: Compare TypeScript types with backend Pydantic schemas

**Commands to Run**:
```bash
# Find TypeScript types for F058
cat frontend/lib/api/types.ts | rg -A 30 "EnhancedPodcast|PodcastDetail"
cat frontend/lib/types/podcast.ts | rg -A 30 "Podcast|Caster|ContentArea"
```

**Enhanced Podcast Detail Type** (must match backend):
```typescript
// Expected TypeScript type (from backend schema):
interface EnhancedPodcastDetail {
  podcast_id: number;
  title: string;
  description: string;
  cover_image_url: string | null;
  publication_schedule: {
    frequency: 'daily' | 'weekly' | 'monthly' | 'manual';
    day_of_week: number | null;  // 0-6
    time_of_day: string | null;  // HH:MM
  };
  casters: Array<{
    caster_id: number;
    name: string;
    bio: string;
    voice_id: string;
    personality_traits: string[];
    expertise_areas: string[];
    has_voice_sample: boolean;
  }>;
  content_areas: Array<{
    content_area_id: number;
    name: string;
    description: string;
  }>;
  episode_stats: {
    total_count: number;
    completed_count: number;
    last_published_date: string | null;
  };
}
```

**Checklist**:
- [ ] TypeScript types match backend Pydantic schemas
- [ ] Field names match exactly (snake_case: `podcast_id`, not `podcastId`)
- [ ] Field types match (number, string, boolean, arrays, unions)
- [ ] Nullable fields marked with `| null`
- [ ] Enum values match backend choices ('daily' | 'weekly' | 'monthly' | 'manual')
- [ ] Nested objects structured correctly

**High Issues** (should fix):
- 🟠 **Type field name doesn't match backend** (`podcastId` vs `podcast_id`)
- 🟠 **Type uses camelCase but backend uses snake_case** (inconsistent)
- 🟠 **Optional field not marked as nullable**
- 🟠 **Enum values don't match backend choices**

---

### Stage 1 Summary

**API URL Alignment Review Result**: [ ] PASS  [ ] FAIL

**Endpoints Aligned**: X/11

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 2: Component Tests (TDD) ⚠️ CRITICAL

### 2.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all component test files for F058
cd frontend
find tests/unit -name "*Podcast*.test.tsx" -o -name "*Episode*.test.tsx" -o -name "*Caster*.test.tsx"

# Find specific component tests
ls tests/unit/components/podcasts/
ls tests/unit/components/episodes/

# Count test cases
npm run test -- --list 2>&1 | grep "test_" | wc -l
```

**Expected Test Files**:
- [ ] `tests/unit/components/podcasts/PodcastListSidebar.test.tsx`
- [ ] `tests/unit/components/podcasts/PodcastListItem.test.tsx`
- [ ] `tests/unit/components/podcasts/PodcastHeader.test.tsx`
- [ ] `tests/unit/components/podcasts/ScheduleSelector.test.tsx`
- [ ] `tests/unit/components/podcasts/ContentAreaChipSelector.test.tsx`
- [ ] `tests/unit/components/podcasts/CasterCard.test.tsx`
- [ ] `tests/unit/components/podcasts/CoverImageUpload.test.tsx`
- [ ] `tests/unit/components/podcasts/ImageCropModal.test.tsx`
- [ ] `tests/unit/components/episodes/EpisodesList.test.tsx`
- [ ] `tests/unit/components/episodes/EpisodeCard.test.tsx`
- [ ] `tests/unit/components/episodes/EpisodeDetailDrawer.test.tsx`
- [ ] `tests/unit/components/episodes/EpisodeTimeline.test.tsx`
- [ ] `tests/unit/components/episodes/SegmentMiniPlayer.test.tsx`
- [ ] `tests/unit/components/episodes/AudioPlayer.test.tsx`

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for implemented components**
- ❌ **Tests only cover <50% of components**

---

### 2.2 Test Execution Verification

**Commands to Run**:
```bash
# Run all component tests
cd frontend
npm run test

# Run only F058-related tests
npm run test -- --grep "Podcast|Episode|Caster"

# Check for skipped tests
npm run test -- --reporter=verbose | grep "skipped"

# Check for test failures
npm run test -- --reporter=verbose | grep "failing"
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No test failures
- [ ] Tests execute quickly (< 30 seconds total)

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 2.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd frontend
npm run test -- --coverage

# Check coverage for specific components
npm run test -- --coverage --collectCoverageFrom="components/podcasts/**/*.tsx"
npm run test -- --coverage --collectCoverageFrom="components/episodes/**/*.tsx"
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] Component coverage ≥ 85%
- [ ] All critical interactions tested:
  - Button clicks
  - Form submissions
  - User input handling
  - State changes
  - Conditional rendering
- [ ] Error states tested
- [ ] Edge cases tested (empty lists, null values, max limits)

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Critical user interactions not tested**
- ❌ **Form validation not tested**

**Coverage Analysis** (document actual numbers):
- Overall Coverage: XX%
- Component Coverage: XX%
- Uncovered Components: [List components with low coverage]

---

### 2.4 Test Quality Review

**Manual Review**: Read test code for quality

**Sample Tests to Review**:
```bash
# Review schedule selector test
cat frontend/tests/unit/components/podcasts/ScheduleSelector.test.tsx

# Review content area chip selector test
cat frontend/tests/unit/components/podcasts/ContentAreaChipSelector.test.tsx

# Review cover image upload test
cat frontend/tests/unit/components/podcasts/CoverImageUpload.test.tsx
```

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests use descriptive names:
  - `should show day selector when frequency is weekly`
  - `should enforce max 5 content areas`
  - `should open crop modal after file selection`
- [ ] Tests use Testing Library best practices:
  - Query by role, label, text (not by class or id)
  - Use `userEvent` for interactions (not `fireEvent`)
  - Test user-facing behavior (not implementation details)
- [ ] Mocks used appropriately (API calls, router)
- [ ] Tests are isolated (don't depend on each other)

**Medium Issues** (can defer):
- 🟡 **Tests don't follow AAA pattern**
- 🟡 **Test names not descriptive**
- 🟡 **Tests query by class instead of role**
- 🟡 **Tests use fireEvent instead of userEvent**

---

### 2.5 Critical Component Tests

**ScheduleSelector Component** (MUST be tested):
```typescript
// Expected test cases:
1. should show day selector when frequency is weekly
2. should hide day selector when frequency is daily
3. should hide time selector when frequency is manual
4. should validate HH:MM format for time_of_day
5. should call onChange when frequency changes
```

**Commands to Run**:
```bash
# Verify schedule selector tests exist
rg "test.*schedule.*weekly|test.*schedule.*daily|test.*schedule.*manual" frontend/tests/
```

**Checklist**:
- [ ] Test: Day selector shown for weekly
- [ ] Test: Day selector hidden for daily/monthly
- [ ] Test: Time selector hidden for manual
- [ ] Test: Time format validation (HH:MM)
- [ ] Test: onChange callback called correctly

**Critical Issues** (FAIL if any found):
- ❌ **ScheduleSelector not tested**
- ❌ **Conditional rendering not tested**

---

**ContentAreaChipSelector Component** (MUST be tested):
```typescript
// Expected test cases:
1. should render selected and available chips
2. should enforce max 5 selection
3. should disable available chips when 5 selected
4. should show tooltip when max reached
5. should allow removing selected chips
```

**Commands to Run**:
```bash
# Verify content area selector tests exist
rg "test.*content.*area.*max|test.*content.*area.*5|test.*chip.*disabled" frontend/tests/
```

**Checklist**:
- [ ] Test: Selected and available chips rendered
- [ ] Test: Adding 6th chip prevented
- [ ] Test: Available chips disabled when 5 selected
- [ ] Test: Tooltip shown when max reached
- [ ] Test: Removing chips re-enables available chips

**Critical Issues** (FAIL if any found):
- ❌ **ContentAreaChipSelector not tested**
- ❌ **Max limit enforcement not tested**

---

**CasterCard Voice Sample** (MUST be tested):
```typescript
// Expected test cases:
1. should display caster info (bio, traits, expertise)
2. should show play button for voice sample
3. should play audio when play button clicked
4. should pause other audio when new sample plays
```

**Commands to Run**:
```bash
# Verify caster card tests exist
rg "test.*caster.*voice|test.*audio.*play|test.*play.*button" frontend/tests/
```

**Checklist**:
- [ ] Test: Caster info displayed
- [ ] Test: Play button shown when voice sample available
- [ ] Test: Audio plays on button click
- [ ] Test: Other audio paused when new sample plays

**High Issues** (should fix):
- 🟠 **Voice sample playback not tested**
- 🟠 **Audio pause logic not tested**

---

**CoverImageUpload Component** (MUST be tested):
```typescript
// Expected test cases:
1. should handle file drop
2. should open crop modal after file selection
3. should validate file type (JPEG/PNG/WebP only)
4. should validate file size (max 5MB)
5. should send cropped image to API
```

**Commands to Run**:
```bash
# Verify cover image upload tests exist
rg "test.*cover.*upload|test.*file.*drop|test.*crop.*modal" frontend/tests/
```

**Checklist**:
- [ ] Test: File drop handled
- [ ] Test: Crop modal opened after file selection
- [ ] Test: Invalid file type rejected
- [ ] Test: File >5MB rejected
- [ ] Test: Cropped image sent to API

**Critical Issues** (FAIL if any found):
- ❌ **CoverImageUpload not tested**
- ❌ **File validation not tested**

---

### Stage 2 Summary

**Component Tests Review Result**: [ ] PASS  [ ] FAIL

**Test Coverage**: XX%

**Critical Issues Found**: [List any critical issues]

---

## Stage 3: E2E Tests (Playwright) ⚠️ CRITICAL

### 3.1 E2E Test Existence Verification

**Commands to Run**:
```bash
# Find E2E test files for F058
cd frontend
find tests/e2e/specs -name "*podcast*.spec.ts" -o -name "*episode*.spec.ts"

# List E2E tests
npx playwright test --list | grep "podcast\|episode"
```

**Expected E2E Test Files**:
- [ ] `tests/e2e/specs/podcast-edit-flow.spec.ts`
- [ ] `tests/e2e/specs/content-area-selection.spec.ts`
- [ ] `tests/e2e/specs/cover-image-upload.spec.ts`
- [ ] `tests/e2e/specs/episode-playback.spec.ts`
- [ ] `tests/e2e/specs/segment-timeline-interaction.spec.ts`
- [ ] `tests/e2e/specs/responsive-podcast-view.spec.ts`

**Critical Issues** (FAIL if any found):
- ❌ **No E2E tests exist**
- ❌ **Critical user flows not tested**

---

### 3.2 E2E Test Execution Verification

**Commands to Run**:
```bash
# Run E2E tests
cd frontend
npx playwright test

# Run specific E2E tests
npx playwright test podcast-edit-flow.spec.ts

# Check for failures
npx playwright test --reporter=list | grep "failed"
```

**Checklist**:
- [ ] All E2E tests pass
- [ ] No flaky tests (tests pass consistently)
- [ ] Tests run on multiple browsers (Chromium, Firefox, WebKit)
- [ ] Tests execute in reasonable time (< 5 minutes total)

**Critical Issues** (FAIL if any found):
- ❌ **Any E2E tests failing**
- ❌ **Tests extremely flaky (pass/fail inconsistently)**

---

### 3.3 Critical E2E Flows

**Podcast Edit Flow** (MUST be tested):
```typescript
// Expected test:
test('should edit podcast and save changes', async ({ page }) => {
  // Navigate to podcast
  await page.goto('/dashboard/podcasts/123');

  // Click Edit button
  await page.click('button:has-text("Edit")');

  // Change title
  await page.fill('input[name="title"]', 'Updated Title');

  // Select content areas
  await page.click('button:has-text("Technology")');
  await page.click('button:has-text("Business")');

  // Save
  await page.click('button:has-text("Save")');

  // Verify success toast
  await expect(page.locator('.toast:has-text("Podcast updated")')).toBeVisible();

  // Verify title updated
  await expect(page.locator('h1')).toHaveText('Updated Title');
});
```

**Commands to Run**:
```bash
# Verify podcast edit flow test exists
cat frontend/tests/e2e/specs/podcast-edit-flow.spec.ts
```

**Checklist**:
- [ ] Test: Navigate to podcast detail
- [ ] Test: Enter edit mode
- [ ] Test: Modify fields (title, description, schedule, content areas)
- [ ] Test: Save changes
- [ ] Test: Verify success feedback
- [ ] Test: Verify changes persisted

**Critical Issues** (FAIL if any found):
- ❌ **Podcast edit flow not tested end-to-end**

---

**Content Area Max Limit** (MUST be tested):
```typescript
// Expected test:
test('should enforce max 5 content areas', async ({ page }) => {
  await page.goto('/dashboard/podcasts/123');
  await page.click('button:has-text("Edit")');

  // Select 5 areas
  for (let i = 1; i <= 5; i++) {
    await page.click(`[data-testid="content-area-${i}"]`);
  }

  // Verify 6th disabled
  await expect(page.locator('[data-testid="content-area-6"]')).toBeDisabled();

  // Remove one
  await page.click('[data-testid="remove-content-area-1"]');

  // Verify 6th enabled
  await expect(page.locator('[data-testid="content-area-6"]')).toBeEnabled();
});
```

**Checklist**:
- [ ] Test: Select 5 content areas
- [ ] Test: 6th area disabled
- [ ] Test: Remove one area
- [ ] Test: 6th area enabled

**Critical Issues** (FAIL if any found):
- ❌ **Content area max limit not tested in E2E**

---

**Cover Image Upload + Crop** (MUST be tested):
```typescript
// Expected test:
test('should upload and crop cover image', async ({ page }) => {
  await page.goto('/dashboard/podcasts/123');
  await page.click('button:has-text("Edit")');

  // Upload image
  const fileInput = page.locator('input[type="file"]');
  await fileInput.setInputFiles('tests/fixtures/cover.jpg');

  // Wait for crop modal
  await expect(page.locator('[data-testid="crop-modal"]')).toBeVisible();

  // Adjust crop (simulate crop interaction)
  // Save crop
  await page.click('button:has-text("Save Crop")');

  // Verify new cover appears
  await expect(page.locator('[data-testid="podcast-cover"]')).toHaveAttribute('src', /blob:|data:/);
});
```

**Checklist**:
- [ ] Test: File upload via input
- [ ] Test: Crop modal opens
- [ ] Test: Crop interaction
- [ ] Test: Save cropped image
- [ ] Test: New cover displayed

**High Issues** (should fix):
- 🟠 **Cover upload/crop flow not tested end-to-end**

---

**Episode Playback** (MUST be tested):
```typescript
// Expected test:
test('should play episode audio', async ({ page }) => {
  await page.goto('/dashboard/podcasts/123');

  // Click episode
  await page.click('[data-testid="episode-456"]');

  // Verify drawer opens
  await expect(page.locator('[data-testid="episode-drawer"]')).toBeVisible();

  // Click play button
  await page.click('button[aria-label="Play episode"]');

  // Verify audio element playing
  const audio = page.locator('audio');
  await expect(audio).toHaveJSProperty('paused', false);
});
```

**Checklist**:
- [ ] Test: Click episode
- [ ] Test: Drawer opens
- [ ] Test: Play button works
- [ ] Test: Audio plays

**High Issues** (should fix):
- 🟠 **Episode playback not tested end-to-end**

---

**Responsive Design** (MUST be tested):
```typescript
// Expected tests:
test('mobile: sidebar hides when podcast selected', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 667 });
  await page.goto('/dashboard/podcasts');

  // Verify sidebar visible
  await expect(page.locator('[data-testid="podcast-sidebar"]')).toBeVisible();

  // Select podcast
  await page.click('[data-testid="podcast-123"]');

  // Verify sidebar hidden, detail visible
  await expect(page.locator('[data-testid="podcast-sidebar"]')).toBeHidden();
  await expect(page.locator('[data-testid="podcast-detail"]')).toBeVisible();
});

test('desktop: three-zone layout works', async ({ page }) => {
  await page.setViewportSize({ width: 1920, height: 1080 });
  await page.goto('/dashboard/podcasts/123/456');

  // Verify all three zones visible
  await expect(page.locator('[data-testid="podcast-sidebar"]')).toBeVisible();
  await expect(page.locator('[data-testid="podcast-detail"]')).toBeVisible();
  await expect(page.locator('[data-testid="episode-drawer"]')).toBeVisible();
});
```

**Checklist**:
- [ ] Test: Mobile stack layout
- [ ] Test: Tablet two-column layout
- [ ] Test: Desktop three-zone layout
- [ ] Test: Responsive transitions

**High Issues** (should fix):
- 🟠 **Responsive design not tested in E2E**

---

### Stage 3 Summary

**E2E Tests Review Result**: [ ] PASS  [ ] FAIL

**Critical Flows Tested**: [ ] All  [ ] Some  [ ] None

**Critical Issues Found**: [List any critical issues]

---

## Stage 4: Accessibility Compliance ⚠️ HIGH

### 4.1 Automated Accessibility Testing

**Commands to Run**:
```bash
# Run axe-core accessibility tests
cd frontend
npx playwright test accessibility.spec.ts

# Run specific page accessibility tests
npx playwright test --grep "accessibility"
```

**Expected Accessibility Test Files**:
- [ ] `tests/e2e/specs/accessibility/podcasts-accessibility.spec.ts`
- [ ] `tests/e2e/specs/accessibility/episodes-accessibility.spec.ts`

**Example Accessibility Test**:
```typescript
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test('podcast detail page should be accessible', async ({ page }) => {
  await page.goto('/dashboard/podcasts/123');

  const accessibilityScanResults = await new AxeBuilder({ page }).analyze();

  expect(accessibilityScanResults.violations).toEqual([]);
});
```

**Checklist**:
- [ ] Axe-core tests exist for all pages:
  - `/dashboard/podcasts` (list view)
  - `/dashboard/podcasts/{id}` (detail view)
  - `/dashboard/podcasts/{id}/{episodeId}` (with episode drawer)
- [ ] All axe-core tests pass (zero violations)
- [ ] No CRITICAL or HIGH severity issues
- [ ] MEDIUM/LOW issues documented and justified

**Critical Issues** (FAIL if any found):
- ❌ **No accessibility tests exist**
- ❌ **Axe-core reports CRITICAL violations**

**High Issues** (should fix):
- 🟠 **Axe-core reports HIGH severity violations**

---

### 4.2 Keyboard Navigation

**Manual Review**: Test keyboard navigation

**Commands to Run**:
```bash
# Review keyboard event handlers
cd frontend
rg "onKeyDown|onKeyPress|onKeyUp" components/podcasts/ components/episodes/

# Check for focus management
rg "focus\(|autoFocus|tabIndex" components/podcasts/ components/episodes/
```

**Checklist**:
- [ ] Tab key navigates through all interactive elements
- [ ] Enter/Space key activates buttons
- [ ] Escape key closes modals and drawers
- [ ] Arrow keys navigate lists (optional enhancement)
- [ ] Focus visible on all elements (outline or ring)
- [ ] Focus trap in modals (Tab doesn't leave modal)
- [ ] Skip links provided for main content

**High Issues** (should fix):
- 🟠 **Cannot navigate with keyboard only**
- 🟠 **Escape doesn't close modals**
- 🟠 **No focus trap in modals**
- 🟠 **Focus not visible**

---

### 4.3 ARIA Labels and Semantic HTML

**Manual Review**: Check ARIA usage and semantics

**Commands to Run**:
```bash
# Check for ARIA labels
rg "aria-label|aria-labelledby|aria-describedby" frontend/components/

# Check for semantic HTML
rg "header>|main>|aside>|article>|nav>" frontend/components/
```

**Checklist**:
- [ ] Icon buttons have `aria-label`:
  - Play button: `aria-label="Play episode"`
  - Edit button: `aria-label="Edit podcast"`
  - Delete button: `aria-label="Delete episode"`
- [ ] Semantic HTML used:
  - `<header>` for podcast header
  - `<main>` for main content area
  - `<aside>` for sidebar
  - `<article>` for episode cards
  - `<nav>` for navigation
- [ ] Images have `alt` text
- [ ] Form fields have `<label>` elements
- [ ] Screen reader announcements for route changes
- [ ] Live regions for dynamic content updates

**High Issues** (should fix):
- 🟠 **Icon buttons missing aria-label**
- 🟠 **Non-semantic HTML (div soup)**
- 🟠 **Images missing alt text**
- 🟠 **Form fields without labels**

---

### 4.4 Color Contrast

**Manual Review**: Check color contrast ratios

**Commands to Run**:
```bash
# Review Tailwind color usage
rg "text-gray|bg-gray|text-blue|bg-blue" frontend/components/ | head -20
```

**Checklist**:
- [ ] Text has contrast ratio ≥ 4.5:1 (normal text)
- [ ] Large text (18pt+) has contrast ≥ 3:1
- [ ] Interactive elements visible in both light and dark modes
- [ ] Focus indicators visible (not hidden)
- [ ] Error messages visible (not red on gray)

**High Issues** (should fix):
- 🟠 **Text contrast < 4.5:1**
- 🟠 **Focus indicators hidden**
- 🟠 **Dark mode contrast issues**

---

### Stage 4 Summary

**Accessibility Review Result**: [ ] PASS  [ ] FAIL

**Axe-core Violations**: X (CRITICAL: X, HIGH: X, MEDIUM: X, LOW: X)

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

---

## Stage 5: Responsive Design 📊 MEDIUM

### 5.1 Breakpoint Implementation

**Manual Review**: Check responsive breakpoints

**Commands to Run**:
```bash
# Review Tailwind responsive classes
cd frontend
rg "md:|lg:|xl:|sm:" components/podcasts/ components/episodes/ | head -30
```

**Expected Breakpoints** (from design doc):
- Mobile: `< 768px` (sm)
- Tablet: `768px - 1024px` (md)
- Desktop: `> 1024px` (lg)

**Checklist**:
- [ ] Mobile layout (< 768px):
  - Full-screen stack
  - Sidebar visible when no podcast selected
  - Detail visible when podcast selected
  - Episode drawer as bottom sheet
- [ ] Tablet layout (768-1024px):
  - Two-column layout (sidebar + detail)
  - Episode drawer overlays
- [ ] Desktop layout (> 1024px):
  - Three-zone layout (sidebar + detail + drawer)
  - All zones visible simultaneously

**Medium Issues** (can defer):
- 🟡 **Breakpoints don't match design doc**
- 🟡 **Responsive classes inconsistent**

---

### 5.2 Mobile UX

**Manual Review**: Check mobile-specific UX

**Checklist**:
- [ ] Touch targets ≥ 44x44px (Apple guideline)
- [ ] Tap targets well-spaced (not too close)
- [ ] Horizontal scrolling avoided (unless intentional)
- [ ] Bottom sheet drawer for episodes (mobile)
- [ ] Swipe gestures supported (optional)

**Medium Issues** (can defer):
- 🟡 **Touch targets too small (< 44px)**
- 🟡 **Elements too close together**

---

### Stage 5 Summary

**Responsive Design Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS WORK

**Issues Found**: [List any issues]

---

## Stage 6: Code Quality Review 📊 MEDIUM

### 6.1 Linting

**Commands to Run**:
```bash
# Run ESLint
cd frontend
npm run lint

# Run TypeScript type checker
npm run type-check
# or
tsc --noEmit
```

**Checklist**:
- [ ] ESLint passes (no errors)
- [ ] TypeScript type checker passes (no errors)
- [ ] Code follows project style guidelines
- [ ] Consistent naming conventions (camelCase for variables, PascalCase for components)

**Medium Issues** (can defer):
- 🟡 **ESLint warnings found**
- 🟡 **Type errors found**
- 🟡 **Inconsistent naming**

---

### 6.2 Component Structure

**Manual Review**: Examine component organization

**Commands to Run**:
```bash
# Check component size
find frontend/components/podcasts -name "*.tsx" -exec wc -l {} \; | sort -rn | head -10
```

**Checklist**:
- [ ] Components small and focused (< 200 lines ideally)
- [ ] Proper separation of concerns:
  - Presentation components (UI only)
  - Container components (logic + data fetching)
  - Custom hooks for reusable logic
- [ ] No code duplication
- [ ] Consistent file structure:
  ```
  components/podcasts/
    PodcastHeader/
      PodcastHeader.tsx
      PodcastHeader.test.tsx
      index.ts
  ```

**Medium Issues** (can defer):
- 🟡 **Components too large (> 300 lines)**
- 🟡 **Code duplication**
- 🟡 **Inconsistent file structure**

---

### 6.3 State Management

**Manual Review**: Check state management patterns

**Commands to Run**:
```bash
# Review Tanstack Query usage
rg "useQuery|useMutation" frontend/components/ frontend/lib/hooks/

# Review Zustand usage
rg "create\(|useStore" frontend/lib/stores/
```

**Checklist**:
- [ ] Tanstack Query used for server state (API data)
- [ ] Zustand used for client state (UI toggles, audio player)
- [ ] No prop drilling (context or store used)
- [ ] State collocated with components (not global unless needed)
- [ ] Query keys consistent and organized

**Medium Issues** (can defer):
- 🟡 **Server state not using Tanstack Query**
- 🟡 **Excessive prop drilling**
- 🟡 **Global state overused**

---

### Stage 6 Summary

**Code Quality Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Issues Found**: [List any issues]

---

## Stage 7: Performance Review 📊 MEDIUM

### 7.1 Core Web Vitals

**Commands to Run**:
```bash
# Run Lighthouse in Playwright
npx playwright test performance.spec.ts

# Or manually test with Lighthouse
npx playwright test --headed
# Then run Lighthouse in Chrome DevTools
```

**Target Metrics** (from design doc):
- LCP (Largest Contentful Paint): < 2.5s
- FID (First Input Delay): < 100ms
- CLS (Cumulative Layout Shift): < 0.1

**Checklist**:
- [ ] LCP < 2.5s
- [ ] FID < 100ms
- [ ] CLS < 0.1
- [ ] No layout shifts on page load
- [ ] Images load progressively (blur placeholder)

**Medium Issues** (can defer):
- 🟡 **LCP > 2.5s but < 4s**
- 🟡 **Minor layout shifts (CLS 0.1-0.25)**

---

### 7.2 Code Splitting and Lazy Loading

**Manual Review**: Check code splitting

**Commands to Run**:
```bash
# Check for dynamic imports
cd frontend
rg "dynamic\(|lazy\(|import\(" components/ app/
```

**Checklist**:
- [ ] Heavy components code split:
  - `ImageCropModal` (only loads when needed)
  - `EpisodeDetailDrawer` (lazy loaded)
  - Audio player library (lazy loaded)
- [ ] Route-based code splitting (Next.js handles this)
- [ ] Third-party libraries chunked appropriately

**Medium Issues** (can defer):
- 🟡 **Heavy components not code split**
- 🟡 **Initial bundle too large (> 300KB)**

---

### 7.3 Image Optimization

**Manual Review**: Check image handling

**Commands to Run**:
```bash
# Check for Next.js Image component usage
rg "next/image|<Image" frontend/components/
```

**Checklist**:
- [ ] Next.js Image component used for cover images
- [ ] Images have width/height specified (prevent CLS)
- [ ] Images use blur placeholder
- [ ] Images lazy loaded (below fold)
- [ ] Responsive images (srcSet or Next.js handles)

**Medium Issues** (can defer):
- 🟡 **<img> used instead of Next.js Image**
- 🟡 **Images without dimensions (causes CLS)**
- 🟡 **No blur placeholder**

---

### Stage 7 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Core Web Vitals**: LCP: X.Xs, FID: Xms, CLS: X.XX

**Issues Found**: [List any issues]

---

## Final Review Decision

### Review Summary

**Stage 1: API URL Alignment**: [ ] PASS  [ ] FAIL

**Stage 2: Component Tests**: [ ] PASS  [ ] FAIL

**Stage 3: E2E Tests**: [ ] PASS  [ ] FAIL

**Stage 4: Accessibility**: [ ] PASS  [ ] FAIL

**Stage 5: Responsive Design**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS WORK

**Stage 6: Code Quality**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 7: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description with file:line reference]
2. [Issue description with file:line reference]

**HIGH Issues** (should fix before merge):
1. [Issue description with file:line reference]
2. [Issue description with file:line reference]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description]
2. [Issue description]

**LOW Issues** (nice to have):
1. [Issue description]
2. [Issue description]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL based on issues found]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F058-Frontend-code-review-report.md`
**Template**: Use `docs/reports/template/Code-Review-Report-Template.md`

**Report Must Include**:
1. **Executive Summary**
   - PASS/FAIL decision
   - Critical issues count
   - High issues count
   - Overall assessment

2. **Review Details** (all 7 stages)
   - API URL alignment (11 endpoints verified)
   - Component tests (coverage percentages)
   - E2E tests (critical flows coverage)
   - Accessibility (axe-core results, WCAG compliance)
   - Responsive design (mobile/tablet/desktop)
   - Code quality (linting, structure, state management)
   - Performance (Core Web Vitals, code splitting)

3. **Issues by Severity**
   - CRITICAL (with file:line references)
   - HIGH (with file:line references)
   - MEDIUM (with file:line references)
   - LOW (suggestions)

4. **Test Coverage Analysis**
   - Overall coverage: XX%
   - Component coverage: XX%
   - E2E coverage: [List tested flows]
   - Uncovered components report

5. **Accessibility Assessment**
   - Axe-core violations: X
   - Keyboard navigation: [ ] Compliant  [ ] Issues
   - ARIA labels: [ ] Complete  [ ] Missing
   - Color contrast: [ ] Compliant  [ ] Issues

6. **Performance Metrics**
   - LCP: X.Xs
   - FID: Xms
   - CLS: X.XX
   - Bundle size: XKB
   - Code splitting: [ ] Good  [ ] Needs work

7. **Recommendations**
   - Immediate fixes required (CRITICAL/HIGH)
   - Follow-up improvements (MEDIUM)
   - Future enhancements (LOW)

8. **Next Steps**
   - If PASS: Ready for merge
   - If FAIL: Launch Fixer Agent with issue list

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent with specific file:line references
3. **Re-run Code Review** after fixes are applied (loop back to Stage 1)

**Fixer Agent Prompt**:
```
You are an AI Fixer Agent resolving code review issues for F058 Frontend.

**Failed Code Review Report**: docs/reports/F058-Frontend-code-review-report.md

The code review FAILED with X CRITICAL and Y HIGH issues.

Please:
1. Read the review report and identify all CRITICAL and HIGH issues
2. Fix each issue while maintaining test coverage (≥85% components, E2E tests passing)
3. Re-run tests to ensure all pass
4. Document fixes made in implementation report
5. Request NEW code review (return to Code Reviewer Agent)
```

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Update Implementation Report** with review results
3. **Code is ready for merge** (pending human approval for medium-risk changes)
4. **Feature can proceed to deployment** (backend + frontend both verified)

**Success Criteria Met**:
- ✅ All API URLs aligned with backend (11 endpoints verified)
- ✅ Component test coverage ≥ 85%
- ✅ E2E tests cover all critical flows
- ✅ Accessibility compliance (WCAG 2.1 AA, zero axe violations)
- ✅ Responsive design works (mobile/tablet/desktop tested)
- ✅ Performance targets met (LCP < 2.5s, FID < 100ms, CLS < 0.1)
- ✅ Code quality standards met (linting passes, type-safe)

---

**Review Prompt End**
