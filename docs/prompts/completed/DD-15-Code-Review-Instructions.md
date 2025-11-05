# DD-15 Code Review Instructions

## Task Overview

You are being asked to perform a comprehensive code review of the **Task Scheduling System (DD-15)** implementation for PodForger. This is a critical infrastructure component that enables:

1. **User-level podcast scheduling** - Users can create recurring episode generation schedules for their own podcasts
2. **Admin-level system scheduling** - Administrators can schedule RSS ingestion, article classification, and other system tasks
3. **Automated task execution** - A scheduler daemon polls the database every 60 seconds and enqueues due tasks

This implementation follows a **dual-permission model** where users have restricted access (podcast episodes only) while admins have full system access (all task types).

---

## Your Mission

Review the implementation to ensure it meets **production-ready standards**:

- ✅ **Security**: Proper authentication, authorization, and input validation
- ✅ **Reliability**: Graceful error handling, no crashes on failures
- ✅ **Quality**: 80%+ test coverage, type hints, docstrings
- ✅ **Correctness**: Dual-permission model enforced, ownership verified
- ✅ **Observability**: Comprehensive structured logging

---

## Required Reading (In Order)

### 1. Design Specification
**File**: `docs/design/DD-15-Task-Scheduling-System.md`

This is the **complete technical specification** for the task scheduling system. Read this first to understand:
- System architecture and components
- Database schema (`scheduled_tasks` table)
- Dual-permission model (user vs admin)
- API design and endpoints
- Task type permissions matrix
- Implementation phases

**Key Sections**:
- **Permission Model** (lines ~50-100): User vs admin access levels
- **Database Schema** (lines ~150-250): `scheduled_tasks` table structure
- **Component Specifications** (lines ~300-800): Detailed function signatures
- **Implementation Plan** (lines ~2800-3000): 4-phase roadmap

---

### 2. Code Review Checklist
**File**: `docs/prompts/DD-15-Code-Review-Prompt.md`

This is your **primary working document**. It contains:
- Detailed checklist for each component (11 sections)
- Expected behavior for every function/endpoint
- Test verification commands
- Security requirements
- Common issues to check
- Estimated timeline: 4-5 hours

**Structure**:
- Section 1-3: Core infrastructure (scheduler service, daemon, schemas)
- Section 4-5: API endpoints (user and admin)
- Section 6-11: Quality aspects (security, testing, observability, etc.)

**How to use it**:
1. Work through sections sequentially
2. Check off each item as you verify it
3. Note any issues found
4. Run verification commands provided
5. Document findings in your review report

---

### 3. Quality Standards Reference
**File**: `CLAUDE.md`

Read the following sections:
- **TDD Enforcement** (lines ~400-550): Test-first requirements, 80%+ coverage mandate
- **Documentation Standards** (lines ~550-700): When to update docs, docstring format
- **Quality Standards**: No TODO comments, no placeholders, complete implementations only

---

### 4. Database Schema Reference
**File**: `docs/db_datamodel.md`

Search for the following tables:
- `scheduled_tasks` (lines ~2100-2200): Core scheduling table structure
- `task_queue` (lines ~1900-2000): Where scheduled tasks get enqueued

**Key fields to understand**:
- `scheduled_tasks.next_run`: When task should execute next
- `scheduled_tasks.is_active`: Whether schedule is active
- `scheduled_tasks.payload_template`: JSON with placeholders (`{date}`, `{timestamp}`)
- `scheduled_tasks.cron_expression`: 5-field cron format

---

## Implementation Files to Review

### Core Infrastructure

**1. TaskScheduler Service**
- **File**: `backend/app/services/task_scheduler.py`
- **Focus**: Lines 422-515 (`process_due_schedules()` method)
- **What to check**:
  - Queries due tasks correctly (`is_active=true AND next_run<=now`)
  - Handles errors gracefully (failed task doesn't stop others)
  - Expands payload placeholders (`{date}`, `{timestamp}`)
  - Updates tracking fields (`last_run`, `run_count`, `next_run`)

**2. Scheduler Daemon**
- **File**: `backend/app/workers/scheduler_daemon.py`
- **Focus**: Lines 92-131 (polling loop)
- **What to check**:
  - Calls `process_due_schedules()` every 60 seconds
  - Graceful shutdown on signals
  - Continues after errors (no crashes)

**3. Pydantic Schemas**
- **File**: `backend/app/schemas/scheduled_task.py`
- **What to check**:
  - `PodcastScheduleCreateRequest`: Validates cron (5 fields)
  - `AdminScheduleCreateRequest`: Validates task_type whitelist
  - Response schemas include all necessary fields

**4. Unit Tests**
- **File**: `backend/tests/unit/tasks/test_task_scheduler.py`
- **Focus**: Lines 492-908 (9 new tests for `process_due_schedules()`)
- **What to check**:
  - All edge cases covered (no due tasks, multiple tasks, errors, etc.)
  - Tests verify behavior, not just coverage
  - Test names descriptive

---

### User-Level APIs

**5. Podcast Schedule Endpoints**
- **File**: `backend/app/api/v1/podcast_schedules.py`
- **Router**: `/api/v1/podcasts/{podcast_id}/schedules`
- **Critical Functions**:
  - `verify_podcast_ownership()` (lines 40-77): **MUST verify on EVERY endpoint**
  - `create_podcast_schedule()` (lines 79-139): Task type MUST be fixed to `episode_generation`
  - All 7 endpoints (CREATE, LIST, GET, UPDATE, DELETE, ACTIVATE, DEACTIVATE)

**What to check**:
- [ ] Ownership verified on ALL endpoints
- [ ] User cannot specify task_type (hardcoded to `episode_generation`)
- [ ] User cannot modify payload_template (hardcoded to `{"podcast_id": X, "date": "{date}"}`)
- [ ] Returns 403 if user doesn't own podcast
- [ ] Returns 404 if podcast/schedule not found
- [ ] Returns 403 if schedule doesn't belong to podcast

---

### Admin-Level APIs

**6. Admin Schedule Endpoints**
- **File**: `backend/app/api/v1/admin_schedules.py`
- **Router**: `/api/v1/admin/schedules`
- **Critical**:
  - Router-level dependency: `dependencies=[Depends(require_admin)]` (line 28)
  - All 7 endpoints require admin role
  - Admin can create ANY task type
  - Admin has full payload_template control

**What to check**:
- [ ] ALL endpoints require admin role (no bypasses)
- [ ] Task types validated: `episode_generation`, `rss_fetch_single`, `rss_fetch_all`, `classify_articles`
- [ ] Admin can access/modify any schedule (not limited to own podcasts)
- [ ] Returns 403 if not admin

---

### Integration

**7. Main Application**
- **File**: `backend/app/main.py`
- **Lines**: 12 (imports), 39-40 (router registration)
- **What to check**:
  - `podcast_schedules` router imported and registered
  - `admin_schedules` router imported and registered

**8. Docker Compose**
- **File**: `backend/docker-compose.yml`
- **Lines**: 137-165 (new `scheduler` service)
- **What to check**:
  - Service named `scheduler` exists
  - Command: `python -m app.workers.scheduler_daemon`
  - Environment variable: `POLL_INTERVAL` (defaults to 60)
  - Health check configured
  - Depends on postgres

---

## Task Type Permission Matrix

**Critical Security Requirement**: Enforce this matrix strictly.

| Task Type | User API | Admin API | Description |
|-----------|----------|-----------|-------------|
| `episode_generation` | ✅ | ✅ | Create podcast episodes |
| `rss_fetch_single` | ❌ | ✅ | Fetch single RSS source |
| `rss_fetch_all` | ❌ | ✅ | Fetch all RSS sources |
| `classify_articles` | ❌ | ✅ | Classify articles |

**Security Violations to Flag**:
- ❌ User can specify `task_type` in request
- ❌ User can create `rss_fetch_*` or `classify_articles` tasks
- ❌ User can modify `payload_template`
- ❌ User can access other users' podcast schedules
- ❌ Non-admin can access `/api/v1/admin/schedules` endpoints

---

## Verification Commands

### Run Tests
```bash
# Run new unit tests
docker exec podforger_api pytest tests/unit/tasks/test_task_scheduler.py::test_process_due_schedules_with_single_due_task -v

# Expected: PASSED

# Run all scheduler tests
docker exec podforger_api pytest tests/unit/tasks/test_task_scheduler.py -v

# Expected: 17 tests passing (9 new + 8 existing)
```

### Check Services Running
```bash
# Check all services
docker-compose ps

# Expected: api, worker, scheduler, postgres all "Up" and healthy

# Check scheduler logs
docker logs -f podforger_scheduler

# Expected: "scheduler_daemon_starting" message
```

### Test API Endpoints
```bash
# Test user API (requires valid JWT token)
curl -X POST http://localhost:8000/api/v1/podcasts/1/schedules \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"cron_expression": "0 9 * * *", "description": "Daily at 9 AM"}'

# Expected: 201 Created with schedule_id

# Test admin API (requires admin JWT token)
curl -X POST http://localhost:8000/api/v1/admin/schedules \
  -H "Authorization: Bearer ADMIN_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "task_type": "rss_fetch_single",
    "payload_template": {"source_id": 1},
    "cron_expression": "0 */6 * * *"
  }'

# Expected: 201 Created with schedule_id
```

### Check Linting
```bash
# Run ruff
docker exec podforger_api ruff check backend/app/services/task_scheduler.py
docker exec podforger_api ruff check backend/app/api/v1/podcast_schedules.py
docker exec podforger_api ruff check backend/app/api/v1/admin_schedules.py

# Expected: No errors

# Run black
docker exec podforger_api black --check backend/app/

# Expected: All files formatted correctly
```

---

## Review Deliverables

Please provide a **structured review report** with the following sections:

### 1. Executive Summary
- Overall assessment (PASS/FAIL/NEEDS WORK)
- Critical issues found (count)
- Important issues found (count)
- Estimated time to fix issues

### 2. Detailed Findings

For each issue found, provide:

**Issue ID**: DD15-CRIT-001 (Critical), DD15-IMP-001 (Important), DD15-OPT-001 (Optional)

**Category**: Security | Correctness | Quality | Performance | Testing

**Severity**: Critical | Important | Nice-to-Have

**Location**: File path and line numbers

**Description**: Clear description of the issue

**Current Behavior**: What happens now

**Expected Behavior**: What should happen

**Fix Recommendation**: Specific code changes or approach

**Example**:
```
Issue ID: DD15-CRIT-001
Category: Security
Severity: Critical
Location: backend/app/api/v1/podcast_schedules.py:85-90
Description: Missing ownership verification on create_podcast_schedule endpoint
Current Behavior: Any authenticated user can create schedules for any podcast
Expected Behavior: Only podcast owners can create schedules for their podcasts
Fix Recommendation: Call verify_podcast_ownership() before creating schedule
```

### 3. Test Coverage Report
- Overall coverage percentage
- Files with <80% coverage
- Missing test scenarios
- Edge cases not covered

### 4. Security Assessment
- Authentication/authorization issues
- Input validation gaps
- SQL injection risks
- Sensitive data exposure

### 5. Code Quality Assessment
- Type hints coverage
- Docstring completeness
- Linting issues
- Code style violations

### 6. Positive Findings
- What was implemented well
- Good patterns to recognize
- Areas that exceed standards

### 7. Recommendations
- Priority order for fixes (Critical → Important → Optional)
- Suggested improvements beyond issues found
- Documentation updates needed

---

## Review Timeline

**Estimated Time**: 4-5 hours

| Phase | Time | Activity |
|-------|------|----------|
| Setup & Reading | 30 min | Read specs, set up environment |
| Core Infrastructure | 50 min | Review scheduler service, daemon, schemas |
| User APIs | 45 min | Review 7 user endpoints |
| Admin APIs | 45 min | Review 7 admin endpoints |
| Security & Auth | 30 min | Verify permissions, validation |
| Testing | 30 min | Run tests, check coverage |
| Quality | 20 min | Linting, type hints, docstrings |
| Functional Testing | 30 min | E2E workflow verification |
| Report Writing | 30 min | Document findings |

---

## Success Criteria

The implementation passes review if ALL of the following are true:

1. ✅ All 17 unit tests passing
2. ✅ Test coverage ≥80% for all DD-15 files
3. ✅ Zero critical security issues
4. ✅ Dual-permission model correctly enforced
5. ✅ Ownership verification on all user endpoints
6. ✅ Admin role required on all admin endpoints
7. ✅ Graceful error handling (no crashes)
8. ✅ Comprehensive structured logging
9. ✅ No TODO comments in implementation
10. ✅ All linting passes (ruff, black, mypy)
11. ✅ Scheduler daemon runs and processes tasks
12. ✅ E2E workflow works (create schedule → task queued)

---

## Questions or Issues?

If you encounter any blockers or need clarification:

1. Check the design spec: `docs/design/DD-15-Task-Scheduling-System.md`
2. Review the code review checklist: `docs/prompts/DD-15-Code-Review-Prompt.md`
3. Check quality standards: `CLAUDE.md`
4. If still unclear, document the question in your review report

---

## Contact

**Implementation Phase**: Completed (4 phases, all tasks done)

**Awaiting**: Your comprehensive code review

**Next Steps After Review**:
1. Implementation team addresses critical/important issues
2. Re-run tests after fixes
3. Final verification
4. Merge to main branch
5. Deploy to staging for integration testing

---

**Good luck with the review! Focus on security (dual-permission model), reliability (error handling), and quality (tests, types, docs). The scheduling system is critical infrastructure - it must be rock-solid.**
