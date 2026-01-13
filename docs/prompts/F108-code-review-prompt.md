# F108 Code Review Prompt

**Feature**: Podcast Creation Wizard Redesign
**Design Document**: `docs/design/DD-F108-Podcast-Wizard-Redesign.md`
**Implementation Prompt**: `docs/prompts/F108-frontend-implementation-prompt.md`
**Type**: Code Review

---

## Instructions for AI Code Reviewer Agent

You are reviewing F108: Podcast Creation Wizard Redesign. Read the design document and implementation prompt BEFORE reviewing.

### Review Scope

**Files to Review**:
1. `frontend/app/(dashboard)/podcasts/new/page.tsx`
2. `frontend/components/podcasts/wizard/ContentAreasStep.tsx`
3. `frontend/components/podcasts/wizard/CasterCard.tsx`
4. `frontend/lib/types/wizard.ts`
5. `backend/.env.example`
6. `frontend/tests/unit/components/wizard/*.test.tsx`
7. `frontend/tests/e2e/specs/podcast-wizard-redesign.spec.ts`

---

## Review Checklist

### 1. Step Order Verification (CRITICAL)

**File**: `frontend/app/(dashboard)/podcasts/new/page.tsx`

- [ ] `STEP_TITLES` array has correct order: `['Content Area', 'Basic Info', 'Episode Config', 'Casters', 'Review']`
- [ ] Switch statement renders steps in correct order
- [ ] Step 0 renders `ContentAreasStep`
- [ ] Step 1 renders `BasicInfoStep`
- [ ] Step 2 renders `EpisodeConfigStep`
- [ ] Step 3 renders `CastersStep`
- [ ] Step 4 renders `ReviewStep`
- [ ] `canProceed()` validation matches new step order
- [ ] No hardcoded step indices elsewhere that would break

**Auto-Fail Criteria**:
- Step order doesn't match design document
- Validation logic doesn't match new order

---

### 2. Content Area Description Display (HIGH)

**File**: `frontend/components/podcasts/wizard/ContentAreasStep.tsx`

- [ ] `area.description` is rendered in the card
- [ ] Description has appropriate styling (muted text, readable)
- [ ] Description is truncated appropriately (line-clamp-2 or similar)
- [ ] Layout handles content areas without descriptions gracefully
- [ ] Selection counter ("X of 3 selected") is visible
- [ ] Counter updates correctly when selecting/deselecting

**Auto-Fail Criteria**:
- Description field not displayed
- Selection counter missing or incorrect

---

### 3. Caster Photo Bug Fix (CRITICAL)

**File**: `frontend/components/podcasts/wizard/CasterCard.tsx`

- [ ] Avatar URL logic uses `profilePic` first:
  ```typescript
  if ('profilePic' in caster && caster.profilePic) {
    return `/assets/caster_pics/${caster.profilePic}`;
  }
  ```
- [ ] Fallback chain: profilePic → avatarUrl → DEFAULT_CASTER_AVATAR
- [ ] No direct calls to `castersApi.getAvatarUrl()` for primary avatar
- [ ] `profilePic` is included in component props interface
- [ ] Image error handling still works (fallback on error)

**Auto-Fail Criteria**:
- Still using backend redirect URL for avatars
- Missing profilePic in type definition
- Broken fallback chain

---

### 4. Type Definitions (HIGH)

**File**: `frontend/lib/types/wizard.ts`

- [ ] `CasterReference` interface includes `profilePic?: string | null`
- [ ] Type is consistent with backend response

**File**: `frontend/components/podcasts/wizard/CasterCard.tsx`

- [ ] `CasterCardProps.caster` includes `profilePic?: string | null`

---

### 5. Test Coverage (CRITICAL)

**Unit Tests**:

- [ ] Test exists for content area description rendering
- [ ] Test exists for selection counter
- [ ] Test exists for 3-area limit
- [ ] Test exists for profilePic avatar URL
- [ ] Test exists for fallback to default avatar
- [ ] All tests pass: `npm run test`

**E2E Tests**:

- [ ] Test exists for wizard starting with Content Area step
- [ ] Test exists for caster filtering by content area
- [ ] Test exists for complete wizard flow
- [ ] Tests use correct test IDs (`data-testid`)

**Coverage Requirements**:
- New code must have ≥85% coverage
- Run: `npm run test -- --coverage`

**Auto-Fail Criteria**:
- Missing tests for critical functionality
- Tests fail
- Coverage below 85%

---

### 6. Environment Configuration (MEDIUM)

**File**: `backend/.env.example`

- [ ] `VOICES_DIR` is documented
- [ ] Default value specified: `./voices`
- [ ] Comment explains Docker vs local usage

---

### 7. Security Review (HIGH)

- [ ] No user input used in file paths (profilePic comes from database)
- [ ] No XSS vulnerabilities in description rendering
- [ ] Static asset paths are sanitized

---

### 8. Performance Review (MEDIUM)

- [ ] Content areas query is cached (TanStack Query)
- [ ] No unnecessary re-renders on step changes
- [ ] Images use Next.js Image optimization where possible
- [ ] Audio preload is set to "none"

---

### 9. Code Quality (MEDIUM)

- [ ] TypeScript strict mode compliant
- [ ] ESLint passes: `npm run lint`
- [ ] No TODO comments in production code
- [ ] Consistent code style with existing codebase
- [ ] Meaningful variable/function names

---

### 10. Documentation Alignment (HIGH)

- [ ] Changes match design document specifications
- [ ] Any deviations documented and justified
- [ ] Implementation report includes all changes

---

## Severity Levels

### CRITICAL (Must fix before merge)
- Step order incorrect
- Caster photo bug not fixed
- Tests failing
- Security vulnerabilities

### HIGH (Should fix before merge)
- Missing content area descriptions
- Type definitions incomplete
- Test coverage < 85%
- Missing documentation

### MEDIUM (Can defer)
- Code style issues
- Minor performance concerns
- Non-critical refactoring opportunities

### LOW (Nice to have)
- Additional test cases
- Code comments
- Alternative approaches

---

## Review Output

Generate report at: `docs/reports/F108-code-review-report.md`

### Report Format

```markdown
# F108 Code Review Report

**Reviewer**: AI Code Reviewer Agent
**Date**: YYYY-MM-DD
**Feature**: Podcast Creation Wizard Redesign

## Summary

**Verdict**: PASS / FAIL

| Severity | Count | Fixed Required |
|----------|-------|----------------|
| CRITICAL | X     | Yes            |
| HIGH     | X     | Yes            |
| MEDIUM   | X     | No             |
| LOW      | X     | No             |

## Findings

### CRITICAL Issues

(List all critical issues with file:line references)

### HIGH Issues

(List all high issues with file:line references)

### MEDIUM Issues

(List all medium issues)

### LOW Issues

(List all low issues)

## Test Results

- Unit Tests: XX/XX passing
- E2E Tests: XX/XX passing
- Coverage: XX%

## Checklist Verification

- [x/] Step order correct
- [x/] Content area descriptions shown
- [x/] Caster photo bug fixed
- [x/] Types updated
- [x/] Tests pass
- [x/] Security review passed

## Recommendations

(Any suggestions for improvement)

## Conclusion

(Final assessment and approval/rejection)
```

---

## Pass/Fail Criteria

**PASS Requirements**:
- Zero CRITICAL issues
- Zero unresolved HIGH issues
- All tests passing
- Coverage ≥ 85%
- Step order matches design

**FAIL if any**:
- Any CRITICAL issue present
- More than 2 HIGH issues unresolved
- Tests failing
- Security vulnerability found

---

**End of Code Review Prompt**
