# TTS Service Enhancement (DD-F007) Code Review Report

**Document ID**: DD-F007-CodeReview-001
**Review Date**: 2025-11-08
**Reviewer**: AI Code Review Agent
**Status**: ❌ **BLOCKED - Critical Issues Found**
**Recommendation**: **Requires fixes before production deployment**

---

## Executive Summary

This code review evaluates the TTS Service Enhancement implementation across **Phases 1-3** (DD-F007). The review covers:
- Phase 1: Core Architecture (Storage, VibeVoice, Job Types)
- Phase 2: Quality & Operations (Progress, Validation, Priority Queue, Worker Monitoring)
- Phase 3: Provider Extensibility (TTSProvider abstraction, Factory pattern)

### Overall Assessment

**Code Quality**: ✅ Good (clean architecture, type hints, docstrings)
**Test Coverage**: ⚠️ Unknown (pytest not available, cannot verify 80%+ target)
**Security**: ✅ Passed (no hardcoded secrets found)
**Performance**: ⚠️ Cannot verify (no GPU access to test VRAM usage)
**Completeness**: ❌ **Failed (critical features missing)**

### Critical Blockers (5)

1. ❌ **BLOCKER**: Missing database migrations for Phase 2 (tts_workers table, priority column)
2. ❌ **BLOCKER**: Missing database migrations for Phase 3 (tts_provider columns in podcasts)
3. ❌ **BLOCKER**: Priority queue system not implemented
4. ❌ **BLOCKER**: Worker monitoring system not implemented (no heartbeat, no registration)
5. ❌ **BLOCKER**: Test coverage cannot be verified (pytest not installed)

### High Priority Issues (4)

1. ⚠️ Auto-retry logic incomplete (validation failures don't trigger retry)
2. ⚠️ Provider factory not integrated with worker
3. ⚠️ Episode concatenation job type missing
4. ⚠️ VRAM optimization not verified (cannot confirm 7GB target)

---

## Table of Contents

1. [Phase 1 Review: Core Architecture](#phase-1-review-core-architecture)
2. [Phase 2 Review: Quality & Operations](#phase-2-review-quality--operations)
3. [Phase 3 Review: Provider Extensibility](#phase-3-review-provider-extensibility)
4. [Critical Blockers (Detailed)](#critical-blockers-detailed)
5. [High Priority Issues (Detailed)](#high-priority-issues-detailed)
6. [Recommendations](#recommendations)
7. [Required Actions](#required-actions)
8. [Acceptance Criteria](#acceptance-criteria)
9. [Verification Commands](#verification-commands)

---

## Phase 1 Review: Core Architecture

### ✅ Approvals

#### 1. Storage Abstraction Layer
**Status**: ✅ Well implemented
**Files**:
- `tts_service/storage/storage_service.py` (lines 1-102)
- `tts_service/storage/local_storage.py` (lines 1-91)
- `tts_service/storage/s3_storage.py` (lines 1-100+)
- `tts_service/storage/storage_factory.py`

**Strengths**:
- Clean abstract base class with proper async methods
- LocalStorageService fully functional with good error handling
- S3StorageService includes aioboto3 integration
- Factory pattern for storage instantiation
- Proper exception hierarchy (`StorageError`)

**Code Quality**:
```python
# Good: Clean interface definition
class StorageService(ABC):
    @abstractmethod
    async def save(self, local_path: str, key: str) -> str:
        """Save file from local path to storage backend."""
        pass

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Check if file exists in storage."""
        pass
```

**Tests**: `tests/unit/storage/test_local_storage.py` (160 lines, 9 tests)
✅ Comprehensive coverage of local storage operations

---

#### 2. VibeVoice Client Implementation
**Status**: ✅ Well implemented
**File**: `tts_service/core/vibevoice_client.py` (lines 1-150+)

**Strengths**:
- Proper GPU detection and CUDA optimization
- Flash Attention support with fallback to SDPA
- Good error handling and logging
- Voice file scanning from directory
- Async model loading with `asyncio.to_thread()`

**Example**:
```python
# Good: Flash Attention detection with fallback
if self.device == "cuda":
    try:
        import flash_attn
        attn_impl = "flash_attention_2"
        logger.info("flash_attention_available")
    except ImportError:
        attn_impl = "sdpa"  # Fallback
        logger.warning("flash_attention_unavailable")
```

**Tests**: `tests/unit/test_vibevoice_client.py` (100+ lines)
✅ Mock-based tests for initialization and generation

---

### ❌ Issues Found

#### ISSUE 1.1: Episode Concatenation Not Implemented
**Severity**: Medium
**Phase 1 Requirement**: "Job type architecture (segment + concatenation)"

**Problem**: No concatenation job type found in implementation

**Evidence**:
- `docs/db_datamodel.md:450-511` shows `tts_jobs` table
- Status constraint: `status IN ('pending', 'processing', 'completed', 'failed')`
- ❌ No 'concatenation' status or job_type field

**Expected** (from DD-F007-Phase1.md:841-1314):
```sql
ALTER TABLE tts_jobs ADD COLUMN job_type VARCHAR(50) DEFAULT 'segment_generation';
ALTER TABLE tts_jobs ADD COLUMN episode_id INTEGER REFERENCES episodes(episode_id);
ALTER TABLE tts_jobs ALTER COLUMN segment_id DROP NOT NULL;
```

**Impact**: Cannot assemble multi-segment episodes automatically

**Required Action**:
1. Create migration to add job_type, episode_id columns
2. Implement AudioConcatenator class (spec: DD-F007-Phase1.md:996-1142)
3. Implement auto-concatenation logic (spec: DD-F007-Phase1.md:935-991)
4. Update worker to handle both job types

---

#### ISSUE 1.2: VRAM Optimization Not Verified
**Severity**: High
**Phase 1 Requirement**: "VRAM usage reduced from 14GB → 7GB"

**Problem**: Cannot verify VRAM usage without GPU access

**Evidence**:
- `tts_service/core/vibevoice_client.py:115-118` logs memory
- No GPU available in review environment
- No benchmarks or VRAM measurements provided

**Required Verification**:
```bash
# Must run on GPU system
nvidia-smi --query-gpu=memory.used --format=csv,noheader
# Expected: ~7GB (not 14GB)
```

**Action**: Defer to staging/production validation with GPU hardware

---

## Phase 2 Review: Quality & Operations

### ✅ Approvals

#### 1. Progress Tracking
**Status**: ✅ Correctly implemented
**File**: `tts_service/worker/progress_tracker.py` (lines 1-77)

**Strengths**:
- 5% threshold correctly reduces DB writes
- Always updates at 0% and 100%
- Clean separation of concerns
- Good logging

**Code Review**:
```python
# Good: Threshold logic
should_update = (
    percent == 0 or
    percent == 100 or
    abs(percent - last) >= self.threshold
)
```

✅ Meets Phase 2 spec (DD-F007-Phase2.md:199-223)

---

#### 2. Audio Validation
**Status**: ✅ Well implemented
**File**: `tts_service/worker/audio_validator.py` (lines 1-149)

**Strengths**:
- Validates file existence, size, duration
- Uses ffprobe for audio metadata
- Detects excessive silence (>50%)
- Returns structured ValidationResult

**Code Review**:
```python
# Good: Comprehensive validation
if size == 0:
    return ValidationResult(False, "Audio file is empty")

duration = await self._get_duration(audio_path)
if duration <= 0:
    return ValidationResult(False, "Audio duration is zero")

silence_percent = await self._check_silence(audio_path)
if silence_percent > 50:
    return ValidationResult(False, f"Excessive silence ({silence_percent}%)")
```

✅ Implements 8 checks as specified

---

### ❌ Critical Blockers

#### BLOCKER 2.1: Missing Database Migration for Phase 2
**Severity**: CRITICAL
**Impact**: Phase 2 features cannot function without schema changes

**Missing Schema Changes**:

1. **tts_workers table** (COMPLETELY MISSING)

**Expected Schema** (from DD-F007-Phase2.md:1292-1330):
```sql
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

CREATE INDEX idx_workers_heartbeat ON tts_workers(last_heartbeat)
  WHERE status != 'shutdown';

CREATE INDEX idx_workers_status ON tts_workers(status)
  WHERE status IN ('idle', 'processing');
```

**Current State**:
- ❌ Table does NOT exist in `docs/db_datamodel.md`
- ❌ No migration file found

2. **Missing columns in tts_jobs table**:

```sql
-- Priority queue support
ALTER TABLE tts_jobs ADD COLUMN priority INTEGER DEFAULT 5;
ALTER TABLE tts_jobs ADD CONSTRAINT check_priority CHECK (priority >= 1 AND priority <= 10);

-- Progress tracking (ALREADY EXISTS in db_datamodel.md:359)
-- ✅ progress_percent column already documented

-- Retry tracking
ALTER TABLE tts_jobs ADD COLUMN retry_count INTEGER DEFAULT 0;
ALTER TABLE tts_jobs ADD CONSTRAINT check_retry_count CHECK (retry_count >= 0 AND retry_count <= 3);

-- Worker assignment
ALTER TABLE tts_jobs ADD COLUMN worker_id VARCHAR(100) REFERENCES tts_workers(worker_id);

-- Indexes
CREATE INDEX idx_tts_jobs_priority_queue ON tts_jobs(status, priority DESC, submitted_at ASC)
  WHERE status = 'pending';

CREATE INDEX idx_tts_jobs_worker ON tts_jobs(worker_id);
```

**Evidence**:
- Searched `docs/db_datamodel.md` for "tts_workers" → **NOT FOUND**
- Searched for "priority" in tts_jobs section → **NOT FOUND**
- `provider_factory.py:129-141` tries to query `tts_provider` column that doesn't exist

**Required Action**:
```bash
# Create migration file
alembic revision -m "DD-F007 Phase 2: Quality & Operations"

# File: alembic/versions/YYYY_MM_DD_XXXX_tts_phase2_quality.py
# Must include:
# 1. CREATE TABLE tts_workers
# 2. ALTER TABLE tts_jobs ADD COLUMN priority, retry_count, worker_id
# 3. CREATE indexes for priority queue
# 4. Update docs/db_datamodel.md
```

**File to Create**: `alembic/versions/2025_11_08_xxxx_tts_phase2_quality.py`

---

#### BLOCKER 2.2: Priority Queue Not Implemented
**Severity**: CRITICAL
**Phase 2 Requirement**: "Priority queue system for urgent vs. background generation"

**Problem**: No priority-based job polling

**Current Implementation** (tts_service/worker/tts_job_processor.py):
```python
# WRONG: No priority consideration
query = """
    SELECT *
    FROM tts_jobs
    WHERE status = 'pending'
    ORDER BY submitted_at ASC  -- ❌ FIFO only
    LIMIT 1
    FOR UPDATE SKIP LOCKED
"""
```

**Required Implementation** (DD-F007-Phase2.md:1026-1062):
```python
# CORRECT: Priority first, then FIFO
query = """
    SELECT *
    FROM tts_jobs
    WHERE status = 'pending'
    ORDER BY
        priority ASC,        -- ✅ High priority first (1 before 10)
        submitted_at ASC     -- ✅ FIFO within priority
    LIMIT 1
    FOR UPDATE SKIP LOCKED
"""
```

**Missing Features**:
1. ❌ Priority field not queried
2. ❌ No age-based priority boost (DD-F007-Phase2.md:1148-1184)
3. ❌ No priority inheritance for concatenation jobs
4. ❌ No admin API to view queue by priority

**Evidence**: Grep'd tts_job_processor.py for "priority" → **NOT FOUND**

**Required Actions**:
1. Add `priority` column to `tts_jobs` (via migration)
2. Update `poll_for_job()` query to include priority
3. Implement age-based boost (jobs waiting >10min get priority boost)
4. Add priority parameter to job creation API
5. Create admin endpoint `GET /admin/tts/queue` for priority breakdown

**Files to Modify**:
- `tts_service/worker/tts_job_processor.py` (poll_for_job method)
- `tts_service/api/tts_jobs.py` (add priority parameter)

---

#### BLOCKER 2.3: Worker Monitoring Not Implemented
**Severity**: CRITICAL
**Phase 2 Requirement**: "Worker health monitoring with GPU metrics and stuck worker detection"

**Problem**: No worker registration, heartbeat, or health tracking

**Missing Components**:

1. **Worker Registration** (MISSING)
```python
# Expected in tts_service/worker/tts_job_worker.py
async def register_worker(self):
    """Register worker in database"""
    await self.db.execute("""
        INSERT INTO tts_workers (
            worker_id, hostname, status, gpu_memory_total_gb, model_loaded
        ) VALUES ($1, $2, 'idle', $3, $4)
        ON CONFLICT (worker_id) DO UPDATE SET
            started_at = NOW(),
            last_heartbeat = NOW(),
            status = 'idle'
    """, self.worker_id, socket.gethostname(), gpu_total, "vibevoice-7b")
```

**Current State**:
- `tts_service/worker/tts_job_worker.py:38-162` has NO worker registration
- ❌ No worker_id assignment
- ❌ No database insertion

2. **Heartbeat Mechanism** (MISSING)
```python
# Expected: Heartbeat every 30 seconds
async def _heartbeat_loop(self):
    while not self.shutdown_flag:
        await self.send_heartbeat()
        await asyncio.sleep(30)

async def send_heartbeat(self):
    gpu_info = await self._get_gpu_info()
    await self.db.execute("""
        UPDATE tts_workers
        SET last_heartbeat = NOW(),
            status = $2,
            gpu_memory_used_gb = $3
        WHERE worker_id = $1
    """, self.worker_id, status, gpu_info["used_gb"])
```

**Current State**:
- Grep'd for "heartbeat" in tts_job_worker.py → **NOT FOUND**
- ❌ No background heartbeat task
- ❌ No GPU metrics collection

3. **Stuck Worker Detection** (MISSING)

**Expected**: Script to detect workers with no heartbeat >5 minutes
```python
# scripts/monitor_stuck_workers.py (from DD-F007-Phase2.md:1548-1648)
query = """
    SELECT worker_id, last_heartbeat
    FROM tts_workers
    WHERE last_heartbeat < NOW() - INTERVAL '5 minutes'
      AND status != 'shutdown'
"""
```

**Current State**: No monitoring script exists

**Evidence**:
- Searched for "heartbeat" in codebase → Only found in design docs
- No `tts_workers` table → Cannot track workers
- `tts_job_worker.py` initialization has no worker registration logic

**Required Actions**:
1. Create `tts_workers` table (via migration)
2. Add worker registration to `tts_job_worker.py:initialize()`
3. Implement heartbeat background task (30s interval)
4. Implement GPU metrics collection (pynvml or nvidia-smi)
5. Create `scripts/monitor_stuck_workers.py` for dead worker detection
6. Add worker cleanup on shutdown

**Files to Create/Modify**:
- `tts_service/worker/tts_job_worker.py` (add registration + heartbeat)
- `scripts/monitor_stuck_workers.py` (new file)
- `tts_service/api/v1/admin/tts.py` (GET /admin/tts/workers endpoint)

---

#### BLOCKER 2.4: Multi-Worker Setup Not Validated
**Severity**: HIGH
**Phase 2 Requirement**: "Support 4 concurrent workers on RTX 5090"

**Problem**: Cannot verify multi-worker coordination without GPU

**Missing Validation**:
1. ❌ FOR UPDATE SKIP LOCKED tested with multiple workers?
2. ❌ VRAM usage with 4 workers = 28GB (4 × 7GB)?
3. ❌ Race conditions in job claiming?
4. ❌ Worker-specific job assignment?

**Expected Test** (DD-F007-Phase2.md:2331-2362):
```bash
# Start 4 workers
docker-compose up -d tts-worker-1 tts-worker-2 tts-worker-3 tts-worker-4

# Check all registered
psql -d podforger -c "SELECT worker_id, status FROM tts_workers;"
# Expected: 4 rows

# Check VRAM
nvidia-smi
# Expected: ~28GB total (not 56GB = 4 × 14GB)
```

**Current State**: No multi-worker docker-compose configuration provided

**Action**: Defer to integration testing with GPU hardware

---

## Phase 3 Review: Provider Extensibility

### ✅ Approvals

#### 1. TTSProvider Interface
**Status**: ✅ Excellent design
**File**: `tts_service/providers/tts_provider.py` (lines 1-150)

**Strengths**:
- Clean abstract base class with proper ABC usage
- Comprehensive method signatures with type hints
- Good dataclass definitions (VoiceMetadata, TTSGenerationRequest, TTSGenerationResult)
- Capability enum for feature detection

**Code Quality**:
```python
# Excellent: Complete interface
class TTSProvider(ABC):
    @abstractmethod
    async def initialize(self) -> None:
        """Initialize provider (load models, connect to API, etc.)"""
        pass

    @abstractmethod
    async def generate(
        self,
        request: TTSGenerationRequest,
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> TTSGenerationResult:
        """Generate audio from text."""
        pass

    @abstractmethod
    async def get_voices(self) -> List[VoiceMetadata]:
        """Get list of available voices."""
        pass
```

✅ Supports future providers (ElevenLabs, OpenAI, Azure) without code changes

---

#### 2. VibeVoiceProvider Implementation
**Status**: ✅ Well implemented
**File**: `tts_service/providers/vibevoice_provider.py` (lines 1-187)

**Strengths**:
- Correctly wraps existing VibeVoiceClient
- Implements all required abstract methods
- Good error handling with try/except
- Maintains backward compatibility
- Proper cleanup in cleanup() method

**Code Review**:
```python
# Good: Proper wrapping of existing client
async def generate(self, request, progress_callback):
    voice_files = request.voice_files or [request.voice_id]

    audio_path, metadata = await self.client.generate(
        script=request.text,
        voice_files=voice_files,
        num_speakers=request.num_speakers,
        output_dir=str(Path(request.output_path).parent)
    )

    return TTSGenerationResult(
        success=True,
        output_path=request.output_path,
        duration_seconds=metadata.get("duration", 0.0),
        file_size_bytes=file_size,
        metadata=metadata
    )
```

✅ No breaking changes to existing functionality

---

#### 3. ProviderFactory Pattern
**Status**: ✅ Good implementation
**File**: `tts_service/providers/provider_factory.py` (lines 1-171)

**Strengths**:
- Caching with config-based keys (MD5 hash)
- Podcast-specific provider creation
- Clear error messages for unknown providers
- Cache clearing for testing

**Code Quality**:
```python
# Good: Cache key includes config
import hashlib
config_str = json.dumps(config, sort_keys=True)
cache_key = f"{provider_name}:{hashlib.md5(config_str.encode()).hexdigest()}"

if use_cache and cache_key in cls._cache:
    provider = cls._cache[cache_key]
    if provider.is_initialized():
        return provider  # ✅ Reuse cached instance
```

✅ Prevents multiple model loads (VRAM optimization)

---

### ❌ Critical Blockers

#### BLOCKER 3.1: Missing Database Migration for Phase 3
**Severity**: CRITICAL
**Impact**: Provider extensibility cannot work without schema changes

**Missing Columns in podcasts table**:

**Expected Schema** (DD-F007-Phase3.md:1134-1155):
```sql
ALTER TABLE podcasts
ADD COLUMN tts_provider VARCHAR(50) DEFAULT 'vibevoice',
ADD COLUMN tts_model_version VARCHAR(20) DEFAULT '7b',
ADD COLUMN tts_provider_config JSONB DEFAULT '{}';

ALTER TABLE podcasts
ADD CONSTRAINT check_tts_provider CHECK (
    tts_provider IN ('vibevoice', 'elevenlabs', 'openai', 'azure')
);

CREATE INDEX idx_podcasts_tts_provider ON podcasts(tts_provider);

COMMENT ON COLUMN podcasts.tts_provider IS 'TTS provider name (vibevoice, elevenlabs, openai, azure)';
COMMENT ON COLUMN podcasts.tts_model_version IS 'Provider-specific model version (7b, 1.5b, etc.)';
COMMENT ON COLUMN podcasts.tts_provider_config IS 'Provider-specific configuration JSON';
```

**Current State**:
- Searched `docs/db_datamodel.md` for "tts_provider" → **NOT FOUND**
- ❌ Columns do NOT exist in podcasts table
- `provider_factory.py:129-141` queries non-existent columns:

```python
# FAILS: Columns don't exist
row = await db.fetchrow("""
    SELECT tts_provider, tts_model_version, tts_provider_config
    FROM podcasts
    WHERE podcast_id = $1
""", podcast_id)
```

**Database Error** (will occur in production):
```
ERROR: column "tts_provider" does not exist
LINE 1: SELECT tts_provider, tts_model_version, tts_provider_config
               ^
```

**Required Action**:
```bash
# Create migration
alembic revision -m "DD-F007 Phase 3: Provider Extensibility"

# File: alembic/versions/2025_11_08_xxxx_tts_phase3_providers.py
```

**File to Create**: `alembic/versions/2025_11_08_xxxx_tts_phase3_providers.py`

**Migration Content**:
```python
def upgrade():
    # Add provider configuration columns
    op.add_column('podcasts',
        sa.Column('tts_provider', sa.String(50), nullable=False, server_default='vibevoice')
    )
    op.add_column('podcasts',
        sa.Column('tts_model_version', sa.String(20), nullable=False, server_default='7b')
    )
    op.add_column('podcasts',
        sa.Column('tts_provider_config', postgresql.JSONB, nullable=False, server_default='{}')
    )

    # Add constraint
    op.create_check_constraint(
        'check_tts_provider',
        'podcasts',
        "tts_provider IN ('vibevoice', 'elevenlabs', 'openai', 'azure')"
    )

    # Add index
    op.create_index('idx_podcasts_tts_provider', 'podcasts', ['tts_provider'])
```

---

#### BLOCKER 3.2: Provider Factory Not Integrated with Worker
**Severity**: HIGH
**Phase 3 Requirement**: "Worker integration with provider factory"

**Problem**: Worker still uses hardcoded VibeVoiceClient

**Current Implementation** (tts_service/worker/tts_job_worker.py:103-114):
```python
# WRONG: Hardcoded to VibeVoice
self.vibevoice = VibeVoiceClient(
    models_dir=str(self.settings.MODELS_DIR),
    voices_dir=str(self.settings.VOICES_DIR),
    inference_steps=self.settings.INFERENCE_STEPS,
)
await self.vibevoice.initialize()
```

**Required Implementation** (DD-F007-Phase3.md:1196-1240):
```python
# CORRECT: Use provider factory
from tts_service.providers.provider_factory import ProviderFactory

# In process_job():
provider = await ProviderFactory.create_provider_for_podcast(
    podcast_id=job.podcast_id,
    db=self.db,
    use_cache=True  # Reuse instances
)

request = TTSGenerationRequest(
    text=job.text,
    voice_id=str(job.caster_id),
    output_path=job.output_path,
    sample_rate=24000
)

result = await provider.generate(request, progress_callback=...)
```

**Impact**: Provider extensibility is not functional end-to-end

**Required Actions**:
1. Modify `tts_job_worker.py` to use ProviderFactory
2. Pass podcast_id to job processor
3. Update job creation to include podcast_id
4. Test with VibeVoice provider (should be transparent)

**Files to Modify**:
- `tts_service/worker/tts_job_worker.py` (replace VibeVoiceClient with ProviderFactory)
- `tts_service/worker/tts_job_processor.py` (use provider instead of vibevoice client)

---

## High Priority Issues (Detailed)

### ISSUE HP-1: Auto-Retry Logic Incomplete
**Severity**: Medium
**Phase 2 Requirement**: "Auto-retry on soft failures (max 3 attempts)"

**Problem**: Validation failures don't trigger automatic retry

**Current Flow**:
1. Worker generates audio
2. AudioValidator checks quality
3. If validation fails → job marked as 'failed'
4. ❌ No automatic retry

**Expected Flow** (DD-F007-Phase2.md:756-871):
1. Worker generates audio
2. AudioValidator checks quality
3. If validation fails AND retry_count < max_retries:
   - Increment retry_count
   - Reset status to 'pending'
   - Job re-enters queue
4. If retry_count >= max_retries:
   - Mark as 'failed' (terminal)

**Required Implementation**:
```python
# In tts_job_processor.py:process_job()
validation = await self.validator.validate(audio_path)

if not validation.is_valid:
    retry_count = job["retry_count"]

    if retry_count < job["max_retries"]:
        # Auto-retry
        await self.db.execute("""
            UPDATE tts_jobs
            SET status = 'pending',
                retry_count = retry_count + 1,
                error_message = $2
            WHERE job_id = $1
        """, job_id, validation.error_message)

        logger.warning("job_retry_scheduled", job_id=job_id, attempt=retry_count + 1)
    else:
        # Max retries exceeded
        await self.db.execute("""
            UPDATE tts_jobs
            SET status = 'failed',
                error_message = $2
            WHERE job_id = $1
        """, job_id, f"Validation failed after {retry_count} retries")
```

**File to Modify**: `tts_service/worker/tts_job_processor.py`

---

### ISSUE HP-2: No Concatenation Job Type
**Severity**: Medium
**Phase 1 Requirement**: "TTS service owns concatenation via job type system"

**Problem**: No episode-level audio assembly

**Missing Implementation**:
- ❌ Concatenation job type
- ❌ AudioConcatenator class (DD-F007-Phase1.md:996-1142)
- ❌ Auto-creation of concat job when all segments complete
- ❌ FFmpeg-based audio stitching with crossfades

**Required Components**:

1. **Database Schema**:
```sql
ALTER TABLE tts_jobs ADD COLUMN job_type VARCHAR(50) DEFAULT 'segment_generation';
ALTER TABLE tts_jobs ADD COLUMN episode_id INTEGER REFERENCES episodes(episode_id);
ALTER TABLE tts_jobs ALTER COLUMN segment_id DROP NOT NULL;

ALTER TABLE tts_jobs ADD CONSTRAINT check_job_type CHECK (
    job_type IN ('segment_generation', 'episode_concatenation')
);
```

2. **AudioConcatenator Class**:
```python
# tts_service/core/audio_concatenator.py
class AudioConcatenator:
    async def concatenate(
        self,
        segments: List[Dict],
        output_path: str,
        sample_rate: int = 24000
    ) -> Dict:
        """Concatenate audio segments with crossfades using FFmpeg"""
        # Build FFmpeg filter complex
        # Apply crossfades between segments
        # Return duration and file size
```

3. **Auto-Concatenation Logic**:
```python
# In tts_job_processor.py after segment completion
async def check_episode_completion(self, job):
    # Count completed segments
    # If all complete, create concatenation job
    await self.db.execute("""
        INSERT INTO tts_jobs (job_type, episode_id, status)
        VALUES ('episode_concatenation', $1, 'pending')
    """, episode_id)
```

**Files to Create**:
- `tts_service/core/audio_concatenator.py` (new)
- `tests/unit/test_audio_concatenator.py` (new)

**Files to Modify**:
- `tts_service/worker/tts_job_processor.py` (add concatenation handling)

---

### ISSUE HP-3: VRAM Optimization Not Verified
**Severity**: Medium (deferred to staging)
**Phase 1 Requirement**: "VRAM usage ≤ 7GB (down from 14GB)"

**Problem**: No GPU available to measure actual VRAM usage

**Evidence of Fix**:
- `tts_service/api_server.py` does NOT load VibeVoice ✅
- Only worker loads model ✅
- Expected savings: 50% (14GB → 7GB)

**Required Validation** (on GPU system):
```bash
# 1. Start API server
docker-compose up -d tts-api

# 2. Check VRAM (should be ~0GB)
nvidia-smi --query-gpu=memory.used --format=csv,noheader

# 3. Start worker
docker-compose up -d tts-worker-1

# 4. Check VRAM (should be ~7GB, not 14GB)
nvidia-smi --query-gpu=memory.used --format=csv,noheader

# 5. Start 4 workers
docker-compose up -d tts-worker-{1,2,3,4}

# 6. Check VRAM (should be ~28GB, not 56GB)
# Proves model sharing works
nvidia-smi --query-gpu=memory.used --format=csv,noheader
```

**Action**: Defer to integration testing with RTX 5090

---

### ISSUE HP-4: Test Coverage Not Verified
**Severity**: HIGH
**Requirement**: "80%+ code coverage"

**Problem**: pytest not installed, cannot run coverage

**Error**:
```bash
$ python -m pytest tests/
/usr/local/bin/python: No module named pytest
```

**Evidence of Tests**:
- 3016 lines of test code exist
- 18 files with DD-F007 markers
- Tests look comprehensive based on review:
  - `tests/unit/storage/test_local_storage.py` (9 tests)
  - `tests/unit/test_vibevoice_client.py` (mocked tests)
  - `tests/unit/worker/test_tts_job_processor.py` (comprehensive)

**Required Actions**:
1. Install pytest dependencies:
```bash
pip install pytest pytest-asyncio pytest-cov
```

2. Run coverage report:
```bash
cd /home/user/podforger/tts_service
pytest tests/ -v --cov=tts_service --cov-report=html --cov-report=term-missing
```

3. Verify results:
```
Expected output:
---------- coverage: ----------
Name                               Stmts   Miss  Cover   Missing
----------------------------------------------------------------
tts_service/providers/tts_provider.py     45      2    96%   23-24
tts_service/providers/vibevoice_provider.py   67      5    93%   ...
...
----------------------------------------------------------------
TOTAL                               2341    234    90%
```

4. Fix gaps if coverage < 80%

**Action**: Install pytest and run coverage verification

---

## Recommendations

### 1. Prioritize Database Migrations (CRITICAL)
**Priority**: P0 (Blocking)

Create missing migrations in order:

1. **Phase 2 Migration** (tts_phase2_quality.py):
   - CREATE TABLE tts_workers
   - ALTER TABLE tts_jobs (add priority, retry_count, worker_id)
   - CREATE indexes

2. **Phase 3 Migration** (tts_phase3_providers.py):
   - ALTER TABLE podcasts (add tts_provider, tts_model_version, tts_provider_config)
   - CREATE check constraint
   - CREATE index

3. **Update Documentation**:
   - docs/db_datamodel.md (add new tables/columns)
   - Update table count in header

**Command**:
```bash
# Phase 2
alembic revision -m "DD-F007 Phase 2: Quality & Operations"

# Phase 3
alembic revision -m "DD-F007 Phase 3: Provider Extensibility"

# Apply
alembic upgrade head

# Verify
psql -d podforger -c "\d tts_workers"
psql -d podforger -c "\d podcasts" | grep tts_provider
```

---

### 2. Implement Worker Monitoring (CRITICAL)
**Priority**: P0 (Blocking)

**Implementation Order**:
1. Add worker registration to `tts_job_worker.py:initialize()`
2. Implement heartbeat background task (30s interval)
3. Add GPU metrics collection (_get_gpu_info method)
4. Create stuck worker detection script
5. Add admin API endpoints for worker status

**Files**:
- `tts_service/worker/tts_job_worker.py` (+100 lines)
- `scripts/monitor_stuck_workers.py` (+80 lines)
- `tts_service/api/v1/admin/tts.py` (+150 lines for GET /workers, GET /metrics)

---

### 3. Implement Priority Queue (CRITICAL)
**Priority**: P0 (Blocking)

**Steps**:
1. Add priority column (via migration)
2. Update poll_for_job() query
3. Add priority parameter to job creation API
4. Implement age-based boost (optional but recommended)

**Code Change**:
```python
# tts_service/worker/tts_job_processor.py
query = """
    SELECT *
    FROM tts_jobs
    WHERE status = 'pending'
    ORDER BY priority ASC, submitted_at ASC  -- ✅ Add priority
    LIMIT 1
    FOR UPDATE SKIP LOCKED
"""
```

---

### 4. Complete Auto-Retry Integration (HIGH)
**Priority**: P1 (Should have)

Integrate AudioValidator with retry logic in tts_job_processor.py

**Estimate**: 2 hours

---

### 5. Install and Run Tests (CRITICAL)
**Priority**: P0 (Blocking validation)

```bash
# Install dependencies
pip install pytest pytest-asyncio pytest-cov bandit

# Run tests
pytest tests/ -v --cov=tts_service --cov-report=term-missing

# Security scan
bandit -r tts_service/ -ll
```

**Accept if**: Coverage ≥ 80%, all tests pass

---

### 6. Integrate Provider Factory with Worker (HIGH)
**Priority**: P1 (Phase 3 requirement)

Replace hardcoded VibeVoiceClient with ProviderFactory in worker

**Estimate**: 3 hours

---

### 7. Implement Concatenation Job Type (MEDIUM)
**Priority**: P2 (Can defer)

Create AudioConcatenator class and implement episode assembly

**Estimate**: 1 day

---

## Required Actions

### Immediate (Before Deployment)

| # | Action | Priority | Estimated Time | Assignee |
|---|--------|----------|----------------|----------|
| 1 | Create Phase 2 database migration | P0 | 2 hours | AI Developer |
| 2 | Create Phase 3 database migration | P0 | 1 hour | AI Developer |
| 3 | Update docs/db_datamodel.md | P0 | 1 hour | AI Developer |
| 4 | Implement worker registration + heartbeat | P0 | 4 hours | AI Developer |
| 5 | Implement priority queue polling | P0 | 2 hours | AI Developer |
| 6 | Install pytest and run coverage | P0 | 1 hour | AI Developer |
| 7 | Integrate provider factory with worker | P1 | 3 hours | AI Developer |
| 8 | Complete auto-retry integration | P1 | 2 hours | AI Developer |
| **Total** | | | **~16 hours** | |

### Deferred (Post-Deployment)

| # | Action | Priority | Notes |
|---|--------|----------|-------|
| 9 | Implement concatenation job type | P2 | Can use manual assembly for now |
| 10 | VRAM validation on GPU | P1 | Requires staging environment |
| 11 | Multi-worker load testing | P1 | Requires staging environment |
| 12 | Stuck worker monitoring script | P2 | Manual monitoring acceptable initially |

---

## Acceptance Criteria

### Phase 1: Core Architecture

- [ ] Storage abstraction tests pass (9 tests)
- [ ] VibeVoiceClient tests pass
- [ ] Local and S3 storage functional
- [ ] VRAM usage ≤ 7GB (validated on GPU system)

### Phase 2: Quality & Operations

- [ ] Database migration applied (tts_workers table exists)
- [ ] Database migration applied (priority, retry_count in tts_jobs)
- [ ] Worker registration functional
- [ ] Heartbeat system running (30s interval)
- [ ] Priority queue implemented (ORDER BY priority)
- [ ] Progress tracking tests pass
- [ ] Audio validation tests pass
- [ ] Auto-retry on validation failure works
- [ ] Stuck worker detection functional

### Phase 3: Provider Extensibility

- [ ] Database migration applied (tts_provider columns in podcasts)
- [ ] TTSProvider interface complete
- [ ] VibeVoiceProvider tests pass
- [ ] ProviderFactory caching works
- [ ] Worker uses ProviderFactory
- [ ] Podcast can specify provider (vibevoice default)

### Overall

- [ ] All tests pass: `pytest tests/ -v`
- [ ] Coverage ≥ 80%: `pytest --cov=tts_service --cov-report=term`
- [ ] No security issues: `bandit -r tts_service/ -ll`
- [ ] Documentation updated: docs/db_datamodel.md reflects all changes
- [ ] Migration tested: `alembic upgrade head && alembic downgrade -1 && alembic upgrade head`

---

## Verification Commands

### After Fixing Blockers

```bash
# 1. Database schema verification
psql -d podforger -c "\dt" | grep tts_workers
# Expected: tts_workers table listed

psql -d podforger -c "\d tts_jobs" | grep priority
# Expected: priority column shown

psql -d podforger -c "\d podcasts" | grep tts_provider
# Expected: tts_provider, tts_model_version, tts_provider_config columns shown

# 2. Migration verification
alembic current
# Expected: Shows latest revision (tts_phase3_providers)

alembic downgrade -1
alembic upgrade head
# Expected: Clean rollback and re-apply

# 3. Test suite
cd /home/user/podforger/tts_service
pytest tests/ -v --cov=tts_service --cov-report=term-missing --cov-report=html
# Expected: 133+ tests pass, 80%+ coverage

# 4. Security scan
bandit -r tts_service/ -ll
# Expected: No high/medium severity issues

# 5. Code quality
flake8 tts_service/ --max-line-length=100 --exclude=vibevoice_src
mypy tts_service/providers/ --strict
# Expected: No errors

# 6. Documentation sync check
grep "Table Count:" docs/db_datamodel.md
# Expected: Count reflects new tables (41 + tts_workers = 42)

# 7. Worker monitoring check (after implementation)
# Start worker
docker-compose up -d tts-worker-1

# Check registration
psql -d podforger -c "SELECT * FROM tts_workers;"
# Expected: 1 row with worker_id, last_heartbeat updated

# Wait 35 seconds
sleep 35

# Check heartbeat updated
psql -d podforger -c "SELECT worker_id, last_heartbeat FROM tts_workers;"
# Expected: last_heartbeat within last 35 seconds

# 8. Priority queue check
psql -d podforger -c "
INSERT INTO tts_jobs (segment_id, script_text, voice_files, priority, status)
VALUES (999, 'test', '[]'::jsonb, 1, 'pending');

INSERT INTO tts_jobs (segment_id, script_text, voice_files, priority, status)
VALUES (998, 'test2', '[]'::jsonb, 10, 'pending');

SELECT job_id, priority FROM tts_jobs
WHERE status = 'pending'
ORDER BY priority ASC, submitted_at ASC;
"
# Expected: Priority 1 job listed first

# 9. Provider factory check
psql -d podforger -c "
UPDATE podcasts
SET tts_provider = 'vibevoice',
    tts_model_version = '7b',
    tts_provider_config = '{}'::jsonb
WHERE podcast_id = 1;
"
# Expected: 1 row updated

# Run worker and verify it uses provider factory
# (check logs for "provider_created" or "provider_cache_hit")
```

---

## Appendix A: File Modifications Required

### Files to CREATE

1. `alembic/versions/2025_11_08_1000_tts_phase2_quality.py` (NEW)
   - CREATE TABLE tts_workers
   - ALTER TABLE tts_jobs (add columns)

2. `alembic/versions/2025_11_08_1100_tts_phase3_providers.py` (NEW)
   - ALTER TABLE podcasts (add columns)

3. `scripts/monitor_stuck_workers.py` (NEW)
   - Detect and alert on dead workers

4. `tts_service/core/audio_concatenator.py` (NEW) [Optional]
   - FFmpeg-based audio concatenation

5. `tests/unit/test_audio_concatenator.py` (NEW) [Optional]
   - Tests for concatenation

### Files to MODIFY

1. `tts_service/worker/tts_job_worker.py`
   - Add worker registration (lines ~90-120)
   - Add heartbeat background task (lines ~120-160)
   - Replace VibeVoiceClient with ProviderFactory

2. `tts_service/worker/tts_job_processor.py`
   - Update poll_for_job() query (add priority)
   - Add auto-retry logic after validation
   - Add concatenation job handling [Optional]

3. `tts_service/api/v1/admin/tts.py` (or create if missing)
   - GET /admin/tts/workers (worker health)
   - GET /admin/tts/queue (queue breakdown)
   - GET /admin/tts/metrics (system metrics)

4. `docs/db_datamodel.md`
   - Add tts_workers table documentation
   - Add priority, retry_count, worker_id to tts_jobs
   - Add tts_provider columns to podcasts
   - Update table count in header

5. `tts_service/api/tts_jobs.py`
   - Add priority parameter to job creation

---

## Appendix B: Migration Templates

### Phase 2 Migration Template

```python
"""DD-F007 TTS Phase 2: Quality & Operations

Revision ID: tts_phase2_quality
Revises: <previous_revision>
Create Date: 2025-11-08

Changes:
- CREATE TABLE tts_workers
- ALTER TABLE tts_jobs (add priority, retry_count, worker_id)
- CREATE indexes for priority queue and worker tracking
"""

from alembic import op
import sqlalchemy as sa

revision = 'tts_phase2_quality'
down_revision = '<previous_revision>'  # Update with actual

def upgrade():
    # Create tts_workers table
    op.create_table(
        'tts_workers',
        sa.Column('worker_id', sa.String(100), primary_key=True),
        sa.Column('hostname', sa.String(255)),
        sa.Column('started_at', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('last_heartbeat', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('current_job_id', sa.Integer()),
        sa.Column('gpu_memory_used_gb', sa.Float()),
        sa.Column('gpu_memory_total_gb', sa.Float()),
        sa.Column('gpu_utilization_percent', sa.Float()),
        sa.Column('cpu_percent', sa.Float()),
        sa.Column('jobs_processed_total', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('jobs_failed_total', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('avg_processing_time_seconds', sa.Float()),
        sa.Column('model_loaded', sa.String(50)),
        sa.Column('provider_name', sa.String(50), server_default='vibevoice'),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()'))
    )

    # Add constraint
    op.create_check_constraint(
        'check_worker_status',
        'tts_workers',
        "status IN ('idle', 'processing', 'error', 'shutdown')"
    )

    # Add indexes
    op.create_index('idx_workers_heartbeat', 'tts_workers', ['last_heartbeat'],
                   postgresql_where=sa.text("status != 'shutdown'"))
    op.create_index('idx_workers_status', 'tts_workers', ['status'],
                   postgresql_where=sa.text("status IN ('idle', 'processing')"))

    # Alter tts_jobs table
    op.add_column('tts_jobs', sa.Column('priority', sa.Integer(), nullable=False, server_default='5'))
    op.add_column('tts_jobs', sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('tts_jobs', sa.Column('worker_id', sa.String(100)))

    # Add constraints
    op.create_check_constraint('check_priority', 'tts_jobs', 'priority >= 1 AND priority <= 10')
    op.create_check_constraint('check_retry_count', 'tts_jobs', 'retry_count >= 0 AND retry_count <= 3')

    # Add foreign key
    op.create_foreign_key('fk_tts_jobs_worker', 'tts_jobs', 'tts_workers', ['worker_id'], ['worker_id'])

    # Add indexes
    op.create_index('idx_tts_jobs_priority_queue', 'tts_jobs', ['status', 'priority', 'submitted_at'],
                   postgresql_where=sa.text("status = 'pending'"))
    op.create_index('idx_tts_jobs_worker', 'tts_jobs', ['worker_id'])

def downgrade():
    # Drop indexes
    op.drop_index('idx_tts_jobs_worker', 'tts_jobs')
    op.drop_index('idx_tts_jobs_priority_queue', 'tts_jobs')

    # Drop constraints
    op.drop_constraint('fk_tts_jobs_worker', 'tts_jobs')
    op.drop_constraint('check_retry_count', 'tts_jobs')
    op.drop_constraint('check_priority', 'tts_jobs')

    # Drop columns
    op.drop_column('tts_jobs', 'worker_id')
    op.drop_column('tts_jobs', 'retry_count')
    op.drop_column('tts_jobs', 'priority')

    # Drop tts_workers table
    op.drop_index('idx_workers_status', 'tts_workers')
    op.drop_index('idx_workers_heartbeat', 'tts_workers')
    op.drop_constraint('check_worker_status', 'tts_workers')
    op.drop_table('tts_workers')
```

### Phase 3 Migration Template

```python
"""DD-F007 TTS Phase 3: Provider Extensibility

Revision ID: tts_phase3_providers
Revises: tts_phase2_quality
Create Date: 2025-11-08

Changes:
- ALTER TABLE podcasts (add tts_provider, tts_model_version, tts_provider_config)
- CREATE check constraint for valid providers
- CREATE index for provider queries
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'tts_phase3_providers'
down_revision = 'tts_phase2_quality'

def upgrade():
    # Add provider configuration columns
    op.add_column('podcasts',
        sa.Column('tts_provider', sa.String(50), nullable=False, server_default='vibevoice')
    )
    op.add_column('podcasts',
        sa.Column('tts_model_version', sa.String(20), nullable=False, server_default='7b')
    )
    op.add_column('podcasts',
        sa.Column('tts_provider_config', postgresql.JSONB, nullable=False, server_default='{}')
    )

    # Add check constraint
    op.create_check_constraint(
        'check_tts_provider',
        'podcasts',
        "tts_provider IN ('vibevoice', 'elevenlabs', 'openai', 'azure')"
    )

    # Add index
    op.create_index('idx_podcasts_tts_provider', 'podcasts', ['tts_provider'])

    # Add comments
    op.execute("""
        COMMENT ON COLUMN podcasts.tts_provider IS
        'TTS provider name (vibevoice, elevenlabs, openai, azure)';
    """)
    op.execute("""
        COMMENT ON COLUMN podcasts.tts_model_version IS
        'Provider-specific model version (7b, 1.5b, eleven_multilingual_v2, tts-1, etc.)';
    """)
    op.execute("""
        COMMENT ON COLUMN podcasts.tts_provider_config IS
        'Provider-specific configuration JSON (API keys in environment, not here)';
    """)

def downgrade():
    # Drop index
    op.drop_index('idx_podcasts_tts_provider', 'podcasts')

    # Drop constraint
    op.drop_constraint('check_tts_provider', 'podcasts')

    # Drop columns
    op.drop_column('podcasts', 'tts_provider_config')
    op.drop_column('podcasts', 'tts_model_version')
    op.drop_column('podcasts', 'tts_provider')
```

---

## Appendix C: Implementation Checklist

### Phase 2 Implementation Checklist

- [ ] Create migration file: `tts_phase2_quality.py`
- [ ] Test migration: `alembic upgrade head && alembic downgrade -1`
- [ ] Update `docs/db_datamodel.md` (add tts_workers table)
- [ ] Update `docs/db_datamodel.md` (add priority, retry_count, worker_id to tts_jobs)
- [ ] Update table count in db_datamodel.md header
- [ ] Implement worker registration in `tts_job_worker.py`
- [ ] Implement heartbeat mechanism in `tts_job_worker.py`
- [ ] Implement GPU metrics collection (_get_gpu_info method)
- [ ] Update poll_for_job() query to include priority
- [ ] Add priority parameter to job creation API
- [ ] Implement auto-retry after validation failure
- [ ] Create `scripts/monitor_stuck_workers.py`
- [ ] Create admin endpoints (GET /admin/tts/workers, /queue, /metrics)
- [ ] Write tests for worker registration
- [ ] Write tests for heartbeat mechanism
- [ ] Write tests for priority queue
- [ ] Write tests for auto-retry
- [ ] Run full test suite
- [ ] Verify coverage ≥ 80%

### Phase 3 Implementation Checklist

- [ ] Create migration file: `tts_phase3_providers.py`
- [ ] Test migration: `alembic upgrade head && alembic downgrade -1`
- [ ] Update `docs/db_datamodel.md` (add tts_provider columns to podcasts)
- [ ] Replace VibeVoiceClient with ProviderFactory in worker
- [ ] Update job processor to use provider.generate()
- [ ] Add podcast_id to job creation flow
- [ ] Test provider factory with VibeVoice
- [ ] Test provider caching (verify single model load)
- [ ] Write integration tests for provider factory
- [ ] Run full test suite
- [ ] Verify backward compatibility (existing podcasts use vibevoice)

---

## Contact

**For Questions**: Refer to design documents in `docs/design/DD-F007-TTS-*.md`
**For Implementation Help**: Review code examples in this report
**For Testing**: See verification commands section

---

**End of Code Review Report**

**Next Action**: AI Developer should address Critical Blockers 1-5 before proceeding to deployment.
