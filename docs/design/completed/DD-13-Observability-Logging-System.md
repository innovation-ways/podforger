# DD-13: Observability & Logging System

**Status**: Ready for Implementation
**Created**: 2025-10-27
**Author**: Development Team
**Related Documents**:
- [Observability Guide](../observability-guide.md) - Conceptual overview
- [DD-13 Implementation Checklist](./DD-13-Implementation-Checklist.md) - Actionable tasks

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Detailed Design](#detailed-design)
   - [Component 1: Core Logging Infrastructure](#component-1-core-logging-infrastructure)
   - [Component 2: Request Tracing Middleware](#component-2-request-tracing-middleware)
   - [Component 3: Episode Context Manager](#component-3-episode-context-manager)
   - [Component 4: Episode Stage Tracking](#component-4-episode-stage-tracking)
   - [Component 5: Audit Service](#component-5-audit-service)
   - [Component 6: Langfuse Integration](#component-6-langfuse-integration)
   - [Component 7: Log Viewing (Dozzle)](#component-7-log-viewing-dozzle)
   - [Component 8: Prometheus Metrics](#component-8-prometheus-metrics)
   - [Component 9: Email Alerting](#component-9-email-alerting)
   - [Component 10: Performance Profiling](#component-10-performance-profiling)
4. [API Contracts](#api-contracts)
5. [Testing Strategy](#testing-strategy)
6. [Implementation Phases](#implementation-phases)
7. [Migration & Rollout](#migration--rollout)
8. [Monitoring & Validation](#monitoring--validation)
9. [Future Enhancements](#future-enhancements)

---

## Overview

### Problem Statement

PodForger's episode generation pipeline is complex, involving multiple async operations across services (RSS ingestion, article classification, topic discovery, script generation, audio generation). Currently, when episode generation fails or behaves unexpectedly:

**Pain Points**:
1. **No correlation between logs** - Logs from different episode generations are mixed together, making it impossible to track a single episode's journey
2. **Unknown failure points** - When generation fails, can't identify which stage failed (articles, topics, scripts, audio)
3. **Limited error context** - Exception messages lack sufficient context about what was being processed
4. **No visibility into LLM costs** - Can't track how much each episode costs in LLM API usage
5. **No performance insights** - Don't know how long each stage takes or where bottlenecks are
6. **No audit trail** - Can't track user actions or system events for compliance

### Goals & Success Criteria

**Primary Goals**:
1. ✅ **Episode Correlation**: Every log from an episode generation has `episode_id`, easy to filter
2. ✅ **Stage Visibility**: Know exactly which stage of pipeline is executing or where it failed
3. ✅ **Error Context**: Full context when failures occur (stage, inputs, partial results, stack traces)
4. ✅ **Performance Tracking**: Track timing for each stage, identify bottlenecks
5. ✅ **Cost Visibility**: See LLM costs per episode in both logs and Langfuse
6. ✅ **Audit Trail**: Database audit_logs for compliance and user action tracking

**Success Criteria**:
- Developer can filter logs by episode_id in Docker logs or Dozzle
- Developer can see full episode lifecycle in chronological order
- When episode fails, logs show exactly which stage and why
- LLM costs per episode are visible in Langfuse dashboard
- Performance bottlenecks are identifiable from logs
- Audit trail captures all episode lifecycle events
- 80%+ test coverage for all observability code

### Scope

**Included**:
- Structured logging with JSON output for Docker
- Request/episode correlation IDs
- Middleware for request tracing
- Episode context manager for automatic correlation
- Stage tracking throughout episode pipeline
- Enhanced error logging with full context
- Audit service for database audit trail
- Langfuse setup for LLM observability
- Dozzle for log viewing (Docker logs)
- Docker log rotation configuration
- Prometheus metrics integration
- Email alerting for critical failures
- Performance profiling infrastructure
- Loki migration path documentation

**Excluded** (Future Enhancements):
- Real-time dashboards (beyond Langfuse)
- Advanced analytics and ML on logs
- OpenTelemetry distributed tracing (use Langfuse instead)
- Log-based anomaly detection
- Custom log aggregation beyond Loki

---

## Architecture

### System Components

```
┌─────────────────────────────────────────────────────────────────┐
│  PODFORGER APPLICATION                                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐         ┌────────────────────┐           │
│  │  FastAPI         │────────▶│  Request Tracing   │           │
│  │  Application     │  HTTP   │  Middleware        │           │
│  └────────┬─────────┘         └─────────┬──────────┘           │
│           │                             │                        │
│           │  ┌──────────────────────────▼──────────────┐       │
│           │  │  Structured Logging (Structlog)         │       │
│           │  │  - Context Variables (request_id,        │       │
│           │  │    episode_id, stage)                    │       │
│           │  │  - JSON Renderer (production)            │       │
│           │  │  - Console Renderer (development)        │       │
│           │  └──────────────────┬───────────────────────┘       │
│           │                     │                                │
│           ▼                     ▼                                │
│  ┌──────────────────┐  ┌────────────────────┐                  │
│  │  Episode Tasks   │  │  Services Layer    │                  │
│  │  - Episode       │  │  - Episode Service │                  │
│  │    Context Mgr   │  │  - Topic Discovery │                  │
│  │  - Stage Logs    │  │  - Script Gen      │                  │
│  └────────┬─────────┘  └─────────┬──────────┘                  │
│           │                       │                              │
│           └───────────┬───────────┘                              │
│                       │                                          │
│           ┌───────────▼───────────┐                             │
│           │  Audit Service        │                             │
│           │  - Database writes    │                             │
│           │  - audit_logs table   │                             │
│           └───────────┬───────────┘                             │
│                       │                                          │
│           ┌───────────▼───────────┐                             │
│           │  Langfuse Client      │                             │
│           │  - LLM trace tracking │                             │
│           │  - Cost calculation   │                             │
│           └───────────────────────┘                             │
└─────────────────────────────────────────────────────────────────┘
                        │
                        │ Docker Logs (JSON)
                        ▼
┌─────────────────────────────────────────────────────────────────┐
│  LOG VIEWING & STORAGE                                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐         ┌────────────────────┐           │
│  │  Docker Log      │────────▶│  Dozzle Web UI     │           │
│  │  Files           │  Read   │  http://localhost: │           │
│  │  (rotated)       │         │  8080              │           │
│  └──────────────────┘         └────────────────────┘           │
│           │                                                       │
│           │ (Optional upgrade)                                   │
│           ▼                                                       │
│  ┌──────────────────┐         ┌────────────────────┐           │
│  │  Promtail        │────────▶│  Loki              │           │
│  │  (Log shipper)   │  Ship   │  (Log aggregator)  │           │
│  └──────────────────┘         └─────────┬──────────┘           │
│                                          │                        │
│                                          ▼                        │
│                               ┌────────────────────┐             │
│                               │  Grafana           │             │
│                               │  (Dashboards)      │             │
│                               └────────────────────┘             │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow

**1. API Request Flow**:
```
User Request
    ↓
FastAPI App
    ↓
RequestTracingMiddleware (generate request_id)
    ↓
Bind request_id to structlog context
    ↓
Route Handler (API endpoint)
    ↓
Service Layer (automatic request_id in all logs)
    ↓
Response (with X-Request-ID header)
```

**2. Episode Generation Flow**:
```
POST /episodes/generate
    ↓
Create Episode in DB
    ↓
Queue episode_generation task (with request_id)
    ↓
Worker picks up task
    ↓
episode_context(episode_id=123) entered
    ↓
All logs have episode_id=123 and request_id
    ↓
Stage: article_selection
    ├─ Log: episode_stage_started
    ├─ Execute: ArticleSelectionService
    └─ Log: episode_stage_completed (with duration)
    ↓
Stage: topic_discovery
    ├─ Log: episode_stage_started
    ├─ Execute: TopicDiscoveryService
    ├─ Log: llm_call_started
    ├─ Langfuse: Create trace
    ├─ Log: llm_call_completed
    └─ Log: episode_stage_completed
    ↓
... (remaining stages)
    ↓
episode_context exited
    ↓
Episode completed or failed (logged + audited)
```

**3. Log Output Flow**:
```
Service Code: logger.info("event_name", key="value")
    ↓
Structlog Processors:
    ├─ Add timestamp (ISO 8601)
    ├─ Add log level
    ├─ Add logger name
    ├─ Merge context vars (request_id, episode_id)
    ├─ Add stack info (if error)
    └─ Render (JSON or Console)
    ↓
Output to Docker stdout
    ↓
Docker JSON log driver
    ↓
Log file on disk (rotated, compressed)
    ↓
Dozzle reads and displays
OR
    ↓
Promtail ships to Loki → Grafana
```

### Integration Points

| Component A | Component B | Integration Method | Data Exchanged |
|-------------|-------------|-------------------|----------------|
| FastAPI | RequestTracingMiddleware | ASGI middleware | HTTP request/response |
| Middleware | Structlog | Context variables | request_id |
| Episode Tasks | Episode Context Manager | Async context manager | episode_id |
| All Services | Structlog | Logger calls | Event name, fields |
| Audit Service | PostgreSQL | SQLAlchemy async | Audit log entries |
| LLM Services | Langfuse | Decorators & client | Traces, generations |
| Docker | Dozzle | Docker socket | Log files |
| Promtail | Loki | HTTP API | Log streams |

---

## Detailed Design

### Component 1: Core Logging Infrastructure

**File**: `backend/app/core/logging.py`

**Purpose**: Configure structured logging for the entire application with environment-specific output formats.

#### Class/Function Specifications

##### `configure_logging(environment: str) -> None`

Configures global structlog instance with appropriate processors for the environment.

**Signature**:
```python
def configure_logging(environment: str = "development") -> None:
    """
    Configure structured logging for the application.

    Sets up structlog with environment-specific renderers and processors.
    Must be called once during application startup before any logging occurs.

    Args:
        environment: Environment name ("development" or "production").
                     Defaults to "development".
                     - "development": Human-readable console output
                     - "production": JSON output for log aggregation

    Returns:
        None

    Raises:
        ValueError: If environment is not "development" or "production"

    Side Effects:
        - Configures global structlog instance
        - Configures standard library logging
        - Sets up log level (DEBUG for dev, INFO for prod)

    Example:
        >>> from app.core.logging import configure_logging
        >>> configure_logging("production")
        # All subsequent logger.info() calls will output JSON
    """
```

**Implementation Details**:

```python
import logging
import sys
from typing import List, Any

import structlog


def configure_logging(environment: str = "development") -> None:
    """Configure structured logging for the application."""

    # Validate environment
    if environment not in ("development", "production"):
        raise ValueError(
            f"Invalid environment '{environment}'. "
            f"Must be 'development' or 'production'"
        )

    # Shared processors for both structlog and stdlib logging
    shared_processors: List[Any] = [
        # Merge context variables (request_id, episode_id, etc.)
        structlog.contextvars.merge_contextvars,

        # Add log level to output
        structlog.stdlib.add_log_level,

        # Add logger name to output
        structlog.stdlib.add_logger_name,

        # Add ISO 8601 timestamp
        structlog.processors.TimeStamper(fmt="iso"),

        # Add stack info for exceptions
        structlog.processors.StackInfoRenderer(),
    ]

    # Environment-specific processors
    if environment == "development":
        # Human-readable console output for development
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True)
        ]
        log_level = logging.DEBUG
    else:
        # JSON output for production (easier to parse)
        processors = shared_processors + [
            # Format tracebacks as dicts for JSON
            structlog.processors.dict_tracebacks,

            # Render as JSON
            structlog.processors.JSONRenderer()
        ]
        log_level = logging.INFO

    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    # Log configuration completion
    logger = structlog.get_logger(__name__)
    logger.info(
        "logging_configured",
        environment=environment,
        log_level=logging.getLevelName(log_level),
        output_format="json" if environment == "production" else "console",
    )
```

**Error Handling**:
- Validates environment parameter
- Raises `ValueError` for invalid environments
- Logs configuration success

**Performance Considerations**:
- Processors are evaluated for every log call
- Use `cache_logger_on_first_use=True` to avoid repeated logger creation
- JSON rendering is slightly slower than console but negligible

**Thread Safety**:
- Structlog is thread-safe by design
- Context variables use `contextvars` which are async-safe
- No additional synchronization needed

#### Usage Examples

**Example 1: Application Startup**

```python
# backend/app/main.py
from fastapi import FastAPI
from app.core.config import settings
from app.core.logging import configure_logging

app = FastAPI()

@app.on_event("startup")
async def startup_event():
    # Configure logging first thing
    configure_logging(environment=settings.ENVIRONMENT)

    # Now all logging is properly configured
    import structlog
    logger = structlog.get_logger(__name__)
    logger.info("application_starting", app_name=settings.APP_NAME)
```

**Example 2: Development Logging**

```python
# In development, logs are human-readable
configure_logging("development")

logger = structlog.get_logger(__name__)
logger.info("user_registered", user_id=123, email="user@example.com")

# Console output (colored):
# 2025-10-27T10:15:30Z [info     ] user_registered user_id=123 email=user@example.com
```

**Example 3: Production Logging**

```python
# In production, logs are JSON
configure_logging("production")

logger = structlog.get_logger(__name__)
logger.info("user_registered", user_id=123, email="user@example.com")

# JSON output:
# {"timestamp": "2025-10-27T10:15:30.123Z", "level": "info", "event": "user_registered", "user_id": 123, "email": "user@example.com"}
```

**Complete File**: `backend/app/core/logging.py`

```python
"""
Structured Logging Configuration

Configures structlog for environment-specific logging output.
Supports both development (human-readable) and production (JSON) formats.
"""

import logging
import sys
from typing import List, Any

import structlog


def configure_logging(environment: str = "development") -> None:
    """
    Configure structured logging for the application.

    Sets up structlog with environment-specific renderers and processors.
    Must be called once during application startup before any logging occurs.

    Args:
        environment: Environment name ("development" or "production").
                     Defaults to "development".
                     - "development": Human-readable console output
                     - "production": JSON output for log aggregation

    Returns:
        None

    Raises:
        ValueError: If environment is not "development" or "production"

    Side Effects:
        - Configures global structlog instance
        - Configures standard library logging
        - Sets up log level (DEBUG for dev, INFO for prod)

    Example:
        >>> from app.core.logging import configure_logging
        >>> configure_logging("production")
        # All subsequent logger.info() calls will output JSON
    """

    # Validate environment
    if environment not in ("development", "production"):
        raise ValueError(
            f"Invalid environment '{environment}'. "
            f"Must be 'development' or 'production'"
        )

    # Shared processors for both structlog and stdlib logging
    shared_processors: List[Any] = [
        # Merge context variables (request_id, episode_id, etc.)
        structlog.contextvars.merge_contextvars,

        # Add log level to output
        structlog.stdlib.add_log_level,

        # Add logger name to output
        structlog.stdlib.add_logger_name,

        # Add ISO 8601 timestamp
        structlog.processors.TimeStamper(fmt="iso"),

        # Add stack info for exceptions
        structlog.processors.StackInfoRenderer(),
    ]

    # Environment-specific processors
    if environment == "development":
        # Human-readable console output for development
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True)
        ]
        log_level = logging.DEBUG
    else:
        # JSON output for production (easier to parse)
        processors = shared_processors + [
            # Format tracebacks as dicts for JSON
            structlog.processors.dict_tracebacks,

            # Render as JSON
            structlog.processors.JSONRenderer()
        ]
        log_level = logging.INFO

    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    # Log configuration completion
    logger = structlog.get_logger(__name__)
    logger.info(
        "logging_configured",
        environment=environment,
        log_level=logging.getLevelName(log_level),
        output_format="json" if environment == "production" else "console",
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Get a logger instance for the given module name.

    Convenience function for getting structured loggers.

    Args:
        name: Module name (usually __name__)

    Returns:
        Configured structlog logger instance

    Example:
        >>> logger = get_logger(__name__)
        >>> logger.info("event_name", key="value")
    """
    return structlog.get_logger(name)
```

#### Testing Specifications

**Test File**: `backend/tests/unit/core/test_logging.py`

**Test Coverage Target**: 95%+

**Test Cases**:

1. **test_configure_logging_development**
   - Verify development environment configures console renderer
   - Verify log level is DEBUG
   - Verify output is human-readable (not JSON)

2. **test_configure_logging_production**
   - Verify production environment configures JSON renderer
   - Verify log level is INFO
   - Verify output is valid JSON

3. **test_configure_logging_invalid_environment**
   - Verify raises ValueError for invalid environment
   - Verify error message is descriptive

4. **test_logging_includes_context_variables**
   - Bind context variable
   - Verify log output includes context variable

5. **test_logging_includes_timestamp**
   - Verify log output includes ISO 8601 timestamp

6. **test_logging_includes_log_level**
   - Verify log output includes log level

7. **test_logging_includes_logger_name**
   - Verify log output includes logger name

8. **test_logging_exception_includes_traceback**
   - Log exception with exc_info=True
   - Verify traceback is included

**Example Test Implementation**:

```python
"""Tests for structured logging configuration"""

import json
import logging
from io import StringIO
from unittest.mock import patch

import pytest
import structlog

from app.core.logging import configure_logging, get_logger


class TestConfigureLogging:
    """Test logging configuration"""

    def test_configure_logging_development(self, capsys):
        """Test development environment configuration"""
        # Configure for development
        configure_logging("development")

        # Get logger and log
        logger = get_logger(__name__)
        logger.info("test_event", key="value")

        # Capture output
        captured = capsys.readouterr()

        # Verify human-readable output
        assert "test_event" in captured.out
        assert "key=value" in captured.out

        # Verify not JSON
        with pytest.raises(json.JSONDecodeError):
            json.loads(captured.out.strip())

    def test_configure_logging_production(self, capsys):
        """Test production environment configuration"""
        # Configure for production
        configure_logging("production")

        # Get logger and log
        logger = get_logger(__name__)
        logger.info("test_event", key="value")

        # Capture output
        captured = capsys.readouterr()

        # Parse JSON output
        log_lines = captured.out.strip().split("\n")
        # Skip first line (logging_configured)
        log_data = json.loads(log_lines[-1])

        # Verify JSON structure
        assert log_data["event"] == "test_event"
        assert log_data["key"] == "value"
        assert log_data["level"] == "info"
        assert "timestamp" in log_data

    def test_configure_logging_invalid_environment(self):
        """Test invalid environment raises ValueError"""
        with pytest.raises(ValueError) as exc_info:
            configure_logging("invalid")

        assert "Invalid environment" in str(exc_info.value)
        assert "Must be 'development' or 'production'" in str(exc_info.value)

    def test_logging_includes_context_variables(self, capsys):
        """Test context variables appear in logs"""
        configure_logging("production")

        logger = get_logger(__name__)

        # Bind context variable
        structlog.contextvars.bind_contextvars(request_id="abc-123")

        logger.info("test_event")

        # Clear context
        structlog.contextvars.clear_contextvars()

        # Capture output
        captured = capsys.readouterr()
        log_lines = captured.out.strip().split("\n")
        log_data = json.loads(log_lines[-1])

        # Verify context variable present
        assert log_data["request_id"] == "abc-123"

    def test_logging_includes_timestamp(self, capsys):
        """Test logs include ISO 8601 timestamp"""
        configure_logging("production")

        logger = get_logger(__name__)
        logger.info("test_event")

        captured = capsys.readouterr()
        log_lines = captured.out.strip().split("\n")
        log_data = json.loads(log_lines[-1])

        # Verify timestamp format (ISO 8601)
        assert "timestamp" in log_data
        assert "T" in log_data["timestamp"]  # ISO format contains T
        assert "Z" in log_data["timestamp"]  # UTC indicator
```

---

### Component 2: Request Tracing Middleware

**File**: `backend/app/middleware/request_tracing.py`

**Purpose**: Generate and propagate request correlation IDs through all API requests and background tasks.

#### Class Specifications

##### `RequestTracingMiddleware`

ASGI middleware that adds request tracing to all HTTP requests.

**Class Structure**:
```python
class RequestTracingMiddleware:
    """
    ASGI middleware for request tracing and correlation.

    Generates a unique request ID for each request, binds it to structlog
    context, and includes it in response headers. Also measures request
    duration and logs request/response information.

    Attributes:
        app: The ASGI application to wrap
    """
```

**Methods**:

##### `__init__(app: ASGIApp) -> None`

Initialize middleware with ASGI application.

**Signature**:
```python
def __init__(self, app: ASGIApp) -> None:
    """
    Initialize request tracing middleware.

    Args:
        app: ASGI application instance to wrap

    Returns:
        None
    """
```

##### `async __call__(request: Request, call_next: RequestResponseEndpoint) -> Response`

Process request with tracing.

**Signature**:
```python
async def __call__(
    self,
    request: Request,
    call_next: RequestResponseEndpoint
) -> Response:
    """
    Process HTTP request with tracing.

    Generates or extracts request ID, binds to context, logs request/response,
    measures duration, and adds correlation ID to response headers.

    Args:
        request: Incoming HTTP request
        call_next: Next middleware or route handler

    Returns:
        HTTP response with X-Request-ID header

    Side Effects:
        - Binds request_id to structlog context
        - Clears context after request
        - Logs request_started and request_completed events
        - Adds X-Request-ID header to response

    Example:
        # Middleware is registered in main.py:
        app.add_middleware(RequestTracingMiddleware)

        # Then all requests automatically have request_id:
        logger.info("processing") # {"request_id": "abc-123", "event": "processing"}
    """
```

**Complete Implementation**:

```python
"""
Request Tracing Middleware

ASGI middleware for generating and propagating request correlation IDs.
"""

import time
import uuid
from typing import Callable

import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp

logger = structlog.get_logger(__name__)


class RequestTracingMiddleware(BaseHTTPMiddleware):
    """
    ASGI middleware for request tracing and correlation.

    Generates a unique request ID for each request, binds it to structlog
    context, and includes it in response headers. Also measures request
    duration and logs request/response information.
    """

    def __init__(self, app: ASGIApp) -> None:
        """
        Initialize request tracing middleware.

        Args:
            app: ASGI application instance to wrap
        """
        super().__init__(app)

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint
    ) -> Response:
        """
        Process HTTP request with tracing.

        Generates or extracts request ID, binds to context, logs request/response,
        measures duration, and adds correlation ID to response headers.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware or route handler

        Returns:
            HTTP response with X-Request-ID header
        """
        # Generate or extract request ID
        request_id = request.headers.get("X-Request-ID")
        if not request_id:
            request_id = str(uuid.uuid4())

        # Clear any existing context and bind request ID
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            path=request.url.path,
            method=request.method,
            client_ip=request.client.host if request.client else None,
        )

        # Start timing
        start_time = time.time()

        # Log request started
        logger.info(
            "request_started",
            path=request.url.path,
            method=request.method,
        )

        try:
            # Process request
            response = await call_next(request)

            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Log request completed
            logger.info(
                "request_completed",
                status_code=response.status_code,
                duration_ms=round(duration_ms, 2),
            )

            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id

            return response

        except Exception as e:
            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Log request failed
            logger.error(
                "request_failed",
                error=str(e),
                error_type=type(e).__name__,
                duration_ms=round(duration_ms, 2),
                exc_info=True,
            )

            # Re-raise exception
            raise

        finally:
            # Clear context after request
            # Note: Don't clear if this is an episode generation task
            # (episode_id context will be managed by episode_context manager)
            pass


def get_request_id() -> str | None:
    """
    Get current request ID from context.

    Returns:
        Request ID string if in request context, None otherwise

    Example:
        >>> request_id = get_request_id()
        >>> if request_id:
        ...     print(f"Processing request {request_id}")
    """
    # Access context variable
    try:
        # structlog stores context in contextvars
        # This is a simplified version - in practice, structlog handles this
        import contextvars
        # You would need to define this contextvar at module level
        # For now, return None as placeholder
        return None
    except (LookupError, AttributeError):
        return None
```

#### Usage Examples

**Example 1: Register Middleware**

```python
# backend/app/main.py
from fastapi import FastAPI
from app.middleware.request_tracing import RequestTracingMiddleware

app = FastAPI()

# Register middleware
app.add_middleware(RequestTracingMiddleware)

@app.get("/health")
async def health_check():
    # Logs automatically have request_id
    logger.info("health_check_called")
    return {"status": "healthy"}
```

**Example 2: Client Provides Request ID**

```bash
# Client sends X-Request-ID header
curl -H "X-Request-ID: my-custom-id" http://localhost:8000/health

# Server logs will use "my-custom-id" as request_id
# Response will include: X-Request-ID: my-custom-id
```

**Example 3: Auto-Generated Request ID**

```bash
# Client doesn't send X-Request-ID
curl http://localhost:8000/health

# Server generates UUID: "abc-123-def-456"
# Response will include: X-Request-ID: abc-123-def-456
```

#### Testing Specifications

**Test File**: `backend/tests/unit/middleware/test_request_tracing.py`

**Test Coverage Target**: 90%+

**Test Cases**:

1. **test_middleware_generates_request_id**
   - Make request without X-Request-ID header
   - Verify response has X-Request-ID header
   - Verify ID is valid UUID format

2. **test_middleware_uses_provided_request_id**
   - Make request with X-Request-ID header
   - Verify response has same X-Request-ID
   - Verify logs contain provided ID

3. **test_middleware_binds_context_variables**
   - Make request
   - Capture logs
   - Verify logs contain request_id, path, method, client_ip

4. **test_middleware_logs_request_started**
   - Make request
   - Verify request_started event logged
   - Verify event contains path and method

5. **test_middleware_logs_request_completed**
   - Make request
   - Verify request_completed event logged
   - Verify event contains status_code and duration_ms

6. **test_middleware_logs_request_failed**
   - Make request that raises exception
   - Verify request_failed event logged
   - Verify event contains error, error_type, duration_ms

7. **test_middleware_measures_duration**
   - Make slow request
   - Verify duration_ms is reasonable

8. **test_middleware_clears_context_after_request**
   - Make first request
   - Make second request
   - Verify second request doesn't have first request's context

**Example Test Implementation**:

```python
"""Tests for request tracing middleware"""

import json
import uuid
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
import structlog

from app.middleware.request_tracing import RequestTracingMiddleware


@pytest.fixture
def app():
    """Create test FastAPI application with middleware"""
    app = FastAPI()
    app.add_middleware(RequestTracingMiddleware)

    @app.get("/test")
    async def test_endpoint():
        return {"message": "test"}

    @app.get("/error")
    async def error_endpoint():
        raise ValueError("Test error")

    return app


@pytest.fixture
def client(app):
    """Create test client"""
    return TestClient(app)


class TestRequestTracingMiddleware:
    """Test request tracing middleware"""

    def test_middleware_generates_request_id(self, client):
        """Test middleware generates request ID when not provided"""
        response = client.get("/test")

        # Verify response has X-Request-ID header
        assert "X-Request-ID" in response.headers

        # Verify ID is valid UUID format
        request_id = response.headers["X-Request-ID"]
        try:
            uuid.UUID(request_id)
        except ValueError:
            pytest.fail(f"Invalid UUID format: {request_id}")

    def test_middleware_uses_provided_request_id(self, client):
        """Test middleware uses provided request ID"""
        custom_id = "my-custom-request-id"

        response = client.get(
            "/test",
            headers={"X-Request-ID": custom_id}
        )

        # Verify response has same request ID
        assert response.headers["X-Request-ID"] == custom_id

    def test_middleware_logs_request_started(self, client, capsys):
        """Test middleware logs request_started event"""
        response = client.get("/test")

        # Capture logs
        captured = capsys.readouterr()

        # Verify request_started logged
        assert "request_started" in captured.out
        assert "path=/test" in captured.out or '"/test"' in captured.out
        assert "method=GET" in captured.out or '"GET"' in captured.out

    def test_middleware_logs_request_completed(self, client, capsys):
        """Test middleware logs request_completed event"""
        response = client.get("/test")

        # Capture logs
        captured = capsys.readouterr()

        # Verify request_completed logged
        assert "request_completed" in captured.out
        assert "status_code=200" in captured.out or '"status_code": 200' in captured.out
        assert "duration_ms" in captured.out

    def test_middleware_logs_request_failed(self, client, capsys):
        """Test middleware logs request_failed event when exception occurs"""
        # Make request to error endpoint
        with pytest.raises(Exception):
            client.get("/error")

        # Capture logs
        captured = capsys.readouterr()

        # Verify request_failed logged
        assert "request_failed" in captured.out
        assert "error" in captured.out
        assert "ValueError" in captured.out
```

---

### Component 3: Episode Context Manager

**File**: `backend/app/core/episode_context.py`

**Purpose**: Provide async context manager for automatically binding episode_id to all logs during episode generation.

#### Class Specifications

##### `EpisodeContext`

Async context manager for episode-scoped logging context.

**Class Structure**:
```python
class EpisodeContext:
    """
    Async context manager for episode-scoped logging.

    Automatically binds episode_id to structlog context for the duration
    of episode generation, ensuring all logs are correlated.

    Attributes:
        episode_id: Episode ID to bind to context
        additional_context: Additional key-value pairs to bind
    """
```

**Methods**:

##### `__init__(episode_id: int, **kwargs: Any) -> None`

Initialize episode context with ID and optional additional context.

**Signature**:
```python
def __init__(self, episode_id: int, **kwargs: Any) -> None:
    """
    Initialize episode context manager.

    Args:
        episode_id: Episode database ID
        **kwargs: Additional context variables to bind (e.g., podcast_id=123)

    Returns:
        None

    Example:
        >>> async with EpisodeContext(episode_id=123, podcast_id=456):
        ...     logger.info("processing")
        # Log output: {"episode_id": 123, "podcast_id": 456, "event": "processing"}
    """
```

##### `async __aenter__() -> "EpisodeContext"`

Enter episode context and bind variables.

**Signature**:
```python
async def __aenter__(self) -> "EpisodeContext":
    """
    Enter episode context.

    Binds episode_id and additional context variables to structlog.
    Logs episode_context_started event.

    Returns:
        Self for context manager protocol

    Side Effects:
        - Binds episode_id to structlog context
        - Binds additional context variables
        - Logs episode_context_started event
    """
```

##### `async __aexit__(exc_type, exc_val, exc_tb) -> None`

Exit episode context and clear variables.

**Signature**:
```python
async def __aexit__(
    self,
    exc_type: type[BaseException] | None,
    exc_val: BaseException | None,
    exc_tb: Any | None
) -> None:
    """
    Exit episode context.

    Logs episode_context_exited event with exception info if present.
    Does NOT clear context variables (they persist for request duration).

    Args:
        exc_type: Exception type if exception occurred, None otherwise
        exc_val: Exception instance if exception occurred, None otherwise
        exc_tb: Exception traceback if exception occurred, None otherwise

    Returns:
        None (does not suppress exceptions)

    Side Effects:
        - Logs episode_context_exited event
        - Logs exception details if present
    """
```

**Complete Implementation**:

```python
"""
Episode Context Manager

Async context manager for automatic episode_id correlation in logs.
"""

from typing import Any, Optional
import structlog

logger = structlog.get_logger(__name__)


class EpisodeContext:
    """
    Async context manager for episode-scoped logging.

    Automatically binds episode_id to structlog context for the duration
    of episode generation, ensuring all logs are correlated.
    """

    def __init__(self, episode_id: int, **kwargs: Any) -> None:
        """
        Initialize episode context manager.

        Args:
            episode_id: Episode database ID
            **kwargs: Additional context variables to bind (e.g., podcast_id=123)
        """
        self.episode_id = episode_id
        self.additional_context = kwargs

    async def __aenter__(self) -> "EpisodeContext":
        """
        Enter episode context.

        Binds episode_id and additional context variables to structlog.
        Logs episode_context_started event.

        Returns:
            Self for context manager protocol
        """
        # Bind episode_id to context
        structlog.contextvars.bind_contextvars(
            episode_id=self.episode_id,
            **self.additional_context
        )

        # Log context start
        logger.info(
            "episode_context_started",
            episode_id=self.episode_id,
            additional_context=list(self.additional_context.keys())
        )

        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any | None
    ) -> None:
        """
        Exit episode context.

        Logs episode_context_exited event with exception info if present.
        Does NOT clear context variables (they persist for request duration).

        Args:
            exc_type: Exception type if exception occurred
            exc_val: Exception instance if exception occurred
            exc_tb: Exception traceback if exception occurred
        """
        if exc_type is not None:
            # Log exception details
            logger.error(
                "episode_context_exited_with_error",
                episode_id=self.episode_id,
                error=str(exc_val),
                error_type=exc_type.__name__,
                exc_info=True,
            )
        else:
            # Log normal exit
            logger.info(
                "episode_context_exited",
                episode_id=self.episode_id
            )

        # Do NOT clear context variables
        # They should persist for the request duration
        # Only RequestTracingMiddleware clears context


# Convenience function
async def episode_context(episode_id: int, **kwargs: Any) -> EpisodeContext:
    """
    Create episode context manager.

    Convenience function for creating EpisodeContext instances.

    Args:
        episode_id: Episode database ID
        **kwargs: Additional context variables to bind

    Returns:
        EpisodeContext instance

    Example:
        >>> async with episode_context(episode_id=123, podcast_id=456):
        ...     await generate_episode_content()
    """
    return EpisodeContext(episode_id=episode_id, **kwargs)
```

#### Usage Examples

**Example 1: Episode Generation Task**

```python
# backend/app/tasks/episode_tasks.py
from app.core.episode_context import episode_context
import structlog

logger = structlog.get_logger(__name__)

@register_task("episode_generation")
async def generate_episode_content_task(payload: dict) -> None:
    episode_id = payload.get("episode_id")

    # Enter episode context
    async with episode_context(episode_id=episode_id):
        # All logs now automatically have episode_id=123
        logger.info("starting_article_selection")

        # Call services - logs will have episode_id
        await article_service.select_articles(podcast_id=1)

        logger.info("article_selection_completed")
```

**Example 2: With Additional Context**

```python
async with episode_context(episode_id=123, podcast_id=456, user_id=789):
    # All logs have episode_id, podcast_id, and user_id
    logger.info("processing")
    # Output: {"episode_id": 123, "podcast_id": 456, "user_id": 789, "event": "processing"}
```

**Example 3: Exception Handling**

```python
try:
    async with episode_context(episode_id=123):
        logger.info("starting_generation")
        raise ValueError("Something went wrong")
except ValueError:
    # episode_context_exited_with_error logged automatically
    logger.info("handling_error")
```

#### Testing Specifications

**Test File**: `backend/tests/unit/core/test_episode_context.py`

**Test Coverage Target**: 95%+

**Test Cases**:

1. **test_episode_context_binds_episode_id**
   - Enter context with episode_id
   - Verify structlog context contains episode_id

2. **test_episode_context_binds_additional_variables**
   - Enter context with episode_id and podcast_id
   - Verify both variables in context

3. **test_episode_context_logs_started**
   - Enter context
   - Verify episode_context_started logged

4. **test_episode_context_logs_exited**
   - Enter and exit context normally
   - Verify episode_context_exited logged

5. **test_episode_context_logs_error_on_exception**
   - Raise exception inside context
   - Verify episode_context_exited_with_error logged
   - Verify exception details included

6. **test_episode_context_does_not_suppress_exceptions**
   - Raise exception inside context
   - Verify exception propagates

7. **test_nested_episode_contexts**
   - Test nested contexts (edge case)
   - Verify inner context variables override outer

8. **test_episode_context_with_logging**
   - Log inside episode context
   - Verify logs contain episode_id

**Example Test Implementation**:

```python
"""Tests for episode context manager"""

import pytest
import structlog

from app.core.episode_context import EpisodeContext, episode_context


class TestEpisodeContext:
    """Test episode context manager"""

    @pytest.mark.asyncio
    async def test_episode_context_binds_episode_id(self, capsys):
        """Test context binds episode_id"""
        async with episode_context(episode_id=123):
            logger = structlog.get_logger(__name__)
            logger.info("test_event")

        # Capture logs
        captured = capsys.readouterr()

        # Verify episode_id in output
        assert "episode_id=123" in captured.out or '"episode_id": 123' in captured.out

    @pytest.mark.asyncio
    async def test_episode_context_logs_started(self, capsys):
        """Test context logs started event"""
        async with episode_context(episode_id=123):
            pass

        captured = capsys.readouterr()
        assert "episode_context_started" in captured.out

    @pytest.mark.asyncio
    async def test_episode_context_logs_exited(self, capsys):
        """Test context logs exited event"""
        async with episode_context(episode_id=123):
            pass

        captured = capsys.readouterr()
        assert "episode_context_exited" in captured.out

    @pytest.mark.asyncio
    async def test_episode_context_logs_error_on_exception(self, capsys):
        """Test context logs error when exception occurs"""
        with pytest.raises(ValueError):
            async with episode_context(episode_id=123):
                raise ValueError("Test error")

        captured = capsys.readouterr()
        assert "episode_context_exited_with_error" in captured.out
        assert "ValueError" in captured.out

    @pytest.mark.asyncio
    async def test_episode_context_does_not_suppress_exceptions(self):
        """Test exceptions propagate through context"""
        with pytest.raises(ValueError) as exc_info:
            async with episode_context(episode_id=123):
                raise ValueError("Test error")

        assert "Test error" in str(exc_info.value)
```

---

### Component 4: Episode Stage Tracking

**File**: `backend/app/core/episode_stage.py`

**Purpose**: Track and log episode generation pipeline stages with timing and status.

#### Function Specifications

##### `log_stage_start(stage_name: str, **metadata: Any) -> float`

Log the start of an episode stage.

**Signature**:
```python
def log_stage_start(stage_name: str, **metadata: Any) -> float:
    """
    Log the start of an episode generation stage.

    Records start time and logs stage_started event with metadata.
    Returns start time for duration calculation.

    Args:
        stage_name: Name of the stage (e.g., "article_selection", "topic_discovery")
        **metadata: Additional metadata about the stage (e.g., article_count=10)

    Returns:
        Start time (time.time()) for use with log_stage_completed

    Side Effects:
        - Logs episode_stage_started event with stage and metadata

    Example:
        >>> start_time = log_stage_start("article_selection", podcast_id=123)
        >>> # ... do work ...
        >>> log_stage_completed("article_selection", start_time, result_count=5)
    """
```

##### `log_stage_completed(stage_name: str, start_time: float, **result_metadata: Any) -> None`

Log the completion of an episode stage with duration.

**Signature**:
```python
def log_stage_completed(
    stage_name: str,
    start_time: float,
    **result_metadata: Any
) -> None:
    """
    Log the completion of an episode generation stage.

    Calculates duration and logs stage_completed event with results.

    Args:
        stage_name: Name of the stage (must match log_stage_start)
        start_time: Start time returned from log_stage_start
        **result_metadata: Results of the stage (e.g., selected_count=5)

    Returns:
        None

    Side Effects:
        - Logs episode_stage_completed event with duration and results
        - Records Prometheus metric for stage duration

    Example:
        >>> start_time = log_stage_start("topic_discovery")
        >>> topics = await discover_topics()
        >>> log_stage_completed("topic_discovery", start_time, topic_count=len(topics))
    """
```

##### `log_stage_failed(stage_name: str, start_time: float, error: Exception, **context: Any) -> None`

Log stage failure with error details.

**Signature**:
```python
def log_stage_failed(
    stage_name: str,
    start_time: float,
    error: Exception,
    **context: Any
) -> None:
    """
    Log the failure of an episode generation stage.

    Calculates duration and logs stage_failed event with error details.

    Args:
        stage_name: Name of the stage
        start_time: Start time returned from log_stage_start
        error: Exception that caused failure
        **context: Additional context about failure

    Returns:
        None

    Side Effects:
        - Logs episode_stage_failed event with error details and stack trace
        - Records Prometheus metric for stage failure
        - Records audit log entry for failure

    Example:
        >>> start_time = log_stage_start("script_generation")
        >>> try:
        ...     await generate_scripts()
        >>> except Exception as e:
        ...     log_stage_failed("script_generation", start_time, e, partial_results=data)
        ...     raise
    """
```

##### `async def stage_tracker(stage_name: str, **metadata: Any) -> AsyncIterator[None]`

Async context manager for automatic stage tracking.

**Signature**:
```python
@asynccontextmanager
async def stage_tracker(stage_name: str, **metadata: Any) -> AsyncIterator[None]:
    """
    Async context manager for automatic stage tracking.

    Automatically logs stage start, completion, or failure with timing.
    Preferred over manual log_stage_* calls.

    Args:
        stage_name: Name of the stage
        **metadata: Stage metadata

    Yields:
        None

    Side Effects:
        - Logs episode_stage_started on entry
        - Logs episode_stage_completed on normal exit
        - Logs episode_stage_failed on exception
        - Records Prometheus metrics

    Example:
        >>> async with stage_tracker("article_selection", podcast_id=123):
        ...     articles = await select_articles()
        # Automatically logs start and completion with duration
    """
```

**Complete Implementation**:

```python
"""
Episode Stage Tracking

Functions and context managers for tracking episode generation stages.
"""

import time
from typing import Any, AsyncIterator
from contextlib import asynccontextmanager

import structlog
from app.core.metrics import episode_stage_duration

logger = structlog.get_logger(__name__)


def log_stage_start(stage_name: str, **metadata: Any) -> float:
    """
    Log the start of an episode generation stage.

    Records start time and logs stage_started event with metadata.
    Returns start time for duration calculation.

    Args:
        stage_name: Name of the stage (e.g., "article_selection")
        **metadata: Additional metadata about the stage

    Returns:
        Start time (time.time()) for use with log_stage_completed
    """
    logger.info(
        "episode_stage_started",
        stage=stage_name,
        **metadata
    )
    return time.time()


def log_stage_completed(
    stage_name: str,
    start_time: float,
    **result_metadata: Any
) -> None:
    """
    Log the completion of an episode generation stage.

    Calculates duration and logs stage_completed event with results.

    Args:
        stage_name: Name of the stage
        start_time: Start time returned from log_stage_start
        **result_metadata: Results of the stage
    """
    duration_seconds = time.time() - start_time

    logger.info(
        "episode_stage_completed",
        stage=stage_name,
        duration_seconds=round(duration_seconds, 3),
        **result_metadata
    )

    # Record Prometheus metric
    try:
        episode_stage_duration.labels(stage=stage_name).observe(duration_seconds)
    except Exception as e:
        logger.warning("failed_to_record_metrics", error=str(e))


def log_stage_failed(
    stage_name: str,
    start_time: float,
    error: Exception,
    **context: Any
) -> None:
    """
    Log the failure of an episode generation stage.

    Calculates duration and logs stage_failed event with error details.

    Args:
        stage_name: Name of the stage
        start_time: Start time returned from log_stage_start
        error: Exception that caused failure
        **context: Additional context about failure
    """
    duration_seconds = time.time() - start_time

    logger.error(
        "episode_stage_failed",
        stage=stage_name,
        duration_seconds=round(duration_seconds, 3),
        error=str(error),
        error_type=type(error).__name__,
        exc_info=True,
        **context
    )

    # Record Prometheus metric
    try:
        from app.core.metrics import episode_stage_failures
        episode_stage_failures.labels(stage=stage_name).inc()
    except Exception as e:
        logger.warning("failed_to_record_failure_metric", error=str(e))


@asynccontextmanager
async def stage_tracker(stage_name: str, **metadata: Any) -> AsyncIterator[None]:
    """
    Async context manager for automatic stage tracking.

    Automatically logs stage start, completion, or failure with timing.

    Args:
        stage_name: Name of the stage
        **metadata: Stage metadata

    Yields:
        None
    """
    start_time = log_stage_start(stage_name, **metadata)

    try:
        yield
        log_stage_completed(stage_name, start_time)
    except Exception as e:
        log_stage_failed(stage_name, start_time, e)
        raise
```

#### Usage Examples

**Example 1: Manual Stage Tracking**

```python
# backend/app/services/article_selection_service.py
from app.core.episode_stage import log_stage_start, log_stage_completed
import structlog

logger = structlog.get_logger(__name__)

async def select_articles_for_episode(episode_id: int, podcast_id: int):
    # Start stage
    start_time = log_stage_start("article_selection", podcast_id=podcast_id)

    try:
        # Do work
        articles = await fetch_classified_articles(podcast_id)
        selected = await score_and_select(articles, target_count=10)

        # Complete stage
        log_stage_completed(
            "article_selection",
            start_time,
            selected_count=len(selected),
            candidate_count=len(articles)
        )

        return selected

    except Exception as e:
        log_stage_failed("article_selection", start_time, e)
        raise
```

**Example 2: Context Manager (Preferred)**

```python
# backend/app/services/topic_discovery_service.py
from app.core.episode_stage import stage_tracker

async def discover_topics_for_episode(episode_id: int, articles: list):
    async with stage_tracker("topic_discovery", article_count=len(articles)):
        # Work is automatically timed and logged
        clusters = await cluster_articles(articles)
        topics = await generate_topics_from_clusters(clusters)
        return topics
    # Logs episode_stage_completed with duration automatically
```

**Example 3: Nested Stages**

```python
async def generate_complete_episode(episode_id: int):
    async with stage_tracker("episode_generation_full", episode_id=episode_id):

        async with stage_tracker("article_selection"):
            articles = await select_articles()

        async with stage_tracker("topic_discovery"):
            topics = await discover_topics(articles)

        async with stage_tracker("script_generation"):
            scripts = await generate_scripts(topics)
```

#### Testing Specifications

**Test File**: `backend/tests/unit/core/test_episode_stage.py`

**Test Coverage Target**: 90%+

**Test Cases**:

1. **test_log_stage_start**
   - Call log_stage_start
   - Verify returns float (time)
   - Verify logs episode_stage_started

2. **test_log_stage_completed**
   - Log stage start and completed
   - Verify logs episode_stage_completed with duration

3. **test_log_stage_failed**
   - Log stage start and failed with exception
   - Verify logs episode_stage_failed with error details

4. **test_stage_tracker_success**
   - Use stage_tracker context manager
   - Verify logs start and completed

5. **test_stage_tracker_failure**
   - Use stage_tracker with exception
   - Verify logs start and failed
   - Verify exception propagates

6. **test_stage_duration_calculation**
   - Mock time.time() to control duration
   - Verify duration is calculated correctly

7. **test_prometheus_metrics_recorded**
   - Mock Prometheus histogram
   - Verify episode_stage_duration.observe() called

---
### Component 5: Audit Service

**File**: `backend/app/services/audit_service.py`

**Purpose**: Write audit logs to database for compliance, user action tracking, and system event recording.

#### Class Specifications

##### `AuditService`

Service for creating audit log entries in the database.

**Methods**:

##### `__init__(session: AsyncSession) -> None`

Initialize audit service with database session.

**Signature**:
```python
def __init__(self, session: AsyncSession) -> None:
    """
    Initialize audit service.

    Args:
        session: SQLAlchemy async session

    Returns:
        None
    """
```

##### `async log_episode_event(episode_id: int, event_type: str, success: bool, **details: Any) -> None`

Log episode lifecycle event to database.

**Signature**:
```python
async def log_episode_event(
    self,
    episode_id: int,
    event_type: str,
    success: bool = True,
    **details: Any
) -> None:
    """
    Log episode event to audit_logs table.

    Args:
        episode_id: Episode ID
        event_type: Type of event (e.g., "episode_created", "generation_started")
        success: Whether event succeeded (default: True)
        **details: Additional JSON details

    Returns:
        None

    Side Effects:
        - Creates entry in audit_logs table
        - Logs audit_log_created event
    """
```

##### `async log_user_action(user_id: int, action: str, resource: str, **details: Any) -> None`

Log user action for compliance tracking.

**Signature**:
```python
async def log_user_action(
    self,
    user_id: int,
    action: str,
    resource: str,
    success: bool = True,
    **details: Any
) -> None:
    """
    Log user action to audit_logs table.

    Args:
        user_id: User ID performing action
        action: Action performed (e.g., "create", "update", "delete")
        resource: Resource affected (e.g., "episode", "podcast")
        success: Whether action succeeded
        **details: Additional JSON details (e.g., episode_id=123)

    Returns:
        None
    """
```

**Complete Implementation**:

```python
"""
Audit Service

Database audit logging for compliance and event tracking.
"""

from typing import Any, Optional
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession

import structlog
from app.models.audit import AuditLog

logger = structlog.get_logger(__name__)


class AuditService:
    """Service for audit logging to database"""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize audit service with database session"""
        self.db = session

    async def log_episode_event(
        self,
        episode_id: int,
        event_type: str,
        success: bool = True,
        **details: Any
    ) -> None:
        """
        Log episode event to audit_logs table.

        Args:
            episode_id: Episode ID
            event_type: Type of event
            success: Whether event succeeded
            **details: Additional JSON details
        """
        try:
            audit_entry = AuditLog(
                user_id=None,  # System event
                action_type=event_type,
                action_details={
                    "episode_id": episode_id,
                    **details
                },
                success=1 if success else 0,
                timestamp=datetime.now(timezone.utc)
            )

            self.db.add(audit_entry)
            await self.db.commit()

            logger.info(
                "audit_log_created",
                event_type=event_type,
                episode_id=episode_id,
                success=success
            )

        except Exception as e:
            logger.error(
                "audit_log_failed",
                event_type=event_type,
                error=str(e),
                exc_info=True
            )
            # Don't raise - audit failure shouldn't break main flow

    async def log_user_action(
        self,
        user_id: int,
        action: str,
        resource: str,
        success: bool = True,
        **details: Any
    ) -> None:
        """
        Log user action to audit_logs table.

        Args:
            user_id: User ID performing action
            action: Action performed
            resource: Resource affected
            success: Whether action succeeded
            **details: Additional JSON details
        """
        try:
            action_type = f"{resource}_{action}"

            audit_entry = AuditLog(
                user_id=user_id,
                action_type=action_type,
                action_details=details,
                success=1 if success else 0,
                timestamp=datetime.now(timezone.utc)
            )

            self.db.add(audit_entry)
            await self.db.commit()

            logger.info(
                "audit_log_created",
                user_id=user_id,
                action=action,
                resource=resource,
                success=success
            )

        except Exception as e:
            logger.error(
                "audit_log_failed",
                user_id=user_id,
                action=action,
                error=str(e),
                exc_info=True
            )

    async def query_audit_logs(
        self,
        episode_id: Optional[int] = None,
        user_id: Optional[int] = None,
        action_type: Optional[str] = None,
        limit: int = 100
    ) -> list[AuditLog]:
        """
        Query audit logs with filters.

        Args:
            episode_id: Filter by episode
            user_id: Filter by user
            action_type: Filter by action type
            limit: Maximum records to return

        Returns:
            List of AuditLog records
        """
        from sqlalchemy import select, and_

        query = select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit)

        filters = []
        if episode_id is not None:
            filters.append(AuditLog.action_details["episode_id"].astext == str(episode_id))
        if user_id is not None:
            filters.append(AuditLog.user_id == user_id)
        if action_type is not None:
            filters.append(AuditLog.action_type == action_type)

        if filters:
            query = query.where(and_(*filters))

        result = await self.db.execute(query)
        return list(result.scalars().all())
```

#### Usage Examples

**Example 1: Log Episode Creation**

```python
# backend/app/api/v1/episodes.py
from app.services.audit_service import AuditService

@router.post("/episodes")
async def create_episode(request: CreateEpisodeRequest, db: AsyncSession):
    # Create episode
    episode = Episode(...)
    db.add(episode)
    await db.commit()

    # Audit log
    audit = AuditService(db)
    await audit.log_episode_event(
        episode_id=episode.episode_id,
        event_type="episode_created",
        podcast_id=episode.podcast_id,
        created_by_user=current_user.user_id
    )

    return episode
```

**Example 2: Log User Action**

```python
# Log user deleting an episode
audit = AuditService(db)
await audit.log_user_action(
    user_id=current_user.user_id,
    action="delete",
    resource="episode",
    episode_id=123,
    podcast_id=456
)
```

**Example 3: Query Audit Trail**

```python
# Get all events for episode
audit = AuditService(db)
logs = await audit.query_audit_logs(episode_id=123, limit=50)

for log in logs:
    print(f"{log.timestamp}: {log.action_type} - {log.action_details}")
```

#### Testing Specifications

**Test File**: `backend/tests/unit/services/test_audit_service.py`

**Test Coverage Target**: 85%+

**Test Cases**:

1. **test_log_episode_event_creates_record**
   - Log episode event
   - Query database
   - Verify record created

2. **test_log_user_action_creates_record**
   - Log user action
   - Verify user_id, action_type, details stored

3. **test_audit_logging_does_not_raise_on_error**
   - Mock database error
   - Verify exception caught and logged
   - Verify main flow continues

4. **test_query_audit_logs_by_episode**
   - Create multiple audit logs
   - Query by episode_id
   - Verify correct logs returned

5. **test_query_audit_logs_by_user**
   - Create audit logs for multiple users
   - Query by user_id
   - Verify filtering works

6. **test_query_audit_logs_respects_limit**
   - Create 200 audit logs
   - Query with limit=50
   - Verify returns 50 records

---

### Component 6: Langfuse Integration

**File**: `backend/app/core/langfuse_client.py`

**Purpose**: Configure Langfuse client for LLM observability (deferred to Phase 4).

**Note**: This component is included for completeness but implementation is deferred to Phase 4 per user requirements.

#### Configuration Specifications

##### `setup_langfuse() -> Langfuse | None`

Initialize Langfuse client if credentials available.

**Signature**:
```python
def setup_langfuse() -> Langfuse | None:
    """
    Initialize Langfuse client for LLM observability.

    Reads configuration from settings and returns client if credentials present.
    Returns None if Langfuse not configured (graceful degradation).

    Returns:
        Langfuse client instance or None if not configured

    Side Effects:
        - Logs langfuse_initialized or langfuse_not_configured

    Example:
        >>> langfuse = setup_langfuse()
        >>> if langfuse:
        ...     trace = langfuse.trace(name="generation")
    """
```

**Implementation Placeholder** (Phase 4):

```python
"""
Langfuse Client Configuration

LLM observability integration (Phase 4).
"""

from typing import Optional
import structlog
from langfuse import Langfuse
from app.core.config import settings

logger = structlog.get_logger(__name__)


def setup_langfuse() -> Optional[Langfuse]:
    """
    Initialize Langfuse client for LLM observability.

    Returns:
        Langfuse client or None if not configured
    """
    if not settings.LANGFUSE_PUBLIC_KEY or not settings.LANGFUSE_SECRET_KEY:
        logger.info("langfuse_not_configured", message="Langfuse keys not set, skipping")
        return None

    try:
        client = Langfuse(
            public_key=settings.LANGFUSE_PUBLIC_KEY,
            secret_key=settings.LANGFUSE_SECRET_KEY,
            host=settings.LANGFUSE_URL,
        )

        logger.info("langfuse_initialized", host=settings.LANGFUSE_URL)
        return client

    except Exception as e:
        logger.error("langfuse_init_failed", error=str(e), exc_info=True)
        return None


# Global instance
langfuse_client = setup_langfuse()
```

**Usage** (Phase 4):

```python
# In LLM service
from app.core.langfuse_client import langfuse_client

if langfuse_client:
    trace = langfuse_client.trace(
        name="topic_generation",
        metadata={"episode_id": 123}
    )
```

---

### Component 7: Log Viewing (Dozzle)

**File**: `docker-compose.yml` (update)

**Purpose**: Add Dozzle container for web-based log viewing.

#### Docker Compose Configuration

**Service Definition**:

```yaml
services:
  # ... existing services ...

  dozzle:
    image: amir20/dozzle:latest
    container_name: podforger_dozzle
    restart: unless-stopped
    ports:
      - "8080:8080"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
    environment:
      DOZZLE_LEVEL: info
      DOZZLE_TAILSIZE: 500
      DOZZLE_FILTER: "name=podforger_*"
    networks:
      - podforger_network
    labels:
      - "com.dozzle.enable=true"
```

#### Log Rotation Configuration

Add to backend service in docker-compose.yml:

```yaml
services:
  backend:
    # ... existing config ...
    logging:
      driver: "json-file"
      options:
        max-size: "10m"        # Rotate after 10MB
        max-file: "3"          # Keep 3 rotated files
        compress: "true"       # Compress rotated files
```

#### Usage Guide

**Accessing Dozzle**:
1. Start services: `docker-compose up -d`
2. Open browser: `http://localhost:8080`
3. View logs for any container
4. Filter by container name: `podforger_backend`
5. Search logs: Enter search term in search box
6. Live tail: Logs auto-update in real-time

**Dozzle Features**:
- Multi-container viewing
- Search and filter
- Log export
- Real-time streaming
- Color-coded log levels (if using JSON)

---

### Component 8: Prometheus Metrics Enhancement

**File**: `backend/app/core/metrics.py` (update existing)

**Purpose**: Add episode-specific Prometheus metrics.

#### Metric Definitions

**Add to existing metrics.py**:

```python
from prometheus_client import Histogram, Counter

# Episode stage duration tracking
episode_stage_duration = Histogram(
    "podforger_episode_stage_duration_seconds",
    "Duration of episode generation stages",
    ["stage"],  # Labels: article_selection, topic_discovery, etc.
    buckets=(1, 5, 10, 30, 60, 120, 300, 600)  # seconds
)

# Episode stage failures
episode_stage_failures = Counter(
    "podforger_episode_stage_failures_total",
    "Count of episode stage failures",
    ["stage", "error_type"]
)

# Episode generation success rate
episode_generation_complete = Counter(
    "podforger_episode_generation_complete_total",
    "Count of successful episode generations",
    ["podcast_id"]
)

episode_generation_failed = Counter(
    "podforger_episode_generation_failed_total",
    "Count of failed episode generations",
    ["podcast_id", "stage"]
)
```

**Usage**:

```python
from app.core.metrics import episode_stage_duration, episode_stage_failures

# Record stage duration
with episode_stage_duration.labels(stage="article_selection").time():
    await select_articles()

# Record failure
episode_stage_failures.labels(stage="topic_discovery", error_type="LLMError").inc()
```

**Prometheus Queries**:

```promql
# Average stage duration by stage
rate(podforger_episode_stage_duration_seconds_sum[5m])
/ rate(podforger_episode_stage_duration_seconds_count[5m])

# Episode success rate
sum(rate(podforger_episode_generation_complete_total[1h]))
/ (sum(rate(podforger_episode_generation_complete_total[1h]))
   + sum(rate(podforger_episode_generation_failed_total[1h])))
```

---

### Component 9: Email Alerting

**File**: `backend/app/core/alerts.py`

**Purpose**: Send email alerts for critical failures.

#### Configuration

**Add to settings**:

```python
class Settings(BaseSettings):
    # ... existing settings ...

    # Email alerting
    ALERT_EMAIL_ENABLED: bool = False
    ALERT_EMAIL_SMTP_HOST: str = "smtp.gmail.com"
    ALERT_EMAIL_SMTP_PORT: int = 587
    ALERT_EMAIL_FROM: str = "noreply@podforger.com"
    ALERT_EMAIL_TO: list[str] = []
    ALERT_EMAIL_PASSWORD: str = ""
```

#### Implementation

```python
"""
Email Alerting

Send email alerts for critical failures.
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional

import structlog
from app.core.config import settings

logger = structlog.get_logger(__name__)


async def send_alert_email(
    subject: str,
    body: str,
    severity: str = "critical"
) -> None:
    """
    Send alert email for critical failures.

    Args:
        subject: Email subject
        body: Email body (can be HTML)
        severity: Alert severity (info, warning, critical)

    Returns:
        None

    Side Effects:
        - Sends email via SMTP
        - Logs email_alert_sent or email_alert_failed
    """
    if not settings.ALERT_EMAIL_ENABLED:
        logger.debug("email_alerts_disabled")
        return

    if not settings.ALERT_EMAIL_TO:
        logger.warning("no_alert_recipients_configured")
        return

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"[{severity.upper()}] {subject}"
        msg["From"] = settings.ALERT_EMAIL_FROM
        msg["To"] = ", ".join(settings.ALERT_EMAIL_TO)

        msg.attach(MIMEText(body, "html"))

        with smtplib.SMTP(settings.ALERT_EMAIL_SMTP_HOST, settings.ALERT_EMAIL_SMTP_PORT) as server:
            server.starttls()
            server.login(settings.ALERT_EMAIL_FROM, settings.ALERT_EMAIL_PASSWORD)
            server.send_message(msg)

        logger.info(
            "email_alert_sent",
            subject=subject,
            severity=severity,
            recipients=len(settings.ALERT_EMAIL_TO)
        )

    except Exception as e:
        logger.error(
            "email_alert_failed",
            subject=subject,
            error=str(e),
            exc_info=True
        )
```

**Usage**:

```python
from app.core.alerts import send_alert_email

# Alert on episode generation failure
await send_alert_email(
    subject=f"Episode generation failed for episode {episode_id}",
    body=f"""
    <h2>Episode Generation Failure</h2>
    <p><strong>Episode ID:</strong> {episode_id}</p>
    <p><strong>Stage:</strong> {stage}</p>
    <p><strong>Error:</strong> {error}</p>
    <p><strong>Time:</strong> {timestamp}</p>
    """,
    severity="critical"
)
```

---

### Component 10: Performance Profiling

**File**: `backend/app/core/profiling.py`

**Purpose**: Optional performance profiling for bottleneck identification.

#### Implementation

```python
"""
Performance Profiling

Context manager for profiling code sections.
"""

import cProfile
import pstats
from io import StringIO
from contextlib import contextmanager
from typing import Iterator

import structlog

logger = structlog.get_logger(__name__)


@contextmanager
def profile_section(section_name: str, enabled: bool = False) -> Iterator[None]:
    """
    Profile a code section and log results.

    Args:
        section_name: Name of section being profiled
        enabled: Whether profiling is enabled (default: False)

    Yields:
        None

    Side Effects:
        - Logs profile_results with top functions by cumulative time

    Example:
        >>> with profile_section("article_selection", enabled=True):
        ...     await select_articles()
    """
    if not enabled:
        yield
        return

    profiler = cProfile.Profile()
    profiler.enable()

    try:
        yield
    finally:
        profiler.disable()

        # Generate stats
        stream = StringIO()
        stats = pstats.Stats(profiler, stream=stream)
        stats.sort_stats("cumulative")
        stats.print_stats(20)  # Top 20 functions

        # Log results
        logger.info(
            "profile_results",
            section=section_name,
            stats=stream.getvalue()
        )
```

**Usage**:

```python
from app.core.profiling import profile_section
from app.core.config import settings

# Profile slow section
with profile_section("topic_discovery", enabled=settings.PROFILING_ENABLED):
    topics = await discover_topics(articles)
```

---

## API Contracts

### Logging Event Names

Standardized event names for consistency:

**Episode Lifecycle**:
- `episode_context_started` - Episode context entered
- `episode_context_exited` - Episode context exited normally
- `episode_context_exited_with_error` - Episode context exited with exception
- `episode_stage_started` - Episode stage started
- `episode_stage_completed` - Episode stage completed successfully
- `episode_stage_failed` - Episode stage failed with error

**Request Lifecycle**:
- `request_started` - HTTP request received
- `request_completed` - HTTP request completed successfully
- `request_failed` - HTTP request failed with error

**Audit Events**:
- `audit_log_created` - Audit log entry created
- `audit_log_failed` - Audit log creation failed

**System Events**:
- `logging_configured` - Logging system initialized
- `langfuse_initialized` - Langfuse client initialized
- `langfuse_not_configured` - Langfuse keys not set
- `email_alert_sent` - Alert email sent
- `email_alert_failed` - Alert email failed

### Log Field Conventions

**Required Fields** (automatically added by structlog):
- `timestamp` - ISO 8601 timestamp
- `level` - Log level (debug, info, warning, error)
- `event` - Event name
- `logger` - Logger name (module)

**Context Fields** (added by middleware/context managers):
- `request_id` - Request correlation ID
- `episode_id` - Episode correlation ID
- `podcast_id` - Podcast ID
- `user_id` - User ID (if authenticated)

**Stage Fields**:
- `stage` - Stage name
- `duration_seconds` - Stage duration
- `error` - Error message (if failed)
- `error_type` - Exception class name (if failed)

### Database Schema (Audit Logs)

**audit_logs table**:
```sql
CREATE TABLE audit_logs (
    log_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    action_type VARCHAR(100) NOT NULL,
    action_details JSONB,
    success SMALLINT NOT NULL,  -- 1 = success, 0 = failure
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_timestamp ON audit_logs(timestamp DESC);
CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_action_type ON audit_logs(action_type);
CREATE INDEX idx_audit_logs_episode_id ON audit_logs((action_details->>'episode_id'));
```

---

## Testing Strategy

### Test Coverage Requirements

**Component Coverage Targets**:
- Core Logging: 95%+
- Request Tracing: 90%+
- Episode Context: 95%+
- Episode Stage: 90%+
- Audit Service: 85%+
- Metrics: 80%+
- Alerts: 75%+
- Profiling: 70%+

**Overall Target**: 80%+ combined coverage

### Test Organization

```
backend/tests/
├── unit/
│   ├── core/
│   │   ├── test_logging.py
│   │   ├── test_episode_context.py
│   │   ├── test_episode_stage.py
│   │   ├── test_metrics.py
│   │   ├── test_alerts.py
│   │   └── test_profiling.py
│   ├── middleware/
│   │   └── test_request_tracing.py
│   └── services/
│       └── test_audit_service.py
└── integration/
    ├── test_episode_logging_flow.py
    ├── test_request_tracing_flow.py
    └── test_audit_trail.py
```

### Integration Test Scenarios

**Scenario 1: Complete Episode Generation Flow**
```python
async def test_complete_episode_logging_flow(test_db):
    """Test logging throughout entire episode generation"""
    # Setup
    episode_id = await create_test_episode(test_db)

    # Execute
    async with episode_context(episode_id=episode_id):
        async with stage_tracker("article_selection"):
            articles = await select_articles(test_db, podcast_id=1)

        async with stage_tracker("topic_discovery"):
            topics = await discover_topics(test_db, articles)

    # Verify
    audit_logs = await query_audit_logs(episode_id=episode_id)
    assert len(audit_logs) >= 2  # At least 2 stages logged

    # Verify logs contain episode_id
    # (would capture and parse actual log output)
```

**Scenario 2: Request Tracing with Nested Episode**
```python
async def test_request_and_episode_correlation(client):
    """Test request_id and episode_id both present"""
    response = client.post(
        "/episodes/generate",
        headers={"X-Request-ID": "test-request-123"},
        json={"podcast_id": 1}
    )

    # Verify response has request ID
    assert response.headers["X-Request-ID"] == "test-request-123"

    # Verify logs have both request_id and episode_id
    # (would capture and parse log output)
```

---

## Implementation Phases

### Phase 1: Core Logging (Week 1)
**Goal**: Basic structured logging operational

**Tasks**:
1. Implement `backend/app/core/logging.py`
   - `configure_logging()` function
   - Environment-specific renderers
   - Tests with 95%+ coverage

2. Update `backend/app/main.py`
   - Call `configure_logging()` on startup
   - Test in development and production modes

3. Docker log rotation
   - Update `docker-compose.yml` with logging config
   - Test log rotation after 10MB

**Acceptance Criteria**:
- ✅ Logs output to Docker stdout
- ✅ JSON format in production
- ✅ Console format in development
- ✅ Logs include timestamp, level, event
- ✅ Tests passing with 95%+ coverage

### Phase 2: Request & Episode Context (Week 1-2)
**Goal**: Correlation IDs working throughout app

**Tasks**:
1. Implement `backend/app/middleware/request_tracing.py`
   - `RequestTracingMiddleware` class
   - Tests with 90%+ coverage

2. Implement `backend/app/core/episode_context.py`
   - `EpisodeContext` class
   - Tests with 95%+ coverage

3. Implement `backend/app/core/episode_stage.py`
   - Stage tracking functions
   - `stage_tracker()` context manager
   - Tests with 90%+ coverage

4. Register middleware in `main.py`
   - Add middleware registration
   - Test middleware ordering

**Acceptance Criteria**:
- ✅ All HTTP requests have `request_id`
- ✅ All episode logs have `episode_id`
- ✅ `X-Request-ID` header in responses
- ✅ Stage timing logged automatically
- ✅ Tests passing with 90%+ coverage

### Phase 3: Audit & Monitoring (Week 2-3)
**Goal**: Database audit trail and metrics operational

**Tasks**:
1. Implement `backend/app/services/audit_service.py`
   - `AuditService` class
   - Tests with 85%+ coverage

2. Update `backend/app/core/metrics.py`
   - Add episode-specific metrics
   - Tests with 80%+ coverage

3. Add Dozzle to `docker-compose.yml`
   - Service definition
   - Test web UI access

4. Implement `backend/app/core/alerts.py`
   - Email alerting
   - Tests with 75%+ coverage

**Acceptance Criteria**:
- ✅ Audit logs written to database
- ✅ Episode events tracked in audit_logs
- ✅ Prometheus metrics exported
- ✅ Dozzle accessible at localhost:8080
- ✅ Email alerts configurable
- ✅ Tests passing with 80%+ coverage

### Phase 4: Langfuse & Advanced Features (Week 3-4)
**Goal**: LLM observability and performance profiling

**Tasks**:
1. Implement `backend/app/core/langfuse_client.py`
   - Langfuse initialization
   - Graceful degradation if not configured
   - Tests with 85%+ coverage

2. Integrate Langfuse in LLM services
   - Update `topic_discovery_service.py`
   - Update `script_generation_service.py`
   - Add Langfuse traces and generations

3. Implement `backend/app/core/profiling.py`
   - Performance profiling context manager
   - Tests with 70%+ coverage

4. Add Langfuse to `docker-compose.yml`
   - Langfuse server service
   - PostgreSQL for Langfuse

**Acceptance Criteria**:
- ✅ Langfuse dashboard accessible
- ✅ LLM calls tracked in Langfuse
- ✅ Costs visible in Langfuse
- ✅ Profiling available for slow sections
- ✅ Tests passing with 80%+ combined

---

## Migration & Rollout

### Migration Strategy

**Backward Compatibility**:
- All changes are additive
- Existing code continues to work
- No breaking changes to APIs
- Logging is opt-in per service

**Gradual Rollout**:
1. Deploy Phase 1 (Core Logging) to development
2. Monitor logs for 1 week
3. Deploy Phase 2 (Context) to development
4. Monitor correlation for 1 week
5. Deploy Phases 1-2 to production
6. Continue with Phases 3-4

**Rollback Plan**:
- Keep old logging code for 2 weeks
- Feature flag for new logging: `ENABLE_STRUCTURED_LOGGING`
- Can revert docker-compose.yml changes
- Database audit_logs table is append-only (safe)

### Deployment Checklist

**Pre-Deployment**:
- [ ] All tests passing with 80%+ coverage
- [ ] Code review completed
- [ ] Documentation updated
- [ ] Environment variables configured
- [ ] Docker images built successfully
- [ ] Dozzle service definition added
- [ ] Log rotation configured

**Deployment**:
- [ ] Deploy to development environment
- [ ] Verify logs appearing in Dozzle
- [ ] Test episode generation with logging
- [ ] Verify correlation IDs working
- [ ] Check audit_logs table populating
- [ ] Monitor Prometheus metrics

**Post-Deployment**:
- [ ] Monitor error rates (should not increase)
- [ ] Monitor log volume (ensure rotation working)
- [ ] Verify no performance degradation
- [ ] Check Dozzle accessibility
- [ ] Test log filtering by episode_id
- [ ] Verify email alerts (if enabled)

**Production Readiness**:
- [ ] All phase acceptance criteria met
- [ ] 1 week stable operation in development
- [ ] No critical bugs found
- [ ] Performance benchmarks pass
- [ ] Runbook documentation complete
- [ ] On-call team trained

---

## Monitoring & Validation

### Log Volume Monitoring

**Expected Log Volume**:
- Development: ~100-500 lines/minute
- Production: ~1000-5000 lines/minute (depends on usage)
- Per episode: ~50-200 log lines (all stages)

**Alerts**:
- Log volume >10K lines/minute (possible issue)
- Log errors >100/minute (system problems)
- Docker disk usage >80% (log rotation not working)

### Performance Impact

**Expected Overhead**:
- Structured logging: <1ms per log call
- JSON rendering: ~0.5ms per log
- Context variables: <0.1ms per log
- Audit DB writes: ~5-10ms per write (async)
- Overall impact: <2% latency increase

**Performance Validation**:
```python
# Benchmark logging overhead
import timeit

# Without logging
def work_without_logging():
    result = some_computation()
    return result

# With logging
def work_with_logging():
    logger.info("computation_started")
    result = some_computation()
    logger.info("computation_completed", result_size=len(result))
    return result

time_without = timeit.timeit(work_without_logging, number=1000)
time_with = timeit.timeit(work_with_logging, number=1000)

overhead_percent = ((time_with - time_without) / time_without) * 100
assert overhead_percent < 5.0, f"Logging overhead too high: {overhead_percent}%"
```

### Health Checks

**Logging System Health**:
```python
@router.get("/health/logging")
async def logging_health_check():
    """Check logging system health"""
    checks = {
        "structlog_configured": _check_structlog(),
        "log_rotation_configured": _check_log_rotation(),
        "dozzle_accessible": _check_dozzle(),
        "audit_logs_writable": await _check_audit_db(),
    }

    all_healthy = all(checks.values())
    status_code = 200 if all_healthy else 503

    return JSONResponse(
        content={"status": "healthy" if all_healthy else "unhealthy", "checks": checks},
        status_code=status_code
    )
```

**Prometheus Metrics Health**:
```promql
# Check if metrics are being recorded
rate(podforger_episode_stage_duration_seconds_count[5m]) > 0

# Check if failures are low
rate(podforger_episode_stage_failures_total[5m]) < 0.1
```

### Validation Scenarios

**Scenario 1: Episode Correlation**
```bash
# Generate episode
curl -X POST http://localhost:8000/episodes/generate \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 1}'

# Get episode_id from response
EPISODE_ID=123

# Check logs in Dozzle
# 1. Open http://localhost:8080
# 2. Search for: episode_id=123
# 3. Verify all stages present:
#    - episode_stage_started: article_selection
#    - episode_stage_completed: article_selection
#    - episode_stage_started: topic_discovery
#    - episode_stage_completed: topic_discovery
#    - ... etc
```

**Scenario 2: Request Tracing**
```bash
# Make request with custom request ID
curl -X GET http://localhost:8000/episodes/123 \
  -H "X-Request-ID: my-test-request-456"

# Check response header
# X-Request-ID: my-test-request-456

# Check logs
# Search Dozzle for: request_id=my-test-request-456
# Verify all related logs have this ID
```

**Scenario 3: Audit Trail**
```sql
-- Query audit logs for episode
SELECT
    action_type,
    action_details,
    success,
    timestamp
FROM audit_logs
WHERE action_details->>'episode_id' = '123'
ORDER BY timestamp;

-- Expected results:
-- | action_type          | success | timestamp           |
-- |----------------------|---------|---------------------|
-- | episode_created      | 1       | 2025-10-27 10:00:00 |
-- | generation_started   | 1       | 2025-10-27 10:00:01 |
-- | article_selection    | 1       | 2025-10-27 10:00:15 |
-- | topic_discovery      | 1       | 2025-10-27 10:00:45 |
-- | script_generation    | 1       | 2025-10-27 10:02:30 |
-- | generation_completed | 1       | 2025-10-27 10:05:00 |
```

---

## Future Enhancements

### Loki Migration Path

**When to Migrate**:
- Log volume >10GB/day
- Need centralized logging across multiple hosts
- Want advanced querying (regex, label filtering)
- Need longer retention (>7 days)

**Migration Steps**:
1. Add Promtail to docker-compose.yml
2. Add Loki to docker-compose.yml
3. Add Grafana to docker-compose.yml
4. Configure Promtail to ship logs to Loki
5. Keep Dozzle running (no breaking changes)
6. Create Grafana dashboards
7. Gradually transition to Grafana for log viewing

**Loki Configuration** (for future reference):
```yaml
services:
  promtail:
    image: grafana/promtail:latest
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - ./promtail-config.yml:/etc/promtail/config.yml
    command: -config.file=/etc/promtail/config.yml

  loki:
    image: grafana/loki:latest
    ports:
      - "3100:3100"
    volumes:
      - loki-data:/loki

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      GF_SECURITY_ADMIN_PASSWORD: admin
    volumes:
      - grafana-data:/var/lib/grafana
```

### Advanced Analytics

**Potential Enhancements**:
1. **Log-based anomaly detection**
   - ML model to detect unusual patterns
   - Alert on anomalies (e.g., sudden spike in failures)

2. **Episode success prediction**
   - Predict if episode will fail based on early stage metrics
   - Proactive intervention

3. **Cost optimization insights**
   - Analyze LLM costs per episode
   - Identify expensive operations
   - Suggest optimizations

4. **A/B testing framework**
   - Log A/B test assignments
   - Track metrics by experiment group
   - Statistical significance testing

### Distributed Tracing

**OpenTelemetry Integration**:
- Replace request_id with proper trace IDs
- Add span tracking for services
- Integrate with Jaeger/Zipkin
- Distributed tracing across services

**When to Implement**:
- Microservices architecture
- Multiple API calls per request
- Need to trace requests across services
- Performance optimization of distributed systems

---

## Appendix

### Glossary

**Structured Logging**: Logging with key-value pairs instead of plain text, enabling programmatic parsing and analysis.

**Correlation ID**: Unique identifier (UUID) that links related log entries across a workflow (e.g., request_id, episode_id).

**Context Variables**: Thread-local or async-local variables that are automatically included in log output (e.g., request_id from middleware).

**Audit Trail**: Immutable record of system events and user actions stored in database for compliance and forensic analysis.

**Log Rotation**: Automatic archival/deletion of old log files to prevent disk space exhaustion.

**Observability**: Ability to understand system internal state by examining external outputs (logs, metrics, traces).

### References

**Documentation**:
- [Structlog Documentation](https://www.structlog.org/en/stable/)
- [Dozzle Documentation](https://dozzle.dev/guide/getting-started)
- [Prometheus Client Python](https://github.com/prometheus/client_python)
- [Langfuse Documentation](https://langfuse.com/docs)
- [Loki Documentation](https://grafana.com/docs/loki/latest/)

**PodForger Documentation**:
- [Observability Guide](../observability-guide.md)
- [Architecture Overview](../architecture.md)
- [Database Data Model](../db_datamodel.md)
- [Project Roadmap](../project_roadmap.md)

### Contact & Support

**Implementation Questions**:
- Review this design document
- Check `/docs/observability-guide.md` for conceptual overview
- Consult implementation checklist: `DD-13-Implementation-Checklist.md`

**Issues & Bugs**:
- Create GitHub issue with tag `observability`
- Include logs, stack traces, and reproduction steps
- Reference this DD-13 document

---

**Document Status**: ✅ Ready for Implementation
**Last Updated**: 2025-10-27
**Review Required**: Yes (before Phase 1 implementation)
**Estimated Implementation**: 4 weeks (all phases)
