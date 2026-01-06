# Agent Launch Prompts: F106 - Scheduled Episode Visibility

**Feature ID**: F106
**Created**: 2026-01-06
**Workflow**: Workflow A (Full Pipeline)

---

## Phase 1: Backend Implementation Agent

**Copy and paste this prompt to launch the backend implementation:**

```
Implement F106 - Scheduled Episode Visibility (Backend)

Read and follow the implementation prompt: docs/prompts/F106-backend-implementation-prompt.md

Key requirements:
1. Create Alembic migration to rename `published_at` → `public_published_date`
2. Update Episode model to use `public_published_date` and set `published_date`
3. Update episode_tasks.py to pass `scheduled_time` through to episode creation
4. Add `_calculate_published_date()` function to convert scheduled_time + timezone to UTC
5. Update episode_service.py to accept and set `published_date` parameter
6. Add visibility filter: `published_date IS NULL OR published_date <= NOW()`
7. Update audio_tasks.py to defer notifications for future published_date
8. Create notification_tasks.py for deferred notification sending
9. Write unit and integration tests with 85%+ coverage

Follow TDD: Write tests first, then implement.
Generate implementation report: docs/reports/F106-backend-implementation-report.md
```

**Pre-launch checklist:**
- [ ] Design document reviewed: `docs/design/DD-F106-Scheduled-Episode-Visibility.md`
- [ ] Dev environment running: `docker compose up -d`
- [ ] Tests passing: `cd backend && pytest -v`

---

## Phase 2: Frontend Implementation Agent

**Copy and paste this prompt to launch the frontend implementation:**

```
Implement F106 - Scheduled Episode Visibility (Frontend)

Read and follow the implementation prompt: docs/prompts/F106-frontend-implementation-prompt.md

This is a field rename task (breaking API change):

1. Update frontend/lib/types/episode.ts:
   - Rename `publishedAt` → `publicPublishedDate`
   - Ensure `publishedDate` field exists

2. Update frontend/src/types/api/episodes.generated.ts:
   - Rename `published_at` → `public_published_date`
   - Rename `publishedAt` → `publicPublishedDate`

3. Find and update ALL component references:
   - Search: grep -r "publishedAt" frontend/ --include="*.ts" --include="*.tsx"
   - Update each occurrence to use `publicPublishedDate`

4. Update test mocks to use new field names

5. Verify:
   - npm run type-check (must pass)
   - npm run lint (must pass)
   - npm run test (must pass)
   - npm run build (must pass)

Generate implementation report: docs/reports/F106-frontend-implementation-report.md
```

**Pre-launch checklist:**
- [ ] Backend implementation complete
- [ ] Backend server running with new API
- [ ] Frontend builds: `cd frontend && npm run build`

---

## Phase 3: Code Review Agent

**Copy and paste this prompt to launch the code review:**

```
Review F106 - Scheduled Episode Visibility Implementation

Read and follow the code review prompt: docs/prompts/F106-code-review-prompt.md

Review stages:
1. Database Migration - verify column rename and rollback
2. Schema/Model - verify field names match
3. Episode Service - verify published_date handling
4. Task Updates - verify scheduled_time flow
5. Notification Task - verify deferred sending
6. Frontend Types - verify field renames
7. TDD Compliance - run tests, check coverage
8. Security - run Bandit, check for SQL injection
9. Documentation - verify db_datamodel.md updated
10. Performance - verify indexes created

Run all verification commands from the prompt.
Generate PASS/FAIL decision.

Output: docs/reports/F106-code-review-report.md
```

**Pre-launch checklist:**
- [ ] Backend implementation report exists: `docs/reports/F106-backend-implementation-report.md`
- [ ] Frontend implementation report exists: `docs/reports/F106-frontend-implementation-report.md`
- [ ] All tests passing

---

## Phase 4: Fix Issues Agent (If Code Review FAILS)

**Copy and paste this prompt to fix issues found in code review:**

```
Fix F106 Code Review Issues

Read the code review report: docs/reports/F106-code-review-report.md

For each issue found:

1. CRITICAL issues - MUST fix before merge:
   - Migration errors → Fix and test rollback
   - Security vulnerabilities → Apply secure coding fixes
   - Test failures → Debug and fix failing tests
   - Data integrity issues → Ensure no data loss

2. HIGH issues - SHOULD fix before merge:
   - Missing documentation → Update docs/db_datamodel.md
   - Incomplete test coverage → Add missing tests to reach 85%+
   - Type mismatches → Align frontend/backend types

3. MEDIUM issues - CAN defer (document in GitHub issue):
   - Performance optimizations
   - Code style improvements

After fixing:
- Run all tests: `cd backend && pytest -v`
- Run type check: `cd frontend && npm run type-check`
- Run build: `cd frontend && npm run build`

Update the implementation reports with fixes applied.
Request re-review by running Phase 3 again.
```

**Pre-launch checklist:**
- [ ] Code review report exists: `docs/reports/F106-code-review-report.md`
- [ ] Review decision was FAIL
- [ ] Issues are clearly documented with severity levels

---

## Quick Reference

| Phase | Agent Type | Prompt File |
|-------|------------|-------------|
| 1 | Backend | `docs/prompts/F106-backend-implementation-prompt.md` |
| 2 | Frontend | `docs/prompts/F106-frontend-implementation-prompt.md` |
| 3 | Review | `docs/prompts/F106-code-review-prompt.md` |
| 4 | Fix | (use code review report) |

---

## Rollback Commands

If migration fails:
```bash
cd backend && alembic downgrade -1
```

If feature causes issues:
```bash
git revert <commit-hash>
cd backend && alembic downgrade -1
```
