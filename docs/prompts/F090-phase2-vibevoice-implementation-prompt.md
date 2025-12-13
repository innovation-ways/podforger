# F090 Phase 2: tts_vibevoice Standalone Service Implementation Prompt

**Feature**: F090 - TTS Architecture Refactoring
**Phase**: 2 - Create tts_vibevoice Standalone Service
**Design Document**: `docs/design/DD-F090-TTS-Architecture-Refactor.md`
**Depends On**: Phase 1 (tts_common package)

---

## Task Overview

Create the `tts_vibevoice/` standalone Docker service that mirrors the `tts_chatterbox/` architecture. This service polls the `tts_jobs` table directly and processes VibeVoice TTS jobs using the shared `tts_common/` package.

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
tts_vibevoice/
├── pyproject.toml
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── README.md
├── src/vibevoice_service/
│   ├── __init__.py
│   ├── main.py
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py
│   ├── core/
│   │   ├── __init__.py
│   │   └── vibevoice_client.py
│   ├── worker/
│   │   ├── __init__.py
│   │   ├── job_processor.py
│   │   └── job_worker.py
│   └── api/
│       ├── __init__.py
│       └── health.py
├── voices/
│   └── .gitkeep
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── unit/
    │   ├── __init__.py
    │   ├── test_settings.py
    │   ├── test_vibevoice_client.py
    │   ├── test_job_processor.py
    │   └── test_job_worker.py
    └── integration/
        ├── __init__.py
        └── test_job_processing.py
```

---

## Implementation Specifications

### 1. pyproject.toml

```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "vibevoice-service"
version = "1.0.0"
description = "VibeVoice TTS service for PodForger"
readme = "README.md"
requires-python = ">=3.10"
dependencies = [
    "tts-common",  # Local dependency from ../tts_common
    "fastapi>=0.109.0",
    "uvicorn>=0.27.0",
    "structlog>=24.1.0",
    "pydantic-settings>=2.0.0",
    "torch>=2.0.0",
    "numpy>=1.24.0",
    "soundfile>=0.12.0",
    "librosa>=0.10.0",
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

### 2. Settings Module (`src/vibevoice_service/config/settings.py`)

**Reference**: `tts_chatterbox/src/chatterbox_service/config/settings.py`

**Requirements**:
- Pydantic Settings with env file support
- VibeVoice-specific config: `MODELS_DIR`, `INFERENCE_STEPS`
- Shared config: `DATABASE_URL`, `VOICES_DIR`, `OUTPUT_DIR`, `GPU_DEVICE`
- Worker config: `POLL_INTERVAL_SECONDS`, `HEARTBEAT_INTERVAL_SECONDS`
- Audio config: `TARGET_LOUDNESS_LUFS`, `MP3_BITRATE`

**Tests to Write First** (`tests/unit/test_settings.py`):
```python
# Test settings loads from environment
def test_settings_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/test")
    monkeypatch.setenv("MODELS_DIR", "/models")
    monkeypatch.setenv("VOICES_DIR", "/voices")
    settings = Settings()
    assert settings.DATABASE_URL == "postgresql://localhost/test"

# Test default values
def test_settings_defaults():
    # Requires DATABASE_URL, MODELS_DIR, VOICES_DIR to be set
    settings = Settings(
        DATABASE_URL="postgresql://localhost/test",
        MODELS_DIR="/models",
        VOICES_DIR="/voices",
    )
    assert settings.POLL_INTERVAL_SECONDS == 5.0
    assert settings.GPU_DEVICE == "cuda"
    assert settings.INFERENCE_STEPS == 8

# Test inference steps validation
def test_inference_steps_range():
    settings = Settings(
        DATABASE_URL="postgresql://localhost/test",
        MODELS_DIR="/models",
        VOICES_DIR="/voices",
        INFERENCE_STEPS=50,  # Max allowed
    )
    assert settings.INFERENCE_STEPS == 50

# Test invalid inference steps
def test_inference_steps_invalid():
    with pytest.raises(ValidationError):
        Settings(
            DATABASE_URL="postgresql://localhost/test",
            MODELS_DIR="/models",
            VOICES_DIR="/voices",
            INFERENCE_STEPS=100,  # Exceeds max
        )
```

### 3. VibeVoice Client (`src/vibevoice_service/core/vibevoice_client.py`)

**Reference**: `tts_service/core/vibevoice_client.py`

**Requirements**:
- Model loading with GPU acceleration
- Multi-speaker audio generation
- Voice file management
- Flash Attention detection and fallback
- Async generate() method

**Simplified from original**: Remove progress callbacks, use simpler error handling (Chatterbox-style)

**Tests to Write First** (`tests/unit/test_vibevoice_client.py`):
```python
# Test client initialization
def test_client_init():
    client = VibeVoiceClient(
        models_dir="/models",
        voices_dir="/voices",
        inference_steps=8,
    )
    assert client.models_dir == Path("/models")
    assert client.is_initialized is False

# Test device detection
def test_device_detection(mock_torch_cuda):
    mock_torch_cuda.is_available.return_value = True
    client = VibeVoiceClient(...)
    assert client.device == "cuda"

# Test voice file validation
async def test_generate_missing_voice(initialized_client):
    with pytest.raises(ValueError, match="Voice file .* not found"):
        await initialized_client.generate(
            script="Speaker 0: Hello",
            voice_files=["nonexistent_voice"],
            num_speakers=1,
        )

# Test script validation
async def test_generate_empty_script(initialized_client):
    with pytest.raises(ValueError, match="Script cannot be empty"):
        await initialized_client.generate(
            script="",
            voice_files=["voice1"],
            num_speakers=1,
        )

# Test speaker count mismatch
async def test_generate_speaker_mismatch(initialized_client):
    with pytest.raises(ValueError, match="must match num_speakers"):
        await initialized_client.generate(
            script="Speaker 0: Hi\nSpeaker 1: Hello",
            voice_files=["voice1"],  # Only 1 voice for 2 speakers
            num_speakers=2,
        )
```

### 4. Job Processor (`src/vibevoice_service/worker/job_processor.py`)

**Reference**: `tts_chatterbox/src/chatterbox_service/worker/job_processor.py`

**Requirements**:
- Extend `BaseJobProcessor` from `tts_common`
- Set `PROVIDER_NAME = "vibevoice"`
- Implement `process_job()` using VibeVoiceClient
- Simple error handling (Chatterbox-style, no ProgressTracker)
- Use `FOR UPDATE SKIP LOCKED` pattern from base class

**Tests to Write First** (`tests/unit/test_job_processor.py`):
```python
# Test provider name
def test_provider_name():
    processor = VibeVoiceJobProcessor(mock_db, mock_client, Path("/output"))
    assert processor.PROVIDER_NAME == "vibevoice"

# Test poll uses correct provider filter
async def test_poll_filters_by_provider(mock_db):
    processor = VibeVoiceJobProcessor(mock_db, mock_client, Path("/output"))
    await processor.poll_for_job()

    # Verify SQL includes provider filter
    call_args = mock_db.fetchrow.call_args[0]
    assert "tts_provider = $1" in call_args[0]
    assert call_args[1] == "vibevoice"

# Test process_job calls client generate
async def test_process_job_calls_generate(mock_db, mock_client):
    processor = VibeVoiceJobProcessor(mock_db, mock_client, Path("/output"))

    job = TTSJob(
        job_id=1,
        segment_id=100,
        script_text="Speaker 0: Hello",
        voice_files=["voice1.wav"],
        num_speakers=1,
        language_code="en",
        retry_count=0,
        max_retries=3,
    )

    await processor.process_job(job)

    mock_client.generate.assert_called_once()

# Test process_job handles generation failure
async def test_process_job_handles_failure(mock_db, mock_client):
    mock_client.generate.side_effect = RuntimeError("GPU error")
    processor = VibeVoiceJobProcessor(mock_db, mock_client, Path("/output"))

    job = TTSJob(...)
    await processor.process_job(job)

    # Verify mark_failed was called
    mock_db.execute.assert_called()
    call_args = mock_db.execute.call_args[0]
    assert "failed" in call_args[0] or "pending" in call_args[0]  # Failed or retry
```

### 5. Job Worker (`src/vibevoice_service/worker/job_worker.py`)

**Reference**: `tts_chatterbox/src/chatterbox_service/worker/job_worker.py`

**Requirements**:
- Extend `BaseJobWorker` from `tts_common`
- Set `provider_name` property to return `"vibevoice"`
- Initialize VibeVoiceClient in `initialize()` method
- Override `_create_processor()` to return `VibeVoiceJobProcessor`

**Tests to Write First** (`tests/unit/test_job_worker.py`):
```python
# Test provider name property
def test_provider_name():
    worker = VibeVoiceJobWorker(
        database_url="postgresql://localhost/test",
        output_dir="/output",
        models_dir="/models",
        voices_dir="/voices",
    )
    assert worker.provider_name == "vibevoice"

# Test worker ID includes provider name
def test_worker_id_format():
    worker = VibeVoiceJobWorker(...)
    assert worker.worker_id.startswith("vibevoice-")

# Test initialize loads model
async def test_initialize_loads_model(mock_vibevoice_client):
    worker = VibeVoiceJobWorker(...)
    await worker.initialize()

    mock_vibevoice_client.initialize.assert_called_once()

# Test shutdown cleans up client
async def test_shutdown_cleanup(mock_vibevoice_client):
    worker = VibeVoiceJobWorker(...)
    await worker.initialize()
    await worker.shutdown()

    mock_vibevoice_client.cleanup.assert_called_once()
```

### 6. Main Entry Point (`src/vibevoice_service/main.py`)

**Reference**: `tts_chatterbox/src/chatterbox_service/main.py`

**Requirements**:
- FastAPI app with lifespan handler
- Worker lifecycle: initialize → start → shutdown
- Health endpoints from `tts_common`
- Uvicorn server configuration

**Code Structure**:
```python
"""
Main entry point for VibeVoice TTS service.

Combines FastAPI server with worker in a single process.
"""

import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from vibevoice_service.api.health import create_health_router
from vibevoice_service.config.settings import get_settings
from vibevoice_service.worker.job_worker import VibeVoiceJobWorker

logger = logging.getLogger(__name__)

worker: VibeVoiceJobWorker | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    global worker

    logger.info("Starting VibeVoice TTS service...")

    settings = get_settings()
    worker = VibeVoiceJobWorker(
        database_url=settings.DATABASE_URL,
        output_dir=str(settings.OUTPUT_DIR),
        models_dir=str(settings.MODELS_DIR),
        voices_dir=str(settings.VOICES_DIR),
        poll_interval=settings.POLL_INTERVAL_SECONDS,
        heartbeat_interval=settings.HEARTBEAT_INTERVAL_SECONDS,
    )

    await worker.initialize()

    # Start worker in background
    worker_task = asyncio.create_task(worker.start())

    logger.info("VibeVoice TTS service ready")

    yield

    # Shutdown
    logger.info("Shutting down VibeVoice TTS service...")
    worker.shutdown_event.set()
    await worker_task
    await worker.shutdown()
    logger.info("VibeVoice TTS service stopped")


def create_app() -> FastAPI:
    """Create FastAPI application."""
    app = FastAPI(
        title="VibeVoice TTS Service",
        description="TTS service for PodForger using VibeVoice model",
        version="1.0.0",
        lifespan=lifespan,
    )

    # Health endpoints
    health_router = create_health_router(
        service_name="vibevoice",
        check_ready=lambda: worker is not None and worker.is_ready,
        get_status=lambda: worker.get_status() if worker else {},
    )
    app.include_router(health_router)

    return app


app = create_app()
```

### 7. Dockerfile

**Reference**: `tts_chatterbox/Dockerfile`

**Requirements**:
- Python 3.11 base with CUDA support
- Install tts_common from local directory
- Install VibeVoice dependencies
- Flash Attention optional build
- Multi-stage build for smaller image

```dockerfile
FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04 AS base

# Install Python and dependencies
RUN apt-get update && apt-get install -y \
    python3.11 \
    python3.11-venv \
    python3-pip \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Set Python 3.11 as default
RUN update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1

WORKDIR /app

# Install tts_common
COPY tts_common /app/tts_common
RUN pip3 install /app/tts_common

# Install vibevoice service
COPY tts_vibevoice/pyproject.toml tts_vibevoice/README.md /app/
COPY tts_vibevoice/src /app/src
RUN pip3 install .

# Create directories
RUN mkdir -p /models /voices /output

# Environment
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

EXPOSE 8000

CMD ["python3", "-m", "vibevoice_service.main"]
```

### 8. docker-compose.yml

```yaml
version: "3.8"

services:
  vibevoice:
    build:
      context: ..
      dockerfile: tts_vibevoice/Dockerfile
    runtime: nvidia
    environment:
      DATABASE_URL: ${DATABASE_URL}
      MODELS_DIR: /models
      VOICES_DIR: /voices
      OUTPUT_DIR: /output
      GPU_DEVICE: cuda
      INFERENCE_STEPS: ${INFERENCE_STEPS:-8}
      POLL_INTERVAL_SECONDS: ${POLL_INTERVAL_SECONDS:-5}
    volumes:
      - ${HOST_MODELS_DIR:-./models}:/models:ro
      - ${HOST_VOICES_DIR:-./voices}:/voices:ro
      - ${HOST_OUTPUT_DIR:-./output}:/output
    ports:
      - "8001:8000"
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/ready"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 120s  # Model loading takes time
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

### 9. .env.example

```bash
# Database
DATABASE_URL=postgresql://tts_user:password@postgres:5432/podforger

# Model Configuration
MODELS_DIR=/models/vibevoice-7b
VOICES_DIR=/voices
OUTPUT_DIR=/output

# GPU
GPU_DEVICE=cuda
INFERENCE_STEPS=8

# Worker
POLL_INTERVAL_SECONDS=5
HEARTBEAT_INTERVAL_SECONDS=30

# Audio
TARGET_LOUDNESS_LUFS=-16.0
MP3_BITRATE=192k

# API
HOST=0.0.0.0
PORT=8000
LOG_LEVEL=INFO

# Host directories (for docker-compose volumes)
HOST_MODELS_DIR=./models
HOST_VOICES_DIR=./voices
HOST_OUTPUT_DIR=./output
```

---

## Reference Files

Read these files for implementation patterns:

1. `tts_chatterbox/src/chatterbox_service/main.py` - FastAPI + worker lifecycle
2. `tts_chatterbox/src/chatterbox_service/config/settings.py` - Pydantic settings
3. `tts_chatterbox/src/chatterbox_service/worker/job_processor.py` - Job processing pattern
4. `tts_chatterbox/src/chatterbox_service/worker/job_worker.py` - Worker entry point
5. `tts_service/core/vibevoice_client.py` - VibeVoice model loading (extract and simplify)
6. `tts_service/worker/tts_job_worker.py` - Current VibeVoice worker (reference only)

---

## Key Differences from tts_chatterbox

| Aspect | tts_chatterbox | tts_vibevoice |
|--------|----------------|---------------|
| Model | Chatterbox TTS | VibeVoice (1.5B/7B) |
| Model Loading | `ChatterboxClient` | `VibeVoiceClient` |
| Additional Config | - | `MODELS_DIR`, `INFERENCE_STEPS` |
| Flash Attention | Not applicable | Optional (3-4x speedup) |
| GPU Memory | ~4GB | ~7-15GB |
| Provider Name | `"chatterbox"` | `"vibevoice"` |

---

## Quality Checklist

Before completing, verify:

- [ ] All tests written BEFORE implementation (TDD)
- [ ] Test coverage ≥85%
- [ ] No linting errors (`ruff check tts_vibevoice/`)
- [ ] No type errors (`mypy tts_vibevoice/`)
- [ ] All public functions have docstrings
- [ ] README.md explains service usage
- [ ] Package installs correctly with tts_common dependency
- [ ] Dockerfile builds successfully
- [ ] Health endpoints respond correctly
- [ ] Worker registers in tts_workers table
- [ ] Jobs poll correctly with `tts_provider = 'vibevoice'` filter

---

## Integration Tests (`tests/integration/test_job_processing.py`)

**Requires**: Running PostgreSQL with tts_jobs table

```python
# Test full job processing cycle
async def test_job_processing_cycle(db_session, vibevoice_worker):
    """Test job submission → processing → completion."""
    # Insert test job
    job_id = await db_session.execute("""
        INSERT INTO tts_jobs (segment_id, script_text, voice_files,
                              num_speakers, tts_provider, status)
        VALUES (1, 'Speaker 0: Test', '["test_voice.wav"]', 1, 'vibevoice', 'pending')
        RETURNING job_id
    """)

    # Process job
    await vibevoice_worker.process_one_job()

    # Verify completion
    result = await db_session.fetchrow(
        "SELECT status FROM tts_jobs WHERE job_id = $1", job_id
    )
    assert result["status"] == "completed"

# Test worker ignores non-vibevoice jobs
async def test_ignores_other_providers(db_session, vibevoice_worker):
    """Verify worker only picks up vibevoice jobs."""
    # Insert chatterbox job
    await db_session.execute("""
        INSERT INTO tts_jobs (segment_id, script_text, voice_files,
                              num_speakers, tts_provider, status)
        VALUES (1, 'Test', '["voice.wav"]', 1, 'chatterbox', 'pending')
    """)

    # Try to poll
    job = await vibevoice_worker.processor.poll_for_job()
    assert job is None  # Should not pick up chatterbox job
```

---

## Implementation Report

When complete, create report at: `docs/reports/F090-phase2-vibevoice-implementation-report.md`

Include:
- Files created
- Test coverage percentage
- Model loading verification
- Any deviations from design
- GPU memory usage observed
- Blockers encountered

---

**Document End**
