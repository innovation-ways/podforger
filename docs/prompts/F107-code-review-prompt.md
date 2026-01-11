# F107 Code Review Prompt

**Feature**: Manual Episode Generation Progress Feedback
**Type**: Frontend Enhancement
**Workflow**: B (Fast Track)
**Design Document**: `docs/design/F107-Episode-Generation-Progress-Feedback.md`
**Implementation Prompt**: `docs/prompts/F107-frontend-implementation-prompt.md`

---

## Instructions for AI Code Reviewer Agent

You are reviewing the implementation of feature F107 - a floating progress card that shows real-time feedback when users manually trigger episode generation.

**Your task**: Thoroughly review the implementation against the design document and produce a PASS/FAIL verdict.

---

## 1. Pre-Review Checklist

Before starting the review:

- [ ] Read the design document: `docs/design/F107-Episode-Generation-Progress-Feedback.md`
- [ ] Read the implementation prompt: `docs/prompts/F107-frontend-implementation-prompt.md`
- [ ] Read the implementation report: `docs/reports/F107-frontend-implementation-report.md`
- [ ] List all files created/modified in implementation

---

## 2. Files to Review

### New Files (Must Exist)
- [ ] `frontend/lib/contexts/EpisodeGenerationContext.tsx`
- [ ] `frontend/components/episodes/EpisodeGenerationFloatingCard.tsx`
- [ ] `frontend/tests/unit/lib/contexts/EpisodeGenerationContext.test.tsx`
- [ ] `frontend/tests/unit/components/episodes/EpisodeGenerationFloatingCard.test.tsx`
- [ ] `frontend/tests/e2e/specs/episode-generation-progress.spec.ts`

### Modified Files (Verify Changes)
- [ ] `frontend/app/providers.tsx`
- [ ] `frontend/app/(dashboard)/layout.tsx`
- [ ] `frontend/components/episodes/EpisodeGenerateButton.tsx`
- [ ] `frontend/components/episodes/index.ts`

---

## 3. Review Checklists

### 3.1 TDD Compliance ⚠️ CRITICAL

**Verify tests were written BEFORE implementation:**

```markdown
[ ] Unit tests exist for EpisodeGenerationContext
    - Initial state tests
    - startTracking tests
    - stopTracking tests
    - sessionStorage restoration tests
    - Provider tests

[ ] Unit tests exist for EpisodeGenerationFloatingCard
    - Rendering state tests
    - Status state tests (generating, completed, failed)
    - Interaction tests (dismiss, minimize, navigate)
    - Auto-dismiss tests
    - Accessibility tests

[ ] E2E tests exist for full user flow
    - Generation trigger test
    - Navigation persistence test
    - Page refresh persistence test
    - Manual dismiss test

[ ] All tests pass
    - Run: npm run test (unit tests)
    - Run: npm run test:e2e (E2E tests)

[ ] Test coverage ≥ 85% for new code
    - Run: npm run test:coverage
    - Check coverage report for new files
```

**Auto-Fail Criteria:**
- ❌ No unit tests for context
- ❌ No unit tests for component
- ❌ No E2E tests
- ❌ Any tests failing
- ❌ Test coverage < 85%

---

### 3.2 Code Quality ⚠️ HIGH

**TypeScript:**
```markdown
[ ] No `any` types used
[ ] All interfaces properly defined
[ ] Strict TypeScript compliance
[ ] No type assertions without justification
```

**React Patterns:**
```markdown
[ ] 'use client' directive present where needed
[ ] useCallback used for function props
[ ] Context used correctly (not prop drilling)
[ ] Hooks follow naming conventions
[ ] No memory leaks (cleanup in useEffect)
```

**Code Style:**
```markdown
[ ] ESLint passes: npm run lint
[ ] TypeScript passes: npm run type-check
[ ] Code follows existing patterns in codebase
[ ] No console.log statements (except error logging)
[ ] No commented-out code
```

**Auto-Fail Criteria:**
- ❌ TypeScript errors
- ❌ ESLint errors (not warnings)
- ❌ Memory leaks in useEffect

---

### 3.3 Functional Requirements ⚠️ CRITICAL

**Context Implementation:**
```markdown
[ ] EpisodeGenerationProvider properly wraps children
[ ] startTracking correctly sets state
[ ] stopTracking correctly clears state
[ ] isTracking computed correctly
[ ] sessionStorage persistence works
    - Saves on startTracking
    - Removes on stopTracking
    - Restores on mount
[ ] Errors handled gracefully (try-catch on sessionStorage)
[ ] Custom hook throws error when used outside provider
```

**Floating Card Implementation:**
```markdown
[ ] Card does NOT render when no active generation
[ ] Card renders when active generation exists
[ ] Card displays podcast name correctly
[ ] Card displays episode number correctly
[ ] Card displays current status label
[ ] Card displays progress percentage
[ ] Progress bar shows correct percentage for each status
```

**Status States:**
```markdown
[ ] Generating state shows spinner (Loader2)
[ ] Completed state shows success icon (CheckCircle)
[ ] Completed state shows "View Episode" button
[ ] Failed state shows error icon (XCircle)
[ ] Failed state shows "Retry" button (if implemented)
```

**Interactions:**
```markdown
[ ] Dismiss button (X) calls stopTracking
[ ] Minimize button toggles collapsed state
[ ] View Episode navigates to /podcasts/{id}/episodes/{episodeId}
[ ] Escape key dismisses card
[ ] Click on card body (optional: navigate to episode)
```

**Auto-Dismiss:**
```markdown
[ ] Timer starts when status becomes "completed"
[ ] Card dismisses after 10 seconds
[ ] Timer cancelled on manual dismiss
[ ] Failed state does NOT auto-dismiss
```

**Integration:**
```markdown
[ ] EpisodeGenerationProvider added to providers.tsx
[ ] EpisodeGenerationFloatingCard rendered in dashboard layout
[ ] EpisodeGenerateButton calls startTracking on success
[ ] Component exported from index.ts
```

**Auto-Fail Criteria:**
- ❌ Card renders when it shouldn't
- ❌ Card doesn't render when it should
- ❌ Dismiss doesn't work
- ❌ Integration points missing

---

### 3.4 Design Compliance ⚠️ HIGH

**Visual Design:**
```markdown
[ ] Position: fixed bottom-right (bottom-6 right-6 or similar)
[ ] z-index: 50 or appropriate level
[ ] Width: ~320px desktop
[ ] Uses Card component from shadcn/ui
[ ] Uses existing color tokens (bg-card, text-muted-foreground)
[ ] Progress bar uses Progress component
```

**Responsive:**
```markdown
[ ] Works on mobile viewport
[ ] Appropriate width on mobile
```

**Animations:**
```markdown
[ ] Entry animation (slide-in or fade)
[ ] Exit animation (slide-out or fade)
[ ] Progress bar transitions smoothly
```

**Icons:**
```markdown
[ ] Uses Lucide icons (not other icon library)
[ ] Correct icons for each state (Loader2, CheckCircle, XCircle)
```

---

### 3.5 Accessibility ⚠️ HIGH

```markdown
[ ] role="status" on card container
[ ] aria-live="polite" for status announcements
[ ] Escape key dismisses card
[ ] Buttons have accessible names
[ ] Focus management appropriate
[ ] Color contrast meets WCAG AA
```

**Auto-Fail Criteria:**
- ❌ No role="status"
- ❌ No keyboard accessibility

---

### 3.6 Security ⚠️ CRITICAL

```markdown
[ ] No XSS vulnerabilities (user data properly escaped)
[ ] sessionStorage data validated on restore
[ ] No sensitive data exposed
[ ] No arbitrary code execution risks
```

**Auto-Fail Criteria:**
- ❌ XSS vulnerability
- ❌ Unvalidated data from sessionStorage

---

### 3.7 Performance ⚠️ MEDIUM

```markdown
[ ] No unnecessary re-renders
[ ] useCallback used appropriately
[ ] React.memo used if needed
[ ] No memory leaks (timers cleaned up)
[ ] Polling stops when not needed
```

---

### 3.8 Error Handling ⚠️ HIGH

```markdown
[ ] sessionStorage errors caught
[ ] API errors handled (from useEpisodeStatus)
[ ] Invalid data handled gracefully
[ ] User-friendly error messages (not technical)
```

---

## 4. Test Execution

Run the following commands and capture results:

```bash
# Unit tests
cd frontend && npm run test

# Type checking
npm run type-check

# Linting
npm run lint

# E2E tests (if environment ready)
npm run test:e2e -- --grep "Episode Generation Progress"

# Coverage
npm run test:coverage
```

---

## 5. Severity Classification

### CRITICAL 🔴 (Must Fix Before Merge)
- Missing or failing tests
- Test coverage < 85%
- TypeScript errors
- Security vulnerabilities
- Core functionality broken
- Memory leaks

### HIGH 🟠 (Should Fix Before Merge)
- Missing accessibility features
- Design non-compliance
- Error handling gaps
- Performance issues
- ESLint errors

### MEDIUM 🟡 (Should Fix, Can Defer)
- Code style inconsistencies
- Minor optimization opportunities
- ESLint warnings
- Missing edge case tests

### LOW ⚪ (Nice to Have)
- Code comment suggestions
- Variable naming suggestions
- Refactoring opportunities

---

## 6. Review Decision

### PASS Criteria
- Zero CRITICAL issues
- Zero HIGH issues (or all approved for deferral)
- All tests passing
- Coverage ≥ 85%

### FAIL Criteria
- Any CRITICAL issue
- Any unresolved HIGH issue

---

## 7. Review Report Template

Generate report at: `docs/reports/F107-code-review-report.md`

```markdown
# F107 Code Review Report

**Feature**: Manual Episode Generation Progress Feedback
**Reviewer**: AI Code Reviewer Agent
**Date**: [DATE]
**Verdict**: [PASS/FAIL]

## Summary
[Brief summary of implementation quality]

## Test Results
- Unit Tests: [PASS/FAIL] - [X/Y tests passing]
- E2E Tests: [PASS/FAIL] - [X/Y tests passing]
- Coverage: [X]%
- TypeScript: [PASS/FAIL]
- ESLint: [PASS/FAIL]

## Files Reviewed
[List of files reviewed]

## Issues Found

### CRITICAL 🔴
[List critical issues or "None"]

### HIGH 🟠
[List high issues or "None"]

### MEDIUM 🟡
[List medium issues or "None"]

### LOW ⚪
[List low issues or "None"]

## Recommendations
[Any recommendations for improvement]

## Verdict Justification
[Explain why PASS or FAIL]
```

---

## 8. If Review FAILS

If the review fails:

1. Document all issues clearly in the review report
2. Prioritize issues by severity
3. The Fixer Agent will address issues
4. Schedule re-review after fixes

---

**Document End**
