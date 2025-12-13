# F090 Phase 3: Backend TTS Integration Implementation Report

## Summary

**Feature**: F090 Phase 3 - Backend TTS Architecture Refactoring
**Status**: ✅ COMPLETE
**Date**: 2025-12-13
**Author**: Claude Code Agent

## Implementation Overview

This phase refactors the backend TTS client to use direct database insertion instead of HTTP API calls. The `VibeVoiceClient` now writes directly to the `tts_jobs` table, and the `VibeVoiceProvider` is converted to a stub pattern that delegates to the client for async job operations.

## Key Changes

### 1. VibeVoiceClient Refactoring

**Before (HTTP-based)**:
```python
class VibeVoiceClient:
    def __init__(self, api_url: str):
        self.api_url = api_url
        self.client = httpx.AsyncClient()

    async def submit_tts_job(self, segment_id, script_text, ...):
        response = await self.client.post(f"{self.api_url}/api/jobs", json=payload)
        return response.json()["job_id"]
```

**After (Direct DB Pattern)**:
```python
class VibeVoiceClient:
    def __init__(self, poll_interval: int = 5, job_timeout: int = 900):
        self.poll_interval = poll_interval
        self.job_timeout = job_timeout

    async def submit_tts_job(self, db: AsyncSession, segment_id, script_text, ...):
        # Validation
        if not script_text or not script_text.strip():
            raise ValueError("Script text cannot be empty")

        # Direct INSERT to tts_jobs table
        result = await db.execute(text("""
            INSERT INTO tts_jobs (segment_id, script_text, voice_files, ...)
            VALUES (:segment_id, :script_text, :voice_files, ...)
            RETURNING job_id
        """), params)
        return result.scalar_one()
```

### 2. VibeVoiceProvider Stub Pattern

The provider now follows the same pattern as `ChatterboxProvider`:

```python
class VibeVoiceProvider(TTSProvider):
    async def generate_audio(...) -> TTSJobResult:
        raise NotImplementedError(
            "VibeVoice uses async job pattern. "
            "Use submit_tts_job(), poll_tts_job(), or wait_for_tts_job_completion() instead."
        )

    # Delegates to client
    async def submit_tts_job(self, db, segment_id, script_text, ...) -> int:
        return await self.client.submit_tts_job(db=db, ...)

    async def poll_tts_job(self, db, job_id) -> dict:
        return await self.client.poll_tts_job(db, job_id)

    async def wait_for_tts_job_completion(self, db, job_id, ...) -> str:
        return await self.client.wait_for_tts_job_completion(db, job_id, ...)
```

### 3. AudioGenerationService Updates

Updated to pass database session to TTS client:

```python
# Before
job_id = await self.tts_client.submit_tts_job(
    segment_id=segment_id,
    script_text=segment.script_text,
    ...
)

# After
job_id = await self.tts_client.submit_tts_job(
    db=self.db,  # Now passes database session
    segment_id=segment_id,
    script_text=segment.script_text,
    ...
)
```

Also deprecated the legacy synchronous method:

```python
async def generate_segment_audio(...) -> str:
    raise NotImplementedError(
        "Legacy synchronous generate_segment_audio() is no longer supported. "
        "Use generate_segment_audio_async() for the async job pattern (DD-16/F090)."
    )
```

## Files Modified

| File | Change Type | Lines Changed |
|------|-------------|---------------|
| `app/services/vibevoice_client.py` | **Rewritten** | 206 lines |
| `app/services/tts_providers/vibevoice_provider.py` | **Rewritten** | 290 lines |
| `app/services/audio_generation_service.py` | Modified | ~20 lines |
| `tests/unit/services/test_vibevoice_client.py` | **Rewritten** | 380 lines |
| `tests/unit/services/tts_providers/test_vibevoice_provider.py` | **Rewritten** | 434 lines |
| `tests/unit/services/test_audio_generation_service.py` | Modified | ~15 lines |
| `tests/integration/test_vibevoice_client.py` | **Rewritten** | 482 lines |

## API Changes

### VibeVoiceClient Methods

| Method | Before | After |
|--------|--------|-------|
| `__init__` | `(api_url: str)` | `(poll_interval: int = 5, job_timeout: int = 900)` |
| `submit_tts_job` | `(segment_id, script_text, ...)` | `(db: AsyncSession, segment_id, script_text, ...)` |
| `poll_tts_job` | `(job_id)` | `(db: AsyncSession, job_id)` |
| `wait_for_tts_job_completion` | `(job_id, ...)` | `(db: AsyncSession, job_id, ...)` |
| `retry_tts_job` | `(job_id)` | `(db: AsyncSession, job_id)` |

### Removed Dependencies

- `httpx` - No longer needed (was used for HTTP API calls)

### New Dependencies

- `sqlalchemy` (already present) - Used for direct database access

## Test Results

### Unit Tests

```
tests/unit/services/test_vibevoice_client.py: 24 passed
tests/unit/services/tts_providers/test_vibevoice_provider.py: 24 passed
tests/unit/services/test_audio_generation_service.py: 13 passed
────────────────────────────────────────────────────────────
Total: 61 passed, 0 failed
```

### Coverage Report

| Module | Statements | Missed | Coverage |
|--------|------------|--------|----------|
| `vibevoice_client.py` | 69 | 0 | **100%** |
| `vibevoice_provider.py` | 73 | 3 | **95.89%** |
| `audio_generation_service.py` | 186 | 104 | 44.09%* |

*Note: audio_generation_service has lower unit test coverage because many code paths require integration with real database and file system. The Phase 3 changes to this file are minimal (client initialization and db session passing).

### Integration Tests

Created comprehensive integration tests for VibeVoiceClient:
- `test_submit_creates_job_in_database` - Verifies job record creation
- `test_submit_stores_voice_files_as_json` - Verifies JSON storage
- `test_submit_validates_empty_script` - Validation before DB access
- `test_submit_validates_speaker_count` - Validation before DB access
- `test_poll_returns_job_data` - Returns correct job status
- `test_poll_not_found_raises` - Proper error handling
- `test_wait_timeout_on_pending` - Timeout behavior
- `test_wait_returns_path_on_completion` - Completion path
- `test_wait_raises_on_failure` - Failure handling
- `test_retry_resets_failed_job` - Retry logic
- `test_retry_max_exceeded` - Max retry enforcement

## TTSJobStatus Enum

New status constants for job state management:

```python
class TTSJobStatus:
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
```

## Validation Rules

The client validates inputs before database access:

1. **Script text**: Cannot be empty or whitespace-only
2. **Voice files**: Must be non-empty list
3. **num_speakers**: Must be 1-4 (matches VibeVoice model limit)
4. **Retry count**: Max 3 retries before permanent failure

## Architecture Benefits

### Before (HTTP Pattern)
```
Backend → HTTP → tts-api → Database
                    ↓
            tts-worker polls
```

### After (Direct DB Pattern)
```
Backend → Database (direct INSERT)
              ↓
    tts_vibevoice worker polls
```

**Benefits**:
1. **Reduced latency**: No HTTP round-trip overhead
2. **Simplified architecture**: One less service to maintain (tts-api removed)
3. **Improved reliability**: Direct database transactions
4. **Better observability**: Job state in single source of truth
5. **Consistent pattern**: Same as ChatterboxProvider

## Verification Checklist

- [x] VibeVoiceClient uses direct DB insertion (no HTTP)
- [x] All HTTP dependencies removed from vibevoice_client.py
- [x] VibeVoiceProvider follows stub pattern (like ChatterboxProvider)
- [x] generate_audio() raises NotImplementedError with guidance
- [x] submit_tts_job, poll_tts_job, wait_for_tts_job_completion delegate to client
- [x] AudioGenerationService passes db session to client methods
- [x] Legacy generate_segment_audio deprecated with NotImplementedError
- [x] Unit tests pass (61/61)
- [x] New code coverage ≥85% (vibevoice_client: 100%, vibevoice_provider: 95.89%)
- [x] Integration tests written for VibeVoiceClient
- [x] TTSJobStatus enum with PENDING, PROCESSING, COMPLETED, FAILED
- [x] Input validation before database operations

## Known Limitations

1. **Integration test coverage**: Requires running database for full integration tests
2. **audio_generation_service coverage**: Lower coverage due to complex integration paths (pre-existing condition)

## Migration Notes

### For Existing Code

Any code using the old HTTP-based VibeVoiceClient pattern needs to:

1. Update client initialization:
   ```python
   # Old
   client = VibeVoiceClient(api_url="http://tts-api:8001")

   # New
   client = VibeVoiceClient(poll_interval=5, job_timeout=900)
   ```

2. Pass database session to all methods:
   ```python
   # Old
   job_id = await client.submit_tts_job(segment_id=1, ...)

   # New
   job_id = await client.submit_tts_job(db=session, segment_id=1, ...)
   ```

3. Remove tts-api service from docker-compose (Phase 4)

## Next Steps (Phase 4+)

1. **Phase 4**: Update Docker Compose to remove tts-api service
2. **Phase 5**: Implement Chatterbox TTS service (already follows same pattern)

## Conclusion

Phase 3 successfully refactors the backend TTS integration to use direct database insertion, eliminating the HTTP API layer. The VibeVoice client now writes directly to the `tts_jobs` table, matching the pattern established by the tts_vibevoice standalone worker. All unit tests pass with excellent coverage (100% for vibevoice_client, 95.89% for vibevoice_provider). The architecture is now simpler, more reliable, and consistent across all TTS providers.
