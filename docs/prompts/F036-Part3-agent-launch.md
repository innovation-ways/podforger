# Agent Launch Prompts: F036-Part3 - Frontend RSS Feed Management UI

**Feature ID**: F036-Part3
**Design Document**: `docs/design/F036-Part3-Frontend-RSS-UI.md`
**Created**: 2025-11-09

---

## Overview

This document contains the **copy-paste prompts** to launch each AI agent in sequence for implementing feature F036-Part3.

**Workflow**:
1. Launch **Developer Agent** → Implements feature → Generates implementation report
2. Launch **Code Reviewer Agent** → Reviews code → Generates review report (PASS/FAIL)
3. If FAIL: Launch **Fixer Agent** → Fixes issues → Return to step 2

---

## Agent 1: Developer Agent

### Purpose
Implement the Frontend RSS Feed Management UI following TDD (Test-Driven Development) and PodForger coding guidelines.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F036-Part3.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F036-Part3-Frontend-RSS-UI.md
2. Implementation Prompt: docs/prompts/F036-Part3-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Part 2 Design: docs/design/F036-Part2-RSS-Generation-API.md

YOUR MISSION:
Implement the Frontend RSS Feed Management UI described in the design document following strict Test-Driven Development (TDD):
- Write tests FIRST (RED phase)
- Write minimal code to pass (GREEN phase)
- Refactor for quality (BLUE phase)

CRITICAL REQUIREMENTS (auto-fail if missing):
✅ Create RSS Settings page (/dashboard/podcasts/[id]/rss-settings)
✅ Create 7 components (RSSSettingsForm, FeedURLDisplay, FeedQRCode, etc.)
✅ Create API client (lib/api/rss.ts)
✅ Form validation with zod
✅ Authorization checks (podcast ownership)
✅ Copy-to-clipboard functionality
✅ QR code generation and download
✅ Feed validation UI
✅ Accessibility compliance (WCAG 2.1 AA)
✅ Achieve 85%+ test coverage (45+ tests total)
✅ All tests must pass (100% pass rate)
✅ No linting errors (ESLint)
✅ No type errors (TypeScript strict)
✅ No accessibility errors (axe scan clean)

WORKFLOW:
1. Create feature branch: git checkout -b feature/F036-part3-frontend-rss-ui
2. Write E2E tests (RED phase) - tests should FAIL initially
3. Create RSS Settings page (GREEN phase) - tests now PASS
4. Write component tests (RED phase) - tests should FAIL
5. Create components (GREEN phase) - tests now PASS
6. Write accessibility tests (RED phase) - tests should FAIL
7. Add accessibility features (GREEN phase) - tests now PASS
8. Refactor (BLUE phase) - tests still PASS
9. Verify coverage: npm run test -- --coverage (must be ≥85%)
10. Run linting: npm run lint && npm run type-check
11. Run accessibility scan: npm run test:a11y (must be 0 violations)
12. Manual testing (browsers, mobile, keyboard, screen reader)
13. Commit changes with descriptive message
14. Generate implementation report: docs/reports/F036-Part3-implementation-report.md

DELIVERABLES:
- Working code with 85%+ test coverage (45+ tests)
- All tests passing (100% pass rate)
- RSS Settings page working correctly
- 7 components working correctly
- Fully accessible (WCAG 2.1 AA)
- Implementation report

PAGE TO CREATE:
- frontend/app/dashboard/podcasts/[id]/rss-settings/page.tsx
  - Server component
  - Authorization check (podcast ownership)
  - Loads RSS config from API
  - Renders RSSSettingsContent

COMPONENTS TO CREATE (7):
1. RSSSettingsForm.tsx
   - iTunes metadata form (author, category, email, etc.)
   - Form validation with zod
   - Saves to PATCH /api/v1/podcasts/{id}/rss-config

2. FeedURLDisplay.tsx
   - Displays feed URL
   - Copy-to-clipboard button
   - Success message on copy

3. FeedQRCode.tsx
   - Generates QR code for feed URL
   - Download QR code button

4. AddToPodcastAppButtons.tsx
   - "Add to Apple Podcasts" button
   - "Add to Pocket Casts" button
   - "Add to Overcast" button
   - Correct URLs with feed parameter

5. FeedValidation.tsx
   - "Validate Feed" button
   - Calls POST /api/v1/podcasts/{id}/rss-config/validate
   - Displays errors and warnings

6. FeedPreview.tsx
   - "Preview Feed" button
   - Fetches GET /api/v1/public/podcasts/{id}/feed
   - Displays RSS XML in code block

7. RSSSettingsContent.tsx (or similar wrapper)
   - Client component wrapper
   - Combines all components

API CLIENT TO CREATE:
- frontend/lib/api/rss.ts
  - getRSSConfig(podcastId)
  - updateRSSConfig(podcastId, data)
  - validateFeed(podcastId)
  - getFeedXML(podcastId)

TEST FILES TO CREATE (45+ tests total):
1. frontend/tests/e2e/rss-settings.spec.ts (15+ E2E tests)
   - Page navigation, authentication, authorization
   - Form interactions, save, validation
   - Feed URL copy, QR code download
   - "Add to Podcast App" buttons
   - Feed validation, feed preview

2. frontend/tests/components/RSSSettings.test.tsx (20+ component tests)
   - Component rendering
   - Form validation
   - API calls
   - User interactions

3. frontend/tests/accessibility/rss-settings.test.ts (10+ a11y tests)
   - Keyboard navigation
   - Screen reader labels
   - Error announcements
   - Color contrast
   - Focus management

ACCESSIBILITY REQUIREMENTS (WCAG 2.1 AA):
- All form inputs have labels
- Error messages announced to screen readers
- Keyboard navigation works (tab order logical)
- Focus management on modals
- Color contrast ≥ 4.5:1
- Buttons have descriptive aria-labels
- Form validation errors accessible

DO NOT:
❌ Skip tests
❌ Write implementation before tests
❌ Leave TODO comments
❌ Ignore TypeScript errors (use @ts-ignore)
❌ Skip accessibility features
❌ Commit broken code
❌ Skip authorization checks

Start by reading the design document completely, then begin TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F036-Part3-implementation-report.md`
- All tests passing (45+ tests, 85%+ coverage)
- Accessibility compliant (0 violations)
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F036-Part3.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F036-Part3-Frontend-RSS-UI.md
2. Implementation Report: docs/reports/F036-Part3-implementation-report.md
3. Review Prompt: docs/prompts/F036-Part3-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and PodForger quality standards. Generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):
1. Database Changes Verification ⚠️ CRITICAL
   - N/A for Part 3 (no database changes, frontend-only)

2. Frontend-Backend Alignment ⚠️ CRITICAL
   - Verify RSS Settings page exists
   - Verify all 7 components exist
   - Verify API client exists
   - Test page loads correctly
   - Verify API calls match Part 2 endpoints
   - Test form save, validation, copy URL, QR code

3. TDD Compliance ⚠️ CRITICAL
   - Run tests: npm run test && npm run test:e2e (must show 100% pass rate)
   - Check coverage: npm run test -- --coverage (must be ≥85%)
   - Verify 45+ tests exist (15 E2E + 20 component + 10 a11y)
   - Verify tests cover happy path + error cases + accessibility

4. Security & Accessibility Review ⚠️ HIGH
   - Verify authorization checks (podcast ownership)
   - Verify input validation (email, field lengths)
   - Run accessibility scan: npm run test:a11y (must be 0 critical violations)
   - Check keyboard navigation, screen reader labels
   - Verify color contrast ≥ 4.5:1
   - Check for XSS vulnerabilities

5. Code Quality Review 📊 MEDIUM
   - Run linting: npm run lint && npm run type-check
   - Check component structure
   - Verify Tailwind CSS usage
   - Check responsive design

6. Performance Review 📊 MEDIUM
   - Check Lighthouse score (≥ 80)
   - Verify page load time (< 2s)
   - Check for lazy loading, memoization, debouncing

SEVERITY LEVELS:
🔴 CRITICAL: Security (no auth), accessibility violations, broken tests → MUST FIX
🟠 HIGH: Missing components, no validation, performance issues → SHOULD FIX
🟡 MEDIUM: Code style, minor improvements → CAN DEFER
⚪ LOW: Suggestions only → NICE TO HAVE

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

DELIVERABLES:
Generate code review report at: docs/reports/F036-Part3-code-review-report.md

The report must include:
- Review summary (all 6 stages)
- Issues found (categorized by severity: CRITICAL, HIGH, MEDIUM, LOW)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage (must be ≥85%)
- Accessibility scan results (violations count)
- Performance metrics (Lighthouse score, load time)
- Next steps (merge if PASS, fix if FAIL)

Start by reading the design document and implementation report, then proceed with systematic review.
```

### Expected Output
- File created: `docs/reports/F036-Part3-code-review-report.md`
- Decision: PASS or FAIL
- If PASS: Code ready for merge, Feature F036 complete!
- If FAIL: Launch Fixer Agent (see below)

---

## Agent 3: Fixer Agent (Launch Only If Review FAILED)

### Purpose
Fix all CRITICAL and HIGH issues identified in code review report.

### When to Launch
**ONLY launch if Code Reviewer Agent returned FAIL status.**

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F036-Part3.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/F036-Part3-Frontend-RSS-UI.md
2. Implementation Report: docs/reports/F036-Part3-implementation-report.md
3. Code Review Report: docs/reports/F036-Part3-code-review-report.md (FAILED status)
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

SITUATION:
The code review for feature F036-Part3 has FAILED. The code review report contains a list of CRITICAL and HIGH severity issues that MUST be fixed before the code can be merged.

YOUR MISSION:
Fix all CRITICAL and HIGH issues identified in the code review report while maintaining test coverage and code quality.

WORKFLOW:
1. Read the code review report completely
2. Identify all CRITICAL issues (🔴)
3. Identify all HIGH issues (🟠)
4. For each issue:
   a. Understand what's wrong
   b. Fix the issue following TDD (write test if needed, then fix)
   c. Verify the fix works
   d. Document what you changed

5. After all fixes:
   - Run all tests: npm run test && npm run test:e2e (must pass 100%)
   - Check coverage: npm run test -- --coverage (must be ≥85%)
   - Run linting: npm run lint && npm run type-check
   - Run accessibility scan: npm run test:a11y (must be 0 violations)
   - Verify all checklists now pass

6. Commit fixes with descriptive message
7. Update implementation report with fixes made

COMMON CRITICAL FIXES:
- Missing RSS Settings page → Create page
- Missing components → Create components
- No authorization check → Add ownership verification
- Accessibility violations → Fix labels, keyboard nav, aria-labels
- Test coverage < 85% → Add missing tests
- Tests failing → Fix broken tests
- API endpoints don't match Part 2 → Fix URLs

COMMON HIGH FIXES:
- No input validation → Add zod validation
- Missing accessibility features → Add screen reader support
- No error handling → Add try/catch, error messages
- Performance issues → Add lazy loading, memoization

DO NOT:
❌ Skip any CRITICAL or HIGH issues
❌ Break existing tests while fixing
❌ Reduce test coverage
❌ Introduce new issues
❌ Leave TODO comments

AFTER FIXING:
Request a NEW code review by launching Code Reviewer Agent again (return to Agent 2).

Start by carefully reviewing all CRITICAL and HIGH issues, then fix them one by one.
```

### Expected Output
- All CRITICAL issues fixed
- All HIGH issues fixed
- Tests still passing (100%)
- Coverage still ≥85%
- Accessibility violations resolved
- Ready for re-review

### Next Step After Fixing
**Return to Agent 2** (Code Reviewer) to re-review the code with fixes applied.

---

## Workflow Summary

```
┌──────────────────────────┐
│ 1. Launch Developer      │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Code Implemented         │
│ - Page + 7 components    │
│ - 45+ tests (85%+ cov)   │
│ - Accessibility compliant│
│ Report Generated         │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ 2. Launch Code Reviewer  │
│    Agent                 │
└─────────┬────────────────┘
          │
          ▼
┌──────────────────────────┐
│ Review Report Generated  │
│ Decision: PASS or FAIL?  │
└─────────┬────────────────┘
          │
    ┌─────┴─────┐
    │           │
    ▼           ▼
  PASS        FAIL
    │           │
    │           ▼
    │     ┌──────────────────────────┐
    │     │ 3. Launch Fixer Agent    │
    │     └─────────┬────────────────┘
    │               │
    │               ▼
    │         Fix Issues
    │               │
    │               └──────────┐
    │                          │
    ▼                          ▼
  MERGE              Return to Step 2
  ✅ F036            (Re-review)
  COMPLETE!
```

---

## Checklist for Feature Implementation

Use this checklist to track progress:

- [ ] Step 1: Design document created (`docs/design/F036-Part3-Frontend-RSS-UI.md`)
- [ ] Step 2: Implementation prompt created (`docs/prompts/F036-Part3-implementation-prompt.md`)
- [ ] Step 3: Review prompt created (`docs/prompts/F036-Part3-review-prompt.md`)
- [ ] Step 4: Agent launch prompts created (`docs/prompts/F036-Part3-agent-launch.md` - this file)
- [ ] Step 5: Launched Developer Agent
- [ ] Step 6: Implementation completed
- [ ] Step 7: Implementation report generated (`docs/reports/F036-Part3-implementation-report.md`)
- [ ] Step 8: Launched Code Reviewer Agent
- [ ] Step 9: Code review report generated (`docs/reports/F036-Part3-code-review-report.md`)
- [ ] Step 10a: If PASSED - Ready for merge ✅
- [ ] Step 10b: If FAILED - Launched Fixer Agent
- [ ] Step 11: Issues fixed, re-review completed
- [ ] Step 12: Final PASS, ready for merge ✅
- [ ] Step 13: Feature F036 complete! 🎉

---

## Notes

**Important Reminders**:
1. Always read design document COMPLETELY before starting
2. Follow TDD strictly (tests before code)
3. Check all critical verification points:
   - RSS Settings page + 7 components working
   - 45+ tests with 85%+ coverage
   - Authorization checks on page
   - Accessibility compliant (0 violations)
   - Form validation working
   - Feed URL copy, QR code, validation working
4. Achieve 85%+ test coverage
5. Fix all CRITICAL and HIGH issues before merging

**Success Criteria**:
✅ All tests passing (45+ tests, 100% pass rate)
✅ Coverage ≥ 85%
✅ No CRITICAL or HIGH review issues
✅ RSS Settings page working correctly
✅ All 7 components working
✅ Accessibility compliant (WCAG 2.1 AA)
✅ Code review report shows PASS

**Part 3 Deliverables**:
- `frontend/app/dashboard/podcasts/[id]/rss-settings/page.tsx`
- `frontend/components/rss/*.tsx` (7 components)
- `frontend/lib/api/rss.ts`
- 45+ tests (3 test files)

**Feature F036 Complete**: All 3 parts done!
- ✅ Part 1: Database Schema & Metadata Service
- ✅ Part 2: RSS Generation Service & API Endpoints
- ✅ Part 3: Frontend RSS Feed Management UI

---

**Document End**
