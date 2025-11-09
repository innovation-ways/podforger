# Code Review Prompt: F040-Part3 - Content Moderation Frontend UI

**Feature ID**: F040-Part3
**Design**: `docs/design/F040-Part3-Content-Moderation-Frontend.md`

---

## Review Process (6 Stages)

### Stage 1: E2E Test Execution ⚠️ CRITICAL

```bash
cd frontend
npm run test:e2e -- tests/e2e/moderation-workflow.spec.ts
```

**Requirements**:
- [ ] All 10+ E2E tests pass
- [ ] Admin queue workflow tested
- [ ] Admin review workflow tested
- [ ] User status badges tested
- [ ] Settings toggle tested

---

### Stage 2: Manual Testing (Admin Workflows)

**Admin Queue** (/admin/moderation):
- [ ] Navigate to queue page
- [ ] Verify filters work (status, content type)
- [ ] Verify sorting works
- [ ] Verify pagination works
- [ ] Verify auto-refresh (30s interval)

**Admin Review** (/admin/moderation/{id}):
- [ ] View job details
- [ ] Approve with override reason
- [ ] Reject with reason
- [ ] Verify redirect to queue after action
- [ ] Verify success notification

---

### Stage 3: Manual Testing (User Workflows)

**Episode Status**:
- [ ] Pending badge visible on episode cards
- [ ] Approved badge visible
- [ ] Rejected alert with details
- [ ] Rejected episode shows violation categories

**Settings**:
- [ ] Navigate to podcast settings
- [ ] Toggle moderation on/off
- [ ] Verify settings saved
- [ ] Verify success notification

---

### Stage 4: Accessibility Review

**WCAG 2.1 AA Compliance**:
- [ ] Keyboard navigation works (Tab, Enter, Esc)
- [ ] Screen reader announces status badges
- [ ] Touch targets ≥ 44px
- [ ] Color contrast sufficient (check with axe DevTools)
- [ ] Focus indicators visible

---

### Stage 5: Responsive Design

**Test Devices**:
- [ ] Desktop (1920x1080)
- [ ] iPad (768x1024)
- [ ] iPhone 13 (390x844)
- [ ] iPhone SE (375x667)

**Verify**:
- [ ] No horizontal scrolling
- [ ] Tables responsive (stacked on mobile)
- [ ] Buttons accessible on mobile
- [ ] Modals fit screen

---

### Stage 6: Code Quality

```bash
npm run lint
npm run type-check
```

**Requirements**:
- [ ] No ESLint errors
- [ ] No TypeScript errors
- [ ] No console.log statements
- [ ] All components use shadcn/ui patterns

---

## Output: Code Review Report

Create: `docs/reviews/F040-Part3-code-review-report.md`

**Approval Criteria**:
- APPROVED: All E2E tests pass, accessibility verified, responsive
- CHANGES REQUIRED: Minor issues (styling, accessibility)
- REJECTED: E2E tests failing, major accessibility issues

---

**BEGIN REVIEW!**
