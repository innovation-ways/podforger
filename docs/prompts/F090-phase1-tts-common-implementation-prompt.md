# F090 Phase 1: tts_common Package Implementation Prompt

**Feature**: F090 - TTS Architecture Refactoring
**Phase**: 1 - Create tts_common Shared Package
**Design Document**: `docs/design/DD-F090-TTS-Architecture-Refactor.md`

---

## Task Overview

Create the `tts_common/` shared package containing common TTS infrastructure code that will be used by both `tts_vibevoice` and `tts_chatterbox` services.

---

## TDD Requirements

**MANDATORY**: Follow RED-GREEN-REFACTOR cycle:

1. **RED**: Write failing test first
2. **GREEN**: Write minimal code to pass
3. **REFACTOR**: Clean up while keeping tests green

**Test Coverage**: ≥85% required

---

## Files to Create

### Package Structure

```
tts_common/
├── pyproject.toml
├── README.md
├── src/tts_common/
│   ├── __init__.py
│   ├── db/
│   │   ├── __init__.py
│   │   └── database.py
│   ├── worker/
│   │   ├── __init__.py
│   │   ├── base_processor.py
│   │   └── base_worker.py
│   ├── api/
│   │   ├── __init__.py
│   │   └── health.py
│   └── models/
│       ├── __init__.py
│       └── job.py
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── unit/
    │   ├── __init__.py
    │   ├── test_database.py
    │   ├── test_base_processor.py
    │   ├── test_base_worker.py
    │   ├── test_health.py
    │   └── test_job.py
    └── integration/
        ├── __init__.py
        └── test_database_integration.py
```

---

## Implementation Specifications

### 1. pyproject.toml

```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "tts-common"
version = "1.0.0"
description = "Common TTS infrastructure for PodForger TTS services"
readme = "README.md"
requires-python = ">=3.10"
dependencies = [
    "asyncpg>=0.29.0",
    "fastapi>=0.109.0",
    "structlog>=24.1.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=4.1.0",
]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

### 2. Database Module (`src/tts_common/db/database.py`)

**Reference**: `tts_chatterbox/src/chatterbox_service/db/database.py`

**Requirements**:
- asyncpg connection pooling
- Methods: `connect()`, `close()`, `execute()`, `fetchrow()`, `fetch()`, `fetchval()`
- Transaction context manager
- Connection health check
- Sanitized URL logging (hide passwords)

**Tests to Write First** (`tests/unit/test_database.py`):
```python
# Test database initialization
async def test_database_init():
    db = Database("postgresql://user:pass@localhost/test")
    assert db.pool is None
    assert db.database_url == "postgresql://user:pass@localhost/test"

# Test URL sanitization
def test_sanitize_url_hides_password():
    db = Database("postgresql://user:secret@localhost/test")
    sanitized = db._sanitize_url(db.database_url)
    assert "secret" not in sanitized
    assert "***" in sanitized

# Test not connected raises error
async def test_execute_not_connected_raises():
    db = Database("postgresql://localhost/test")
    with pytest.raises(RuntimeError, match="not connected"):
        await db.execute("SELECT 1")

# Test connection check when not connected
async def test_check_connection_not_connected():
    db = Database("postgresql://localhost/test")
    result = await db.check_connection()
    assert result is False
```

### 3. Base Job Processor (`src/tts_common/worker/base_processor.py`)

**Reference**: `tts_chatterbox/src/chatterbox_service/worker/job_processor.py`

**Requirements**:
- Abstract base class with `PROVIDER_NAME` attribute
- `poll_for_job()`: Uses `FOR UPDATE SKIP LOCKED`
- `process_job()`: Abstract method for subclasses
- `mark_completed()`: Update job status to completed
- `mark_failed()`: Update job status to failed with optional retry

**Tests to Write First** (`tests/unit/test_base_processor.py`):
```python
# Test PROVIDER_NAME must be set
def test_provider_name_required():
    class BadProcessor(BaseJobProcessor):
        pass
    # Should raise or have empty PROVIDER_NAME

# Test TTSJob dataclass
def test_tts_job_dataclass():
    job = TTSJob(
        job_id=1,
        segment_id=100,
        script_text="Hello world",
        voice_files=["voice1.wav"],
        num_speakers=1,
        language_code="en",
        retry_count=0,
        max_retries=3,
    )
    assert job.job_id == 1
    assert job.script_text == "Hello world"

# Test mark_completed builds correct SQL
async def test_mark_completed(mock_db):
    processor = ConcreteProcessor(mock_db, Path("/output"))
    await processor.mark_completed(
        job_id=1,
        audio_file_path="/output/job_1.wav",
        audio_duration_seconds=10.5,
        audio_file_size_bytes=1024,
        processing_time_seconds=5.2,
    )
    mock_db.execute.assert_called_once()
    call_args = mock_db.execute.call_args[0]
    assert "UPDATE tts_jobs" in call_args[0]
    assert "completed" in call_args[0]

# Test mark_failed with retry
async def test_mark_failed_with_retry(mock_db):
    processor = ConcreteProcessor(mock_db, Path("/output"))
    await processor.mark_failed(
        job_id=1,
        error_message="Test error",
        error_details={"type": "TestError"},
        retry=True,
    )
    call_args = mock_db.execute.call_args[0]
    assert "pending" in call_args[0]  # Reset to pending for retry

# Test mark_failed without retry
async def test_mark_failed_permanent(mock_db):
    processor = ConcreteProcessor(mock_db, Path("/output"))
    await processor.mark_failed(
        job_id=1,
        error_message="Test error",
        error_details={"type": "TestError"},
        retry=False,
    )
    call_args = mock_db.execute.call_args[0]
    assert "failed" in call_args[0]  # Permanent failure
```

### 4. Base Job Worker (`src/tts_common/worker/base_worker.py`)

**Reference**: `tts_chatterbox/src/chatterbox_service/worker/job_worker.py`

**Requirements**:
- Abstract base class with `provider_name` property
- Worker ID generation: `{provider}-{hostname}-{uuid}`
- `start()`: Main entry point
- `_register_worker()`: Insert into tts_workers table
- `_heartbeat_loop()`: Periodic heartbeat updates
- `_processing_loop()`: Main job processing loop
- `_cleanup()`: Graceful shutdown

**Tests to Write First** (`tests/unit/test_base_worker.py`):
```python
# Test worker ID generation
def test_worker_id_generation():
    worker = ConcreteWorker(
        database_url="postgresql://localhost/test",
        output_dir="/output",
    )
    assert worker.worker_id.startswith("vibevoice-")
    assert len(worker.worker_id.split("-")) >= 3

# Test shutdown event initialization
def test_shutdown_event_initialized():
    worker = ConcreteWorker(
        database_url="postgresql://localhost/test",
        output_dir="/output",
    )
    assert not worker.shutdown_event.is_set()

# Test register_worker SQL
async def test_register_worker(mock_db):
    worker = ConcreteWorker(...)
    worker.db = mock_db
    await worker._register_worker()
    mock_db.execute.assert_called_once()
    call_args = mock_db.execute.call_args[0]
    assert "INSERT INTO tts_workers" in call_args[0]
    assert "ON CONFLICT" in call_args[0]
```

### 5. Health Endpoints (`src/tts_common/api/health.py`)

**Reference**: `tts_chatterbox/src/chatterbox_service/api/health.py`

**Requirements**:
- Factory function: `create_health_router(service_name, check_ready, get_status)`
- GET `/api/health`: Full status
- GET `/api/ready`: Readiness check (returns 503 if not ready)

**Tests to Write First** (`tests/unit/test_health.py`):
```python
# Test health router creation
def test_create_health_router():
    router = create_health_router(
        service_name="test-service",
        check_ready=lambda: True,
        get_status=lambda: {"model_loaded": True},
    )
    assert router is not None
    routes = [r.path for r in router.routes]
    assert "/api/health" in routes or "/health" in routes

# Test health endpoint returns status
async def test_health_endpoint(test_client):
    response = await test_client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert "service" in data

# Test ready endpoint when ready
async def test_ready_when_ready(test_client_ready):
    response = await test_client_ready.get("/api/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"

# Test ready endpoint when not ready
async def test_ready_when_not_ready(test_client_not_ready):
    response = await test_client_not_ready.get("/api/ready")
    assert response.status_code == 503
```

### 6. Job Model (`src/tts_common/models/job.py`)

**Requirements**:
- `TTSJob` dataclass with all job fields
- Type hints for all fields
- JSON parsing helper for voice_files

**Tests to Write First** (`tests/unit/test_job.py`):
```python
# Test TTSJob creation
def test_tts_job_creation():
    job = TTSJob(
        job_id=1,
        segment_id=100,
        script_text="Hello world",
        voice_files=["voice1.wav", "voice2.wav"],
        num_speakers=2,
        language_code="en",
        retry_count=0,
        max_retries=3,
    )
    assert job.job_id == 1
    assert len(job.voice_files) == 2

# Test TTSJob equality
def test_tts_job_equality():
    job1 = TTSJob(job_id=1, ...)
    job2 = TTSJob(job_id=1, ...)
    assert job1 == job2

# Test from_row factory
def test_from_row():
    row = {
        "job_id": 1,
        "segment_id": 100,
        "script_text": "Hello",
        "voice_files": '["voice1.wav"]',  # JSON string
        ...
    }
    job = TTSJob.from_row(row)
    assert job.voice_files == ["voice1.wav"]  # Parsed from JSON
```

---

## Reference Files

Read these files for implementation patterns:

1. `tts_chatterbox/src/chatterbox_service/db/database.py` - Database class reference
2. `tts_chatterbox/src/chatterbox_service/worker/job_processor.py` - Processor reference
3. `tts_chatterbox/src/chatterbox_service/worker/job_worker.py` - Worker reference
4. `tts_chatterbox/src/chatterbox_service/api/health.py` - Health endpoints reference

---

## Quality Checklist

Before completing, verify:

- [ ] All tests written BEFORE implementation (TDD)
- [ ] Test coverage ≥85%
- [ ] No linting errors (`ruff check tts_common/`)
- [ ] No type errors (`mypy tts_common/`)
- [ ] All public functions have docstrings
- [ ] README.md explains package usage
- [ ] Package installs correctly (`pip install -e tts_common/`)

---

## Implementation Report

When complete, create report at: `docs/reports/F090-phase1-tts-common-implementation-report.md`

Include:
- Files created
- Test coverage percentage
- Any deviations from design
- Blockers encountered

---

**Document End**
