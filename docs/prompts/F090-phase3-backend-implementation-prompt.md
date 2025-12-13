# F090 Phase 3: Backend Refactor - Direct DB Insertion Implementation Prompt

**Feature**: F090 - TTS Architecture Refactoring
**Phase**: 3 - Backend Direct Database Insertion
**Design Document**: `docs/design/DD-F090-TTS-Architecture-Refactor.md`
**Depends On**: Phase 1 (tts_common package)

---

## Task Overview

Refactor the backend to insert TTS jobs directly into the `tts_jobs` table instead of using HTTP calls to `tts-api`. This enables the symmetric architecture where both VibeVoice and Chatterbox workers poll from the same database table.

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
| `backend/app/services/vibevoice_client.py` | Replace HTTP calls with direct SQL INSERT |
| `backend/app/services/tts_providers/vibevoice_provider.py` | Update to stub pattern (like chatterbox_provider) |
| `backend/app/services/audio_generation_service.py` | Update TTS job submission (if needed) |
| `backend/tests/unit/services/test_vibevoice_client.py` | Update tests for DB pattern |
| `backend/tests/integration/services/test_vibevoice_client_integration.py` | Add integration tests |

---

## Implementation Specifications

### 1. Refactored VibeVoice Client (`backend/app/services/vibevoice_client.py`)

**Current Pattern** (to be removed):
```python
# HTTP calls to tts-api
async def submit_tts_job(...):
    response = await client.post(f"{self.api_url}/api/v1/tts/jobs", ...)
    return response.json()["job_id"]
```

**New Pattern** (direct DB):
```python
# Direct database insertion
async def submit_tts_job(self, db: AsyncSession, ...):
    # Insert into tts_jobs table
    result = await db.execute(
        text("""
            INSERT INTO tts_jobs (
                segment_id, script_text, voice_files, num_speakers,
                language_code, tts_provider, status, submitted_at
            ) VALUES (
                :segment_id, :script_text, :voice_files, :num_speakers,
                :language_code, 'vibevoice', 'pending', NOW()
            )
            RETURNING job_id
        """),
        {...}
    )
    return result.scalar_one()
```

**Full Implementation**:
```python
"""
VibeVoice TTS Client - Direct Database Pattern (F090)

Submits jobs to tts_jobs table for async processing by tts_vibevoice worker.
Replaces legacy HTTP calls to tts-api.
"""

import asyncio
import json
from typing import Optional

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = structlog.get_logger(__name__)


class TTSJobStatus:
    """TTS job status constants."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VibeVoiceClient:
    """
    VibeVoice TTS client using direct database pattern.

    Jobs are inserted into tts_jobs table and processed asynchronously
    by the tts_vibevoice worker service.
    """

    def __init__(
        self,
        poll_interval: int = 5,
        job_timeout: int = 900,  # 15 minutes default
    ):
        """
        Initialize VibeVoice client.

        Args:
            poll_interval: Seconds between job status polls
            job_timeout: Maximum wait time for job completion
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
        Submit TTS job to database queue.

        Args:
            db: Database session
            segment_id: Episode segment ID
            script_text: Script text to synthesize
            voice_files: List of voice file names (ordered by speaker)
            num_speakers: Number of speakers (1-4)
            language: Language code (ISO 639-1)

        Returns:
            job_id: Unique job ID for polling

        Raises:
            ValueError: If input validation fails
        """
        # Validation
        if not script_text or not script_text.strip():
            raise ValueError("Script text cannot be empty")
        if not voice_files:
            raise ValueError("At least one voice file required")
        if num_speakers < 1 or num_speakers > 4:
            raise ValueError("num_speakers must be between 1 and 4")

        # Insert job into tts_jobs table
        result = await db.execute(
            text("""
                INSERT INTO tts_jobs (
                    segment_id,
                    script_text,
                    voice_files,
                    num_speakers,
                    language_code,
                    tts_provider,
                    status,
                    submitted_at,
                    created_at,
                    updated_at
                ) VALUES (
                    :segment_id,
                    :script_text,
                    :voice_files,
                    :num_speakers,
                    :language_code,
                    'vibevoice',
                    'pending',
                    NOW(),
                    NOW(),
                    NOW()
                )
                RETURNING job_id
            """),
            {
                "segment_id": segment_id,
                "script_text": script_text,
                "voice_files": json.dumps(voice_files),
                "num_speakers": num_speakers,
                "language_code": language,
            },
        )
        job_id = result.scalar_one()
        await db.commit()

        logger.info(
            "tts_job_submitted",
            job_id=job_id,
            segment_id=segment_id,
            tts_provider="vibevoice",
            num_speakers=num_speakers,
            script_length=len(script_text),
        )

        return job_id

    async def poll_tts_job(
        self,
        db: AsyncSession,
        job_id: int,
    ) -> dict:
        """
        Poll TTS job status from database.

        Args:
            db: Database session
            job_id: Job ID from submit_tts_job()

        Returns:
            Job status dictionary with keys:
                - job_id, status, audio_file_path, error_message, etc.

        Raises:
            ValueError: If job not found
        """
        result = await db.execute(
            text("""
                SELECT
                    job_id,
                    segment_id,
                    status,
                    audio_file_path,
                    audio_duration_seconds,
                    audio_file_size_bytes,
                    error_message,
                    error_details,
                    retry_count,
                    max_retries,
                    submitted_at,
                    started_at,
                    completed_at
                FROM tts_jobs
                WHERE job_id = :job_id
            """),
            {"job_id": job_id},
        )
        row = result.mappings().first()

        if not row:
            raise ValueError(f"TTS job {job_id} not found")

        return dict(row)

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

        Raises:
            TimeoutError: If job times out
            RuntimeError: If job fails
        """
        start_time = asyncio.get_event_loop().time()

        if progress_callback:
            progress_callback(0)

        while True:
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > self.job_timeout:
                raise TimeoutError(
                    f"TTS job {job_id} timed out after {self.job_timeout}s"
                )

            job_data = await self.poll_tts_job(db, job_id)
            status = job_data["status"]

            if status == TTSJobStatus.COMPLETED:
                audio_file_path = job_data["audio_file_path"]
                if progress_callback:
                    progress_callback(100)
                logger.info(
                    "tts_job_completed",
                    job_id=job_id,
                    audio_file_path=audio_file_path,
                    duration=job_data.get("audio_duration_seconds"),
                )
                return audio_file_path

            elif status == TTSJobStatus.FAILED:
                error_msg = job_data.get("error_message", "Unknown error")
                raise RuntimeError(f"TTS job {job_id} failed: {error_msg}")

            elif status in (TTSJobStatus.PENDING, TTSJobStatus.PROCESSING):
                if progress_callback:
                    progress = 10 if status == TTSJobStatus.PENDING else 50
                    progress_callback(progress)
                await asyncio.sleep(self.poll_interval)

            else:
                raise RuntimeError(f"TTS job {job_id} has unknown status: {status}")

    async def retry_tts_job(
        self,
        db: AsyncSession,
        job_id: int,
    ) -> dict:
        """
        Retry a failed TTS job.

        Resets job status to 'pending' and increments retry_count.

        Args:
            db: Database session
            job_id: Job ID to retry

        Returns:
            Updated job data

        Raises:
            ValueError: If job not found or cannot be retried
        """
        # Check current job status
        job_data = await self.poll_tts_job(db, job_id)

        if job_data["status"] != TTSJobStatus.FAILED:
            raise ValueError(
                f"Cannot retry job {job_id}: status is '{job_data['status']}', not 'failed'"
            )

        if job_data["retry_count"] >= job_data["max_retries"]:
            raise ValueError(
                f"Cannot retry job {job_id}: max retries ({job_data['max_retries']}) exceeded"
            )

        # Reset to pending
        await db.execute(
            text("""
                UPDATE tts_jobs
                SET
                    status = 'pending',
                    retry_count = retry_count + 1,
                    error_message = NULL,
                    error_details = NULL,
                    started_at = NULL,
                    completed_at = NULL,
                    updated_at = NOW()
                WHERE job_id = :job_id
            """),
            {"job_id": job_id},
        )
        await db.commit()

        logger.info(
            "tts_job_retry_scheduled",
            job_id=job_id,
            retry_count=job_data["retry_count"] + 1,
        )

        return await self.poll_tts_job(db, job_id)
```

---

### 2. Update VibeVoice Provider (`backend/app/services/tts_providers/vibevoice_provider.py`)

**Convert to stub pattern** like `chatterbox_provider.py`:

```python
"""
VibeVoice TTS Provider stub.

This provider is primarily for factory registration and health checks.
Actual audio generation happens in the standalone tts_vibevoice worker service.
"""

from collections.abc import Callable
from typing import Any

import structlog

from app.services.tts_providers.base import TTSJobResult, TTSProvider, TTSProviderError

logger = structlog.get_logger(__name__)


class VibeVoiceProvider(TTSProvider):
    """
    VibeVoice TTS provider stub.

    Note: This is a stub provider. Actual audio generation is handled
    by the standalone tts_vibevoice Docker service which polls the
    tts_jobs table for jobs with tts_provider='vibevoice'.

    This provider is used for:
    - Factory registration
    - Capability reporting
    - Health checks (when service URL is configured)
    """

    # Supported languages (VibeVoice)
    SUPPORTED_LANGUAGES = ["en"]

    def __init__(self, config: dict[str, Any] | None = None):
        """
        Initialize provider.

        Args:
            config: Optional configuration dict with:
                - service_url: URL for health checks (optional)
        """
        super().__init__(config or {})
        self.service_url = self.config.get("service_url")

    @property
    def provider_name(self) -> str:
        """Return provider identifier."""
        return "vibevoice"

    async def generate_audio(
        self,
        text: str,
        voice_files: list[str],
        language: str = "en",
        num_speakers: int = 1,
        progress_callback: Callable[[int], None] | None = None,
    ) -> TTSJobResult:
        """
        Generate audio - NOT IMPLEMENTED.

        Audio generation is handled by the standalone worker service.
        Jobs are submitted to tts_jobs table and processed asynchronously.

        Raises:
            TTSProviderError: Always, as this provider is a stub
        """
        raise TTSProviderError(
            "VibeVoiceProvider does not support direct generation. "
            "Use tts_jobs table with tts_provider='vibevoice' instead."
        )

    async def validate_audio(
        self,
        audio_data: bytes,
        expected_duration_seconds: float | None = None,
    ) -> bool:
        """Validate audio data (basic WAV header check)."""
        if len(audio_data) < 44:
            return False
        if audio_data[:4] != b"RIFF":
            return False
        return True

    async def get_provider_info(self) -> dict[str, Any]:
        """Get provider capabilities."""
        return {
            "name": "vibevoice",
            "display_name": "VibeVoice TTS",
            "version": "7b",
            "max_speakers": 4,
            "supported_languages": self.SUPPORTED_LANGUAGES,
            "features": [
                "multi_speaker",
                "voice_cloning",
            ],
            "sample_rate": 24000,
            "generation_mode": "async_job_queue",
            "service_url": self.service_url,
        }

    async def health_check(self) -> dict[str, Any]:
        """Check service health."""
        if not self.service_url:
            return {
                "healthy": None,
                "message": "No service URL configured",
            }

        try:
            import httpx

            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(f"{self.service_url}/api/health")
                if response.status_code == 200:
                    return {
                        "healthy": True,
                        "details": response.json(),
                    }
                else:
                    return {
                        "healthy": False,
                        "message": f"Service returned {response.status_code}",
                    }
        except Exception as e:
            return {
                "healthy": False,
                "message": str(e),
            }
```

---

### 3. Update Audio Generation Service (if needed)

**Check current usage** in `backend/app/services/audio_generation_service.py`:

The audio_generation_service currently calls `self.tts_client.submit_tts_job()`.

**Updates needed**:
1. Pass `db` session to `submit_tts_job()` method
2. Remove HTTP client configuration (api_url, etc.)

---

## Tests to Write First

### Unit Tests (`backend/tests/unit/services/test_vibevoice_client.py`)

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.vibevoice_client import VibeVoiceClient, TTSJobStatus


class TestVibeVoiceClient:
    """Unit tests for refactored VibeVoiceClient."""

    @pytest.fixture
    def client(self):
        """Create client instance."""
        return VibeVoiceClient(poll_interval=1, job_timeout=10)

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        return db

    # Test submit_tts_job validation
    async def test_submit_empty_script_raises(self, client, mock_db):
        """Test that empty script raises ValueError."""
        with pytest.raises(ValueError, match="Script text cannot be empty"):
            await client.submit_tts_job(
                db=mock_db,
                segment_id=1,
                script_text="",
                voice_files=["voice.wav"],
                num_speakers=1,
            )

    async def test_submit_empty_voice_files_raises(self, client, mock_db):
        """Test that empty voice_files raises ValueError."""
        with pytest.raises(ValueError, match="At least one voice file"):
            await client.submit_tts_job(
                db=mock_db,
                segment_id=1,
                script_text="Hello",
                voice_files=[],
                num_speakers=1,
            )

    async def test_submit_invalid_speakers_raises(self, client, mock_db):
        """Test that invalid num_speakers raises ValueError."""
        with pytest.raises(ValueError, match="num_speakers must be between"):
            await client.submit_tts_job(
                db=mock_db,
                segment_id=1,
                script_text="Hello",
                voice_files=["voice.wav"],
                num_speakers=5,
            )

    # Test submit_tts_job success
    async def test_submit_inserts_to_database(self, client, mock_db):
        """Test that submit creates database record."""
        # Setup mock
        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 123
        mock_db.execute.return_value = mock_result

        # Execute
        job_id = await client.submit_tts_job(
            db=mock_db,
            segment_id=1,
            script_text="Speaker 0: Hello",
            voice_files=["voice1.wav"],
            num_speakers=1,
        )

        # Verify
        assert job_id == 123
        mock_db.execute.assert_called_once()
        mock_db.commit.assert_called_once()

        # Verify SQL contains correct values
        call_args = mock_db.execute.call_args
        sql_text = str(call_args[0][0])
        assert "INSERT INTO tts_jobs" in sql_text
        assert "vibevoice" in sql_text or ":tts_provider" in sql_text

    # Test poll_tts_job
    async def test_poll_returns_job_data(self, client, mock_db):
        """Test polling returns job data."""
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "status": "pending",
            "audio_file_path": None,
        }
        mock_db.execute.return_value = mock_result

        job_data = await client.poll_tts_job(mock_db, 123)

        assert job_data["job_id"] == 123
        assert job_data["status"] == "pending"

    async def test_poll_not_found_raises(self, client, mock_db):
        """Test polling non-existent job raises."""
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = None
        mock_db.execute.return_value = mock_result

        with pytest.raises(ValueError, match="not found"):
            await client.poll_tts_job(mock_db, 999)

    # Test wait_for_completion
    async def test_wait_completed_returns_path(self, client, mock_db):
        """Test waiting for completed job returns audio path."""
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "status": "completed",
            "audio_file_path": "/output/job_123.wav",
            "audio_duration_seconds": 10.5,
        }
        mock_db.execute.return_value = mock_result

        path = await client.wait_for_tts_job_completion(mock_db, 123)

        assert path == "/output/job_123.wav"

    async def test_wait_failed_raises(self, client, mock_db):
        """Test waiting for failed job raises RuntimeError."""
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "status": "failed",
            "error_message": "GPU OOM",
        }
        mock_db.execute.return_value = mock_result

        with pytest.raises(RuntimeError, match="failed: GPU OOM"):
            await client.wait_for_tts_job_completion(mock_db, 123)

    async def test_wait_timeout_raises(self, client, mock_db):
        """Test waiting too long raises TimeoutError."""
        # Client with very short timeout
        client = VibeVoiceClient(poll_interval=0.1, job_timeout=0.2)

        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "status": "processing",
        }
        mock_db.execute.return_value = mock_result

        with pytest.raises(TimeoutError):
            await client.wait_for_tts_job_completion(mock_db, 123)

    # Test retry_tts_job
    async def test_retry_resets_status(self, client, mock_db):
        """Test retry resets job to pending."""
        # First call returns failed job
        mock_result_failed = MagicMock()
        mock_result_failed.mappings.return_value.first.return_value = {
            "job_id": 123,
            "status": "failed",
            "retry_count": 1,
            "max_retries": 3,
        }

        # Second call returns pending job
        mock_result_pending = MagicMock()
        mock_result_pending.mappings.return_value.first.return_value = {
            "job_id": 123,
            "status": "pending",
            "retry_count": 2,
        }

        mock_db.execute.side_effect = [mock_result_failed, None, mock_result_pending]

        result = await client.retry_tts_job(mock_db, 123)

        assert mock_db.commit.called
        assert result["status"] == "pending"

    async def test_retry_not_failed_raises(self, client, mock_db):
        """Test retry on non-failed job raises."""
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "status": "completed",
            "retry_count": 0,
            "max_retries": 3,
        }
        mock_db.execute.return_value = mock_result

        with pytest.raises(ValueError, match="Cannot retry"):
            await client.retry_tts_job(mock_db, 123)

    async def test_retry_max_exceeded_raises(self, client, mock_db):
        """Test retry when max retries exceeded raises."""
        mock_result = MagicMock()
        mock_result.mappings.return_value.first.return_value = {
            "job_id": 123,
            "status": "failed",
            "retry_count": 3,
            "max_retries": 3,
        }
        mock_db.execute.return_value = mock_result

        with pytest.raises(ValueError, match="max retries"):
            await client.retry_tts_job(mock_db, 123)
```

### Integration Tests (`backend/tests/integration/services/test_vibevoice_client_integration.py`)

```python
import pytest
from app.services.vibevoice_client import VibeVoiceClient


@pytest.mark.integration
class TestVibeVoiceClientIntegration:
    """Integration tests for VibeVoiceClient with real database."""

    @pytest.fixture
    def client(self):
        return VibeVoiceClient(poll_interval=1, job_timeout=30)

    async def test_submit_and_poll_job(self, client, db_session):
        """Test full submit → poll cycle."""
        # Submit job
        job_id = await client.submit_tts_job(
            db=db_session,
            segment_id=12345,
            script_text="Speaker 0: Integration test",
            voice_files=["test_voice.wav"],
            num_speakers=1,
        )

        assert job_id > 0

        # Poll job
        job_data = await client.poll_tts_job(db_session, job_id)

        assert job_data["job_id"] == job_id
        assert job_data["status"] == "pending"
        assert job_data["segment_id"] == 12345

    async def test_job_visible_to_worker_query(self, client, db_session):
        """Test that submitted job can be found by worker query."""
        # Submit job
        job_id = await client.submit_tts_job(
            db=db_session,
            segment_id=99999,
            script_text="Speaker 0: Worker test",
            voice_files=["test.wav"],
            num_speakers=1,
        )

        # Simulate worker query (FOR UPDATE SKIP LOCKED)
        from sqlalchemy import text

        result = await db_session.execute(
            text("""
                SELECT job_id, segment_id, tts_provider
                FROM tts_jobs
                WHERE status = 'pending'
                  AND tts_provider = 'vibevoice'
                  AND job_id = :job_id
                FOR UPDATE SKIP LOCKED
            """),
            {"job_id": job_id},
        )
        row = result.mappings().first()

        assert row is not None
        assert row["job_id"] == job_id
        assert row["tts_provider"] == "vibevoice"
```

---

## Reference Files

Read these files for context:

1. `backend/app/services/vibevoice_client.py` - Current HTTP-based client (to be replaced)
2. `backend/app/services/tts_providers/chatterbox_provider.py` - Stub pattern to follow
3. `backend/app/services/audio_generation_service.py` - Consumer of vibevoice_client
4. `backend/tests/unit/services/test_vibevoice_client.py` - Current tests (to be updated)

---

## Migration Notes

### Breaking Changes

The refactored `VibeVoiceClient` has different method signatures:

| Method | Old Signature | New Signature |
|--------|---------------|---------------|
| `submit_tts_job` | `async def submit_tts_job(self, segment_id, ...)` | `async def submit_tts_job(self, db, segment_id, ...)` |
| `poll_tts_job` | `async def poll_tts_job(self, job_id)` | `async def poll_tts_job(self, db, job_id)` |
| `wait_for_tts_job_completion` | `async def wait_for_tts_job_completion(self, job_id, ...)` | `async def wait_for_tts_job_completion(self, db, job_id, ...)` |
| `retry_tts_job` | `async def retry_tts_job(self, job_id)` | `async def retry_tts_job(self, db, job_id)` |

**Removed**:
- `api_url` constructor parameter
- HTTP client initialization
- All httpx dependencies

**Added**:
- `db: AsyncSession` parameter to all methods

### Callers to Update

Search for usages of `VibeVoiceClient` and update to pass `db` session:

```python
# Old pattern
client = VibeVoiceClient(api_url="http://tts-api:5000")
job_id = await client.submit_tts_job(segment_id=1, ...)

# New pattern
client = VibeVoiceClient()
job_id = await client.submit_tts_job(db=db, segment_id=1, ...)
```

---

## Quality Checklist

Before completing, verify:

- [ ] All tests written BEFORE implementation (TDD)
- [ ] Test coverage ≥85%
- [ ] No linting errors (`ruff check backend/`)
- [ ] No type errors (`mypy backend/`)
- [ ] All callers of VibeVoiceClient updated
- [ ] Integration tests pass with real database
- [ ] No HTTP dependencies remain in vibevoice_client.py
- [ ] Provider stub matches chatterbox_provider.py pattern

---

## Implementation Report

When complete, create report at: `docs/reports/F090-phase3-backend-implementation-report.md`

Include:
- Files modified
- Test coverage percentage
- List of callers updated
- Any breaking changes not covered above
- Blockers encountered

---

**Document End**
