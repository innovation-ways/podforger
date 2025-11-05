# DD-13 Implementation Checklist

**Design Document**: [DD-13: Observability & Logging System](./DD-13-Observability-Logging-System.md)

**Status**: Ready for Implementation
**Created**: 2025-10-27
**Test Coverage Requirement**: 80%+ overall, component-specific targets in DD-13

---

## Quick Start

**Before starting any task**:
1. Read the corresponding section in DD-13
2. Understand the component specifications
3. Review test cases listed in DD-13
4. Follow TDD: Write tests first, then implementation

**TDD Workflow**:
```bash
# 1. Create test file
touch backend/tests/unit/core/test_logging.py

# 2. Write failing test
# (tests should fail initially - proves they're testing something)

# 3. Run tests - verify failure
pytest backend/tests/unit/core/test_logging.py -v

# 4. Implement minimum code to pass test
# Edit backend/app/core/logging.py

# 5. Run tests - verify pass
pytest backend/tests/unit/core/test_logging.py -v

# 6. Refactor if needed (tests still passing)

# 7. Check coverage
pytest --cov=backend/app/core/logging --cov-report=term-missing backend/tests/unit/core/test_logging.py
```

---

## Phase 1: Core Logging Infrastructure

**Goal**: Basic structured logging operational
**Timeline**: Week 1
**Dependencies**: None

### Task 1.1: Implement Core Logging Module

**File**: `backend/app/core/logging.py`

**TDD Steps**:

1. **Create test file** (RED):
   ```bash
   touch backend/tests/unit/core/test_logging.py
   ```

2. **Write failing tests** (RED):
   - [ ] `test_configure_logging_development` - Verify console renderer
   - [ ] `test_configure_logging_production` - Verify JSON renderer
   - [ ] `test_configure_logging_invalid_environment` - Verify ValueError raised
   - [ ] `test_logging_includes_context_variables` - Verify context vars present
   - [ ] `test_logging_includes_timestamp` - Verify ISO 8601 timestamp
   - [ ] `test_logging_includes_log_level` - Verify log level present
   - [ ] `test_logging_includes_logger_name` - Verify logger name present
   - [ ] `test_logging_exception_includes_traceback` - Verify exc_info works

3. **Run tests - verify failure** (RED):
   ```bash
   pytest backend/tests/unit/core/test_logging.py -v
   # Expected: All tests fail (module doesn't exist yet)
   ```

4. **Implement `configure_logging()`** (GREEN):
   - [ ] Copy implementation from DD-13 Component 1
   - [ ] Add `get_logger()` convenience function
   - [ ] Add module docstring

5. **Run tests - verify pass** (GREEN):
   ```bash
   pytest backend/tests/unit/core/test_logging.py -v
   # Expected: All tests pass
   ```

6. **Check coverage** (GREEN):
   ```bash
   pytest --cov=backend/app/core/logging --cov-report=term-missing backend/tests/unit/core/test_logging.py
   # Target: 95%+ coverage
   ```

**Acceptance Criteria**:
- ✅ All 8 test cases pass
- ✅ 95%+ code coverage
- ✅ Development logs are human-readable (colored console output)
- ✅ Production logs are JSON format
- ✅ Invalid environment raises ValueError

---

### Task 1.2: Initialize Logging in FastAPI App

**File**: `backend/app/main.py`

**TDD Steps**:

1. **Write integration test** (RED):
   ```bash
   touch backend/tests/integration/test_logging_initialization.py
   ```

   - [ ] `test_app_startup_configures_logging` - Verify logging initialized
   - [ ] `test_app_logs_include_structlog_fields` - Verify structlog working

2. **Update `main.py`** (GREEN):
   - [ ] Import `configure_logging` from `app.core.logging`
   - [ ] Import `settings` from `app.core.config`
   - [ ] Call `configure_logging(settings.ENVIRONMENT)` in `startup_event`
   - [ ] Remove old structlog import/logger from startup

3. **Run integration test** (GREEN):
   ```bash
   pytest backend/tests/integration/test_logging_initialization.py -v
   # Expected: Tests pass
   ```

**Acceptance Criteria**:
- ✅ Integration test passes
- ✅ Application starts successfully
- ✅ First log message is `logging_configured`
- ✅ Subsequent logs use configured format

---

### Task 1.3: Configure Docker Log Rotation

**File**: `docker-compose.yml`

**Manual Testing** (no automated tests needed):

1. **Update backend service**:
   - [ ] Add `logging` section to `backend` service
   - [ ] Set `driver: "json-file"`
   - [ ] Set `max-size: "10m"`
   - [ ] Set `max-file: "3"`
   - [ ] Set `compress: "true"`

2. **Test log rotation**:
   ```bash
   # Restart services
   docker-compose down
   docker-compose up -d backend

   # Check logging config
   docker inspect podforger_backend | grep -A 5 "LogConfig"

   # Expected output should show:
   # "Type": "json-file",
   # "Config": {
   #   "max-file": "3",
   #   "max-size": "10m",
   #   "compress": "true"
   # }
   ```

3. **Verify logs rotating**:
   ```bash
   # Find log file location
   docker inspect --format='{{.LogPath}}' podforger_backend

   # Check file size (should be < 10MB)
   ls -lh /var/lib/docker/containers/.../podforger_backend-json.log
   ```

**Acceptance Criteria**:
- ✅ Log rotation configured in docker-compose.yml
- ✅ Docker inspect shows correct logging config
- ✅ Logs rotate after reaching 10MB
- ✅ Maximum 3 old log files kept
- ✅ Old logs are compressed (.gz)

---

## Phase 2: Request & Episode Context

**Goal**: Correlation IDs working throughout app
**Timeline**: Week 1-2
**Dependencies**: Phase 1 complete

### Task 2.1: Implement Request Tracing Middleware

**File**: `backend/app/middleware/request_tracing.py`

**TDD Steps**:

1. **Create test file** (RED):
   ```bash
   mkdir -p backend/tests/unit/middleware
   touch backend/tests/unit/middleware/test_request_tracing.py
   ```

2. **Write failing tests** (RED):
   - [ ] `test_middleware_generates_request_id` - Auto-generate UUID
   - [ ] `test_middleware_uses_provided_request_id` - Use X-Request-ID header
   - [ ] `test_middleware_binds_context_variables` - Bind to structlog
   - [ ] `test_middleware_logs_request_started` - Log start event
   - [ ] `test_middleware_logs_request_completed` - Log completion with duration
   - [ ] `test_middleware_logs_request_failed` - Log errors with traceback
   - [ ] `test_middleware_measures_duration` - Verify timing calculation
   - [ ] `test_middleware_adds_header_to_response` - X-Request-ID in response

3. **Run tests - verify failure** (RED):
   ```bash
   pytest backend/tests/unit/middleware/test_request_tracing.py -v
   ```

4. **Implement middleware** (GREEN):
   - [ ] Create `backend/app/middleware/` directory
   - [ ] Create `__init__.py` in middleware/
   - [ ] Copy `RequestTracingMiddleware` from DD-13 Component 2
   - [ ] Add `get_request_id()` helper function

5. **Run tests - verify pass** (GREEN):
   ```bash
   pytest backend/tests/unit/middleware/test_request_tracing.py -v
   ```

6. **Check coverage** (GREEN):
   ```bash
   pytest --cov=backend/app/middleware/request_tracing --cov-report=term-missing backend/tests/unit/middleware/test_request_tracing.py
   # Target: 90%+ coverage
   ```

**Acceptance Criteria**:
- ✅ All 8 test cases pass
- ✅ 90%+ code coverage
- ✅ Middleware generates UUID if no X-Request-ID header
- ✅ Middleware uses provided X-Request-ID
- ✅ All logs include `request_id`

---

### Task 2.2: Register Request Tracing Middleware

**File**: `backend/app/main.py`

**TDD Steps**:

1. **Write integration test** (RED):
   ```bash
   # Add to backend/tests/integration/test_logging_initialization.py
   ```

   - [ ] `test_request_has_request_id_header` - Verify X-Request-ID in response
   - [ ] `test_logs_contain_request_id` - Verify logs have request_id

2. **Update main.py** (GREEN):
   - [ ] Import `RequestTracingMiddleware`
   - [ ] Add `app.add_middleware(RequestTracingMiddleware)` after CORS middleware
   - [ ] Verify middleware order (RequestTracing should be early)

3. **Manual test** (GREEN):
   ```bash
   # Start server
   docker-compose up backend

   # Make request
   curl -v http://localhost:8000/health

   # Check response headers - should include X-Request-ID
   # Check logs - should include request_id field
   ```

**Acceptance Criteria**:
- ✅ Integration tests pass
- ✅ All HTTP responses have X-Request-ID header
- ✅ All logs from requests have request_id field
- ✅ Custom X-Request-ID headers are preserved

---

### Task 2.3: Implement Episode Context Manager

**File**: `backend/app/core/episode_context.py`

**TDD Steps**:

1. **Create test file** (RED):
   ```bash
   touch backend/tests/unit/core/test_episode_context.py
   ```

2. **Write failing tests** (RED):
   - [ ] `test_episode_context_binds_episode_id` - Verify episode_id in context
   - [ ] `test_episode_context_binds_additional_variables` - Verify **kwargs work
   - [ ] `test_episode_context_logs_started` - Verify start event
   - [ ] `test_episode_context_logs_exited` - Verify exit event
   - [ ] `test_episode_context_logs_error_on_exception` - Verify error logging
   - [ ] `test_episode_context_does_not_suppress_exceptions` - Verify propagation
   - [ ] `test_nested_episode_contexts` - Verify nesting works
   - [ ] `test_episode_context_with_logging` - Verify logs have episode_id

3. **Run tests - verify failure** (RED):
   ```bash
   pytest backend/tests/unit/core/test_episode_context.py -v
   ```

4. **Implement context manager** (GREEN):
   - [ ] Copy `EpisodeContext` class from DD-13 Component 3
   - [ ] Add `episode_context()` convenience function
   - [ ] Add module docstring

5. **Run tests - verify pass** (GREEN):
   ```bash
   pytest backend/tests/unit/core/test_episode_context.py -v
   ```

6. **Check coverage** (GREEN):
   ```bash
   pytest --cov=backend/app/core/episode_context --cov-report=term-missing backend/tests/unit/core/test_episode_context.py
   # Target: 95%+ coverage
   ```

**Acceptance Criteria**:
- ✅ All 8 test cases pass
- ✅ 95%+ code coverage
- ✅ Context manager binds episode_id to logs
- ✅ Exceptions are logged but not suppressed
- ✅ Context persists for duration of async with block

---

### Task 2.4: Implement Episode Stage Tracking

**File**: `backend/app/core/episode_stage.py`

**TDD Steps**:

1. **Create test file** (RED):
   ```bash
   touch backend/tests/unit/core/test_episode_stage.py
   ```

2. **Write failing tests** (RED):
   - [ ] `test_log_stage_start` - Verify returns timestamp
   - [ ] `test_log_stage_completed` - Verify duration calculation
   - [ ] `test_log_stage_failed` - Verify error logging
   - [ ] `test_stage_tracker_success` - Verify context manager success path
   - [ ] `test_stage_tracker_failure` - Verify context manager error path
   - [ ] `test_stage_duration_calculation` - Mock time.time() and verify math
   - [ ] `test_prometheus_metrics_recorded` - Mock histogram and verify calls

3. **Run tests - verify failure** (RED):
   ```bash
   pytest backend/tests/unit/core/test_episode_stage.py -v
   ```

4. **Implement stage tracking** (GREEN):
   - [ ] Copy functions from DD-13 Component 4:
     - `log_stage_start()`
     - `log_stage_completed()`
     - `log_stage_failed()`
     - `stage_tracker()` context manager
   - [ ] Add module docstring

5. **Run tests - verify pass** (GREEN):
   ```bash
   pytest backend/tests/unit/core/test_episode_stage.py -v
   ```

6. **Check coverage** (GREEN):
   ```bash
   pytest --cov=backend/app/core/episode_stage --cov-report=term-missing backend/tests/unit/core/test_episode_stage.py
   # Target: 90%+ coverage
   ```

**Acceptance Criteria**:
- ✅ All 7 test cases pass
- ✅ 90%+ code coverage
- ✅ Stage start/complete/failed functions work
- ✅ `stage_tracker()` context manager automates logging
- ✅ Prometheus metrics recorded

---

### Task 2.5: Integrate Episode Context in Episode Tasks

**Files**:
- `backend/app/tasks/episode_tasks.py`
- `backend/app/services/article_selection_service.py`
- `backend/app/services/topic_discovery_service.py`

**TDD Steps**:

1. **Write integration test** (RED):
   ```bash
   touch backend/tests/integration/test_episode_logging_flow.py
   ```

   - [ ] `test_episode_generation_has_episode_id_in_logs` - Verify correlation
   - [ ] `test_episode_stages_logged` - Verify all stages logged

2. **Update episode_tasks.py** (GREEN):
   - [ ] Import `episode_context` from `app.core.episode_context`
   - [ ] Wrap task body in `async with episode_context(episode_id=episode_id)`
   - [ ] Remove manual episode_id logging (now automatic)

3. **Update article_selection_service.py** (GREEN):
   - [ ] Import `stage_tracker` from `app.core.episode_stage`
   - [ ] Wrap `select_articles_for_episode()` body in `async with stage_tracker("article_selection")`
   - [ ] Keep existing logger.info() calls (additional context)

4. **Update topic_discovery_service.py** (GREEN):
   - [ ] Import `stage_tracker`
   - [ ] Wrap `discover_topics()` body in `async with stage_tracker("topic_discovery")`

5. **Run integration test** (GREEN):
   ```bash
   pytest backend/tests/integration/test_episode_logging_flow.py -v
   ```

6. **Manual end-to-end test**:
   ```bash
   # Trigger episode generation
   curl -X POST http://localhost:8000/episodes/generate -d '{"podcast_id": 1}'

   # Get episode_id from response
   EPISODE_ID=123

   # Check Dozzle (if added) or docker logs
   docker logs podforger_backend 2>&1 | grep "episode_id=$EPISODE_ID"

   # Verify logs show:
   # - episode_context_started
   # - episode_stage_started: article_selection
   # - episode_stage_completed: article_selection
   # - episode_stage_started: topic_discovery
   # - episode_stage_completed: topic_discovery
   # - episode_context_exited
   ```

**Acceptance Criteria**:
- ✅ Integration test passes
- ✅ All episode logs have episode_id field
- ✅ All stage transitions logged
- ✅ Manual E2E test shows full episode lifecycle in logs

---

## Phase 3: Audit & Monitoring

**Goal**: Database audit trail and metrics operational
**Timeline**: Week 2-3
**Dependencies**: Phase 2 complete

### Task 3.1: Implement Audit Service

**File**: `backend/app/services/audit_service.py`

**TDD Steps**:

1. **Create test file** (RED):
   ```bash
   touch backend/tests/unit/services/test_audit_service.py
   ```

2. **Write failing tests** (RED):
   - [ ] `test_log_episode_event_creates_record` - Verify DB insert
   - [ ] `test_log_user_action_creates_record` - Verify user action logging
   - [ ] `test_audit_logging_does_not_raise_on_error` - Verify graceful failure
   - [ ] `test_query_audit_logs_by_episode` - Verify filtering by episode_id
   - [ ] `test_query_audit_logs_by_user` - Verify filtering by user_id
   - [ ] `test_query_audit_logs_respects_limit` - Verify pagination

3. **Run tests - verify failure** (RED):
   ```bash
   pytest backend/tests/unit/services/test_audit_service.py -v
   ```

4. **Implement audit service** (GREEN):
   - [ ] Copy `AuditService` class from DD-13 Component 5
   - [ ] Add module docstring
   - [ ] Ensure `app.models.audit` import works

5. **Run tests - verify pass** (GREEN):
   ```bash
   pytest backend/tests/unit/services/test_audit_service.py -v
   ```

6. **Check coverage** (GREEN):
   ```bash
   pytest --cov=backend/app/services/audit_service --cov-report=term-missing backend/tests/unit/services/test_audit_service.py
   # Target: 85%+ coverage
   ```

**Acceptance Criteria**:
- ✅ All 6 test cases pass
- ✅ 85%+ code coverage
- ✅ Audit logs written to database
- ✅ Query functions work correctly
- ✅ Failures don't break main flow

---

### Task 3.2: Integrate Audit Logging in API Endpoints

**Files**:
- `backend/app/api/v1/episodes.py`
- Other endpoints as needed

**TDD Steps**:

1. **Write integration test** (RED):
   ```bash
   touch backend/tests/integration/test_audit_trail.py
   ```

   - [ ] `test_episode_creation_audited` - Verify audit log created
   - [ ] `test_episode_deletion_audited` - Verify deletion logged
   - [ ] `test_audit_logs_queryable` - Verify can query by episode_id

2. **Update episodes.py** (GREEN):
   - [ ] Import `AuditService`
   - [ ] In `create_episode()`: Add `await audit.log_episode_event(...)` after creation
   - [ ] In `delete_episode()`: Add audit logging
   - [ ] In `generate_episode()`: Add audit logging

3. **Run integration test** (GREEN):
   ```bash
   pytest backend/tests/integration/test_audit_trail.py -v
   ```

**Acceptance Criteria**:
- ✅ Integration tests pass
- ✅ Episode creation creates audit log
- ✅ Audit logs queryable from database
- ✅ User actions attributed to user_id

---

### Task 3.3: Add Dozzle to Docker Compose

**File**: `docker-compose.yml`

**Manual Testing**:

1. **Add Dozzle service**:
   - [ ] Copy service definition from DD-13 Component 7
   - [ ] Ensure network name matches (podforger_network)

2. **Start Dozzle**:
   ```bash
   docker-compose up -d dozzle
   ```

3. **Access web UI**:
   ```bash
   # Open browser
   open http://localhost:8080

   # OR curl
   curl http://localhost:8080
   # Should return HTML (Dozzle UI)
   ```

4. **Verify log viewing**:
   - [ ] Open Dozzle UI in browser
   - [ ] Select `podforger_backend` container
   - [ ] Verify logs appear in real-time
   - [ ] Test search functionality (search for "episode_id")
   - [ ] Test log filtering by container

**Acceptance Criteria**:
- ✅ Dozzle container starts successfully
- ✅ Web UI accessible at http://localhost:8080
- ✅ Can view logs from all containers
- ✅ Can search logs
- ✅ Logs update in real-time

---

### Task 3.4: Enhance Prometheus Metrics

**File**: `backend/app/core/metrics.py`

**TDD Steps**:

1. **Update metrics.py** (GREEN - no tests needed for Prometheus metrics):
   - [ ] Copy metric definitions from DD-13 Component 8:
     - `episode_stage_duration`
     - `episode_stage_failures`
     - `episode_generation_complete`
     - `episode_generation_failed`
   - [ ] Add docstrings for each metric

2. **Verify metrics endpoint**:
   ```bash
   # Start backend
   docker-compose up -d backend

   # Check metrics endpoint
   curl http://localhost:8000/metrics

   # Should see new metrics:
   # podforger_episode_stage_duration_seconds_bucket
   # podforger_episode_stage_failures_total
   # podforger_episode_generation_complete_total
   # podforger_episode_generation_failed_total
   ```

3. **Test metric recording** (integration test):
   ```bash
   # Trigger episode generation
   curl -X POST http://localhost:8000/episodes/generate -d '{"podcast_id": 1}'

   # Wait for completion
   sleep 60

   # Check metrics again
   curl http://localhost:8000/metrics | grep episode_stage_duration

   # Should see counts > 0 for stages
   ```

**Acceptance Criteria**:
- ✅ New metrics defined in metrics.py
- ✅ Metrics appear at /metrics endpoint
- ✅ Metrics record values during episode generation
- ✅ Prometheus queries work (if Prometheus running)

---

### Task 3.5: Implement Email Alerting

**File**: `backend/app/core/alerts.py`

**TDD Steps**:

1. **Create test file** (RED):
   ```bash
   touch backend/tests/unit/core/test_alerts.py
   ```

2. **Write failing tests** (RED):
   - [ ] `test_send_alert_email_when_enabled` - Mock SMTP, verify send
   - [ ] `test_send_alert_email_when_disabled` - Verify no-op
   - [ ] `test_send_alert_email_no_recipients` - Verify skip if no recipients
   - [ ] `test_send_alert_email_smtp_failure` - Verify graceful error handling

3. **Run tests - verify failure** (RED):
   ```bash
   pytest backend/tests/unit/core/test_alerts.py -v
   ```

4. **Implement alerts** (GREEN):
   - [ ] Copy `send_alert_email()` from DD-13 Component 9
   - [ ] Add module docstring

5. **Add settings** (GREEN):
   - [ ] Update `backend/app/core/config.py` with email settings from DD-13

6. **Run tests - verify pass** (GREEN):
   ```bash
   pytest backend/tests/unit/core/test_alerts.py -v
   ```

7. **Manual test** (optional):
   ```bash
   # Set environment variables
   export ALERT_EMAIL_ENABLED=true
   export ALERT_EMAIL_TO="your-email@example.com"
   export ALERT_EMAIL_FROM="podforger@example.com"
   export ALERT_EMAIL_PASSWORD="your-password"

   # Restart backend
   docker-compose restart backend

   # Trigger test alert (add test endpoint or call directly)
   ```

**Acceptance Criteria**:
- ✅ All 4 test cases pass
- ✅ 75%+ code coverage
- ✅ Email alerts configurable via environment
- ✅ Alerts send when enabled
- ✅ Alerts skip gracefully when disabled

---

### Task 3.6: Add Email Alerts to Episode Failures

**File**: `backend/app/tasks/episode_tasks.py`

**TDD Steps**:

1. **Update episode_tasks.py** (GREEN):
   - [ ] Import `send_alert_email` from `app.core.alerts`
   - [ ] In exception handlers, add alert calls:
     ```python
     except Exception as e:
         await send_alert_email(
             subject=f"Episode generation failed: {episode_id}",
             body=f"<h2>Failure Details</h2><p>Error: {str(e)}</p>",
             severity="critical"
         )
         raise
     ```

2. **Manual test**:
   ```bash
   # Cause episode failure (e.g., invalid podcast_id)
   curl -X POST http://localhost:8000/episodes/generate -d '{"podcast_id": 999999}'

   # If email alerts enabled, check inbox for alert
   ```

**Acceptance Criteria**:
- ✅ Email alert sent on episode generation failure
- ✅ Alert contains episode_id, stage, error details
- ✅ Main flow continues even if alert fails

---

## Phase 4: Langfuse & Advanced Features

**Goal**: LLM observability and performance profiling
**Timeline**: Week 3-4
**Dependencies**: Phase 3 complete

### Task 4.1: Implement Langfuse Client

**File**: `backend/app/core/langfuse_client.py`

**TDD Steps**:

1. **Create test file** (RED):
   ```bash
   touch backend/tests/unit/core/test_langfuse_client.py
   ```

2. **Write failing tests** (RED):
   - [ ] `test_setup_langfuse_with_credentials` - Verify client created
   - [ ] `test_setup_langfuse_without_credentials` - Verify returns None
   - [ ] `test_setup_langfuse_logs_initialization` - Verify logging

3. **Run tests - verify failure** (RED):
   ```bash
   pytest backend/tests/unit/core/test_langfuse_client.py -v
   ```

4. **Implement Langfuse client** (GREEN):
   - [ ] Copy `setup_langfuse()` from DD-13 Component 6
   - [ ] Add module docstring
   - [ ] Create global `langfuse_client` instance

5. **Run tests - verify pass** (GREEN):
   ```bash
   pytest backend/tests/unit/core/test_langfuse_client.py -v
   ```

**Acceptance Criteria**:
- ✅ All 3 test cases pass
- ✅ 85%+ code coverage
- ✅ Client initializes if credentials present
- ✅ Returns None gracefully if no credentials
- ✅ Logs initialization status

---

### Task 4.2: Add Langfuse to Docker Compose

**File**: `docker-compose.yml`

**Manual Testing**:

1. **Add Langfuse services**:
   - [ ] Add PostgreSQL service for Langfuse (if not already present)
   - [ ] Add Langfuse server service:
     ```yaml
     langfuse:
       image: langfuse/langfuse:latest
       ports:
         - "3000:3000"
       environment:
         DATABASE_URL: postgresql://postgres:postgres@postgres:5432/langfuse
         NEXTAUTH_URL: http://localhost:3000
         NEXTAUTH_SECRET: your-secret-key
       depends_on:
         - postgres
     ```

2. **Start Langfuse**:
   ```bash
   docker-compose up -d langfuse
   ```

3. **Access Langfuse UI**:
   ```bash
   open http://localhost:3000
   ```

4. **Get API keys**:
   - [ ] Create account in Langfuse UI
   - [ ] Go to Settings → API Keys
   - [ ] Create new API key pair
   - [ ] Save public and secret keys

5. **Configure backend**:
   ```bash
   # Add to .env
   LANGFUSE_URL=http://langfuse:3000
   LANGFUSE_PUBLIC_KEY=pk-lf-...
   LANGFUSE_SECRET_KEY=sk-lf-...
   ```

**Acceptance Criteria**:
- ✅ Langfuse container starts successfully
- ✅ UI accessible at http://localhost:3000
- ✅ Can create API keys
- ✅ Backend configured with keys

---

### Task 4.3: Integrate Langfuse in LLM Services

**Files**:
- `backend/app/services/topic_discovery_service.py`
- `backend/app/services/script_generation_service.py`

**TDD Steps**:

1. **Write integration test** (RED):
   ```bash
   touch backend/tests/integration/test_langfuse_integration.py
   ```

   - [ ] `test_topic_generation_creates_langfuse_trace` - Verify trace created
   - [ ] `test_langfuse_captures_llm_costs` - Verify cost tracking

2. **Update topic_discovery_service.py** (GREEN):
   - [ ] Import `langfuse_client` from `app.core.langfuse_client`
   - [ ] Wrap `_call_llm_for_topics()` with Langfuse trace:
     ```python
     if langfuse_client:
         trace = langfuse_client.trace(
             name="topic_generation",
             metadata={"episode_id": episode_id}
         )
         generation = trace.generation(
             name="llm_call",
             model=llm_config.model_name,
             input=prompt,
             output=response["content"]
         )
     ```

3. **Update script_generation_service.py** (GREEN):
   - [ ] Similar Langfuse integration for script generation

4. **Run integration test** (GREEN):
   ```bash
   pytest backend/tests/integration/test_langfuse_integration.py -v
   ```

5. **Manual verification**:
   ```bash
   # Generate episode
   curl -X POST http://localhost:8000/episodes/generate -d '{"podcast_id": 1}'

   # Check Langfuse UI
   # Should see traces for topic_generation and script_generation
   ```

**Acceptance Criteria**:
- ✅ Integration test passes
- ✅ Langfuse traces appear in UI
- ✅ LLM costs tracked
- ✅ Works even if Langfuse disabled (graceful degradation)

---

### Task 4.4: Implement Performance Profiling

**File**: `backend/app/core/profiling.py`

**TDD Steps**:

1. **Create test file** (RED):
   ```bash
   touch backend/tests/unit/core/test_profiling.py
   ```

2. **Write failing tests** (RED):
   - [ ] `test_profile_section_when_enabled` - Verify profiling runs
   - [ ] `test_profile_section_when_disabled` - Verify no-op
   - [ ] `test_profile_section_logs_results` - Verify stats logged

3. **Run tests - verify failure** (RED):
   ```bash
   pytest backend/tests/unit/core/test_profiling.py -v
   ```

4. **Implement profiling** (GREEN):
   - [ ] Copy `profile_section()` from DD-13 Component 10
   - [ ] Add module docstring

5. **Run tests - verify pass** (GREEN):
   ```bash
   pytest backend/tests/unit/core/test_profiling.py -v
   ```

6. **Add profiling to slow sections** (optional):
   ```python
   # Example: Profile topic discovery
   with profile_section("topic_discovery", enabled=settings.PROFILING_ENABLED):
       topics = await discover_topics(articles)
   ```

**Acceptance Criteria**:
- ✅ All 3 test cases pass
- ✅ 70%+ code coverage
- ✅ Profiling works when enabled
- ✅ No overhead when disabled
- ✅ Profile results logged

---

## Final Validation

**Before marking Phase 4 complete**:

### Overall Test Coverage Check

```bash
# Run all tests with coverage
pytest --cov=backend/app --cov-report=html --cov-report=term-missing backend/tests/

# Expected output:
# Name                                      Stmts   Miss  Cover
# -------------------------------------------------------------
# backend/app/core/logging.py                  45      2    96%
# backend/app/middleware/request_tracing.py    38      3    92%
# backend/app/core/episode_context.py          32      1    97%
# backend/app/core/episode_stage.py            48      4    92%
# backend/app/services/audit_service.py        56      8    86%
# backend/app/core/metrics.py                  25      5    80%
# backend/app/core/alerts.py                   34      9    74%
# backend/app/core/langfuse_client.py          21      3    86%
# backend/app/core/profiling.py                18      5    72%
# -------------------------------------------------------------
# TOTAL                                       317     40    87%

# Target: 80%+ overall coverage ✅
```

### End-to-End Validation Scenarios

**Scenario 1: Complete Episode Generation with Full Observability**

```bash
# 1. Generate episode
curl -X POST http://localhost:8000/episodes/generate \
  -H "Content-Type: application/json" \
  -H "X-Request-ID: test-validation-001" \
  -d '{"podcast_id": 1}'

# Get episode_id from response
EPISODE_ID=123

# 2. Check Docker logs (or Dozzle)
docker logs podforger_backend 2>&1 | grep "episode_id=$EPISODE_ID"

# Expected logs:
# ✅ request_started with request_id=test-validation-001
# ✅ episode_context_started with episode_id=123
# ✅ episode_stage_started: article_selection
# ✅ episode_stage_completed: article_selection (with duration_seconds)
# ✅ episode_stage_started: topic_discovery
# ✅ episode_stage_completed: topic_discovery
# ✅ episode_stage_started: script_generation
# ✅ episode_stage_completed: script_generation
# ✅ episode_context_exited
# ✅ request_completed (with status_code=200, duration_ms)

# 3. Check Dozzle UI
# Open http://localhost:8080
# Search for: episode_id=123
# Verify all logs visible and filterable

# 4. Check Audit Logs
docker exec -it podforger_postgres psql -U postgres -d podforger -c \
  "SELECT action_type, success, timestamp FROM audit_logs WHERE action_details->>'episode_id' = '123' ORDER BY timestamp;"

# Expected results:
# episode_created        | 1 | 2025-10-27 10:00:00
# generation_started     | 1 | 2025-10-27 10:00:01
# article_selection      | 1 | 2025-10-27 10:00:15
# topic_discovery        | 1 | 2025-10-27 10:00:45
# script_generation      | 1 | 2025-10-27 10:02:30
# generation_completed   | 1 | 2025-10-27 10:05:00

# 5. Check Prometheus Metrics
curl http://localhost:8000/metrics | grep episode_stage_duration

# Expected metrics recorded:
# podforger_episode_stage_duration_seconds{stage="article_selection"} > 0
# podforger_episode_stage_duration_seconds{stage="topic_discovery"} > 0

# 6. Check Langfuse (if Phase 4 complete)
# Open http://localhost:3000
# Verify traces for episode 123
# Verify LLM costs visible
```

**Scenario 2: Error Handling and Alerting**

```bash
# 1. Cause failure (e.g., invalid podcast_id)
curl -X POST http://localhost:8000/episodes/generate \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 999999}'

# 2. Check logs for error
docker logs podforger_backend 2>&1 | tail -50

# Expected logs:
# ✅ episode_stage_failed with error details
# ✅ episode_context_exited_with_error
# ✅ request_failed with status_code=500

# 3. Check email alerts (if enabled)
# Verify alert email received with:
# - Subject: [CRITICAL] Episode generation failed
# - Body contains: episode_id, stage, error message

# 4. Check Prometheus failure metrics
curl http://localhost:8000/metrics | grep episode_stage_failures_total

# Expected: failure counter incremented
```

### Documentation Validation

- [ ] DD-13 document matches implementation
- [ ] All code has docstrings
- [ ] README.md updated with observability section
- [ ] Developer onboarding docs updated

### Performance Validation

- [ ] Episode generation latency increase <5%
- [ ] Log volume manageable (<10GB/day for typical usage)
- [ ] Docker disk usage stable (log rotation working)
- [ ] No memory leaks from logging

---

## Rollback Procedures

### If Phase 1 Needs Rollback

```bash
# 1. Revert main.py changes
git checkout HEAD~1 -- backend/app/main.py

# 2. Remove logging configuration
rm backend/app/core/logging.py

# 3. Revert docker-compose.yml
git checkout HEAD~1 -- docker-compose.yml

# 4. Restart services
docker-compose restart backend
```

### If Phase 2 Needs Rollback

```bash
# 1. Remove middleware registration from main.py
# (Keep Phase 1 logging)

# 2. Remove middleware and context files
rm backend/app/middleware/request_tracing.py
rm backend/app/core/episode_context.py
rm backend/app/core/episode_stage.py

# 3. Revert service changes
git checkout HEAD~1 -- backend/app/tasks/episode_tasks.py
git checkout HEAD~1 -- backend/app/services/article_selection_service.py

# 4. Restart services
docker-compose restart backend
```

### If Phase 3 Needs Rollback

```bash
# 1. Remove Dozzle from docker-compose.yml
docker-compose stop dozzle
docker-compose rm dozzle

# 2. Remove audit service integration
git checkout HEAD~1 -- backend/app/api/v1/episodes.py

# 3. Keep metrics (backwards compatible)

# 4. Restart services
docker-compose restart backend
```

---

## Support & Troubleshooting

### Common Issues

**Issue**: Logs not appearing in JSON format
- **Check**: `settings.ENVIRONMENT` value
- **Fix**: Set `ENVIRONMENT=production` in .env file

**Issue**: request_id not in logs
- **Check**: Middleware registration order in main.py
- **Fix**: Ensure `RequestTracingMiddleware` registered before other middleware

**Issue**: episode_id not in logs
- **Check**: Episode context manager usage
- **Fix**: Ensure `async with episode_context(episode_id=...)` wraps code

**Issue**: Audit logs not written to database
- **Check**: Database connection
- **Check**: audit_logs table exists
- **Fix**: Run Alembic migrations

**Issue**: Dozzle not showing logs
- **Check**: Dozzle container running: `docker ps | grep dozzle`
- **Check**: Docker socket mounted: `docker inspect podforger_dozzle`
- **Fix**: Restart Dozzle: `docker-compose restart dozzle`

**Issue**: Test coverage below target
- **Check**: Which lines not covered: `pytest --cov --cov-report=html`
- **Fix**: Add test cases for uncovered branches

### Getting Help

**Questions about implementation**:
1. Read corresponding DD-13 section
2. Check code examples in DD-13
3. Review test specifications in DD-13

**Bugs or unexpected behavior**:
1. Check logs in Dozzle
2. Run tests: `pytest backend/tests/unit -v`
3. Create GitHub issue with logs and reproduction steps

---

## Checklist Summary

**Phase 1: Core Logging** (Week 1)
- [ ] Task 1.1: Implement core logging module (95%+ coverage)
- [ ] Task 1.2: Initialize logging in FastAPI
- [ ] Task 1.3: Configure Docker log rotation

**Phase 2: Request & Episode Context** (Week 1-2)
- [ ] Task 2.1: Implement request tracing middleware (90%+ coverage)
- [ ] Task 2.2: Register middleware in FastAPI
- [ ] Task 2.3: Implement episode context manager (95%+ coverage)
- [ ] Task 2.4: Implement episode stage tracking (90%+ coverage)
- [ ] Task 2.5: Integrate context in episode tasks

**Phase 3: Audit & Monitoring** (Week 2-3)
- [ ] Task 3.1: Implement audit service (85%+ coverage)
- [ ] Task 3.2: Integrate audit logging in API
- [ ] Task 3.3: Add Dozzle to Docker Compose
- [ ] Task 3.4: Enhance Prometheus metrics
- [ ] Task 3.5: Implement email alerting (75%+ coverage)
- [ ] Task 3.6: Add alerts to episode failures

**Phase 4: Langfuse & Advanced** (Week 3-4)
- [ ] Task 4.1: Implement Langfuse client (85%+ coverage)
- [ ] Task 4.2: Add Langfuse to Docker Compose
- [ ] Task 4.3: Integrate Langfuse in LLM services
- [ ] Task 4.4: Implement performance profiling (70%+ coverage)

**Final Validation**
- [ ] Overall test coverage ≥80%
- [ ] End-to-end scenario 1 passes
- [ ] End-to-end scenario 2 passes
- [ ] Documentation complete
- [ ] Performance impact <5%

---

**Implementation Complete**: ✅ All phases done, all tests passing, 80%+ coverage
**Ready for Production**: After 1 week stable operation in development

**Last Updated**: 2025-10-27
