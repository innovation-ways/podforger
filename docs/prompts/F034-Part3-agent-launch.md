# Agent Launch Prompts: F034-Part3 - Frontend Search UI & E2E Tests

**Feature ID**: F034-Part3
**Design Document**: `docs/design/F034-Part3-Frontend-UI-E2E.md`
**Created**: 2025-11-09

---

## Overview

Launch AI agents for implementing F034-Part3: Frontend Search UI & E2E Tests.

**Prerequisites**: F034-Part1 and F034-Part2 must be complete.

---

## Agent 1: Developer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing F034-Part3: Frontend Search UI & E2E Tests.

READ THESE DOCUMENTS:
1. docs/design/F034-Part3-Frontend-UI-E2E.md
2. docs/prompts/F034-Part3-implementation-prompt.md
3. CLAUDE.md
4. docs/AI_DEVELOPMENT_GUIDELINE.md

PREREQUISITES CHECK:
□ F034-Part1 complete (SearchService exists)
□ F034-Part2 complete (API endpoints work: curl /api/v1/search?q=test)

MISSION:
Implement search UI with autocomplete, filters, highlighting, and comprehensive E2E tests.

CRITICAL REQUIREMENTS:
✅ Create 7 components:
   - SearchBar (autocomplete, keyboard nav)
   - SearchFilters (type, podcast, sort)
   - SearchResults (pagination, loading, empty)
   - SearchResultItem (type-specific, highlighting)
   - SearchEmptyState
   - SearchLoadingState
✅ Create /search page route
✅ Implement autocomplete (debounced 300ms)
✅ Implement highlighting (DOMPurify sanitization)
✅ Add keyboard navigation (WCAG 2.1 AA)
✅ Make mobile responsive (375px+)
✅ Write 30+ tests (20 unit, 10 E2E)
✅ Achieve 80%+ coverage
✅ Lighthouse score > 90

DELIVERABLES:
1. Components: SearchBar.tsx, SearchFilters.tsx, SearchResults.tsx, etc. (7 files)
2. Page: app/search/page.tsx
3. API client: lib/api/search.ts
4. Hook: hooks/useSearch.ts
5. Types: types/search.ts
6. Unit tests: __tests__/search/*.test.tsx (20+ tests)
7. E2E tests: e2e/search.spec.ts (10+ tests)
8. Report: docs/reports/F034-Part3-implementation-report.md

WORKFLOW:
1. Create branch: feature/F034-part3-frontend-ui-e2e
2. Write tests (RED) - Unit + E2E
3. Implement components (GREEN)
4. Refactor for performance, a11y (REFACTOR)
5. Run tests: npm test && npm run test:e2e
6. Check coverage: npm test -- --coverage (≥80%)
7. Run Lighthouse: npm run lighthouse (≥90)
8. Commit
9. Generate report

VERIFICATION:
□ All 7 components render
□ /search page accessible
□ Autocomplete shows suggestions
□ Highlighting works (<mark> tags)
□ Keyboard navigation works
□ Mobile responsive (test 375px)
□ 30+ tests pass
□ 80%+ coverage
□ Lighthouse ≥ 90
□ Accessibility ≥ 90 (WCAG 2.1 AA)

Start by reading the design document, then begin TDD implementation.
```

---

## Agent 2: Code Reviewer Agent

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing F034-Part3: Frontend Search UI & E2E Tests.

READ THESE DOCUMENTS:
1. docs/design/F034-Part3-Frontend-UI-E2E.md
2. docs/reports/F034-Part3-implementation-report.md
3. docs/prompts/F034-Part3-review-prompt.md
4. docs/AI_DEVELOPMENT_GUIDELINE.md

MISSION:
Review frontend search UI implementation, generate PASS/FAIL report.

REVIEW STAGES:
1. Component Existence ⚠️ CRITICAL
   - Check all 7 components exist
   - Check /search page exists
   - Check API client exists

2. TDD Compliance ⚠️ CRITICAL
   - Run: npm test -- search
   - Run: npm run test:e2e -- search.spec.ts
   - Check coverage: npm test -- --coverage (≥80%)

3. Feature Verification ⚠️ HIGH
   - Test autocomplete (manual: type, see suggestions)
   - Test highlighting (verify <mark> tags)
   - Test keyboard nav (Tab, arrow keys)
   - Test mobile (DevTools 375px)
   - Test pagination
   - Test URL updates

4. Security Review ⚠️ HIGH
   - Check DOMPurify usage
   - Test XSS: search <script>alert('xss')</script>
   - Verify no scripts executed

5. Accessibility Review ⚠️ HIGH
   - Run: npm run lighthouse -- --only-categories=accessibility
   - Check ARIA labels
   - Test screen reader
   - Test keyboard navigation
   - Score must be ≥ 90

6. Performance Review 📊 MEDIUM
   - Run: npm run lighthouse
   - Check performance ≥ 90
   - Check bundle size
   - Verify lazy loading

7. E2E Test Verification ⚠️ HIGH
   - Run all E2E tests
   - Verify 10+ scenarios pass
   - Check critical flows covered

PASS/FAIL CRITERIA:
✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or HIGH issues

DELIVERABLES:
docs/reports/F034-Part3-code-review-report.md with:
- Review summary
- Issues by severity
- PASS/FAIL decision
- Test coverage %
- Lighthouse scores
- Next steps (ready to merge if PASS, completes F034)

Start systematic review now.
```

---

## Agent 3: Fixer Agent (If FAILED)

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent fixing F034-Part3 review issues.

READ THESE DOCUMENTS:
1. docs/design/F034-Part3-Frontend-UI-E2E.md
2. docs/reports/F034-Part3-implementation-report.md
3. docs/reports/F034-Part3-code-review-report.md (FAILED)

SITUATION:
Code review FAILED. Fix all CRITICAL and HIGH issues.

COMMON ISSUES:
□ Component missing → Implement missing component
□ Tests failing → Fix component logic
□ Coverage < 80% → Add more tests
□ Autocomplete not working → Fix debounce, API call
□ Highlighting unsafe → Add DOMPurify sanitization
□ Not mobile responsive → Add media queries
□ Accessibility < 90 → Add ARIA labels, keyboard nav
□ Lighthouse < 90 → Optimize bundle, lazy load images
□ E2E tests failing → Fix component behavior

WORKFLOW:
1. List all CRITICAL issues
2. List all HIGH issues
3. Fix each issue
4. Run tests after each fix
5. Verify fixes work
6. Commit
7. Request re-review (return to Agent 2)

Start fixing now.
```

---

## Workflow Summary

```
Developer Agent → Implementation Complete
                ↓
       Code Reviewer Agent
                ↓
           PASS or FAIL?
          /           \
      PASS            FAIL
        |               |
F034 COMPLETE    Fixer Agent → Re-review
(ready to merge)
```

---

## Checklist for F034-Part3

- [ ] Design document created ✅
- [ ] Implementation prompt created ✅
- [ ] Review prompt created ✅
- [ ] Agent launch created ✅ (this file)
- [ ] Developer Agent launched
- [ ] Implementation complete
- [ ] Code review complete
- [ ] PASSED (F034 complete, ready to merge)

---

## Success Criteria

✅ All 30+ tests pass
✅ Coverage ≥ 80%
✅ Lighthouse ≥ 90 (all categories)
✅ WCAG 2.1 AA compliant
✅ Mobile responsive
✅ Keyboard accessible
✅ XSS prevention (DOMPurify)
✅ No console errors
✅ E2E tests pass in CI

---

**Document End**
