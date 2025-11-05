# DD-13 Code Review Prompt: Observability & Logging System

## Role & Context

**Elite Code Review Agent** reviewing **Observability & Logging System** for PodForger. Ensure structured logging with episode correlation, request tracing, audit trails, LLM cost tracking, stage timing, and comprehensive error context.

## Required Reading

1. `docs/design/DD-13-Observability-Logging-System.md` - Complete specification (3,320 lines)
2. `docs/design/DD-13-Implementation-Checklist.md` - TDD task breakdown
3. `docs/observability-guide.md` - Conceptual overview
4. `docs/prompts/DD-13-Implementation-Prompt.md` - Implementation guidance
5. `CLAUDE.md` - Quality standards and TDD requirements

## Review Checklist

### 1. Core Logging Infrastructure (1.5 hours)

**Logging Module** (`backend/app/core/logging.py`):
- [ ] `configure_logging(environment)` - Configures structlog with environment-specific renderers
- [ ] Development mode: ConsoleRenderer for human-readable output
- [ ] Production mode: JSONRenderer for log aggregation
- [ ] Processors: contextvars merge, log level, timestamp (ISO 8601), stack info
- [ ] Invalid environment raises ValueError

**Processors Configured**:
- [ ] structlog.contextvars.merge_contextvars (merge request_id, episode_id)
- [ ] structlog.processors.add_log_level
- [ ] structlog.processors.TimeStamper(fmt="iso")
- [ ] structlog.processors.StackInfoRenderer()
- [ ] Environment-specific renderer (JSON or Console)

**Initialization** (`backend/app/main.py`):
- [ ] Logging configured on startup event
- [ ] Environment read from os.getenv("ENVIRONMENT", "development")
- [ ] application_started log emitted after configuration

**Tests**:
- [ ] test_configure_logging_development()
- [ ] test_configure_logging_production()
- [ ] test_configure_logging_invalid_environment()
- [ ] test_logging_includes_timestamp()
- [ ] test_logging_includes_level()
- [ ] test_context_vars_merged()

**Verification**:
```bash
pytest backend/tests/unit/core/test_logging.py -v
pytest --cov=backend/app/core/logging --cov-report=term-missing
# Expected: 6 tests passing, 95%+ coverage
```

---

### 2. Request Tracing Middleware (1 hour)

**Request Tracing** (`backend/app/middleware/request_tracing.py`):
- [ ] `RequestTracingMiddleware` - ASGI middleware for correlation IDs
- [ ] Generates UUID request_id if not provided in X-Request-ID header
- [ ] Accepts existing X-Request-ID from client
- [ ] Binds request_id to structlog contextvars
- [ ] Adds X-Request-ID to response headers
- [ ] Clears contextvars after request completes

**Registration** (`backend/app/main.py`):
- [ ] Middleware added to FastAPI app: `app.add_middleware(RequestTracingMiddleware)`
- [ ] Middleware runs for all requests

**Context Management**:
- [ ] request_id bound: `structlog.contextvars.bind_contextvars(request_id=request_id)`
- [ ] Context cleared: `structlog.contextvars.clear_contextvars()`
- [ ] All logs during request include request_id automatically

**Tests**:
- [ ] test_adds_request_id_to_response_headers()
- [ ] test_accepts_existing_request_id()
- [ ] test_request_id_bound_to_context()
- [ ] test_context_cleared_after_request()

**Verification**:
```bash
pytest backend/tests/unit/middleware/test_request_tracing.py -v
# Expected: 4 tests passing, 90%+ coverage

# Manual test
curl -v http://localhost:8000/api/v1/health
# Expected: Response includes X-Request-ID header
```

---

### 3. Episode Context Manager (1.5 hours)

**Episode Context** (`backend/app/core/episode_context.py`):
- [ ] `EpisodeContext` - Async context manager for episode correlation
- [ ] `__init__(episode_id, **kwargs)` - Accepts episode_id and additional context
- [ ] `__aenter__()` - Binds episode_id to contextvars, logs episode_context_started
- [ ] `__aexit__()` - Logs episode_context_exited or episode_context_exited_with_error
- [ ] Error handling: logs exception info if exit with error

**Context Binding**:
- [ ] Uses `structlog.contextvars.bind_contextvars(episode_id=...)`
- [ ] Additional context kwargs also bound
- [ ] All logs during context include episode_id

**Error Logging**:
- [ ] If exception occurs: logs episode_context_exited_with_error with error=str(exc_val)
- [ ] If no exception: logs episode_context_exited
- [ ] Exception is not suppressed (returns None, allowing exception to propagate)

**Usage Pattern**:
```python
async with EpisodeContext(episode_id=123, podcast_id=1):
    # All logs here have episode_id=123, podcast_id=1
    await generate_episode_content()
# Context automatically cleared on exit
```

**Tests**:
- [ ] test_binds_episode_id_to_context()
- [ ] test_binds_additional_context()
- [ ] test_logs_episode_context_started()
- [ ] test_logs_episode_context_exited()
- [ ] test_logs_error_on_exception()
- [ ] test_exception_propagates()

**Verification**:
```bash
pytest backend/tests/unit/core/test_episode_context.py -v
# Expected: 6 tests passing, 90%+ coverage
```

---

### 4. Episode Stage Tracking (2 hours)

**Stage Tracker** (`backend/app/core/stage_tracker.py`):
- [ ] `stage_tracker(stage_name, **metadata)` - Async context manager for stage timing
- [ ] `log_stage_start(stage_name, **metadata)` - Logs stage start, returns start_time
- [ ] `log_stage_completed(stage_name, start_time)` - Logs stage completion with duration
- [ ] `log_stage_failed(stage_name, start_time, error)` - Logs stage failure with error and duration

**Stage Lifecycle**:
- [ ] On enter: logs episode_stage_started with stage name and metadata
- [ ] On successful exit: logs episode_stage_completed with duration_seconds
- [ ] On exception exit: logs episode_stage_failed with error and duration_seconds
- [ ] Exception propagates (not suppressed)

**Timing Calculation**:
- [ ] Uses time.time() for start_time
- [ ] Duration calculated: end_time - start_time
- [ ] Duration logged with 2 decimal precision

**Prometheus Integration**:
- [ ] Records episode_stage_duration histogram metric
- [ ] Records episode_stage_failures counter on failure
- [ ] Labels: stage, episode_id, status (completed/failed)

**Usage Pattern**:
```python
async with stage_tracker("article_selection", episode_id=123):
    articles = await select_articles()
# Logs: episode_stage_started, episode_stage_completed (with duration)
```

**Tests**:
- [ ] test_logs_stage_start()
- [ ] test_logs_stage_completed_with_duration()
- [ ] test_logs_stage_failed_with_error()
- [ ] test_duration_calculation()
- [ ] test_prometheus_metrics_recorded()
- [ ] test_exception_propagates()

**Verification**:
```bash
pytest backend/tests/unit/core/test_stage_tracker.py -v
# Expected: 6 tests passing, 85%+ coverage
```

---

### 5. Integration in Episode Tasks (1 hour)

**Episode Tasks** (`backend/app/tasks/episode_tasks.py`):
- [ ] `generate_episode_content_task()` - Wrapped in EpisodeContext
- [ ] `discover_topics_task()` - Wrapped in EpisodeContext
- [ ] `generate_episode_scripts_task()` - Wrapped in EpisodeContext

**Context Usage**:
```python
@register_task("episode_generation")
async def generate_episode_content_task(payload: dict) -> None:
    episode_id = payload.get("episode_id")

    async with EpisodeContext(episode_id=episode_id, podcast_id=episode.podcast_id):
        # Stage 1: Article Selection
        async with stage_tracker("article_selection", episode_id=episode_id):
            result = await service.select_and_associate_articles(episode_id)

        # Stage 2: Topic Discovery
        async with stage_tracker("topic_discovery", episode_id=episode_id):
            await task_service.enqueue("topic_discovery", {"episode_id": episode_id})
```

**Tests**:
- [ ] test_episode_generation_uses_context()
- [ ] test_all_logs_include_episode_id()
- [ ] test_stage_timing_logged()
- [ ] test_failure_handling_with_context()

**Verification**:
```bash
pytest backend/tests/integration/test_episode_observability.py -v
# Expected: 4 tests passing
```

---

### 6. Audit Service (1.5 hours)

**Audit Service** (`backend/app/services/audit_service.py`):
- [ ] `AuditService(session)` - Takes AsyncSession
- [ ] `log_episode_event(episode_id, event_type, success, **details)` - Writes to audit_logs
- [ ] `log_user_action(user_id, action_type, success, **details)` - Logs user actions
- [ ] `log_system_event(event_type, success, **details)` - Logs system events

**Database Writes**:
- [ ] Creates AuditLog model instance
- [ ] Sets timestamp: datetime.now(timezone.utc)
- [ ] success: 1 (True) or 0 (False)
- [ ] action_details: JSON with episode_id and **details
- [ ] Commits to database

**Event Types**:
- [ ] episode_created, episode_generation_started, episode_generation_completed, episode_generation_failed
- [ ] user_login, user_logout, podcast_created, podcast_updated
- [ ] system_startup, system_shutdown, migration_applied

**Tests**:
- [ ] test_log_episode_event_success()
- [ ] test_log_episode_event_failure()
- [ ] test_log_user_action()
- [ ] test_log_system_event()
- [ ] test_database_write()
- [ ] test_json_details_serialization()

**Verification**:
```bash
pytest backend/tests/unit/services/test_audit_service.py -v
# Expected: 6 tests passing, 85%+ coverage

# Database check
psql -d podforger -c "SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT 5;"
# Should show recent audit events
```

---

### 7. Dozzle Log Viewing (30 minutes)

**Docker Compose** (`docker-compose.yml`):
- [ ] dozzle service configured
- [ ] Image: amir20/dozzle:latest
- [ ] Port: 8080:8080
- [ ] Volume: /var/run/docker.sock:/var/run/docker.sock
- [ ] Network: podforger-network
- [ ] Restart: unless-stopped

**Docker Log Rotation**:
- [ ] backend service has logging config
- [ ] driver: "json-file"
- [ ] max-size: "10m"
- [ ] max-file: "3"
- [ ] compress: "true"

**Verification**:
```bash
docker-compose up -d dozzle
curl http://localhost:8080
# Expected: 200 OK, Dozzle UI loads

# Check log rotation config
docker inspect podforger_backend | grep -A 10 LogConfig
# Expected: max-size, max-file, compress shown
```

---

### 8. Prometheus Metrics (1 hour)

**Episode Metrics** (`backend/app/metrics/episode_metrics.py`):
- [ ] episode_stage_duration_seconds - Histogram with labels: stage, episode_id, status
- [ ] episode_stage_failures_total - Counter with labels: stage, error_type
- [ ] episode_generation_complete_total - Counter with labels: podcast_id
- [ ] episode_generation_failed_total - Counter with labels: podcast_id, failure_stage

**Integration in Stage Tracker**:
- [ ] On stage completion: `episode_stage_duration.labels(stage, episode_id, "completed").observe(duration)`
- [ ] On stage failure: `episode_stage_failures.labels(stage, error_type).inc()`

**Metrics Endpoint** (`backend/app/main.py`):
- [ ] GET /metrics endpoint configured
- [ ] Returns Prometheus text format

**Tests**:
- [ ] test_metrics_recorded_on_success()
- [ ] test_metrics_recorded_on_failure()
- [ ] test_metrics_endpoint_returns_data()

**Verification**:
```bash
curl http://localhost:8000/metrics | grep episode_stage_duration
# Expected: episode_stage_duration_seconds_bucket{...}
```

---

### 9. Email Alerting (1.5 hours)

**Email Alerting Service** (`backend/app/services/email_alerting_service.py`):
- [ ] `EmailAlertingService(smtp_host, smtp_port, from_email, to_emails, username, password)`
- [ ] `send_alert(subject, body, alert_level)` - Sends email via SMTP
- [ ] `send_episode_failure_alert(episode_id, error, stage)` - Formatted failure alert
- [ ] Alert levels: INFO, WARNING, ERROR, CRITICAL

**Email Format**:
- [ ] Subject: [PodForger Alert] Episode Generation Failed - Episode {episode_id}
- [ ] Body includes: episode_id, failure_stage, error_message, timestamp, logs_url
- [ ] HTML and plain text versions

**Configuration**:
- [ ] SMTP settings from environment variables
- [ ] SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, ALERT_EMAIL_FROM, ALERT_EMAIL_TO

**Error Handling**:
- [ ] SMTP errors caught and logged
- [ ] Does not raise exception (alert failure should not crash app)

**Tests**:
- [ ] test_send_alert_success()
- [ ] test_send_alert_smtp_error()
- [ ] test_episode_failure_alert_format()
- [ ] test_alert_does_not_crash_on_error()

**Verification**:
```bash
pytest backend/tests/unit/services/test_email_alerting.py -v
# Expected: 4 tests passing, 80%+ coverage

# Manual test with mock SMTP
python -m smtpd -n -c DebuggingServer localhost:1025
# Trigger alert, check console for email
```

---

### 10. Langfuse Integration (2 hours)

**Langfuse Client** (`backend/app/core/langfuse_client.py`):
- [ ] `LangfuseClient` - Wrapper for langfuse SDK
- [ ] `create_trace(name, metadata)` - Creates trace
- [ ] `create_generation(trace_id, name, model, prompt, completion, usage, metadata)` - Logs LLM call
- [ ] `end_trace(trace_id, output, metadata)` - Ends trace

**LLM Service Integration**:
- [ ] topic_discovery_service.py uses Langfuse
- [ ] article_classification_service.py uses Langfuse (if exists)
- [ ] script_generation_service.py uses Langfuse (if exists)

**Trace Structure**:
```python
trace = langfuse.trace(name="episode_generation", metadata={"episode_id": 123})
generation = trace.generation(
    name="topic_discovery",
    model="llama3.1",
    input={"articles": [...]},
    output={"topics": [...]},
    usage={"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150}
)
```

**Docker Compose** (`docker-compose.yml`):
- [ ] langfuse-server service configured
- [ ] langfuse-db (PostgreSQL) configured
- [ ] Port: 3000:3000
- [ ] DATABASE_URL environment variable set
- [ ] NEXTAUTH_URL and NEXTAUTH_SECRET configured

**Tests**:
- [ ] test_create_trace()
- [ ] test_create_generation()
- [ ] test_end_trace()
- [ ] test_langfuse_disabled_if_no_config()

**Verification**:
```bash
docker-compose up -d langfuse-server langfuse-db
curl http://localhost:3000
# Expected: Langfuse UI loads

# Trigger episode generation, check Langfuse for traces
```

---

### 11. Performance Profiling (1 hour)

**Profiler** (`backend/app/core/profiler.py`):
- [ ] `@profile_async` - Decorator for async function profiling
- [ ] Logs function execution time
- [ ] Logs function name, args (if configured), return value size
- [ ] Records metrics: function_execution_duration_seconds histogram

**Usage**:
```python
@profile_async
async def select_articles(podcast_id: int):
    # Function automatically profiled
```

**Configuration**:
- [ ] PROFILING_ENABLED environment variable
- [ ] PROFILING_LOG_ARGS environment variable (default: false, sensitive data concern)

**Tests**:
- [ ] test_decorator_logs_execution_time()
- [ ] test_decorator_records_metrics()
- [ ] test_profiling_can_be_disabled()
- [ ] test_does_not_log_args_by_default()

**Verification**:
```bash
pytest backend/tests/unit/core/test_profiler.py -v
# Expected: 4 tests passing, 80%+ coverage
```

---

### 12. Test Coverage (1 hour)

**Test Files**:
- [ ] tests/unit/core/test_logging.py - 6 tests
- [ ] tests/unit/middleware/test_request_tracing.py - 4 tests
- [ ] tests/unit/core/test_episode_context.py - 6 tests
- [ ] tests/unit/core/test_stage_tracker.py - 6 tests
- [ ] tests/unit/services/test_audit_service.py - 6 tests
- [ ] tests/unit/services/test_email_alerting.py - 4 tests
- [ ] tests/unit/core/test_langfuse_client.py - 4 tests
- [ ] tests/unit/core/test_profiler.py - 4 tests
- [ ] tests/integration/test_episode_observability.py - 8 tests

**Coverage Requirements**:
- [ ] Overall coverage ≥80%
- [ ] Core logging: 95%+
- [ ] Request tracing: 90%+
- [ ] Episode context: 90%+
- [ ] Stage tracker: 85%+
- [ ] Audit service: 85%+
- [ ] Email alerting: 80%+
- [ ] Langfuse client: 80%+
- [ ] Profiler: 80%+

**Verification**:
```bash
pytest backend/tests/ --cov=backend/app/core --cov=backend/app/middleware --cov=backend/app/services/audit_service.py --cov=backend/app/services/email_alerting_service.py --cov-report=term-missing
# Expected: 48+ tests passing, ≥80% coverage
```

---

### 13. Code Quality (1 hour)

**Type Hints**:
- [ ] All function parameters have type annotations
- [ ] All return types specified
- [ ] Optional types used where appropriate
- [ ] No `Any` types without justification

**Docstrings**:
- [ ] All public methods have Google-style docstrings
- [ ] Parameters documented
- [ ] Return values documented
- [ ] Exceptions documented
- [ ] Side effects noted (e.g., "Binds episode_id to contextvars")

**Code Style**:
- [ ] Consistent naming (snake_case for Python)
- [ ] No TODO comments
- [ ] No placeholder implementations
- [ ] No commented-out code
- [ ] Proper error handling (no bare except:)

**Linting**:
```bash
ruff check backend/
black --check backend/
mypy backend/

# Expected: No errors
```

---

## Review Process

### Automated Checks
```bash
# Run all tests
pytest backend/tests/ -v --cov=backend --cov-report=term-missing

# Expected: 48+ tests passing, ≥80% coverage

# Run linting
ruff check backend/
black --check backend/
mypy backend/

# Expected: No errors
```

### Functional Testing

**Complete Observability Workflow**:
```bash
# 1. Start services
docker-compose up -d

# 2. Trigger episode generation
curl -X POST http://localhost:8000/api/v1/podcasts/1/episodes/generate

# 3. Open Dozzle
open http://localhost:8080

# 4. Search for episode_id in Dozzle
# Expected: See complete lifecycle logs with episode_id correlation

# 5. Open Langfuse
open http://localhost:3000

# 6. Find episode trace
# Expected: See LLM calls, token counts, costs

# 7. Check Prometheus metrics
curl http://localhost:8000/metrics | grep episode_stage_duration

# 8. Check audit logs
psql -d podforger -c "SELECT * FROM audit_logs WHERE action_type LIKE 'episode_%' ORDER BY timestamp DESC LIMIT 10;"

# 9. Trigger failure (invalid podcast_id)
curl -X POST http://localhost:8000/api/v1/podcasts/999999/episodes/generate

# 10. Check email inbox
# Expected: Alert email received with error details
```

---

## Success Criteria

**All checks must pass**:

1. ✅ Core logging configured (JSON + console renderers)
2. ✅ Request tracing adds X-Request-ID headers
3. ✅ Episode context binds episode_id to logs
4. ✅ Stage tracker logs timing for all stages
5. ✅ Audit service writes to database
6. ✅ Dozzle UI accessible at http://localhost:8080
7. ✅ Docker log rotation configured
8. ✅ Prometheus metrics recorded
9. ✅ Email alerts sent for failures
10. ✅ Langfuse tracks LLM calls
11. ✅ Performance profiling implemented
12. ✅ Test coverage ≥80%
13. ✅ All 48+ tests passing
14. ✅ Linting passes (ruff, black, mypy)
15. ✅ No sensitive data in logs

---

## Common Issues to Check

### Critical Issues (Must Fix)
- [ ] Sensitive data (passwords, tokens, PII) in logs
- [ ] Context variables not cleared after request
- [ ] Missing error handling in audit service
- [ ] Test coverage <80%
- [ ] Failing tests
- [ ] Missing type hints
- [ ] TODO comments in implementation
- [ ] Docker log rotation not configured

### Important Issues (Should Fix)
- [ ] Missing docstrings
- [ ] Inconsistent naming
- [ ] Missing edge case tests
- [ ] Inadequate error logging
- [ ] Missing Prometheus metrics
- [ ] Email alerting blocks on SMTP errors

### Nice-to-Have Improvements
- [ ] More descriptive log event names
- [ ] Additional metrics for monitoring
- [ ] Better error messages
- [ ] Performance optimizations

---

## Review Timeline

**Total Time**: 16-18 hours

| Section | Time |
|---------|------|
| Core Logging | 1.5h |
| Request Tracing | 1h |
| Episode Context | 1.5h |
| Stage Tracking | 2h |
| Episode Tasks Integration | 1h |
| Audit Service | 1.5h |
| Dozzle Setup | 0.5h |
| Prometheus Metrics | 1h |
| Email Alerting | 1.5h |
| Langfuse Integration | 2h |
| Performance Profiling | 1h |
| Test Coverage | 1h |
| Code Quality | 1h |
| Functional Testing | 1h |

---

## References

- **Design Document**: `docs/design/DD-13-Observability-Logging-System.md` (3,320 lines)
- **Implementation Checklist**: `docs/design/DD-13-Implementation-Checklist.md`
- **Implementation Prompt**: `docs/prompts/DD-13-Implementation-Prompt.md`
- **Observability Guide**: `docs/observability-guide.md`
- **Quality Standards**: `CLAUDE.md`

---

**Review Mindset**: Observability is critical infrastructure. Look for correctness, security (no sensitive data), performance (non-blocking alerts), and comprehensive test coverage. The goal is production-ready logging that enables rapid debugging and performance optimization.
