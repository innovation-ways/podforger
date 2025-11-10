# Technical Requirements: Audio Processing Local Storage Support

## Executive Summary

**Problem**: Audio processing pipeline fails when `STORAGE_MODE=local` because `AudioProcessingService` is hardcoded to use S3-only storage, while TTS generation successfully uses environment-based storage selection.

**Impact**: Episodes 12 and 13 fail at audio processing stage with "Invalid S3 URI: /output/segment_*.wav" errors, despite all audio files being successfully generated.

**Solution**: Copy the working pattern from `AudioGenerationService` to `AudioProcessingService` - use the existing `create_storage_service()` factory instead of hardcoded S3 dependency.

**Estimated Effort**: 1-2 hours (minimal change - copy existing working pattern)

**Key Insight**: The storage abstraction layer and factory pattern already exist and work perfectly in TTS generation. We just need to use the same pattern in audio processing.

---

## Current Architecture Analysis

### Environment Configuration (Already Exists)

**File**: `backend/app/core/config.py` (lines 84-89)

```python
# Storage Configuration
# Set to "local" for development (uses /output directory)
# Set to "s3" for production (uses S3/MinIO)
STORAGE_MODE: str = "local"
LOCAL_STORAGE_PATH: str = "/output"
LOCAL_STORAGE_BASE_URL: Optional[str] = None
```

**Current `.env` file**:
```bash
STORAGE_MODE=local
LOCAL_STORAGE_PATH=/mnt/c/dev/sandbox/podforger/output
```

### What Works: AudioGenerationService (TTS) ✅

**File**: `backend/app/services/audio_generation_service.py`

**Working Pattern** (lines 36-56):
```python
from app.services.storage_factory import create_storage_service

class AudioGenerationService:
    def __init__(
        self,
        db_session: AsyncSession,
        tts_client: Optional[VibeVoiceClient] = None,
        storage_service: Optional[AudioStorageService | LocalAudioStorageService] = None,
        max_concurrent: int = 3,
    ):
        self.db = db_session
        audio_api_url = os.getenv("AUDIO_API_URL", "http://podforger-tts-api:5000")
        self.tts_client = tts_client or VibeVoiceClient(api_url=audio_api_url)
        self.storage = storage_service or create_storage_service()  # ✅ Uses factory!
        self.semaphore = asyncio.Semaphore(max_concurrent)
```

**Why This Works**:
- When `STORAGE_MODE=local`: `create_storage_service()` returns `LocalAudioStorageService`
- When `STORAGE_MODE=s3`: `create_storage_service()` returns `AudioStorageService` (S3)
- TTS generation successfully creates files at `/output/segment_*.wav` in dev
- Would seamlessly work with S3 in production without code changes

### What Fails: AudioProcessingService ❌

**File**: `backend/app/services/audio_processing_service.py`

**Broken Pattern** (doesn't use factory):
```python
# ❌ Does NOT import create_storage_service

class AudioProcessingService:
    def __init__(
        self,
        storage_service: Optional[AudioStorageService] = None,  # S3-only type hint!
        target_lufs: float = -16.0,
        noise_floor_db: int = -25,
    ):
        # ❌ Hardcoded to S3 with hardcoded bucket name!
        self.storage = storage_service or AudioStorageService(bucket="podcast-audio")
```

**Why This Fails**:
- Ignores `STORAGE_MODE` environment variable completely
- Always creates S3 storage service, even in dev environment
- Hardcoded bucket name "podcast-audio"
- Type hint prevents passing `LocalAudioStorageService`
- When audio processing receives `file:///output/segment_*.wav` URIs from TTS generation, S3 service rejects them with "Invalid S3 URI"

### Flow Comparison

**Current State (Dev Environment with STORAGE_MODE=local)**:

```
Episode Generation Pipeline:

1. TTS Generation (AudioGenerationService)
   ├─> create_storage_service()
   ├─> Returns LocalAudioStorageService (✅ respects STORAGE_MODE)
   └─> Creates: file:///output/segment_c69c311e.wav

2. Audio Processing (AudioProcessingService)
   ├─> AudioStorageService(bucket="podcast-audio") (❌ ignores STORAGE_MODE)
   ├─> Expects: s3://podcast-audio/segment_*.wav
   └─> Receives: file:///output/segment_c69c311e.wav
       └─> ERROR: "Invalid S3 URI" ❌
```

**After Fix (Dev and Prod environments)**:

```
Episode Generation Pipeline (STORAGE_MODE=local):

1. TTS Generation (AudioGenerationService)
   ├─> create_storage_service()
   ├─> Returns LocalAudioStorageService
   └─> Creates: file:///output/segment_c69c311e.wav

2. Audio Processing (AudioProcessingService)
   ├─> create_storage_service() (✅ respects STORAGE_MODE)
   ├─> Returns LocalAudioStorageService
   └─> Processes: file:///output/segment_c69c311e.wav ✅

---

Episode Generation Pipeline (STORAGE_MODE=s3):

1. TTS Generation (AudioGenerationService)
   ├─> create_storage_service()
   ├─> Returns AudioStorageService
   └─> Creates: s3://podcast-audio/segments/episode_id/segment_id.wav

2. Audio Processing (AudioProcessingService)
   ├─> create_storage_service() (✅ respects STORAGE_MODE)
   ├─> Returns AudioStorageService
   └─> Processes: s3://podcast-audio/processed/episode_id/segment_id.wav ✅
```

---

## Required Code Changes

**Summary**: Copy the working pattern from `AudioGenerationService` to `AudioProcessingService`

**Scope**: 1 file, ~5 lines of code changes

### Change AudioProcessingService (backend/app/services/audio_processing_service.py)

#### Step 1: Add import for storage factory

**Add to imports** (around line 8):
```python
from app.services.storage_factory import create_storage_service
```

#### Step 2: Update type hint (copy from AudioGenerationService)

**Current** (line ~33):
```python
storage_service: Optional[AudioStorageService] = None,  # S3-only
```

**Change to** (same as AudioGenerationService line 51):
```python
storage_service: Optional[AudioStorageService | LocalAudioStorageService] = None,
```

#### Step 3: Use factory for default (copy from AudioGenerationService)

**Current** (line ~48):
```python
self.storage = storage_service or AudioStorageService(bucket="podcast-audio")  # ❌ Hardcoded S3
```

**Change to** (same as AudioGenerationService line 55):
```python
self.storage = storage_service or create_storage_service()  # ✅ Uses factory
```

**That's it!** The rest is handled automatically by the factory pattern.

### Complete Code Example

**Before**:
```python
# audio_processing_service.py
class AudioProcessingService:
    def __init__(
        self,
        storage_service: Optional[AudioStorageService] = None,  # S3-only
        target_lufs: float = -16.0,
        noise_floor_db: int = -25,
    ):
        self.storage = storage_service or AudioStorageService(bucket="podcast-audio")  # Hardcoded
```

**After** (copy pattern from AudioGenerationService):
```python
# audio_processing_service.py
from app.services.storage_factory import create_storage_service  # ✅ Add this import

class AudioProcessingService:
    def __init__(
        self,
        storage_service: Optional[AudioStorageService | LocalAudioStorageService] = None,  # ✅ Allow both types
        target_lufs: float = -16.0,
        noise_floor_db: int = -25,
    ):
        self.storage = storage_service or create_storage_service()  # ✅ Use factory
```

---

## Backwards Compatibility

**Guaranteed**: This change is 100% backwards compatible.

**Why**:
- `create_storage_service()` factory already exists and is used successfully in TTS generation
- When `STORAGE_MODE=s3` (production), factory returns `AudioStorageService` (S3)
- When `STORAGE_MODE=local` (dev), factory returns `LocalAudioStorageService`
- Type hint `AudioStorageService | LocalAudioStorageService` accepts both types
- No changes to method signatures, no changes to callers
- Production environments using S3 will see **zero** behavior change

**Testing**: TTS generation has proven this pattern works for both modes

---

## Testing Requirements

### Unit Tests

**File**: `backend/tests/unit/services/test_audio_processing_service.py`

**Test 1: S3 Storage Mode** (Existing tests should continue passing)
```python
@pytest.mark.asyncio
async def test_process_audio_with_s3_storage():
    """Should process audio using S3 storage service"""
    s3_storage = Mock(spec=AudioStorageService)
    s3_storage.download_audio = AsyncMock(return_value=b"mock audio data")
    s3_storage.upload_audio = AsyncMock(return_value="s3://bucket/processed.wav")

    processor = AudioProcessingService(storage_service=s3_storage)
    result = await processor.process_audio("s3://bucket/input.wav")

    assert result == "s3://bucket/processed.wav"
    s3_storage.download_audio.assert_called_once_with("s3://bucket/input.wav")
```

**Test 2: Local Storage Mode** (New test)
```python
@pytest.mark.asyncio
async def test_process_audio_with_local_storage():
    """Should process audio using local storage service"""
    local_storage = Mock(spec=LocalAudioStorageService)
    local_storage.download_audio = AsyncMock(return_value=b"mock audio data")
    local_storage.upload_audio = AsyncMock(return_value="file:///output/processed.wav")

    processor = AudioProcessingService(storage_service=local_storage)
    result = await processor.process_audio("file:///output/input.wav")

    assert result == "file:///output/processed.wav"
    local_storage.download_audio.assert_called_once_with("file:///output/input.wav")
```

**Test 3: Factory Default** (New test)
```python
@pytest.mark.asyncio
async def test_audio_processing_service_uses_factory_default(monkeypatch):
    """Should use create_storage_service() when no storage_service provided"""
    mock_storage = Mock(spec=LocalAudioStorageService)

    def mock_create_storage_service():
        return mock_storage

    monkeypatch.setattr(
        "app.services.audio_processing_service.create_storage_service",
        mock_create_storage_service
    )

    processor = AudioProcessingService()  # No storage_service parameter

    assert processor.storage == mock_storage
```

### Integration Tests

**File**: `backend/tests/integration/test_episode_audio_processing.py`

**Test 4: End-to-End Local Storage** (New test)
```python
@pytest.mark.asyncio
async def test_episode_audio_processing_with_local_storage(
    test_db,
    monkeypatch,
    tmp_path
):
    """Should complete full audio processing pipeline with local storage"""
    # Set up environment for local storage mode
    monkeypatch.setenv("STORAGE_MODE", "local")
    monkeypatch.setenv("LOCAL_STORAGE_PATH", str(tmp_path))

    # Create test episode with segments
    episode = await create_test_episode_with_segments(test_db)

    # Generate TTS audio for all segments (uses local storage)
    await generate_tts_audio_for_episode(episode.id)

    # Process audio (should use local storage via factory)
    await execute_episode_audio_processing(episode.id, "test_job_123")

    # Verify all segments have processed audio files
    segments = await get_episode_segments(test_db, episode.id)
    for segment in segments:
        assert segment.processed_audio_url is not None
        assert segment.processed_audio_url.startswith("file://")

        # Verify file exists on filesystem
        file_path = segment.processed_audio_url[7:]  # Remove file:// prefix
        assert Path(file_path).exists()
```

**Test 5: S3 Storage Mode** (Regression test)
```python
@pytest.mark.asyncio
async def test_episode_audio_processing_with_s3_storage(test_db, monkeypatch):
    """Should continue working with S3 storage mode (backwards compatibility)"""
    monkeypatch.setenv("STORAGE_MODE", "s3")
    monkeypatch.setenv("S3_EPISODE_BUCKET", "test-podcast-audio")

    # Create test episode with segments
    episode = await create_test_episode_with_segments(test_db)

    # Mock S3 operations
    with patch("boto3.client") as mock_boto3:
        mock_s3 = Mock()
        mock_boto3.return_value = mock_s3
        mock_s3.download_fileobj = Mock()
        mock_s3.upload_fileobj = Mock()

        # Process audio
        await execute_episode_audio_processing(episode.id, "test_job_123")

        # Verify S3 operations were called
        assert mock_s3.download_fileobj.called
        assert mock_s3.upload_fileobj.called
```

### Manual Testing Checklist

**Prerequisites**:
- [ ] Docker environment running
- [ ] `.env` file has `STORAGE_MODE=local`
- [ ] `/output` directory exists and is writable

**Test Steps**:
1. [ ] Run `scripts/trigger_episode_generation.sh` for podcast ID=1
2. [ ] Monitor episode status: `docker-compose exec -T postgres psql -U podforger -d podforger -c "SELECT episode_id, status, created_at FROM episodes ORDER BY episode_id DESC LIMIT 1;"`
3. [ ] Verify episode transitions through states:
   - [ ] `pending`
   - [ ] `generating_content`
   - [ ] `generating_topics`
   - [ ] `writing_script`
   - [ ] `generating_audio`
   - [ ] `processing_audio` (previously failed here)
   - [ ] `concatenating_audio`
   - [ ] `completed` ✅
4. [ ] Check all segments have processed audio: `docker-compose exec -T postgres psql -U podforger -d podforger -c "SELECT segment_id, segment_type, processed_audio_url FROM episode_segments WHERE episode_id = (SELECT MAX(episode_id) FROM episodes);"`
5. [ ] Verify audio files exist on filesystem:
   ```bash
   ls -lh /mnt/c/dev/sandbox/podforger/output/segment_*.wav
   ls -lh /mnt/c/dev/sandbox/podforger/output/processed_*.wav
   ```
6. [ ] Check final episode audio file exists:
   ```bash
   ls -lh /mnt/c/dev/sandbox/podforger/output/episode_*.wav
   ```

---

## Error Handling Considerations

### Current Error

**Episode Failure**: Episodes 12 and 13 fail with:
```
ValueError: Invalid S3 URI: /output/segment_c69c311e-d1c8-458c-b341-075d6f0437a5.wav
```

**Root Cause**: `AudioStorageService.download_audio()` validates URIs and rejects non-S3 URIs:
```python
# In audio_storage_service.py
async def download_audio(self, s3_uri: str) -> bytes:
    if not s3_uri.startswith("s3://"):
        raise ValueError(f"Invalid S3 URI: {s3_uri}")
```

### After Fix

**Expected Behavior**: `LocalAudioStorageService.download_audio()` accepts `file://` URIs:
```python
# In local_audio_storage_service.py
async def download_audio(self, file_uri: str) -> bytes:
    if not file_uri.startswith("file://"):
        raise ValueError(f"Invalid file URI: {file_uri}")
    file_path = Path(file_uri[7:])  # Remove file:// prefix
    return file_path.read_bytes()
```

### Error Recovery

**Retry Failed Episodes**: After fix is deployed:
1. Reset episode status: `UPDATE episodes SET status = 'generating_audio' WHERE episode_id IN (12, 13);`
2. Re-trigger audio processing: The worker will automatically pick up the episodes in `generating_audio` status and attempt processing again

---

## Configuration Requirements

**Environment Variables** (already configured correctly):
- `STORAGE_MODE=local` in `.env` file
- `LOCAL_STORAGE_PATH=/mnt/c/dev/sandbox/podforger/output` in `.env` file

**No configuration changes needed** - the fix adapts to existing configuration.

---

## Dependencies

**Python Packages**: No new dependencies required

**Existing Dependencies**:
- `boto3==1.29.0` (for S3 storage mode)
- `ffmpeg-python==0.2.0` (for audio processing - already installed)

**System Dependencies**:
- FFmpeg binary must be available in container (already installed)

---

## Deployment Considerations

### Development Environment

1. Apply code changes
2. Rebuild containers:
   ```bash
   docker-compose -f docker-compose.dev.yml up -d --build worker api
   ```
3. Reset failed episodes:
   ```bash
   docker-compose exec -T postgres psql -U podforger -d podforger -c "UPDATE episodes SET status = 'generating_audio' WHERE status = 'failed' AND episode_id IN (12, 13);"
   ```
4. Monitor episode completion

### Production Environment

**Risk Assessment**: Low risk
- Changes are isolated to audio processing service
- Backwards compatible with S3 storage mode
- Factory pattern already exists and is tested in TTS generation
- No database schema changes required

**Rollback Plan**: If issues occur:
1. Revert code changes in `audio_processing_service.py` and `audio_tasks.py`
2. Rebuild containers with previous version
3. Episodes will continue using S3 storage mode

---

## Success Criteria

**Definition of Done**:
1. ✅ All unit tests passing (including new local storage tests)
2. ✅ Integration tests passing for both S3 and local storage modes
3. ✅ Episode generation completes to "completed" status with `STORAGE_MODE=local`
4. ✅ All audio files exist on local filesystem
5. ✅ No S3 URI validation errors in logs
6. ✅ Backwards compatibility verified - S3 mode still works
7. ✅ Code review approved
8. ✅ Documentation updated (this requirements doc)

**Acceptance Test**: Run episode generation with `STORAGE_MODE=local` and verify episode reaches `completed` status within 10 minutes (for 5-minute episode).

---

## File Summary

**Files to Modify**: 1 file only

`backend/app/services/audio_processing_service.py`:
- Line 1-10: Add import for `create_storage_service`
- Line ~33: Update type hint to `AudioStorageService | LocalAudioStorageService`
- Line ~48: Change to `create_storage_service()`

**Total Lines Changed**: ~3-5 lines

**No other files need changes** - the factory pattern handles everything else automatically

---

## Timeline Estimate

**Development**: 15-30 minutes
- Code changes: 10 minutes (3 lines to change)
- Code review prep: 5-10 minutes
- Create PR: 5-10 minutes

**Testing**: 30 minutes
- Manual testing: 15 minutes (trigger episode generation)
- Verification: 15 minutes (check episode reaches "completed")

**Review & Deployment**: 15 minutes
- Code review: 10 minutes
- Merge and deploy: 5 minutes

**Total**: 1-2 hours maximum (trivial change - copy existing pattern)

---

## Additional Notes

**Why This Is Trivial**:
- We're literally copying 3 lines from `AudioGenerationService` to `AudioProcessingService`
- The storage abstraction layer already exists and is proven working
- `LocalAudioStorageService` already works (proven by TTS generation)
- `create_storage_service()` factory already works (proven by TTS generation)
- No new code to write - just use existing, tested components

**Why This Is Safe**:
- Pattern is already in production use (TTS generation)
- 100% backwards compatible (S3 mode unchanged)
- Type-safe (Union type hint)
- No ripple effects (isolated to one service)
- Instant rollback possible (revert 3 lines)

**Why This Fixes The Problem**:
- Current: `AudioStorageService(bucket="podcast-audio")` - hardcoded S3
- After: `create_storage_service()` - respects `STORAGE_MODE` env var
- Development (`STORAGE_MODE=local`): Returns `LocalAudioStorageService` → handles `file://` URIs ✅
- Production (`STORAGE_MODE=s3`): Returns `AudioStorageService` → handles `s3://` URIs ✅
