# Implementation Prompt: F036-Part3 - Frontend RSS Feed Management UI

**Feature ID**: F036-Part3
**Design Document**: `docs/design/F036-Part3-Frontend-RSS-UI.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: RSS Feed Generation per Podcast - Part 3: Frontend RSS Feed Management UI
**Design Document**: `docs/design/F036-Part3-Frontend-RSS-UI.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F036-Part3-Frontend-RSS-UI.md`

**Required Reading**:
- [ ] Design document (every section)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [ ] Part 2 documentation: `docs/design/F036-Part2-RSS-Generation-API.md`
- [ ] Part 1 documentation: `docs/design/F036-Part1-Database-RSS-Metadata.md`

**Verify Understanding**:
- What page needs to be created?
- What components need to be built?
- What API endpoints will be called?
- How should form validation work?
- What accessibility requirements must be met?

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```typescript
// Example: Write E2E test BEFORE implementing page
test('RSS Settings page accessible from podcast dashboard', async ({ page }) => {
  await page.goto('/dashboard/podcasts');
  await page.click(`[data-testid="podcast-1-menu"]`);
  await page.click(`[data-testid="rss-settings-link"]`);

  await expect(page).toHaveURL('/dashboard/podcasts/1/rss-settings');
  await expect(page.locator('h1')).toContainText('RSS Feed Settings');
  // Test fails - page doesn't exist yet
});
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (proves you're testing something)
- Run test: `npm run test:e2e`
- Verify test fails with expected error

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```typescript
// Minimal page implementation to make test pass
export default function RSSSettingsPage() {
  return (
    <div>
      <h1>RSS Feed Settings</h1>
    </div>
  );
  // Test passes with minimal HTML
}
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `npm run test:e2e`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```typescript
// Refactored implementation with full functionality
export default async function RSSSettingsPage({ params }) {
  const podcast = await getPodcast(params.id);
  const rssConfig = await getRSSConfig(params.id);

  return (
    <div className="container">
      <h1>RSS Feed Settings</h1>
      <RSSSettingsForm initialConfig={rssConfig} />
      <FeedURLDisplay podcastId={params.id} />
      {/* Full functionality */}
    </div>
  );
}
```

**Rules**:
- Improve structure, styling, error handling
- Tests must STILL pass after refactoring
- Add accessibility features

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Page & Components Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Create RSS Settings page: `app/dashboard/podcasts/[id]/rss-settings/page.tsx`
- [ ] Create 7 components:
  - RSSSettingsForm.tsx - iTunes metadata form
  - FeedURLDisplay.tsx - Feed URL + copy button
  - FeedQRCode.tsx - QR code generation
  - AddToPodcastAppButtons.tsx - Subscription buttons
  - FeedValidation.tsx - Validation UI
  - FeedPreview.tsx - XML preview
  - RSSSettingsContent.tsx - Main content wrapper
- [ ] Create API client: `lib/api/rss.ts`

**VERIFICATION**:
```bash
# Check all files created
ls -la frontend/app/dashboard/podcasts/\[id\]/rss-settings/page.tsx
ls -la frontend/components/rss/*.tsx
ls -la frontend/lib/api/rss.ts
```

---

#### 3.2 Functionality Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] iTunes metadata form loads current config
- [ ] Form validates email format, field lengths
- [ ] Form saves changes to backend (PATCH /rss-config)
- [ ] Feed URL displays correctly
- [ ] Copy-to-clipboard works
- [ ] QR code generates from feed URL
- [ ] QR code downloads as PNG
- [ ] "Add to Podcast App" buttons have correct URLs
- [ ] Feed validation calls API and displays results
- [ ] Feed preview displays RSS XML

**VERIFICATION**:
```bash
# Start dev server
npm run dev

# Test manually
# 1. Navigate to /dashboard/podcasts/1/rss-settings
# 2. Fill form and save
# 3. Copy feed URL
# 4. Download QR code
# 5. Click "Add to Apple Podcasts"
# 6. Run feed validation
```

---

#### 3.3 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 85% test coverage
- [ ] Write 15+ Playwright E2E tests
- [ ] Write 20+ Jest component tests
- [ ] Write 10+ accessibility tests
- [ ] Test happy path (valid input, expected output)
- [ ] Test error cases (invalid input, API errors)
- [ ] Test edge cases (missing data, network errors)
- [ ] Test authorization (ownership checks)
- [ ] Test accessibility (keyboard navigation, screen readers)
- [ ] No skipped tests (unless explicitly justified)

**Test Files Required**:
- `frontend/tests/e2e/rss-settings.spec.ts` (15+ E2E tests)
- `frontend/tests/components/RSSSettings.test.tsx` (20+ component tests)
- `frontend/tests/accessibility/rss-settings.test.ts` (10+ a11y tests)

**VERIFICATION**:
```bash
# Run E2E tests
npm run test:e2e

# Run component tests with coverage
npm run test -- --coverage

# Check coverage percentage (must be ≥ 85%)
```

---

#### 3.4 Accessibility Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] All form inputs have associated labels
- [ ] Error messages announced to screen readers
- [ ] Keyboard navigation works throughout
- [ ] Focus management on modal open/close
- [ ] Color contrast meets WCAG 2.1 AA
- [ ] Buttons have descriptive aria-labels
- [ ] Success/error messages have role="status"
- [ ] Form validation errors are accessible
- [ ] Tab order is logical
- [ ] Run axe accessibility scan (0 violations)

**VERIFICATION**:
```bash
# Run accessibility tests
npm run test:a11y

# Manual testing with screen reader
# Manual testing with keyboard only (no mouse)
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Create Feature Branch
```bash
git checkout main
git pull origin main
git checkout -b feature/F036-part3-frontend-rss-ui
```

#### Step 2: Write E2E Tests (RED Phase)
- Create test file: `frontend/tests/e2e/rss-settings.spec.ts`
- Write 15+ test cases (see design doc Section 5.2)
- Run tests: `npm run test:e2e`
- Verify tests FAIL (page doesn't exist yet)

#### Step 3: Create RSS Settings Page (GREEN Phase)
- Create file: `frontend/app/dashboard/podcasts/[id]/rss-settings/page.tsx`
- Implement basic page structure
- Run tests: `npm run test:e2e`
- Verify tests START passing

#### Step 4: Write Component Tests (RED Phase)
- Create test file: `frontend/tests/components/RSSSettings.test.tsx`
- Write 20+ test cases (see design doc Section 5.3)
- Run tests: `npm run test`
- Verify tests FAIL (components don't exist yet)

#### Step 5: Create Components (GREEN Phase)
- Create files in: `frontend/components/rss/`
  - RSSSettingsForm.tsx
  - FeedURLDisplay.tsx
  - FeedQRCode.tsx
  - AddToPodcastAppButtons.tsx
  - FeedValidation.tsx
  - FeedPreview.tsx
- Create API client: `frontend/lib/api/rss.ts`
- Run tests: `npm run test`
- Verify tests PASS

#### Step 6: Write Accessibility Tests (RED Phase)
- Create test file: `frontend/tests/accessibility/rss-settings.test.ts`
- Write 10+ accessibility test cases (see design doc Section 5.4)
- Run tests: `npm run test:a11y`
- Verify tests FAIL initially

#### Step 7: Add Accessibility Features (GREEN Phase)
- Add ARIA labels, roles, live regions
- Improve keyboard navigation
- Ensure color contrast
- Run tests: `npm run test:a11y`
- Verify tests PASS

#### Step 8: Refactor (BLUE Phase)
- Improve component structure
- Extract reusable hooks
- Add error boundaries
- Optimize performance (memoization, lazy loading)
- Run all tests: `npm run test && npm run test:e2e`
- Verify all tests still PASS

#### Step 9: Verify Coverage
```bash
npm run test -- --coverage

# Must show ≥ 85% coverage
```

#### Step 10: Run Linting & Type Checking
```bash
npm run lint
npm run type-check
```

#### Step 11: Run Accessibility Scan
```bash
npm run test:a11y

# Must show 0 critical violations
```

#### Step 12: Manual Testing
- [ ] Test on Chrome, Firefox, Safari
- [ ] Test on mobile (iOS Safari, Chrome Mobile)
- [ ] Test with keyboard only
- [ ] Test with screen reader (NVDA, VoiceOver)
- [ ] Test dark mode
- [ ] Test form validation
- [ ] Test all user flows

#### Step 13: Commit Code
```bash
git add .
git commit -m "Implement F036-Part3: Frontend RSS Feed Management UI

- Add RSS Settings page (/dashboard/podcasts/[id]/rss-settings)
- Add 7 RSS components (form, URL display, QR code, etc.)
- Add API client for RSS endpoints
- Add 45+ tests (15 E2E + 20 component + 10 a11y) with 85%+ coverage
- All tests passing, no accessibility errors
- Fully responsive and keyboard accessible"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### TypeScript/Frontend Standards
- **Type safety**: Use TypeScript strict mode
- **Component patterns**: Server components by default, client components when needed
- **State management**: Use React hooks (useState, useReducer)
- **Form handling**: Use react-hook-form with zod validation
- **API calls**: Use async/await with try/catch
- **Styling**: Use Tailwind CSS utility classes
- **Accessibility**: Follow WCAG 2.1 AA standards

**Example**:
```typescript
'use client';

import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';

const formSchema = z.object({
  itunesAuthor: z.string().max(255).optional(),
  itunesOwnerEmail: z.string().email().max(255).optional()
});

type FormData = z.infer<typeof formSchema>;

export function RSSSettingsForm({ initialConfig }: { initialConfig?: Partial<FormData> }) {
  const { register, handleSubmit, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(formSchema),
    defaultValues: initialConfig
  });

  const onSubmit = async (data: FormData) => {
    try {
      await updateRSSConfig(podcastId, data);
      toast.success('Configuration saved');
    } catch (error) {
      toast.error('Failed to save configuration');
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      {/* Form fields */}
    </form>
  );
}
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Hardcode values that should be config
- Skip accessibility features
- Ignore TypeScript errors (use `@ts-ignore`)
- Use inline styles (use Tailwind classes)
- Forget error handling (forms, API calls)
- Skip authorization checks on pages

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F036-Part3-implementation-report.md`

**Report Must Include**:
- What was implemented (summary)
- Files created/modified
- Components created (7 components)
- Test coverage achieved
- Accessibility compliance
- Any decisions made during implementation
- Any challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `frontend/app/dashboard/podcasts/[id]/rss-settings/page.tsx`
   - `frontend/components/rss/*.tsx` (7 components)
   - `frontend/lib/api/rss.ts`
   - All test files (45+ tests)

2. **Implementation Report**:
   - File: `docs/reports/F036-Part3-implementation-report.md`

3. **Verification Results**:
   - Test results: `npm run test -- --coverage` output (≥85% coverage)
   - E2E test results: `npm run test:e2e` output (all passing)
   - Accessibility test results: `npm run test:a11y` output (0 violations)
   - Linting results: `npm run lint` output (no errors)
   - Type check results: `npm run type-check` output (no errors)
   - Manual test results (browser testing, screen reader testing)

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate, 45+ tests)
✅ **Test coverage ≥ 85%**
✅ **No linting errors** (ESLint clean)
✅ **No type errors** (TypeScript strict mode clean)
✅ **No accessibility errors** (axe scan clean)
✅ **RSS Settings page works correctly**
✅ **All 7 components work correctly**
✅ **Form validation works**
✅ **Feed URL copy works**
✅ **QR code generates and downloads**
✅ **Fully keyboard accessible**
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

---

## Summary

**Your Task**: Implement F036-Part3 following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 85%+ test coverage (45+ tests)
- ✅ RSS Settings page + 7 components
- ✅ Form validation with zod
- ✅ Accessibility compliance (WCAG 2.1 AA)
- ✅ Security best practices (authorization)
- ✅ Implementation report

**Success = All tests pass + All checklists complete**

Good luck! 🚀

---

**Prompt End**
