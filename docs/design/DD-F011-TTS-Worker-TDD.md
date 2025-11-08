# DD-F011: TTS Worker - Test Coverage Implementation

**Status:** PENDING
**Priority:** HIGH
**Coverage Impact:** 60% → 63% (+3%)
**Estimated Tests:** ~40 unit tests
**Target Coverage:** 80%+ for TTS worker module

---

## Executive Summary

The TTS Worker (`app/workers/tts_worker.py`) is a **critical audio generation component** with **181 lines** and **0% test coverage**. This worker processes TTS jobs, manages audio generation, handles retries, and coordinates with the VibeVoice TTS service.

**Critical Gaps:**
- Zero test coverage for audio generation pipeline
- No tests for job processing lifecycle
- Missing tests for error handling and retry logic
- No tests for VibeVoice service integration

---

## File Requiring Tests

| File | Lines | Function | Current Coverage | Target |
|------|-------|----------|------------------|--------|
| `app/workers/tts_worker.py` | 181 | Audio generation worker | 0% | 80%+ |

---

## TTS Worker Architecture

### Worker Responsibilities
1. **Job Processing:** Fetch pending TTS jobs from queue
2. **Text-to-Speech:** Convert script text to audio using VibeVoice
3. **Audio Storage:** Save generated audio files (local or S3)
4. **Quality Validation:** Verify audio quality metrics
5. **Progress Tracking:** Update job status and progress
6. **Error Handling:** Retry failed jobs with exponential backoff
7. **Cleanup:** Remove temporary files after processing

###Worker Lifecycle
```
START → FETCH_JOB → VALIDATE → GENERATE_AUDIO → VALIDATE_AUDIO → SAVE → COMPLETE
                        ↓                              ↓
                    ERROR → RETRY (3x) → FAILED
```

---

## Required Tests (40+ tests)

### Test Categories

#### 1. Worker Initialization (5 tests)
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

def test_tts_worker_connects_to_database():
    """Test worker establishes database connection."""
    worker = TTSWorker(config)
    assert worker.db_session is not None

def test_tts_worker_initializes_tts_provider():
    """Test worker initializes VibeVoice provider."""
    worker = TTSWorker(config)
    assert isinstance(worker.tts_provider, VibeVoiceProvider)

def test_tts_worker_graceful_shutdown():
    """Test worker handles shutdown signal gracefully."""
    worker = TTSWorker(config)
    worker.start()
    worker.stop()
    assert worker.is_running is False
```

#### 2. Job Fetching (5 tests)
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

async def test_fetch_job_marks_processing():
    """Test fetched job status updated to 'processing'."""
    job = await create_tts_job(status="pending")
    worker = TTSWorker(config)
    await worker.fetch_next_job()
    await session.refresh(job)
    assert job.status == "processing"

async def test_fetch_job_empty_queue():
    """Test worker handles empty queue gracefully."""
    worker = TTSWorker(config)
    fetched = await worker.fetch_next_job()
    assert fetched is None

async def test_fetch_job_concurrent_workers():
    """Test multiple workers don't fetch same job."""
    job = await create_tts_job(status="pending")
    worker1 = TTSWorker(config)
    worker2 = TTSWorker(config)

    job1 = await worker1.fetch_next_job()
    job2 = await worker2.fetch_next_job()

    assert job1 is not None
    assert job2 is None or job2.id != job1.id
```

#### 3. Text-to-Speech Generation (10 tests)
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
    long_text = "A" * 10000  # Very long text
    job = await create_tts_job(text=long_text)
    worker = TTSWorker(config)
    audio_path = await worker.generate_audio(job)
    assert os.path.exists(audio_path)

async def test_generate_audio_special_characters():
    """Test handling special characters in text."""
    text = "Hello! How are you? #hashtag @mention"
    job = await create_tts_job(text=text)
    worker = TTSWorker(config)
    audio_path = await worker.generate_audio(job)
    assert os.path.exists(audio_path)

async def test_generate_audio_invalid_voice():
    """Test error handling for invalid voice ID."""
    job = await create_tts_job(voice_id="invalid_voice")
    worker = TTSWorker(config)
    with pytest.raises(VoiceNotFoundError):
        await worker.generate_audio(job)

async def test_generate_audio_provider_timeout():
    """Test handling TTS provider timeout."""
    job = await create_tts_job(text="A" * 100000)  # Huge text
    worker = TTSWorker(config, timeout=1)  # Very short timeout
    with pytest.raises(TimeoutError):
        await worker.generate_audio(job)

async def test_generate_audio_updates_progress():
    """Test progress tracking during generation."""
    job = await create_tts_job(text="Long text...")
    worker = TTSWorker(config)

    async def track_progress():
        while job.progress < 100:
            await asyncio.sleep(0.1)
            await session.refresh(job)

    await asyncio.gather(
        worker.generate_audio(job),
        track_progress()
    )
    assert job.progress == 100

async def test_generate_audio_multiple_segments():
    """Test generating audio for multiple segments."""
    segments = [
        {"text": "Intro", "voice_id": "voice_1"},
        {"text": "Main content", "voice_id": "voice_2"},
        {"text": "Outro", "voice_id": "voice_1"}
    ]
    job = await create_tts_job(segments=segments)
    worker = TTSWorker(config)
    audio_files = await worker.generate_audio_segments(job)
    assert len(audio_files) == 3

async def test_generate_audio_concatenation():
    """Test concatenating multiple audio segments."""
    segments = [...]  # Multiple segments
    job = await create_tts_job(segments=segments)
    worker = TTSWorker(config)
    final_audio = await worker.generate_and_concatenate(job)
    assert os.path.exists(final_audio)
    # Verify audio duration is sum of segments

async def test_generate_audio_quality_settings():
    """Test applying quality settings."""
    job = await create_tts_job(quality="high", sample_rate=48000)
    worker = TTSWorker(config)
    audio_path = await worker.generate_audio(job)
    # Verify audio quality matches settings

async def test_generate_audio_temp_file_cleanup():
    """Test temporary files are cleaned up."""
    job = await create_tts_job(text="Test")
    worker = TTSWorker(config)
    temp_dir = worker.temp_dir
    await worker.generate_audio(job)
    # Verify temp files cleaned up
    assert len(os.listdir(temp_dir)) == 0
```

#### 4. Audio Storage (8 tests)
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

async def test_save_audio_storage_failure():
    """Test handling storage failures."""
    audio_path = "/tmp/test_audio.mp3"
    job = await create_tts_job(storage_type="s3")
    worker = TTSWorker(config)
    # Mock S3 failure
    with patch('boto3.client') as mock_s3:
        mock_s3.side_effect = S3Error("Upload failed")
        with pytest.raises(StorageError):
            await worker.save_audio(audio_path, job)

async def test_save_audio_updates_job_metadata():
    """Test job metadata updated after storage."""
    audio_path = "/tmp/test_audio.mp3"
    job = await create_tts_job()
    worker = TTSWorker(config)
    await worker.save_audio(audio_path, job)
    await session.refresh(job)
    assert job.output_url is not None
    assert job.file_size > 0

async def test_save_audio_validates_file_exists():
    """Test validation that file exists before storage."""
    audio_path = "/nonexistent/file.mp3"
    job = await create_tts_job()
    worker = TTSWorker(config)
    with pytest.raises(FileNotFoundError):
        await worker.save_audio(audio_path, job)

async def test_save_audio_duplicate_filename():
    """Test handling duplicate filenames."""
    audio_path = "/tmp/test_audio.mp3"
    job1 = await create_tts_job(id=1)
    job2 = await create_tts_job(id=2)
    worker = TTSWorker(config)
    path1 = await worker.save_audio(audio_path, job1)
    path2 = await worker.save_audio(audio_path, job2)
    assert path1 != path2  # Different paths

async def test_save_audio_permissions():
    """Test saved files have correct permissions."""
    audio_path = "/tmp/test_audio.mp3"
    job = await create_tts_job()
    worker = TTSWorker(config)
    stored_path = await worker.save_audio(audio_path, job)
    stat_info = os.stat(stored_path)
    assert stat_info.st_mode & 0o644  # Readable

async def test_save_audio_content_type():
    """Test correct content-type for audio files."""
    audio_path = "/tmp/test_audio.mp3"
    job = await create_tts_job(storage_type="s3")
    worker = TTSWorker(config)
    await worker.save_audio(audio_path, job)
    # Verify S3 object has correct content-type: audio/mpeg
```

#### 5. Quality Validation (6 tests)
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
    # Create corrupted file
    with open(audio_path, "wb") as f:
        f.write(b"invalid audio data")
    worker = TTSWorker(config)
    is_valid = await worker.validate_audio_quality(audio_path)
    assert is_valid is False

async def test_validate_audio_sample_rate():
    """Test validation of audio sample rate."""
    audio_path = "/tmp/test_audio.mp3"
    worker = TTSWorker(config, required_sample_rate=44100)
    is_valid = await worker.validate_audio_quality(audio_path)
    # Verify sample rate matches requirement

async def test_validate_audio_bitrate():
    """Test validation of audio bitrate."""
    audio_path = "/tmp/test_audio.mp3"
    worker = TTSWorker(config, min_bitrate=128)
    is_valid = await worker.validate_audio_quality(audio_path)
    # Verify bitrate meets minimum

async def test_validate_audio_empty_file():
    """Test detection of empty audio files."""
    audio_path = "/tmp/empty.mp3"
    open(audio_path, "w").close()  # Create empty file
    worker = TTSWorker(config)
    is_valid = await worker.validate_audio_quality(audio_path)
    assert is_valid is False
```

#### 6. Error Handling & Retries (6 tests)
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

async def test_handle_provider_error():
    """Test handling TTS provider errors."""
    job = await create_tts_job()
    worker = TTSWorker(config)
    # Mock provider error
    with patch.object(worker.tts_provider, 'generate') as mock_gen:
        mock_gen.side_effect = ProviderError("API error")
        await worker.process_job(job)

    await session.refresh(job)
    assert job.status == "failed"
    assert "API error" in job.error_message

async def test_handle_storage_error():
    """Test handling storage errors."""
    job = await create_tts_job()
    worker = TTSWorker(config)
    # Mock storage error
    with patch.object(worker, 'save_audio') as mock_save:
        mock_save.side_effect = StorageError("S3 error")
        await worker.process_job(job)

    await session.refresh(job)
    assert job.status == "failed"
    assert "S3 error" in job.error_message

async def test_handle_unexpected_error():
    """Test handling unexpected errors."""
    job = await create_tts_job()
    worker = TTSWorker(config)
    # Mock unexpected error
    with patch.object(worker, 'generate_audio') as mock_gen:
        mock_gen.side_effect = Exception("Unexpected error")
        await worker.process_job(job)

    await session.refresh(job)
    assert job.status == "failed"
    assert job.retry_count == 1
```

---

## Test File Organization

```
tests/unit/workers/
└── test_tts_worker.py  (40+ tests)
```

---

## Acceptance Criteria

- [ ] ≥80% line coverage for `tts_worker.py`
- [ ] All worker lifecycle methods tested
- [ ] All error paths tested
- [ ] Retry logic thoroughly tested
- [ ] Audio quality validation tested
- [ ] Storage (local and S3) tested
- [ ] Concurrent worker safety tested
- [ ] Temporary file cleanup tested

---

**Status:** Ready for implementation
**Last Updated:** 2025-11-08
**Document Version:** 1.0
