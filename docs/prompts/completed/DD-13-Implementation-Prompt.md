# DD-13 Implementation Prompt: Observability & Logging System

## Context

You are an AI developer implementing the **Observability & Logging System** for PodForger. This is a critical infrastructure system that provides visibility into the complex episode generation pipeline, tracking episode lifecycles, LLM costs, performance bottlenecks, and audit trails.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting implementation:

1. **Project Instructions**:
   - `CLAUDE.md` - TDD requirements, quality standards, AI-first development philosophy
   - `docs/prompts/QUICK-START.md` - TDD methodology and workflow

2. **Design Document**:
   - `docs/design/DD-13-Observability-Logging-System.md` - Complete specification (3,320 lines)
   - `docs/design/DD-13-Implementation-Checklist.md` - TDD-driven implementation tasks

3. **Conceptual Overview**:
   - `docs/observability-guide.md` - Observability strategy and architecture

4. **Related Systems** (optional context):
   - `docs/db_datamodel.md` - audit_logs table schema
   - `backend/app/tasks/episode_tasks.py` - Episode generation workflow
   - `backend/app/services/episode_service.py` - Episode lifecycle management

## Your Task

Implement comprehensive observability system including:

1. **Core Logging Infrastructure** (Structlog with JSON/Console renderers)
2. **Request Tracing Middleware** (Correlation IDs for HTTP requests)
3. **Episode Context Manager** (Automatic episode_id correlation)
4. **Episode Stage Tracking** (Timing and status for pipeline stages)
5. **Audit Service** (Database audit trail)
6. **Langfuse Integration** (LLM observability - Phase 4)
7. **Log Viewing Setup** (Dozzle configuration)
8. **Prometheus Metrics** (Performance monitoring)
9. **Email Alerting** (Critical failure notifications)
10. **Performance Profiling** (Bottleneck identification)

**Time Estimate**: 32 hours (4 phases × 1 week)

---

## Implementation Order

### Phase 1: Core Logging Infrastructure (8 hours - Week 1)

#### Task 1.1: Implement Core Logging Module (3 hours)

**File**: `backend/app/core/logging.py`

**CRITICAL**: Follow TDD - Write tests FIRST!

**Test File**: `backend/tests/unit/core/test_logging.py`

**Tests to Write FIRST (before implementation)**:
```python
import pytest
import structlog
from backend.app.core.logging import configure_logging

class TestLogging:

    def test_configure_logging_development(self):
        """Test development configuration uses ConsoleRenderer"""
        configure_logging("development")
        logger = structlog.get_logger()
        # Verify logger configured with console renderer

    def test_configure_logging_production(self):
        """Test production configuration uses JSONRenderer"""
        configure_logging("production")
        logger = structlog.get_logger()
        # Verify logger configured with JSON renderer

    def test_configure_logging_invalid_environment(self):
        """Test invalid environment raises ValueError"""
        with pytest.raises(ValueError):
            configure_logging("invalid")

    def test_logging_includes_timestamp(self):
        """Test all logs include ISO 8601 timestamp"""
        configure_logging("production")
        # Log event and verify timestamp present

    def test_logging_includes_level(self):
        """Test all logs include log level"""
        configure_logging("production")
        # Log event and verify level present

    def test_context_vars_merged(self):
        """Test context variables are merged into all logs"""
        import contextvars
        test_var = contextvars.ContextVar("test_id")
        test_var.set("test_123")
        # Verify test_id appears in logs
```

**Run tests (they should FAIL)**:
```bash
pytest backend/tests/unit/core/test_logging.py -v
# Expected: 6 failed, 0 passed
```

**Implement `backend/app/core/logging.py`**:
```python
import structlog
import logging
from typing import Literal

def configure_logging(environment: Literal["development", "production"] = "development") -> None:
    """
    Configure structured logging for the application.

    Args:
        environment: "development" or "production"

    Raises:
        ValueError: If environment is invalid
    """
    if environment not in ("development", "production"):
        raise ValueError(f"Invalid environment: {environment}")

    # Configure processors
    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.TimeStamper(fmt="iso"),
    ]

    # Environment-specific renderer
    if environment == "production":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())

    # Configure structlog
    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Set log level
    logging.basicConfig(
        format="%(message)s",
        level=logging.DEBUG if environment == "development" else logging.INFO
    )
```

**Run tests (should PASS now)**:
```bash
pytest backend/tests/unit/core/test_logging.py -v
# Expected: 6 passed, 0 failed

# Check coverage (target: 95%+)
pytest --cov=backend/app/core/logging --cov-report=term-missing backend/tests/unit/core/test_logging.py
```

#### Task 1.2: Initialize Logging in FastAPI (1 hour)

**File**: `backend/app/main.py`

**Add to startup**:
```python
from backend.app.core.logging import configure_logging
import os

@app.on_event("startup")
async def startup_event():
    # Configure logging
    environment = os.getenv("ENVIRONMENT", "development")
    configure_logging(environment)

    logger = structlog.get_logger(__name__)
    logger.info("application_started", environment=environment)
```

**Test manually**:
```bash
ENVIRONMENT=production uvicorn backend.app.main:app --reload
# Check logs show JSON format
```

#### Task 1.3: Configure Docker Log Rotation (30 minutes)

**File**: `docker-compose.yml`

**Add logging config to backend service**:
```yaml
services:
  backend:
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
        compress: "true"
```

**Verify**:
```bash
docker-compose up -d backend
docker inspect podforger_backend | grep -A 10 LogConfig
# Should show max-size, max-file, compress
```

**Phase 1 Completion Checklist**:
- [ ] Core logging module implemented with 95%+ coverage
- [ ] Tests passing (6/6)
- [ ] FastAPI startup initializes logging
- [ ] Docker log rotation configured
- [ ] Manual testing verified (JSON logs in production mode)

---

### Phase 2: Request & Episode Context (10 hours - Week 1-2)

#### Task 2.1: Implement Request Tracing Middleware (3 hours)

**File**: `backend/app/middleware/request_tracing.py`

**Test File**: `backend/tests/unit/middleware/test_request_tracing.py`

**Write tests FIRST**:
```python
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.app.middleware.request_tracing import RequestTracingMiddleware

class TestRequestTracingMiddleware:

    def test_adds_request_id_to_response_headers(self):
        """Test X-Request-ID header is added to response"""
        app = FastAPI()
        app.add_middleware(RequestTracingMiddleware)
        client = TestClient(app)

        response = client.get("/")
        assert "X-Request-ID" in response.headers

    def test_accepts_existing_request_id(self):
        """Test accepts X-Request-ID from client"""
        app = FastAPI()
        app.add_middleware(RequestTracingMiddleware)
        client = TestClient(app)

        response = client.get("/", headers={"X-Request-ID": "custom-123"})
        assert response.headers["X-Request-ID"] == "custom-123"

    def test_request_id_bound_to_context(self):
        """Test request_id is bound to structlog context"""
        # Verify contextvars contains request_id
```

**Implement middleware**:
```python
import uuid
import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

class RequestTracingMiddleware(BaseHTTPMiddleware):
    """Middleware to add request_id to all logs"""

    async def dispatch(self, request: Request, call_next):
        # Get or generate request_id
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))

        # Bind to structlog context
        structlog.contextvars.bind_contextvars(request_id=request_id)

        # Process request
        response = await call_next(request)

        # Add to response headers
        response.headers["X-Request-ID"] = request_id

        # Clear context
        structlog.contextvars.clear_contextvars()

        return response
```

#### Task 2.2: Register Middleware (30 minutes)

**File**: `backend/app/main.py`

```python
from backend.app.middleware.request_tracing import RequestTracingMiddleware

app = FastAPI()
app.add_middleware(RequestTracingMiddleware)
```

#### Task 2.3: Implement Episode Context Manager (2 hours)

**File**: `backend/app/core/episode_context.py`

**Test File**: `backend/tests/unit/core/test_episode_context.py`

**Implementation from DD-13**:
```python
import structlog
from typing import Any

class EpisodeContext:
    """Async context manager for episode-scoped logging"""

    def __init__(self, episode_id: int, **kwargs: Any) -> None:
        self.episode_id = episode_id
        self.additional_context = kwargs

    async def __aenter__(self) -> "EpisodeContext":
        structlog.contextvars.bind_contextvars(
            episode_id=self.episode_id,
            **self.additional_context
        )
        logger = structlog.get_logger(__name__)
        logger.info("episode_context_started", episode_id=self.episode_id)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        logger = structlog.get_logger(__name__)
        if exc_type is not None:
            logger.error("episode_context_exited_with_error",
                        episode_id=self.episode_id, error=str(exc_val))
        else:
            logger.info("episode_context_exited", episode_id=self.episode_id)
```

#### Task 2.4: Implement Episode Stage Tracking (3 hours)

**File**: `backend/app/core/stage_tracker.py`

**Full implementation per DD-13 Section Component 4** (lines 400-500).

#### Task 2.5: Integrate Context in Episode Tasks (1.5 hours)

**File**: `backend/app/tasks/episode_tasks.py`

**Modify existing tasks to use episode context**:
```python
from backend.app.core.episode_context import EpisodeContext
from backend.app.core.stage_tracker import stage_tracker

@register_task("episode_generation")
async def generate_episode_content_task(payload: dict) -> None:
    episode_id = payload.get("episode_id")

    async with EpisodeContext(episode_id=episode_id):
        # All logs now have episode_id

        async with stage_tracker("article_selection", episode_id=episode_id):
            # Select articles
            result = await service.select_and_associate_articles(episode_id)
```

**Phase 2 Completion Checklist**:
- [ ] Request tracing middleware implemented with tests
- [ ] Episode context manager implemented with 90%+ coverage
- [ ] Stage tracker implemented with timing
- [ ] Episode tasks updated to use contexts
- [ ] Integration tests passing

---

### Phase 3: Audit, Monitoring & Alerts (8 hours - Week 2-3)

#### Task 3.1: Implement Audit Service (2 hours)

**File**: `backend/app/services/audit_service.py`

**Full implementation per DD-13 Section Component 5** (lines 500-600).

**Test coverage target**: 85%+

#### Task 3.2: Integrate Audit Logging in API (1 hour)

Update API endpoints to use AuditService for critical events.

#### Task 3.3: Add Dozzle to Docker Compose (30 minutes)

**File**: `docker-compose.yml`

```yaml
services:
  dozzle:
    image: amir20/dozzle:latest
    container_name: podforger_dozzle
    ports:
      - "8080:8080"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
    networks:
      - podforger-network
    restart: unless-stopped
```

**Verify**:
```bash
docker-compose up -d dozzle
open http://localhost:8080
# Should see Dozzle UI with container logs
```

#### Task 3.4: Enhance Prometheus Metrics (2 hours)

**File**: `backend/app/metrics/episode_metrics.py`

**Add episode-specific metrics**:
```python
from prometheus_client import Counter, Histogram, Gauge

episode_stage_duration = Histogram(
    "episode_stage_duration_seconds",
    "Episode stage duration",
    ["stage", "episode_id", "status"]
)

episode_stage_failures = Counter(
    "episode_stage_failures_total",
    "Episode stage failures",
    ["stage", "error_type"]
)

episode_generation_complete = Counter(
    "episode_generation_complete_total",
    "Completed episode generations",
    ["podcast_id"]
)

episode_generation_failed = Counter(
    "episode_generation_failed_total",
    "Failed episode generations",
    ["podcast_id", "failure_stage"]
)
```

#### Task 3.5: Implement Email Alerting (2 hours)

**File**: `backend/app/services/email_alerting_service.py`

**Full implementation per DD-13 Section Component 9** (lines 900-1100).

**Test with mocked SMTP**.

#### Task 3.6: Add Alerts to Episode Failures (30 minutes)

Integrate EmailAlertingService in episode_tasks.py failure handlers.

**Phase 3 Completion Checklist**:
- [ ] Audit service implemented with 85%+ coverage
- [ ] Dozzle running and accessible at http://localhost:8080
- [ ] Prometheus metrics enhanced
- [ ] Email alerting service implemented
- [ ] Episode failures trigger alerts

---

### Phase 4: Langfuse & Advanced Features (6 hours - Week 3-4)

#### Task 4.1: Implement Langfuse Client (2 hours)

**File**: `backend/app/core/langfuse_client.py`

**Full implementation per DD-13 Section Component 6** (lines 600-800).

**Test coverage target**: 80%+

#### Task 4.2: Add Langfuse to Docker Compose (1 hour)

**File**: `docker-compose.yml`

```yaml
services:
  langfuse-server:
    image: langfuse/langfuse:latest
    depends_on:
      - langfuse-db
    ports:
      - "3000:3000"
    environment:
      DATABASE_URL: postgresql://langfuse:langfuse@langfuse-db:5432/langfuse
      NEXTAUTH_URL: http://localhost:3000
      NEXTAUTH_SECRET: ${LANGFUSE_SECRET}
    networks:
      - podforger-network

  langfuse-db:
    image: postgres:15
    environment:
      POSTGRES_USER: langfuse
      POSTGRES_PASSWORD: langfuse
      POSTGRES_DB: langfuse
    volumes:
      - langfuse-data:/var/lib/postgresql/data
    networks:
      - podforger-network

volumes:
  langfuse-data:
```

#### Task 4.3: Integrate Langfuse in LLM Services (2 hours)

**Files to update**:
- `backend/app/services/topic_discovery_service.py`
- `backend/app/services/article_selection_service.py`

**Use Langfuse decorators and client** per DD-13 examples.

#### Task 4.4: Implement Performance Profiling (1 hour)

**File**: `backend/app/core/profiler.py`

**Full implementation per DD-13 Section Component 10** (lines 1100-1200).

**Phase 4 Completion Checklist**:
- [ ] Langfuse client implemented with 80%+ coverage
- [ ] Langfuse running at http://localhost:3000
- [ ] LLM services integrated with Langfuse
- [ ] Performance profiling implemented
- [ ] End-to-end episode generation traced in Langfuse

---

## Testing & Validation

### Run Full Test Suite

```bash
# All tests
pytest backend/tests/ -v --cov=backend/app/core --cov=backend/app/middleware --cov=backend/app/services/audit_service.py --cov-report=term-missing

# Expected output:
# Total: 60+ passed, 0 failed
# Coverage: 80%+ overall
```

### Manual Testing Scenarios

**Scenario 1: Episode Generation with Full Observability**
```bash
# 1. Trigger episode generation
curl -X POST http://localhost:8000/episodes/generate -d '{"podcast_id": 1}'
# Response: {"episode_id": 123}

# 2. Open Dozzle
open http://localhost:8080

# 3. Filter logs by episode_id
# Search: episode_id=123

# 4. Verify complete lifecycle logs:
# - episode_context_started
# - episode_stage_started: article_selection
# - episode_stage_completed: article_selection (duration: X.Xs)
# - episode_stage_started: topic_discovery
# - llm_call_started
# - llm_call_completed
# - episode_stage_completed: topic_discovery
# - episode_context_exited

# 5. Open Langfuse
open http://localhost:3000

# 6. Verify LLM traces
# - See topic_discovery trace
# - See token counts and costs
```

**Scenario 2: Failure Handling with Alerts**
```bash
# 1. Cause episode failure (e.g., invalid podcast_id)
curl -X POST http://localhost:8000/episodes/generate -d '{"podcast_id": 999999}'

# 2. Check logs for error context
# - episode_context_exited_with_error
# - episode_stage_failed with stack trace

# 3. Check email inbox for alert
# Subject: [PodForger Alert] Episode Generation Failed - Episode 123

# 4. Check audit_logs table
psql -d podforger -c "SELECT * FROM audit_logs WHERE action_type='episode_generation_failed';"
```

### Coverage Verification

```bash
pytest backend/tests/ --cov=backend --cov-report=html
open htmlcov/index.html
```

**Target Coverage**:
- `backend/app/core/logging.py`: 95%+
- `backend/app/middleware/request_tracing.py`: 90%+
- `backend/app/core/episode_context.py`: 90%+
- `backend/app/core/stage_tracker.py`: 85%+
- `backend/app/services/audit_service.py`: 85%+
- `backend/app/core/langfuse_client.py`: 80%+
- Overall: 80%+

---

## Success Criteria

You are DONE when ALL of the following are true:

**Functional**:
- ✅ Structured logging configured (JSON for prod, console for dev)
- ✅ Request tracing middleware adds X-Request-ID headers
- ✅ Episode context manager binds episode_id to all logs
- ✅ Stage tracker logs start/complete/fail with timing
- ✅ Audit service writes to audit_logs table
- ✅ Dozzle running at http://localhost:8080
- ✅ Prometheus metrics for episode stages
- ✅ Email alerts for critical failures
- ✅ Langfuse running at http://localhost:3000
- ✅ LLM calls tracked in Langfuse

**Testing**:
- ✅ 60+ tests passing
- ✅ 80%+ test coverage overall
- ✅ Component-specific coverage targets met
- ✅ No skipped tests
- ✅ Edge cases covered

**Quality**:
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods
- ✅ No TODO comments
- ✅ Linting passes (ruff, black, mypy)
- ✅ Docker log rotation configured

**Observability**:
- ✅ Can filter logs by episode_id in Dozzle
- ✅ Can see complete episode lifecycle in logs
- ✅ Can identify failure stage and cause from logs
- ✅ Can see LLM costs in Langfuse
- ✅ Email alerts received for failures

**Documentation**:
- ✅ All functions documented with docstrings
- ✅ Docker setup documented in docker-compose.yml

---

## Common Pitfalls to Avoid

1. **Don't skip TDD**: Write tests FIRST for all components
2. **Don't forget context cleanup**: Always clear contextvars after use
3. **Don't log sensitive data**: No passwords, tokens, or PII in logs
4. **Don't block on email**: Use async SMTP or queue for alerts
5. **Don't skip Docker log rotation**: Will fill disk without rotation
6. **Don't hardcode environment**: Use environment variables
7. **Don't test with production Langfuse**: Use test mode or mock
8. **Don't forget exception handling**: Stage tracker must handle all errors

---

## Time Breakdown

| Phase | Description | Time |
|-------|-------------|------|
| 1 | Core Logging Infrastructure | 8h |
| 2 | Request & Episode Context | 10h |
| 3 | Audit, Monitoring & Alerts | 8h |
| 4 | Langfuse & Advanced Features | 6h |
| **Total** | | **32h** |

**Weekly Breakdown**:
- Week 1: Phase 1 + Phase 2 (Tasks 2.1-2.3)
- Week 2: Phase 2 (Tasks 2.4-2.5) + Phase 3 (Tasks 3.1-3.4)
- Week 3: Phase 3 (Tasks 3.5-3.6) + Phase 4 (Tasks 4.1-4.2)
- Week 4: Phase 4 (Tasks 4.3-4.4) + Testing & Validation

---

## References

- **Design Document**: `docs/design/DD-13-Observability-Logging-System.md` (3,320 lines - complete specification)
- **Implementation Checklist**: `docs/design/DD-13-Implementation-Checklist.md` (TDD-driven tasks)
- **Conceptual Guide**: `docs/observability-guide.md`
- **TDD Methodology**: `CLAUDE.md` + `docs/prompts/QUICK-START.md`

---

**Remember**: Quality over speed. Observability is critical infrastructure. A well-tested, properly implemented logging system will save countless hours of debugging.

Good luck! 🚀
