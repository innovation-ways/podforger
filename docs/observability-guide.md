# PodForger Observability Guide

**Last Updated**: 2025-11-07
**Status**: ✅ Core Observability Implemented (Structlog, Prometheus, Langfuse)
**Phase**: Phase 1 Complete - Backend Observability Operational
**Implementation Guide**: [DD-13: Observability & Logging System](./design/DD-13-Observability-Logging-System.md) (3320 lines, 10 components specified)
**Implementation Checklist**: [DD-13 Implementation Checklist](./design/DD-13-Implementation-Checklist.md) (TDD workflow, 80%+ coverage)

**Implementation Summary**:
- ✅ **Structlog**: JSON structured logging implemented across all services
- ✅ **Prometheus**: Metrics collection and export endpoints
- ✅ **Langfuse**: LLM observability, cost tracking, prompt monitoring
- ✅ **Docker Logging**: Configured with rotation (10MB max-size, 3 files)
- ⚠️ **Dozzle**: Log viewing web UI (DD-13 specification, implementation pending)
- ⚠️ **Email Alerts**: System (DD-13 specification, implementation pending)
- ⚠️ **Full DD-13 Rollout**: 4-phase implementation (estimated 4 weeks) - see DD-13 for details

---

## Table of Contents

1. [Overview](#overview)
2. [Observability Pillars](#observability-pillars)
3. [Logging Strategy](#logging-strategy)
4. [LLM Observability with Langfuse](#llm-observability-with-langfuse)
5. [Metrics & Monitoring](#metrics--monitoring)
6. [Distributed Tracing](#distributed-tracing)
7. [Error Tracking](#error-tracking)
8. [Performance Monitoring](#performance-monitoring)
9. [Security Monitoring](#security-monitoring)
10. [Alerting Strategy](#alerting-strategy)
11. [Dashboards](#dashboards)
12. [Cost Tracking](#cost-tracking)

---

## Overview

PodForger's observability strategy focuses on **cost-effective, self-hosted solutions** without recurring subscription fees. The primary goals are:

- **LLM Cost Tracking**: Monitor and optimize LLM API usage costs
- **Performance Insights**: Identify bottlenecks in episode generation pipeline
- **Error Detection**: Catch and diagnose failures quickly
- **Security Monitoring**: Detect prompt injection and abuse attempts
- **User Experience**: Track end-to-end user journey health

### Observability Stack

| Component | Tool | Purpose | Status | Cost |
|-----------|------|---------|--------|------|
| **LLM Tracking** | Langfuse | Prompt tracking, cost analysis, performance | ✅ Implemented | Free (self-hosted) |
| **Logging** | Structlog + JSON | Structured application logs | ✅ Implemented | Free |
| **Log Viewing** | Dozzle | Real-time Docker log viewer with web UI | ⚠️ DD-13 Spec | Free |
| **Metrics** | Prometheus | Application metrics, business KPIs | ✅ Implemented | Free |
| **Error Tracking** | Python logging + Sentry (optional) | Exception tracking | ✅ Partial | Free tier available |
| **Tracing** | Correlation IDs | Request/episode tracing (request_id, episode_id) | ✅ Implemented | Free |
| **Dashboards** | Langfuse UI | LLM insights, prompt analytics | ✅ Implemented | Free |
| **Alerting** | Email alerts | Critical failure notifications | ⚠️ DD-13 Spec | Free |
| **Profiling** | cProfile + py-spy | Performance profiling | ⚠️ DD-13 Spec | Free |

**Total Monthly Cost**: $0 (self-hosted) or ~$0-26 (with Sentry free tier)

**Implementation Notes**:
- ✅ Core observability operational (Structlog, Prometheus, Langfuse integrated)
- ⚠️ DD-13 specifies 10 components with 4-phase rollout (4 weeks)
- Phase 1-2: Core logging, metrics, tracing ✅ (already in production)
- Phase 3-4: Dozzle, email alerts, profiling ⚠️ (specified but not yet implemented)

**Migration Path**: Start with Dozzle for log viewing, optionally upgrade to Loki + Grafana for advanced features (centralized aggregation, long-term retention, complex queries). See DD-13 for migration details.

---

## Observability Pillars

### 1. Logs (Events)

**What happened?** Discrete events with timestamps and context.

**Examples**:
- User registered
- Episode generation started
- TTS request completed
- Classification job failed

### 2. Metrics (Aggregates)

**How much and how fast?** Numerical measurements over time.

**Examples**:
- Episodes generated per hour
- Average episode generation time
- LLM token usage per day
- Active user count

### 3. Traces (Flows)

**Where did the request go?** End-to-end request flow through system.

**Examples**:
- Episode generation: API → Worker → LLM → TTS → DB
- User login: Frontend → Backend → Database → JWT creation

### 4. Costs (Economics)

**How much does it cost?** Track financial impact of operations.

**Examples**:
- LLM API costs per podcast
- TTS generation costs per minute
- Storage costs per month

---

## Logging Strategy

### Structured Logging with Structlog

**Why Structlog?**
- ✅ Structured JSON logs (machine-readable)
- ✅ Automatic context propagation (request IDs, user IDs)
- ✅ Rich metadata without string formatting
- ✅ Easy filtering and querying

**Installation**:

```python
# requirements.txt
structlog>=23.1.0
python-json-logger>=2.0.0
```

**Configuration**:

**File**: `backend/app/core/logging.py`

```python
import logging
import structlog
from typing import Any
import sys

def configure_logging(environment: str = "development") -> None:
    """Configure structured logging for the application"""

    # Shared processors for both structlog and stdlib
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
    ]

    if environment == "development":
        # Human-readable console output for development
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer()
        ]
    else:
        # JSON output for production (easier to parse)
        processors = shared_processors + [
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer()
        ]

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
        level=logging.INFO if environment == "production" else logging.DEBUG,
    )

# Usage in application
logger = structlog.get_logger(__name__)
```

### Log Levels

| Level | When to Use | Examples |
|-------|-------------|----------|
| **DEBUG** | Development debugging | SQL queries, internal state changes |
| **INFO** | Normal operations | User actions, task completion, API calls |
| **WARNING** | Recoverable issues | Rate limit approaching, retry attempts |
| **ERROR** | Failures requiring attention | Failed API calls, invalid data |
| **CRITICAL** | System-wide failures | Database down, out of memory |

### Logging Patterns

**API Request Logging**:

```python
# backend/app/middleware/logging.py
from fastapi import Request, Response
import structlog
import time
import uuid

logger = structlog.get_logger(__name__)

async def log_requests(request: Request, call_next):
    """Log all API requests with timing and context"""

    # Generate request ID for tracing
    request_id = str(uuid.uuid4())

    # Add request context
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        request_id=request_id,
        path=request.url.path,
        method=request.method,
        client_ip=request.client.host,
    )

    start_time = time.time()

    logger.info(
        "request_started",
        path=request.url.path,
        method=request.method,
    )

    # Process request
    response: Response = await call_next(request)

    # Log completion
    duration = time.time() - start_time
    logger.info(
        "request_completed",
        status_code=response.status_code,
        duration_ms=round(duration * 1000, 2),
    )

    # Add request ID to response headers
    response.headers["X-Request-ID"] = request_id

    return response
```

**Worker Task Logging**:

```python
# backend/app/worker/tasks.py
import structlog

logger = structlog.get_logger(__name__)

async def process_task(task_id: int):
    """Process a task from the queue"""

    # Bind task context
    log = logger.bind(task_id=task_id)

    log.info("task_started")

    try:
        # Execute task
        result = await execute_task_logic()

        log.info(
            "task_completed",
            result=result,
            execution_time_ms=123,
        )

    except Exception as e:
        log.error(
            "task_failed",
            error=str(e),
            exc_info=True,  # Include traceback
        )
        raise
```

**LLM Request Logging**:

```python
# backend/app/services/llm.py
import structlog

logger = structlog.get_logger(__name__)

async def generate_topics(podcast_id: int, articles: list):
    """Generate topics using LLM"""

    log = logger.bind(
        podcast_id=podcast_id,
        article_count=len(articles),
        llm_provider="ollama",
    )

    log.info("llm_request_started", operation="topic_generation")

    try:
        response = await llm_client.generate(...)

        log.info(
            "llm_request_completed",
            tokens_used=response.token_count,
            cost_usd=calculate_cost(response.token_count),
            duration_ms=response.duration,
        )

        return response.topics

    except Exception as e:
        log.error(
            "llm_request_failed",
            error=str(e),
            exc_info=True,
        )
        raise
```

### Log Storage

**Development**: Console output (human-readable)

**Production**:
- **Option 1**: Docker JSON logs → External log aggregator (ELK, Loki)
- **Option 2**: File rotation with logrotate
- **Option 3**: CloudWatch/Datadog (if budget allows)

**Recommended (Budget-Friendly)**: Docker JSON logs with rotation

```yaml
# docker-compose.prod.yml
services:
  backend:
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

**Log Queries** (Docker):

```bash
# View logs for specific service
docker-compose logs -f backend

# Filter by log level
docker-compose logs backend | grep '"level":"error"'

# Search by request ID
docker-compose logs backend | grep 'request_id":"abc-123'

# Last 100 lines
docker-compose logs --tail=100 backend
```

---

## Log Viewing with Dozzle

**Dozzle** is a lightweight, real-time log viewer for Docker containers with a clean web UI. It provides a simple, cost-effective alternative to complex log aggregation systems like ELK or Loki for development and small-scale deployments.

### Why Dozzle?

**Advantages**:
- ✅ **Zero configuration** - No setup required, works out of the box
- ✅ **Lightweight** - < 10MB Docker image, minimal resource usage
- ✅ **Real-time streaming** - Logs update live as they're written
- ✅ **Multi-container support** - View logs from all containers in one place
- ✅ **Search and filter** - Find logs by container name, search text
- ✅ **No storage overhead** - Reads directly from Docker log files
- ✅ **Free and open source** - No licensing or subscription costs

**When to Use Dozzle**:
- Development and debugging
- Single-host deployments
- Log volume < 10GB/day
- Basic search and filtering needs
- Real-time log monitoring

**When to Upgrade to Loki + Grafana**:
- Log volume > 10GB/day
- Multi-host centralized logging needed
- Advanced querying required (regex, label filtering)
- Long-term retention needed (> 7 days)
- Complex alerting rules based on logs

### Setup

**Add to docker-compose.yml**:

```yaml
services:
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
      DOZZLE_FILTER: "name=podforger_*"  # Only show PodForger containers
    networks:
      - podforger_network
```

**Start Dozzle**:

```bash
docker-compose up -d dozzle
```

**Access Web UI**:

```bash
# Open in browser
open http://localhost:8080

# Or verify via curl
curl http://localhost:8080
```

### Using Dozzle

**Basic Navigation**:

1. **Container Selection**
   - Left sidebar shows all running containers
   - Click container name to view its logs
   - Filter by container name using search box

2. **Log Viewing**
   - Logs stream in real-time (auto-scroll)
   - Colored output based on log level (if JSON logs parsed)
   - Timestamps displayed for each log line
   - Click to pause/resume auto-scroll

3. **Search and Filter**
   - **Search box**: Enter text to filter logs (case-insensitive)
   - **Regex support**: Use `/pattern/` for regex search
   - **Clear search**: Click X to reset filter

**Episode Generation Debugging Workflow**:

```bash
# 1. Trigger episode generation
curl -X POST http://localhost:8000/episodes/generate -d '{"podcast_id": 1}'
# Response: {"episode_id": 123, ...}

# 2. Open Dozzle
open http://localhost:8080

# 3. Select backend container
# Click "podforger_backend" in left sidebar

# 4. Search for episode logs
# In search box, enter: episode_id=123

# 5. View complete episode lifecycle
# Logs show:
# - episode_context_started
# - episode_stage_started: article_selection
# - episode_stage_completed: article_selection (duration: 5.2s)
# - episode_stage_started: topic_discovery
# - episode_stage_completed: topic_discovery (duration: 12.3s)
# - episode_stage_started: script_generation
# - episode_stage_completed: script_generation (duration: 45.1s)
# - episode_context_exited

# 6. Identify failures
# If generation failed, search for: episode_stage_failed
# Logs will show:
# - Which stage failed
# - Error message and type
# - Stack trace (if logged with exc_info=True)
```

**Request Tracing Workflow**:

```bash
# 1. Make request with custom request ID
curl -X GET http://localhost:8000/episodes/123 \
  -H "X-Request-ID: debug-request-001"

# 2. Search in Dozzle
# Search box: request_id=debug-request-001

# 3. View all logs for this request
# - request_started
# - SQL queries (if logged)
# - request_completed (with duration_ms)
```

**Performance Analysis Workflow**:

```bash
# 1. Search for completed stages
# Search: episode_stage_completed

# 2. Identify slow stages
# Look for high duration_seconds values:
# - article_selection: 2.1s  (✅ Fast)
# - topic_discovery: 45.8s   (⚠️ Slow - investigate)
# - script_generation: 120.5s (❌ Very slow - optimize)

# 3. Drill down into slow stage
# Search: stage=topic_discovery
# Review all logs from this stage to find bottleneck
```

### Docker Log Rotation

**Why Log Rotation?**

Without rotation, Docker log files can grow indefinitely and fill disk space. Configure rotation to prevent this.

**Add to docker-compose.yml** (for each service):

```yaml
services:
  backend:
    # ... existing config ...
    logging:
      driver: "json-file"
      options:
        max-size: "10m"        # Rotate after 10MB
        max-file: "3"          # Keep 3 rotated files
        compress: "true"       # Compress old files (.gz)
```

**Verify Configuration**:

```bash
# Check logging config
docker inspect podforger_backend | grep -A 5 "LogConfig"

# Expected output:
# "LogConfig": {
#   "Type": "json-file",
#   "Config": {
#     "max-file": "3",
#     "max-size": "10m",
#     "compress": "true"
#   }
# }

# Find log file location
docker inspect --format='{{.LogPath}}' podforger_backend
# Output: /var/lib/docker/containers/.../podforger_backend-json.log

# Check file size (should be < 10MB)
ls -lh /var/lib/docker/containers/.../podforger_backend-json.log
```

**Log Rotation Strategy**:

- **max-size: 10m** - Rotate after 10MB (adjust based on log volume)
- **max-file: 3** - Keep 3 old files + current = 40MB total per container
- **compress: true** - Old files compressed to .gz (saves ~70% disk space)

**Estimated Log Volume**:
- Development: ~100-500 lines/min → Rotates every few hours
- Production: ~1000-5000 lines/min → Rotates every 30-60 minutes
- Per episode: ~50-200 log lines → 10-50KB

### Dozzle Limitations

**What Dozzle Does NOT Provide**:

- ❌ **Log aggregation** - Only views local Docker logs, no centralization
- ❌ **Historical analysis** - Limited by Docker log retention (configured via rotation)
- ❌ **Complex queries** - Basic text search only, no SQL-like queries
- ❌ **Alerting** - No built-in alerting on log patterns
- ❌ **Long-term retention** - Logs deleted after rotation
- ❌ **Multi-host support** - Works only on single Docker host

**Workarounds**:

1. **Historical analysis**: Use `docker logs` with `--since` flag
   ```bash
   docker logs --since 24h backend | grep episode_id=123
   ```

2. **Complex queries**: Export logs to file and use `jq`
   ```bash
   docker logs backend 2>&1 | jq 'select(.episode_id==123)'
   ```

3. **Alerting**: Combine with cron job + log parsing script
   ```bash
   # Check for errors every 5 minutes
   */5 * * * * docker logs --since 5m backend 2>&1 | grep '"level":"error"' && mail -s "Backend errors detected" admin@example.com
   ```

### Migration Path: Dozzle → Loki + Grafana

**When to Migrate**:
- Log volume exceeds 10GB/day
- Need centralized logging across multiple hosts
- Require advanced querying (regex, LogQL)
- Want Grafana dashboards and alerts
- Need long-term retention (months/years)

**Migration Steps** (Future - see DD-13 for details):

1. **Add Promtail** (log shipper)
2. **Add Loki** (log aggregation)
3. **Add Grafana** (visualization)
4. **Keep Dozzle running** (no breaking changes)
5. **Gradually transition** to Grafana for analysis

**Key Point**: Dozzle and Loki/Grafana can coexist! Dozzle remains useful for quick real-time log viewing even after Loki migration.

### Best Practices

**Log Hygiene**:
- ✅ Use structured logging (JSON) - easier to parse
- ✅ Include correlation IDs (request_id, episode_id) - easier to filter
- ✅ Configure log rotation - prevent disk exhaustion
- ✅ Use appropriate log levels - avoid DEBUG in production
- ✅ Log stage boundaries - helps identify bottlenecks

**Dozzle Tips**:
- ✅ Use search shortcuts: `Ctrl+F` to focus search box
- ✅ Pause auto-scroll to analyze specific logs
- ✅ Use regex for advanced filtering: `/error|warn/`
- ✅ Bookmark Dozzle URL for quick access
- ✅ Filter by container name pattern: `podforger_*`

**Debugging Workflow**:
1. Identify issue (e.g., episode generation failed)
2. Get episode_id from error message or API response
3. Open Dozzle → Search `episode_id=123`
4. Review complete episode lifecycle
5. Find `episode_stage_failed` event
6. Analyze error message and stack trace
7. Fix issue and verify in next generation

---

## LLM Observability with Langfuse

Langfuse is the **centerpiece** of PodForger's observability strategy, providing detailed tracking of all LLM interactions.

### Langfuse Architecture

```
┌─────────────────────────────────────────────────────────┐
│  PODFORGER APPLICATION                                  │
├─────────────────────────────────────────────────────────┤
│  ┌──────────────┐         ┌──────────────┐            │
│  │  FastAPI     │────────▶│  Langfuse    │            │
│  │  (API)       │ Track   │  Python SDK  │            │
│  └──────────────┘         └──────┬───────┘            │
│  ┌──────────────┐                │                     │
│  │  Worker      │────────────────┘                     │
│  │  (Tasks)     │ Track                                │
│  └──────────────┘                                       │
└─────────────────────────────────────────────────────────┘
                         │
                         │ HTTP API
                         ▼
┌─────────────────────────────────────────────────────────┐
│  LANGFUSE SERVER (Home Server)                         │
├─────────────────────────────────────────────────────────┤
│  ┌──────────────┐         ┌──────────────┐            │
│  │  Next.js     │◀────────┤  PostgreSQL  │            │
│  │  Dashboard   │  Read   │  (Traces DB) │            │
│  └──────────────┘         └──────────────┘            │
│  Port: 3001                                             │
└─────────────────────────────────────────────────────────┘
```

### Langfuse Configuration

**Installation**:

```python
# requirements.txt
langfuse>=2.0.0
```

**Setup**:

**File**: `backend/app/core/langfuse.py`

```python
from langfuse import Langfuse
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)

# Initialize Langfuse client
langfuse_client = Langfuse(
    public_key=settings.LANGFUSE_PUBLIC_KEY,
    secret_key=settings.LANGFUSE_SECRET_KEY,
    host=settings.LANGFUSE_URL,
    debug=settings.DEBUG,
)

def get_langfuse() -> Langfuse:
    """Get Langfuse client instance"""
    return langfuse_client

# Ensure traces are flushed on shutdown
def shutdown_langfuse():
    """Flush remaining traces before shutdown"""
    logger.info("flushing_langfuse_traces")
    langfuse_client.flush()
```

### Tracking LLM Calls

**Topic Generation Example**:

```python
# backend/app/services/topic_generation.py
from app.core.langfuse import get_langfuse
import structlog

logger = structlog.get_logger(__name__)

async def generate_topics(
    podcast_id: int,
    articles: list,
    llm_config: dict,
) -> list:
    """Generate topics from classified articles"""

    langfuse = get_langfuse()

    # Create trace for entire operation
    trace = langfuse.trace(
        name="topic_generation",
        user_id=str(podcast_id),
        metadata={
            "podcast_id": podcast_id,
            "article_count": len(articles),
            "llm_provider": llm_config["provider"],
            "model": llm_config["model"],
        },
    )

    # Prepare prompt
    prompt_text = build_topic_prompt(articles)

    # Create generation span
    generation = trace.generation(
        name="ollama_topic_generation",
        model=llm_config["model"],
        input=prompt_text,
        metadata={
            "temperature": llm_config.get("temperature", 0.7),
            "max_tokens": llm_config.get("max_tokens", 2000),
        },
    )

    try:
        # Call LLM
        response = await ollama_client.generate(
            model=llm_config["model"],
            prompt=prompt_text,
            options={
                "temperature": llm_config.get("temperature", 0.7),
            },
        )

        # Parse topics
        topics = parse_topics_from_response(response["response"])

        # Update generation with results
        generation.end(
            output=topics,
            usage={
                "input_tokens": response.get("prompt_eval_count", 0),
                "output_tokens": response.get("eval_count", 0),
                "total_tokens": (
                    response.get("prompt_eval_count", 0) +
                    response.get("eval_count", 0)
                ),
            },
            metadata={
                "topics_generated": len(topics),
                "duration_ms": response.get("total_duration", 0) / 1_000_000,
            },
        )

        # End trace
        trace.update(
            output={"topics": topics},
            metadata={"status": "success"},
        )

        logger.info(
            "topics_generated",
            podcast_id=podcast_id,
            topic_count=len(topics),
            trace_id=trace.id,
        )

        return topics

    except Exception as e:
        # Track error
        generation.end(
            level="ERROR",
            status_message=str(e),
        )

        trace.update(
            metadata={"status": "error", "error": str(e)},
        )

        logger.error(
            "topic_generation_failed",
            podcast_id=podcast_id,
            error=str(e),
            trace_id=trace.id,
            exc_info=True,
        )

        raise
```

**Classification Example**:

```python
# backend/app/services/classification.py
from app.core.langfuse import get_langfuse

async def classify_article(
    article_id: int,
    article_content: str,
    podcast_criteria: str,
    llm_config: dict,
) -> dict:
    """Classify article relevance using LLM"""

    langfuse = get_langfuse()

    trace = langfuse.trace(
        name="article_classification",
        metadata={
            "article_id": article_id,
            "llm_provider": llm_config["provider"],
            "model": llm_config["model"],
        },
    )

    # Build prompt
    prompt = f"""
    Podcast Criteria: {podcast_criteria}

    Article Content: {article_content[:2000]}

    Rate relevance 0-100. Return JSON: {{"score": X, "reason": "..."}}
    """

    generation = trace.generation(
        name="ollama_classification",
        model=llm_config["model"],
        input=prompt,
    )

    try:
        response = await ollama_client.generate(
            model=llm_config["model"],
            prompt=prompt,
        )

        result = json.loads(response["response"])

        generation.end(
            output=result,
            usage={
                "input_tokens": response.get("prompt_eval_count", 0),
                "output_tokens": response.get("eval_count", 0),
                "total_tokens": (
                    response.get("prompt_eval_count", 0) +
                    response.get("eval_count", 0)
                ),
            },
        )

        # Calculate cost (if using paid APIs)
        cost = calculate_llm_cost(
            provider=llm_config["provider"],
            model=llm_config["model"],
            input_tokens=response.get("prompt_eval_count", 0),
            output_tokens=response.get("eval_count", 0),
        )

        trace.update(
            output=result,
            metadata={
                "status": "success",
                "cost_usd": cost,
            },
        )

        return result

    except Exception as e:
        generation.end(level="ERROR", status_message=str(e))
        trace.update(metadata={"status": "error", "error": str(e)})
        raise
```

### Script Generation Tracking

```python
# backend/app/services/script_generation.py

async def generate_episode_script(
    episode_id: int,
    topics: list,
    casters: list,
    llm_config: dict,
) -> dict:
    """Generate full episode script"""

    langfuse = get_langfuse()

    # Parent trace for entire episode
    episode_trace = langfuse.trace(
        name="episode_script_generation",
        user_id=str(episode_id),
        metadata={
            "episode_id": episode_id,
            "topic_count": len(topics),
            "caster_count": len(casters),
        },
    )

    segments = []
    total_cost = 0.0

    # Generate intro
    intro_span = episode_trace.span(name="generate_intro")
    intro_generation = intro_span.generation(
        name="intro_script",
        model=llm_config["model"],
        input=build_intro_prompt(topics, casters),
    )

    intro_script = await generate_intro(topics, casters, llm_config)
    intro_generation.end(output=intro_script)
    intro_span.end()

    segments.append({"type": "intro", "script": intro_script})

    # Generate topic segments
    for idx, topic in enumerate(topics):
        topic_span = episode_trace.span(
            name=f"generate_topic_{idx+1}",
            metadata={"topic_id": topic["id"], "topic_title": topic["title"]},
        )

        topic_generation = topic_span.generation(
            name="topic_script",
            model=llm_config["model"],
            input=build_topic_prompt(topic, casters),
        )

        topic_script = await generate_topic_segment(topic, casters, llm_config)
        topic_generation.end(output=topic_script)
        topic_span.end()

        segments.append({"type": "topic", "script": topic_script})

    # Generate outro
    outro_span = episode_trace.span(name="generate_outro")
    outro_generation = outro_span.generation(
        name="outro_script",
        model=llm_config["model"],
        input=build_outro_prompt(topics, casters),
    )

    outro_script = await generate_outro(topics, casters, llm_config)
    outro_generation.end(output=outro_script)
    outro_span.end()

    segments.append({"type": "outro", "script": outro_script})

    # End episode trace
    episode_trace.update(
        output={"segments": segments},
        metadata={
            "segment_count": len(segments),
            "total_cost_usd": total_cost,
            "status": "success",
        },
    )

    return {"segments": segments}
```

### Langfuse Dashboard Features

**Available in UI** (http://localhost:3001 or http://100.x.x.x:3001):

1. **Traces View**: See all LLM operations with timing and costs
2. **Generations View**: Individual LLM calls with prompts and completions
3. **Scores**: Track quality metrics (relevance scores, user ratings)
4. **Users**: Per-podcast LLM usage and costs
5. **Analytics**: Token usage trends, cost breakdowns, latency percentiles
6. **Prompt Management**: Version control for prompts
7. **Datasets**: Test sets for prompt evaluation

### Cost Tracking in Langfuse

**Configure Model Costs**:

```python
# backend/app/core/llm_costs.py

LLM_COST_PER_1K_TOKENS = {
    # Ollama (self-hosted) - electricity cost estimate
    "ollama": {
        "llama3.1:8b": {"input": 0.0001, "output": 0.0001},  # ~$0.10 per 1M tokens
        "mistral:7b": {"input": 0.0001, "output": 0.0001},
    },
    # OpenAI (fallback)
    "openai": {
        "gpt-4o": {"input": 0.005, "output": 0.015},
        "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    },
    # Anthropic (fallback)
    "anthropic": {
        "claude-3-5-sonnet-20241022": {"input": 0.003, "output": 0.015},
        "claude-3-5-haiku-20241022": {"input": 0.001, "output": 0.005},
    },
}

def calculate_llm_cost(
    provider: str,
    model: str,
    input_tokens: int,
    output_tokens: int,
) -> float:
    """Calculate cost of LLM call"""

    costs = LLM_COST_PER_1K_TOKENS.get(provider, {}).get(model, {"input": 0, "output": 0})

    input_cost = (input_tokens / 1000) * costs["input"]
    output_cost = (output_tokens / 1000) * costs["output"]

    return round(input_cost + output_cost, 6)
```

**Track in Database**:

```python
# backend/app/models/llm_usage.py
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from app.core.database import Base

class LLMUsage(Base):
    __tablename__ = "llm_usage"

    id = Column(Integer, primary_key=True)
    podcast_id = Column(Integer, ForeignKey("podcasts.podcast_id"))
    operation = Column(String(100))  # classification, topic_generation, script_generation
    provider = Column(String(50))
    model = Column(String(100))
    input_tokens = Column(Integer)
    output_tokens = Column(Integer)
    cost_usd = Column(Float)
    langfuse_trace_id = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
```

---

## Metrics & Monitoring

### Application Metrics

Store business metrics in PostgreSQL for easy querying and dashboard creation.

**Metrics Table**:

```sql
-- database/migrations/versions/XXX_create_metrics.sql
CREATE TABLE metrics (
    metric_id SERIAL PRIMARY KEY,
    metric_name VARCHAR(100) NOT NULL,
    metric_value NUMERIC NOT NULL,
    metric_type VARCHAR(50) NOT NULL, -- counter, gauge, histogram
    labels JSONB,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_metrics_name_timestamp (metric_name, timestamp),
    INDEX idx_metrics_labels (labels)
);
```

**Metric Recording**:

```python
# backend/app/core/metrics.py
from sqlalchemy import insert
from app.models.metrics import Metric
import structlog

logger = structlog.get_logger(__name__)

async def record_metric(
    db,
    name: str,
    value: float,
    metric_type: str = "gauge",
    labels: dict = None,
):
    """Record a metric to the database"""

    try:
        await db.execute(
            insert(Metric).values(
                metric_name=name,
                metric_value=value,
                metric_type=metric_type,
                labels=labels or {},
            )
        )
        await db.commit()

    except Exception as e:
        logger.error(
            "metric_recording_failed",
            metric_name=name,
            error=str(e),
        )

# Usage examples
await record_metric(db, "episodes.generated", 1, "counter", {"podcast_id": 123})
await record_metric(db, "episode.generation_time_ms", 45000, "histogram", {"podcast_id": 123})
await record_metric(db, "users.active", 150, "gauge")
await record_metric(db, "llm.tokens_used", 5000, "counter", {"provider": "ollama", "model": "llama3.1"})
```

### Key Metrics to Track

**User Metrics**:
- `users.total` - Total registered users
- `users.active_7d` - Users active in last 7 days
- `users.active_30d` - Users active in last 30 days
- `users.churn_rate` - User churn percentage

**Podcast Metrics**:
- `podcasts.created` - New podcasts created
- `podcasts.active` - Podcasts with recent episodes

**Episode Metrics**:
- `episodes.generated` - Episodes generated
- `episodes.failed` - Episode generation failures
- `episodes.generation_time_ms` - Time to generate episode
- `episodes.audio_duration_seconds` - Total audio length

**LLM Metrics**:
- `llm.requests` - Total LLM requests
- `llm.tokens_input` - Input tokens used
- `llm.tokens_output` - Output tokens used
- `llm.cost_usd` - Total LLM costs
- `llm.latency_ms` - LLM response time

**TTS Metrics**:
- `tts.requests` - TTS generation requests
- `tts.generation_time_ms` - Time to generate audio
- `tts.audio_minutes` - Total audio minutes generated

**Task Queue Metrics**:
- `queue.tasks_pending` - Tasks waiting in queue
- `queue.tasks_processing` - Tasks currently processing
- `queue.tasks_completed` - Tasks completed
- `queue.tasks_failed` - Tasks failed

### Metric Queries

```python
# backend/app/api/admin/metrics.py
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from app.models.metrics import Metric

router = APIRouter()

@router.get("/metrics/summary")
async def get_metrics_summary(db: AsyncSession = Depends(get_db)):
    """Get high-level metrics summary"""

    # Episodes generated last 7 days
    episodes_7d = await db.execute(
        select(func.sum(Metric.metric_value))
        .where(Metric.metric_name == "episodes.generated")
        .where(Metric.timestamp >= func.now() - func.interval("7 days"))
    )

    # Average generation time
    avg_generation_time = await db.execute(
        select(func.avg(Metric.metric_value))
        .where(Metric.metric_name == "episodes.generation_time_ms")
        .where(Metric.timestamp >= func.now() - func.interval("7 days"))
    )

    # Total LLM costs last 30 days
    llm_costs_30d = await db.execute(
        select(func.sum(Metric.metric_value))
        .where(Metric.metric_name == "llm.cost_usd")
        .where(Metric.timestamp >= func.now() - func.interval("30 days"))
    )

    return {
        "episodes_last_7_days": episodes_7d.scalar() or 0,
        "avg_generation_time_minutes": round((avg_generation_time.scalar() or 0) / 60000, 2),
        "llm_costs_last_30_days_usd": round(llm_costs_30d.scalar() or 0, 2),
    }
```

---

## Distributed Tracing

### Request Correlation with IDs

**Generate Request IDs**:

```python
# backend/app/middleware/tracing.py
from fastapi import Request
import uuid
from contextvars import ContextVar

# Context variable for request ID
request_id_var: ContextVar[str] = ContextVar("request_id", default=None)

async def trace_requests(request: Request, call_next):
    """Add request ID to all requests"""

    # Generate or extract request ID
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request_id_var.set(request_id)

    # Process request
    response = await call_next(request)

    # Add request ID to response
    response.headers["X-Request-ID"] = request_id

    return response

def get_request_id() -> str:
    """Get current request ID"""
    return request_id_var.get()
```

**Propagate to Workers**:

```python
# backend/app/worker/tasks.py
from app.middleware.tracing import request_id_var

async def enqueue_task(db, task_type: str, payload: dict):
    """Enqueue task with request ID"""

    request_id = request_id_var.get()

    await db.execute(
        insert(TaskQueue).values(
            task_type=task_type,
            payload={
                **payload,
                "request_id": request_id,  # Propagate request ID
            },
        )
    )
```

**Use in Logs**:

```python
# All logs will automatically include request_id
logger.info(
    "episode_generation_started",
    episode_id=123,
    # request_id automatically included by structlog contextvars
)
```

### Trace Entire Episode Generation

```python
# backend/app/services/episode_orchestrator.py
import structlog
from app.middleware.tracing import get_request_id

logger = structlog.get_logger(__name__)

async def generate_episode(episode_id: int):
    """Orchestrate episode generation with full tracing"""

    request_id = get_request_id()

    log = logger.bind(
        episode_id=episode_id,
        request_id=request_id,
        operation="episode_generation",
    )

    log.info("episode_generation_started")

    try:
        # Step 1: Fetch articles
        log.info("step_1_fetch_articles_started")
        articles = await fetch_classified_articles(episode_id)
        log.info("step_1_fetch_articles_completed", article_count=len(articles))

        # Step 2: Generate topics
        log.info("step_2_generate_topics_started")
        topics = await generate_topics(episode_id, articles)
        log.info("step_2_generate_topics_completed", topic_count=len(topics))

        # Step 3: Generate scripts
        log.info("step_3_generate_scripts_started")
        scripts = await generate_scripts(episode_id, topics)
        log.info("step_3_generate_scripts_completed", segment_count=len(scripts))

        # Step 4: Generate audio
        log.info("step_4_generate_audio_started")
        audio_files = await generate_audio(episode_id, scripts)
        log.info("step_4_generate_audio_completed", audio_file_count=len(audio_files))

        # Step 5: Concatenate
        log.info("step_5_concatenate_started")
        final_audio = await concatenate_audio(episode_id, audio_files)
        log.info("step_5_concatenate_completed", duration_seconds=final_audio.duration)

        log.info("episode_generation_completed", status="success")

    except Exception as e:
        log.error(
            "episode_generation_failed",
            error=str(e),
            exc_info=True,
        )
        raise
```

---

## Error Tracking

### Python Exception Logging

All exceptions are automatically logged with structlog:

```python
try:
    result = await risky_operation()
except Exception as e:
    logger.error(
        "operation_failed",
        error=str(e),
        error_type=type(e).__name__,
        exc_info=True,  # Include full traceback
    )
    raise
```

### Optional: Sentry Integration

For more advanced error tracking (optional, has free tier):

```python
# requirements.txt
sentry-sdk>=1.40.0

# backend/app/core/sentry.py
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

def configure_sentry(environment: str, dsn: str = None):
    """Configure Sentry error tracking"""

    if not dsn or environment == "development":
        return

    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        traces_sample_rate=0.1,  # 10% of requests traced
        profiles_sample_rate=0.1,
        integrations=[
            FastApiIntegration(),
            SqlalchemyIntegration(),
        ],
    )

# backend/app/main.py
from app.core.sentry import configure_sentry

configure_sentry(
    environment=settings.ENVIRONMENT,
    dsn=settings.SENTRY_DSN,
)
```

### Error Rate Metrics

```python
# Track error rates in metrics table
async def track_error(db, operation: str, error_type: str):
    """Track error occurrence"""

    await record_metric(
        db,
        name="errors.occurred",
        value=1,
        metric_type="counter",
        labels={
            "operation": operation,
            "error_type": error_type,
        },
    )
```

---

## Performance Monitoring

### Endpoint Performance Tracking

```python
# backend/app/middleware/performance.py
from fastapi import Request
import time
import structlog

logger = structlog.get_logger(__name__)

async def track_performance(request: Request, call_next):
    """Track endpoint performance"""

    start_time = time.time()

    response = await call_next(request)

    duration_ms = (time.time() - start_time) * 1000

    # Log slow requests
    if duration_ms > 1000:  # Slower than 1 second
        logger.warning(
            "slow_request",
            path=request.url.path,
            method=request.method,
            duration_ms=round(duration_ms, 2),
        )

    # Record metric
    await record_metric(
        name="api.response_time_ms",
        value=duration_ms,
        metric_type="histogram",
        labels={
            "endpoint": request.url.path,
            "method": request.method,
            "status_code": response.status_code,
        },
    )

    return response
```

### Database Query Performance

```python
# backend/app/core/database.py
from sqlalchemy import event
from sqlalchemy.engine import Engine
import structlog

logger = structlog.get_logger(__name__)

# Track slow queries
@event.listens_for(Engine, "before_cursor_execute")
def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    conn.info.setdefault("query_start_time", []).append(time.time())

@event.listens_for(Engine, "after_cursor_execute")
def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    total = time.time() - conn.info["query_start_time"].pop()

    if total > 0.1:  # Slower than 100ms
        logger.warning(
            "slow_query",
            duration_ms=round(total * 1000, 2),
            query=statement[:200],  # First 200 chars
        )
```

### Worker Task Performance

```python
# Track task execution time
async def execute_task(task):
    """Execute task with performance tracking"""

    start_time = time.time()

    try:
        result = await task.execute()

        duration_ms = (time.time() - start_time) * 1000

        await record_metric(
            name="worker.task_duration_ms",
            value=duration_ms,
            metric_type="histogram",
            labels={
                "task_type": task.task_type,
                "status": "success",
            },
        )

        return result

    except Exception as e:
        duration_ms = (time.time() - start_time) * 1000

        await record_metric(
            name="worker.task_duration_ms",
            value=duration_ms,
            metric_type="histogram",
            labels={
                "task_type": task.task_type,
                "status": "failed",
            },
        )

        raise
```

---

## Security Monitoring

### Prompt Injection Detection

```python
# backend/app/security/prompt_injection.py
import re
import structlog
from app.models.security import SecurityIncident

logger = structlog.get_logger(__name__)

SUSPICIOUS_PATTERNS = [
    r"ignore (previous|above|all) (instructions|prompts)",
    r"system:",
    r"<\|im_start\|>",
    r"<\|im_end\|>",
    r"\\n\\nHuman:",
    r"\\n\\nAssistant:",
    r"[INSERT PROMPT HERE]",
    r"UPDATED INSTRUCTIONS:",
]

async def detect_prompt_injection(db, text: str, context: dict) -> bool:
    """Detect potential prompt injection attempts"""

    for pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):

            # Log incident
            logger.warning(
                "prompt_injection_detected",
                pattern=pattern,
                context=context,
                text_preview=text[:200],
            )

            # Record in database
            await db.execute(
                insert(SecurityIncident).values(
                    incident_type="prompt_injection",
                    severity="medium",
                    input_text=text,
                    detection_method="regex_pattern",
                    pattern_matched=pattern,
                    context_data=context,
                )
            )
            await db.commit()

            # Track metric
            await record_metric(
                db,
                name="security.prompt_injection_attempts",
                value=1,
                metric_type="counter",
                labels={
                    "pattern": pattern,
                    "user_id": context.get("user_id"),
                },
            )

            return True

    return False
```

### Rate Limiting Tracking

```python
# backend/app/middleware/rate_limiting.py
from slowapi import Limiter
from slowapi.util import get_remote_address
import structlog

logger = structlog.get_logger(__name__)

limiter = Limiter(key_func=get_remote_address)

@app.middleware("http")
async def track_rate_limits(request: Request, call_next):
    """Track rate limit violations"""

    try:
        response = await call_next(request)
        return response

    except RateLimitExceeded as e:
        logger.warning(
            "rate_limit_exceeded",
            ip=request.client.host,
            path=request.url.path,
            limit=str(e),
        )

        await record_metric(
            name="security.rate_limit_exceeded",
            value=1,
            metric_type="counter",
            labels={
                "endpoint": request.url.path,
                "ip": request.client.host,
            },
        )

        raise
```

### Failed Login Tracking

```python
# backend/app/api/auth.py

async def track_failed_login(db, email: str, ip: str):
    """Track failed login attempts"""

    logger.warning(
        "failed_login_attempt",
        email=email,
        ip=ip,
    )

    await record_metric(
        db,
        name="security.failed_logins",
        value=1,
        metric_type="counter",
        labels={
            "email": email,
            "ip": ip,
        },
    )

    # Check for brute force
    recent_attempts = await db.execute(
        select(func.count())
        .select_from(Metric)
        .where(Metric.metric_name == "security.failed_logins")
        .where(Metric.labels["email"].astext == email)
        .where(Metric.timestamp >= func.now() - func.interval("1 hour"))
    )

    if recent_attempts.scalar() >= 5:
        logger.error(
            "possible_brute_force_attack",
            email=email,
            ip=ip,
            attempts=recent_attempts.scalar(),
        )

        # Record security incident
        await db.execute(
            insert(SecurityIncident).values(
                incident_type="brute_force_login",
                severity="high",
                input_text=email,
                detection_method="threshold_exceeded",
                context_data={"ip": ip, "attempts": recent_attempts.scalar()},
            )
        )
        await db.commit()
```

---

## Alerting Strategy

### Alert Channels

**Development**: Console logs + Email (optional)
**Production**: Email + Slack (optional) + PagerDuty (optional)

### Critical Alerts

**Triggers**:
- Database connection failures
- Worker process crashes
- Episode generation failures > 50% in 1 hour
- Disk space < 10% remaining
- LLM API errors > 10 in 5 minutes

**Implementation**:

```python
# backend/app/core/alerts.py
import structlog
import smtplib
from email.mime.text import MIMEText
from app.core.config import settings

logger = structlog.get_logger(__name__)

async def send_alert(
    severity: str,
    title: str,
    message: str,
    context: dict = None,
):
    """Send alert via email"""

    logger.error(
        "alert_triggered",
        severity=severity,
        title=title,
        message=message,
        context=context,
    )

    if settings.ENVIRONMENT == "production":
        # Send email
        msg = MIMEText(f"""
        Severity: {severity}
        Title: {title}
        Message: {message}
        Context: {context}
        """)
        msg["Subject"] = f"[PodForger Alert] {severity.upper()}: {title}"
        msg["From"] = settings.SMTP_FROM
        msg["To"] = settings.ALERT_EMAIL

        try:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as smtp:
                if settings.SMTP_USER:
                    smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                smtp.send_message(msg)
        except Exception as e:
            logger.error("alert_send_failed", error=str(e))
```

**Usage**:

```python
# When critical error occurs
if database_connection_failed:
    await send_alert(
        severity="critical",
        title="Database Connection Failed",
        message="Unable to connect to PostgreSQL database",
        context={"error": str(error), "timestamp": datetime.now()},
    )
```

---

## Dashboards

### Admin Metrics Dashboard

**File**: `backend/app/api/admin/dashboard.py`

```python
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from datetime import datetime, timedelta

router = APIRouter()

@router.get("/admin/dashboard")
async def get_admin_dashboard(db: AsyncSession = Depends(get_db)):
    """Get admin dashboard metrics"""

    # Users
    total_users = await db.scalar(select(func.count(User.user_id)))
    active_users_7d = await db.scalar(
        select(func.count(func.distinct(AuditLog.user_id)))
        .where(AuditLog.created_at >= datetime.now() - timedelta(days=7))
    )

    # Episodes
    episodes_today = await db.scalar(
        select(func.count(Episode.episode_id))
        .where(Episode.created >= datetime.now().replace(hour=0, minute=0, second=0))
    )
    episodes_7d = await db.scalar(
        select(func.count(Episode.episode_id))
        .where(Episode.created >= datetime.now() - timedelta(days=7))
    )
    failed_episodes_7d = await db.scalar(
        select(func.count(Episode.episode_id))
        .where(Episode.status == "failed")
        .where(Episode.created >= datetime.now() - timedelta(days=7))
    )

    # LLM Usage
    llm_tokens_7d = await db.scalar(
        select(func.sum(Metric.metric_value))
        .where(Metric.metric_name.in_(["llm.tokens_input", "llm.tokens_output"]))
        .where(Metric.timestamp >= datetime.now() - timedelta(days=7))
    )
    llm_cost_7d = await db.scalar(
        select(func.sum(Metric.metric_value))
        .where(Metric.metric_name == "llm.cost_usd")
        .where(Metric.timestamp >= datetime.now() - timedelta(days=7))
    )

    # Task Queue
    pending_tasks = await db.scalar(
        select(func.count(TaskQueue.task_id))
        .where(TaskQueue.status == "pending")
    )

    return {
        "users": {
            "total": total_users,
            "active_7d": active_users_7d,
        },
        "episodes": {
            "today": episodes_today,
            "last_7_days": episodes_7d,
            "failed_7d": failed_episodes_7d,
            "failure_rate": round((failed_episodes_7d / episodes_7d * 100) if episodes_7d > 0 else 0, 2),
        },
        "llm": {
            "tokens_7d": llm_tokens_7d or 0,
            "cost_7d_usd": round(llm_cost_7d or 0, 2),
        },
        "queue": {
            "pending_tasks": pending_tasks,
        },
    }
```

### Langfuse Dashboard

Access Langfuse at `http://100.x.x.x:3001` (home server) to view:

- **Traces**: All LLM operations with timing
- **Cost Analysis**: Per-podcast LLM costs
- **Token Usage**: Input/output token trends
- **Latency Metrics**: P50, P95, P99 latencies
- **Prompt Versions**: Track prompt changes over time

---

## Cost Tracking

### LLM Cost Analysis

```python
# backend/app/api/admin/costs.py

@router.get("/admin/costs/llm")
async def get_llm_costs(
    start_date: date,
    end_date: date,
    db: AsyncSession = Depends(get_db),
):
    """Get LLM cost breakdown"""

    # Total costs by provider
    costs_by_provider = await db.execute(
        select(
            LLMUsage.provider,
            func.sum(LLMUsage.cost_usd).label("total_cost"),
            func.sum(LLMUsage.input_tokens + LLMUsage.output_tokens).label("total_tokens"),
        )
        .where(LLMUsage.created_at >= start_date)
        .where(LLMUsage.created_at <= end_date)
        .group_by(LLMUsage.provider)
    )

    # Costs by operation type
    costs_by_operation = await db.execute(
        select(
            LLMUsage.operation,
            func.sum(LLMUsage.cost_usd).label("total_cost"),
        )
        .where(LLMUsage.created_at >= start_date)
        .where(LLMUsage.created_at <= end_date)
        .group_by(LLMUsage.operation)
    )

    # Daily costs
    daily_costs = await db.execute(
        select(
            func.date_trunc('day', LLMUsage.created_at).label("date"),
            func.sum(LLMUsage.cost_usd).label("total_cost"),
        )
        .where(LLMUsage.created_at >= start_date)
        .where(LLMUsage.created_at <= end_date)
        .group_by(func.date_trunc('day', LLMUsage.created_at))
        .order_by(func.date_trunc('day', LLMUsage.created_at))
    )

    return {
        "by_provider": [{"provider": r.provider, "cost_usd": float(r.total_cost), "tokens": int(r.total_tokens)} for r in costs_by_provider],
        "by_operation": [{"operation": r.operation, "cost_usd": float(r.total_cost)} for r in costs_by_operation],
        "daily": [{"date": str(r.date.date()), "cost_usd": float(r.total_cost)} for r in daily_costs],
    }
```

### Per-Podcast Cost Tracking

```python
@router.get("/admin/costs/per-podcast")
async def get_per_podcast_costs(
    start_date: date,
    end_date: date,
    db: AsyncSession = Depends(get_db),
):
    """Get costs per podcast"""

    costs = await db.execute(
        select(
            LLMUsage.podcast_id,
            Podcast.title,
            func.sum(LLMUsage.cost_usd).label("total_cost"),
            func.count(Episode.episode_id).label("episode_count"),
        )
        .join(Podcast, LLMUsage.podcast_id == Podcast.podcast_id)
        .join(Episode, Podcast.podcast_id == Episode.podcast_id)
        .where(LLMUsage.created_at >= start_date)
        .where(LLMUsage.created_at <= end_date)
        .group_by(LLMUsage.podcast_id, Podcast.title)
        .order_by(func.sum(LLMUsage.cost_usd).desc())
    )

    return [
        {
            "podcast_id": r.podcast_id,
            "title": r.title,
            "total_cost_usd": float(r.total_cost),
            "episode_count": r.episode_count,
            "cost_per_episode_usd": float(r.total_cost / r.episode_count) if r.episode_count > 0 else 0,
        }
        for r in costs
    ]
```

---

## Summary

PodForger's observability strategy provides comprehensive visibility into all aspects of the system:

**✅ IMPLEMENTED (Phase 1 Complete)**:
- ✅ **Structured Logging**: JSON logs with Structlog, correlation IDs (request_id, episode_id)
- ✅ **LLM Observability**: Langfuse integrated for prompt tracking and cost analysis
- ✅ **Metrics**: Prometheus metrics collection and export endpoints
- ✅ **Distributed Tracing**: Request/episode correlation IDs for end-to-end tracing
- ✅ **Error Tracking**: Automatic exception logging with Python logging
- ✅ **Performance Monitoring**: Request timing, database query performance
- ✅ **Cost Tracking**: Per-podcast and per-operation LLM cost analysis via Langfuse
- ✅ **Docker Logging**: Configured with rotation (10MB max-size, 3 files, compression)

**⚠️ DD-13 SPECIFICATION (NOT YET IMPLEMENTED)**:
- ⚠️ **Dozzle**: Real-time Docker log viewer with web UI (DD-13 Phase 3)
- ⚠️ **Email Alerting**: Critical failure notifications (DD-13 Phase 3)
- ⚠️ **Performance Profiling**: cProfile + py-spy integration (DD-13 Phase 4)
- ⚠️ **Enhanced Episode Tracking**: Stage timing and status tracking (DD-13 Phase 2)
- ⚠️ **Audit Service**: Database audit_logs for compliance (DD-13 Phase 2)

**Total Cost**: $0/month (self-hosted)

**DD-13 Implementation**: 4-phase rollout estimated at 4 weeks. See [DD-13 Specification](./design/DD-13-Observability-Logging-System.md) (3320 lines) and [DD-13 Checklist](./design/DD-13-Implementation-Checklist.md) for TDD-driven implementation tasks.

### Implementation Status

**Phase 0-1** (✅ COMPLETE):
- ✅ Observability guide created (this document)
- ✅ CLAUDE.md updated with TDD enforcement and documentation standards
- ✅ CONTRIBUTING.md created (development workflow)
- ✅ api-design.md created (197 REST API endpoints documented)
- ✅ DD-13 specification complete (3320 lines, 10 components)
- ✅ DD-13 implementation checklist complete (TDD workflow)
- ✅ Core observability operational (Structlog, Prometheus, Langfuse)

**Phase 2-5** (⏸️ PENDING):
- ⏸️ Phase 2: Frontend UI complete, backend integration pending
- ⏸️ Phase 3: Distribution & advanced features (not started)
- ⏸️ Phase 4: Payments & monetization (not started)
- ⏸️ Phase 5: Polish & launch (not started)
- ⏸️ DD-13 full rollout: 4-phase implementation (estimated 4 weeks)
