# Agent Launch Prompts: F040-Part3 - Content Moderation Frontend UI

---

## Agent 1: Developer Agent (Implementation)

```
Implement F040-Part3: Content Moderation Frontend UI.

DEPENDENCIES: F040-Part2 COMPLETE (Backend API)

DOCS:
- docs/design/F040-Part3-Content-Moderation-Frontend.md
- docs/prompts/F040-Part3-implementation-prompt.md

TASKS (2-3 days):

Day 1: Admin Pages (6 hours)
- /admin/moderation (queue with filters, pagination, auto-refresh)
- /admin/moderation/{id} (review details, approve/reject actions)
- Components: ModerationQueue, ModerationReview, ModerationFilters, ModerationTable
- API integration with TanStack Query
- E2E tests: admin queue workflow, admin review workflow

Day 2: User Components (4 hours)
- Episode status badges (pending, approved, rejected)
- Podcast settings moderation tab (toggle on/off)
- In-app notifications
- E2E tests: user sees badges, user changes settings

Day 3: Polish & Testing (4 hours)
- Email rejection template
- Responsive design (mobile + tablet)
- Accessibility fixes (WCAG 2.1 AA)
- Final E2E tests

TDD/TDV WORKFLOW: E2E Test → Implement → Manual Verify → Refactor

DONE WHEN:
✅ Admin queue + review pages working
✅ User status badges visible
✅ Email notifications sent
✅ 10+ E2E tests passing
✅ Mobile-responsive + accessible

BEGIN!
```

---

## Agent 2: Code Reviewer Agent

```
Review F040-Part3: Content Moderation Frontend UI.

DOCS: docs/prompts/F040-Part3-review-prompt.md

REVIEW (6 stages):
1. E2E Test Execution (all 10+ tests pass)
2. Manual Testing - Admin Workflows (queue, review, approve/reject)
3. Manual Testing - User Workflows (badges, settings)
4. Accessibility (WCAG 2.1 AA, keyboard, screen reader)
5. Responsive Design (desktop, iPad, iPhone)
6. Code Quality (ESLint, TypeScript, no console.log)

OUTPUT: docs/reviews/F040-Part3-code-review-report.md

APPROVAL:
- APPROVED: All tests pass, accessible, responsive
- CHANGES REQUIRED: Minor issues (styling, accessibility tweaks)
- REJECTED: Tests failing, major accessibility issues

BEGIN REVIEW!
```

---

## Agent 3: Fixer Agent

```
Fix issues from F040-Part3 review.

READ: docs/reviews/F040-Part3-code-review-report.md

TASKS:
1. Fix accessibility issues (keyboard nav, contrast, etc.)
2. Fix responsive design issues
3. Fix failing E2E tests
4. Re-run review checklist
5. Request re-review

PRIORITY: Accessibility > Responsive > Styling

BEGIN FIXING!
```

---

**Ready to launch! F040 documentation COMPLETE (all 3 parts).**
