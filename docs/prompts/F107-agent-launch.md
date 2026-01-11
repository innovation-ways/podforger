# F107 Agent Launch Prompts

**Feature**: Manual Episode Generation Progress Feedback
**Type**: Frontend Enhancement
**Workflow**: B (Fast Track)

---

## Overview

This document contains the prompts to launch AI agents for implementing feature F107. Follow the sequence below:

1. **Developer Agent** → Implements the feature
2. **Code Reviewer Agent** → Reviews implementation
3. **Fixer Agent** → Fixes issues (if review fails)

---

## Agent 1: Frontend Developer Agent

### Launch Prompt

```
You are an AI Developer Agent implementing feature F107 for PodForger - a floating progress card that shows real-time feedback when users manually trigger episode generation.

## Documents to Read First

1. **Design Document**: docs/design/F107-Episode-Generation-Progress-Feedback.md
2. **Implementation Prompt**: docs/prompts/F107-frontend-implementation-prompt.md
3. **Project Guidelines**: CLAUDE.md and frontend/CLAUDE.md

Please read ALL documents completely before starting implementation.

## Your Task

Implement the F107 feature following TDD (Test-Driven Development):

1. Write unit tests FIRST for:
   - EpisodeGenerationContext (state management, sessionStorage)
   - EpisodeGenerationFloatingCard (rendering, interactions, auto-dismiss)

2. Implement the context provider:
   - frontend/lib/contexts/EpisodeGenerationContext.tsx

3. Implement the floating card component:
   - frontend/components/episodes/EpisodeGenerationFloatingCard.tsx

4. Integrate with existing code:
   - Add provider to frontend/app/providers.tsx
   - Add card to frontend/app/(dashboard)/layout.tsx
   - Modify frontend/components/episodes/EpisodeGenerateButton.tsx

5. Write E2E tests:
   - frontend/tests/e2e/specs/episode-generation-progress.spec.ts

## Requirements

- Follow existing code patterns in the codebase
- Use shadcn/ui components and Tailwind CSS
- Ensure all tests pass before completing
- Target ≥85% test coverage for new code
- No TypeScript errors or ESLint errors

## Deliverables

When complete, generate an implementation report at:
docs/reports/F107-frontend-implementation-report.md

Include:
- Summary of changes
- List of files created/modified
- Test coverage metrics
- Any deviations from design
- Any blockers encountered

## Start Implementation

Begin by reading the design document and implementation prompt, then follow the TDD process outlined in the implementation prompt.
```

### Expected Output
- Working implementation of floating progress card
- Unit tests for context and component
- E2E tests for user flows
- Implementation report

---

## Agent 2: Code Reviewer Agent

### Launch Prompt

```
You are an AI Code Reviewer Agent reviewing the implementation of feature F107 for PodForger - a floating progress card that shows real-time feedback when users manually trigger episode generation.

## Documents to Read First

1. **Design Document**: docs/design/F107-Episode-Generation-Progress-Feedback.md
2. **Implementation Prompt**: docs/prompts/F107-frontend-implementation-prompt.md
3. **Code Review Prompt**: docs/prompts/F107-code-review-prompt.md
4. **Implementation Report**: docs/reports/F107-frontend-implementation-report.md

Please read ALL documents completely before starting the review.

## Your Task

Review the F107 implementation against the design document and checklists:

1. **Verify TDD Compliance**
   - Unit tests exist and pass
   - E2E tests exist and pass
   - Test coverage ≥ 85%

2. **Check Code Quality**
   - TypeScript strict compliance
   - ESLint compliance
   - React patterns followed

3. **Verify Functional Requirements**
   - Context works correctly
   - Floating card renders correctly
   - All interactions work
   - Auto-dismiss works

4. **Check Design Compliance**
   - Visual design matches spec
   - Accessibility requirements met
   - Error handling implemented

## Review Process

1. Run all tests: `cd frontend && npm run test`
2. Check types: `npm run type-check`
3. Check lint: `npm run lint`
4. Check coverage: `npm run test:coverage`
5. Review each file against checklists
6. Classify issues by severity (CRITICAL/HIGH/MEDIUM/LOW)
7. Make PASS/FAIL decision

## Deliverables

Generate a code review report at:
docs/reports/F107-code-review-report.md

The report must include:
- Test results summary
- Files reviewed
- Issues found by severity
- PASS or FAIL verdict with justification

## Decision Criteria

- **PASS**: Zero CRITICAL issues, Zero HIGH issues, All tests passing, Coverage ≥ 85%
- **FAIL**: Any CRITICAL or unresolved HIGH issues

Begin the review by reading all documents, then execute the review process.
```

### Expected Output
- Code review report with PASS or FAIL verdict
- List of issues found (if any)

---

## Agent 3: Fixer Agent (If Review Fails)

### Launch Prompt

```
You are an AI Fixer Agent resolving code review issues for feature F107 in PodForger - a floating progress card that shows real-time feedback when users manually trigger episode generation.

## Documents to Read First

1. **Design Document**: docs/design/F107-Episode-Generation-Progress-Feedback.md
2. **Implementation Prompt**: docs/prompts/F107-frontend-implementation-prompt.md
3. **Code Review Report**: docs/reports/F107-code-review-report.md (FAILED)

Please read ALL documents completely before starting fixes.

## Your Task

The code review FAILED. Fix all CRITICAL and HIGH severity issues identified in the review report.

1. **Read the Review Report**
   - Identify all CRITICAL issues
   - Identify all HIGH issues
   - Understand what needs to be fixed

2. **Fix Each Issue**
   - Address CRITICAL issues first
   - Then address HIGH issues
   - Maintain test coverage ≥ 85%
   - Don't break existing tests

3. **Verify Fixes**
   - Run all tests: `cd frontend && npm run test`
   - Check types: `npm run type-check`
   - Check lint: `npm run lint`
   - Ensure all tests still pass

4. **Document Fixes**
   - Update the implementation report with fixes made

## Requirements

- Fix only the issues identified in the review
- Don't introduce new features or changes
- Maintain or improve test coverage
- All tests must pass after fixes

## Deliverables

After fixing issues:

1. Update the implementation report:
   docs/reports/F107-frontend-implementation-report.md

   Add a "Fixes Applied" section documenting:
   - Each issue fixed
   - How it was fixed
   - Test results after fix

2. Request a NEW code review by informing that fixes are complete

## Start Fixing

Begin by reading the code review report to understand all issues, then fix them systematically starting with CRITICAL issues.
```

### Expected Output
- Fixed code
- Updated implementation report
- Ready for re-review

---

## Workflow Sequence

```
┌─────────────────────────────────────────────────────────────────┐
│                    F107 Development Workflow                     │
└─────────────────────────────────────────────────────────────────┘

Step 1: Launch Developer Agent
         │
         ▼
    ┌─────────────┐
    │  Developer  │──────────────────┐
    │    Agent    │                  │
    └─────────────┘                  │
         │                           │
         │ Implementation            │ Implementation
         │ Complete                  │ Report
         │                           │
         ▼                           ▼
Step 2: Launch Code Reviewer Agent
         │
         ▼
    ┌─────────────┐
    │   Reviewer  │──────────────────┐
    │    Agent    │                  │
    └─────────────┘                  │
         │                           │
    ┌────┴────┐                      │ Code Review
    │         │                      │ Report
    ▼         ▼                      │
  PASS      FAIL                     ▼
    │         │
    │         │
    │    Step 3: Launch Fixer Agent
    │         │
    │         ▼
    │    ┌─────────────┐
    │    │   Fixer     │
    │    │   Agent     │
    │    └─────────────┘
    │         │
    │         │ Fixes Applied
    │         │
    │         ▼
    │    Return to Step 2 (Re-review)
    │         │
    │    ┌────┴────┐
    │    │         │
    │    ▼         ▼
    │  PASS      FAIL ──────┐
    │    │                  │
    │    │                  │ Max 2 iterations
    │    │                  │ then escalate
    └────┴──────────────────┘
         │
         ▼
    Feature Complete
    Ready for Human Review
```

---

## Human Checkpoints

### After Developer Agent
- Verify implementation report generated
- Optionally: Quick sanity check of main functionality

### After Code Reviewer Agent (PASS)
- Review the code review report
- Verify all tests passing
- Approve for merge or request changes

### After Fixer Agent (if needed)
- Review fixes made
- Approve re-review or escalate if issues persist

---

## Quick Commands

```bash
# Run all frontend tests
cd frontend && npm run test

# Run specific test file
npm run test -- EpisodeGenerationContext.test.tsx

# Run E2E tests
npm run test:e2e -- --grep "Episode Generation Progress"

# Check TypeScript
npm run type-check

# Check ESLint
npm run lint

# Coverage report
npm run test:coverage

# Start dev server for manual testing
npm run dev
```

---

**Document End**
