# DD-F007-TTS-CodeReview.md

**TTS Service Enhancement - Code Review Prompt**

---

## Document Information

- **Document ID**: DD-F007-TTS-CodeReview
- **Version**: 1.0
- **Last Updated**: 2025-11-08
- **Status**: Ready for Use
- **Review Scope**: All 3 Phases (Phase 1, Phase 2, Phase 3)
- **Related Documents**:
  - DD-F007-TTS-Phase1-Core-Architecture.md
  - DD-F007-TTS-Phase2-Quality-Operations.md
  - DD-F007-TTS-Phase3-Provider-Extensibility.md
  - DD-F007-TTS-Implementation.md

---

## Code Review Objectives

### Purpose

This code review ensures the TTS Service Enhancement implementation meets quality, security, and performance standards across all 3 phases before production deployment.

### Review Scope

**Phase 1: Core Architecture**
- Dual model loading bug fix
- Storage abstraction layer
- Job type architecture
- Voice database storage
- Testing tool implementation

**Phase 2: Quality & Operations**
- Progress tracking
- Audio validation with auto-retry
- Priority queue system
- Worker monitoring
- Multi-worker setup

**Phase 3: Provider Extensibility**
- TTSProvider abstraction
- VibeVoiceProvider implementation
- Provider factory with caching
- Per-podcast provider configuration

### Review Criteria

- ✅ All 133+ tests pass with 80%+ coverage
- ✅ TDD discipline followed (tests before implementation)
- ✅ No security vulnerabilities introduced
- ✅ Performance requirements met (7GB VRAM, not 14GB)
- ✅ Backward compatibility maintained
- ✅ Documentation updated
- ✅ Production-ready code quality

---

## Phase 1 Code Review

### 1.1 Dual Model Loading Fix

**Critical Check**: VRAM usage reduced from 14GB to 7GB

**Review Checklist**:
- [ ] `api_server.py` does NOT instantiate VibeVoiceClient
- [ ] `api_server.py` does NOT call `load_model()`
- [ ] API server startup only initializes database connections
- [ ] Worker still loads model correctly
- [ ] Test confirms API server doesn't load model
- [ ] VRAM usage measured before/after (document in PR)

**Code Example** (Expected):
```python
# api_server.py
@app.on_event("startup")
async def startup():
    await initialize_tts_jobs_api()  # ✅ Database only
    # ❌ NO VibeVoiceClient initialization here
```

**Validation**:
```bash
# Start API server + 1 worker
docker-compose up -d tts-api tts-worker-1

# Check VRAM
nvidia-smi --query-gpu=memory.used --format=csv,noheader
# Should show ~7GB (not 14GB)
```

### 1.2 Storage Abstraction

**Review Checklist**:
- [ ] `StorageService` abstract class properly defined
- [ ] `LocalStorageService` fully implemented
- [ ] `MinIOStorageService` implemented (not stub)
- [ ] `StorageFactory.create()` uses STORAGE_TYPE environment variable
- [ ] All 4 methods implemented: `save`, `get_download_url`, `delete`, `exists`
- [ ] File paths validated (no directory traversal vulnerabilities)
- [ ] MinIO credentials from environment (not hardcoded)
- [ ] Error handling for network failures (MinIO)
- [ ] 20+ unit tests for storage service
- [ ] Integration test with real MinIO instance

**Security Check**:
```python
# ❌ WRONG: Directory traversal vulnerability
await storage.save("/tmp/audio.wav", key="../../etc/passwd")

# ✅ RIGHT: Sanitize keys
def _sanitize_key(key: str) -> str:
    # Remove .. and leading /
    key = key.replace("..", "").lstrip("/")
    return key
```

**Performance Check**:
- [ ] Large files (100MB+) handled via streaming, not full load
- [ ] MinIO multipart upload used for files > 5MB
- [ ] Temporary files cleaned up after upload

### 1.3 Job Types Architecture

**Database Review**:
- [ ] Migration adds `job_type` column with default 'segment_generation'
- [ ] Migration adds `episode_id` column (nullable, FK to episodes)
- [ ] Migration makes `segment_id` nullable
- [ ] Check constraint validates job_type values
- [ ] Migration rollback tested successfully

**Code Review**:
- [ ] Worker handles both job types correctly
- [ ] Concatenation job logic implemented (not stub)
- [ ] FFmpeg concat with crossfades working
- [ ] Segment order preserved during concatenation
- [ ] Error handling for missing segments
- [ ] Tests cover both job types
- [ ] Tests cover edge cases (0 segments, 1 segment, 100 segments)

**Validation Query**:
```sql
-- Verify job types working
SELECT job_type, COUNT(*)
FROM tts_jobs
GROUP BY job_type;

-- Expected: Both segment_generation and episode_concatenation present
```

### 1.4 Voice Database Storage

**Security Review** (CRITICAL):
- [ ] Admin-only endpoint (requires admin role)
- [ ] File type validation (audio/wav, audio/mp3, audio/ogg)
- [ ] File size validation (max from config, not hardcoded)
- [ ] MIME type verification (not just extension check)
- [ ] No SQL injection in voice queries (parameterized)
- [ ] Binary data properly escaped in database
- [ ] Voice sample download requires authentication

**Code Review**:
- [ ] Upload endpoint validates file type and size
- [ ] Voice sample stored in database (BYTEA column)
- [ ] `has_voice_sample` flag updated correctly
- [ ] `voice_sample_uri` stores correct path
- [ ] Download endpoint streams binary data
- [ ] Content-Type header set correctly
- [ ] Tests cover upload, download, invalid files

**Test Example**:
```python
# ✅ Should have this test
async def test_upload_rejects_non_audio_file(admin_client):
    files = {"file": ("virus.exe", b"MZ...", "application/exe")}
    response = await admin_client.post("/api/v1/admin/casters-ref/1/voice-sample", files=files)
    assert response.status_code == 400
    assert "Invalid audio format" in response.json()["detail"]
```

### 1.5 Testing Tool

**Review Checklist**:
- [ ] CLI tool (scripts/test_tts.py) executable
- [ ] `list-voices` command works
- [ ] `generate` command creates audio file
- [ ] `test-storage` command verifies upload/download
- [ ] Error messages user-friendly
- [ ] Help text clear and complete
- [ ] Tests for CLI commands

---

## Phase 2 Code Review

### 2.1 Progress Tracking

**Database Review**:
- [ ] `progress_percent` column added (INTEGER, 0-100 constraint)
- [ ] Default value 0
- [ ] Check constraint validates range

**Code Review**:
- [ ] Progress updates use 5% threshold (reduces DB writes)
- [ ] 100% update always written (even if < 5% change)
- [ ] Progress callback integrated with VibeVoiceClient
- [ ] Database update is async (doesn't block generation)
- [ ] Tests verify threshold logic (0, 2, 5, 7, 10 → only writes 0, 5, 10)
- [ ] API endpoint for progress polling implemented

**Performance Check**:
```python
# ✅ Good: Threshold reduces DB writes
if percent == 100 or abs(percent - current_progress) >= 5:
    await update_progress_in_db(job_id, percent)

# ❌ Bad: Every 1% writes to DB (100 writes per job!)
await update_progress_in_db(job_id, percent)
```

### 2.2 Audio Validation

**Review Checklist**:
- [ ] `AudioValidator` class implements all 8 checks:
  - File existence
  - File size > 0
  - Duration validation (0.1s to 600s)
  - Sample rate validation (24000, 44100, 48000)
  - Silence detection (< 50% threshold)
  - Clipping detection (< 1% threshold)
  - Audio integrity (ffprobe succeeds)
  - Corruption detection
- [ ] FFmpeg/ffprobe used correctly
- [ ] Validation errors descriptive
- [ ] Auto-retry logic (max 3 attempts)
- [ ] Retry count tracked in database
- [ ] Tests cover all validation checks
- [ ] Tests verify auto-retry behavior

**Edge Cases**:
```python
# ✅ Should handle edge cases
async def test_validation_empty_file():
    # 0-byte file
    Path("/tmp/empty.wav").touch()
    result = await validator.validate("/tmp/empty.wav")
    assert result.is_valid == False
    assert "empty" in result.error_message.lower()

async def test_validation_corrupted_file():
    # Random bytes (not audio)
    Path("/tmp/corrupt.wav").write_bytes(os.urandom(1000))
    result = await validator.validate("/tmp/corrupt.wav")
    assert result.is_valid == False
```

**Security Check**:
- [ ] No command injection via ffprobe (use subprocess with list, not shell=True)
- [ ] File paths validated (no ../.. injection)

### 2.3 Priority Queue

**Database Review**:
- [ ] `priority` column added (INTEGER, 1-10 constraint)
- [ ] Default value 5 (medium priority)
- [ ] Index on (status, priority, submitted_at) for efficient polling

**Code Review**:
- [ ] Job polling query orders by priority ASC (1 = highest)
- [ ] Age-based boost formula implemented correctly
- [ ] Concatenation jobs inherit priority from segments
- [ ] Priority passed through API (validated 1-10)
- [ ] Tests verify priority ordering
- [ ] Tests verify age boost prevents starvation

**Polling Query Review**:
```sql
-- ✅ Correct query (priority first, then age)
SELECT *
FROM tts_jobs
WHERE status = 'pending'
ORDER BY priority ASC, submitted_at ASC
LIMIT 1
FOR UPDATE SKIP LOCKED

-- ❌ Wrong: Age only (ignores priority)
ORDER BY submitted_at ASC
```

### 2.4 Worker Monitoring

**Database Review**:
- [ ] `tts_workers` table created with all columns
- [ ] `last_heartbeat` indexed for stuck worker queries
- [ ] Cascade delete on worker_id cleanup

**Code Review**:
- [ ] Heartbeat sent every 30 seconds
- [ ] GPU metrics collected (pynvml or nvidia-smi)
- [ ] Stuck worker detection (> 5 minutes no heartbeat)
- [ ] Worker status updated correctly (idle, processing, error)
- [ ] Jobs processed counter incremented
- [ ] Cleanup on worker shutdown
- [ ] Tests verify heartbeat loop
- [ ] Tests verify stuck detection

**Performance Check**:
```python
# ✅ Efficient: Batch heartbeat with metrics
await db.execute("""
    UPDATE tts_workers
    SET last_heartbeat = NOW(),
        gpu_memory_used_gb = $1,
        jobs_processed_total = $2
    WHERE worker_id = $3
""", gpu_mem, jobs_count, worker_id)

# ❌ Inefficient: 3 separate queries
```

### 2.5 Multi-Worker Setup

**Docker Compose Review**:
- [ ] 4 workers defined (worker-1, worker-2, worker-3, worker-4)
- [ ] Unique WORKER_ID environment variables
- [ ] All workers use same GPU (GPU_DEVICE=0)
- [ ] Resource limits set (avoid OOM)
- [ ] Restart policy configured
- [ ] Health checks enabled

**Integration Test**:
```bash
# ✅ Required validation
docker-compose up -d tts-worker-1 tts-worker-2 tts-worker-3 tts-worker-4

# Check all workers registered
psql -d podforger -c "SELECT worker_id, status FROM tts_workers;"
# Expected: 4 rows (worker_1, worker_2, worker_3, worker_4)

# Check VRAM usage
nvidia-smi
# Expected: ~7GB (not 28GB = 4 workers × 7GB)
```

**Concurrency Test**:
```python
# ✅ Test concurrent processing
async def test_4_workers_process_4_jobs_concurrently():
    # Insert 4 jobs
    for i in range(4):
        await create_job(text=f"Job {i}")

    # Wait for completion (max 5 minutes)
    await asyncio.sleep(300)

    # Assert: All 4 completed
    completed = await db.fetch("SELECT COUNT(*) FROM tts_jobs WHERE status = 'completed'")
    assert completed[0]['count'] == 4
```

---

## Phase 3 Code Review

### 3.1 TTSProvider Abstraction

**Code Review**:
- [ ] `TTSProvider` properly abstract (cannot instantiate)
- [ ] All abstract methods defined with type hints
- [ ] Docstrings complete and accurate
- [ ] `TTSCapability` enum complete
- [ ] `VoiceMetadata` Pydantic model validated
- [ ] `TTSGenerationRequest` validated
- [ ] `TTSGenerationResult` handles success and failure
- [ ] Provider exceptions defined and documented
- [ ] Tests verify abstract nature
- [ ] Tests verify cannot subclass without implementing all methods

**Type Safety**:
```python
# ✅ All methods properly typed
async def generate(
    self,
    request: TTSGenerationRequest,
    progress_callback: Optional[Callable[[int], Awaitable[None]]] = None
) -> TTSGenerationResult:
    pass

# ❌ Missing type hints
async def generate(self, request, progress_callback=None):
    pass
```

### 3.2 VibeVoiceProvider

**Code Review**:
- [ ] Wraps existing VibeVoiceClient (not duplicate code)
- [ ] All abstract methods implemented
- [ ] Voice listing from database working
- [ ] Voice validation working
- [ ] Progress callback forwarded to VibeVoiceClient
- [ ] Cost estimation returns 0.0 (free)
- [ ] Cleanup releases GPU memory
- [ ] Tests mock VibeVoiceClient (don't load real model)
- [ ] Integration test with real model (GPU required)

**Backward Compatibility**:
```python
# ✅ Existing functionality preserved
# Before Phase 3:
client = VibeVoiceClient(model_version="7b")
client.generate(text, voice_sample, output)

# After Phase 3 (via provider):
provider = VibeVoiceProvider(config={"model_version": "7b"})
await provider.initialize()
result = await provider.generate(request)
# Same result, different interface
```

### 3.3 Provider Factory

**Code Review**:
- [ ] Provider registry pattern implemented
- [ ] Factory creates providers by name
- [ ] Caching works correctly (same config → same instance)
- [ ] Cache invalidation on config change
- [ ] `create_provider_for_podcast()` queries database
- [ ] Cleanup all providers on shutdown
- [ ] Tests verify registry
- [ ] Tests verify caching behavior
- [ ] Tests verify podcast-based creation

**Cache Key Logic**:
```python
# ✅ Correct: Hash includes all config
cache_key = f"{provider_name}:{self._config_hash(config or {})}"

# ❌ Wrong: Cache key ignores config (1.5b and 7b share instance!)
cache_key = f"{provider_name}"
```

### 3.4 Database Migration

**Review Checklist**:
- [ ] Migration adds 3 columns: `tts_provider`, `tts_model_version`, `tts_provider_config`
- [ ] Defaults: provider='vibevoice', model='7b', config='{}'
- [ ] Check constraint for valid providers
- [ ] Index on tts_provider column
- [ ] Column comments added
- [ ] Rollback tested successfully
- [ ] All existing podcasts get default values

**Validation**:
```sql
-- After migration
SELECT
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE tts_provider = 'vibevoice') as vibevoice_count
FROM podcasts;

-- Expected: total = vibevoice_count (all podcasts use vibevoice)
```

### 3.5 Worker Integration

**Code Review**:
- [ ] Worker uses `ProviderFactory.create_provider_for_podcast()`
- [ ] Provider instance cached across jobs for same podcast
- [ ] Existing podcasts continue working (vibevoice default)
- [ ] No breaking changes to worker API
- [ ] Tests verify factory integration
- [ ] Tests verify backward compatibility

**Performance Validation**:
```bash
# Process 100 jobs for same podcast
for i in {1..100}; do
    curl -X POST http://localhost:8000/api/v1/tts/jobs -d '{"podcast_id": 1, "text": "Test"}'
done

# Check factory cache hits (should be 99%)
docker-compose logs tts-worker | grep "Provider cache hit"
```

---

## Cross-Phase Quality Standards

### Code Quality

**Required Standards**:
- [ ] PEP 8 compliant (run `flake8 tts_service/`)
- [ ] Type hints on all public functions
- [ ] Docstrings in Google style
- [ ] No TODO comments in production code
- [ ] No commented-out code
- [ ] No print() statements (use logging)
- [ ] No hardcoded paths or credentials
- [ ] Async/await used correctly (no blocking calls)

**Linting**:
```bash
# Must pass without errors
flake8 tts_service/ --max-line-length=100
mypy tts_service/ --strict
pylint tts_service/ --fail-under=8.0
```

### Security Review

**Critical Checks**:
- [ ] No SQL injection (all queries parameterized)
- [ ] No command injection (subprocess with list, not shell=True)
- [ ] No directory traversal (sanitize file paths)
- [ ] API keys from environment (not database or hardcoded)
- [ ] Admin endpoints require admin role
- [ ] File uploads validated (type, size, content)
- [ ] No sensitive data in logs
- [ ] MinIO credentials from environment

**Security Test**:
```python
# ✅ Required security test
async def test_storage_prevents_directory_traversal():
    storage = LocalStorageService(base_dir="/tmp/storage")

    # Attempt to write outside storage directory
    uri = await storage.save("/tmp/test.wav", key="../../../etc/passwd")

    # Should be sanitized to /tmp/storage/etc/passwd (safe)
    assert "/tmp/storage" in uri
    assert "../" not in uri
```

### Performance Review

**Benchmarks Required**:
- [ ] VRAM usage: 7GB (not 14GB) ✅
- [ ] Provider initialization: < 30 seconds ✅
- [ ] Audio generation: 200-500 chars/sec (VibeVoice 7b) ✅
- [ ] Cache hit ratio: > 90% ✅
- [ ] Heartbeat overhead: < 1% CPU ✅
- [ ] Audio validation: < 2 seconds per file ✅

**Load Test**:
```python
# Submit 100 jobs, measure completion time
start = time.time()
for i in range(100):
    await submit_job(text="Test " * 100)  # 400 chars each

# Wait for completion
while pending_jobs() > 0:
    await asyncio.sleep(5)

elapsed = time.time() - start
throughput = 100 * 400 / elapsed  # chars/sec

# Assert: 4 workers should achieve 800-2000 chars/sec total
assert throughput > 800
```

### Testing Review

**Coverage Verification**:
```bash
# Run full test suite
pytest tests/ -v --cov=tts_service --cov-report=html --cov-report=term-missing

# Required metrics:
# - Total tests: 133+
# - Coverage: 80%+
# - No skipped tests
# - No xfail tests in production code
```

**Test Quality Checks**:
- [ ] All tests follow TDD (tests written first)
- [ ] Tests use descriptive names (test_worker_retries_on_validation_failure)
- [ ] Tests are isolated (no shared state)
- [ ] Tests clean up resources (temp files, DB rows)
- [ ] Mocks used appropriately (external services, slow operations)
- [ ] Integration tests use real database (not mocks)
- [ ] Edge cases covered (empty inputs, max values, errors)

---

## Documentation Review

**Required Updates**:
- [ ] `docs/db_datamodel.md` updated with all schema changes
- [ ] Table count in header correct
- [ ] New columns documented with descriptions
- [ ] Foreign keys and indexes listed
- [ ] `CLAUDE.md` updated with architecture changes
- [ ] TTS provider architecture documented
- [ ] Code examples updated
- [ ] Migration files have clear docstrings

**Example Documentation Check**:
```markdown
<!-- docs/db_datamodel.md -->

## tts_jobs Table

**Purpose**: Track TTS generation jobs with type-based processing

**Columns**:
- `job_type` (VARCHAR(50), NOT NULL, DEFAULT 'segment_generation'): Job type (segment_generation, episode_concatenation)
- `episode_id` (INTEGER, NULLABLE, FK episodes): Episode ID for concatenation jobs
- `segment_id` (INTEGER, NULLABLE, FK episode_segments): Segment ID for generation jobs
- `progress_percent` (INTEGER, NOT NULL, DEFAULT 0, CHECK 0-100): Generation progress
- `priority` (INTEGER, NOT NULL, DEFAULT 5, CHECK 1-10): Job priority (1=highest)
- `retry_count` (INTEGER, NOT NULL, DEFAULT 0): Number of retry attempts
```

---

## Approval Criteria

### Critical Blockers (Must Fix)

- ❌ VRAM usage > 8GB (target: 7GB)
- ❌ Security vulnerability found
- ❌ Test coverage < 75%
- ❌ Breaking changes to API
- ❌ SQL injection possible
- ❌ API keys hardcoded or in database

### High Priority (Should Fix)

- ⚠️ Test coverage 75-80% (target: 80%+)
- ⚠️ Performance regression vs baseline
- ⚠️ Missing error handling
- ⚠️ Incomplete documentation
- ⚠️ Type hints missing on public functions

### Low Priority (Nice to Fix)

- 💡 Code duplication
- 💡 Verbose code (could be refactored)
- 💡 Missing docstrings on private functions
- 💡 Performance optimization opportunities

### Approval Sign-Off

**Before Production Deployment**:
- [ ] No critical blockers
- [ ] All high-priority issues resolved or explicitly accepted
- [ ] All 133+ tests pass
- [ ] Coverage ≥ 80%
- [ ] VRAM usage ≤ 7GB validated
- [ ] 4 workers running concurrently validated
- [ ] Security review passed
- [ ] Performance benchmarks met
- [ ] Documentation updated and reviewed
- [ ] Staging deployment successful
- [ ] Rollback procedure tested

**Reviewer Sign-Off**:
- **Reviewer Name**: _______________________
- **Review Date**: _______________________
- **Decision**: [ ] Approved [ ] Approved with conditions [ ] Rejected
- **Notes**: _______________________

---

**Review Checklist Status**: Ready for Use
**Next Action**: Begin code review after implementation complete
**Remember**: Quality > Speed, Security > Convenience, Tests > Trust
