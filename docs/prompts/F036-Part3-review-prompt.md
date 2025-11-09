# Code Review Prompt: F036-Part3 - Frontend RSS Feed Management UI

**Feature ID**: F036-Part3
**Design Document**: `docs/design/F036-Part3-Frontend-RSS-UI.md`
**Implementation Report**: `docs/reports/F036-Part3-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Code Reviewer Agent** tasked with reviewing the implementation of:

**Feature**: RSS Feed Generation per Podcast - Part 3: Frontend RSS Feed Management UI
**Design Document**: `docs/design/F036-Part3-Frontend-RSS-UI.md`

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read these documents completely:

**Required Reading**:
- [ ] Design document: `docs/design/F036-Part3-Frontend-RSS-UI.md`
- [ ] Implementation report: `docs/reports/F036-Part3-implementation-report.md`
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (review standards)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] Part 2 design: `docs/design/F036-Part2-RSS-Generation-API.md`

**Understand**:
- What was supposed to be implemented?
- What was actually implemented (per implementation report)?
- What are the critical verification points?
- What are the acceptance criteria?

---

### 2. Review Process

You will review the code in **6 stages**, each with specific checklists and verification steps:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL (N/A for Part 3)
Stage 2: Frontend-Backend Alignment ⚠️ CRITICAL
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security & Accessibility Review ⚠️ HIGH
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 MEDIUM
```

For each stage, you will:
1. Run verification commands
2. Check against checklists
3. Document findings with severity levels
4. Make PASS/FAIL determination

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL

### 1.1 Check If Database Changes Were Expected

**Question**: Does the design document (Section 2) indicate database schema changes?

- [ ] **YES** - Database changes expected → Proceed with verification below
- [X] **NO** - No database changes expected → Skip to Stage 2

**Note**: Design doc Section 2 states "No new tables required" and "No table modifications required". Part 3 is frontend-only.

---

### Stage 1 Summary

**Database Changes Review Result**: [X] N/A  [ ] PASS  [ ] FAIL

**Reason**: Part 3 is frontend-only. Uses existing API endpoints from Part 2.

---

## Stage 2: Frontend-Backend Alignment Verification ⚠️ CRITICAL

### 2.1 Frontend Files Verification

**Commands to Run**:
```bash
# Check RSS Settings page exists
ls -la frontend/app/dashboard/podcasts/\[id\]/rss-settings/page.tsx

# Check all components exist
ls -la frontend/components/rss/

# Check API client exists
ls -la frontend/lib/api/rss.ts
```

**Checklist**:
- [ ] RSS Settings page exists
- [ ] All 7 components created:
  - RSSSettingsForm.tsx
  - FeedURLDisplay.tsx
  - FeedQRCode.tsx
  - AddToPodcastAppButtons.tsx
  - FeedValidation.tsx
  - FeedPreview.tsx
  - RSSSettingsContent.tsx (or similar wrapper)
- [ ] API client file exists

**Critical Issues** (FAIL if any found):
- ❌ **RSS Settings page does not exist**
- ❌ **Missing components (< 7 components created)**
- ❌ **API client file does not exist**

---

### 2.2 API Integration Verification

**Commands to Run**:
```bash
# Check API calls in code
grep -r "getRSSConfig\|updateRSSConfig\|validateFeed" frontend/lib/api/rss.ts frontend/components/rss/

# Check API endpoints match Part 2
grep -r "/api/v1/podcasts.*rss" frontend/
```

**Expected API Calls**:
- GET /api/v1/podcasts/{podcast_id}/rss-config
- PATCH /api/v1/podcasts/{podcast_id}/rss-config
- POST /api/v1/podcasts/{podcast_id}/rss-config/validate
- GET /api/v1/public/podcasts/{podcast_id}/feed

**Checklist**:
- [ ] API client calls all 4 endpoints
- [ ] Endpoint URLs match Part 2 specification
- [ ] Request headers include Authorization when needed
- [ ] Request bodies match Part 2 schemas (camelCase)
- [ ] Response handling matches Part 2 schemas
- [ ] Error handling present for API failures

**Critical Issues** (FAIL if any found):
- ❌ **API endpoint URLs don't match Part 2**
- ❌ **Missing Authorization header on authenticated endpoints**
- ❌ **Request/response schema mismatch**

---

### 2.3 Manual Page Testing

**Commands to Run**:
```bash
# Start dev server
cd frontend
npm run dev

# Navigate to page in browser
# http://localhost:3000/dashboard/podcasts/1/rss-settings
```

**Checklist**:
- [ ] Page loads without errors
- [ ] Form displays current RSS config
- [ ] Feed URL displays correctly
- [ ] QR code renders
- [ ] "Add to Podcast App" buttons present
- [ ] Form save works (calls API)
- [ ] Feed validation works (calls API)

**Critical Issues** (FAIL if any found):
- ❌ **Page crashes on load**
- ❌ **Form doesn't save data**
- ❌ **API calls failing**

---

### Stage 2 Summary

**Frontend-Backend Alignment Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Components Verified**: ___ / 7

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Existence Verification

**Commands to Run**:
```bash
# Find all test files for RSS UI
find frontend/tests -name "*rss*.spec.ts" -o -name "*rss*.test.tsx" -o -name "*rss-settings*.test.ts"

# Count test cases
npm run test -- --listTests | grep -i rss
```

**Expected Test Files**:
- `frontend/tests/e2e/rss-settings.spec.ts` (15+ E2E tests)
- `frontend/tests/components/RSSSettings.test.tsx` (20+ component tests)
- `frontend/tests/accessibility/rss-settings.test.ts` (10+ a11y tests)

**Checklist**:
- [ ] All 3 test files exist
- [ ] E2E tests exist (15+ tests)
- [ ] Component tests exist (20+ tests)
- [ ] Accessibility tests exist (10+ tests)
- [ ] Tests cover happy path
- [ ] Tests cover error cases
- [ ] Tests cover edge cases
- [ ] Tests cover accessibility
- [ ] Tests cover authorization

**Critical Issues** (FAIL if any found):
- ❌ **No tests exist for implemented code**
- ❌ **Missing test files (< 3 files created)**
- ❌ **No accessibility tests**

---

### 3.2 Test Execution Verification

**Commands to Run**:
```bash
# Run E2E tests
cd frontend
npm run test:e2e

# Run component tests
npm run test

# Run accessibility tests
npm run test:a11y

# Check for skipped tests
npm run test -- --listTests | grep -i skip
```

**Checklist**:
- [ ] All E2E tests pass (100% pass rate)
- [ ] All component tests pass (100% pass rate)
- [ ] All accessibility tests pass (100% pass rate)
- [ ] No skipped tests (unless explicitly justified)
- [ ] No test failures
- [ ] Tests execute in reasonable time

**Critical Issues** (FAIL if any found):
- ❌ **Any tests failing**
- ❌ **Tests skipped without justification**

---

### 3.3 Test Coverage Verification

**Commands to Run**:
```bash
# Run coverage analysis
cd frontend
npm run test -- --coverage

# Check overall coverage percentage
npm run test -- --coverage --coverageReporters=text | grep "Statements"
```

**Checklist**:
- [ ] Overall test coverage ≥ 85%
- [ ] Component coverage ≥ 85%
- [ ] Page coverage ≥ 85%
- [ ] API client coverage ≥ 85%
- [ ] Critical paths covered (form save, validation, copy URL)
- [ ] Error handling covered
- [ ] Edge cases covered

**Coverage Analysis**:
Record coverage percentages:
- **Overall Coverage**: ____%
- **Components Coverage**: ____%
- **Pages Coverage**: ____%
- **API Client Coverage**: ____%
- **Uncovered Lines**: [List files with uncovered lines]

**Critical Issues** (FAIL if any found):
- ❌ **Test coverage < 85%**
- ❌ **Critical components not tested**

---

### 3.4 Test Quality Review

**Expected Test Cases** (from design doc Sections 5.2-5.4):

**E2E Tests** (15+):
- [ ] test_rss_settings_page_accessible_from_dashboard
- [ ] test_page_requires_authentication
- [ ] test_page_requires_podcast_ownership
- [ ] test_itunes_metadata_form_displays_current_config
- [ ] test_itunes_metadata_form_saves_changes
- [ ] test_feed_url_displays_correctly
- [ ] test_copy_feed_url_to_clipboard_works
- [ ] test_qr_code_displays
- [ ] test_add_to_apple_podcasts_button_generates_correct_url
- [ ] test_feed_validation_displays_errors

**Component Tests** (20+):
- [ ] test_rss_settings_form_renders
- [ ] test_form_loads_current_config
- [ ] test_form_validates_email_format
- [ ] test_feed_url_display_copies_to_clipboard
- [ ] test_qr_code_generates
- [ ] test_validation_calls_api

**Accessibility Tests** (10+):
- [ ] test_keyboard_navigation_works
- [ ] test_screen_reader_labels_present
- [ ] test_error_messages_announced
- [ ] test_color_contrast_meets_wcag_aa

---

### Stage 3 Summary

**TDD Compliance Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**Test Coverage**: ____%

**Total Tests**: ___ (target: 45+)

---

## Stage 4: Security & Accessibility Review ⚠️ HIGH

### 4.1 Authorization Checks

**Manual Review**: Check page authorization

**Commands to Run**:
```bash
# Check authorization implementation
grep -rn "getServerSession\|redirect.*403\|userId" frontend/app/dashboard/podcasts/\[id\]/rss-settings/
```

**Checklist**:
- [ ] Page checks user authentication
- [ ] Page verifies podcast ownership
- [ ] Unauthorized users redirected to login or 403
- [ ] Authorization check on server-side (not just client)

**Critical Issues** (FAIL if any found):
- ❌ **No authorization check**
- ❌ **Authorization only on client (bypassable)**
- ❌ **Any user can access any podcast's settings**

---

### 4.2 Input Validation

**Manual Review**: Check form validation

**Commands to Run**:
```bash
# Check validation schema
grep -rn "zod\|yup\|validator" frontend/components/rss/RSSSettingsForm.tsx
```

**Checklist**:
- [ ] Email validation (RFC 5322 format)
- [ ] String length validation (max 255 chars)
- [ ] Special character filtering in keywords
- [ ] Form validation before API submission
- [ ] Server-side validation (Part 2 API)

**High Issues** (should fix):
- 🟠 **No client-side validation (poor UX)**
- 🟠 **Email not validated**

---

### 4.3 Accessibility Compliance

**Commands to Run**:
```bash
# Run axe accessibility scan
npm run test:a11y

# Check for accessibility attributes
grep -rn "aria-\|role=" frontend/components/rss/
```

**Checklist**:
- [ ] Axe scan shows 0 critical violations
- [ ] All form inputs have labels
- [ ] Error messages have role="alert" or live region
- [ ] Buttons have descriptive aria-labels
- [ ] Keyboard navigation works (tab order logical)
- [ ] Focus management on modals
- [ ] Color contrast ≥ 4.5:1 (WCAG AA)
- [ ] Success/error messages announced to screen readers

**Critical Issues** (FAIL if any found):
- ❌ **Axe scan shows critical violations**
- ❌ **Form inputs without labels**
- ❌ **Keyboard navigation broken**

**High Issues** (should fix):
- 🟠 **Color contrast < 4.5:1**
- 🟠 **Screen reader announcements missing**

---

### 4.4 XSS Prevention

**Manual Review**: Check user input handling

**Commands to Run**:
```bash
# Check for dangerouslySetInnerHTML
grep -rn "dangerouslySetInnerHTML" frontend/components/rss/

# Check for unescaped HTML
grep -rn "innerHTML" frontend/components/rss/
```

**Checklist**:
- [ ] No `dangerouslySetInnerHTML` with user input
- [ ] React escapes output by default (using {})
- [ ] No `innerHTML` with user data

**Critical Issues** (FAIL if any found):
- ❌ **XSS vulnerability found**
- ❌ **User input rendered without escaping**

---

### Stage 4 Summary

**Security & Accessibility Review Result**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any critical issues]

**High Issues Found**: [List any high issues]

**Accessibility Violations**: ___

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Linting

**Commands to Run**:
```bash
# Run ESLint
cd frontend
npm run lint

# Run TypeScript type checking
npm run type-check
```

**Checklist**:
- [ ] ESLint passes (no errors)
- [ ] TypeScript check passes (no errors)
- [ ] Code follows Next.js conventions
- [ ] Type safety enforced (no `any` types)
- [ ] Imports organized correctly

**Medium Issues** (can defer):
- 🟡 **Linting errors found**
- 🟡 **TypeScript errors (using `any`)

---

### 5.2 Component Structure

**Manual Review**: Examine component organization

**Checklist**:
- [ ] Components in components/rss/ directory
- [ ] Server components vs client components used appropriately
- [ ] Components are small and focused
- [ ] No code duplication
- [ ] Clear naming conventions
- [ ] Proper use of React hooks

**Medium Issues** (can defer):
- 🟡 **Code duplication found**
- 🟡 **Components too large**

---

### 5.3 Styling

**Manual Review**: Check Tailwind usage

**Checklist**:
- [ ] Uses Tailwind utility classes
- [ ] Responsive design (mobile, tablet, desktop)
- [ ] Dark mode supported
- [ ] No inline styles
- [ ] Consistent spacing/sizing

**Medium Issues** (can defer):
- 🟡 **Inline styles found**
- 🟡 **Not responsive on mobile**

---

### Stage 5 Summary

**Code Quality Review Result**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Medium Issues Found**: [List any medium issues]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Page Load Performance

**Commands to Run**:
```bash
# Run Lighthouse audit
# Open page in Chrome DevTools
# Run Lighthouse for Performance, Accessibility, Best Practices

# Check bundle size
npm run build
```

**Checklist**:
- [ ] Lighthouse Performance score ≥ 80
- [ ] Page load time < 2 seconds
- [ ] First Contentful Paint < 1.5s
- [ ] No unnecessary re-renders
- [ ] Images optimized (if any)

**High Issues** (should fix):
- 🟠 **Page load time > 3 seconds**
- 🟠 **Lighthouse score < 60**

**Medium Issues** (can defer):
- 🟡 **Bundle size could be smaller**

---

### 6.2 Code Optimization

**Manual Review**: Check optimization techniques

**Checklist**:
- [ ] Lazy loading for QR code library
- [ ] Memoization for expensive computations
- [ ] Debouncing for form auto-save
- [ ] No unnecessary API calls

**Medium Issues** (can defer):
- 🟡 **No lazy loading**
- 🟡 **No debouncing on form**

---

### Stage 6 Summary

**Performance Review Result**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Performance Issues Found**: [List any performance issues]

---

## Final Review Decision

### Review Summary

**Stage 1: Database Changes**: [X] N/A  [ ] PASS  [ ] FAIL

**Stage 2: Frontend-Backend Alignment**: [ ] PASS  [ ] FAIL

**Stage 3: TDD Compliance**: [ ] PASS  [ ] FAIL

**Stage 4: Security & Accessibility**: [ ] PASS  [ ] FAIL

**Stage 5: Code Quality**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Stage 6: Performance**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

---

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [Issue description]

**HIGH Issues** (should fix before merge):
1. [Issue description]

**MEDIUM Issues** (can defer to follow-up):
1. [Issue description]

**LOW Issues** (nice to have):
1. [Issue description]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL issues + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL]

---

## Output: Code Review Report

Generate a comprehensive code review report:

**File**: `docs/reports/F036-Part3-code-review-report.md`

**Report Must Include**:
- Review summary (all 6 stages)
- Issues found (categorized by severity)
- PASS/FAIL decision
- Recommendations for next steps
- Verification commands used
- Test coverage results (percentage)
- Accessibility scan results
- Performance metrics

---

## If Review FAILS

If the review results in **FAIL**, the next step is:

1. **Launch Fixer Agent** to resolve CRITICAL and HIGH issues
2. **Provide Code Review Report** to Fixer Agent
3. **Re-run Code Review** after fixes are applied

**Fixer Agent Launch Prompt**: See `docs/prompts/F036-Part3-agent-launch.md` (Agent 3)

---

## If Review PASSES

If the review results in **PASS**:

1. **Generate Final Code Review Report** with PASS status
2. **Code is ready for merge** (pending human approval if needed)
3. **Feature F036 complete** (all 3 parts done!)

---

**Review Prompt End**
