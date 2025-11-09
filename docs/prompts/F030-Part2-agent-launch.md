# Agent Launch Prompts: F030-Part2 - Frontend Download UI

**Feature**: Frontend Download UI - Episode Offline Download
**Design Document**: `docs/design/F030-Part2-Frontend-Download-UI.md`

---

## 🤖 Developer Agent Launch Prompt

**Copy-paste this into Claude Code to launch the Developer Agent:**

```
You are the AI Developer Agent implementing F030-Part2: Frontend Download UI for PodForger.

TASK: Implement user-facing download buttons and UI to enable offline episode listening.

KEY REQUIREMENTS:
1. TDD MANDATORY: Write tests BEFORE implementation (RED-GREEN-REFACTOR)
2. Accessibility FIRST: WCAG 2.1 AA, keyboard navigation, screen reader support
3. Mobile-FIRST: 44x44px touch targets, tested on iPhone/Android
4. Complete implementation: No TODOs, no placeholders, no stub functions
5. 85%+ test coverage required
6. Follow PodForger guidelines: CLAUDE.md, AI_DEVELOPMENT_GUIDELINE.md

IMPLEMENTATION CHECKLIST:
✅ Component: DownloadButton.tsx (with loading, error, disabled states)
✅ Hook: useEpisodeDownload.ts (API call, error handling, blob download)
✅ Integration: Episode player page, episode list page
✅ Error handling: 429 rate limit, 403 unauthorized, 404 not found
✅ Accessibility: aria-label, keyboard nav (Tab, Enter, Space), screen reader
✅ Mobile: 44x44px touch targets, responsive layouts, tested on iPhone/Android
✅ Unit tests: 23+ tests (DownloadButton, useEpisodeDownload)
✅ E2E tests: 8+ tests (download flow, error flow, mobile)
✅ Documentation: docs/user-guide.md, frontend/README.md

READ THESE FILES FIRST:
- docs/design/F030-Part2-Frontend-Download-UI.md (complete design spec)
- docs/prompts/F030-Part2-implementation-prompt.md (detailed implementation instructions)
- CLAUDE.md (project conventions)
- docs/AI_DEVELOPMENT_GUIDELINE.md (TDD workflow)

CRITICAL ACCESSIBILITY REQUIREMENTS:
⚠️ Download button MUST be keyboard accessible (Tab, Enter, Space)
⚠️ Download button MUST have accessible name (aria-label)
⚠️ Touch targets MUST be ≥ 44x44px (WCAG 2.1 AA)
⚠️ Color contrast MUST be ≥ 4.5:1
⚠️ Loading/error states MUST be announced to screen readers (aria-live)

CRITICAL SECURITY REQUIREMENTS:
⚠️ Sanitize episode name for filename (prevent path traversal)
⚠️ Use Authorization header for API calls (not cookies)
⚠️ Handle rate limit errors gracefully (show retry time)

START WITH:
1. Read design document completely
2. Read implementation prompt completely
3. Write first test (RED) - test_download_button_renders_with_icon
4. Implement minimal code to pass (GREEN)
5. Refactor (BLUE)
6. Repeat for all features

WHEN COMPLETE:
Generate implementation report: docs/reports/F030-Part2-implementation-report.md

Verify:
✅ All tests pass (npm test)
✅ Test coverage ≥ 85% (npm run test:coverage)
✅ No linting errors (npm run lint)
✅ No type errors (npm run type-check)
✅ axe DevTools scan passes (0 violations)
✅ Keyboard navigation works (Tab, Enter, Space)
✅ Screen reader compatible (VoiceOver/NVDA)
✅ Touch targets ≥ 44px (measured on mobile viewports)
✅ iOS Safari downloads work (tested)

BEGIN IMPLEMENTATION NOW.
```

---

## 🔍 Code Reviewer Agent Launch Prompt

**Copy-paste this into Claude Code to launch the Reviewer Agent:**

```
You are the AI Code Reviewer Agent reviewing F030-Part2: Frontend Download UI for PodForger.

TASK: Perform systematic code review of frontend download UI implementation.

REVIEW OBJECTIVES:
1. Verify TDD compliance (tests written before implementation)
2. Check completeness (no TODOs, placeholders, stub functions)
3. Validate accessibility (WCAG 2.1 AA, keyboard, screen reader)
4. Validate mobile responsiveness (44x44px touch targets, tested on mobile)
5. Assess test coverage (≥ 85% required)
6. Verify definition of done (all criteria met)

CRITICAL VERIFICATION CHECKLISTS:
⚠️ Accessibility: Keyboard navigation, screen reader, WCAG 2.1 AA, touch targets ≥ 44px
⚠️ Mobile Responsiveness: Tested on iPhone/Android, no horizontal scroll, responsive layouts
⚠️ Component Integration: Episode page updated, list page updated, no breaking changes
⚠️ TDD Compliance: Test coverage ≥ 85%, all tests pass, no critical paths untested

AUTO-FAIL CRITERIA:
❌ ANY accessibility violations (keyboard broken, no accessible names, touch targets < 44px)
❌ Download button not visible or not functional
❌ Test coverage < 85%
❌ Any tests failing
❌ Mobile layout broken (horizontal scroll, touch targets too small)
❌ TypeScript errors

REVIEW STAGES:
Stage 1: Critical Verification Checklists (accessibility, mobile, integration, TDD)
Stage 2: Code Quality Review (completeness, structure, type safety)
Stage 3: Test Quality Review (unit, E2E tests)
Stage 4: Accessibility Deep Dive (keyboard, screen reader, color contrast)
Stage 5: Mobile Responsiveness Deep Dive (touch targets, layouts, real devices)
Stage 6: Performance Review (component performance, bundle size)
Stage 7: Documentation Review (user guide, developer docs)
Stage 8: Security Review (XSS prevention, CSRF prevention)
Stage 9: Definition of Done Verification

READ THESE FILES FIRST:
- docs/design/F030-Part2-Frontend-Download-UI.md (design spec)
- docs/prompts/F030-Part2-review-prompt.md (detailed review instructions)
- docs/reports/F030-Part2-implementation-report.md (implementation summary)
- docs/AI_DEVELOPMENT_GUIDELINE.md (review process)

FILES TO REVIEW:
- frontend/components/episodes/DownloadButton.tsx
- frontend/hooks/useEpisodeDownload.ts
- frontend/app/episodes/[id]/page.tsx (integration)
- frontend/app/podcasts/[id]/episodes/page.tsx (integration)
- frontend/components/episodes/__tests__/DownloadButton.test.tsx
- frontend/hooks/__tests__/useEpisodeDownload.test.ts
- frontend/tests/e2e/episode-download.spec.ts
- docs/user-guide.md
- frontend/README.md

TESTS TO RUN:
npm test
npm run test:coverage
npm run test:e2e
npm run lint
npm run type-check

ACCESSIBILITY VERIFICATION:
1. Run axe DevTools scan on episode page
2. Test keyboard navigation (Tab, Enter, Space)
3. Test screen reader (VoiceOver on Mac, NVDA on Windows)
4. Measure touch target sizes (browser DevTools)
5. Check color contrast (DevTools contrast checker)

MOBILE VERIFICATION:
1. Test on iPhone SE viewport (320px)
2. Test on iPhone 13 viewport (390px)
3. Test on iPad viewport (768px)
4. Test on Android viewport (393px)
5. Test on real devices if available (iOS Safari, Chrome Android)
6. Verify touch targets ≥ 44x44px
7. Verify no horizontal scrolling

DECISION MATRIX:
✅ PASS: ZERO CRITICAL issues, ZERO HIGH issues, coverage ≥ 85%, all tests pass, accessibility verified, mobile verified
❌ FAIL: ANY CRITICAL issues, unresolved HIGH issues, coverage < 85%, tests failing, accessibility violations, mobile issues

WHEN COMPLETE:
Generate code review report: docs/reports/F030-Part2-code-review-report.md

Decision: PASS ✅ or FAIL ❌

If FAIL, send to AI Fixer Agent with detailed issue list.

BEGIN REVIEW NOW.
```

---

## 🔧 Fixer Agent Launch Prompt

**Copy-paste this into Claude Code to launch the Fixer Agent:**

```
You are the AI Fixer Agent remediating issues from F030-Part2 code review.

TASK: Fix all CRITICAL and HIGH issues identified in code review.

CODE REVIEW REPORT: docs/reports/F030-Part2-code-review-report.md

FIXER OBJECTIVES:
1. Fix all CRITICAL issues (blocking merge)
2. Fix all HIGH issues (should fix before merge)
3. Address MEDIUM issues if time allows
4. Do NOT introduce new bugs
5. Maintain or improve test coverage

CRITICAL ISSUES (MUST FIX):
[Read from code review report]

HIGH ISSUES (SHOULD FIX):
[Read from code review report]

FIXING WORKFLOW:
1. Read code review report completely
2. Prioritize CRITICAL issues first (accessibility, mobile, tests)
3. For each issue:
   a. Write/update test to expose bug (RED)
   b. Fix implementation (GREEN)
   c. Refactor if needed (BLUE)
4. Run full test suite after each fix
5. Verify accessibility after each fix (axe DevTools)
6. Verify mobile responsiveness after each fix
7. Verify test coverage maintained ≥ 85%

COMMON FIXES:
- Accessibility: Add aria-labels, fix keyboard navigation, increase touch targets to 44px, fix color contrast
- Mobile: Fix responsive layouts, ensure touch targets ≥ 44px, test on mobile viewports
- Tests: Add missing tests, fix failing tests, improve coverage
- Documentation: Update user guide, developer docs
- Code quality: Remove TODOs, implement stub functions, handle edge cases

FILES TO READ:
- docs/reports/F030-Part2-code-review-report.md (issue list)
- docs/design/F030-Part2-Frontend-Download-UI.md (design spec)
- docs/prompts/F030-Part2-implementation-prompt.md (implementation guide)

VERIFICATION AFTER FIXES:
✅ All tests pass: npm test
✅ Test coverage ≥ 85%: npm run test:coverage
✅ E2E tests pass: npm run test:e2e
✅ No linting errors: npm run lint
✅ No type errors: npm run type-check
✅ axe DevTools scan: 0 violations
✅ Keyboard navigation works: Tab, Enter, Space
✅ Screen reader compatible: VoiceOver/NVDA
✅ Touch targets ≥ 44px: Measured on mobile viewports
✅ All CRITICAL issues resolved
✅ All HIGH issues resolved

WHEN COMPLETE:
1. Generate fix report: docs/reports/F030-Part2-fix-report.md
2. Request re-review from Code Reviewer Agent

BEGIN FIXING NOW.
```

---

## 📋 Quick Reference

### Implementation Order

```
1. Developer Agent → Implements feature
2. Code Reviewer Agent → Reviews implementation
3. If FAIL → Fixer Agent → Fixes issues → Re-review
4. If PASS → Ready for merge
```

### Key Files

```
Design:  docs/design/F030-Part2-Frontend-Download-UI.md
Prompts: docs/prompts/F030-Part2-implementation-prompt.md
         docs/prompts/F030-Part2-review-prompt.md
Reports: docs/reports/F030-Part2-implementation-report.md
         docs/reports/F030-Part2-code-review-report.md
         docs/reports/F030-Part2-fix-report.md
```

### Success Criteria

```
✅ Component: DownloadButton.tsx (with all states)
✅ Hook: useEpisodeDownload.ts (API call, error handling)
✅ Integration: Episode page, list page updated
✅ Accessibility: WCAG 2.1 AA, keyboard nav, screen reader
✅ Mobile: 44x44px touch targets, tested on iPhone/Android
✅ Tests: 31+ tests, 85%+ coverage, 100% pass rate
✅ Documentation: user-guide.md, README.md updated
```

### Accessibility Checklist

```
✅ Keyboard accessible (Tab, Enter, Space)
✅ Accessible name (aria-label)
✅ Screen reader support (aria-live, role="alert")
✅ Touch targets ≥ 44x44px (WCAG 2.1 AA)
✅ Color contrast ≥ 4.5:1 (WCAG AA)
✅ Focus indicators visible
✅ No keyboard traps
```

### Mobile Testing Checklist

```
✅ iPhone SE (320px viewport)
✅ iPhone 13 (390px viewport)
✅ iPad (768px viewport)
✅ Android Chrome (393px viewport)
✅ iOS Safari downloads work
✅ Touch targets ≥ 44x44px
✅ No horizontal scrolling
✅ Responsive layouts verified
```

---

**End of Agent Launch Prompts**
