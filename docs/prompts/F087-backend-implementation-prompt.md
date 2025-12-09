# F087 Chatterbox TTS - Implementation Prompt

**Feature ID**: F087
**Type**: Standalone TTS Service + Backend Integration
**Design Document**: `docs/design/DD-F087-Chatterbox-TTS.md`

---

## Mission

You are an AI Developer Agent implementing the Chatterbox TTS service for PodForger. This is a standalone Docker service that processes TTS jobs from the database queue, plus a backend provider stub for the TTSProviderFactory.

## Prerequisites

Before starting:
1. Read the design document: `docs/design/DD-F087-Chatterbox-TTS.md`
2. Read the Chatterbox POC: `chatterbox-poc/` directory (reference implementation)
3. Understand existing TTS infrastructure: `backend/app/services/tts_providers/`
4. Verify F085 is complete: `tts_jobs.tts_provider` column exists

## Development Workflow

**MANDATORY: Follow TDD (Test-Driven Development)**

```
For each component:
1. RED: Write failing tests first
2. GREEN: Implement minimal code to pass
3. REFACTOR: Clean up while tests pass
4. REPEAT
```

## Implementation Order

### Phase 1: Project Structure (tts_chatterbox/)

Create the directory structure:

```
tts_chatterbox/
├── Dockerfile                    # Adapt from chatterbox-poc/Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pyproject.toml
├── .env.example
├── README.md
│
├── src/
│   └── chatterbox_service/
│       ├── __init__.py
│       ├── main.py
│       ├── config/
│       │   ├── __init__.py
│       │   └── settings.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── chatterbox_client.py
│       │   ├── script_parser.py
│       │   └── audio_processor.py
│       ├── db/
│       │   ├── __init__.py
│       │   └── database.py
│       ├── worker/
│       │   ├── __init__.py
│       │   ├── job_worker.py
│       │   └── job_processor.py
│       └── api/
│           ├── __init__.py
│           └── health.py
│
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── unit/
    │   ├── __init__.py
    │   ├── test_chatterbox_client.py
    │   ├── test_script_parser.py
    │   └── test_audio_processor.py
    └── integration/
        ├── __init__.py
        └── test_job_processing.py
```

### Phase 2: Core Services (TDD)

Implement in this order:

#### 2.1 ScriptParser (`core/script_parser.py`)

```python
# Tests first: test_script_parser.py
- test_parse_two_speakers
- test_parse_single_speaker
- test_parse_empty_script_raises
- test_parse_missing_speaker_raises
- test_parse_normalizes_whitespace
- test_validate_script_returns_warnings
```

#### 2.2 AudioProcessor (`core/audio_processor.py`)

```python
# Tests first: test_audio_processor.py
- test_concatenate_single_segment
- test_concatenate_multiple_segments
- test_concatenate_empty_raises
- test_normalize_two_pass (requires FFmpeg mock)
- test_convert_to_mp3 (requires FFmpeg mock)
```

#### 2.3 ChatterboxClient (`core/chatterbox_client.py`)

```python
# Tests first: test_chatterbox_client.py (mock model)
- test_initialize_loads_model
- test_preload_voices_caches_conditionals
- test_generate_with_cached_voice
- test_generate_uncached_voice_raises
- test_cached_voices_property
- test_is_ready_property
```

### Phase 3: Database Layer

#### 3.1 Database (`db/database.py`)

```python
# Simple asyncpg wrapper with connection pooling
class Database:
    async def connect()
    async def close()
    async def execute(query, *args)
    async def fetchrow(query, *args)
    async def fetchval(query, *args)
    @asynccontextmanager
    async def transaction()
```

### Phase 4: Worker Implementation (TDD)

#### 4.1 JobProcessor (`worker/job_processor.py`)

```python
# Tests first: test_job_processor.py
- test_poll_for_job_returns_pending_job
- test_poll_for_job_filters_by_provider
- test_poll_for_job_returns_none_when_empty
- test_process_job_generates_audio
- test_process_job_marks_completed
- test_process_job_handles_parse_error
- test_process_job_retries_on_transient_error
```

#### 4.2 JobWorker (`worker/job_worker.py`)

```python
# Tests: test_job_worker.py
- test_initialize_registers_worker
- test_heartbeat_updates_timestamp
- test_shutdown_updates_status
```

### Phase 5: Configuration & API

#### 5.1 Settings (`config/settings.py`)

```python
class Settings(BaseSettings):
    DATABASE_URL: str
    VOICES_DIR: Path
    OUTPUT_DIR: Path
    GPU_DEVICE: str = "cuda"
    POLL_INTERVAL_SECONDS: float = 5.0
    TARGET_LOUDNESS_LUFS: float = -16.0
```

#### 5.2 Health Endpoints (`api/health.py`)

```python
@router.get("/health")
@router.get("/ready")
@router.get("/voices")
```

### Phase 6: Docker Configuration

#### 6.1 Dockerfile

**CRITICAL**: Adapt from `chatterbox-poc/Dockerfile` with minimal changes.

Key requirements:
- Base: `nvidia/cuda:12.8.0-devel-ubuntu22.04`
- FFmpeg 7.x static build (for loudnorm filter)
- PyTorch with CUDA 12.8
- Chatterbox TTS package
- Health check with 120s start period

#### 6.2 docker-compose.yml

```yaml
services:
  tts_chatterbox:
    build: .
    runtime: nvidia
    environment:
      - DATABASE_URL
      - VOICES_DIR=/voices
      - OUTPUT_DIR=/output
      - GPU_DEVICE=cuda
    volumes:
      - ${VOICES_PATH}:/voices:ro
      - ${OUTPUT_PATH}:/output
    deploy:
      resources:
        reservations:
          devices:
            - capabilities: [gpu]
```

### Phase 7: Backend Integration

#### 7.1 ChatterboxProvider

Create: `backend/app/services/tts_providers/chatterbox_provider.py`

```python
class ChatterboxProvider(TTSProvider):
    @property
    def provider_name(self) -> str:
        return "chatterbox"

    async def generate_audio(...):
        raise TTSProviderError("Use job queue instead")

    async def get_provider_info(self):
        return {"name": "chatterbox", "features": [...]}
```

#### 7.2 Factory Registration

Modify: `backend/app/services/tts_providers/factory.py`

```python
from app.services.tts_providers.chatterbox_provider import ChatterboxProvider

_PROVIDERS = {
    "vibevoice": VibeVoiceProvider,
    "chatterbox": ChatterboxProvider,  # ADD
}
```

#### 7.3 Export

Modify: `backend/app/services/tts_providers/__init__.py`

```python
from app.services.tts_providers.chatterbox_provider import ChatterboxProvider
__all__ = [..., "ChatterboxProvider"]
```

### Phase 8: Testing

#### 8.1 Unit Tests (tts_chatterbox/tests/unit/)

Coverage target: >80%

```bash
cd tts_chatterbox
pytest tests/unit/ -v --cov=src --cov-report=term-missing
```

#### 8.2 Integration Tests (tts_chatterbox/tests/integration/)

Use mock Chatterbox client for CI.

#### 8.3 Backend Tests

Add tests for ChatterboxProvider:
- `backend/tests/unit/services/tts_providers/test_chatterbox_provider.py`

## Reference Files

### POC Files to Adapt

| POC File | Target File | Adaptation Notes |
|----------|-------------|------------------|
| `chatterbox-poc/Dockerfile` | `tts_chatterbox/Dockerfile` | Minimal changes, keep CUDA/FFmpeg setup |
| `chatterbox-poc/src/chatterbox/*.py` | Reference for model usage | Copy patterns, not code |
| `chatterbox-poc/podforger_tts_service/core/audio_processor.py` | `core/audio_processor.py` | Adapt normalization logic |
| `chatterbox-poc/api/routes/tts.py` | Reference for generation flow | Use for process_job logic |

### Existing Backend Files

| File | Purpose |
|------|---------|
| `backend/app/services/tts_providers/base.py` | TTSProvider interface to implement |
| `backend/app/services/tts_providers/vibevoice_provider.py` | Reference provider implementation |
| `backend/app/services/tts_providers/factory.py` | Add chatterbox to _PROVIDERS |
| `backend/app/models/tts_job.py` | TTSJob model (no changes needed) |

## Critical Requirements

### MUST DO

- [ ] Follow TDD - write tests BEFORE implementation
- [ ] Adapt Dockerfile from POC with minimal changes
- [ ] Implement two-pass loudnorm normalization at -16 LUFS
- [ ] Preload all voices at startup for performance
- [ ] Filter jobs by `tts_provider='chatterbox'`
- [ ] Update `tts_workers` table with heartbeat
- [ ] Handle graceful shutdown
- [ ] Unit test coverage >80%

### MUST NOT DO

- [ ] NO hardcoded paths - use environment variables
- [ ] NO blocking TTS calls - use asyncio.to_thread()
- [ ] NO TODO comments - complete implementations
- [ ] NO skipping tests - all tests must pass
- [ ] NO database schema changes - F085 already set up

## Environment Variables

```bash
# Required
DATABASE_URL=postgresql://tts_user:password@localhost:5432/podforger
VOICES_DIR=/path/to/voices
OUTPUT_DIR=/path/to/output

# Optional (with defaults)
GPU_DEVICE=cuda
POLL_INTERVAL_SECONDS=5
TARGET_LOUDNESS_LUFS=-16.0
HEARTBEAT_INTERVAL_SECONDS=30
```

## Success Criteria

Before marking complete:

1. **All tests pass**: `pytest -v` in both tts_chatterbox and backend
2. **Coverage >80%**: Check with `--cov`
3. **Docker builds**: `docker compose build` succeeds
4. **Health check works**: `/api/health` returns 200
5. **Provider registered**: ChatterboxProvider in factory
6. **No lint errors**: `ruff check` passes

## Deliverables

1. `tts_chatterbox/` - Complete standalone service
2. `backend/app/services/tts_providers/chatterbox_provider.py` - Provider stub
3. `backend/tests/unit/services/tts_providers/test_chatterbox_provider.py` - Provider tests
4. Implementation report: `docs/reports/F087-backend-implementation-report.md`

## Implementation Report Template

Create `docs/reports/F087-backend-implementation-report.md`:

```markdown
# F087 Chatterbox TTS - Implementation Report

**Feature ID**: F087
**Implemented By**: [Agent Name]
**Date**: YYYY-MM-DD

## Summary

[Brief summary of implementation]

## Files Created

| File | Purpose | Lines |
|------|---------|-------|
| ... | ... | ... |

## Files Modified

| File | Changes |
|------|---------|
| ... | ... |

## Test Coverage

| Module | Coverage |
|--------|----------|
| ... | ... |

## TDD Evidence

[Description of TDD process followed]

## Blockers Encountered

[Any issues and how they were resolved]

## Verification

- [ ] All tests pass
- [ ] Coverage >80%
- [ ] Docker builds
- [ ] Lint passes
```

---

**End of Implementation Prompt**
