# F090 Phase 5: Chatterbox Update to Use tts_common Implementation Prompt

**Feature**: F090 - TTS Architecture Refactoring
**Phase**: 5 - Update Chatterbox to Use Shared Package
**Design Document**: `docs/design/DD-F090-TTS-Architecture-Refactor.md`
**Depends On**: Phase 1 (tts_common package)

---

## Task Overview

Refactor `tts_chatterbox/` to import common infrastructure from `tts_common/` instead of maintaining local copies. This creates a symmetric architecture where both VibeVoice and Chatterbox use the same base classes.

---

## TDD Requirements

**MANDATORY**: Follow RED-GREEN-REFACTOR cycle:

1. **RED**: Write failing test first
2. **GREEN**: Write minimal code to pass
3. **REFACTOR**: Clean up while keeping tests green

**Test Coverage**: ≥85% required

---

## Files to Modify

| File | Changes |
|------|---------|
| `tts_chatterbox/pyproject.toml` | Add `tts_common` dependency |
| `tts_chatterbox/Dockerfile` | Install `tts_common` package |
| `tts_chatterbox/src/chatterbox_service/db/database.py` | **REMOVE** - use `tts_common.db.database` |
| `tts_chatterbox/src/chatterbox_service/worker/job_processor.py` | Extend `BaseJobProcessor` |
| `tts_chatterbox/src/chatterbox_service/worker/job_worker.py` | Extend `BaseJobWorker` |
| `tts_chatterbox/src/chatterbox_service/api/health.py` | Use `tts_common.api.health` |

---

## Implementation Specifications

### 1. pyproject.toml Update

Add tts_common as dependency:

```toml
[project]
name = "chatterbox-service"
version = "1.0.0"
description = "Chatterbox TTS service for PodForger"
readme = "README.md"
requires-python = ">=3.10"
dependencies = [
    "tts-common",  # Add this line - shared TTS infrastructure
    "fastapi>=0.109.0",
    "uvicorn>=0.27.0",
    "structlog>=24.1.0",
    "pydantic-settings>=2.0.0",
    "torch>=2.0.0",
    "torchaudio>=2.0.0",
    "numpy>=1.24.0",
    "soundfile>=0.12.0",
    "chatterbox-tts>=0.1.0",  # Chatterbox model
]
```

### 2. Dockerfile Update

Install tts_common before chatterbox service:

```dockerfile
FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04 AS base

# ... base setup ...

WORKDIR /app

# Install tts_common first
COPY tts_common /app/tts_common
RUN pip3 install /app/tts_common

# Install chatterbox service
COPY tts_chatterbox/pyproject.toml tts_chatterbox/README.md /app/
COPY tts_chatterbox/src /app/src
RUN pip3 install .

# ... rest of Dockerfile ...
```

### 3. Remove Local Database Module

**DELETE** `tts_chatterbox/src/chatterbox_service/db/database.py`

Update imports to use tts_common:

```python
# Old (local)
from chatterbox_service.db.database import Database

# New (shared)
from tts_common.db import Database
```

### 4. Refactor JobProcessor (`worker/job_processor.py`)

**Current Pattern** (local implementation):
```python
class JobProcessor:
    """Local implementation with all methods."""
    def __init__(self, db, client, output_dir, poll_interval):
        self.db = db
        self.client = client
        ...

    async def poll_for_job(self):
        # Local implementation
        ...

    async def process_job(self, job):
        # Local implementation
        ...
```

**New Pattern** (extend base class):
```python
"""
Chatterbox Job Processor.

Extends BaseJobProcessor from tts_common with Chatterbox-specific processing.
"""

import json
from pathlib import Path
from typing import Optional

import structlog

from tts_common.models import TTSJob
from tts_common.worker import BaseJobProcessor

from chatterbox_service.core.chatterbox_client import ChatterboxClient

logger = structlog.get_logger(__name__)


class ChatterboxJobProcessor(BaseJobProcessor):
    """
    Chatterbox-specific job processor.

    Extends BaseJobProcessor with Chatterbox model integration.
    """

    PROVIDER_NAME = "chatterbox"

    def __init__(
        self,
        db,  # From tts_common.db.Database
        client: ChatterboxClient,
        output_dir: Path,
        poll_interval: float = 5.0,
    ):
        """
        Initialize processor.

        Args:
            db: Database connection from tts_common
            client: ChatterboxClient instance
            output_dir: Directory for generated audio files
            poll_interval: Seconds between job polls
        """
        super().__init__(db, output_dir)
        self.client = client
        self.poll_interval = poll_interval

    async def process_job(self, job: TTSJob) -> None:
        """
        Process a TTS job using Chatterbox model.

        Args:
            job: TTSJob from poll_for_job()
        """
        import time

        start_time = time.time()

        logger.info(
            "processing_job",
            job_id=job.job_id,
            segment_id=job.segment_id,
            num_speakers=job.num_speakers,
            script_length=len(job.script_text),
        )

        try:
            # Generate audio using Chatterbox client
            audio_path, metadata = await self.client.generate(
                script=job.script_text,
                voice_files=job.voice_files,
                num_speakers=job.num_speakers,
                output_dir=str(self.output_dir),
                language=job.language_code,
            )

            # Get audio file info
            audio_file = Path(audio_path)
            file_size = audio_file.stat().st_size
            duration = metadata.get("duration", 0.0)
            processing_time = time.time() - start_time

            # Mark completed using base class method
            await self.mark_completed(
                job_id=job.job_id,
                audio_file_path=str(audio_path),
                audio_duration_seconds=duration,
                audio_file_size_bytes=file_size,
                processing_time_seconds=processing_time,
            )

            logger.info(
                "job_completed",
                job_id=job.job_id,
                audio_path=str(audio_path),
                duration=duration,
                processing_time=processing_time,
            )

        except Exception as e:
            # Determine if retry is possible
            can_retry = job.retry_count < job.max_retries
            error_details = {"type": type(e).__name__, "args": str(e.args)}

            await self.mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details=error_details,
                retry=can_retry,
            )

            logger.error(
                "job_failed",
                job_id=job.job_id,
                error=str(e),
                retry=can_retry,
            )
```

### 5. Refactor JobWorker (`worker/job_worker.py`)

**New Pattern** (extend base class):
```python
"""
Chatterbox Job Worker.

Extends BaseJobWorker from tts_common with Chatterbox-specific initialization.
"""

import asyncio
import logging
import signal
from pathlib import Path

from tts_common.db import Database
from tts_common.worker import BaseJobWorker

from chatterbox_service.config.settings import get_settings
from chatterbox_service.core.chatterbox_client import ChatterboxClient
from chatterbox_service.worker.job_processor import ChatterboxJobProcessor

logger = logging.getLogger(__name__)


class ChatterboxJobWorker(BaseJobWorker):
    """
    Chatterbox-specific job worker.

    Extends BaseJobWorker with Chatterbox model initialization.
    """

    @property
    def provider_name(self) -> str:
        """Return provider identifier for worker registration."""
        return "chatterbox"

    def __init__(self):
        """Initialize worker with settings."""
        self.settings = get_settings()

        # Initialize base class
        super().__init__(
            database_url=self.settings.DATABASE_URL,
            output_dir=str(self.settings.OUTPUT_DIR),
            poll_interval=self.settings.POLL_INTERVAL_SECONDS,
            heartbeat_interval=self.settings.HEARTBEAT_INTERVAL_SECONDS,
        )

        # Chatterbox-specific
        self.client: ChatterboxClient | None = None

    async def initialize(self) -> None:
        """Initialize database, model, and processor."""
        logger.info(f"Initializing worker {self.worker_id}")

        # Initialize base (database connection, worker registration)
        await super().initialize()

        # Initialize Chatterbox client with voice caching
        logger.info(f"Loading Chatterbox model on {self.settings.GPU_DEVICE}...")
        self.client = ChatterboxClient(
            voices_dir=self.settings.VOICES_DIR,
            device=self.settings.GPU_DEVICE,
        )
        preload_times = await self.client.initialize()
        logger.info(f"Preloaded {len(preload_times)} voices")

        # Create Chatterbox-specific processor
        self.processor = ChatterboxJobProcessor(
            db=self.db,
            client=self.client,
            output_dir=Path(self.settings.OUTPUT_DIR),
            poll_interval=self.settings.POLL_INTERVAL_SECONDS,
        )

        logger.info(f"Worker {self.worker_id} initialized")

    async def shutdown(self) -> None:
        """Graceful shutdown with model cleanup."""
        logger.info(f"Shutting down worker {self.worker_id}")

        # Cleanup Chatterbox model
        if self.client:
            await self.client.cleanup()

        # Base class shutdown (database, worker status)
        await super().shutdown()

        logger.info("Worker shutdown complete")

    @property
    def is_ready(self) -> bool:
        """Check if worker is ready to process jobs."""
        return (
            self.db is not None
            and self.client is not None
            and self.processor is not None
        )

    def get_status(self) -> dict:
        """Get worker status for health endpoints."""
        return {
            "worker_id": self.worker_id,
            "provider": self.provider_name,
            "model_loaded": self.client is not None,
            "voices_loaded": len(self.client.voices_cache) if self.client else 0,
        }


async def main() -> None:
    """Main entry point."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    worker = ChatterboxJobWorker()

    # Setup signal handlers
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, lambda: worker.shutdown_event.set())

    try:
        await worker.initialize()
        await worker.start()
    finally:
        await worker.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
```

### 6. Update Health Endpoints (`api/health.py`)

Use factory function from tts_common:

```python
"""
Health endpoints for Chatterbox service.

Uses create_health_router from tts_common for consistent health checks.
"""

from tts_common.api.health import create_health_router

# These will be set by main.py during startup
_client = None
_worker = None


def set_client(client):
    """Set client reference for health checks."""
    global _client
    _client = client


def set_worker(worker):
    """Set worker reference for health checks."""
    global _worker
    _worker = worker


def _check_ready() -> bool:
    """Check if service is ready."""
    return _worker is not None and _worker.is_ready


def _get_status() -> dict:
    """Get service status."""
    if _worker:
        return _worker.get_status()
    return {"status": "not_initialized"}


# Create router using factory
router = create_health_router(
    service_name="chatterbox",
    check_ready=_check_ready,
    get_status=_get_status,
)
```

---

## Tests to Write First

### Unit Tests (`tts_chatterbox/tests/unit/test_job_processor.py`)

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path

from chatterbox_service.worker.job_processor import ChatterboxJobProcessor
from tts_common.models import TTSJob


class TestChatterboxJobProcessor:
    """Unit tests for ChatterboxJobProcessor."""

    @pytest.fixture
    def mock_db(self):
        return AsyncMock()

    @pytest.fixture
    def mock_client(self):
        client = AsyncMock()
        client.generate.return_value = (
            "/output/test.wav",
            {"duration": 10.5},
        )
        return client

    @pytest.fixture
    def processor(self, mock_db, mock_client):
        return ChatterboxJobProcessor(
            db=mock_db,
            client=mock_client,
            output_dir=Path("/output"),
        )

    def test_provider_name(self, processor):
        """Test provider name is chatterbox."""
        assert processor.PROVIDER_NAME == "chatterbox"

    async def test_process_job_calls_client(self, processor, mock_client):
        """Test process_job calls Chatterbox client."""
        job = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Speaker 0: Test",
            voice_files=["voice1.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )

        # Mock file existence
        with patch("pathlib.Path.stat") as mock_stat:
            mock_stat.return_value.st_size = 1024
            await processor.process_job(job)

        mock_client.generate.assert_called_once()
        call_kwargs = mock_client.generate.call_args.kwargs
        assert call_kwargs["script"] == "Speaker 0: Test"
        assert call_kwargs["num_speakers"] == 1

    async def test_process_job_marks_completed(self, processor, mock_db, mock_client):
        """Test successful job marks completed."""
        job = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Test",
            voice_files=["voice.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )

        with patch("pathlib.Path.stat") as mock_stat:
            mock_stat.return_value.st_size = 1024
            await processor.process_job(job)

        # Verify mark_completed was called
        mock_db.execute.assert_called()
        call_sql = str(mock_db.execute.call_args[0][0])
        assert "completed" in call_sql.lower()

    async def test_process_job_marks_failed_on_error(self, processor, mock_db, mock_client):
        """Test failed job marks failed."""
        mock_client.generate.side_effect = RuntimeError("GPU error")

        job = TTSJob(
            job_id=1,
            segment_id=100,
            script_text="Test",
            voice_files=["voice.wav"],
            num_speakers=1,
            language_code="en",
            retry_count=0,
            max_retries=3,
        )

        await processor.process_job(job)

        # Verify mark_failed was called
        mock_db.execute.assert_called()
```

### Unit Tests (`tts_chatterbox/tests/unit/test_job_worker.py`)

```python
import pytest
from unittest.mock import AsyncMock, patch

from chatterbox_service.worker.job_worker import ChatterboxJobWorker


class TestChatterboxJobWorker:
    """Unit tests for ChatterboxJobWorker."""

    @pytest.fixture
    def worker(self):
        with patch("chatterbox_service.config.settings.get_settings") as mock:
            mock.return_value.DATABASE_URL = "postgresql://localhost/test"
            mock.return_value.OUTPUT_DIR = "/output"
            mock.return_value.VOICES_DIR = "/voices"
            mock.return_value.GPU_DEVICE = "cuda"
            mock.return_value.POLL_INTERVAL_SECONDS = 5.0
            mock.return_value.HEARTBEAT_INTERVAL_SECONDS = 30.0
            return ChatterboxJobWorker()

    def test_provider_name(self, worker):
        """Test provider name property."""
        assert worker.provider_name == "chatterbox"

    def test_worker_id_format(self, worker):
        """Test worker ID starts with provider name."""
        assert worker.worker_id.startswith("chatterbox-")

    def test_is_ready_false_initially(self, worker):
        """Test is_ready returns False before initialization."""
        assert worker.is_ready is False

    async def test_initialize_loads_model(self, worker):
        """Test initialize loads Chatterbox model."""
        with patch.object(worker, "db", AsyncMock()):
            with patch("chatterbox_service.worker.job_worker.ChatterboxClient") as MockClient:
                mock_client = AsyncMock()
                mock_client.initialize.return_value = {"voice1": 0.5}
                MockClient.return_value = mock_client

                with patch.object(worker, "_register_worker", AsyncMock()):
                    await worker.initialize()

                mock_client.initialize.assert_called_once()
```

---

## Import Migration Guide

### Before (local imports)

```python
from chatterbox_service.db.database import Database
from chatterbox_service.worker.job_processor import JobProcessor
```

### After (tts_common imports)

```python
from tts_common.db import Database
from tts_common.models import TTSJob
from tts_common.worker import BaseJobProcessor, BaseJobWorker
```

---

## Files to Delete After Refactor

After successful refactor and tests pass, remove local duplicates:

```bash
# Remove local database module (now in tts_common)
rm tts_chatterbox/src/chatterbox_service/db/database.py

# Keep db/__init__.py but update imports
# Update db/__init__.py to re-export from tts_common:
# from tts_common.db import Database
```

---

## Quality Checklist

Before completing, verify:

- [ ] All tests written BEFORE implementation (TDD)
- [ ] Test coverage ≥85%
- [ ] No linting errors (`ruff check tts_chatterbox/`)
- [ ] No type errors (`mypy tts_chatterbox/`)
- [ ] `tts_common` imported correctly
- [ ] Local `database.py` removed
- [ ] Worker registers with `tts_provider='chatterbox'`
- [ ] Processor filters jobs by `tts_provider='chatterbox'`
- [ ] Health endpoints work correctly
- [ ] All existing tests still pass

---

## Testing Commands

```bash
# Run all Chatterbox tests
cd tts_chatterbox
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src/chatterbox_service --cov-report=term-missing

# Type checking
mypy src/chatterbox_service/

# Linting
ruff check src/chatterbox_service/
```

---

## Implementation Report

When complete, create report at: `docs/reports/F090-phase5-chatterbox-implementation-report.md`

Include:
- Files modified
- Files deleted
- Test coverage percentage
- Import changes made
- Any compatibility issues encountered

---

**Document End**
