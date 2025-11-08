# DD-F011: TTS Worker - Implementation Prompt

## Task Overview

You are tasked with implementing comprehensive test coverage for the **TTS Worker module** currently at **0% coverage**. This is a **HIGH** priority task that will improve overall project coverage from **60% to 63%** (+3%).

**Design Document:** `/mnt/c/dev/podforger/docs/design/DD-F011-TTS-Worker-TDD.md`

---

## Task Scope

### File Requiring Tests (1 file, 181 lines, 0% coverage → 80%+)

**File:** `app/workers/tts_worker.py` (181 lines)

**Function:** Critical audio generation worker that:
- Processes TTS jobs from queue
- Generates audio using VibeVoice TTS
- Validates audio quality
- Stores audio (local or S3)
- Handles retries with exponential backoff
- Tracks job progress

### Test File to Create (1 file, ~40 unit tests)

```
tests/unit/workers/
└── test_tts_worker.py  (40+ tests)
```

---

## CRITICAL REQUIREMENTS

### ⚠️ COMPLETION MANDATE

**YOU MUST COMPLETE ALL TASKS BEFORE STOPPING**

This is not optional. You are required to:
1. ✅ Create test file `test_tts_worker.py`
2. ✅ Write ALL ~40 unit tests
3. ✅ Test complete worker lifecycle (fetch → generate → validate → save)
4. ✅ Test all error paths and retry logic
5. ✅ Test audio quality validation
6. ✅ Test storage (both local and S3)
7. ✅ Achieve ≥80% coverage for tts_worker.py
8. ✅ Ensure ALL tests pass

**DO NOT:**
- ❌ Stop after implementing only some test categories
- ❌ Skip retry logic tests (critical)
- ❌ Leave TODO comments in test code
- ❌ Skip audio validation tests
- ❌ Mark task complete until ALL acceptance criteria are met

---

## Test Categories (MANDATORY - All 6 categories)

### 1. Worker Initialization (5 tests)

```python
def test_tts_worker_initialization():
    """Test worker initializes with correct config."""
    worker = TTSWorker(config)
    assert worker.max_retries == 3
    assert worker.timeout == 300

def test_tts_worker_validates_config():
    """Test worker validates required configuration."""
    invalid_config = {}
    with pytest.raises(ConfigurationError):
        TTSWorker(invalid_config)

def test_tts_worker_initializes_tts_provider():
    """Test worker initializes VibeVoice provider."""
    worker = TTSWorker(config)
    assert isinstance(worker.tts_provider, VibeVoiceProvider)
```

### 2. Job Fetching (5 tests)

```python
async def test_fetch_pending_job():
    """Test fetching next pending job from queue."""
    job = await create_tts_job(status="pending")
    worker = TTSWorker(config)
    fetched = await worker.fetch_next_job()
    assert fetched.id == job.id

async def test_fetch_job_priority_order():
    """Test jobs are fetched in priority order."""
    job_low = await create_tts_job(priority=1)
    job_high = await create_tts_job(priority=10)
    worker = TTSWorker(config)
    fetched = await worker.fetch_next_job()
    assert fetched.id == job_high.id
```

### 3. Text-to-Speech Generation (10 tests)

```python
async def test_generate_audio_success():
    """Test successful audio generation."""
    job = await create_tts_job(text="Hello world", voice_id="voice_1")
    worker = TTSWorker(config)
    audio_path = await worker.generate_audio(job)
    assert os.path.exists(audio_path)
    assert audio_path.endswith(".mp3")

async def test_generate_audio_long_text():
    """Test generating audio for long text (chunking)."""
    long_text = "A" * 10000
    job = await create_tts_job(text=long_text)
    worker = TTSWorker(config)
    audio_path = await worker.generate_audio(job)
    assert os.path.exists(audio_path)

async def test_generate_audio_invalid_voice():
    """Test error handling for invalid voice ID."""
    job = await create_tts_job(voice_id="invalid_voice")
    worker = TTSWorker(config)
    with pytest.raises(VoiceNotFoundError):
        await worker.generate_audio(job)
```

### 4. Audio Storage (8 tests)

```python
async def test_save_audio_local_storage():
    """Test saving audio to local filesystem."""
    audio_path = "/tmp/test_audio.mp3"
    job = await create_tts_job(storage_type="local")
    worker = TTSWorker(config)
    stored_path = await worker.save_audio(audio_path, job)
    assert os.path.exists(stored_path)

async def test_save_audio_s3_storage():
    """Test uploading audio to S3."""
    audio_path = "/tmp/test_audio.mp3"
    job = await create_tts_job(storage_type="s3")
    worker = TTSWorker(config)
    s3_url = await worker.save_audio(audio_path, job)
    assert s3_url.startswith("s3://")
```

### 5. Quality Validation (6 tests)

```python
async def test_validate_audio_quality_success():
    """Test successful audio quality validation."""
    audio_path = "/tmp/test_audio.mp3"
    worker = TTSWorker(config)
    is_valid = await worker.validate_audio_quality(audio_path)
    assert is_valid is True

async def test_validate_audio_minimum_duration():
    """Test rejection of too-short audio."""
    audio_path = "/tmp/short_audio.mp3"  # 0.1 second
    worker = TTSWorker(config, min_duration=1.0)
    is_valid = await worker.validate_audio_quality(audio_path)
    assert is_valid is False

async def test_validate_audio_corrupted_file():
    """Test detection of corrupted audio files."""
    audio_path = "/tmp/corrupted.mp3"
    with open(audio_path, "wb") as f:
        f.write(b"invalid audio data")
    worker = TTSWorker(config)
    is_valid = await worker.validate_audio_quality(audio_path)
    assert is_valid is False
```

### 6. Error Handling & Retries (6 tests)

```python
async def test_retry_failed_job():
    """Test retry mechanism for failed jobs."""
    job = await create_tts_job(status="failed", retry_count=1)
    worker = TTSWorker(config)
    await worker.retry_job(job)
    await session.refresh(job)
    assert job.status == "pending"
    assert job.retry_count == 2

async def test_retry_max_attempts_exceeded():
    """Test job marked as permanently failed after max retries."""
    job = await create_tts_job(status="failed", retry_count=3)
    worker = TTSWorker(config, max_retries=3)
    await worker.retry_job(job)
    await session.refresh(job)
    assert job.status == "permanently_failed"

async def test_retry_exponential_backoff():
    """Test exponential backoff for retries."""
    job = await create_tts_job(retry_count=2)
    worker = TTSWorker(config)
    next_run = worker.calculate_retry_delay(job)
    # Should be ~4 seconds for retry 2 (2^2)
    assert 3 <= next_run <= 5
```

---

## Implementation Workflow

### Phase 1: Setup (30 minutes)
1. Create `tests/unit/workers/` directory if needed
2. Create test audio files for validation tests
3. Mock VibeVoice TTS provider
4. Mock S3 client for storage tests

### Phase 2: Create Tests (3-4 hours)
1. Implement worker initialization tests (5 tests)
2. Implement job fetching tests (5 tests)
3. Implement TTS generation tests (10 tests)
4. Implement audio storage tests (8 tests)
5. Implement quality validation tests (6 tests)
6. Implement error handling and retry tests (6 tests)

### Phase 3: Verification (30 minutes)
```bash
pytest tests/unit/workers/test_tts_worker.py -v
pytest tests/unit/workers/test_tts_worker.py --cov=app/workers/tts_worker --cov-report=term-missing
```

---

## Acceptance Criteria (MUST ALL BE TRUE)

- [ ] Test file `test_tts_worker.py` created
- [ ] ≥80% line coverage for tts_worker.py
- [ ] All worker lifecycle methods tested
- [ ] All error paths tested
- [ ] Retry logic thoroughly tested (exponential backoff)
- [ ] Audio quality validation tested
- [ ] Storage (local and S3) tested
- [ ] Concurrent worker safety tested
- [ ] Temporary file cleanup tested
- [ ] ALL 40+ tests implemented
- [ ] ZERO failing tests

---

## Verification Commands

```bash
# Run TTS worker tests
pytest tests/unit/workers/test_tts_worker.py -v

# Check coverage
pytest tests/unit/workers/test_tts_worker.py --cov=app/workers/tts_worker --cov-report=term-missing

# Expected:
# app/workers/tts_worker.py    181    35   80.66%  ✅
```

---

## References

- **Design Document:** `docs/design/DD-F011-TTS-Worker-TDD.md` (MUST READ)
- **Source Code:** `backend/app/workers/tts_worker.py`
- **TTS Provider:** `backend/app/services/tts_providers/vibevoice_provider.py`

---

## Success Criteria

**Task is ONLY complete when:**
1. ✅ Test file exists
2. ✅ 40+ unit tests implemented
3. ✅ Coverage ≥80% for tts_worker.py
4. ✅ All lifecycle methods tested
5. ✅ All error and retry paths tested
6. ✅ ALL tests pass

**DO NOT mark this task as complete until ALL criteria above are met.**

---

**Estimated Time:** 4-5 hours
**Priority:** HIGH
**Impact:** 60% → 63% overall coverage (+3%)
