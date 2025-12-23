# F097 Agent Launch Prompts

**Feature**: Episode Completion Notifications
**Workflow**: Workflow B - Fast Track
**Estimated Time**: 4-6 hours total

---

## Agent Sequence

```
┌─────────────────────┐
│  1. Backend Agent   │ ─── 2-3 hours
│  (Implementation)   │
└─────────┬───────────┘
          │
          ▼
┌─────────────────────┐
│  2. Frontend Agent  │ ─── 1-2 hours
│  (Implementation)   │
└─────────┬───────────┘
          │
          ▼
┌─────────────────────┐
│  3. Review Agent    │ ─── 30-60 min
│  (Code Review)      │
└─────────┬───────────┘
          │
          ▼
┌─────────────────────┐
│  4. Fixer Agent     │ ─── If review fails
│  (Optional)         │
└─────────────────────┘
```

---

## Phase 1: Launch Backend Implementation Agent

### Prompt

```
You are an AI Developer Agent implementing the backend portion of F097: Episode Completion Notifications for PodForger.

## Context
PodForger is an AI-powered podcast generation platform. Episode generation takes 30-60 minutes. Users need to be notified when their episodes are ready.

## Your Task
Implement the backend notification system following TDD (RED-GREEN-REFACTOR):

1. Create in-app notifications for ALL users when episodes complete
2. Send email notifications ONLY to paid subscribers with preference enabled
3. Enforce rate limiting (configurable, default 5 emails/day per user)
4. Hook into episode completion in audio_tasks.py

## Required Documents
READ THESE BEFORE STARTING:
- Design Document: docs/design/DD-F097-Episode-Notifications.md
- Implementation Prompt: docs/prompts/F097-backend-implementation-prompt.md
- CLAUDE.md for project conventions

## Key Requirements
- TDD: Write tests FIRST, then implementation
- Test coverage >= 85%
- Wrap notification code in try/except (don't fail audio tasks)
- HTML-escape user content in email templates
- Read rate limit from podforger_config, not hardcoded

## Files to Create/Modify
1. database/seed/020_f097_episode_notification_config.sql (NEW)
2. backend/app/services/episode_notification_service.py (NEW)
3. backend/app/services/brevo_email_service.py (MODIFY - add method)
4. backend/app/tasks/audio_tasks.py (MODIFY - add hook)
5. backend/tests/unit/services/test_episode_notification_service.py (NEW)
6. backend/tests/integration/services/test_episode_notification_integration.py (NEW)

## Output
When complete, generate implementation report at:
docs/reports/F097-backend-implementation-report.md

Include:
- Files created/modified
- Test coverage percentage
- Deviations from design
- Manual testing results
```

### Expected Duration
2-3 hours

### Success Criteria
- [ ] Seed file created and tested
- [ ] EpisodeNotificationService implemented
- [ ] Brevo email method added
- [ ] Audio tasks hook implemented
- [ ] All unit tests passing
- [ ] All integration tests passing
- [ ] Coverage >= 85%
- [ ] `ruff check` passes
- [ ] Implementation report generated

---

## Phase 2: Launch Frontend Implementation Agent

### Prompt

```
You are an AI Developer Agent implementing the frontend portion of F097: Episode Completion Notifications for PodForger.

## Context
The backend implementation is complete. Now we need to update the settings page to grey out email notification toggles for free users.

## Your Task
Update the settings page to show Pro-only restrictions:

1. Import and use useUserTier hook
2. Grey out email notification toggles for free users
3. Show "PRO" badge next to disabled toggles
4. Update description text for free users

## Required Documents
READ THESE BEFORE STARTING:
- Design Document: docs/design/DD-F097-Episode-Notifications.md
- Implementation Prompt: docs/prompts/F097-frontend-implementation-prompt.md
- Current settings page: frontend/app/(dashboard)/dashboard/settings/page.tsx

## Key Requirements
- Marketing toggle stays enabled for all users
- Use existing useUserTier hook
- Follow existing component patterns
- Write unit tests for NotificationRow changes
- Write E2E tests for free/pro user scenarios

## Files to Modify
1. frontend/app/(dashboard)/dashboard/settings/page.tsx (MODIFY)
2. frontend/tests/unit/components/settings/NotificationRow.test.tsx (CREATE/MODIFY)
3. frontend/tests/e2e/specs/episode-notifications.spec.ts (CREATE)

## Output
When complete, generate implementation report at:
docs/reports/F097-frontend-implementation-report.md

Include:
- Files modified
- Screenshots (if possible)
- Test results
- Any deviations from design
```

### Expected Duration
1-2 hours

### Success Criteria
- [ ] useUserTier hook integrated
- [ ] NotificationRow updated with proFeature prop
- [ ] Email toggles disabled for free users
- [ ] PRO badge visible for free users
- [ ] Marketing toggle NOT affected
- [ ] Unit tests passing
- [ ] E2E tests passing
- [ ] `npm run type-check` passes
- [ ] `npm run lint` passes
- [ ] Implementation report generated

---

## Phase 3: Launch Code Review Agent

### Prompt

```
You are an AI Code Reviewer Agent reviewing F097: Episode Completion Notifications implementation.

## Context
Both backend and frontend implementations are complete. Review the code for quality, security, and adherence to design.

## Your Task
Review all implementation files against the design document and review checklist.

## Required Documents
READ THESE:
- Design Document: docs/design/DD-F097-Episode-Notifications.md
- Review Prompt: docs/prompts/F097-review-prompt.md
- Backend Implementation Report: docs/reports/F097-backend-implementation-report.md
- Frontend Implementation Report: docs/reports/F097-frontend-implementation-report.md

## Files to Review

### Backend
- database/seed/020_f097_episode_notification_config.sql
- backend/app/services/episode_notification_service.py
- backend/app/services/brevo_email_service.py (changes only)
- backend/app/tasks/audio_tasks.py (changes only)
- backend/tests/unit/services/test_episode_notification_service.py
- backend/tests/integration/services/test_episode_notification_integration.py

### Frontend
- frontend/app/(dashboard)/dashboard/settings/page.tsx (changes only)
- frontend/tests/unit/components/settings/NotificationRow.test.tsx
- frontend/tests/e2e/specs/episode-notifications.spec.ts

## Review Focus
1. CRITICAL: Try/except in audio tasks (must not fail episode completion)
2. CRITICAL: Tier check before sending email
3. CRITICAL: HTML escaping in email template
4. HIGH: Rate limit from config, not hardcoded
5. HIGH: Test coverage >= 85%
6. HIGH: Frontend toggle properly disabled

## Output
Generate code review report at:
docs/reports/F097-code-review-report.md

Decision: PASS or FAIL
- PASS: Zero CRITICAL + Zero HIGH issues
- FAIL: Any CRITICAL or unresolved HIGH
```

### Expected Duration
30-60 minutes

### Success Criteria
- [ ] All files reviewed
- [ ] Security issues identified (if any)
- [ ] Test coverage verified
- [ ] PASS/FAIL decision made
- [ ] Review report generated with actionable feedback

---

## Phase 4: Launch Fixer Agent (If Review Fails)

### Prompt

```
You are an AI Fixer Agent resolving code review issues for F097: Episode Completion Notifications.

## Context
The code review FAILED. You need to fix the identified issues.

## Your Task
1. Read the code review report
2. Fix all CRITICAL and HIGH issues
3. Re-run tests to ensure all pass
4. Document fixes made

## Required Documents
- Failed Code Review Report: docs/reports/F097-code-review-report.md
- Design Document: docs/design/DD-F097-Episode-Notifications.md

## Process
1. For each CRITICAL issue:
   - Understand the problem
   - Implement fix
   - Add/update tests
   - Verify fix works

2. For each HIGH issue:
   - Understand the problem
   - Implement fix
   - Verify fix works

3. Re-run full test suite:
   ```bash
   # Backend
   pytest backend/tests/unit/services/test_episode_notification_service.py -v
   pytest backend/tests/integration/services/test_episode_notification_integration.py -v

   # Frontend
   cd frontend && npm run test
   npm run test:e2e -- episode-notifications
   ```

4. Verify coverage still >= 85%

## Output
After fixing, update the implementation reports with:
- Issues fixed
- Tests added/modified
- Verification results

Then request a NEW code review (return to Phase 3).
```

### Expected Duration
30-60 minutes (per iteration)

### Success Criteria
- [ ] All CRITICAL issues fixed
- [ ] All HIGH issues fixed
- [ ] All tests passing
- [ ] Coverage maintained >= 85%
- [ ] Ready for re-review

---

## Quick Reference

### Commands

**Backend Testing**:
```bash
# Unit tests
pytest backend/tests/unit/services/test_episode_notification_service.py -v

# Integration tests
pytest backend/tests/integration/services/test_episode_notification_integration.py -v

# Coverage
pytest --cov=backend/app/services/episode_notification_service --cov-report=term-missing

# Lint
ruff check backend/
mypy backend/
```

**Frontend Testing**:
```bash
cd frontend

# Unit tests
npm run test

# E2E tests
npm run test:e2e -- episode-notifications

# Type check
npm run type-check

# Lint
npm run lint
```

**Seed Data**:
```bash
# Apply seed
psql -U podforger -d podforger < database/seed/020_f097_episode_notification_config.sql

# Verify
psql -U podforger -d podforger -c "SELECT * FROM podforger_config WHERE module = 'notifications';"
```

---

## Human Checkpoints

### After Backend Implementation
- [ ] Review implementation report
- [ ] Verify seed data applied
- [ ] Quick manual test: Generate test episode (if possible)

### After Frontend Implementation
- [ ] Review implementation report
- [ ] Login as free user - verify toggle disabled
- [ ] Login as pro user - verify toggle enabled

### After Code Review
- [ ] Review the PASS/FAIL decision
- [ ] If FAIL, review issues before launching fixer
- [ ] If PASS, approve for merge

### Before Merge
- [ ] All agents completed successfully
- [ ] All tests passing
- [ ] Manual verification complete
- [ ] Create PR with all changes

---

## Rollback Quick Reference

If issues in production:

**Quick Fix** (disable emails):
```sql
UPDATE podforger_config
SET config_value = '0'
WHERE module = 'notifications'
  AND config_key = 'episode_complete_email_daily_limit';
```

**Full Rollback**:
```bash
git revert <commit-sha>
```

---

**Document End**
