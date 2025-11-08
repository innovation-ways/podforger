# DD-F007-TTS-Phase2: Quality & Operations

**Feature**: TTS Service Enhancement - Phase 2 Production Quality
**Status**: Design Document
**Priority**: HIGH
**Estimated Implementation**: 2 weeks (80 hours)
**Design Date**: 2025-11-08
**Dependencies**: DD-F007-TTS-Phase1 (must be completed first)

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Progress Tracking](#progress-tracking)
3. [Audio Validation](#audio-validation)
4. [Priority Queue System](#priority-queue-system)
5. [Worker Monitoring & Health](#worker-monitoring--health)
6. [Multiple Workers Setup](#multiple-workers-setup)
7. [Database Migration Specification](#database-migration-specification)
8. [Testing Requirements](#testing-requirements)
9. [Implementation Checklist](#implementation-checklist)
10. [Acceptance Criteria](#acceptance-criteria)
11. [References](#references)

---

## Executive Summary

### Purpose

Phase 2 enhances the TTS service with production-grade quality controls, monitoring, and operational excellence. This phase delivers:

1. **Real-time progress tracking** for long-running TTS jobs (30-90 seconds)
2. **Audio quality validation** with automatic retry on failures
3. **Priority queue system** for urgent vs. background generation
4. **Worker health monitoring** with GPU metrics and stuck worker detection
5. **Multi-worker orchestration** for scaling to 4 concurrent workers

### Why Phase 2 Matters

**Phase 1** fixed critical bugs and established foundation.
**Phase 2** makes the system production-ready with:

- **User Experience**: Users see real-time progress instead of waiting blindly
- **Quality Assurance**: Automated validation prevents bad audio from reaching users
- **Operational Control**: Priority queue ensures urgent episodes complete first
- **Reliability**: Worker monitoring detects and recovers from failures
- **Scalability**: Multi-worker support enables 4x throughput on RTX 5090

### Success Metrics

- ✅ Progress tracking updates every 5-10 seconds during generation
- ✅ Audio validation catches 100% of corrupted/silent files
- ✅ Priority queue processes urgent jobs 3x faster than background
- ✅ Worker health monitoring detects stuck workers within 2 minutes
- ✅ 4 workers running concurrently on RTX 5090 (28GB VRAM)
- ✅ 50+ tests passing with 80%+ coverage
- ✅ Admin dashboard shows real-time worker status and queue metrics

### Dependencies

**Required from Phase 1**:
- ✅ Dual model loading bug fixed (7GB VRAM per worker)
- ✅ Storage abstraction in place
- ✅ Job type architecture (segment + concatenation)
- ✅ Database schema updated

**New Dependencies**:
- ffprobe (for audio validation)
- nvidia-smi or pynvml (for GPU metrics)
- PostgreSQL 15+ (partial indexes support)

---

## Progress Tracking

### Requirements

**Goals**:
1. Real-time progress updates during TTS generation (0-100%)
2. Frontend can poll for progress every 2-5 seconds
3. Progress granularity: model loading → generation → post-processing
4. Accurate progress estimation based on diffusion steps
5. No performance degradation from progress updates

**Use Cases**:
- **User Dashboard**: Show progress bar during episode generation
- **API Polling**: Frontend polls GET /jobs/{id} for progress updates
- **Admin Monitoring**: Track which jobs are stuck at specific progress points
- **Performance Analysis**: Identify slow stages in generation pipeline

### Database Schema Changes

```sql
-- Add progress_percent to tts_jobs
ALTER TABLE tts_jobs ADD COLUMN progress_percent INTEGER DEFAULT 0;

-- Add constraint: progress must be 0-100
ALTER TABLE tts_jobs ADD CONSTRAINT check_progress_percent
  CHECK (progress_percent >= 0 AND progress_percent <= 100);

-- Add index for polling queries
CREATE INDEX idx_tts_jobs_status_progress ON tts_jobs(status, progress_percent)
  WHERE status IN ('pending', 'processing');
```

### Progress Stages

```python
# Progress breakdown for segment generation (total: 100%)
PROGRESS_STAGES = {
    "queued": 0,                    # Job created, waiting for worker
    "model_loading": 5,             # Loading VibeVoice model
    "voice_loading": 10,            # Loading voice samples
    "text_tokenization": 15,        # Tokenizing script text
    "audio_generation_start": 20,   # Starting diffusion process
    # ... 20% → 80% during generation (60% range)
    "audio_generation_done": 80,    # Generation complete
    "post_processing": 85,          # Normalization, format conversion
    "storage_upload": 90,           # Uploading to storage
    "database_update": 95,          # Updating job record
    "complete": 100                 # Job finished
}

# Progress during generation (20% → 80%)
# VibeVoice diffusion steps typically 10-50 steps
# Each step increments progress proportionally
def calculate_generation_progress(current_step: int, total_steps: int) -> int:
    """
    Calculate progress during audio generation phase.

    Args:
        current_step: Current diffusion step (0-based)
        total_steps: Total number of diffusion steps

    Returns:
        Progress percentage (20-80 range)
    """
    generation_progress = current_step / total_steps  # 0.0 → 1.0
    progress_range = 60  # 20% → 80% = 60% range
    base = 20
    return int(base + (generation_progress * progress_range))
```

### Progress Update Implementation

```python
# tts_service/worker/tts_job_processor.py
import structlog

logger = structlog.get_logger()

class TTSJobProcessor:
    async def update_progress(self, job_id: int, percent: int) -> None:
        """
        Update job progress percentage.

        Args:
            job_id: TTS job ID
            percent: Progress percentage (0-100)

        Note:
            Updates are batched to avoid excessive DB writes.
            Only updates if progress changed by >= 5% or reaching 100%.
        """
        # Get current progress
        result = await self.db.fetch_one(
            "SELECT progress_percent FROM tts_jobs WHERE job_id = $1",
            job_id
        )
        current_progress = result["progress_percent"] if result else 0

        # Only update if changed significantly (5% threshold or completion)
        if percent == 100 or abs(percent - current_progress) >= 5:
            await self.db.execute(
                "UPDATE tts_jobs SET progress_percent = $1 WHERE job_id = $2",
                percent,
                job_id
            )

            logger.debug(
                "progress_updated",
                job_id=job_id,
                progress=percent,
                previous=current_progress
            )

    async def process_segment_job(self, job: dict) -> None:
        """Process segment generation job with progress tracking"""
        job_id = job["job_id"]

        try:
            # Stage 1: Model loading (0% → 5%)
            await self.update_progress(job_id, 0)
            # ... model already loaded in initialize() ...
            await self.update_progress(job_id, 5)

            # Stage 2: Voice loading (5% → 10%)
            voice_samples = await self._load_voices(job["voice_files"])
            await self.update_progress(job_id, 10)

            # Stage 3: Text tokenization (10% → 15%)
            await self.update_progress(job_id, 15)

            # Stage 4: Audio generation (15% → 80%)
            # This is where we spend most time (30-90 seconds)
            def progress_callback(step: int, total_steps: int):
                """Called by VibeVoice during generation"""
                progress = calculate_generation_progress(step, total_steps)
                asyncio.create_task(self.update_progress(job_id, progress))

            audio_path, metadata = await self.vibevoice.generate(
                script=job["script_text"],
                voice_files=job["voice_files"],
                num_speakers=job["num_speakers"],
                output_dir="/tmp",
                progress_callback=progress_callback  # NEW: Progress updates
            )

            await self.update_progress(job_id, 80)

            # Stage 5: Post-processing (80% → 85%)
            # ... normalization, format conversion ...
            await self.update_progress(job_id, 85)

            # Stage 6: Storage upload (85% → 90%)
            storage_key = f"segments/{job['segment_id']}/audio.wav"
            storage_uri = await self.storage.save(audio_path, storage_key)
            await self.update_progress(job_id, 90)

            # Stage 7: Database update (90% → 95%)
            await self.db.execute("""
                UPDATE tts_jobs
                SET
                    audio_file_path = $1,
                    status = 'completed',
                    generation_time_seconds = $2,
                    completed_at = NOW()
                WHERE job_id = $3
            """, storage_uri, metadata["duration"], job_id)
            await self.update_progress(job_id, 95)

            # Stage 8: Complete (95% → 100%)
            await self.update_progress(job_id, 100)

            logger.info(
                "segment_job_complete",
                job_id=job_id,
                duration=metadata["duration"],
                generation_time=metadata.get("generation_time")
            )

        except Exception as e:
            logger.error("segment_job_failed", job_id=job_id, error=str(e))
            await self.update_progress(job_id, 0)  # Reset on failure
            raise
```

### VibeVoice Integration

```python
# tts_service/core/vibevoice_client.py

class VibeVoiceClient:
    async def generate(
        self,
        script: str,
        voice_files: list[str],
        num_speakers: int,
        output_dir: str = "/tmp",
        progress_callback: Optional[Callable[[int, int], None]] = None,
        **kwargs
    ):
        """
        Generate audio with optional progress callback.

        Args:
            script: Text script to synthesize
            voice_files: List of voice sample names
            num_speakers: Number of speakers in script
            output_dir: Directory for output file
            progress_callback: Optional callback(current_step, total_steps)
            **kwargs: Additional generation parameters

        Returns:
            Tuple of (audio_file_path, metadata)
        """
        # ... existing setup code ...

        # If progress callback provided, wrap generation
        if progress_callback:
            # VibeVoice uses diffusion with multiple steps
            total_steps = self.model.config.num_inference_steps  # e.g., 10-50

            def step_callback(step: int):
                """Called after each diffusion step"""
                try:
                    progress_callback(step, total_steps)
                except Exception as e:
                    logger.warning("progress_callback_error", error=str(e))

            # Generate with step callback
            audio_array = self.model.generate(
                script=script,
                voice_samples=voice_samples,
                num_speakers=num_speakers,
                step_callback=step_callback  # NEW
            )

        else:
            # Generate without progress tracking
            audio_array = self.model.generate(
                script=script,
                voice_samples=voice_samples,
                num_speakers=num_speakers
            )

        # ... existing file writing and metadata code ...
```

### API Endpoint for Progress Polling

```python
# tts_service/api_server.py
from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/tts", tags=["tts"])

@router.get("/jobs/{job_id}")
async def get_job_status(job_id: int):
    """
    Get job status and progress.

    Args:
        job_id: TTS job ID

    Returns:
        Job status with progress information

    Example Response:
        {
            "job_id": 123,
            "status": "processing",
            "progress_percent": 45,
            "submitted_at": "2025-11-08T10:00:00Z",
            "started_at": "2025-11-08T10:01:00Z",
            "estimated_completion": "2025-11-08T10:02:30Z"
        }
    """
    result = await db.fetch_one("""
        SELECT
            job_id,
            job_type,
            status,
            progress_percent,
            submitted_at,
            started_at,
            completed_at,
            error_details
        FROM tts_jobs
        WHERE job_id = $1
    """, job_id)

    if not result:
        raise HTTPException(status_code=404, detail="Job not found")

    # Calculate estimated completion (if processing)
    estimated_completion = None
    if result["status"] == "processing" and result["started_at"]:
        elapsed = (datetime.utcnow() - result["started_at"]).total_seconds()
        progress = result["progress_percent"] or 1  # Avoid division by zero

        # Estimate total time based on current progress
        estimated_total = (elapsed / progress) * 100
        estimated_remaining = estimated_total - elapsed

        estimated_completion = datetime.utcnow() + timedelta(seconds=estimated_remaining)

    return {
        "job_id": result["job_id"],
        "job_type": result["job_type"],
        "status": result["status"],
        "progress_percent": result["progress_percent"],
        "submitted_at": result["submitted_at"],
        "started_at": result["started_at"],
        "completed_at": result["completed_at"],
        "estimated_completion": estimated_completion,
        "error_details": result["error_details"]
    }
```

### Frontend Polling Pattern

```javascript
// Frontend polling example
async function pollJobProgress(jobId) {
    const maxAttempts = 120;  // 2 minutes max (assuming 1s interval)
    let attempts = 0;

    while (attempts < maxAttempts) {
        const response = await fetch(`/api/v1/tts/jobs/${jobId}`);
        const job = await response.json();

        // Update UI with progress
        updateProgressBar(job.progress_percent);
        updateStatus(job.status);

        if (job.status === 'completed') {
            showSuccess(job);
            return job;
        }

        if (job.status === 'failed') {
            showError(job.error_details);
            throw new Error('Job failed');
        }

        // Poll every 2 seconds while processing
        await sleep(2000);
        attempts++;
    }

    throw new Error('Job timeout');
}
```

### Testing Requirements

**Unit Tests** (8 tests):
1. `test_update_progress_saves_to_db()` - Verify DB update
2. `test_update_progress_skips_small_changes()` - 5% threshold
3. `test_update_progress_always_updates_100()` - Complete always updates
4. `test_calculate_generation_progress()` - Progress math correct
5. `test_process_segment_job_updates_progress()` - Full workflow
6. `test_vibevoice_generate_with_progress_callback()` - Callback invoked
7. `test_get_job_status_returns_progress()` - API endpoint
8. `test_get_job_status_estimates_completion()` - Estimation logic

**Integration Tests** (2 tests):
1. `test_progress_tracking_end_to_end()` - Full job with progress
2. `test_frontend_polling_pattern()` - Polling simulation

---

## Audio Validation

### Requirements

**Goals**:
1. Automatically validate generated audio files before marking job complete
2. Detect common issues: silence, clipping, corruption, wrong duration
3. Auto-retry failed jobs (max 3 attempts)
4. Store validation results for analysis
5. Fail fast on unrecoverable errors

**Use Cases**:
- **Silent Audio**: TTS generates 30s of silence (model failure)
- **Clipped Audio**: Audio too loud, distorted
- **Corrupted File**: Incomplete write, format errors
- **Wrong Duration**: 5min generated instead of 30s
- **Sample Rate Issues**: Wrong sample rate (48kHz instead of 24kHz)

### Validation Criteria

```python
# tts_service/validation/audio_validator.py
from pathlib import Path
import subprocess
import numpy as np
import structlog
from typing import Dict, List

logger = structlog.get_logger()

class AudioValidationError(Exception):
    """Raised when audio validation fails"""
    pass

class AudioValidator:
    """Audio quality validator with multiple checks"""

    def __init__(
        self,
        max_silence_ratio: float = 0.5,
        max_clipping_ratio: float = 0.01,
        allowed_sample_rates: List[int] = [24000, 44100, 48000],
        duration_tolerance_seconds: float = 5.0
    ):
        """
        Initialize validator.

        Args:
            max_silence_ratio: Max allowed silence (0.0-1.0, default: 50%)
            max_clipping_ratio: Max allowed clipping (0.0-1.0, default: 1%)
            allowed_sample_rates: Acceptable sample rates (Hz)
            duration_tolerance_seconds: Allowed duration difference (seconds)
        """
        self.max_silence_ratio = max_silence_ratio
        self.max_clipping_ratio = max_clipping_ratio
        self.allowed_sample_rates = allowed_sample_rates
        self.duration_tolerance = duration_tolerance_seconds

    async def validate(
        self,
        audio_path: str,
        expected_duration: float = None
    ) -> Dict:
        """
        Validate generated audio file.

        Args:
            audio_path: Path to audio file
            expected_duration: Expected duration in seconds (optional)

        Returns:
            Dict with validation results:
            {
                "passed": bool,
                "issues": List[str],
                "metrics": {
                    "duration_seconds": float,
                    "silence_ratio": float,
                    "clipping_ratio": float,
                    "sample_rate": int,
                    "file_size_bytes": int
                }
            }

        Raises:
            AudioValidationError: If critical validation fails
        """
        issues = []
        metrics = {}

        # Check 1: File exists and readable
        file_path = Path(audio_path)
        if not file_path.exists():
            raise AudioValidationError(f"Audio file not found: {audio_path}")

        if not file_path.is_file():
            raise AudioValidationError(f"Not a file: {audio_path}")

        metrics["file_size_bytes"] = file_path.stat().st_size

        # Check 2: File not empty
        if metrics["file_size_bytes"] == 0:
            raise AudioValidationError("Audio file is empty (0 bytes)")

        # Check 3: Valid audio format (using ffprobe)
        try:
            duration, sample_rate = await self._get_audio_metadata(audio_path)
            metrics["duration_seconds"] = duration
            metrics["sample_rate"] = sample_rate
        except Exception as e:
            raise AudioValidationError(f"Corrupted audio file: {str(e)}")

        # Check 4: Duration validation
        if expected_duration is not None:
            duration_diff = abs(duration - expected_duration)
            if duration_diff > self.duration_tolerance:
                issues.append(
                    f"duration_mismatch: expected {expected_duration:.1f}s, "
                    f"got {duration:.1f}s (diff: {duration_diff:.1f}s)"
                )

        # Check 5: Sample rate validation
        if sample_rate not in self.allowed_sample_rates:
            issues.append(
                f"invalid_sample_rate: {sample_rate}Hz "
                f"(allowed: {self.allowed_sample_rates})"
            )

        # Check 6: Silence detection
        silence_ratio = await self._detect_silence_ratio(audio_path)
        metrics["silence_ratio"] = silence_ratio

        if silence_ratio > self.max_silence_ratio:
            issues.append(
                f"excessive_silence: {silence_ratio:.1%} "
                f"(max: {self.max_silence_ratio:.1%})"
            )

        # Check 7: Clipping detection
        clipping_ratio = await self._detect_clipping(audio_path)
        metrics["clipping_ratio"] = clipping_ratio

        if clipping_ratio > self.max_clipping_ratio:
            issues.append(
                f"audio_clipping: {clipping_ratio:.1%} "
                f"(max: {self.max_clipping_ratio:.1%})"
            )

        # Check 8: Audio integrity (can be loaded without errors)
        try:
            await self._check_audio_integrity(audio_path)
        except Exception as e:
            issues.append(f"integrity_check_failed: {str(e)}")

        # Determine pass/fail
        passed = len(issues) == 0

        logger.info(
            "audio_validation",
            audio_path=audio_path,
            passed=passed,
            issues=issues,
            metrics=metrics
        )

        return {
            "passed": passed,
            "issues": issues,
            "metrics": metrics
        }

    async def _get_audio_metadata(self, audio_path: str) -> tuple[float, int]:
        """Get duration and sample rate using ffprobe"""
        cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration:stream=sample_rate",
            "-of", "default=noprint_wrappers=1",
            audio_path
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, check=True)

        # Parse output
        lines = result.stdout.strip().split('\n')
        data = {}
        for line in lines:
            if '=' in line:
                key, value = line.split('=', 1)
                data[key] = value

        duration = float(data.get('duration', 0))
        sample_rate = int(data.get('sample_rate', 0))

        return duration, sample_rate

    async def _detect_silence_ratio(
        self,
        audio_path: str,
        threshold_db: float = -50.0
    ) -> float:
        """
        Detect silence ratio using ffmpeg silencedetect filter.

        Args:
            audio_path: Path to audio file
            threshold_db: Silence threshold in dB (default: -50dB)

        Returns:
            Ratio of silent samples (0.0 = no silence, 1.0 = all silence)
        """
        cmd = [
            "ffmpeg",
            "-i", audio_path,
            "-af", f"silencedetect=noise={threshold_db}dB:d=0.1",
            "-f", "null",
            "-"
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, check=False)

        # Parse ffmpeg stderr for silence durations
        silence_durations = []
        for line in result.stderr.split('\n'):
            if 'silence_duration' in line:
                # Extract duration from line like: "silence_duration: 1.234"
                parts = line.split('silence_duration:')
                if len(parts) > 1:
                    duration = float(parts[1].strip().split()[0])
                    silence_durations.append(duration)

        # Get total duration
        total_duration, _ = await self._get_audio_metadata(audio_path)

        if total_duration == 0:
            return 0.0

        # Calculate silence ratio
        total_silence = sum(silence_durations)
        silence_ratio = total_silence / total_duration

        return min(silence_ratio, 1.0)  # Cap at 1.0

    async def _detect_clipping(self, audio_path: str) -> float:
        """
        Detect audio clipping ratio.

        Args:
            audio_path: Path to audio file

        Returns:
            Ratio of clipped samples (0.0 = no clipping, 1.0 = all clipped)
        """
        # Use ffmpeg astats filter to detect clipping
        cmd = [
            "ffmpeg",
            "-i", audio_path,
            "-af", "astats=metadata=1:reset=1",
            "-f", "null",
            "-"
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, check=False)

        # Parse stderr for peak values
        max_peak = 0.0
        for line in result.stderr.split('\n'):
            if 'Peak level' in line:
                # Extract peak level in dB
                parts = line.split('Peak level dB:')
                if len(parts) > 1:
                    peak_db = float(parts[1].strip().split()[0])
                    max_peak = max(max_peak, peak_db)

        # Clipping occurs at 0 dB
        # Estimate clipping ratio based on peak level
        if max_peak >= -0.1:  # Very close to 0 dB
            # Use astats to count samples > 0.99 (clipping threshold)
            # For simplicity, estimate from peak level
            clipping_ratio = min((max_peak + 0.1) / 10.0, 0.1)  # Rough estimate
        else:
            clipping_ratio = 0.0

        return clipping_ratio

    async def _check_audio_integrity(self, audio_path: str) -> None:
        """
        Check audio file integrity by attempting to decode.

        Args:
            audio_path: Path to audio file

        Raises:
            Exception: If file cannot be decoded
        """
        cmd = [
            "ffmpeg",
            "-v", "error",
            "-i", audio_path,
            "-f", "null",
            "-"
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, check=True)

        if result.returncode != 0:
            raise Exception(f"Audio decode failed: {result.stderr}")
```

### Integration with Job Processor

```python
# tts_service/worker/tts_job_processor.py

class TTSJobProcessor:
    def __init__(self):
        # ... existing init ...
        self.validator = AudioValidator(
            max_silence_ratio=0.5,
            max_clipping_ratio=0.01,
            allowed_sample_rates=[24000, 44100, 48000]
        )
        self.max_retries = 3

    async def process_segment_job(self, job: dict) -> None:
        """Process segment generation job with validation and retry"""
        job_id = job["job_id"]
        attempt = job.get("retry_count", 0) + 1

        try:
            # ... existing generation code ...

            # Validate generated audio
            validation = await self.validator.validate(
                audio_path,
                expected_duration=None  # We don't know exact duration beforehand
            )

            if not validation["passed"]:
                logger.warning(
                    "audio_validation_failed",
                    job_id=job_id,
                    attempt=attempt,
                    issues=validation["issues"],
                    metrics=validation["metrics"]
                )

                # Store validation results
                await self._store_validation_results(job_id, validation)

                # Determine if retriable
                critical_issues = [
                    "corrupted_audio",
                    "file_not_found",
                    "integrity_check_failed"
                ]
                has_critical = any(
                    any(ci in issue for ci in critical_issues)
                    for issue in validation["issues"]
                )

                if has_critical:
                    # Hard failure - don't retry
                    await self._mark_job_failed(
                        job_id,
                        f"Audio validation failed (critical): {validation['issues']}"
                    )
                    return

                # Soft failure - retry if under limit
                if attempt < self.max_retries:
                    logger.info(
                        "retrying_job",
                        job_id=job_id,
                        attempt=attempt,
                        max_retries=self.max_retries
                    )

                    # Reset job for retry
                    await self.db.execute("""
                        UPDATE tts_jobs
                        SET
                            status = 'pending',
                            retry_count = $2,
                            started_at = NULL,
                            progress_percent = 0,
                            error_details = $3
                        WHERE job_id = $1
                    """, job_id, attempt, f"Retry {attempt}/{self.max_retries}: {validation['issues']}")

                    return

                else:
                    # Max retries exceeded
                    await self._mark_job_failed(
                        job_id,
                        f"Audio validation failed after {attempt} attempts: {validation['issues']}"
                    )
                    return

            # Validation passed - continue with normal workflow
            logger.info(
                "audio_validation_passed",
                job_id=job_id,
                metrics=validation["metrics"]
            )

            # ... existing storage upload and completion code ...

        except Exception as e:
            logger.error("segment_job_failed", job_id=job_id, error=str(e))

            # Retry on exception (if under limit)
            if attempt < self.max_retries:
                await self.db.execute("""
                    UPDATE tts_jobs
                    SET
                        status = 'pending',
                        retry_count = $2,
                        error_details = $3
                    WHERE job_id = $1
                """, job_id, attempt, f"Exception on attempt {attempt}: {str(e)}")
            else:
                await self._mark_job_failed(job_id, f"Exception after {attempt} attempts: {str(e)}")

            raise

    async def _store_validation_results(self, job_id: int, validation: dict) -> None:
        """Store validation results in error_details"""
        import json

        error_details = {
            "validation_failed": True,
            "issues": validation["issues"],
            "metrics": validation["metrics"]
        }

        await self.db.execute(
            "UPDATE tts_jobs SET error_details = $2 WHERE job_id = $1",
            job_id,
            json.dumps(error_details)
        )

    async def _mark_job_failed(self, job_id: int, error_message: str) -> None:
        """Mark job as permanently failed"""
        await self.db.execute("""
            UPDATE tts_jobs
            SET
                status = 'failed',
                error_details = $2,
                completed_at = NOW()
            WHERE job_id = $1
        """, job_id, error_message)
```

### Database Schema for Retries

```sql
-- Add retry tracking to tts_jobs
ALTER TABLE tts_jobs ADD COLUMN retry_count INTEGER DEFAULT 0;

-- Add constraint: retry count cannot exceed max (3)
ALTER TABLE tts_jobs ADD CONSTRAINT check_retry_count
  CHECK (retry_count >= 0 AND retry_count <= 3);
```

### Testing Requirements

**Unit Tests** (10 tests):
1. `test_audio_validator_valid_file()` - All checks pass
2. `test_audio_validator_file_not_found()` - Missing file
3. `test_audio_validator_empty_file()` - 0 bytes
4. `test_audio_validator_corrupted_file()` - Invalid format
5. `test_audio_validator_excessive_silence()` - >50% silence
6. `test_audio_validator_clipping()` - >1% clipped
7. `test_audio_validator_wrong_sample_rate()` - 22kHz instead of 24kHz
8. `test_process_job_retries_on_validation_failure()` - Auto-retry
9. `test_process_job_fails_after_max_retries()` - Give up after 3
10. `test_process_job_succeeds_on_retry()` - Retry succeeds

**Integration Tests** (2 tests):
1. `test_validation_end_to_end()` - Full workflow with validation
2. `test_validation_with_real_audio_files()` - Real ffprobe/ffmpeg

---

## Priority Queue System

### Requirements

**Goals**:
1. Support job prioritization (1=urgent, 10=low)
2. High-priority jobs processed before low-priority
3. Default priority based on use case (testing=1, manual=2, scheduled=5)
4. Priority visible in admin dashboard
5. No starvation of low-priority jobs

**Use Cases**:
- **Testing**: Developer triggers "Generate Now" → priority 1
- **Manual Episode**: User triggers episode 1h before publish → priority 2
- **Scheduled Episode**: Cron job generates daily episode → priority 5
- **Background Tasks**: Bulk regeneration, experiments → priority 7
- **Concatenation Jobs**: Same priority as segments (inherited)

### Database Schema Changes

```sql
-- Add priority to tts_jobs
ALTER TABLE tts_jobs ADD COLUMN priority INTEGER DEFAULT 5;

-- Add constraint: priority 1-10
ALTER TABLE tts_jobs ADD CONSTRAINT check_priority
  CHECK (priority >= 1 AND priority <= 10);

-- Add index for priority-based polling
CREATE INDEX idx_tts_jobs_priority_queue ON tts_jobs(status, priority, submitted_at)
  WHERE status = 'pending';
```

### Priority Levels

```python
# tts_service/constants.py
from enum import IntEnum

class JobPriority(IntEnum):
    """Job priority levels (1=highest, 10=lowest)"""

    URGENT = 1          # Testing, immediate needs
    HIGH = 2            # Manual generation, user-triggered
    ELEVATED = 3        # Pre-scheduled (1h before publish)
    NORMAL = 5          # Standard scheduled generation (DEFAULT)
    LOW = 7             # Background tasks, bulk operations
    BACKGROUND = 10     # Experiments, non-critical

    @classmethod
    def from_context(cls, context: str) -> int:
        """
        Get priority from generation context.

        Args:
            context: Generation context string

        Returns:
            Priority level (1-10)

        Examples:
            >>> JobPriority.from_context("testing")
            1
            >>> JobPriority.from_context("scheduled")
            5
        """
        mapping = {
            "testing": cls.URGENT,
            "manual": cls.HIGH,
            "pre_scheduled": cls.ELEVATED,
            "scheduled": cls.NORMAL,
            "background": cls.LOW,
            "experiment": cls.BACKGROUND
        }

        return mapping.get(context, cls.NORMAL)
```

### Priority-Based Polling

```python
# tts_service/worker/tts_job_worker.py

class TTSJobWorker:
    async def poll_for_job(self) -> Optional[dict]:
        """
        Poll for next job using priority queue.

        Returns:
            Next job dict or None if queue empty

        Priority Order:
            1. Highest priority first (priority ASC)
            2. Oldest job within priority (submitted_at ASC)
            3. FOR UPDATE SKIP LOCKED prevents race conditions
        """
        result = await self.db.fetch_one("""
            SELECT *
            FROM tts_jobs
            WHERE status = 'pending'
            ORDER BY
                priority ASC,        -- High priority first (1 before 10)
                submitted_at ASC     -- FIFO within priority
            LIMIT 1
            FOR UPDATE SKIP LOCKED   -- Lock prevents concurrent claims
        """)

        if not result:
            return None

        job = dict(result)

        # Mark as processing
        await self.db.execute("""
            UPDATE tts_jobs
            SET
                status = 'processing',
                started_at = NOW()
            WHERE job_id = $1
        """, job["job_id"])

        logger.info(
            "job_claimed",
            job_id=job["job_id"],
            job_type=job["job_type"],
            priority=job["priority"],
            queue_time_seconds=(datetime.utcnow() - job["submitted_at"]).total_seconds()
        )

        return job
```

### Priority Assignment

```python
# backend/app/api/v1/episodes.py

@router.post("/episodes/generate")
async def generate_episode(
    request: EpisodeGenerateRequest,
    priority: int = Query(default=5, ge=1, le=10, description="Job priority (1=urgent, 10=low)")
):
    """
    Generate episode with specified priority.

    Args:
        request: Episode generation request
        priority: Job priority (1-10, default: 5)

    Returns:
        Episode creation response with job IDs

    Example:
        POST /episodes/generate?priority=2
        {
            "podcast_id": 123,
            "date": "2025-11-08"
        }
    """
    # ... episode creation logic ...

    # Create segment jobs with specified priority
    for segment in segments:
        job_id = await db.execute("""
            INSERT INTO tts_jobs (
                job_type,
                segment_id,
                episode_id,
                script_text,
                voice_files,
                num_speakers,
                priority,
                status
            ) VALUES (
                'segment_generation',
                $1, $2, $3, $4, $5, $6, 'pending'
            ) RETURNING job_id
        """, segment.id, episode.id, segment.script, voices, num_speakers, priority)

    return {"episode_id": episode.id, "priority": priority}
```

### Priority Inheritance for Concatenation

```python
# tts_service/worker/tts_job_processor.py

async def check_episode_completion(self, job: dict) -> None:
    """Create concatenation job with inherited priority"""
    episode_id = job["episode_id"]

    # ... existing completion check ...

    if completed_count == total_count:
        # Inherit priority from segment jobs (use highest priority)
        result = await self.db.fetch_one("""
            SELECT MIN(priority) as highest_priority
            FROM tts_jobs
            WHERE episode_id = $1
              AND job_type = 'segment_generation'
        """, episode_id)

        priority = result["highest_priority"] or 5

        # Create concatenation job with inherited priority
        await self.db.execute("""
            INSERT INTO tts_jobs (job_type, episode_id, priority, status, submitted_at)
            VALUES ('episode_concatenation', $1, $2, 'pending', NOW())
        """, episode_id, priority)

        logger.info(
            "concatenation_job_created",
            episode_id=episode_id,
            priority=priority
        )
```

### Starvation Prevention

```python
# tts_service/worker/tts_job_processor.py

async def poll_for_job_with_aging(self) -> Optional[dict]:
    """
    Poll for job with age-based priority boost to prevent starvation.

    Low-priority jobs waiting >10 minutes get temporary priority boost.
    """
    result = await self.db.fetch_one("""
        SELECT
            *,
            -- Calculate effective priority with age boost
            CASE
                WHEN EXTRACT(EPOCH FROM (NOW() - submitted_at)) > 600 THEN
                    -- After 10 minutes, boost priority by 1
                    GREATEST(priority - 1, 1)
                WHEN EXTRACT(EPOCH FROM (NOW() - submitted_at)) > 1200 THEN
                    -- After 20 minutes, boost priority by 2
                    GREATEST(priority - 2, 1)
                ELSE
                    priority
            END as effective_priority
        FROM tts_jobs
        WHERE status = 'pending'
        ORDER BY
            effective_priority ASC,
            submitted_at ASC
        LIMIT 1
        FOR UPDATE SKIP LOCKED
    """)

    # ... rest of poll logic ...
```

### Admin Dashboard Priority View

```python
# backend/app/api/v1/admin/tts.py

@router.get("/tts/queue")
async def get_queue_status():
    """
    Get TTS queue status with priority breakdown.

    Returns:
        Queue statistics by priority level

    Example Response:
        {
            "total_pending": 45,
            "by_priority": {
                "1": 5,   # urgent
                "2": 10,  # high
                "5": 25,  # normal
                "7": 5    # low
            },
            "oldest_job": {
                "job_id": 789,
                "priority": 7,
                "age_minutes": 23.5
            }
        }
    """
    result = await db.fetch_all("""
        SELECT
            priority,
            COUNT(*) as count,
            MIN(submitted_at) as oldest_submitted
        FROM tts_jobs
        WHERE status = 'pending'
        GROUP BY priority
        ORDER BY priority
    """)

    by_priority = {row["priority"]: row["count"] for row in result}
    total_pending = sum(by_priority.values())

    # Find oldest job
    oldest = await db.fetch_one("""
        SELECT job_id, priority, submitted_at
        FROM tts_jobs
        WHERE status = 'pending'
        ORDER BY submitted_at ASC
        LIMIT 1
    """)

    oldest_job = None
    if oldest:
        age_minutes = (datetime.utcnow() - oldest["submitted_at"]).total_seconds() / 60
        oldest_job = {
            "job_id": oldest["job_id"],
            "priority": oldest["priority"],
            "age_minutes": age_minutes
        }

    return {
        "total_pending": total_pending,
        "by_priority": by_priority,
        "oldest_job": oldest_job
    }
```

### Testing Requirements

**Unit Tests** (8 tests):
1. `test_priority_polling_order()` - High priority before low
2. `test_priority_fifo_within_level()` - Oldest first within priority
3. `test_priority_from_context()` - Context mapping
4. `test_priority_inheritance()` - Concatenation inherits priority
5. `test_priority_age_boost()` - Starvation prevention
6. `test_queue_status_breakdown()` - Admin dashboard data
7. `test_priority_constraint()` - 1-10 validation
8. `test_default_priority()` - Default = 5

**Integration Tests** (2 tests):
1. `test_priority_queue_end_to_end()` - Mix of priorities
2. `test_high_priority_jumps_queue()` - Urgent job processed first

---

## Worker Monitoring & Health

### Requirements

**Goals**:
1. Track active workers with heartbeat mechanism
2. Monitor GPU memory usage per worker
3. Detect stuck workers (no heartbeat >5 min)
4. Admin dashboard shows worker health
5. Performance metrics (jobs processed, failure rate)

**Use Cases**:
- **Admin Dashboard**: See all active workers and their status
- **Stuck Worker Detection**: Automatically restart or alert on stuck workers
- **Capacity Planning**: Track GPU usage to optimize worker count
- **Performance Analysis**: Identify slow or failing workers

### Database Schema

```sql
-- Create tts_workers table
CREATE TABLE tts_workers (
    worker_id VARCHAR(100) PRIMARY KEY,
    hostname VARCHAR(255),
    started_at TIMESTAMP NOT NULL DEFAULT NOW(),
    last_heartbeat TIMESTAMP NOT NULL DEFAULT NOW(),

    -- Current state
    status VARCHAR(20) NOT NULL CHECK (status IN ('idle', 'processing', 'error', 'shutdown')),
    current_job_id INTEGER REFERENCES tts_jobs(job_id),

    -- Resource usage
    gpu_memory_used_gb FLOAT,
    gpu_memory_total_gb FLOAT,
    gpu_utilization_percent FLOAT,
    cpu_percent FLOAT,

    -- Performance metrics
    jobs_processed_total INTEGER DEFAULT 0,
    jobs_failed_total INTEGER DEFAULT 0,
    avg_processing_time_seconds FLOAT,

    -- Configuration
    model_loaded VARCHAR(50),
    provider_name VARCHAR(50) DEFAULT 'vibevoice',

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Indexes for queries
CREATE INDEX idx_workers_heartbeat ON tts_workers(last_heartbeat)
  WHERE status != 'shutdown';

CREATE INDEX idx_workers_status ON tts_workers(status)
  WHERE status IN ('idle', 'processing');
```

### Worker Registration & Heartbeat

```python
# tts_service/worker/tts_job_worker.py
import asyncio
import uuid
import socket
import structlog
from datetime import datetime, timedelta

logger = structlog.get_logger()

class TTSJobWorker:
    def __init__(self):
        # ... existing init ...
        self.worker_id = f"worker-{socket.gethostname()}-{uuid.uuid4().hex[:8]}"
        self.heartbeat_interval = 30  # seconds
        self.heartbeat_task = None

    async def initialize(self):
        """Initialize worker and register in database"""
        # ... existing initialization ...

        # Register worker
        await self.register_worker()

        # Start heartbeat task
        self.heartbeat_task = asyncio.create_task(self._heartbeat_loop())

        logger.info("worker_initialized", worker_id=self.worker_id)

    async def register_worker(self):
        """Register worker in database"""
        gpu_info = await self._get_gpu_info()

        await self.db.execute("""
            INSERT INTO tts_workers (
                worker_id,
                hostname,
                status,
                gpu_memory_total_gb,
                model_loaded,
                provider_name
            ) VALUES ($1, $2, 'idle', $3, $4, $5)
            ON CONFLICT (worker_id) DO UPDATE SET
                started_at = NOW(),
                last_heartbeat = NOW(),
                status = 'idle',
                gpu_memory_total_gb = EXCLUDED.gpu_memory_total_gb
        """,
            self.worker_id,
            socket.gethostname(),
            gpu_info["total_memory_gb"],
            self.model_name,
            "vibevoice"
        )

        logger.info(
            "worker_registered",
            worker_id=self.worker_id,
            gpu_memory_gb=gpu_info["total_memory_gb"]
        )

    async def _heartbeat_loop(self):
        """Send heartbeat every 30 seconds"""
        while not self.shutdown_flag:
            try:
                await self.send_heartbeat()
                await asyncio.sleep(self.heartbeat_interval)
            except Exception as e:
                logger.error("heartbeat_error", error=str(e))
                await asyncio.sleep(5)

    async def send_heartbeat(self):
        """Send heartbeat with current status and metrics"""
        # Get GPU metrics
        gpu_info = await self._get_gpu_info()

        # Get current job
        current_job_id = getattr(self, '_current_job_id', None)

        # Determine status
        if self.shutdown_flag:
            status = 'shutdown'
        elif current_job_id:
            status = 'processing'
        else:
            status = 'idle'

        # Update heartbeat
        await self.db.execute("""
            UPDATE tts_workers
            SET
                last_heartbeat = NOW(),
                status = $2,
                current_job_id = $3,
                gpu_memory_used_gb = $4,
                gpu_utilization_percent = $5,
                cpu_percent = $6,
                updated_at = NOW()
            WHERE worker_id = $1
        """,
            self.worker_id,
            status,
            current_job_id,
            gpu_info["used_memory_gb"],
            gpu_info["utilization_percent"],
            gpu_info["cpu_percent"]
        )

        logger.debug(
            "heartbeat_sent",
            worker_id=self.worker_id,
            status=status,
            gpu_memory_used=gpu_info["used_memory_gb"],
            gpu_utilization=gpu_info["utilization_percent"]
        )

    async def _get_gpu_info(self) -> dict:
        """
        Get GPU metrics using nvidia-smi or pynvml.

        Returns:
            Dict with GPU metrics:
            {
                "used_memory_gb": float,
                "total_memory_gb": float,
                "utilization_percent": float,
                "cpu_percent": float
            }
        """
        try:
            # Try pynvml first (more accurate)
            import pynvml

            pynvml.nvmlInit()
            handle = pynvml.nvmlDeviceGetHandleByIndex(0)  # First GPU

            # Memory
            mem_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
            used_memory_gb = mem_info.used / (1024 ** 3)
            total_memory_gb = mem_info.total / (1024 ** 3)

            # Utilization
            utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)
            utilization_percent = utilization.gpu

            pynvml.nvmlShutdown()

        except Exception as e:
            # Fall back to nvidia-smi
            logger.debug("pynvml_unavailable", error=str(e))

            cmd = [
                "nvidia-smi",
                "--query-gpu=memory.used,memory.total,utilization.gpu",
                "--format=csv,nounits,noheader"
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            values = result.stdout.strip().split(',')

            used_memory_gb = float(values[0]) / 1024
            total_memory_gb = float(values[1]) / 1024
            utilization_percent = float(values[2])

        # Get CPU usage
        import psutil
        cpu_percent = psutil.cpu_percent(interval=1)

        return {
            "used_memory_gb": used_memory_gb,
            "total_memory_gb": total_memory_gb,
            "utilization_percent": utilization_percent,
            "cpu_percent": cpu_percent
        }

    async def update_job_metrics(self, job_id: int, success: bool, processing_time: float):
        """Update worker metrics after job completion"""
        await self.db.execute("""
            UPDATE tts_workers
            SET
                jobs_processed_total = jobs_processed_total + 1,
                jobs_failed_total = jobs_failed_total + CASE WHEN $3 THEN 0 ELSE 1 END,
                avg_processing_time_seconds = (
                    COALESCE(avg_processing_time_seconds * jobs_processed_total, 0) + $2
                ) / (jobs_processed_total + 1),
                updated_at = NOW()
            WHERE worker_id = $1
        """, self.worker_id, processing_time, success)

    async def shutdown(self):
        """Shutdown worker and update database"""
        logger.info("worker_shutting_down", worker_id=self.worker_id)

        # Stop heartbeat
        if self.heartbeat_task:
            self.heartbeat_task.cancel()
            try:
                await self.heartbeat_task
            except asyncio.CancelledError:
                pass

        # Update status
        await self.db.execute("""
            UPDATE tts_workers
            SET
                status = 'shutdown',
                last_heartbeat = NOW(),
                current_job_id = NULL
            WHERE worker_id = $1
        """, self.worker_id)

        logger.info("worker_shutdown_complete", worker_id=self.worker_id)
```

### Stuck Worker Detection

```python
# scripts/monitor_stuck_workers.py
"""
Monitor and alert on stuck TTS workers.

Usage:
    python scripts/monitor_stuck_workers.py --alert-webhook <url>
"""
import asyncio
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
import click
import structlog

logger = structlog.get_logger()

@click.command()
@click.option('--database-url', envvar='DATABASE_URL', required=True)
@click.option('--alert-webhook', help='Webhook URL for alerts')
@click.option('--threshold-minutes', default=5, help='Heartbeat threshold (minutes)')
async def monitor_stuck_workers(database_url: str, alert_webhook: str, threshold_minutes: int):
    """Monitor TTS workers for stuck/dead workers"""
    engine = create_async_engine(database_url)

    async with AsyncSession(engine) as session:
        # Find workers with stale heartbeat
        threshold = datetime.utcnow() - timedelta(minutes=threshold_minutes)

        result = await session.execute("""
            SELECT
                worker_id,
                hostname,
                status,
                current_job_id,
                last_heartbeat,
                EXTRACT(EPOCH FROM (NOW() - last_heartbeat)) / 60 as minutes_since_heartbeat
            FROM tts_workers
            WHERE last_heartbeat < $1
              AND status != 'shutdown'
        """, threshold)

        stuck_workers = result.fetchall()

        if stuck_workers:
            logger.warning(
                "stuck_workers_detected",
                count=len(stuck_workers),
                threshold_minutes=threshold_minutes
            )

            for worker in stuck_workers:
                logger.warning(
                    "stuck_worker",
                    worker_id=worker["worker_id"],
                    hostname=worker["hostname"],
                    current_job=worker["current_job_id"],
                    minutes_since_heartbeat=worker["minutes_since_heartbeat"]
                )

                # Send alert
                if alert_webhook:
                    await send_alert(alert_webhook, worker)

                # Mark as error status
                await session.execute("""
                    UPDATE tts_workers
                    SET status = 'error'
                    WHERE worker_id = $1
                """, worker["worker_id"])

            await session.commit()

        else:
            logger.info("all_workers_healthy", threshold_minutes=threshold_minutes)


async def send_alert(webhook_url: str, worker: dict):
    """Send alert to webhook"""
    import aiohttp

    message = {
        "text": f"⚠️ TTS Worker Stuck",
        "attachments": [{
            "color": "danger",
            "fields": [
                {"title": "Worker ID", "value": worker["worker_id"], "short": True},
                {"title": "Hostname", "value": worker["hostname"], "short": True},
                {"title": "Job ID", "value": str(worker["current_job_id"]), "short": True},
                {"title": "Minutes Stuck", "value": f"{worker['minutes_since_heartbeat']:.1f}", "short": True}
            ]
        }]
    }

    async with aiohttp.ClientSession() as http:
        await http.post(webhook_url, json=message)


if __name__ == "__main__":
    asyncio.run(monitor_stuck_workers())
```

### Admin Dashboard Endpoints

```python
# backend/app/api/v1/admin/tts.py

@router.get("/tts/workers")
async def get_workers():
    """
    Get all TTS workers with health status.

    Returns:
        List of workers with metrics

    Example Response:
        {
            "active_workers": 3,
            "total_capacity_gb": 96,
            "used_capacity_gb": 21,
            "workers": [
                {
                    "worker_id": "worker-host1-abc123",
                    "hostname": "host1",
                    "status": "processing",
                    "uptime_seconds": 3600,
                    "current_job_id": 456,
                    "gpu_memory_used_gb": 7.2,
                    "gpu_memory_total_gb": 32.0,
                    "gpu_utilization_percent": 85.3,
                    "jobs_processed": 42,
                    "jobs_failed": 2,
                    "avg_processing_time_seconds": 58.3,
                    "failure_rate": 0.048
                }
            ]
        }
    """
    result = await db.fetch_all("""
        SELECT
            worker_id,
            hostname,
            status,
            started_at,
            last_heartbeat,
            current_job_id,
            gpu_memory_used_gb,
            gpu_memory_total_gb,
            gpu_utilization_percent,
            jobs_processed_total,
            jobs_failed_total,
            avg_processing_time_seconds,
            EXTRACT(EPOCH FROM (NOW() - started_at)) as uptime_seconds,
            EXTRACT(EPOCH FROM (NOW() - last_heartbeat)) as seconds_since_heartbeat
        FROM tts_workers
        WHERE status != 'shutdown'
        ORDER BY hostname, worker_id
    """)

    workers = []
    total_capacity = 0
    used_capacity = 0

    for row in result:
        failure_rate = (
            row["jobs_failed_total"] / row["jobs_processed_total"]
            if row["jobs_processed_total"] > 0
            else 0.0
        )

        workers.append({
            "worker_id": row["worker_id"],
            "hostname": row["hostname"],
            "status": row["status"],
            "uptime_seconds": row["uptime_seconds"],
            "seconds_since_heartbeat": row["seconds_since_heartbeat"],
            "current_job_id": row["current_job_id"],
            "gpu_memory_used_gb": row["gpu_memory_used_gb"],
            "gpu_memory_total_gb": row["gpu_memory_total_gb"],
            "gpu_utilization_percent": row["gpu_utilization_percent"],
            "jobs_processed": row["jobs_processed_total"],
            "jobs_failed": row["jobs_failed_total"],
            "avg_processing_time_seconds": row["avg_processing_time_seconds"],
            "failure_rate": failure_rate
        })

        total_capacity += row["gpu_memory_total_gb"] or 0
        used_capacity += row["gpu_memory_used_gb"] or 0

    return {
        "active_workers": len(workers),
        "total_capacity_gb": total_capacity,
        "used_capacity_gb": used_capacity,
        "workers": workers
    }


@router.get("/tts/metrics")
async def get_tts_metrics():
    """
    Get aggregated TTS metrics.

    Returns:
        System-wide TTS metrics

    Example Response:
        {
            "jobs_last_hour": 48,
            "jobs_last_24h": 892,
            "avg_processing_time_seconds": 58.3,
            "failure_rate": 0.02,
            "total_audio_minutes_generated": 1247.5,
            "queue_depth": {
                "pending": 15,
                "processing": 3,
                "completed_last_hour": 45
            }
        }
    """
    # Jobs last hour
    result = await db.fetch_one("""
        SELECT COUNT(*) as count
        FROM tts_jobs
        WHERE completed_at > NOW() - INTERVAL '1 hour'
    """)
    jobs_last_hour = result["count"]

    # Jobs last 24h
    result = await db.fetch_one("""
        SELECT COUNT(*) as count
        FROM tts_jobs
        WHERE completed_at > NOW() - INTERVAL '24 hours'
    """)
    jobs_last_24h = result["count"]

    # Avg processing time
    result = await db.fetch_one("""
        SELECT AVG(generation_time_seconds) as avg_time
        FROM tts_jobs
        WHERE status = 'completed'
          AND completed_at > NOW() - INTERVAL '24 hours'
    """)
    avg_processing_time = result["avg_time"] or 0

    # Failure rate
    result = await db.fetch_one("""
        SELECT
            COUNT(*) FILTER (WHERE status = 'failed') as failed,
            COUNT(*) as total
        FROM tts_jobs
        WHERE completed_at > NOW() - INTERVAL '24 hours'
    """)
    failure_rate = result["failed"] / result["total"] if result["total"] > 0 else 0

    # Queue depth
    result = await db.fetch_one("""
        SELECT
            COUNT(*) FILTER (WHERE status = 'pending') as pending,
            COUNT(*) FILTER (WHERE status = 'processing') as processing,
            COUNT(*) FILTER (WHERE status = 'completed' AND completed_at > NOW() - INTERVAL '1 hour') as completed_hour
        FROM tts_jobs
    """)

    return {
        "jobs_last_hour": jobs_last_hour,
        "jobs_last_24h": jobs_last_24h,
        "avg_processing_time_seconds": avg_processing_time,
        "failure_rate": failure_rate,
        "queue_depth": {
            "pending": result["pending"],
            "processing": result["processing"],
            "completed_last_hour": result["completed_hour"]
        }
    }
```

### Testing Requirements

**Unit Tests** (8 tests):
1. `test_worker_registration()` - Worker registers in DB
2. `test_heartbeat_updates()` - Heartbeat updates timestamp
3. `test_gpu_info_retrieval()` - GPU metrics collected
4. `test_stuck_worker_detection()` - Stale heartbeat detected
5. `test_worker_shutdown()` - Shutdown updates status
6. `test_job_metrics_update()` - Metrics updated after job
7. `test_get_workers_endpoint()` - Admin endpoint returns data
8. `test_get_metrics_endpoint()` - Metrics endpoint calculates correctly

**Integration Tests** (2 tests):
1. `test_worker_lifecycle()` - Register → heartbeat → shutdown
2. `test_multi_worker_monitoring()` - Multiple workers tracked

---

## Multiple Workers Setup

### Requirements

**Goals**:
1. Support 4 concurrent workers on RTX 5090 (32GB VRAM)
2. FOR UPDATE SKIP LOCKED prevents job conflicts
3. Manual start/stop of individual workers
4. Docker-compose scaling support
5. Workers independently poll and process jobs

**Use Cases**:
- **Development**: Single worker for testing
- **Production**: 4 workers for maximum throughput
- **Maintenance**: Stop workers for updates, restart individually

### Docker Compose Configuration

```yaml
# tts_service/docker-compose.yml
version: '3.8'

services:
  # API Server (no GPU, no model loading)
  tts-api:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: podforger-tts-api
    command: python -m tts_service.api_server
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/podforger
      - STORAGE_TYPE=local
      - OUTPUT_DIR=/output
    volumes:
      - ./output:/output
    networks:
      - podforger
    depends_on:
      - db

  # Worker 1 (GPU-enabled)
  tts-worker-1:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: podforger-tts-worker-1
    command: python -m tts_service.worker.tts_job_worker
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/podforger
      - STORAGE_TYPE=local
      - OUTPUT_DIR=/output
      - MODELS_DIR=/models/vibevoice-1.5b
      - VOICES_DIR=/voices
      - CUDA_VISIBLE_DEVICES=0  # Use first GPU
    volumes:
      - ./output:/output
      - ./models:/models
      - ./voices:/voices
    networks:
      - podforger
    depends_on:
      - db
      - tts-api
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  # Worker 2 (GPU-enabled)
  tts-worker-2:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: podforger-tts-worker-2
    command: python -m tts_service.worker.tts_job_worker
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/podforger
      - STORAGE_TYPE=local
      - OUTPUT_DIR=/output
      - MODELS_DIR=/models/vibevoice-1.5b
      - VOICES_DIR=/voices
      - CUDA_VISIBLE_DEVICES=0  # Same GPU (shared VRAM)
    volumes:
      - ./output:/output
      - ./models:/models
      - ./voices:/voices
    networks:
      - podforger
    depends_on:
      - db
      - tts-api
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  # Worker 3 (GPU-enabled)
  tts-worker-3:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: podforger-tts-worker-3
    command: python -m tts_service.worker.tts_job_worker
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/podforger
      - STORAGE_TYPE=local
      - OUTPUT_DIR=/output
      - MODELS_DIR=/models/vibevoice-1.5b
      - VOICES_DIR=/voices
      - CUDA_VISIBLE_DEVICES=0
    volumes:
      - ./output:/output
      - ./models:/models
      - ./voices:/voices
    networks:
      - podforger
    depends_on:
      - db
      - tts-api
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  # Worker 4 (GPU-enabled)
  tts-worker-4:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: podforger-tts-worker-4
    command: python -m tts_service.worker.tts_job_worker
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/podforger
      - STORAGE_TYPE=local
      - OUTPUT_DIR=/output
      - MODELS_DIR=/models/vibevoice-1.5b
      - VOICES_DIR=/voices
      - CUDA_VISIBLE_DEVICES=0
    volumes:
      - ./output:/output
      - ./models:/models
      - ./voices:/voices
    networks:
      - podforger
    depends_on:
      - db
      - tts-api
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

networks:
  podforger:
    external: true
```

### Manual Worker Management

```bash
# Start all workers
docker-compose up -d tts-worker-1 tts-worker-2 tts-worker-3 tts-worker-4

# Start single worker
docker-compose up -d tts-worker-1

# Stop single worker
docker-compose stop tts-worker-2

# Restart worker (e.g., after code update)
docker-compose restart tts-worker-3

# View worker logs
docker-compose logs -f tts-worker-1

# Check GPU usage
nvidia-smi

# Check worker status in database
docker-compose exec tts-api psql $DATABASE_URL -c "SELECT * FROM tts_workers;"
```

### FOR UPDATE SKIP LOCKED Explanation

```sql
-- WITHOUT FOR UPDATE SKIP LOCKED (WRONG - race conditions)
-- Worker 1 and Worker 2 could both read same job
SELECT * FROM tts_jobs WHERE status = 'pending' ORDER BY submitted_at LIMIT 1;
UPDATE tts_jobs SET status = 'processing' WHERE job_id = 123;
-- Problem: Both workers might update same job!

-- WITH FOR UPDATE SKIP LOCKED (CORRECT - no race conditions)
-- Worker 1 locks job 123
SELECT * FROM tts_jobs
WHERE status = 'pending'
ORDER BY submitted_at
LIMIT 1
FOR UPDATE SKIP LOCKED;  -- Locks row for this transaction

-- Worker 2 tries to claim job at same time
-- SKIP LOCKED means: if row locked, skip it and get next available row
-- Worker 2 gets job 124 instead
```

**How it works**:
1. Worker 1 starts transaction
2. Worker 1 executes SELECT ... FOR UPDATE SKIP LOCKED
3. Database locks row 123 for Worker 1's transaction
4. Worker 2 starts transaction (concurrently)
5. Worker 2 executes SELECT ... FOR UPDATE SKIP LOCKED
6. Database sees row 123 is locked → skips it → returns row 124
7. Worker 1 updates job 123 and commits
8. Worker 2 updates job 124 and commits
9. No conflicts, both workers process different jobs ✅

### GPU Memory Planning

```
RTX 5090: 32GB VRAM Total

Worker 1: 7GB (VibeVoice model)
Worker 2: 7GB (shared model in memory via OS caching)
Worker 3: 7GB
Worker 4: 7GB
---------
Total: 28GB used (4GB headroom for CUDA overhead)

Note: Workers share model weights in GPU memory via PyTorch's
internal caching, so actual usage may be <28GB.
```

### Scaling Strategies

```bash
# Strategy 1: Manual scaling (recommended for production)
# Start with 1 worker, add more as needed
docker-compose up -d tts-worker-1
# Monitor queue depth
# If queue growing, add worker 2
docker-compose up -d tts-worker-2

# Strategy 2: Dynamic scaling (future enhancement)
# Use docker-compose scale (requires service definition change)
docker-compose up -d --scale tts-worker=4

# Strategy 3: Kubernetes (future deployment)
# HorizontalPodAutoscaler based on queue depth
kubectl autoscale deployment tts-worker \
  --min=1 --max=4 \
  --cpu-percent=80
```

### Testing Requirements

**Unit Tests** (3 tests):
1. `test_for_update_skip_locked()` - Verify no race conditions
2. `test_worker_unique_ids()` - Each worker has unique ID
3. `test_concurrent_job_claiming()` - Multiple workers claim different jobs

**Integration Tests** (5 tests):
1. `test_two_workers_concurrent()` - 2 workers process 10 jobs
2. `test_four_workers_concurrent()` - 4 workers process 20 jobs
3. `test_worker_restart_during_processing()` - Worker crashes, job reassigned
4. `test_gpu_memory_usage_4_workers()` - Verify <32GB usage (requires GPU)
5. `test_queue_processed_faster_with_4_workers()` - 4x throughput vs 1 worker

---

## Database Migration Specification

### Migration File

```python
# alembic/versions/2025_11_09_ddf007_tts_phase2.py
"""DD-F007 TTS Phase 2: Quality & Operations

- Add progress_percent to tts_jobs
- Add priority to tts_jobs
- Add retry_count to tts_jobs
- Create tts_workers table

Revision ID: ddf007_phase2
Revises: ddf007_phase1
Create Date: 2025-11-09
"""
from alembic import op
import sqlalchemy as sa

revision = 'ddf007_phase2'
down_revision = 'ddf007_phase1'


def upgrade():
    """Apply Phase 2 schema changes"""

    # ===============================================
    # tts_jobs table modifications
    # ===============================================

    # Add progress_percent
    op.add_column('tts_jobs', sa.Column('progress_percent', sa.Integer(), nullable=False, server_default='0'))
    op.create_check_constraint('check_progress_percent', 'tts_jobs', 'progress_percent >= 0 AND progress_percent <= 100')

    # Add priority
    op.add_column('tts_jobs', sa.Column('priority', sa.Integer(), nullable=False, server_default='5'))
    op.create_check_constraint('check_priority', 'tts_jobs', 'priority >= 1 AND priority <= 10')

    # Add retry_count
    op.add_column('tts_jobs', sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'))
    op.create_check_constraint('check_retry_count', 'tts_jobs', 'retry_count >= 0 AND retry_count <= 3')

    # Add indexes for performance
    op.create_index(
        'idx_tts_jobs_status_progress',
        'tts_jobs',
        ['status', 'progress_percent'],
        postgresql_where=sa.text("status IN ('pending', 'processing')")
    )

    op.create_index(
        'idx_tts_jobs_priority_queue',
        'tts_jobs',
        ['status', 'priority', 'submitted_at'],
        postgresql_where=sa.text("status = 'pending'")
    )

    # ===============================================
    # tts_workers table creation
    # ===============================================

    op.create_table(
        'tts_workers',
        sa.Column('worker_id', sa.String(100), primary_key=True),
        sa.Column('hostname', sa.String(255), nullable=True),
        sa.Column('started_at', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('last_heartbeat', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()')),

        # Current state
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('current_job_id', sa.Integer(), nullable=True),

        # Resource usage
        sa.Column('gpu_memory_used_gb', sa.Float(), nullable=True),
        sa.Column('gpu_memory_total_gb', sa.Float(), nullable=True),
        sa.Column('gpu_utilization_percent', sa.Float(), nullable=True),
        sa.Column('cpu_percent', sa.Float(), nullable=True),

        # Performance metrics
        sa.Column('jobs_processed_total', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('jobs_failed_total', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('avg_processing_time_seconds', sa.Float(), nullable=True),

        # Configuration
        sa.Column('model_loaded', sa.String(50), nullable=True),
        sa.Column('provider_name', sa.String(50), nullable=True, server_default='vibevoice'),

        # Metadata
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()'))
    )

    # Add foreign key
    op.create_foreign_key('fk_workers_current_job', 'tts_workers', 'tts_jobs', ['current_job_id'], ['job_id'])

    # Add constraint
    op.create_check_constraint(
        'check_worker_status',
        'tts_workers',
        "status IN ('idle', 'processing', 'error', 'shutdown')"
    )

    # Add indexes
    op.create_index(
        'idx_workers_heartbeat',
        'tts_workers',
        ['last_heartbeat'],
        postgresql_where=sa.text("status != 'shutdown'")
    )

    op.create_index(
        'idx_workers_status',
        'tts_workers',
        ['status'],
        postgresql_where=sa.text("status IN ('idle', 'processing')")
    )


def downgrade():
    """Rollback Phase 2 schema changes"""

    # Drop tts_workers table
    op.drop_index('idx_workers_status', 'tts_workers')
    op.drop_index('idx_workers_heartbeat', 'tts_workers')
    op.drop_constraint('fk_workers_current_job', 'tts_workers')
    op.drop_constraint('check_worker_status', 'tts_workers')
    op.drop_table('tts_workers')

    # Drop tts_jobs modifications
    op.drop_index('idx_tts_jobs_priority_queue', 'tts_jobs')
    op.drop_index('idx_tts_jobs_status_progress', 'tts_jobs')

    op.drop_constraint('check_retry_count', 'tts_jobs')
    op.drop_column('tts_jobs', 'retry_count')

    op.drop_constraint('check_priority', 'tts_jobs')
    op.drop_column('tts_jobs', 'priority')

    op.drop_constraint('check_progress_percent', 'tts_jobs')
    op.drop_column('tts_jobs', 'progress_percent')
```

---

## Testing Requirements

### Unit Tests (42 tests)

**Progress Tracking** (8 tests):
- test_update_progress_saves_to_db()
- test_update_progress_skips_small_changes()
- test_update_progress_always_updates_100()
- test_calculate_generation_progress()
- test_process_segment_job_updates_progress()
- test_vibevoice_generate_with_progress_callback()
- test_get_job_status_returns_progress()
- test_get_job_status_estimates_completion()

**Audio Validation** (10 tests):
- test_audio_validator_valid_file()
- test_audio_validator_file_not_found()
- test_audio_validator_empty_file()
- test_audio_validator_corrupted_file()
- test_audio_validator_excessive_silence()
- test_audio_validator_clipping()
- test_audio_validator_wrong_sample_rate()
- test_process_job_retries_on_validation_failure()
- test_process_job_fails_after_max_retries()
- test_process_job_succeeds_on_retry()

**Priority Queue** (8 tests):
- test_priority_polling_order()
- test_priority_fifo_within_level()
- test_priority_from_context()
- test_priority_inheritance()
- test_priority_age_boost()
- test_queue_status_breakdown()
- test_priority_constraint()
- test_default_priority()

**Worker Monitoring** (8 tests):
- test_worker_registration()
- test_heartbeat_updates()
- test_gpu_info_retrieval()
- test_stuck_worker_detection()
- test_worker_shutdown()
- test_job_metrics_update()
- test_get_workers_endpoint()
- test_get_metrics_endpoint()

**Multi-Worker** (3 tests):
- test_for_update_skip_locked()
- test_worker_unique_ids()
- test_concurrent_job_claiming()

### Integration Tests (11 tests)

- test_progress_tracking_end_to_end()
- test_frontend_polling_pattern()
- test_validation_end_to_end()
- test_validation_with_real_audio_files()
- test_priority_queue_end_to_end()
- test_high_priority_jumps_queue()
- test_worker_lifecycle()
- test_multi_worker_monitoring()
- test_two_workers_concurrent()
- test_four_workers_concurrent()
- test_worker_restart_during_processing()

---

## Implementation Checklist

### Week 1: Progress & Validation

**Day 1-2: Progress Tracking**
- [ ] Create database migration (progress_percent column)
- [ ] Implement update_progress() method
- [ ] Update process_segment_job() with progress stages
- [ ] Add progress callback to VibeVoiceClient
- [ ] Implement GET /jobs/{id} endpoint with estimates
- [ ] Write 8 unit tests
- [ ] Write 2 integration tests

**Day 3-4: Audio Validation**
- [ ] Implement AudioValidator class
- [ ] Add validation checks (silence, clipping, integrity)
- [ ] Integrate validation into job processor
- [ ] Add retry_count column to database
- [ ] Implement auto-retry logic (max 3)
- [ ] Write 10 unit tests
- [ ] Write 2 integration tests

**Day 5: Priority Queue**
- [ ] Add priority column to database
- [ ] Update polling query with priority sort
- [ ] Implement JobPriority enum
- [ ] Add priority to episode generation API
- [ ] Implement priority inheritance for concatenation
- [ ] Write 8 unit tests
- [ ] Write 2 integration tests

### Week 2: Monitoring & Multi-Worker

**Day 1-2: Worker Monitoring**
- [ ] Create tts_workers table
- [ ] Implement worker registration
- [ ] Implement heartbeat mechanism
- [ ] Add GPU metrics collection (pynvml/nvidia-smi)
- [ ] Implement stuck worker detection script
- [ ] Write 8 unit tests
- [ ] Write 2 integration tests

**Day 3-4: Admin Dashboard**
- [ ] Implement GET /admin/tts/workers endpoint
- [ ] Implement GET /admin/tts/queue endpoint
- [ ] Implement GET /admin/tts/metrics endpoint
- [ ] Add worker health monitoring
- [ ] Create admin UI components (if applicable)
- [ ] Test dashboard endpoints

**Day 5: Multi-Worker Setup**
- [ ] Update docker-compose.yml with 4 workers
- [ ] Test FOR UPDATE SKIP LOCKED with 2 workers
- [ ] Test 4 workers on RTX 5090
- [ ] Verify GPU memory usage <32GB
- [ ] Document worker management procedures
- [ ] Write 3 unit tests
- [ ] Write 5 integration tests

### Final Steps

**Testing & Validation**
- [ ] Run full test suite (53+ tests)
- [ ] Verify 80%+ code coverage
- [ ] Load test with 100 jobs, 4 workers
- [ ] Validate priority queue behavior
- [ ] Test audio validation with bad files
- [ ] Monitor worker health during long runs

**Documentation**
- [ ] Update docs/db_datamodel.md
- [ ] Update CLAUDE.md with Phase 2 completion
- [ ] Document priority system
- [ ] Document worker monitoring procedures
- [ ] Create operational runbook

---

## Acceptance Criteria

### Functional Requirements

**✅ Progress Tracking**:
- Progress updates every 5-10 seconds during generation
- Frontend can poll progress without performance impact
- Estimated completion time calculated accurately
- Progress persists across worker restarts

**✅ Audio Validation**:
- Silent audio detected (>50% silence)
- Clipped audio detected (>1% clipping)
- Corrupted files fail validation
- Auto-retry on soft failures (max 3 attempts)
- Hard failures marked as failed immediately
- Validation results stored in error_details

**✅ Priority Queue**:
- High-priority jobs processed before low-priority
- FIFO within same priority level
- Priority inherited from segments to concatenation
- Age-based priority boost prevents starvation
- Admin can see queue breakdown by priority

**✅ Worker Monitoring**:
- Workers register on startup
- Heartbeat sent every 30 seconds
- GPU metrics collected and stored
- Stuck workers detected within 5 minutes
- Admin dashboard shows worker health
- Performance metrics tracked per worker

**✅ Multi-Worker Support**:
- 4 workers run concurrently on RTX 5090
- No job conflicts (FOR UPDATE SKIP LOCKED)
- Individual workers can be started/stopped
- GPU memory usage <32GB total
- 4x throughput vs single worker

### Technical Requirements

**✅ Database Schema**:
- Migration applies cleanly
- Constraints prevent invalid data
- Indexes optimize queries
- Rollback works correctly

**✅ Test Coverage**:
- 53+ tests passing
- 80%+ code coverage
- Unit and integration tests
- Edge cases covered

**✅ Code Quality**:
- Type hints on all functions
- Docstrings on public methods
- No TODO comments
- Linting passes (ruff, black, mypy)

**✅ Observability**:
- Structured logging throughout
- Metrics logged (progress, validation, GPU)
- Errors logged with context

**✅ Documentation**:
- db_datamodel.md updated
- CLAUDE.md updated
- Admin endpoints documented
- Operational runbook created

---

## References

### Design Documents
- `docs/design/DD-F007-TTS-Phase1-Core-Architecture.md` (prerequisite)
- `docs/design/DD-F007-TTS-Phase2-Quality-Operations.md` (this document)
- `docs/design/DD-F007-TTS-Phase3-Provider-Extensibility.md` (next phase)

### Database Documentation
- `docs/db_datamodel.md` - Complete schema reference

### Implementation Prompts
- `docs/prompts/DD-F007-TTS-Implementation.md`
- `docs/prompts/DD-F007-TTS-CodeReview.md`

### External Dependencies
- ffmpeg/ffprobe: Audio analysis
- nvidia-smi/pynvml: GPU metrics
- psutil: CPU metrics

---

**Document Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Ready for Implementation
**Estimated Effort**: 80 hours (2 weeks)
**Prerequisites**: Phase 1 complete
