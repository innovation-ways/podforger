# F108 Agent Launch Prompt

**Feature**: Podcast Creation Wizard Redesign
**Feature ID**: F108
**Workflow**: B (Fast Track) - Frontend-focused with minimal backend changes

---

## Overview

This document provides the prompts to launch AI agents for implementing, reviewing, and fixing F108.

**Agent Sequence**:
1. Developer Agent → Implements feature
2. Code Reviewer Agent → Reviews implementation
3. Fixer Agent (if needed) → Fixes issues from review

---

## Pre-Implementation Checklist

Before launching agents, ensure:

- [ ] Design document reviewed: `docs/design/DD-F108-Podcast-Wizard-Redesign.md`
- [ ] Voice files exist in `backend/voices/` (55 .wav files)
- [ ] Caster photos exist in `frontend/public/assets/caster_pics/`
- [ ] Database has correct `voice_filename` values
- [ ] Development environment running (`npm run dev`, backend up)

---

## Agent 1: Developer Agent Launch

### Prompt

```
You are an AI Developer Agent implementing feature F108: Podcast Creation Wizard Redesign.

## Required Reading
Read these documents COMPLETELY before starting:
1. Design Document: docs/design/DD-F108-Podcast-Wizard-Redesign.md
2. Implementation Prompt: docs/prompts/F108-frontend-implementation-prompt.md
3. Frontend Guidelines: frontend/CLAUDE.md
4. Project Guidelines: CLAUDE.md

## Your Task
Implement F108 following the implementation prompt exactly. Key changes:

1. **Reorder wizard steps**: Content Area → Basic Info → Episode Config → Casters → Review
2. **Enhance Content Area step**: Show descriptions from database
3. **Fix caster photos**: Use profilePic field for direct static file access
4. **Update environment**: Add VOICES_DIR to .env.example
5. **Write tests**: Unit tests and E2E tests as specified

## Critical Requirements
- Follow TDD: Write tests FIRST, then implement
- Verify step order matches design document EXACTLY
- Use profilePic for caster avatars (NOT backend redirect)
- All TypeScript types must be correct
- Run tests before marking complete

## Output
When complete, create implementation report at:
docs/reports/F108-frontend-implementation-report.md

Include:
- Summary of changes
- Files modified with line counts
- Test results and coverage
- Any deviations from design
- Known issues

Begin implementation now.
```

---

## Agent 2: Code Reviewer Agent Launch

### Prompt

```
You are an AI Code Reviewer Agent reviewing feature F108: Podcast Creation Wizard Redesign.

## Required Reading
Read these documents COMPLETELY before reviewing:
1. Design Document: docs/design/DD-F108-Podcast-Wizard-Redesign.md
2. Implementation Prompt: docs/prompts/F108-frontend-implementation-prompt.md
3. Code Review Prompt: docs/prompts/F108-code-review-prompt.md
4. Implementation Report: docs/reports/F108-frontend-implementation-report.md

## Files to Review
1. frontend/app/(dashboard)/podcasts/new/page.tsx
2. frontend/components/podcasts/wizard/ContentAreasStep.tsx
3. frontend/components/podcasts/wizard/CasterCard.tsx
4. frontend/lib/types/wizard.ts
5. backend/.env.example
6. All new test files

## Critical Review Points
1. Step order MUST be: Content Area → Basic Info → Episode Config → Casters → Review
2. Content area descriptions MUST be visible
3. Caster photos MUST use profilePic (not backend redirect)
4. All tests MUST pass
5. Coverage MUST be ≥85%

## Review Process
1. Run tests: cd frontend && npm run test
2. Check coverage: npm run test -- --coverage
3. Run linting: npm run lint
4. Run type check: npm run type-check
5. Manual review of each file against checklist

## Output
Generate code review report at:
docs/reports/F108-code-review-report.md

Include:
- PASS or FAIL verdict
- All issues by severity (CRITICAL/HIGH/MEDIUM/LOW)
- Test results
- Checklist verification
- Recommendations

If FAIL, list specific fixes required for Fixer Agent.
```

---

## Agent 3: Fixer Agent Launch (If Review Fails)

### Prompt

```
You are an AI Fixer Agent resolving code review issues for F108.

## Required Reading
1. Design Document: docs/design/DD-F108-Podcast-Wizard-Redesign.md
2. Code Review Report: docs/reports/F108-code-review-report.md (FAILED)
3. Implementation Prompt: docs/prompts/F108-frontend-implementation-prompt.md

## Your Task
The code review FAILED. Fix ALL issues listed in the review report.

## Priority Order
1. Fix all CRITICAL issues first
2. Fix all HIGH issues second
3. Address MEDIUM issues if time permits

## For Each Fix
1. Read the issue description carefully
2. Locate the exact file and line
3. Understand the root cause
4. Implement the correct fix
5. Run tests to verify fix doesn't break anything

## Output
After fixing:
1. Re-run all tests: cd frontend && npm run test
2. Verify coverage: npm run test -- --coverage
3. Update implementation report with fixes made
4. Request new code review

Do NOT mark as complete until all CRITICAL and HIGH issues are resolved.
```

---

## Post-Implementation Verification

After all agents complete successfully:

### Manual Testing Checklist

1. **Navigate to wizard**: http://localhost:3000/dashboard/podcasts/new
2. **Verify Step 1 is Content Area**:
   - [ ] Content areas display with descriptions
   - [ ] Can select 1-3 areas
   - [ ] Counter shows "X of 3 selected"
3. **Verify Step 2 is Basic Info**:
   - [ ] Title and description fields present
4. **Verify Step 3 is Episode Config**:
   - [ ] Segment configuration present
5. **Verify Step 4 is Casters**:
   - [ ] Only casters from selected content areas shown
   - [ ] Caster photos load correctly
   - [ ] Voice samples play
6. **Verify Step 5 is Review**:
   - [ ] All selections displayed
   - [ ] Can submit to create podcast

### Test Commands

```bash
# Frontend tests
cd frontend
npm run test                    # All unit tests
npm run test -- --coverage     # With coverage
npm run lint                    # ESLint
npm run type-check              # TypeScript

# E2E tests
npm run test:e2e               # All E2E tests
npm run test:e2e -- --grep "F108"  # F108 specific
```

---

## Rollback Instructions

If implementation needs to be rolled back:

```bash
# Revert frontend changes
cd frontend
git checkout HEAD -- app/(dashboard)/podcasts/new/page.tsx
git checkout HEAD -- components/podcasts/wizard/ContentAreasStep.tsx
git checkout HEAD -- components/podcasts/wizard/CasterCard.tsx

# Note: Keep bug fixes (photo URL) if they work independently
```

---

## Success Criteria

Feature F108 is complete when:

- [ ] All agents completed successfully
- [ ] Code review PASSED
- [ ] All tests passing (unit + E2E)
- [ ] Coverage ≥ 85%
- [ ] Manual testing checklist complete
- [ ] No CRITICAL or HIGH issues remaining
- [ ] Implementation report generated
- [ ] Code review report shows PASS

---

## Reference Documents

| Document | Location |
|----------|----------|
| Design Document | `docs/design/DD-F108-Podcast-Wizard-Redesign.md` |
| Implementation Prompt | `docs/prompts/F108-frontend-implementation-prompt.md` |
| Code Review Prompt | `docs/prompts/F108-code-review-prompt.md` |
| AI Development Guideline | `docs/AI_DEVELOPMENT_GUIDELINE.md` |
| Frontend Guidelines | `frontend/CLAUDE.md` |

---

**End of Agent Launch Prompt**
