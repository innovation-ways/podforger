# DD-F090: TTS Architecture Refactoring

**Version**: 1.0
**Status**: Ready for Implementation
**Created**: 2025-12-12
**Author**: AI Designer Agent
**Workflow**: Workflow A (Full Pipeline)

---

## 1. Overview

### 1.1 Purpose

Refactor the TTS (Text-to-Speech) architecture to create a symmetric, maintainable design where both VibeVoice and Chatterbox providers operate as independent, standalone Docker containers sharing a common infrastructure package.

### 1.2 Problem Statement

The current TTS architecture has several issues:

1. **Asymmetric Design**: Chatterbox is a self-contained service (`tts_chatterbox/`), while VibeVoice is split across:
   - `tts-api` container (HTTP gateway)
   - `tts-worker` container (job processor)
   - Backend's `VibeVoiceClient` (HTTP client)

2. **Redundant tts-api Container**: The `tts-api` container provides HTTP endpoints, but `tts-worker` polls the database directly. The HTTP layer adds unnecessary latency and complexity.

3. **Code Duplication**: Both workers implement similar patterns:
   - Database polling with `FOR UPDATE SKIP LOCKED`
   - Heartbeat loops
   - Job status state machine
   - Error handling with retry logic

4. **Difficult Decommissioning**: If we need to remove a TTS provider, the current architecture makes this difficult due to tight coupling.

### 1.3 Goals

1. **Symmetric Architecture**: Both providers operate identically as standalone containers
2. **Shared Infrastructure**: Common code in `tts_common/` package
3. **Direct DB Communication**: Remove HTTP layer, use direct database insertion
4. **Easy Provider Management**: Add/remove providers by adding/removing containers
5. **Simplified Backend**: Backend inserts jobs directly to `tts_jobs` table

### 1.4 Non-Goals

- Adding new TTS providers (future work)
- Changing the `tts_jobs` database schema
- Modifying audio quality or processing pipelines
- Changing the podcast/episode data model

---

## 2. Architecture

### 2.1 Current Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         PodForger Backend                                │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  AudioGenerationService                                          │    │
│  │       │                                                          │    │
│  │       ├── VibeVoiceClient ─── HTTP ──→ tts-api:5000             │    │
│  │       │                                     │                    │    │
│  │       └── Direct INSERT ──────────────────→ │                    │    │
│  └─────────────────────────────────────────────┼────────────────────┘    │
└─────────────────────────────────────────────────┼────────────────────────┘
                                                  │
                                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         PostgreSQL (tts_jobs table)                      │
└─────────────────────────────────────────────────────────────────────────┘
                          │                              │
           ┌──────────────┘                              └──────────────┐
           ▼                                                            ▼
┌────────────────────────┐                              ┌────────────────────────┐
│     tts-worker         │                              │     chatterbox         │
│  (tts_service/)        │                              │  (tts_chatterbox/)     │
│  Polls: vibevoice      │                              │  Polls: chatterbox     │
│  ❌ Coupled to tts-api │                              │  ✅ Self-contained     │
└────────────────────────┘                              └────────────────────────┘
```

### 2.2 Target Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         PodForger Backend                                │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  AudioGenerationService                                          │    │
│  │       │                                                          │    │
│  │       └── TTSJobService ─── Direct INSERT ──→ tts_jobs table    │    │
│  └─────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         PostgreSQL (tts_jobs table)                      │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │ job_id │ status  │ tts_provider │ script_text │ audio_file_path   │  │
│  │   1    │ pending │  vibevoice   │    "..."    │      NULL         │  │
│  │   2    │ pending │  chatterbox  │    "..."    │      NULL         │  │
│  └───────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
                          │                              │
           ┌──────────────┘                              └──────────────┐
           ▼                                                            ▼
┌────────────────────────┐                              ┌────────────────────────┐
│     tts_vibevoice/     │                              │     tts_chatterbox/    │
│  ✅ Self-contained     │                              │  ✅ Self-contained     │
│  Uses: tts_common/     │                              │  Uses: tts_common/     │
│  Polls: vibevoice      │                              │  Polls: chatterbox     │
└────────────────────────┘                              └────────────────────────┘
           │                                                            │
           └──────────────────────┬─────────────────────────────────────┘
                                  ▼
                         ┌────────────────┐
                         │  /output       │
                         │  (shared vol)  │
                         │  Audio files   │
                         └────────────────┘
```

### 2.3 Package Structure

```
podforger/
├── tts_common/                    # NEW: Shared infrastructure
│   ├── pyproject.toml
│   └── src/tts_common/
│       ├── __init__.py
│       ├── db/
│       │   ├── __init__.py
│       │   └── database.py        # asyncpg connection pooling
│       ├── worker/
│       │   ├── __init__.py
│       │   ├── base_processor.py  # Abstract job processor
│       │   └── base_worker.py     # Abstract worker with heartbeat
│       ├── api/
│       │   ├── __init__.py
│       │   └── health.py          # Health endpoint factory
│       └── models/
│           ├── __init__.py
│           └── job.py             # TTSJob dataclass
│
├── tts_vibevoice/                 # NEW: Standalone VibeVoice service
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── src/vibevoice_service/
│       ├── __init__.py
│       ├── main.py                # FastAPI + worker lifecycle
│       ├── config/settings.py
│       ├── core/vibevoice_client.py
│       ├── worker/
│       │   ├── job_worker.py
│       │   └── job_processor.py
│       └── api/health.py
│
├── tts_chatterbox/                # MODIFIED: Uses tts_common
│   └── ...                        # Same structure, imports from tts_common
│
├── tts_service/                   # DEPRECATED: Will be removed after migration
│   └── ...
│
└── backend/
    └── app/services/
        ├── vibevoice_client.py    # MODIFIED: Direct DB insertion
        └── tts_providers/
            └── vibevoice_provider.py  # MODIFIED: Stub pattern
```

---

## 3. Component Specifications

### 3.1 tts_common Package

#### 3.1.1 Database Module (`tts_common/db/database.py`)

```python
"""
Async PostgreSQL database connection manager with connection pooling.

Provides standardized database access for all TTS services.
"""

import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Optional

import asyncpg

logger = logging.getLogger(__name__)


class Database:
    """
    Async PostgreSQL database connection manager.

    Handles connection pooling, query execution, and transaction management.
    Thread-safe and suitable for use in async workers.
    """

    def __init__(self, database_url: str, min_connections: int = 2, max_connections: int = 10):
        """
        Initialize database connection manager.

        Args:
            database_url: PostgreSQL connection URL
            min_connections: Minimum pool size
            max_connections: Maximum pool size
        """
        self.database_url = database_url
        self.min_connections = min_connections
        self.max_connections = max_connections
        self.pool: Optional[asyncpg.Pool] = None

    async def connect(self) -> None:
        """Establish database connection pool."""
        self.pool = await asyncpg.create_pool(
            self.database_url,
            min_size=self.min_connections,
            max_size=self.max_connections,
            command_timeout=60,
        )
        logger.info("database_connected")

    async def close(self) -> None:
        """Close database connection pool."""
        if self.pool:
            await self.pool.close()
            logger.info("database_disconnected")

    async def execute(self, query: str, *args: Any, timeout: float = 30.0) -> str:
        """Execute write query (INSERT, UPDATE, DELETE)."""
        if not self.pool:
            raise RuntimeError("Database not connected")
        async with self.pool.acquire() as conn:
            return await conn.execute(query, *args, timeout=timeout)

    async def fetchrow(self, query: str, *args: Any, timeout: float = 30.0) -> Optional[dict]:
        """Fetch single row from database."""
        if not self.pool:
            raise RuntimeError("Database not connected")
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(query, *args, timeout=timeout)
            return dict(row) if row else None

    async def fetch(self, query: str, *args: Any, timeout: float = 30.0) -> list[dict]:
        """Fetch multiple rows from database."""
        if not self.pool:
            raise RuntimeError("Database not connected")
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(query, *args, timeout=timeout)
            return [dict(row) for row in rows]

    async def fetchval(self, query: str, *args: Any, timeout: float = 30.0) -> Any:
        """Fetch single value from database."""
        if not self.pool:
            raise RuntimeError("Database not connected")
        async with self.pool.acquire() as conn:
            return await conn.fetchval(query, *args, timeout=timeout)

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[asyncpg.Connection]:
        """Get transaction context manager."""
        if not self.pool:
            raise RuntimeError("Database not connected")
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                yield conn

    async def check_connection(self) -> bool:
        """Check if database connection is alive."""
        if not self.pool:
            return False
        try:
            async with self.pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
                return True
        except Exception:
            return False
```

#### 3.1.2 Base Job Processor (`tts_common/worker/base_processor.py`)

```python
"""
Abstract base class for TTS job processors.

Provides common functionality for polling, processing, and updating job status.
"""

import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from tts_common.db.database import Database

logger = logging.getLogger(__name__)


@dataclass
class TTSJob:
    """TTS job from database."""
    job_id: int
    segment_id: int
    script_text: str
    voice_files: list[str]
    num_speakers: int
    language_code: str
    retry_count: int
    max_retries: int


class BaseJobProcessor(ABC):
    """
    Abstract base class for TTS job processors.

    Subclasses must implement:
    - PROVIDER_NAME: str - The provider name to filter jobs
    - process_job(): Process a single job
    """

    PROVIDER_NAME: str = ""  # Must be overridden by subclass

    def __init__(
        self,
        db: Database,
        output_dir: Path,
        poll_interval: float = 5.0,
    ):
        """
        Initialize processor.

        Args:
            db: Database connection
            output_dir: Directory for output files
            poll_interval: Seconds between poll attempts
        """
        self.db = db
        self.output_dir = output_dir
        self.poll_interval = poll_interval
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def poll_for_job(self) -> Optional[TTSJob]:
        """
        Poll for pending jobs for this provider.

        Uses FOR UPDATE SKIP LOCKED for safe concurrent access.
        """
        query = """
            SELECT
                job_id, segment_id, script_text, voice_files,
                num_speakers, language_code, retry_count, max_retries
            FROM tts_jobs
            WHERE status = 'pending'
              AND tts_provider = $1
            ORDER BY submitted_at ASC
            LIMIT 1
            FOR UPDATE SKIP LOCKED
        """

        async with self.db.transaction():
            row = await self.db.fetchrow(query, self.PROVIDER_NAME)

            if row:
                # Mark as processing
                await self.db.execute(
                    """
                    UPDATE tts_jobs
                    SET status = 'processing', started_at = $2
                    WHERE job_id = $1
                    """,
                    row["job_id"],
                    datetime.now(timezone.utc),
                )

                # Parse voice_files JSON
                voice_files = row["voice_files"]
                if isinstance(voice_files, str):
                    voice_files = json.loads(voice_files)

                return TTSJob(
                    job_id=row["job_id"],
                    segment_id=row["segment_id"],
                    script_text=row["script_text"],
                    voice_files=voice_files,
                    num_speakers=row["num_speakers"],
                    language_code=row["language_code"],
                    retry_count=row["retry_count"],
                    max_retries=row["max_retries"],
                )

        return None

    @abstractmethod
    async def process_job(self, job: TTSJob) -> None:
        """
        Process a single TTS job.

        Must be implemented by subclass.
        """
        pass

    async def mark_completed(
        self,
        job_id: int,
        audio_file_path: str,
        audio_duration_seconds: float,
        audio_file_size_bytes: int,
        processing_time_seconds: float,
    ) -> None:
        """Mark job as completed."""
        await self.db.execute(
            """
            UPDATE tts_jobs SET
                status = 'completed',
                completed_at = $2,
                audio_file_path = $3,
                audio_duration_seconds = $4,
                audio_file_size_bytes = $5,
                processing_time_seconds = $6
            WHERE job_id = $1
            """,
            job_id,
            datetime.now(timezone.utc),
            audio_file_path,
            audio_duration_seconds,
            audio_file_size_bytes,
            processing_time_seconds,
        )
        logger.info("job_completed", extra={"job_id": job_id})

    async def mark_failed(
        self,
        job_id: int,
        error_message: str,
        error_details: dict,
        retry: bool,
    ) -> None:
        """Mark job as failed, optionally scheduling retry."""
        if retry:
            await self.db.execute(
                """
                UPDATE tts_jobs SET
                    status = 'pending',
                    retry_count = retry_count + 1,
                    error_message = $2,
                    error_details = $3
                WHERE job_id = $1
                """,
                job_id,
                error_message,
                json.dumps(error_details),
            )
            logger.warning("job_failed_will_retry", extra={"job_id": job_id})
        else:
            await self.db.execute(
                """
                UPDATE tts_jobs SET
                    status = 'failed',
                    completed_at = $2,
                    error_message = $3,
                    error_details = $4
                WHERE job_id = $1
                """,
                job_id,
                datetime.now(timezone.utc),
                error_message,
                json.dumps(error_details),
            )
            logger.error("job_failed_permanently", extra={"job_id": job_id, "error": error_message})
```

#### 3.1.3 Base Job Worker (`tts_common/worker/base_worker.py`)

```python
"""
Abstract base class for TTS job workers.

Provides common functionality for worker lifecycle, heartbeat, and shutdown.
"""

import asyncio
import logging
import signal
import socket
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Optional

from tts_common.db.database import Database
from tts_common.worker.base_processor import BaseJobProcessor

logger = logging.getLogger(__name__)


class BaseJobWorker(ABC):
    """
    Abstract base class for TTS job workers.

    Provides:
    - Worker registration and heartbeat
    - Graceful shutdown handling
    - Main processing loop

    Subclasses must implement:
    - create_processor(): Create the job processor instance
    - initialize_model(): Load the TTS model
    """

    def __init__(
        self,
        database_url: str,
        output_dir: str,
        poll_interval: float = 5.0,
        heartbeat_interval: float = 30.0,
    ):
        """
        Initialize worker.

        Args:
            database_url: PostgreSQL connection URL
            output_dir: Directory for output files
            poll_interval: Seconds between job polls
            heartbeat_interval: Seconds between heartbeats
        """
        self.database_url = database_url
        self.output_dir = output_dir
        self.poll_interval = poll_interval
        self.heartbeat_interval = heartbeat_interval

        self.worker_id = f"{self.provider_name}-{socket.gethostname()}-{uuid.uuid4().hex[:8]}"
        self.db: Optional[Database] = None
        self.processor: Optional[BaseJobProcessor] = None
        self.shutdown_event = asyncio.Event()

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Provider name for this worker."""
        pass

    @abstractmethod
    async def create_processor(self, db: Database) -> BaseJobProcessor:
        """Create the job processor instance."""
        pass

    @abstractmethod
    async def initialize_model(self) -> None:
        """Load the TTS model."""
        pass

    async def start(self) -> None:
        """Start the worker."""
        logger.info("worker_starting", extra={"worker_id": self.worker_id})

        # Setup signal handlers
        for sig in (signal.SIGTERM, signal.SIGINT):
            signal.signal(sig, self._handle_shutdown_signal)

        # Connect to database
        self.db = Database(self.database_url)
        await self.db.connect()

        # Initialize model
        await self.initialize_model()

        # Create processor
        self.processor = await self.create_processor(self.db)

        # Register worker
        await self._register_worker()

        # Start background tasks
        heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        processing_task = asyncio.create_task(self._processing_loop())

        try:
            await asyncio.gather(heartbeat_task, processing_task)
        finally:
            await self._cleanup()

    def _handle_shutdown_signal(self, signum, frame):
        """Handle shutdown signal."""
        logger.info("shutdown_signal_received", extra={"signal": signum})
        self.shutdown_event.set()

    async def _register_worker(self) -> None:
        """Register worker in database."""
        await self.db.execute(
            """
            INSERT INTO tts_workers (worker_id, status, registered_at, last_heartbeat)
            VALUES ($1, 'idle', $2, $2)
            ON CONFLICT (worker_id) DO UPDATE SET
                status = 'idle',
                last_heartbeat = $2
            """,
            self.worker_id,
            datetime.now(timezone.utc),
        )
        logger.info("worker_registered", extra={"worker_id": self.worker_id})

    async def _heartbeat_loop(self) -> None:
        """Send periodic heartbeats."""
        while not self.shutdown_event.is_set():
            try:
                await self.db.execute(
                    """
                    UPDATE tts_workers SET
                        last_heartbeat = $2,
                        updated_at = $2
                    WHERE worker_id = $1
                    """,
                    self.worker_id,
                    datetime.now(timezone.utc),
                )
                logger.debug("heartbeat_sent", extra={"worker_id": self.worker_id})
            except Exception as e:
                logger.error("heartbeat_failed", extra={"error": str(e)})

            await asyncio.sleep(self.heartbeat_interval)

    async def _processing_loop(self) -> None:
        """Main job processing loop."""
        logger.info("processing_loop_started")

        while not self.shutdown_event.is_set():
            try:
                job = await self.processor.poll_for_job()

                if job:
                    # Update worker status
                    await self.db.execute(
                        """
                        UPDATE tts_workers SET
                            status = 'processing',
                            current_job_id = $2
                        WHERE worker_id = $1
                        """,
                        self.worker_id,
                        job.job_id,
                    )

                    # Process job
                    try:
                        await self.processor.process_job(job)
                    except Exception as e:
                        logger.error("job_processing_error", extra={"job_id": job.job_id, "error": str(e)})

                    # Reset worker status
                    await self.db.execute(
                        """
                        UPDATE tts_workers SET
                            status = 'idle',
                            current_job_id = NULL,
                            jobs_completed = jobs_completed + 1
                        WHERE worker_id = $1
                        """,
                        self.worker_id,
                    )
                else:
                    await asyncio.sleep(self.poll_interval)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("processing_loop_error", extra={"error": str(e)})
                await asyncio.sleep(5)

        logger.info("processing_loop_stopped")

    async def _cleanup(self) -> None:
        """Cleanup resources on shutdown."""
        if self.db:
            await self.db.execute(
                """
                UPDATE tts_workers SET
                    status = 'offline',
                    current_job_id = NULL
                WHERE worker_id = $1
                """,
                self.worker_id,
            )
            await self.db.close()

        logger.info("worker_shutdown_complete", extra={"worker_id": self.worker_id})
```

#### 3.1.4 Health Endpoints (`tts_common/api/health.py`)

```python
"""
Health check endpoint factory for TTS services.
"""

from typing import Callable

from fastapi import APIRouter


def create_health_router(
    service_name: str,
    check_ready: Callable[[], bool],
    get_status: Callable[[], dict],
) -> APIRouter:
    """
    Create health check router for a TTS service.

    Args:
        service_name: Name of the service
        check_ready: Function to check if service is ready
        get_status: Function to get detailed status

    Returns:
        FastAPI router with health endpoints
    """
    router = APIRouter(prefix="/api", tags=["health"])

    @router.get("/health")
    async def health():
        """Full health status."""
        status = get_status()
        status["service"] = service_name
        return status

    @router.get("/ready")
    async def ready():
        """Readiness check."""
        if check_ready():
            return {"status": "ready", "service": service_name}
        return {"status": "not_ready", "service": service_name}, 503

    return router
```

### 3.2 tts_vibevoice Service

#### 3.2.1 Job Processor (`tts_vibevoice/src/vibevoice_service/worker/job_processor.py`)

```python
"""
VibeVoice job processor.

Processes TTS jobs using the VibeVoice model.
"""

import logging
import traceback
from datetime import datetime, timezone
from pathlib import Path

from tts_common.db.database import Database
from tts_common.worker.base_processor import BaseJobProcessor, TTSJob
from vibevoice_service.core.vibevoice_client import VibeVoiceClient

logger = logging.getLogger(__name__)


class VibeVoiceJobProcessor(BaseJobProcessor):
    """
    Process TTS jobs for VibeVoice provider.

    Workflow:
    1. Poll for pending jobs with tts_provider='vibevoice'
    2. Generate audio using VibeVoice model
    3. Save audio file
    4. Update job status
    """

    PROVIDER_NAME = "vibevoice"

    def __init__(
        self,
        db: Database,
        client: VibeVoiceClient,
        output_dir: Path,
        poll_interval: float = 5.0,
    ):
        """
        Initialize processor.

        Args:
            db: Database connection
            client: VibeVoice TTS client
            output_dir: Directory for output files
            poll_interval: Seconds between poll attempts
        """
        super().__init__(db, output_dir, poll_interval)
        self.client = client

    async def process_job(self, job: TTSJob) -> None:
        """Process a single TTS job."""
        logger.info("processing_job", extra={"job_id": job.job_id, "segment_id": job.segment_id})
        start_time = datetime.now(timezone.utc)

        try:
            # Generate audio using VibeVoice
            result = await self.client.generate(
                text=job.script_text,
                voice_files=job.voice_files,
                num_speakers=job.num_speakers,
                language=job.language_code,
            )

            # Save audio to file
            output_path = self.output_dir / f"job_{job.job_id}.wav"
            output_path.write_bytes(result.audio_data)

            # Calculate processing time
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()

            # Mark completed
            await self.mark_completed(
                job_id=job.job_id,
                audio_file_path=str(output_path),
                audio_duration_seconds=result.duration_seconds,
                audio_file_size_bytes=result.file_size_bytes,
                processing_time_seconds=processing_time,
            )

            logger.info(
                "job_completed",
                extra={
                    "job_id": job.job_id,
                    "duration_seconds": result.duration_seconds,
                    "processing_time": processing_time,
                },
            )

        except Exception as e:
            logger.exception("job_processing_failed", extra={"job_id": job.job_id})
            should_retry = job.retry_count < job.max_retries
            await self.mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details={"traceback": traceback.format_exc()},
                retry=should_retry,
            )
```

### 3.3 Backend Changes

#### 3.3.1 Refactored VibeVoiceClient (`backend/app/services/vibevoice_client.py`)

```python
"""
VibeVoice TTS Job Service

Handles TTS job submission via direct database insertion.
Replaces the old HTTP-based VibeVoiceClient.
"""

import json
from typing import Optional

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tts_job import TTSJob

logger = structlog.get_logger(__name__)


class TTSJobStatus:
    """TTS job status constants."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VibeVoiceClient:
    """
    TTS Job Service for VibeVoice provider.

    Submits jobs via direct database insertion.
    Jobs are processed by the standalone tts_vibevoice worker.
    """

    def __init__(self, poll_interval: int = 5, job_timeout: int = 900):
        """
        Initialize VibeVoice client.

        Args:
            poll_interval: Polling interval for job status checks (seconds)
            job_timeout: Maximum wait time for job completion (seconds)
        """
        self.poll_interval = poll_interval
        self.job_timeout = job_timeout

    async def submit_tts_job(
        self,
        db: AsyncSession,
        segment_id: int,
        script_text: str,
        voice_files: list[str],
        num_speakers: int,
        language: str = "en",
    ) -> int:
        """
        Submit TTS job via direct database insertion.

        Args:
            db: Database session
            segment_id: Episode segment ID
            script_text: Script text to synthesize
            voice_files: List of voice file names (ordered by speaker)
            num_speakers: Number of speakers (1-4)
            language: Language code (ISO 639-1)

        Returns:
            job_id: Unique job ID for polling
        """
        job = TTSJob(
            segment_id=segment_id,
            script_text=script_text,
            voice_files=json.dumps(voice_files),
            num_speakers=num_speakers,
            language_code=language,
            tts_provider="vibevoice",
            status=TTSJobStatus.PENDING,
        )

        db.add(job)
        await db.commit()
        await db.refresh(job)

        logger.info(
            "tts_job_submitted",
            job_id=job.job_id,
            segment_id=segment_id,
            num_speakers=num_speakers,
            tts_provider="vibevoice",
        )

        return job.job_id

    async def poll_tts_job(self, db: AsyncSession, job_id: int) -> dict:
        """
        Poll TTS job status via direct database query.

        Args:
            db: Database session
            job_id: Job ID from submit_tts_job()

        Returns:
            Job status dictionary
        """
        job = await db.get(TTSJob, job_id)

        if not job:
            raise ValueError(f"TTS job {job_id} not found")

        return {
            "job_id": job.job_id,
            "status": job.status,
            "audio_file_path": job.audio_file_path,
            "audio_duration_seconds": job.audio_duration_seconds,
            "error_message": job.error_message,
        }

    async def wait_for_tts_job_completion(
        self,
        db: AsyncSession,
        job_id: int,
        progress_callback: Optional[callable] = None,
    ) -> str:
        """
        Wait for TTS job to complete by polling database.

        Args:
            db: Database session
            job_id: Job ID from submit_tts_job()
            progress_callback: Optional callback function(progress_percent)

        Returns:
            audio_file_path: Path to generated audio file
        """
        import asyncio
        import time

        start_time = time.time()

        if progress_callback:
            progress_callback(0)

        while True:
            elapsed = time.time() - start_time
            if elapsed > self.job_timeout:
                raise TimeoutError(f"TTS job {job_id} timed out after {self.job_timeout}s")

            job_data = await self.poll_tts_job(db, job_id)
            status = job_data["status"]

            if status == TTSJobStatus.COMPLETED:
                if progress_callback:
                    progress_callback(100)
                return job_data["audio_file_path"]

            elif status == TTSJobStatus.FAILED:
                raise RuntimeError(f"TTS job {job_id} failed: {job_data['error_message']}")

            elif status in (TTSJobStatus.PENDING, TTSJobStatus.PROCESSING):
                if progress_callback:
                    progress_callback(10 if status == TTSJobStatus.PENDING else 50)
                await asyncio.sleep(self.poll_interval)

            else:
                raise RuntimeError(f"TTS job {job_id} has unknown status: {status}")
```

---

## 4. Docker Configuration

### 4.1 Container Changes

| Current | Action | New |
|---------|--------|-----|
| `tts-api` | **REMOVE** | - |
| `tts-worker` | **REPLACE** | `tts-vibevoice` |
| `chatterbox` | **KEEP** | `tts-chatterbox` |

### 4.2 docker-compose.dev.yml Changes

```yaml
# REMOVE entire tts-api service block (lines ~285-342)

# REPLACE tts-worker with tts-vibevoice:
tts-vibevoice:
  build:
    context: ./tts_vibevoice
    dockerfile: Dockerfile
  container_name: podforger-tts-vibevoice
  runtime: nvidia
  environment:
    - DATABASE_URL=postgresql://podforger:podforger_dev@postgres:5432/podforger
    - MODELS_DIR=/models/vibevoice-1.5b
    - VOICES_DIR=/voices
    - OUTPUT_DIR=/output
    - POLL_INTERVAL_SECONDS=5
    - HEARTBEAT_INTERVAL_SECONDS=30
    - LOG_LEVEL=INFO
    - NVIDIA_VISIBLE_DEVICES=0
  volumes:
    - ./tts_vibevoice/models:/models:ro
    - ./tts_vibevoice/voices:/voices:ro
    - ./output:/output
  depends_on:
    postgres:
      condition: service_healthy
  healthcheck:
    test: ["CMD", "curl", "-f", "http://localhost:8000/api/health"]
    interval: 30s
    timeout: 10s
    retries: 3
    start_period: 120s
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: 1
            capabilities: [gpu]
  networks:
    - podforger-network
```

---

## 5. Testing Strategy

### 5.1 Unit Tests

| Package | Test Coverage Target | Key Test Files |
|---------|---------------------|----------------|
| `tts_common` | ≥85% | `test_database.py`, `test_base_processor.py`, `test_base_worker.py` |
| `tts_vibevoice` | ≥85% | `test_vibevoice_client.py`, `test_job_processor.py`, `test_settings.py` |
| `backend` | ≥85% | `test_vibevoice_client.py` (updated for direct DB) |

### 5.2 Integration Tests

| Test | Description |
|------|-------------|
| `test_vibevoice_job_flow.py` | Job submission → processing → completion |
| `test_chatterbox_job_flow.py` | Verify Chatterbox still works |
| `test_provider_switching.py` | Switch providers per podcast |
| `test_worker_failover.py` | Worker crash recovery |

### 5.3 Validation Checklist

- [ ] VibeVoice job: backend INSERT → tts_vibevoice processes → audio generated
- [ ] Chatterbox job: backend INSERT → tts_chatterbox processes → audio generated
- [ ] Health endpoints respond correctly for both services
- [ ] Worker heartbeats update tts_workers table
- [ ] Audio files written to /output directory
- [ ] Job status transitions work correctly
- [ ] Retry logic functions on transient failures
- [ ] Graceful shutdown completes in-flight jobs

---

## 6. Migration Plan

### 6.1 Phase Sequence

1. **Phase 1**: Create `tts_common/` package (no production impact)
2. **Phase 2**: Create `tts_vibevoice/` service (runs in parallel with old)
3. **Phase 3**: Update backend to direct DB insertion
4. **Phase 4**: Update Docker configuration, remove tts-api
5. **Phase 5**: Update Chatterbox to use tts_common
6. **Phase 6**: Testing and validation
7. **Cleanup**: Remove `tts_service/` directory after validation

### 6.2 Rollback Plan

1. **If Phase 3 fails**: Revert backend changes, continue using HTTP client
2. **If Phase 4 fails**: Restore tts-api and tts-worker in docker-compose
3. **If Phase 5 fails**: Chatterbox can continue with local code

---

## 7. Documentation Updates

| Document | Required Updates |
|----------|------------------|
| `docs/db_datamodel.md` | No changes (using existing tts_jobs table) |
| `docs/api-design.md` | Remove tts-api endpoint documentation |
| `docs/architecture.md` | Update TTS architecture diagram |
| `docs/infrastructure.md` | Update Docker container list |
| `CLAUDE.md` | Update TTS Architecture section |

---

## 8. References

- **DD-16**: Async TTS Job Pattern
- **DD-F007**: TTS Memory Optimization
- **DD-F085**: Multiple TTS Provider Support
- Current implementations:
  - `tts_chatterbox/src/chatterbox_service/` (reference architecture)
  - `tts_service/worker/` (current VibeVoice implementation)
  - `backend/app/services/vibevoice_client.py` (current HTTP client)

---

## Appendix A: File Inventory

### Files to Create

```
tts_common/
├── pyproject.toml
├── src/tts_common/__init__.py
├── src/tts_common/db/__init__.py
├── src/tts_common/db/database.py
├── src/tts_common/worker/__init__.py
├── src/tts_common/worker/base_processor.py
├── src/tts_common/worker/base_worker.py
├── src/tts_common/api/__init__.py
├── src/tts_common/api/health.py
├── src/tts_common/models/__init__.py
├── src/tts_common/models/job.py
└── tests/

tts_vibevoice/
├── pyproject.toml
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── src/vibevoice_service/__init__.py
├── src/vibevoice_service/main.py
├── src/vibevoice_service/config/__init__.py
├── src/vibevoice_service/config/settings.py
├── src/vibevoice_service/core/__init__.py
├── src/vibevoice_service/core/vibevoice_client.py
├── src/vibevoice_service/worker/__init__.py
├── src/vibevoice_service/worker/job_worker.py
├── src/vibevoice_service/worker/job_processor.py
├── src/vibevoice_service/api/__init__.py
├── src/vibevoice_service/api/health.py
└── tests/
```

### Files to Modify

```
backend/app/services/vibevoice_client.py
backend/app/services/tts_providers/vibevoice_provider.py
backend/app/services/audio_generation_service.py
tts_chatterbox/pyproject.toml
tts_chatterbox/src/chatterbox_service/worker/job_processor.py
tts_chatterbox/src/chatterbox_service/worker/job_worker.py
tts_chatterbox/Dockerfile
docker-compose.dev.yml
```

### Files to Remove (after validation)

```
tts_service/ (entire directory)
```

---

**Document End**
