# DD-14 Code Review Prompt: TTS Service Extraction

## Role & Context

**Elite Code Review Agent** reviewing **TTS Service Extraction** for PodForger. Ensure production-ready standalone TTS service with GPU acceleration, database-driven workflow, secure VPN connectivity, comprehensive error handling, and 80%+ test coverage.

## Required Reading

1. `docs/design/DD-14-TTS-Service-Extraction.md` - Complete specification (~3,500 lines)
2. `docs/db_datamodel.md` - `episode_segments` table with new tracking columns
3. `docs/prompts/DD-14-Implementation-Prompt.md` - Implementation guidance
4. `CLAUDE.md` - Quality standards and TDD requirements (80%+ coverage)

## Review Checklist

### 1. VibeVoice Client (2-3 hours)

**VibeVoiceClient** (`tts_service/core/vibevoice_client.py`):
- [ ] `__init__(models_dir: str, voices_dir: str)` - Path initialization and validation
- [ ] `initialize() -> None` - Model and voice loading into GPU memory
- [ ] `generate(script, voice_files, num_speakers, **kwargs) -> tuple[str, dict]` - Audio generation with metadata
- [ ] `cleanup() -> None` - GPU memory cleanup and model unloading

**Multi-Speaker Handling**:
- [ ] Accepts scripts with "Speaker 0:", "Speaker 1:" markers
- [ ] No script parsing or splitting (VibeVoice handles natively)
- [ ] Returns single audio file with all speakers mixed
- [ ] Voice files match num_speakers count
- [ ] Metadata includes: duration, num_speakers, sample_rate, generation_time

**GPU Management**:
- [ ] CUDA availability check before initialization
- [ ] Model caching to avoid repeated loading
- [ ] GPU memory monitoring and logging
- [ ] Graceful fallback error if GPU unavailable
- [ ] torch.cuda.empty_cache() on cleanup

**Error Handling**:
- [ ] FileNotFoundError → Models/voices directory missing
- [ ] ValueError → Empty script or voice count mismatch
- [ ] RuntimeError → Generation failure or GPU unavailable
- [ ] All errors logged with context

**Tests**:
- [ ] test_initialize_loads_model_and_voices()
- [ ] test_generate_creates_audio_file()
- [ ] test_generate_multi_speaker_script()
- [ ] test_generate_returns_metadata()
- [ ] test_generate_with_invalid_voices_raises_error()
- [ ] test_generate_with_empty_script_raises_error()
- [ ] test_cleanup_removes_temporary_files()
- [ ] test_generate_with_gpu_acceleration()

**Verification**:
```bash
# Run specific tests
pytest tests/unit/test_vibevoice_client.py -v --cov=tts_service/core/vibevoice_client.py

# Expected: 8 tests passing, 90%+ coverage
```

---

### 2. Audio Processor (1-2 hours)

**AudioProcessor** (`tts_service/core/audio_processor.py`):
- [ ] `normalize_audio(input_path, target_lufs=-16.0, **kwargs) -> str` - Loudness normalization
- [ ] `convert_to_mp3(input_path, bitrate="192k", sample_rate=44100) -> str` - Format conversion
- [ ] `get_metadata(audio_path) -> dict` - Metadata extraction (duration, bitrate, channels)
- [ ] `process(input_path, **kwargs) -> str` - Complete processing pipeline

**FFmpeg Integration**:
- [ ] FFmpeg availability check in `__init__`
- [ ] loudnorm filter with correct parameters (I=-16, TP=-1.5, LRA=11)
- [ ] libmp3lame codec for MP3 conversion
- [ ] Sample rate 44100Hz, stereo output (ac=2)
- [ ] Proper error handling with stderr capture
- [ ] Command logging before execution

**Audio Quality**:
- [ ] Normalization preserves audio quality
- [ ] No clipping or distortion in output
- [ ] Consistent loudness across segments
- [ ] MP3 bitrate as specified (default 192k)

**Error Handling**:
- [ ] subprocess.CalledProcessError → FFmpeg command failure
- [ ] FileNotFoundError → Input file missing
- [ ] All errors logged with stderr output

**Tests**:
- [ ] test_normalize_audio_to_target_lufs()
- [ ] test_convert_wav_to_mp3()
- [ ] test_compress_audio_to_bitrate()
- [ ] test_get_audio_metadata()
- [ ] test_process_handles_corrupt_audio_file()
- [ ] test_process_preserves_audio_quality()
- [ ] test_normalize_with_custom_target()

**Verification**:
```bash
pytest tests/unit/test_audio_processor.py -v --cov=tts_service/core/audio_processor.py
# Expected: 7 tests passing, 85%+ coverage
```

---

### 3. Episode Concatenator (1-2 hours)

**EpisodeConcatenator** (`tts_service/core/episode_concatenator.py`):
- [ ] `concatenate(segment_paths: list[str], crossfade_ms: int=500, **kwargs) -> str` - Multi-segment assembly
- [ ] `_build_ffmpeg_filter(num_segments, crossfade_sec) -> str` - Crossfade filter construction
- [ ] Handles single segment case (no crossfade)
- [ ] Applies final normalization after concatenation

**Crossfade Logic**:
- [ ] FFmpeg acrossfade filter with tri curves
- [ ] Chain multiple segments: [0:a][1:a]acrossfade → [cf1][2:a]acrossfade → [cf2]...
- [ ] Crossfade duration configurable (default 500ms)
- [ ] Final loudnorm filter after all crossfades

**Segment Ordering**:
- [ ] Respects segment order from input list
- [ ] No assumptions about segment types or structure
- [ ] Backend is responsible for ordering (TTS just processes)

**Error Handling**:
- [ ] FileNotFoundError → Missing segment file
- [ ] subprocess.CalledProcessError → FFmpeg failure
- [ ] ValueError → Empty segment list
- [ ] All errors logged with context

**Tests**:
- [ ] test_concatenate_multiple_segments_with_crossfade()
- [ ] test_concatenate_single_segment()
- [ ] test_concatenate_applies_final_normalization()
- [ ] test_concatenate_respects_segment_order()
- [ ] test_concatenate_handles_missing_file()
- [ ] test_concatenate_with_custom_crossfade_duration()

**Verification**:
```bash
pytest tests/unit/test_episode_concatenator.py -v --cov=tts_service/core/episode_concatenator.py
# Expected: 6 tests passing, 85%+ coverage
```

---

### 4. Database Layer (1-2 hours)

**Database** (`tts_service/db/database.py`):
- [ ] `connect() -> None` - Async connection pool with asyncpg
- [ ] `poll_for_work() -> Optional[dict]` - FOR UPDATE SKIP LOCKED query
- [ ] `update_segment_status(segment_id, status, **kwargs) -> None` - Status updates
- [ ] `get_episode_completion_status(episode_id) -> dict` - Check all segments done
- [ ] `get_segment_audio_paths(episode_id) -> list[str]` - Get paths for concatenation

**Query Patterns**:
- [ ] SELECT ... FOR UPDATE SKIP LOCKED prevents duplicate processing
- [ ] ORDER BY episode_id, sequence_number for correct segment order
- [ ] LIMIT 1 ensures one segment per poll
- [ ] WHERE status = 'pending' filters work items
- [ ] Transaction COMMIT after status update, BEFORE long operations

**Connection Management**:
- [ ] Async connection pool (asyncpg)
- [ ] Pool size configuration from environment
- [ ] Connection retry logic with exponential backoff
- [ ] Proper connection cleanup on shutdown
- [ ] Pool exhaustion handling

**Security**:
- [ ] Uses restricted `tts_service_user` credentials
- [ ] Parameterized queries (no string concatenation)
- [ ] No raw SQL with user input
- [ ] Limited table access (SELECT on podcasts/episodes/casters, SELECT+UPDATE on episode_segments)

**Error Handling**:
- [ ] asyncpg.PostgresError → Database connection/query errors
- [ ] Connection retry with backoff
- [ ] All errors logged with query context

**Verification**:
```bash
# Test database connection and queries
pytest tests/integration/test_database.py -v

# Verify restricted user permissions
psql -U tts_service_user -d podforger -c "\du tts_service_user"
# Expected: Only specified permissions, no superuser
```

---

### 5. Segment Processor (2-3 hours)

**SegmentProcessor** (`tts_service/worker/segment_processor.py`):
- [ ] `poll_for_work() -> Optional[dict]` - Poll database via Database class
- [ ] `process_segment(segment: dict) -> None` - Complete processing pipeline
- [ ] `_update_progress(segment_id, stage, percent) -> None` - Progress tracking
- [ ] `_handle_segment_error(segment_id, error) -> None` - Error handling with retry

**Processing Pipeline**:
- [ ] 1. Update status to 'generating', set processing_stage='queued', COMMIT transaction
- [ ] 2. Generate audio via VibeVoice (processing_stage='vibevoice_generation', progress_percent=30)
- [ ] 3. Process audio via AudioProcessor (processing_stage='ffmpeg_processing', progress_percent=60)
- [ ] 4. Store file via FileStorage (processing_stage='storage_upload', progress_percent=90)
- [ ] 5. Update segment with audio_file_path, audio_duration_seconds, status='done', processing_stage='done', progress_percent=100
- [ ] 6. Check if episode complete → trigger concatenation if all segments done

**Retry Logic**:
- [ ] Increment retry_count on error
- [ ] Retry 1-2: Reset status to 'pending', store error_message
- [ ] Retry 3: Mark status='failed' permanently, log final error
- [ ] Exponential backoff between retries (not implemented in processor, handled by polling delay)

**Episode Concatenation Trigger**:
- [ ] After each segment completion, query episode completion status
- [ ] If all segments done (status='done'), fetch all audio paths in correct order
- [ ] Concatenate via EpisodeConcatenator
- [ ] Update episode table with final audio_file_path, total_duration, status='completed'
- [ ] Handle concatenation errors without failing individual segments

**Error Handling**:
- [ ] VibeVoice errors → Retry or mark failed
- [ ] AudioProcessor errors → Retry or mark failed
- [ ] Storage errors → Retry or mark failed
- [ ] Database errors → Log and continue (don't crash worker)
- [ ] All errors logged with full context (segment_id, episode_id, error details)

**Tests**:
- [ ] test_poll_for_work_returns_pending_segment()
- [ ] test_poll_for_work_respects_for_update_skip_locked()
- [ ] test_poll_for_work_returns_none_when_empty()
- [ ] test_process_segment_updates_status_to_generating()
- [ ] test_process_segment_generates_audio()
- [ ] test_process_segment_stores_file()
- [ ] test_process_segment_updates_to_done()
- [ ] test_process_segment_retries_on_failure()
- [ ] test_process_segment_marks_failed_after_3_retries()
- [ ] test_check_episode_complete_triggers_concatenation()

**Verification**:
```bash
pytest tests/unit/test_segment_processor.py -v --cov=tts_service/worker/segment_processor.py
# Expected: 10 tests passing, 85%+ coverage
```

---

### 6. Worker Main Loop (1 hour)

**Worker Main** (`tts_service/worker/main.py`):
- [ ] `main() -> None` - Entry point with component initialization
- [ ] Infinite loop with asyncio.sleep(5) when no work
- [ ] Graceful shutdown on SIGTERM/SIGINT
- [ ] Error handling doesn't crash worker
- [ ] Component cleanup on shutdown

**Initialization**:
- [ ] Load settings from environment
- [ ] Initialize VibeVoiceClient with models/voices paths
- [ ] Initialize AudioProcessor
- [ ] Initialize EpisodeConcatenator
- [ ] Initialize Database connection
- [ ] Initialize FileStorage
- [ ] Create SegmentProcessor with all components

**Loop Behavior**:
- [ ] Poll for work via SegmentProcessor
- [ ] If segment found: Process immediately
- [ ] If no segment: Sleep 5 seconds before next poll
- [ ] Continue on error (log but don't crash)

**Shutdown Handling**:
- [ ] Signal handler for SIGTERM/SIGINT
- [ ] Graceful component cleanup (VibeVoice GPU memory, DB connections)
- [ ] Log shutdown event

**Verification**:
```bash
# Start worker
python -m tts_service.worker.main

# Expected: Logs show initialization, polling starts
# No crashes, clean shutdown on Ctrl+C
```

---

### 7. Docker Configuration (1-2 hours)

**Dockerfile** (`tts_service/Dockerfile`):
- [ ] NVIDIA GPU runtime base image or runtime specification
- [ ] Python 3.11+ installation
- [ ] FFmpeg installation (apt-get install ffmpeg)
- [ ] Requirements installation (pip install -r requirements.txt)
- [ ] Working directory set to /app
- [ ] CMD runs worker main loop

**docker-compose.yml** (Development):
- [ ] Service: tts-service
- [ ] Build: ./tts_service
- [ ] Runtime: nvidia (GPU acceleration)
- [ ] Environment: DATABASE_URL, STORAGE_BACKEND=local, VIBEVOICE_MODELS_DIR, VIBEVOICE_VOICES_DIR
- [ ] Volumes: ./tts_service:/app (hot reload), ./storage:/app/storage, models/voices mounts
- [ ] Deploy resources: nvidia.com/gpu=1

**docker-compose.prod.yml** (Production):
- [ ] Same as development but without hot reload volume
- [ ] DATABASE_URL uses Tailscale VPN IP (100.x.x.x)
- [ ] STORAGE_BACKEND=s3 (future)
- [ ] Restart policy: unless-stopped

**GPU Configuration**:
- [ ] NVIDIA Container Toolkit installed on host
- [ ] nvidia-smi works inside container
- [ ] CUDA available in Python (torch.cuda.is_available() == True)

**Verification**:
```bash
# Build image
docker build -t podforger-tts:latest tts_service/

# Test GPU access
docker run --rm --runtime=nvidia podforger-tts:latest python -c "import torch; print(torch.cuda.is_available())"
# Expected: True

# Start service
docker-compose up -d tts-service

# Check logs
docker-compose logs -f tts-service
# Expected: Initialization logs, polling starts
```

---

### 8. File Storage (30 min)

**FileStorage** (`tts_service/storage/file_storage.py`):
- [ ] `save(file_path: str, destination_key: str) -> str` - Save file with path structure
- [ ] `get_url(key: str) -> str` - Get file URL/path
- [ ] Path structure: `/podcast_{id}/episode_{id}/segment_{type}_{id}.mp3`
- [ ] Directory creation with proper permissions
- [ ] File copy/move operation

**Path Structure**:
- [ ] Hierarchical: `/podcast_123/episode_456/segment_intro_789.mp3`
- [ ] Easy navigation and debugging
- [ ] Supports both local and S3 (future)

**Verification**:
```bash
# Check storage structure
ls -R storage/
# Expected: podcast_X/episode_Y/segment_*.mp3 files
```

---

### 9. Security (1 hour)

**Database User Permissions**:
- [ ] Restricted user `tts_service_user` created
- [ ] GRANT SELECT ON podcasts, episodes, casters
- [ ] GRANT SELECT, UPDATE (specific columns) ON episode_segments
- [ ] NO access to users, api_keys, sensitive tables
- [ ] NO DELETE or INSERT permissions
- [ ] NO superuser privileges

**VPN Security (Production)**:
- [ ] Tailscale installed on home server and cloud VPS
- [ ] Database connection uses Tailscale IP (100.x.x.x)
- [ ] PostgreSQL not exposed to public internet
- [ ] Firewall rules block external access to PostgreSQL port

**Input Validation**:
- [ ] No raw SQL with string concatenation
- [ ] Parameterized queries only
- [ ] Path traversal prevention in file storage
- [ ] Script content validation (non-empty, reasonable length)

**Logging Security**:
- [ ] No sensitive data in logs (passwords, API keys)
- [ ] No script content in logs (could contain sensitive topics)
- [ ] Error messages don't expose internal paths

**Security Tests**:
- [ ] test_unauthorized_database_access_denied()
- [ ] test_path_traversal_prevented_in_storage()
- [ ] test_sql_injection_prevented()

**Verification**:
```bash
# Test restricted permissions
psql -U tts_service_user -d podforger -c "SELECT * FROM users;"
# Expected: ERROR: permission denied

psql -U tts_service_user -d podforger -c "DELETE FROM episode_segments WHERE id=1;"
# Expected: ERROR: permission denied

# Check VPN connection (production)
tailscale status
# Expected: Both home server and cloud VPS connected
```

---

### 10. Observability (1 hour)

**Logging**:
- [ ] Structlog configured with JSON output
- [ ] All operations logged:
  - segment_polled: segment_id, episode_id
  - status_updated: segment_id, status, processing_stage
  - vibevoice_generation_started: segment_id, script_length
  - audio_generated: segment_id, duration, generation_time
  - audio_processing_started: segment_id
  - audio_normalized: segment_id
  - audio_converted: segment_id
  - file_stored: segment_id, path
  - segment_completed: segment_id, total_time
  - segment_failed: segment_id, error, retry_count
  - episode_concatenation_started: episode_id, num_segments
  - episode_concatenation_completed: episode_id, total_duration
- [ ] Error logging includes full context (stack trace, segment_id, error message)
- [ ] No sensitive data in logs

**Log Format**:
```json
{
  "event": "audio_generated",
  "segment_id": 123,
  "episode_id": 45,
  "duration": 125.5,
  "generation_time": 12.3,
  "timestamp": "2025-10-28T10:30:45Z",
  "level": "info"
}
```

**Metrics** (Future - Prometheus):
- [ ] tts_segments_processed_total (counter)
- [ ] tts_generation_duration_seconds (histogram)
- [ ] tts_segment_failures_total (counter)
- [ ] tts_episode_concatenation_duration_seconds (histogram)

**Verification**:
```bash
# Check logs contain expected fields
docker-compose logs tts-service | grep "segment_completed"

# Verify JSON format
docker-compose logs tts-service | tail -1 | jq .
# Expected: Valid JSON with event, segment_id, timestamp, level
```

---

### 11. Integration Testing (1-2 hours)

**Complete Workflow Test**:
- [ ] Insert test segments into database
- [ ] TTS service polls and processes segments
- [ ] Audio files generated in correct location
- [ ] Database status updated correctly
- [ ] Episode concatenation triggered when all segments done
- [ ] Final episode MP3 created

**Test Files**:
- [ ] tests/integration/test_tts_workflow.py

**Test Scenarios**:
- [ ] test_complete_episode_generation_workflow()
- [ ] test_parallel_segment_processing()
- [ ] test_episode_concatenation_after_all_segments_done()
- [ ] test_progress_tracking_updates()
- [ ] test_database_connection_retry_on_failure()

**Manual Test**:
```bash
# 1. Insert test segments
psql -d podforger -c "
INSERT INTO episode_segments (episode_id, segment_type, sequence_number, script, caster_ids, status)
VALUES
  (1, 'intro', 1, 'Speaker 0: Welcome!', ARRAY[1], 'pending'),
  (1, 'topic', 2, 'Speaker 0: Topic 1.', ARRAY[1], 'pending'),
  (1, 'outro', 3, 'Speaker 0: Goodbye!', ARRAY[1], 'pending');
"

# 2. Start TTS service
docker-compose up -d tts-service

# 3. Watch processing
docker-compose logs -f tts-service

# 4. Verify completion
psql -d podforger -c "SELECT id, segment_type, status, processing_stage, progress_percent FROM episode_segments WHERE episode_id=1;"
# Expected: All status='done', processing_stage='done', progress_percent=100

psql -d podforger -c "SELECT status, audio_file_path FROM episodes WHERE id=1;"
# Expected: status='completed', audio_file_path='/podcast_X/episode_1/episode_1_complete.mp3'

# 5. Verify files
ls -lh storage/podcast_*/episode_1/
# Expected: 3 segment MP3s + 1 episode_1_complete.mp3
```

**Verification**:
```bash
pytest tests/integration/ -v --cov=tts_service --cov-report=term-missing
# Expected: 5 tests passing
```

---

### 12. Test Coverage (1 hour)

**Test Files**:
- [ ] tests/unit/test_vibevoice_client.py - 8 tests
- [ ] tests/unit/test_audio_processor.py - 7 tests
- [ ] tests/unit/test_episode_concatenator.py - 6 tests
- [ ] tests/unit/test_segment_processor.py - 10 tests
- [ ] tests/integration/test_tts_workflow.py - 5 tests

**Coverage Requirements**:
- [ ] Overall coverage ≥80%
- [ ] VibeVoiceClient coverage ≥90%
- [ ] AudioProcessor coverage ≥85%
- [ ] EpisodeConcatenator coverage ≥85%
- [ ] SegmentProcessor coverage ≥85%
- [ ] No untested critical paths
- [ ] All edge cases covered (empty input, missing files, errors, retries)

**Verification**:
```bash
pytest tests/ --cov=tts_service --cov-report=term-missing --cov-report=html
# Expected: ≥80% coverage, detailed report in htmlcov/index.html

# Check specific modules
pytest tests/unit/test_vibevoice_client.py --cov=tts_service/core/vibevoice_client.py --cov-report=term-missing
# Expected: ≥90% coverage
```

---

### 13. Code Quality (1 hour)

**Type Hints**:
- [ ] All function parameters have type annotations
- [ ] All return types specified
- [ ] Optional types used where appropriate (Optional[dict], Optional[str])
- [ ] No `Any` types without justification
- [ ] Generic types used correctly (list[str], dict[str, Any])

**Docstrings**:
- [ ] All public methods have docstrings
- [ ] Google-style docstring format
- [ ] Parameters documented (Args section)
- [ ] Return values documented (Returns section)
- [ ] Exceptions documented (Raises section)
- [ ] Examples included for complex methods

**Code Style**:
- [ ] Consistent naming (snake_case for Python)
- [ ] No TODO comments
- [ ] No placeholder implementations
- [ ] No commented-out code
- [ ] Proper error handling (no bare except)
- [ ] Descriptive variable names

**Linting**:
```bash
cd tts_service
ruff check .
# Expected: No errors

black --check .
# Expected: No formatting changes needed

mypy .
# Expected: No type errors
```

---

## Review Process

### Automated Checks
```bash
# Run all tests
pytest tests/ -v --cov=tts_service --cov-report=term-missing

# Expected: 36 tests passing, ≥80% coverage

# Run linting
cd tts_service
ruff check .
black --check .
mypy .

# Expected: No errors
```

### Functional Testing
```bash
# Start TTS service
docker-compose up -d tts-service

# Test scenario 1: Single segment processing
psql -d podforger -c "INSERT INTO episode_segments (episode_id, segment_type, sequence_number, script, caster_ids, status) VALUES (1, 'intro', 1, 'Speaker 0: Test', ARRAY[1], 'pending');"
# Watch logs: docker-compose logs -f tts-service
# Expected: Segment processed, status='done', audio file created

# Test scenario 2: Complete episode with concatenation
psql -d podforger -c "
INSERT INTO episode_segments (episode_id, segment_type, sequence_number, script, caster_ids, status) VALUES
  (2, 'intro', 1, 'Speaker 0: Hello!', ARRAY[1], 'pending'),
  (2, 'topic', 2, 'Speaker 0: Topic.', ARRAY[1], 'pending'),
  (2, 'outro', 3, 'Speaker 0: Bye!', ARRAY[1], 'pending');
"
# Expected: All segments processed, episode concatenated, episode.status='completed'

# Test scenario 3: Error handling
psql -d podforger -c "INSERT INTO episode_segments (episode_id, segment_type, sequence_number, script, caster_ids, status) VALUES (3, 'intro', 1, '', ARRAY[1], 'pending');"
# Expected: Error logged, retry_count incremented, status='pending' (retry) or 'failed' (after 3 attempts)
```

### Integration Testing
```bash
# Complete workflow test
# 1. Backend creates segments
# 2. TTS service processes segments
# 3. Episode concatenated
# 4. Backend can retrieve final episode audio

# Manual verification:
ls -R storage/
# Expected: podcast_*/episode_*/segment_*.mp3 + episode_*_complete.mp3
```

---

## Success Criteria

**All checks must pass**:

1. ✅ VibeVoice client generates multi-speaker audio correctly
2. ✅ Audio processor normalizes and converts to MP3
3. ✅ Episode concatenator assembles with crossfade
4. ✅ Database polling uses FOR UPDATE SKIP LOCKED
5. ✅ Segment processor handles complete pipeline
6. ✅ Worker loop runs continuously without crashes
7. ✅ Progress tracking updates in database
8. ✅ 3-retry logic handles failures
9. ✅ Episode concatenation triggers automatically
10. ✅ File storage saves with correct path structure
11. ✅ Docker builds successfully with GPU runtime
12. ✅ Security: Restricted database user permissions
13. ✅ Security: VPN (Tailscale) configured for production
14. ✅ Test coverage ≥80%
15. ✅ All 36 tests passing
16. ✅ Observability: Structured logging implemented
17. ✅ Code quality: Type hints, docstrings, linting passes
18. ✅ Backend migration: Old TTS code removed

---

## Common Issues to Check

### Critical Issues (Must Fix)
- [ ] Missing FOR UPDATE SKIP LOCKED in database polling (causes duplicate processing)
- [ ] No transaction COMMIT before long operations (holds database locks)
- [ ] Hardcoded paths instead of environment variables
- [ ] GPU memory not released after processing
- [ ] No retry logic for transient failures
- [ ] Missing final normalization after concatenation
- [ ] Segment order not respected in concatenation
- [ ] Test coverage <80%
- [ ] Failing tests
- [ ] Missing type hints
- [ ] TODO comments in implementation
- [ ] Restricted database user has excessive permissions

### Important Issues (Should Fix)
- [ ] Suboptimal FFmpeg commands (missing optimization flags)
- [ ] Missing docstrings
- [ ] Inconsistent error logging
- [ ] Missing edge case tests (empty input, corrupt audio, etc.)
- [ ] Inadequate progress tracking updates
- [ ] No health check endpoint
- [ ] Docker image not optimized (large size)

### Nice-to-Have Improvements
- [ ] Prometheus metrics for monitoring
- [ ] S3 storage implementation (currently local only)
- [ ] Concurrent segment processing (currently one at a time)
- [ ] WebSocket progress updates to frontend
- [ ] Audio quality metrics (PESQ, VISQOL)

---

## Review Timeline

**Total Time**: 12-15 hours

| Section | Time |
|---------|------|
| VibeVoice Client Review | 2-3h |
| Audio Processor Review | 1-2h |
| Episode Concatenator Review | 1-2h |
| Database Layer Review | 1-2h |
| Segment Processor Review | 2-3h |
| Worker Main Loop Review | 1h |
| Docker Configuration Review | 1-2h |
| Security Review | 1h |
| Observability Review | 1h |
| Integration Testing | 1-2h |
| Test Coverage Review | 1h |
| Code Quality Review | 1h |

---

## References

- **Design Document**: `docs/design/DD-14-TTS-Service-Extraction.md`
- **Implementation Prompt**: `docs/prompts/DD-14-Implementation-Prompt.md`
- **Database Schema**: `docs/db_datamodel.md`
- **Quality Standards**: `CLAUDE.md`

---

**Review Mindset**: Look for production readiness, security vulnerabilities, performance bottlenecks, and correctness. Flag issues clearly but constructively. The goal is a robust, secure, performant TTS service with 80%+ test coverage and comprehensive error handling.
