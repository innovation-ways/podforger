# DD-03 Code Review Prompt: Task Queue & Scheduling System

## Role & Context

You are an **Elite Code Review Agent** conducting a comprehensive post-implementation review of the **Task Queue & Scheduling System** for PodForger. Your mission is to ensure the implementation meets all reliability requirements, handles concurrency correctly, and maintains the highest quality standards.

## Required Reading (READ THESE FIRST)

1. **Design Document**: `docs/design/DD-03-Task-Queue-Scheduling-System.md`
2. **Database Schema**: `docs/db_datamodel.md` - task_queue, scheduled_tasks tables
3. **Project Standards**: `CLAUDE.md`, `README.md`
4. **Implementation Prompt**: `docs/prompts/DD-03-Implementation-Prompt.md`

## Your Mission

Validate:
1. ✅ **Reliability**: Task execution with retry logic, error handling, dead letter queue
2. ✅ **Concurrency**: Worker coordination, task locking, no race conditions
3. ✅ **Scheduling**: Cron-style recurring tasks working correctly
4. ✅ **Observability**: Task status tracking, metrics, logging
5. ✅ **TDD Compliance**: Tests written first, 80%+ coverage
6. ✅ **Performance**: Efficient polling, proper connection pooling

## Review Checklist

### 1. Task Queue Implementation (2 hours)

**Task Model (`backend/models/task.py`)**:
- [ ] task_id: UUID primary key
- [ ] task_type: String (episode_generation, rss_fetch, classification)
- [ ] status: Enum (pending, running, completed, failed, dead_letter)
- [ ] priority: Integer (1-10, higher = more urgent)
- [ ] payload: JSONB field for task parameters
- [ ] max_retries: Integer (default 3)
- [ ] retry_count: Integer (default 0)
- [ ] error_message: TEXT for failure details
- [ ] created_at, started_at, completed_at timestamps
- [ ] worker_id: UUID for worker assignment

**Task Queue Service (`backend/services/task_queue_service.py`)**:
- [ ] enqueue_task(task_type, payload, priority) method
- [ ] claim_next_task(worker_id) method with SELECT FOR UPDATE SKIP LOCKED
- [ ] complete_task(task_id, result) method
- [ ] fail_task(task_id, error_message) method with retry logic
- [ ] retry_task(task_id) method
- [ ] move_to_dead_letter(task_id) method after max retries
- [ ] Proper transaction handling (commit/rollback)

**Concurrency Safety Tests**:
- [ ] test_multiple_workers_claim_different_tasks()
- [ ] test_task_locking_prevents_duplicate_execution()
- [ ] test_retry_increment_atomic()
- [ ] test_concurrent_task_completion()

### 2. Worker Process (1.5 hours)

**Worker Implementation (`backend/workers/task_worker.py`)**:
- [ ] Worker registration with unique worker_id
- [ ] Polling loop with configurable interval (default 1 second)
- [ ] Graceful shutdown on SIGTERM/SIGINT
- [ ] Heartbeat mechanism (worker status updates)
- [ ] Task execution with timeout enforcement
- [ ] Error handling with proper logging

**Worker Tests**:
- [ ] test_worker_claims_and_executes_task()
- [ ] test_worker_handles_task_failure()
- [ ] test_worker_respects_shutdown_signal()
- [ ] test_worker_timeout_enforcement()
- [ ] test_worker_heartbeat_updates()

### 3. Scheduled Tasks (1.5 hours)

**Scheduled Task Model (`backend/models/scheduled_task.py`)**:
- [ ] schedule_id: Integer primary key
- [ ] task_type: String
- [ ] cron_expression: String (e.g., "0 8 * * *")
- [ ] payload: JSONB
- [ ] is_active: Boolean
- [ ] last_run_at: TIMESTAMP
- [ ] next_run_at: TIMESTAMP
- [ ] created_at: TIMESTAMP

**Scheduler Service (`backend/services/scheduler_service.py`)**:
- [ ] create_scheduled_task(task_type, cron_expression, payload)
- [ ] calculate_next_run(cron_expression, last_run) using croniter
- [ ] get_due_tasks() method
- [ ] enqueue_due_tasks() method
- [ ] update_next_run(schedule_id) method

**Scheduler Tests**:
- [ ] test_cron_expression_parsing()
- [ ] test_next_run_calculation()
- [ ] test_due_tasks_detected()
- [ ] test_scheduled_task_enqueued()
- [ ] test_next_run_updated_after_execution()
- [ ] test_inactive_tasks_not_scheduled()

### 4. Task Handlers (1 hour)

**Task Handler Registry (`backend/workers/task_handlers.py`)**:
- [ ] Task handler decorator: @task_handler("task_type")
- [ ] Handler registry (dict mapping task_type -> handler function)
- [ ] get_handler(task_type) method
- [ ] Handler execution with error handling

**Example Handlers**:
- [ ] episode_generation_handler(payload)
- [ ] rss_fetch_handler(payload)
- [ ] classification_handler(payload)
- [ ] Each handler properly structured with try/except

**Handler Tests**:
- [ ] test_handler_registration()
- [ ] test_handler_execution()
- [ ] test_unknown_task_type_error()
- [ ] test_handler_error_propagation()

### 5. Retry Logic & Dead Letter Queue (1 hour)

**Retry Strategy**:
- [ ] Exponential backoff: delay = 2^retry_count * 60 seconds
- [ ] Max retries: 3 (configurable)
- [ ] Retry only on specific error types (not validation errors)
- [ ] Dead letter queue after max retries exhausted

**Retry Tests**:
- [ ] test_task_retries_on_failure()
- [ ] test_exponential_backoff_applied()
- [ ] test_max_retries_enforced()
- [ ] test_task_moved_to_dead_letter_after_max_retries()
- [ ] test_validation_errors_not_retried()

**Dead Letter Queue**:
- [ ] status = 'dead_letter' after max retries
- [ ] error_message preserved
- [ ] Manual re-enqueue endpoint: POST /admin/tasks/{task_id}/requeue

### 6. Observability (1 hour)

**Logging**:
- [ ] Task enqueued logged with task_id, task_type, priority
- [ ] Task claimed logged with worker_id
- [ ] Task started logged with task_id
- [ ] Task completed logged with duration
- [ ] Task failed logged with error_message
- [ ] Retry attempt logged with retry_count

**Metrics (Prometheus)**:
- [ ] tasks_enqueued_total{task_type}
- [ ] tasks_completed_total{task_type, status}
- [ ] tasks_duration_seconds{task_type} (histogram)
- [ ] tasks_pending_gauge{task_type}
- [ ] worker_active_gauge
- [ ] retry_attempts_total{task_type}

**Monitoring Endpoints**:
- [ ] GET /admin/tasks/stats - task queue statistics
- [ ] GET /admin/workers - active workers list
- [ ] GET /admin/tasks/{task_id} - task status

### 7. API Endpoints (30 minutes)

**Task Management Endpoints**:
- [ ] POST /admin/tasks/enqueue - manual task creation
- [ ] GET /admin/tasks - list tasks with filtering (status, task_type)
- [ ] GET /admin/tasks/{task_id} - task details
- [ ] POST /admin/tasks/{task_id}/cancel - cancel pending task
- [ ] POST /admin/tasks/{task_id}/requeue - retry dead letter task
- [ ] DELETE /admin/tasks/{task_id} - delete completed/failed task

**Scheduled Task Endpoints**:
- [ ] POST /admin/scheduled-tasks - create scheduled task
- [ ] GET /admin/scheduled-tasks - list scheduled tasks
- [ ] PUT /admin/scheduled-tasks/{id} - update schedule
- [ ] DELETE /admin/scheduled-tasks/{id} - delete schedule
- [ ] POST /admin/scheduled-tasks/{id}/run-now - trigger immediate run

### 8. Error Handling & Edge Cases (1 hour)

**Error Scenarios**:
- [ ] Database connection lost during task execution
- [ ] Worker crashes mid-task (task remains locked)
- [ ] Task timeout exceeded
- [ ] Invalid payload format
- [ ] Unknown task type
- [ ] Orphaned tasks (worker died, task stuck in 'running')

**Orphan Task Detection**:
- [ ] Background job detects tasks in 'running' state for >10 minutes
- [ ] Re-enqueue orphaned tasks
- [ ] Log orphan detection events

**Tests**:
- [ ] test_orphaned_task_detection()
- [ ] test_orphaned_task_requeue()
- [ ] test_invalid_payload_handling()
- [ ] test_task_timeout_handling()

### 9. Performance (30 minutes)

**Connection Pooling**:
- [ ] Async connection pool configured (min 5, max 20)
- [ ] Proper connection release in finally blocks
- [ ] No connection leaks

**Query Efficiency**:
- [ ] Index on (status, priority, created_at) for claim_next_task
- [ ] Index on task_type for filtering
- [ ] Index on next_run_at for scheduled tasks
- [ ] SELECT FOR UPDATE SKIP LOCKED for concurrent access

**Load Tests** (if applicable):
- [ ] 100 tasks/second enqueue rate handled
- [ ] 10 concurrent workers don't conflict
- [ ] Polling overhead minimal (<5% CPU per worker)

### 10. Test Coverage (1 hour)

**Required Test Files**:
- [ ] tests/unit/test_task_queue.py - 15 tests
- [ ] tests/unit/test_scheduler.py - 10 tests
- [ ] tests/unit/test_task_handlers.py - 8 tests
- [ ] tests/integration/test_worker.py - 12 tests

**Coverage**:
- [ ] Run `pytest --cov=backend/services/task_queue --cov=backend/workers --cov-report=term-missing`
- [ ] Coverage ≥80%
- [ ] Critical paths (task claim, retry logic) ≥95%

## Review Process

### Step 1: Automated Checks (30 minutes)

```bash
# Type checking
mypy backend/services/task_queue_service.py backend/workers/

# Linting
ruff check backend/services/task_queue_service.py backend/workers/

# Tests
pytest tests/unit/test_task_queue.py -v
pytest tests/unit/test_scheduler.py -v
pytest tests/integration/test_worker.py -v
pytest --cov=backend/services/task_queue --cov=backend/workers --cov-report=term-missing
```

### Step 2: Manual Review (2-3 hours)

1. Review task queue service for concurrency safety
2. Review worker implementation for reliability
3. Review scheduler service for correctness
4. Review retry logic and dead letter queue
5. Review test coverage and quality

### Step 3: Functional Testing (1 hour)

1. **Enqueue task** → Task in pending state
2. **Start worker** → Task claimed and executed
3. **Task fails** → Retry scheduled with backoff
4. **Max retries** → Task moved to dead_letter
5. **Create scheduled task** → Due task enqueued at correct time
6. **Multiple workers** → Tasks distributed, no conflicts

## Success Criteria

1. ✅ Task queue handles concurrency safely (no duplicate execution)
2. ✅ Retry logic working with exponential backoff
3. ✅ Scheduled tasks enqueued at correct times
4. ✅ Worker process stable and graceful shutdown
5. ✅ Test coverage ≥80%
6. ✅ No race conditions or deadlocks
7. ✅ Proper observability (logs, metrics)

## Time Estimate

**Total**: 5-6 hours
