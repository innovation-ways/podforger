# F099 Agent Launch Prompts

**Feature**: Schedule Calendar View
**Workflow**: B (Fast Track) - Frontend-only implementation
**Estimated Time**: 6-8 hours total

---

## Overview

This document contains the prompts to launch AI agents for implementing, reviewing, and fixing the Schedule Calendar View feature.

### Agent Sequence

```
1. Developer Agent → Implements feature with tests
           ↓
2. Code Reviewer Agent → Reviews implementation
           ↓
      [If PASS] → Complete
      [If FAIL] → Fixer Agent
           ↓
3. Fixer Agent → Fixes issues
           ↓
      Return to Code Reviewer Agent
```

---

## 1. Launch Developer Agent

### Pre-requisites

Before launching the Developer Agent:
- [ ] Ensure design document is complete: `docs/design/DD-F099-Schedule-Calendar-View.md`
- [ ] Ensure frontend development server works: `cd frontend && npm run dev`
- [ ] Ensure tests can run: `cd frontend && npm run test`

### Prompt

```
You are an AI Developer Agent implementing feature F099: Schedule Calendar View.

## Reference Documents

**Design Document**: docs/design/DD-F099-Schedule-Calendar-View.md
**Implementation Prompt**: docs/prompts/F099-frontend-implementation-prompt.md
**Design Reference**: .claude/skills/frontend-design/F099-schedule-calendar-design.tsx
**CSS Reference**: .claude/skills/frontend-design/F099-schedule-calendar-styles.css

## Instructions

1. Read ALL reference documents completely before writing any code
2. Follow TDD strictly: Write failing tests BEFORE implementation
3. Implement in phases as specified in the implementation prompt
4. Maintain 85%+ test coverage
5. Commit after each component is complete with its tests

## Key Requirements

- Replace existing schedules list page with calendar view
- Default to Week view
- Support Month, Week, Day views with dropdown selector
- Support Active/Paused/Both filter
- Display stats: Total, Active, Paused, Running Today
- Side panel with schedule details and actions
- Mobile agenda view with toggle
- Use existing API hooks (no new endpoints needed)
- Install cron-parser package for CRON calculations

## Implementation Order

1. Install cron-parser: `cd frontend && npm install cron-parser`
2. Create calendar utilities and hooks
3. Create StatsBar and CalendarToolbar
4. Create WeekView (default) with ScheduleEventCard
5. Create MonthView and DayView
6. Create ScheduleSidePanel with GenerateConfirmDialog
7. Create AgendaView and MobileViewToggle
8. Create ScheduleCalendar container
9. Update schedules page
10. Add animations to globals.css
11. Write E2E tests

## Deliverables

When complete, generate:
- docs/reports/F099-frontend-implementation-report.md

Include:
- List of files created/modified
- Test coverage summary (must be >= 85%)
- Any deviations from design document
- Known limitations

## Quality Gates

Before marking complete, verify:
- [ ] npm run lint passes
- [ ] npm run type-check passes
- [ ] npm run test passes with >= 85% coverage
- [ ] npm run build succeeds
- [ ] Manual testing on http://localhost:3000/dashboard/schedules works

Start implementation now.
```

### Expected Output

- All new components in `frontend/components/schedules/`
- Updated `frontend/app/(dashboard)/dashboard/schedules/page.tsx`
- Updated `frontend/app/globals.css`
- Unit tests in `frontend/tests/unit/components/schedules/`
- E2E tests in `frontend/tests/e2e/specs/schedule-calendar.spec.ts`
- Implementation report at `docs/reports/F099-frontend-implementation-report.md`

---

## 2. Launch Code Reviewer Agent

### Pre-requisites

- [ ] Developer Agent has completed implementation
- [ ] Implementation report exists: `docs/reports/F099-frontend-implementation-report.md`

### Prompt

```
You are an AI Code Reviewer Agent reviewing feature F099: Schedule Calendar View.

## Reference Documents

**Design Document**: docs/design/DD-F099-Schedule-Calendar-View.md
**Review Prompt**: docs/prompts/F099-frontend-review-prompt.md
**Implementation Report**: docs/reports/F099-frontend-implementation-report.md

## Instructions

1. Read ALL reference documents completely
2. Follow the review checklists in the review prompt
3. Run all verification commands
4. Document all findings with severity levels
5. Make a PASS/FAIL decision based on criteria

## Review Focus Areas

1. **TDD Compliance** (CRITICAL)
   - Test coverage >= 85%
   - All components have tests
   - E2E tests cover all scenarios

2. **Design Alignment** (CRITICAL)
   - All features implemented per design doc
   - Visual design matches specification
   - Mobile responsive

3. **Code Quality** (HIGH)
   - TypeScript strict compliance
   - React best practices
   - No any types

4. **Accessibility** (HIGH)
   - Keyboard navigation
   - Screen reader support
   - Color contrast

5. **Performance** (MEDIUM)
   - Memoization used appropriately
   - Animations performant
   - Bundle size reasonable

## Verification Commands

Run these commands and document results:

\`\`\`bash
cd frontend
npm run lint
npm run type-check
npm run test -- --coverage
npm run build
\`\`\`

## Deliverables

Generate the review report at:
- docs/reports/F099-frontend-code-review-report.md

The report must include:
- PASS or FAIL decision
- All issues found by severity
- Checklist results
- Recommendations

## Decision Criteria

**PASS**: Zero CRITICAL issues AND Zero unresolved HIGH issues
**FAIL**: Any CRITICAL issue OR any unresolved HIGH issue

Start the review now.
```

### Expected Output

- Code review report at `docs/reports/F099-frontend-code-review-report.md`
- Clear PASS or FAIL decision
- List of issues (if any)

---

## 3. Launch Fixer Agent (If Review Failed)

### Pre-requisites

- [ ] Code review completed with FAIL decision
- [ ] Review report exists: `docs/reports/F099-frontend-code-review-report.md`

### Prompt

```
You are an AI Fixer Agent resolving code review issues for feature F099: Schedule Calendar View.

## Reference Documents

**Design Document**: docs/design/DD-F099-Schedule-Calendar-View.md
**Review Report (FAILED)**: docs/reports/F099-frontend-code-review-report.md

## Instructions

1. Read the failed review report completely
2. Identify all CRITICAL and HIGH issues
3. Fix each issue while maintaining test coverage
4. Re-run all tests to ensure they still pass
5. Document all fixes made

## Issue Resolution Priority

1. **CRITICAL Issues** - Fix immediately
2. **HIGH Issues** - Fix all before requesting re-review
3. **MEDIUM Issues** - Fix if time permits
4. **LOW Issues** - Document but can defer

## Fix Guidelines

For each issue:
1. Understand the root cause
2. Implement the fix
3. Update or add tests if needed
4. Verify the fix works
5. Document what was changed

## Quality Verification

After fixing, run:

\`\`\`bash
cd frontend
npm run lint
npm run type-check
npm run test -- --coverage
npm run build
\`\`\`

All must pass before requesting re-review.

## Deliverables

1. All CRITICAL and HIGH issues resolved
2. Test coverage maintained at >= 85%
3. Update implementation report with fixes made
4. Request re-review from Code Reviewer Agent

## Re-Review Request

When all issues are fixed, respond with:

"All CRITICAL and HIGH issues have been resolved.
Ready for re-review.

Issues Fixed:
- [List of fixed issues]

Verification:
- npm run lint: PASS
- npm run type-check: PASS
- npm run test: PASS (coverage: X%)
- npm run build: PASS"

Start fixing issues now.
```

### Expected Output

- All CRITICAL and HIGH issues resolved
- Updated code passing all quality checks
- Updated implementation report
- Ready for re-review

---

## 4. Human Approval (Final Step)

After Code Reviewer Agent returns PASS:

### Manual Verification Checklist

```markdown
## F099 Human Approval Checklist

**Feature**: Schedule Calendar View
**Date**: [DATE]
**Reviewer**: [NAME]

### Functional Verification

- [ ] Visit http://localhost:3000/dashboard/schedules
- [ ] Week view displays by default
- [ ] Can switch to Month view
- [ ] Can switch to Day view
- [ ] Stats bar shows correct counts
- [ ] Filter by Active works
- [ ] Filter by Paused works
- [ ] Click on schedule opens side panel
- [ ] Side panel shows all required info
- [ ] Toggle schedule status works
- [ ] Generate episode shows confirmation
- [ ] Generate episode triggers API
- [ ] Create Schedule button opens dialog

### Mobile Verification (Chrome DevTools)

- [ ] At 768px breakpoint, mobile toggle appears
- [ ] Agenda view works
- [ ] Side panel is full-width
- [ ] Touch targets are adequate

### Visual Verification

- [ ] Colors match design (dark theme)
- [ ] Animations are smooth
- [ ] No visual glitches
- [ ] Consistent with rest of app

### Approval

- [ ] **APPROVED** - Ready to merge
- [ ] **REJECTED** - Issues found (list below)

Issues (if rejected):
[List any issues]

Signed: _________________ Date: _____________
```

---

## Quick Reference

### All Documents

| Document | Path |
|----------|------|
| Design Document | `docs/design/DD-F099-Schedule-Calendar-View.md` |
| Implementation Prompt | `docs/prompts/F099-frontend-implementation-prompt.md` |
| Review Prompt | `docs/prompts/F099-frontend-review-prompt.md` |
| Agent Launch | `docs/prompts/F099-agent-launch.md` |
| Design Reference | `.claude/skills/frontend-design/F099-schedule-calendar-design.tsx` |
| CSS Reference | `.claude/skills/frontend-design/F099-schedule-calendar-styles.css` |

### All Commands

```bash
# Development
cd frontend && npm run dev

# Testing
cd frontend && npm run test
cd frontend && npm run test -- --coverage
cd frontend && npm run test:e2e -- schedule-calendar.spec.ts

# Quality
cd frontend && npm run lint
cd frontend && npm run type-check
cd frontend && npm run build

# Install dependency
cd frontend && npm install cron-parser
```

### Timeline Estimate

| Phase | Duration |
|-------|----------|
| Developer Agent | 4-5 hours |
| Code Reviewer Agent | 1 hour |
| Fixer Agent (if needed) | 1-2 hours |
| Human Approval | 30 minutes |
| **Total** | 6-8 hours |

---

**End of Agent Launch Document**
