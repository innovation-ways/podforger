# F099 Frontend Code Review Prompt

**Feature**: Schedule Calendar View
**Design Document**: `docs/design/DD-F099-Schedule-Calendar-View.md`
**Implementation Prompt**: `docs/prompts/F099-frontend-implementation-prompt.md`

---

## Instructions for AI Code Reviewer Agent

You are reviewing the Schedule Calendar View (F099) implementation. This is a frontend-only feature that replaces the list-based schedules page with a calendar interface.

### Review Scope

Review all files created or modified for this feature:
- `frontend/components/schedules/` (new calendar components)
- `frontend/app/(dashboard)/dashboard/schedules/page.tsx` (updated)
- `frontend/app/globals.css` (animation additions)
- `frontend/tests/unit/components/schedules/` (unit tests)
- `frontend/tests/e2e/specs/schedule-calendar.spec.ts` (E2E tests)

---

## Pre-Review Checklist

Before starting the detailed review:

- [ ] Read the design document: `docs/design/DD-F099-Schedule-Calendar-View.md`
- [ ] Read the implementation prompt: `docs/prompts/F099-frontend-implementation-prompt.md`
- [ ] Verify all required files exist
- [ ] Run the test suite: `cd frontend && npm run test`
- [ ] Run the linter: `cd frontend && npm run lint`
- [ ] Run type check: `cd frontend && npm run type-check`

---

## Review Checklists

### 1. TDD Compliance ⚠️ CRITICAL

```markdown
[ ] 1.1 Test Coverage Verification
    - Run: cd frontend && npm run test -- --coverage
    - Verify: Overall coverage >= 85%
    - Verify: No critical paths untested
    - Verify: All new components have corresponding test files

[ ] 1.2 Test Quality
    - Tests follow AAA pattern (Arrange, Act, Assert)
    - Tests are isolated (don't depend on each other)
    - Tests have descriptive names
    - Tests cover happy path + error cases + edge cases

[ ] 1.3 E2E Tests
    - All scenarios from implementation prompt covered
    - Tests run in CI-compatible mode
    - No flaky tests
```

**Auto-Fail Criteria:**
- ❌ Test coverage < 85%
- ❌ Critical component missing tests
- ❌ Tests failing

### 2. Design Document Alignment ⚠️ CRITICAL

```markdown
[ ] 2.1 Component Structure
    - All components from design document implemented
    - Component hierarchy matches specification
    - Props interfaces match design

[ ] 2.2 Feature Requirements
    - [ ] Week view as default
    - [ ] Month and Day views functional
    - [ ] Status filter (All/Active/Paused)
    - [ ] Stats bar with correct counts
    - [ ] Side panel with all required fields
    - [ ] Enable/disable toggle functional
    - [ ] Generate episode with confirmation
    - [ ] Mobile agenda view
    - [ ] Responsive design

[ ] 2.3 Visual Design
    - Color palette matches specification
    - Typography matches existing app
    - Animations implemented per design
    - Dark theme consistency
```

**Auto-Fail Criteria:**
- ❌ Missing required feature
- ❌ View mode not working
- ❌ Side panel missing required fields

### 3. Code Quality 🟠 HIGH

```markdown
[ ] 3.1 TypeScript
    - Strict mode enabled
    - No `any` types
    - All props interfaces defined and exported
    - Proper type imports

[ ] 3.2 React Best Practices
    - Functional components only
    - Hooks used correctly (no conditional hooks)
    - Proper dependency arrays in useEffect/useMemo
    - memo() used for list items
    - Keys used correctly in lists

[ ] 3.3 Code Organization
    - One component per file
    - Logical file naming
    - Exports in index.ts updated
    - No circular dependencies

[ ] 3.4 Error Handling
    - API errors handled gracefully
    - Loading states implemented
    - Empty states handled
    - Error boundaries (if applicable)
```

**Auto-Fail Criteria:**
- ❌ Using `any` type
- ❌ Missing error handling for API calls
- ❌ Conditional hook usage

### 4. Accessibility 🟠 HIGH

```markdown
[ ] 4.1 Keyboard Navigation
    - All interactive elements focusable
    - Tab order logical
    - Enter/Space activates buttons
    - Escape closes panels/dialogs

[ ] 4.2 Screen Reader Support
    - All buttons have aria-label or accessible text
    - Side panel has role="dialog" and aria-modal="true"
    - Live regions for status changes
    - Images have alt text

[ ] 4.3 Visual Accessibility
    - Color contrast >= 4.5:1 for text
    - Focus indicators visible
    - Status not conveyed by color alone
```

**Auto-Fail Criteria:**
- ❌ Interactive elements not keyboard accessible
- ❌ Missing aria-labels on icon buttons
- ❌ Dialog without proper role

### 5. Performance 🟡 MEDIUM

```markdown
[ ] 5.1 Rendering Optimization
    - useMemo for expensive calculations
    - useCallback for event handlers passed to children
    - memo() for ScheduleEventCard
    - No unnecessary re-renders

[ ] 5.2 Bundle Size
    - cron-parser imported correctly (tree-shakeable)
    - No large unused dependencies
    - Dynamic imports for side panel (if applicable)

[ ] 5.3 Animation Performance
    - CSS transforms used (not layout properties)
    - will-change hints where appropriate
    - 60fps animations
```

### 6. API Integration 🟡 MEDIUM

```markdown
[ ] 6.1 Existing Hooks Used
    - useAllUserSchedules() for fetching
    - useActivateSchedule/useDeactivateSchedule for toggle
    - useTriggerSchedule for generate episode

[ ] 6.2 Loading States
    - Loading indicator while fetching schedules
    - Loading state on toggle action
    - Loading state on generate episode

[ ] 6.3 Error Handling
    - Toast/notification on API errors
    - Graceful degradation
    - Retry capability (if applicable)
```

### 7. Mobile Responsiveness 🟡 MEDIUM

```markdown
[ ] 7.1 Breakpoint Implementation
    - 768px breakpoint for mobile detection
    - Mobile view toggle visible on small screens
    - Agenda view functional

[ ] 7.2 Touch Interactions
    - Touch targets >= 44px
    - No hover-only interactions
    - Smooth scrolling

[ ] 7.3 Layout
    - No horizontal overflow
    - Text readable without zooming
    - Side panel full-width on mobile
```

### 8. Security ⚪ LOW (Frontend-only)

```markdown
[ ] 8.1 No Sensitive Data Exposure
    - No API keys in client code
    - No sensitive data in console logs
    - Proper authentication headers (via existing client)

[ ] 8.2 XSS Prevention
    - No dangerouslySetInnerHTML usage
    - User content properly escaped
```

---

## Severity Levels

### CRITICAL 🔴 (Must Fix Before Merge)
- Test coverage < 85%
- Missing required features
- Accessibility violations
- TypeScript errors
- Runtime errors

### HIGH 🟠 (Should Fix Before Merge)
- Missing error handling
- Performance issues
- Missing loading states
- Incomplete mobile support

### MEDIUM 🟡 (Should Fix, Can Defer)
- Minor TypeScript improvements
- Additional test cases
- Animation polish
- Minor accessibility improvements

### LOW ⚪ (Nice to Have)
- Code style suggestions
- Alternative approaches
- Additional optimizations

---

## Review Decision

**PASS**: Zero CRITICAL + Zero unresolved HIGH issues
**FAIL**: Any CRITICAL or unresolved HIGH issues

---

## Review Report Template

Generate the review report at:
`docs/reports/F099-frontend-code-review-report.md`

Use this template:

```markdown
# F099 Frontend Code Review Report

**Feature**: Schedule Calendar View
**Reviewed By**: AI Code Reviewer Agent
**Review Date**: [DATE]
**Decision**: [PASS/FAIL]

## Summary

[Brief summary of the implementation quality]

## Checklist Results

### TDD Compliance
- Test Coverage: [X]%
- Status: [PASS/FAIL]
- Notes: [Any issues found]

### Design Alignment
- Status: [PASS/FAIL]
- Missing Features: [List or None]

### Code Quality
- TypeScript: [PASS/FAIL]
- React Patterns: [PASS/FAIL]
- Notes: [Any issues]

### Accessibility
- Keyboard Navigation: [PASS/FAIL]
- Screen Reader: [PASS/FAIL]
- Visual: [PASS/FAIL]

### Performance
- Status: [PASS/FAIL]
- Notes: [Any concerns]

### Mobile
- Status: [PASS/FAIL]
- Notes: [Any issues]

## Issues Found

### CRITICAL 🔴
[List or None]

### HIGH 🟠
[List or None]

### MEDIUM 🟡
[List or None]

### LOW ⚪
[List or None]

## Recommendations

[Any recommendations for improvement]

## Files Reviewed

[List of files reviewed]

## Verification Commands

\`\`\`bash
# Commands used to verify implementation
npm run test -- --coverage
npm run lint
npm run type-check
npm run build
\`\`\`

## Conclusion

[Final assessment and next steps]
```

---

## Quick Reference: Verification Commands

```bash
# Navigate to frontend
cd frontend

# Run all checks
npm run lint && npm run type-check && npm run test -- --coverage

# Run specific test file
npm run test -- components/schedules/WeekView.test.tsx

# Run E2E tests
npm run test:e2e -- schedule-calendar.spec.ts

# Check bundle size
npm run build && du -sh .next

# Start dev server for manual testing
npm run dev
```

---

## If Review FAILS

If the review fails, document all issues in the report and return to the Fixer Agent with:

1. List of all CRITICAL and HIGH issues
2. Specific file locations and line numbers
3. Clear instructions for fixing each issue
4. Reference to passing criteria

The Fixer Agent will address issues and request a re-review.
