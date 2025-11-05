# DD-15 Code Review Prompt: Task Scheduling System

## Role & Context

**Elite Code Review Agent** reviewing **Task Scheduling System (DD-15)** for PodForger. Ensure dual-permission model (user vs admin), cron-based scheduling accuracy, graceful error handling, and comprehensive test coverage.

## Required Reading

1. `docs/design/DD-15-Task-Scheduling-System.md` - Complete specification
2. `docs/db_datamodel.md` - `scheduled_tasks` and `task_queue` tables
3. `CLAUDE.md` - Quality standards and TDD requirements

## Review Checklist

### 1. Core Scheduling Service (30 min)

**TaskScheduler** (`backend/app/services/task_scheduler.py`):
- [ ] `process_due_schedules(current_time)` - Query and process due scheduled tasks
- [ ] Queries: `is_active = true AND next_run <= current_time`
- [ ] Orders by `next_run` (oldest first)
- [ ] Expands payload placeholders: `{date}`, `{timestamp}`
- [ ] Enqueues with priority=4
- [ ] Updates: `last_run`, `run_count`, `last_task_id`, `next_run`
- [ ] Returns count of successfully processed tasks

**Graceful Error Handling**:
- [ ] Failed task processing → logs error, continues with other tasks
- [ ] Transaction rollback on individual task failure
- [ ] Database errors → logged but don't crash daemon
- [ ] Invalid cron expressions → ValueError raised

**Payload Template Expansion**:
- [ ] `{date}` → `YYYY-MM-DD` format (current date)
- [ ] `{timestamp}` → ISO 8601 format (current timestamp)
- [ ] Recursive expansion (nested dicts, lists)
- [ ] Static values preserved unchanged

**Tests** (`tests/unit/tasks/test_task_scheduler.py`):
- [ ] test_process_due_schedules_with_no_due_tasks()
- [ ] test_process_due_schedules_with_single_due_task()
- [ ] test_process_due_schedules_with_multiple_due_tasks()
- [ ] test_process_due_schedules_skips_inactive_tasks()
- [ ] test_process_due_schedules_handles_execution_errors_gracefully()
- [ ] test_process_due_schedules_expands_payload_placeholders()
- [ ] test_process_due_schedules_recalculates_next_run_correctly()
- [ ] test_process_due_schedules_default_current_time()

**Verification**:
```bash
# Run TaskScheduler tests
docker exec podforger_api pytest tests/unit/tasks/test_task_scheduler.py -v

# Expected: 17 tests passing (9 new + 8 existing)
```

---

### 2. Scheduler Daemon (20 min)

**SchedulerDaemon** (`backend/app/workers/scheduler_daemon.py`):
- [ ] Polls every 60 seconds (configurable via `POLL_INTERVAL`)
- [ ] Calls `scheduler.process_due_schedules(now)`
- [ ] Logs processed schedule count when `due_count > 0`
- [ ] Graceful shutdown on SIGTERM/SIGINT
- [ ] Continues polling after errors

**Daemon Lifecycle**:
- [ ] `start()` → Sets up signal handlers, starts polling loop
- [ ] `_run_scheduler_loop()` → Infinite loop with sleep
- [ ] `_signal_handler()` → Sets `should_stop = True`
- [ ] `shutdown()` → Closes database connections

**Error Handling**:
- [ ] Loop errors → logged, sleep, continue (no crash)
- [ ] Database errors → logged, sleep, continue
- [ ] Task processing errors → handled by TaskScheduler

**Logging**:
- [ ] "scheduler_daemon_initialized" with `daemon_id`, `poll_interval`
- [ ] "scheduler_daemon_starting" on startup
- [ ] "scheduler_daemon_processed_schedules" when `due_count > 0`
- [ ] "scheduler_daemon_loop_error" on exceptions
- [ ] "scheduler_daemon_shutdown_complete" on clean exit

**Verification**:
```bash
# Check daemon is running
docker ps | grep podforger_scheduler

# Check logs
docker logs -f podforger_scheduler

# Expected: "scheduler_daemon_starting" message
```

---

### 3. Pydantic Schemas (15 min)

**Schemas** (`backend/app/schemas/scheduled_task.py`):

**PodcastScheduleCreateRequest**:
- [ ] `cron_expression: str` - Validated (5 fields)
- [ ] `description: Optional[str]` - Max 200 chars
- [ ] `is_active: bool` - Defaults to True
- [ ] Validator ensures cron has 5 fields

**PodcastScheduleUpdateRequest**:
- [ ] `cron_expression: Optional[str]`
- [ ] `description: Optional[str]`
- [ ] Validator for cron if provided

**PodcastScheduleResponse**:
- [ ] `schedule_id`, `podcast_id`, `task_type`
- [ ] `cron_expression`, `description`, `is_active`
- [ ] `next_run`, `last_run`, `run_count`, `created_at`
- [ ] `from_attributes = True` config

**AdminScheduleCreateRequest**:
- [ ] `task_type: str` - Validated against allowed types
- [ ] `payload_template: dict`
- [ ] `cron_expression: str` - Validated (5 fields)
- [ ] `description: Optional[str]`
- [ ] `is_active: bool`
- [ ] Validator: task_type in [episode_generation, rss_fetch_single, rss_fetch_all, classify_articles]

**AdminScheduleUpdateRequest**:
- [ ] All fields optional
- [ ] Validators for cron if provided

**AdminScheduleResponse**:
- [ ] Includes `payload_template` (not in podcast response)
- [ ] Includes `last_task_id` (not in podcast response)
- [ ] All other fields same as PodcastScheduleResponse

**Verification**:
```bash
# Check schema import works
python -c "from app.schemas.scheduled_task import *; print('OK')"
```

---

### 4. User-Level Podcast Scheduling APIs (45 min)

**Complete Endpoint List** (`/api/v1/podcasts/{podcast_id}/schedules`):
- [ ] `POST /` - Create episode schedule
- [ ] `GET /` - List podcast schedules
- [ ] `GET /{schedule_id}` - Get schedule details
- [ ] `PATCH /{schedule_id}` - Update cron/description
- [ ] `DELETE /{schedule_id}` - Delete schedule
- [ ] `POST /{schedule_id}/activate` - Resume schedule
- [ ] `POST /{schedule_id}/deactivate` - Pause schedule

**Authorization** (`verify_podcast_ownership`):
- [ ] Requires authentication (`get_current_user`)
- [ ] Fetches podcast from database
- [ ] Returns 404 if podcast not found
- [ ] Verifies user ownership (TODO: UserPodcast role check)
- [ ] Returns 403 if user doesn't own podcast
- [ ] Applied to ALL endpoints

**Task Type Restriction**:
- [ ] Only `episode_generation` task type allowed
- [ ] Payload template FIXED: `{"podcast_id": X, "date": "{date}"}`
- [ ] Users cannot specify custom task types
- [ ] Users cannot modify payload template

**CREATE** - `POST /`:
- [ ] Validates cron expression (via Pydantic)
- [ ] Creates schedule with fixed task_type and payload
- [ ] Returns 201 with PodcastScheduleResponse
- [ ] Returns 400 on invalid cron
- [ ] Returns 403 if not owner
- [ ] Returns 404 if podcast not found

**LIST** - `GET /`:
- [ ] Queries schedules for podcast
- [ ] Filters: `task_type = episode_generation AND payload_template.podcast_id = {podcast_id}`
- [ ] Orders by `created_at DESC`
- [ ] Returns list of PodcastScheduleResponse
- [ ] Returns empty list if no schedules

**GET** - `GET /{schedule_id}`:
- [ ] Fetches specific schedule
- [ ] Verifies schedule belongs to podcast (`payload_template.podcast_id`)
- [ ] Returns 403 if schedule doesn't belong to podcast
- [ ] Returns 404 if schedule not found

**UPDATE** - `PATCH /{schedule_id}`:
- [ ] Updates `cron_expression` if provided (via TaskScheduler)
- [ ] Updates `description` if provided
- [ ] Returns updated PodcastScheduleResponse
- [ ] Returns 400 on invalid cron
- [ ] Returns 403 if not owner
- [ ] Returns 404 if schedule not found

**DELETE** - `DELETE /{schedule_id}`:
- [ ] Calls `scheduler.delete_scheduled_task()`
- [ ] Returns 204 No Content
- [ ] Returns 403 if not owner
- [ ] Returns 404 if schedule not found

**ACTIVATE** - `POST /{schedule_id}/activate`:
- [ ] Calls `scheduler.activate_scheduled_task()`
- [ ] Recalculates `next_run`
- [ ] Returns updated PodcastScheduleResponse
- [ ] Returns 403 if not owner
- [ ] Returns 404 if schedule not found

**DEACTIVATE** - `POST /{schedule_id}/deactivate`:
- [ ] Calls `scheduler.deactivate_scheduled_task()`
- [ ] Sets `is_active = false`
- [ ] Returns updated PodcastScheduleResponse
- [ ] Returns 403 if not owner
- [ ] Returns 404 if schedule not found

**Logging**:
- [ ] "api_create_podcast_schedule" with user_id, podcast_id, cron
- [ ] "podcast_schedule_created" with schedule_id, next_run
- [ ] "api_list_podcast_schedules" with count
- [ ] "podcast_schedule_updated" with updated fields
- [ ] "podcast_schedule_deleted" on deletion
- [ ] "podcast_schedule_activated/deactivated" with next_run

**Verification**:
```bash
# Test user API (requires authentication)
# 1. Create schedule
curl -X POST http://localhost:8000/api/v1/podcasts/1/schedules \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{"cron_expression": "0 9 * * *", "description": "Daily at 9 AM"}'

# Expected: 201, schedule_id returned

# 2. List schedules
curl http://localhost:8000/api/v1/podcasts/1/schedules \
  -H "Authorization: Bearer {token}"

# Expected: 200, array with 1 schedule

# 3. Deactivate schedule
curl -X POST http://localhost:8000/api/v1/podcasts/1/schedules/1/deactivate \
  -H "Authorization: Bearer {token}"

# Expected: 200, is_active = false
```

---

### 5. Admin-Level System Scheduling APIs (45 min)

**Complete Endpoint List** (`/api/v1/admin/schedules`):
- [ ] `POST /` - Create system schedule
- [ ] `GET /` - List all schedules (filterable)
- [ ] `GET /{schedule_id}` - Get schedule details
- [ ] `PATCH /{schedule_id}` - Update schedule
- [ ] `DELETE /{schedule_id}` - Delete schedule
- [ ] `POST /{schedule_id}/activate` - Activate
- [ ] `POST /{schedule_id}/deactivate` - Deactivate

**Authorization**:
- [ ] ALL endpoints require `require_admin` dependency
- [ ] Router-level: `dependencies=[Depends(require_admin)]`
- [ ] Returns 403 if user is not admin
- [ ] Admin role checked via RBACService

**Task Type Flexibility**:
- [ ] Allows: `episode_generation`, `rss_fetch_single`, `rss_fetch_all`, `classify_articles`
- [ ] Validated via Pydantic validator
- [ ] Admin can specify ANY allowed task type
- [ ] Admin has full payload_template control

**CREATE** - `POST /`:
- [ ] Accepts AdminScheduleCreateRequest
- [ ] Validates task_type (via Pydantic)
- [ ] Creates schedule with provided parameters
- [ ] Returns 201 with AdminScheduleResponse
- [ ] Returns 400 on invalid cron or task_type
- [ ] Returns 403 if not admin

**LIST** - `GET /`:
- [ ] Query params: `task_type` (filter), `active_only` (filter)
- [ ] Orders by `created_at DESC`
- [ ] Returns all schedules if no filters
- [ ] Returns filtered schedules if filters provided
- [ ] Returns AdminScheduleResponse (includes payload_template, last_task_id)

**GET** - `GET /{schedule_id}`:
- [ ] Fetches any schedule (not limited to specific podcast)
- [ ] Returns 404 if not found
- [ ] Returns AdminScheduleResponse

**UPDATE** - `PATCH /{schedule_id}`:
- [ ] Updates `cron_expression` if provided
- [ ] Updates `description` if provided
- [ ] Updates `payload_template` if provided
- [ ] Returns updated AdminScheduleResponse
- [ ] Returns 400 on invalid cron
- [ ] Returns 404 if not found

**DELETE** - `DELETE /{schedule_id}`:
- [ ] Deletes any schedule
- [ ] Returns 204 No Content
- [ ] Returns 404 if not found

**ACTIVATE/DEACTIVATE**:
- [ ] Same as user endpoints but admin-only
- [ ] Works on any schedule (not limited to podcasts)

**Logging**:
- [ ] "api_create_admin_schedule" with admin_id, task_type, cron
- [ ] "admin_schedule_created" with schedule_id, next_run
- [ ] "api_list_admin_schedules" with filters, count
- [ ] "admin_schedule_updated" with updated fields
- [ ] "admin_schedule_deleted" with schedule_id, task_type
- [ ] "admin_schedule_activated/deactivated" with next_run

**Verification**:
```bash
# Test admin API (requires admin role)
# 1. Create RSS fetch schedule
curl -X POST http://localhost:8000/api/v1/admin/schedules \
  -H "Authorization: Bearer {admin_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "task_type": "rss_fetch_single",
    "payload_template": {"source_id": 1},
    "cron_expression": "0 */6 * * *",
    "description": "Fetch RSS every 6 hours"
  }'

# Expected: 201, schedule_id returned

# 2. List all schedules
curl http://localhost:8000/api/v1/admin/schedules \
  -H "Authorization: Bearer {admin_token}"

# Expected: 200, array of all schedules

# 3. Filter by task type
curl http://localhost:8000/api/v1/admin/schedules?task_type=rss_fetch_single \
  -H "Authorization: Bearer {admin_token}"

# Expected: 200, filtered array
```

---

### 6. Docker Integration (20 min)

**docker-compose.yml**:
- [ ] New `scheduler` service defined
- [ ] Container name: `podforger_scheduler`
- [ ] Uses same Dockerfile as API/worker
- [ ] Command: `python -m app.workers.scheduler_daemon`

**Environment Variables**:
- [ ] `DATABASE_URL` - PostgreSQL connection
- [ ] `POLL_INTERVAL` - Defaults to 60 seconds
- [ ] `ENVIRONMENT` - Set to "development"

**Configuration**:
- [ ] `depends_on: postgres (condition: service_healthy)`
- [ ] `restart: unless-stopped` - Auto-restart on failure
- [ ] Shares `podforger-network`
- [ ] Volume mount: `./app:/app/app` for hot reload

**Health Check**:
- [ ] Test: `ps aux | grep scheduler_daemon | grep -v grep`
- [ ] Interval: 60s
- [ ] Timeout: 10s
- [ ] Retries: 3
- [ ] Start period: 10s

**Verification**:
```bash
# Start scheduler service
docker-compose up --build scheduler

# Check service running
docker ps | grep podforger_scheduler

# Expected: Container running, healthy status

# Check logs
docker logs -f podforger_scheduler

# Expected: "scheduler_daemon_starting" message

# Check process inside container
docker exec podforger_scheduler ps aux | grep scheduler_daemon

# Expected: Process running
```

---

### 7. Error Handling (20 min)

**User API Error Scenarios**:
- [ ] Invalid cron expression → 400 "Invalid cron expression: ..."
- [ ] Podcast not found → 404 "Podcast {id} not found"
- [ ] Not podcast owner → 403 "Unauthorized"
- [ ] Schedule not found → 404 "Schedule {id} not found"
- [ ] Schedule doesn't belong to podcast → 403 "Schedule does not belong to this podcast"
- [ ] Unauthenticated → 401 "Not authenticated"

**Admin API Error Scenarios**:
- [ ] Not admin → 403 "Admin access required"
- [ ] Invalid task_type → 400 "Invalid task type. Must be one of: ..."
- [ ] Invalid cron expression → 400 "Invalid cron expression: ..."
- [ ] Schedule not found → 404 "Schedule {id} not found"
- [ ] Unauthenticated → 401 "Not authenticated"

**Scheduler Service Errors**:
- [ ] Task enqueue failure → Log error, continue with other tasks
- [ ] Database error during processing → Rollback, log, continue
- [ ] Invalid cron in database → Skip task, log warning
- [ ] Payload template expansion error → Skip task, log error

**Verification**:
```bash
# Test error responses
# 1. Invalid cron
curl -X POST http://localhost:8000/api/v1/podcasts/1/schedules \
  -H "Authorization: Bearer {token}" \
  -d '{"cron_expression": "invalid"}'

# Expected: 400, "Cron expression must have 5 fields"

# 2. Unauthorized podcast access
curl http://localhost:8000/api/v1/podcasts/999/schedules \
  -H "Authorization: Bearer {token}"

# Expected: 404 or 403
```

---

### 8. Security (30 min)

**Authentication**:
- [ ] All user endpoints require `get_current_user`
- [ ] All admin endpoints require `require_admin`
- [ ] JWT token validation
- [ ] No endpoints accessible without auth

**Authorization**:
- [ ] User endpoints: `verify_podcast_ownership()` checks ownership
- [ ] Admin endpoints: `require_admin` checks admin role
- [ ] User cannot access other users' podcast schedules
- [ ] User cannot create admin task types
- [ ] Admin can access all schedules

**Input Validation**:
- [ ] Cron expressions validated (5 fields)
- [ ] Task types validated (whitelist)
- [ ] Payload templates validated (dict type)
- [ ] Description length limited (200 chars)
- [ ] All inputs via Pydantic schemas

**SQL Injection Prevention**:
- [ ] All queries use SQLAlchemy ORM
- [ ] No raw SQL queries
- [ ] Parameterized queries only

**Sensitive Data**:
- [ ] No passwords in logs
- [ ] No JWT tokens in logs
- [ ] User IDs logged for audit
- [ ] Podcast IDs logged for tracking

**Security Tests**:
- [ ] test_unauthorized_access_denied()
- [ ] test_non_owner_cannot_access_schedules()
- [ ] test_non_admin_cannot_access_admin_endpoints()
- [ ] test_invalid_task_type_rejected()

**Verification**:
```bash
# Test unauthorized access
curl http://localhost:8000/api/v1/podcasts/1/schedules

# Expected: 401 Unauthorized

# Test non-admin access to admin endpoint
curl http://localhost:8000/api/v1/admin/schedules \
  -H "Authorization: Bearer {user_token}"

# Expected: 403 Forbidden
```

---

### 9. Observability (25 min)

**Logging** (All operations use structlog):

**User Operations**:
- [ ] "api_create_podcast_schedule": podcast_id, user_id, cron
- [ ] "podcast_schedule_created": schedule_id, podcast_id, user_id, next_run
- [ ] "api_list_podcast_schedules": podcast_id, user_id, count
- [ ] "podcast_schedule_updated": schedule_id, podcast_id, user_id, updated_fields
- [ ] "podcast_schedule_deleted": schedule_id, podcast_id, user_id
- [ ] "podcast_schedule_activated/deactivated": schedule_id, podcast_id, user_id, next_run

**Admin Operations**:
- [ ] "api_create_admin_schedule": admin_id, task_type, cron
- [ ] "admin_schedule_created": schedule_id, admin_id, task_type, next_run
- [ ] "api_list_admin_schedules": admin_id, filters, count
- [ ] "admin_schedule_updated": schedule_id, admin_id, updated_fields
- [ ] "admin_schedule_deleted": schedule_id, admin_id, task_type

**Scheduler Daemon**:
- [ ] "scheduler_daemon_initialized": daemon_id, poll_interval
- [ ] "scheduler_daemon_starting": daemon_id
- [ ] "scheduler_daemon_processed_schedules": daemon_id, due_count, timestamp
- [ ] "scheduler_daemon_loop_error": daemon_id, error, error_type
- [ ] "scheduler_daemon_shutdown_complete": daemon_id

**Task Processing**:
- [ ] "scheduled_task_processed": schedule_id, task_id, task_type, run_count, next_run
- [ ] "scheduled_task_processing_failed": schedule_id, task_type, error
- [ ] "due_schedules_processed": current_time, total_due, processed, failed

**Error Logging**:
- [ ] All errors logged with `exc_info=True` for stack traces
- [ ] Error messages include: schedule_id, task_type, error details
- [ ] Warning for ownership/permission failures

**No Sensitive Data**:
- [ ] No passwords logged
- [ ] No JWT tokens logged
- [ ] No full payload templates logged (may contain sensitive data)
- [ ] User IDs logged (not emails/passwords)

**Verification**:
```bash
# Check logs contain expected fields
docker logs podforger_scheduler 2>&1 | grep "scheduled_task_processed"

# Expected: JSON logs with schedule_id, task_id, next_run

docker logs podforger_api 2>&1 | grep "podcast_schedule_created"

# Expected: JSON logs with podcast_id, user_id, schedule_id
```

---

### 10. Test Coverage (30 min)

**Test Files**:
- [ ] `tests/unit/tasks/test_task_scheduler.py` - 17 tests (9 new + 8 existing)
- [ ] `tests/unit/schemas/test_scheduled_task_schemas.py` - Schema validation tests (TODO)
- [ ] `tests/integration/test_podcast_schedules_api.py` - User endpoint tests (TODO)
- [ ] `tests/integration/test_admin_schedules_api.py` - Admin endpoint tests (TODO)
- [ ] `tests/security/test_schedule_authorization.py` - Security tests (TODO)

**Coverage Requirements**:
- [ ] `app/services/task_scheduler.py` - `process_due_schedules()` ≥90%
- [ ] `app/api/v1/podcast_schedules.py` ≥80%
- [ ] `app/api/v1/admin_schedules.py` ≥80%
- [ ] `app/schemas/scheduled_task.py` ≥80%
- [ ] Overall DD-15 code coverage ≥80%

**Critical Paths Tested**:
- [ ] Schedule creation (user and admin)
- [ ] Schedule processing by daemon
- [ ] Ownership verification
- [ ] Admin authorization
- [ ] Error handling (graceful failures)
- [ ] Payload placeholder expansion
- [ ] Next_run recalculation

**Edge Cases**:
- [ ] No due tasks
- [ ] Multiple simultaneous due tasks
- [ ] Inactive tasks (should skip)
- [ ] Failed task processing (should continue)
- [ ] Invalid cron expressions
- [ ] Missing podcast
- [ ] Schedule doesn't belong to podcast

**Verification**:
```bash
# Run all DD-15 tests with coverage
docker exec podforger_api pytest \
  tests/unit/tasks/test_task_scheduler.py \
  tests/unit/schemas/test_scheduled_task_schemas.py \
  tests/integration/test_podcast_schedules_api.py \
  tests/integration/test_admin_schedules_api.py \
  --cov=app.services.task_scheduler \
  --cov=app.api.v1.podcast_schedules \
  --cov=app.api.v1.admin_schedules \
  --cov=app.schemas.scheduled_task \
  --cov-report=term-missing

# Expected: ≥80% coverage for all modules
```

---

### 11. Code Quality (20 min)

**Type Hints**:
- [ ] All function parameters annotated
- [ ] All return types specified
- [ ] `Optional[T]` for nullable types
- [ ] `list[T]`, `dict[K, V]` modern syntax (Python 3.11+)
- [ ] No `Any` types without justification

**Docstrings**:
- [ ] All public methods have Google-style docstrings
- [ ] Args documented with types
- [ ] Returns documented
- [ ] Raises documented
- [ ] Examples included for complex methods

**Code Style**:
- [ ] snake_case for variables/functions (Python)
- [ ] PascalCase for classes (Python)
- [ ] No TODO comments
- [ ] No placeholder implementations (raise NotImplementedError)
- [ ] No commented-out code
- [ ] Consistent error handling patterns

**DRY Principle**:
- [ ] No duplicate ownership verification logic
- [ ] Shared helper functions where appropriate
- [ ] Reuse TaskScheduler methods

**Naming**:
- [ ] Clear, descriptive names
- [ ] `verify_podcast_ownership` (action-based)
- [ ] `process_due_schedules` (clear intent)
- [ ] `cron_expression` (unambiguous)

**Linting**:
```bash
# Run linting checks
docker exec podforger_api ruff check app/services/task_scheduler.py
docker exec podforger_api ruff check app/api/v1/podcast_schedules.py
docker exec podforger_api ruff check app/api/v1/admin_schedules.py
docker exec podforger_api ruff check app/schemas/scheduled_task.py

# Expected: No errors

docker exec podforger_api black --check app/
# Expected: All files formatted

docker exec podforger_api mypy app/services/task_scheduler.py
# Expected: No type errors
```

---

## Review Process

### Automated Checks
```bash
# 1. Run all tests
docker exec podforger_api pytest tests/unit/tasks/test_task_scheduler.py -v

# Expected: 17 tests passing

# 2. Check test coverage
docker exec podforger_api pytest tests/ \
  --cov=app.services.task_scheduler \
  --cov=app.api.v1.podcast_schedules \
  --cov=app.api.v1.admin_schedules \
  --cov-report=term-missing

# Expected: ≥80% coverage

# 3. Run linting
docker exec podforger_api ruff check app/
docker exec podforger_api black --check app/
docker exec podforger_api mypy app/

# Expected: No errors
```

### Functional Testing
```bash
# 1. Start all services
docker-compose up --build

# Expected: api, worker, scheduler, postgres all healthy

# 2. Create user schedule
curl -X POST http://localhost:8000/api/v1/podcasts/1/schedules \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "cron_expression": "0 9 * * *",
    "description": "Daily episode at 9 AM"
  }'

# Expected: 201, schedule_id returned, next_run calculated

# 3. Create admin schedule
curl -X POST http://localhost:8000/api/v1/admin/schedules \
  -H "Authorization: Bearer {admin_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "task_type": "rss_fetch_single",
    "payload_template": {"source_id": 1},
    "cron_expression": "0 */6 * * *",
    "description": "Fetch RSS every 6 hours"
  }'

# Expected: 201, schedule created with correct payload

# 4. Check scheduler daemon processing
docker logs -f podforger_scheduler

# Expected: "scheduler_daemon_processed_schedules" logs appear every 60s when tasks due
```

### Integration Testing
```bash
# Complete workflow: Create schedule → Wait for execution → Verify task queued

# 1. Create schedule due in 1 minute
curl -X POST http://localhost:8000/api/v1/podcasts/1/schedules \
  -H "Authorization: Bearer {token}" \
  -d '{"cron_expression": "* * * * *", "description": "Every minute"}'

# 2. Wait 60-120 seconds

# 3. Check task_queue table
docker exec podforger_postgres psql -U podforger -d podforger \
  -c "SELECT * FROM task_queue WHERE task_type='episode_generation' ORDER BY created_at DESC LIMIT 1;"

# Expected: New task with payload {"podcast_id": 1, "date": "YYYY-MM-DD"}

# 4. Check scheduled_tasks updated
docker exec podforger_postgres psql -U podforger -d podforger \
  -c "SELECT schedule_id, run_count, last_run, next_run FROM scheduled_tasks WHERE schedule_id=1;"

# Expected: run_count=1, last_run=recent, next_run=1 minute later
```

---

## Success Criteria

**All checks must pass**:

1. ✅ `process_due_schedules()` implemented correctly
2. ✅ Scheduler daemon polls and processes tasks
3. ✅ User-level podcast scheduling APIs working
4. ✅ Admin-level system scheduling APIs working
5. ✅ Dual-permission model enforced (user vs admin)
6. ✅ Ownership verification on all user endpoints
7. ✅ Admin role required for admin endpoints
8. ✅ Error handling comprehensive and graceful
9. ✅ Payload placeholder expansion working
10. ✅ Cron expression validation working
11. ✅ Security requirements met (auth, authz, input validation)
12. ✅ Test coverage ≥80% for all DD-15 code
13. ✅ All 17 unit tests passing
14. ✅ Observability implemented (structured logging)
15. ✅ Code quality standards met
16. ✅ Linting passes (ruff, black, mypy)
17. ✅ Docker integration working (scheduler service running)
18. ✅ Functional testing passes (E2E workflow)

---

## Common Issues to Check

### Critical Issues (Must Fix)
- [ ] Missing authentication on user endpoints
- [ ] Missing admin role check on admin endpoints
- [ ] User can access other users' schedules
- [ ] User can create admin task types (rss_fetch, classify)
- [ ] User can modify payload_template
- [ ] Scheduler daemon crashes on errors
- [ ] Failed task stops all processing
- [ ] SQL injection vulnerabilities (raw SQL)
- [ ] Sensitive data in logs (tokens, passwords)
- [ ] Test coverage <80%
- [ ] Failing tests
- [ ] TODO comments in implementation
- [ ] Scheduler service not in docker-compose

### Important Issues (Should Fix)
- [ ] Inefficient database queries (missing indexes)
- [ ] Missing docstrings on public methods
- [ ] Inconsistent error messages
- [ ] Missing edge case tests
- [ ] Inadequate logging (missing fields)
- [ ] No health check for scheduler
- [ ] Hardcoded poll interval (not configurable)
- [ ] Missing type hints

### Nice-to-Have Improvements
- [ ] Could add pagination to list endpoints
- [ ] Could add timezone support for cron
- [ ] Could add schedule execution history endpoint
- [ ] Could add bulk schedule operations
- [ ] Could optimize JSONB queries for payload_template

---

## Review Timeline

**Total Time**: 4-5 hours

| Section | Time |
|---------|------|
| Core Scheduling Service | 30 min |
| Scheduler Daemon | 20 min |
| Pydantic Schemas | 15 min |
| User APIs | 45 min |
| Admin APIs | 45 min |
| Docker Integration | 20 min |
| Error Handling | 20 min |
| Security | 30 min |
| Observability | 25 min |
| Test Coverage | 30 min |
| Code Quality | 20 min |
| Functional Testing | 30 min |

---

## References

- **Design Document**: `docs/design/DD-15-Task-Scheduling-System.md`
- **Database Schema**: `docs/db_datamodel.md` (scheduled_tasks, task_queue tables)
- **Quality Standards**: `CLAUDE.md`
- **Task Scheduler Service**: `backend/app/services/task_scheduler.py`
- **Scheduler Daemon**: `backend/app/workers/scheduler_daemon.py`
- **User APIs**: `backend/app/api/v1/podcast_schedules.py`
- **Admin APIs**: `backend/app/api/v1/admin_schedules.py`
- **Schemas**: `backend/app/schemas/scheduled_task.py`

---

## Task Type Permission Matrix

| Task Type | User API | Admin API | Description |
|-----------|----------|-----------|-------------|
| `episode_generation` | ✅ | ✅ | Create podcast episodes |
| `rss_fetch_single` | ❌ | ✅ | Fetch single RSS source |
| `rss_fetch_all` | ❌ | ✅ | Fetch all RSS sources |
| `classify_articles` | ❌ | ✅ | Classify articles |

**User Restriction**: Users can ONLY create `episode_generation` schedules for their own podcasts.

**Admin Privilege**: Admins can create any task type for any resource.

---

**Review Mindset**: Look for dual-permission model correctness, graceful error handling, and comprehensive test coverage. The scheduling system is critical infrastructure - it must be robust, secure, and well-tested. Focus on ownership verification, admin authorization, and graceful failures.
