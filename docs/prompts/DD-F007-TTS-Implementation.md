# DD-F007-TTS-Implementation.md

**TTS Service Enhancement - Implementation Prompt**

---

## Document Information

- **Document ID**: DD-F007-TTS-Implementation
- **Version**: 1.0
- **Last Updated**: 2025-11-08
- **Status**: Ready for Implementation
- **Implementation Order**: Sequential (Phase 1 → Phase 2 → Phase 3)
- **Related Documents**:
  - DD-F007-TTS-Phase1-Core-Architecture.md (2,462 lines)
  - DD-F007-TTS-Phase2-Quality-Operations.md (2,800+ lines)
  - DD-F007-TTS-Phase3-Provider-Extensibility.md (2,400+ lines)

---

## Overview

You are implementing a comprehensive TTS service enhancement across **3 sequential phases**:

1. **Phase 1: Core Architecture** (1-2 weeks)
   - Fix dual model loading bug (save 7GB VRAM)
   - Implement storage abstraction (Local/MinIO/S3)
   - Add job types (segment_generation vs episode_concatenation)
   - Add voice database storage
   - Create testing tool (scripts/test_tts.py)

2. **Phase 2: Quality & Operations** (2 weeks)
   - Implement progress tracking (0-100%)
   - Add audio validation with auto-retry
   - Build priority queue system (1-10 priorities)
   - Add worker monitoring (heartbeat, GPU metrics)
   - Enable multi-worker setup (4 workers on RTX 5090)

3. **Phase 3: Provider Extensibility** (1-2 weeks)
   - Create TTSProvider abstraction
   - Wrap VibeVoice as VibeVoiceProvider
   - Implement provider factory with caching
   - Add per-podcast provider configuration
   - Document future providers (ElevenLabs, OpenAI, Azure - design only)

**Total Timeline**: 4-6 weeks

**Test Requirements**:
- Phase 1: 45+ tests (35 unit, 10 integration)
- Phase 2: 53+ tests (42 unit, 11 integration)
- Phase 3: 35+ tests (30 unit, 5 integration)
- **Total**: 133+ tests with 80%+ coverage

---

## Prerequisites

Before starting implementation, ensure you have:

**Development Environment**:
- [x] Python 3.11+ with Poetry or pip
- [x] PostgreSQL 15+ database access
- [x] Docker and Docker Compose installed
- [x] NVIDIA GPU with CUDA support (RTX 5090 recommended)
- [x] 32GB+ VRAM available (for VibeVoice 7b model)
- [x] FFmpeg installed (for audio processing)

**Codebase Familiarity**:
- [x] Read `tts_service_enhancement.md` (source conversation)
- [x] Review `docs/db_datamodel.md` (database schema)
- [x] Understand `tts_service/vibevoice_client.py` (existing TTS client)
- [x] Review `tts_service/worker/tts_job_worker.py` (current worker)
- [x] Read `CLAUDE.md` (development standards, TDD requirements)

**Access**:
- [x] Database admin credentials (for Alembic migrations)
- [x] MinIO/S3 credentials (for storage testing)
- [x] Docker Compose file write access

**Knowledge**:
- [x] Python async/await programming
- [x] PostgreSQL and Alembic migrations
- [x] FastAPI framework basics
- [x] Docker containerization
- [x] pytest and TDD methodology

---

## Implementation Workflow

### Critical Rules (MUST FOLLOW)

**TDD Discipline (RED-GREEN-REFACTOR)**:
1. 🔴 **RED**: Write failing test first
2. 🟢 **GREEN**: Write minimal code to pass
3. 🔵 **REFACTOR**: Clean up while tests still pass
4. ❌ **NEVER**: Write implementation before tests
5. ❌ **NEVER**: Skip tests to make builds pass
6. ❌ **NEVER**: Leave TODO comments in production code

**Implementation Standards**:
- ✅ Complete all functionality (no partial implementations)
- ✅ 80%+ test coverage for all new code
- ✅ Type hints on all public functions
- ✅ Docstrings in Google style
- ✅ Update documentation after code changes

**Sequential Phase Execution**:
- ✅ Complete Phase 1 fully before starting Phase 2
- ✅ Complete Phase 2 fully before starting Phase 3
- ✅ Run full test suite after each phase
- ✅ Deploy and validate each phase in staging before production

---

## Phase 1: Core Architecture (1-2 weeks)

### Phase 1 Objectives

**Critical Fixes**:
- [x] Fix dual model loading bug (API server + worker both loading 7GB model)
- [x] Save 7GB VRAM (14GB → 7GB usage)

**Foundation Features**:
- [x] Storage abstraction layer (Local/MinIO/S3 via environment variable)
- [x] Job type architecture (segment_generation vs episode_concatenation)
- [x] Voice database storage (admin-only via API)
- [x] Testing tool for manual TTS validation

### Phase 1 Implementation Steps

#### Step 1.1: Fix Dual Model Loading Bug (1 day)

**Test First (RED)**:
```python
# tests/unit/test_api_server.py

@pytest.mark.asyncio
async def test_api_server_does_not_load_model():
    """API server should NOT load TTS model (worker does that)."""
    from api.api_server import app

    # Mock VibeVoiceClient to track initialization
    with patch('api.api_server.VibeVoiceClient') as mock_client:
        # Trigger startup event
        async with AsyncClient(app=app, base_url="http://test") as client:
            await client.get("/health")

        # Assert: VibeVoiceClient was NOT instantiated
        mock_client.assert_not_called()
```

**Implementation (GREEN)**:
1. Open `tts_service/api/api_server.py`
2. Find `@app.on_event("startup")` function
3. Remove VibeVoiceClient initialization
4. Keep ONLY database connection initialization
5. Run test → should pass

**Code Change**:
```python
# api_server.py - BEFORE
@app.on_event("startup")
async def startup():
    await initialize_tts_jobs_api()
    client = VibeVoiceClient(model_version="7b")  # ❌ REMOVE THIS
    client.load_model()  # ❌ REMOVE THIS

# api_server.py - AFTER
@app.on_event("startup")
async def startup():
    await initialize_tts_jobs_api()  # ✅ Database only
```

**Validation**:
```bash
# Before fix: 14GB VRAM usage
nvidia-smi  # Shows ~14GB used (API + worker both loading)

# After fix: 7GB VRAM usage
nvidia-smi  # Shows ~7GB used (worker only)
```

#### Step 1.2: Implement Storage Abstraction (2-3 days)

**Design Reference**: See DD-F007-TTS-Phase1-Core-Architecture.md, Section 3.2

**Test First (RED)**:
```python
# tests/unit/storage/test_storage_factory.py

def test_storage_factory_local():
    """Factory should create LocalStorageService for STORAGE_TYPE=local."""
    with patch.dict(os.environ, {"STORAGE_TYPE": "local"}):
        service = StorageFactory.create()
        assert isinstance(service, LocalStorageService)

def test_storage_factory_minio():
    """Factory should create MinIOStorageService for STORAGE_TYPE=minio."""
    with patch.dict(os.environ, {"STORAGE_TYPE": "minio"}):
        service = StorageFactory.create()
        assert isinstance(service, MinIOStorageService)

@pytest.mark.asyncio
async def test_local_storage_save():
    """LocalStorageService should copy file to storage directory."""
    service = LocalStorageService(base_dir="/tmp/test_storage")

    # Create test file
    test_file = "/tmp/input.wav"
    Path(test_file).write_text("test audio")

    # Save via storage service
    uri = await service.save(test_file, key="test/audio.wav")

    # Assert: File copied to storage directory
    assert uri == "file:///tmp/test_storage/test/audio.wav"
    assert Path("/tmp/test_storage/test/audio.wav").exists()
```

**Implementation Order**:
1. Create `tts_service/storage/base.py` with `StorageService` abstract class
2. Create `tts_service/storage/local.py` with `LocalStorageService`
3. Create `tts_service/storage/minio.py` with `MinIOStorageService` (stub for Phase 1)
4. Create `tts_service/storage/factory.py` with `StorageFactory`
5. Write 20+ unit tests covering all methods
6. Run tests → all pass

**Integration**:
```python
# Update tts_service/worker/tts_job_worker.py

from storage.factory import StorageFactory

class TTSJobWorker:
    def __init__(self):
        self.storage = StorageFactory.create()  # Auto-selects based on env

    async def process_job(self, job: TTSJob):
        # Generate audio locally
        local_path = f"/tmp/audio_{job.job_id}.wav"
        # ... generation code ...

        # Save to storage (local or MinIO)
        storage_uri = await self.storage.save(
            local_path,
            key=f"tts_output/{job.podcast_id}/segment_{job.segment_id}.wav"
        )

        # Update job with storage URI
        await self.update_job_audio_uri(job.job_id, storage_uri)
```

#### Step 1.3: Add Job Types (1-2 days)

**Database Migration First**:
```python
# backend/alembic/versions/2025_11_xx_tts_phase1_job_types.py

def upgrade():
    # Add job_type column
    op.add_column('tts_jobs',
        sa.Column('job_type', sa.String(50), nullable=False, server_default='segment_generation')
    )

    # Add episode_id column (nullable for segment jobs)
    op.add_column('tts_jobs',
        sa.Column('episode_id', sa.Integer, nullable=True)
    )
    op.create_foreign_key('fk_tts_jobs_episode', 'tts_jobs', 'episodes', ['episode_id'], ['episode_id'])

    # Make segment_id nullable (concatenation jobs have no segment)
    op.alter_column('tts_jobs', 'segment_id', nullable=True)

    # Add check constraint
    op.create_check_constraint(
        'check_job_type',
        'tts_jobs',
        "job_type IN ('segment_generation', 'episode_concatenation')"
    )
```

**Test Migration**:
```bash
# Apply migration
alembic upgrade head

# Verify columns added
psql -d podforger -c "\d tts_jobs" | grep job_type
psql -d podforger -c "\d tts_jobs" | grep episode_id

# Test rollback
alembic downgrade -1
alembic upgrade head
```

**Test Worker Logic (RED)**:
```python
# tests/unit/worker/test_job_types.py

@pytest.mark.asyncio
async def test_worker_handles_segment_generation():
    """Worker should generate single segment audio."""
    job = TTSJob(
        job_id=1,
        job_type="segment_generation",
        segment_id=10,
        text="Hello world",
        podcast_id=1
    )

    worker = TTSJobWorker()
    result = await worker.process_job(job)

    assert result.success
    assert result.output_path.endswith("segment_10.wav")

@pytest.mark.asyncio
async def test_worker_handles_episode_concatenation():
    """Worker should concatenate segments into episode."""
    job = TTSJob(
        job_id=2,
        job_type="episode_concatenation",
        episode_id=5,
        segment_id=None,  # No segment for concatenation
        podcast_id=1
    )

    worker = TTSJobWorker()
    result = await worker.process_job(job)

    assert result.success
    assert result.output_path.endswith("episode_5.wav")
    # Verify ffmpeg concat was called
```

**Implementation (GREEN)**:
```python
# tts_service/worker/tts_job_worker.py

async def process_job(self, job: TTSJob) -> JobResult:
    """Process TTS job based on job_type."""

    if job.job_type == "segment_generation":
        return await self._process_segment_generation(job)
    elif job.job_type == "episode_concatenation":
        return await self._process_episode_concatenation(job)
    else:
        raise ValueError(f"Unknown job_type: {job.job_type}")

async def _process_segment_generation(self, job: TTSJob) -> JobResult:
    """Generate audio for single segment."""
    # Existing logic (unchanged)
    pass

async def _process_episode_concatenation(self, job: TTSJob) -> JobResult:
    """Concatenate all segments for episode into final audio."""
    # 1. Fetch all completed segments for episode
    segments = await self.db.fetch(
        "SELECT audio_uri FROM episode_segments WHERE episode_id = $1 ORDER BY sequence_num",
        job.episode_id
    )

    # 2. Download all segment files (if using MinIO)
    local_paths = []
    for seg in segments:
        local_path = await self.storage.download(seg['audio_uri'])
        local_paths.append(local_path)

    # 3. Concatenate using ffmpeg with crossfades
    output_path = f"/tmp/episode_{job.episode_id}.wav"
    await self._concatenate_audio(local_paths, output_path, crossfade_ms=200)

    # 4. Upload to storage
    storage_uri = await self.storage.save(
        output_path,
        key=f"episodes/{job.episode_id}/final.wav"
    )

    return JobResult(success=True, output_path=storage_uri)
```

#### Step 1.4: Voice Database Storage (2 days)

**Test Admin API (RED)**:
```python
# tests/integration/api/test_admin_voices.py

@pytest.mark.asyncio
async def test_admin_upload_voice_sample(admin_client):
    """Admin can upload voice sample to database."""

    # Create test audio file
    audio_data = b"fake wav data"
    files = {"file": ("voice.wav", audio_data, "audio/wav")}

    response = await admin_client.post(
        "/api/v1/admin/casters-ref/1/voice-sample",
        files=files
    )

    assert response.status_code == 200
    data = response.json()
    assert data["has_voice_sample"] == True
    assert data["voice_sample_uri"].startswith("file://")

    # Verify in database
    row = await db.fetchrow("SELECT voice_sample, has_voice_sample FROM casters_ref WHERE id = 1")
    assert row["has_voice_sample"] == True
    assert row["voice_sample"] == audio_data

@pytest.mark.asyncio
async def test_admin_get_voice_sample(admin_client):
    """Admin can retrieve voice sample binary."""

    # Insert test voice
    audio_data = b"fake wav data"
    await db.execute(
        "UPDATE casters_ref SET voice_sample = $1, has_voice_sample = TRUE WHERE id = 1",
        audio_data
    )

    response = await admin_client.get("/api/v1/admin/casters-ref/1/voice-sample")

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"
    assert response.content == audio_data
```

**Implementation (GREEN)**:
```python
# backend/app/api/v1/admin/casters_ref.py

@router.post("/{caster_ref_id}/voice-sample")
async def upload_voice_sample(
    caster_ref_id: int,
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Upload voice sample for caster reference (admin only)."""

    # Validate file type
    if file.content_type not in ["audio/wav", "audio/mp3", "audio/ogg"]:
        raise HTTPException(400, "Invalid audio format")

    # Validate file size (max 10MB from config)
    max_size = await get_config_value("max_voice_sample_size_mb") * 1024 * 1024
    content = await file.read()
    if len(content) > max_size:
        raise HTTPException(400, f"File too large (max {max_size / 1024 / 1024}MB)")

    # Store in database
    await db.execute(
        """
        UPDATE casters_ref
        SET voice_sample = $1,
            has_voice_sample = TRUE,
            voice_sample_uri = $2,
            updated_at = NOW()
        WHERE id = $3
        """,
        content,
        f"file:///casters_ref/{caster_ref_id}/voice_sample.{file.filename.split('.')[-1]}",
        caster_ref_id
    )

    return {"message": "Voice sample uploaded", "has_voice_sample": True}

@router.get("/{caster_ref_id}/voice-sample")
async def get_voice_sample(
    caster_ref_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Download voice sample binary (admin only)."""

    row = await db.fetchrow(
        "SELECT voice_sample FROM casters_ref WHERE id = $1 AND has_voice_sample = TRUE",
        caster_ref_id
    )

    if not row or not row["voice_sample"]:
        raise HTTPException(404, "Voice sample not found")

    return Response(
        content=row["voice_sample"],
        media_type="audio/wav"
    )
```

#### Step 1.5: Testing Tool (1 day)

**Test CLI Tool (RED)**:
```python
# tests/unit/scripts/test_test_tts.py

def test_cli_list_voices(runner):
    """CLI should list available voices from database."""
    result = runner.invoke(test_tts_cli, ["list-voices"])

    assert result.exit_code == 0
    assert "Alex - Male American" in result.output
    assert "Sarah - Female British" in result.output

def test_cli_generate_audio(runner):
    """CLI should generate audio and save to file."""
    result = runner.invoke(test_tts_cli, [
        "generate",
        "--voice-id", "1",
        "--text", "Hello world",
        "--output", "/tmp/test_output.wav"
    ])

    assert result.exit_code == 0
    assert Path("/tmp/test_output.wav").exists()
    assert "Generation complete" in result.output

def test_cli_test_storage(runner):
    """CLI should test storage upload/download."""
    result = runner.invoke(test_tts_cli, ["test-storage"])

    assert result.exit_code == 0
    assert "Upload: SUCCESS" in result.output
    assert "Download: SUCCESS" in result.output
```

**Implementation (GREEN)**:
```python
# scripts/test_tts.py

import click
from tts_service.providers.vibevoice import VibeVoiceProvider
from tts_service.storage.factory import StorageFactory

@click.group()
def cli():
    """TTS testing tool."""
    pass

@cli.command()
def list_voices():
    """List available voices from database."""
    # Implementation
    pass

@cli.command()
@click.option("--voice-id", required=True)
@click.option("--text", required=True)
@click.option("--output", required=True)
def generate(voice_id, text, output):
    """Generate audio from text."""
    # Implementation
    pass

@cli.command()
def test_storage():
    """Test storage upload/download."""
    # Implementation
    pass

if __name__ == "__main__":
    cli()
```

### Phase 1 Completion Checklist

**Before Moving to Phase 2**:
- [ ] All 45+ Phase 1 tests pass
- [ ] VRAM usage reduced to 7GB (down from 14GB)
- [ ] Storage abstraction works for Local and MinIO
- [ ] Job types (segment_generation + episode_concatenation) working
- [ ] Voice samples upload via admin API
- [ ] Testing tool (scripts/test_tts.py) functional
- [ ] Alembic migration applied successfully
- [ ] docs/db_datamodel.md updated
- [ ] Code review passed (see DD-F007-TTS-CodeReview.md)
- [ ] Deployed to staging and validated

---

## Phase 2: Quality & Operations (2 weeks)

### Phase 2 Objectives

**Production Quality**:
- [x] Progress tracking (0-100% with 5% threshold)
- [x] Audio validation (8 checks + auto-retry max 3 times)
- [x] Priority queue (1-10 levels with age-based boost)
- [x] Worker monitoring (heartbeat, GPU metrics, stuck detection)
- [x] Multi-worker setup (4 workers on RTX 5090)

### Phase 2 Implementation Steps

#### Step 2.1: Progress Tracking (1-2 days)

**Design Reference**: See DD-F007-TTS-Phase2-Quality-Operations.md, Section 3.1

**Database Migration**:
```python
# backend/alembic/versions/2025_11_xx_tts_phase2_progress.py

def upgrade():
    op.add_column('tts_jobs',
        sa.Column('progress_percent', sa.Integer, nullable=False, server_default='0')
    )

    op.create_check_constraint(
        'check_progress_percent',
        'tts_jobs',
        'progress_percent >= 0 AND progress_percent <= 100'
    )
```

**Test (RED)**:
```python
# tests/unit/worker/test_progress_tracking.py

@pytest.mark.asyncio
async def test_progress_updates_during_generation():
    """Worker should update progress during TTS generation."""

    # Mock VibeVoiceClient with progress callback
    progress_updates = []

    async def track_progress(percent):
        progress_updates.append(percent)

    worker = TTSJobWorker()
    await worker.process_job(job, progress_callback=track_progress)

    # Assert: Progress went from 0 → 100
    assert 0 in progress_updates
    assert 100 in progress_updates
    assert all(0 <= p <= 100 for p in progress_updates)

@pytest.mark.asyncio
async def test_progress_threshold_reduces_db_writes():
    """Progress updates should only write to DB when change >= 5%."""

    # Track DB writes
    db_writes = []

    def mock_update(job_id, percent):
        db_writes.append(percent)

    worker = TTSJobWorker()
    worker.update_progress = mock_update

    # Simulate progress: 0, 2, 5, 7, 10, ...
    for p in [0, 2, 5, 7, 10, 12, 15, 18, 20]:
        await worker._maybe_update_progress(1, p)

    # Assert: Only wrote 0, 5, 10, 15, 20 (5% threshold)
    assert db_writes == [0, 5, 10, 15, 20]
```

**Implementation (GREEN)**: Follow DD-F007-TTS-Phase2, Section 5.1

#### Step 2.2: Audio Validation (2 days)

**Test (RED)**:
```python
# tests/unit/validation/test_audio_validator.py

@pytest.mark.asyncio
async def test_validator_detects_silence():
    """Validator should fail if >50% silence."""

    # Create audio file with 60% silence
    audio_path = create_test_audio(silence_percent=60)

    validator = AudioValidator()
    result = await validator.validate(audio_path)

    assert result.is_valid == False
    assert "excessive silence" in result.error_message.lower()

@pytest.mark.asyncio
async def test_validator_detects_clipping():
    """Validator should fail if >1% clipping."""

    # Create audio with 5% clipping
    audio_path = create_test_audio(clipping_percent=5)

    validator = AudioValidator()
    result = await validator.validate(audio_path)

    assert result.is_valid == False
    assert "clipping" in result.error_message.lower()

@pytest.mark.asyncio
async def test_auto_retry_on_validation_failure():
    """Worker should retry generation if validation fails (max 3 times)."""

    worker = TTSJobWorker()

    # Mock: First 2 attempts fail validation, 3rd succeeds
    with patch.object(worker, '_generate_audio') as mock_gen:
        mock_gen.side_effect = [
            AudioValidationError("silence detected"),  # Attempt 1
            AudioValidationError("clipping detected"),  # Attempt 2
            "valid_audio.wav"  # Attempt 3
        ]

        result = await worker.process_job(job)

    assert result.success == True
    assert result.retry_count == 2  # Retried twice
    assert mock_gen.call_count == 3
```

**Implementation (GREEN)**: Follow DD-F007-TTS-Phase2, Section 5.2

#### Step 2.3: Priority Queue (1-2 days)

**Test (RED)**:
```python
# tests/unit/worker/test_priority_queue.py

@pytest.mark.asyncio
async def test_worker_processes_high_priority_first():
    """Worker should process priority 1 before priority 10."""

    # Insert jobs with different priorities
    await db.execute("INSERT INTO tts_jobs (priority, text) VALUES (10, 'low')")
    await db.execute("INSERT INTO tts_jobs (priority, text) VALUES (1, 'high')")
    await db.execute("INSERT INTO tts_jobs (priority, text) VALUES (5, 'medium')")

    worker = TTSJobWorker()

    # Process 3 jobs
    job1 = await worker.poll_next_job()
    job2 = await worker.poll_next_job()
    job3 = await worker.poll_next_job()

    # Assert: Processed in priority order (1, 5, 10)
    assert job1.priority == 1
    assert job2.priority == 5
    assert job3.priority == 10

@pytest.mark.asyncio
async def test_age_based_priority_boost():
    """Old pending jobs should get priority boost to prevent starvation."""

    # Insert old low-priority job
    await db.execute("""
        INSERT INTO tts_jobs (priority, submitted_at, text)
        VALUES (10, NOW() - INTERVAL '2 hours', 'old job')
    """)

    # Insert new high-priority job
    await db.execute("""
        INSERT INTO tts_jobs (priority, submitted_at, text)
        VALUES (1, NOW(), 'new job')
    """)

    # Mock: Age boost formula (priority - age_hours / 2)
    # Old job: 10 - 2/2 = 9 (boosted)
    # New job: 1 - 0/2 = 1 (unchanged)

    worker = TTSJobWorker()
    job = await worker.poll_next_job()

    # Assert: New high-priority job still processed first
    assert "new job" in job.text
```

**Implementation (GREEN)**: Follow DD-F007-TTS-Phase2, Section 5.3

#### Step 2.4: Worker Monitoring (2-3 days)

**Test (RED)**:
```python
# tests/unit/worker/test_worker_monitoring.py

@pytest.mark.asyncio
async def test_worker_sends_heartbeat():
    """Worker should update heartbeat every 30 seconds."""

    worker = TTSJobWorker(worker_id="worker_1")

    # Start heartbeat task
    task = asyncio.create_task(worker.heartbeat_loop())

    # Wait 1 minute
    await asyncio.sleep(61)

    # Check database
    row = await db.fetchrow("SELECT last_heartbeat FROM tts_workers WHERE worker_id = 'worker_1'")

    # Assert: Heartbeat updated within last 30 seconds
    assert (datetime.now() - row['last_heartbeat']).seconds < 30

    task.cancel()

@pytest.mark.asyncio
async def test_stuck_worker_detection():
    """Monitoring should detect worker stuck on job > 5 minutes."""

    # Insert worker with old heartbeat
    await db.execute("""
        INSERT INTO tts_workers (worker_id, last_heartbeat, current_job_id, status)
        VALUES ('worker_2', NOW() - INTERVAL '10 minutes', 123, 'processing')
    """)

    monitor = WorkerMonitor()
    stuck_workers = await monitor.detect_stuck_workers()

    assert len(stuck_workers) == 1
    assert stuck_workers[0]['worker_id'] == 'worker_2'
    assert stuck_workers[0]['current_job_id'] == 123
```

**Implementation (GREEN)**: Follow DD-F007-TTS-Phase2, Section 5.4

#### Step 2.5: Multi-Worker Setup (1 day)

**Docker Compose Update**:
```yaml
# docker-compose.yml

services:
  tts-worker-1:
    build: ./tts_service
    command: python -m worker.tts_job_worker
    environment:
      - WORKER_ID=worker_1
      - GPU_DEVICE=0
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  tts-worker-2:
    build: ./tts_service
    command: python -m worker.tts_job_worker
    environment:
      - WORKER_ID=worker_2
      - GPU_DEVICE=0
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  # worker-3 and worker-4 (same pattern)
```

**Test**:
```bash
# Start 4 workers
docker-compose up -d tts-worker-1 tts-worker-2 tts-worker-3 tts-worker-4

# Verify all workers registered
psql -d podforger -c "SELECT worker_id, status FROM tts_workers;"
# Should show: worker_1, worker_2, worker_3, worker_4 all 'idle'

# Submit 4 jobs
for i in {1..4}; do
    curl -X POST http://localhost:8000/api/v1/tts/jobs -d '{"text": "Test '$i'"}'
done

# Verify all workers processing
psql -d podforger -c "SELECT worker_id, status FROM tts_workers;"
# Should show all 'processing'

# Check VRAM usage (should be ~7GB, not 28GB)
nvidia-smi
```

### Phase 2 Completion Checklist

**Before Moving to Phase 3**:
- [ ] All 53+ Phase 2 tests pass
- [ ] Progress tracking working (0-100% updates)
- [ ] Audio validation catches bad audio (silence, clipping, corruption)
- [ ] Auto-retry working (max 3 attempts)
- [ ] Priority queue processes high-priority jobs first
- [ ] Worker monitoring heartbeat functional
- [ ] Stuck worker detection working
- [ ] 4 workers running concurrently on RTX 5090
- [ ] VRAM usage stable at ~7GB (not 28GB)
- [ ] Alembic migrations applied
- [ ] Documentation updated
- [ ] Code review passed
- [ ] Deployed to staging and validated

---

## Phase 3: Provider Extensibility (1-2 weeks)

### Phase 3 Objectives

**Provider Abstraction**:
- [x] TTSProvider base class with complete interface
- [x] VibeVoiceProvider wrapping existing client
- [x] Provider factory with caching
- [x] Per-podcast provider configuration
- [x] Future provider designs documented (no implementation)

### Phase 3 Implementation Steps

#### Step 3.1: Provider Abstraction (2 days)

**Design Reference**: See DD-F007-TTS-Phase3-Provider-Extensibility.md, Section 3.1

**Test (RED)**:
```python
# tests/unit/providers/test_base.py

def test_tts_provider_abstract():
    """TTSProvider should be abstract (cannot instantiate)."""

    with pytest.raises(TypeError):
        provider = TTSProvider(config={})

def test_tts_provider_requires_all_methods():
    """Subclass must implement all abstract methods."""

    class IncompleteProvider(TTSProvider):
        # Missing generate() method
        async def initialize(self): pass

    with pytest.raises(TypeError):
        provider = IncompleteProvider(config={})
```

**Implementation (GREEN)**:
- Create `tts_service/providers/base.py`
- Implement `TTSProvider`, `TTSCapability`, `VoiceMetadata`, etc.
- Follow DD-F007-TTS-Phase3, Section 3.1.1

#### Step 3.2: VibeVoiceProvider (2-3 days)

**Test (RED)**:
```python
# tests/unit/providers/test_vibevoice_provider.py

@pytest.mark.asyncio
async def test_vibevoice_provider_initialize():
    """VibeVoiceProvider should load model on initialize()."""

    provider = VibeVoiceProvider(config={"model_version": "7b"})

    await provider.initialize()

    assert provider.is_initialized() == True
    assert provider.client is not None

@pytest.mark.asyncio
async def test_vibevoice_provider_generate():
    """Provider should generate audio using VibeVoiceClient."""

    provider = VibeVoiceProvider(config={"model_version": "7b"})
    await provider.initialize()

    request = TTSGenerationRequest(
        text="Hello world",
        voice_id="1",
        output_path="/tmp/test.wav"
    )

    result = await provider.generate(request)

    assert result.success == True
    assert Path("/tmp/test.wav").exists()
```

**Implementation (GREEN)**: Follow DD-F007-TTS-Phase3, Section 3.2

#### Step 3.3: Provider Factory (1-2 days)

**Test (RED)**:
```python
# tests/unit/providers/test_factory.py

@pytest.mark.asyncio
async def test_factory_creates_vibevoice_provider():
    """Factory should create VibeVoiceProvider for 'vibevoice'."""

    provider = await ProviderFactory.create_provider("vibevoice")

    assert isinstance(provider, VibeVoiceProvider)
    assert provider.is_initialized()

@pytest.mark.asyncio
async def test_factory_caching():
    """Factory should return same instance for same config."""

    provider1 = await ProviderFactory.create_provider("vibevoice", config={"model_version": "7b"})
    provider2 = await ProviderFactory.create_provider("vibevoice", config={"model_version": "7b"})

    # Same instance (cached)
    assert provider1 is provider2

@pytest.mark.asyncio
async def test_factory_for_podcast():
    """Factory should create provider based on podcast config."""

    # Insert podcast with provider config
    await db.execute("""
        INSERT INTO podcasts (podcast_id, tts_provider, tts_model_version, tts_provider_config)
        VALUES (123, 'vibevoice', '7b', '{}'::jsonb)
    """)

    provider = await ProviderFactory.create_provider_for_podcast(123)

    assert isinstance(provider, VibeVoiceProvider)
```

**Implementation (GREEN)**: Follow DD-F007-TTS-Phase3, Section 3.3

#### Step 3.4: Worker Integration (1 day)

**Test (RED)**:
```python
# tests/integration/worker/test_worker_with_providers.py

@pytest.mark.asyncio
async def test_worker_uses_provider_factory():
    """Worker should use ProviderFactory instead of direct VibeVoiceClient."""

    # Insert job with podcast_id
    job = await create_test_job(podcast_id=123)

    worker = TTSJobWorker()

    with patch('tts_service.providers.factory.ProviderFactory.create_provider_for_podcast') as mock:
        mock.return_value = MagicMock(spec=TTSProvider)

        await worker.process_job(job)

    # Assert: Factory called with podcast_id
    mock.assert_called_once_with(podcast_id=123, use_cache=True)
```

**Implementation (GREEN)**:
```python
# tts_service/worker/tts_job_worker.py

from providers.factory import ProviderFactory

async def process_job(self, job: TTSJob):
    """Process job using podcast's configured provider."""

    # Get provider for podcast (cached)
    provider = await ProviderFactory.create_provider_for_podcast(
        podcast_id=job.podcast_id,
        use_cache=True
    )

    # Create generation request
    request = TTSGenerationRequest(
        text=job.text,
        voice_id=str(job.caster_id),
        output_path=job.output_path
    )

    # Generate
    result = await provider.generate(request, progress_callback=self._progress_callback)

    # Handle result (unchanged)
```

### Phase 3 Completion Checklist

**Before Production Deployment**:
- [ ] All 35+ Phase 3 tests pass
- [ ] TTSProvider interface complete
- [ ] VibeVoiceProvider wraps existing client
- [ ] Provider factory creates and caches providers
- [ ] Worker uses ProviderFactory (backward compatible)
- [ ] All existing podcasts still use vibevoice (default)
- [ ] VRAM usage unchanged (still ~7GB)
- [ ] Future providers documented (ElevenLabs, OpenAI, Azure)
- [ ] Database migration applied
- [ ] Documentation updated
- [ ] Code review passed
- [ ] Deployed to staging and validated

---

## Final Validation

### Full Test Suite

```bash
# Run all tests across all 3 phases
pytest tests/ -v --cov=tts_service --cov-report=html --cov-report=term-missing

# Expected results:
# - Total tests: 133+
# - Coverage: 80%+
# - No failures
# - No skipped tests
```

### Production Checklist

**Infrastructure**:
- [ ] PostgreSQL 15+ with all migrations applied
- [ ] MinIO or S3 configured (STORAGE_TYPE environment variable)
- [ ] Docker Compose with 4 workers configured
- [ ] NVIDIA GPU with 32GB VRAM (RTX 5090)
- [ ] FFmpeg installed

**Configuration**:
- [ ] All environment variables set (.env file)
- [ ] Storage credentials configured
- [ ] Database connection string correct
- [ ] Worker IDs unique (worker_1, worker_2, worker_3, worker_4)

**Monitoring**:
- [ ] Worker heartbeat monitoring enabled
- [ ] GPU metrics collection working (nvidia-smi)
- [ ] Job queue length dashboard
- [ ] Audio validation failure alerts

**Documentation**:
- [ ] docs/db_datamodel.md updated with all schema changes
- [ ] CLAUDE.md updated with new architecture
- [ ] Admin runbook created for operational tasks
- [ ] Rollback procedures documented

---

## Common Pitfalls

### ❌ Don't Do This

**Writing Implementation Before Tests**:
```python
# WRONG: Code first, tests later
def generate_audio(text):
    # ... implementation ...
    pass

# Then writing tests
def test_generate_audio():
    # ... tests ...
```

**Skipping Tests to Make Builds Pass**:
```python
# WRONG: Disabling failing tests
@pytest.mark.skip("TODO: fix later")
def test_audio_validation():
    pass
```

**Incomplete Implementations**:
```python
# WRONG: TODO comments in production code
def concatenate_audio(segments):
    # TODO: Implement crossfade logic
    raise NotImplementedError()
```

**Breaking Backward Compatibility**:
```python
# WRONG: Changing API without migration
# Old: job.segment_id (NOT NULL)
# New: job.segment_id (nullable) but old code crashes
```

### ✅ Do This Instead

**TDD Discipline**:
```python
# ✅ RIGHT: Test first (RED)
def test_generate_audio_creates_file():
    result = generate_audio("Hello")
    assert Path(result).exists()

# Then implementation (GREEN)
def generate_audio(text):
    # Minimal code to pass test
    output = "/tmp/audio.wav"
    # ... generation logic ...
    return output
```

**Fix Root Cause**:
```python
# ✅ RIGHT: Investigate and fix failing tests
def test_audio_validation():
    # Add proper test setup
    audio_path = create_valid_test_audio()
    result = validate_audio(audio_path)
    assert result.is_valid == True
```

**Complete Features**:
```python
# ✅ RIGHT: Full implementation
def concatenate_audio(segments, crossfade_ms=200):
    """Concatenate audio segments with crossfade."""
    # ... complete ffmpeg implementation ...
    return output_path
```

**Backward Compatibility**:
```python
# ✅ RIGHT: Migration with defaults + code handles both cases
# Migration: ALTER COLUMN segment_id DROP NOT NULL
# Code:
if job.segment_id is not None:
    # Segment generation
else:
    # Episode concatenation
```

---

## References

**Design Documents**:
- `DD-F007-TTS-Phase1-Core-Architecture.md` - Phase 1 specifications (2,462 lines)
- `DD-F007-TTS-Phase2-Quality-Operations.md` - Phase 2 specifications (2,800+ lines)
- `DD-F007-TTS-Phase3-Provider-Extensibility.md` - Phase 3 specifications (2,400+ lines)

**Codebase Documentation**:
- `docs/db_datamodel.md` - Database schema reference
- `CLAUDE.md` - Development standards and TDD requirements
- `tts_service_enhancement.md` - Source conversation with requirements

**Code Review**:
- `DD-F007-TTS-CodeReview.md` - Code review checklist and standards

**Templates**:
- `docs/prompts/template/DD-XX-Implementation-Prompt-Template.md` - This template

---

**Implementation Status**: Ready to Begin
**Next Action**: Start Phase 1, Step 1.1 (Fix Dual Model Loading Bug)
**Remember**: RED → GREEN → REFACTOR, always!
