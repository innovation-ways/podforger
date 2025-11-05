# DD-08 Implementation Prompt: Audio Generation & Processing

## Context

You are an AI developer implementing the **Audio Generation & Processing System** for PodForger. This system transforms episode scripts into high-quality podcast audio using VibeVoice TTS with voice cloning, audio normalization, noise reduction, and concatenation.

## Required Reading (READ THESE FIRST)

1. **Project Instructions**: `CLAUDE.md`
2. **Database Schema**: `docs/db_datamodel.md` (episode_segments, casters, episodes tables)
3. **Design Document**: `docs/design/DD-08-Audio-Generation-Processing.md` (2,925 lines)
4. **Related**: DD-07 (script generation), DD-03 (task queue), DD-01 (database)

## Your Task

Implement audio generation and processing with:

1. **VibeVoice TTS API Client** (voice cloning, retry logic)
2. **Audio Generation Service** (segment-by-segment, multi-speaker)
3. **Audio Processing Service** (normalization, noise reduction, compression)
4. **Audio Concatenation Service** (crossfades, final episode assembly)
5. **Audio Storage Service** (S3-compatible storage, CDN URLs)

## Implementation Order

### Phase 1: Dependencies (1 hour)

**Verify Python dependencies**:

```bash
poetry add httpx==0.25.0  # TTS API client
poetry add boto3==1.29.0  # S3 storage
poetry add ffmpeg-python==0.2.0  # Audio processing
```

**Verify system dependencies**:
```bash
ffmpeg -version  # Should be 5.0+
ffprobe -version  # For audio metadata
```

**Check FFmpeg filters available**:
```bash
ffmpeg -filters | grep -E "loudnorm|afftdn|acompressor|acrossfade"
```

All filters should exist.

### Phase 2: TDD - Write Tests FIRST (5 hours)

Write comprehensive tests for all 5 services. **All tests must FAIL initially**.

#### VibeVoice Client Tests (10 tests)

**File**: `tests/unit/test_vibevoice_client.py`

```python
import pytest
import httpx
from unittest import mock
from backend.services.vibevoice_client import VibeVoiceClient, APIError

@pytest.mark.asyncio
async def test_generate_audio_success():
    """Test successful audio generation from text"""
    client = VibeVoiceClient(api_url="http://localhost:5000")

    with mock.patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value = mock.Mock(
            status_code=200,
            content=b"WAV audio data"
        )

        audio_data = await client.generate_audio(
            text="Hello, this is a test.",
            voice_file="host_voice.wav",
            language="en"
        )

        assert audio_data == b"WAV audio data"
        assert mock_post.call_count == 1

@pytest.mark.asyncio
async def test_generate_audio_with_retry():
    """Test retry logic on transient API failures"""
    client = VibeVoiceClient(api_url="http://localhost:5000", max_retries=3)

    with mock.patch("httpx.AsyncClient.post") as mock_post:
        # Fail first 2 attempts, succeed on 3rd
        mock_post.side_effect = [
            httpx.TimeoutException("timeout"),
            httpx.TimeoutException("timeout"),
            mock.Mock(status_code=200, content=b"audio_data")
        ]

        audio_data = await client.generate_audio(
            text="Test retry",
            voice_file="voice.wav"
        )

        assert audio_data == b"audio_data"
        assert mock_post.call_count == 3

@pytest.mark.asyncio
async def test_generate_audio_empty_text():
    """Test error handling for empty text"""
    client = VibeVoiceClient(api_url="http://localhost:5000")

    with pytest.raises(ValueError, match="Text cannot be empty"):
        await client.generate_audio(
            text="",
            voice_file="voice.wav"
        )

# ... 7 more tests (see DD-08 Section 4.2.1 for complete list)
```

#### Audio Generation Service Tests (8 tests)

```python
import pytest
from backend.services.audio_generation_service import AudioGenerationService

@pytest.mark.asyncio
async def test_generate_segment_audio(db_session, sample_segment):
    """Test audio generation for a single segment"""
    service = AudioGenerationService(db_session)

    await service.generate_segment_audio(segment_id=sample_segment.segment_id)

    await db_session.refresh(sample_segment)
    assert sample_segment.audio_file_path is not None
    assert sample_segment.audio_duration_seconds > 0
    assert sample_segment.status == "completed"

@pytest.mark.asyncio
async def test_generate_all_segments_for_episode(db_session, sample_episode):
    """Test generating audio for all episode segments"""
    # Create 6 segments for episode
    segments = create_complete_episode_segments(sample_episode.episode_id)

    service = AudioGenerationService(db_session)
    await service.generate_all_segments(episode_id=sample_episode.episode_id)

    # All segments should have audio
    for segment in segments:
        await db_session.refresh(segment)
        assert segment.status == "completed"
        assert segment.audio_file_path is not None

# ... 6 more tests (see DD-08 Section 4.2.2)
```

#### Audio Processing Service Tests (7 tests)

```python
@pytest.mark.asyncio
async def test_normalize_audio():
    """Test audio normalization to -16 LUFS"""
    processor = AudioProcessingService()

    input_audio = create_test_audio(duration=10, volume=-20)  # Quiet

    normalized = await processor.normalize_audio(
        input_audio,
        target_lufs=-16
    )

    # Check LUFS is within tolerance
    lufs = measure_lufs(normalized)
    assert -17 <= lufs <= -15  # ±1 LUFS tolerance

# ... 6 more tests (see DD-08 Section 4.2.3)
```

#### Audio Concatenation Service Tests (6 tests)

```python
@pytest.mark.asyncio
async def test_concatenate_with_crossfades(db_session, sample_episode):
    """Test crossfade transitions between segments"""
    segments = create_complete_episode_segments_with_processed_audio(
        sample_episode.episode_id
    )

    concatenator = AudioConcatenationService(db_session, crossfade_ms=500)

    final_audio_path = await concatenator.concatenate_episode(
        episode_id=sample_episode.episode_id
    )

    # Verify crossfades exist (no sharp discontinuities)
    final_audio = s3_client.read_file(final_audio_path)
    transition_points = detect_segment_boundaries(final_audio)

    for point in transition_points:
        transition_audio = extract_audio_window(final_audio, point, window_ms=1000)
        assert not has_sharp_discontinuity(transition_audio)

# ... 5 more tests (see DD-08 Section 4.2.4)
```

#### Audio Storage Service Tests (5 tests)

```python
@pytest.mark.asyncio
async def test_upload_audio_file():
    """Test uploading audio file to S3"""
    storage = AudioStorageService(bucket="podcast-audio")

    audio_data = create_test_audio(duration=10)

    s3_path = await storage.upload_audio(
        audio_data=audio_data,
        object_key="test/audio.wav"
    )

    assert s3_path.startswith("s3://podcast-audio/")
    assert s3_path.endswith("test/audio.wav")
    assert storage.file_exists(s3_path)

# ... 4 more tests (see DD-08 Section 4.2.5)
```

**Run tests (should FAIL)**:
```bash
pytest tests/unit/ -v
```

All tests should fail because services don't exist yet.

### Phase 3: VibeVoice TTS API Client (3 hours)

**File**: `backend/services/vibevoice_client.py`

Implement:
- Async HTTP client with httpx
- Retry logic with exponential backoff (2^attempt seconds)
- Progress tracking via callback
- Voice file validation
- Error handling (timeout, network, API errors)

**Key methods**:
```python
async def generate_audio(
    text: str,
    voice_file: str,
    language: str = "en",
    progress_callback: Optional[Callable[[int], None]] = None
) -> bytes:
    """
    Generate audio from text using voice cloning

    Returns: WAV audio data as bytes
    Raises: ValueError, APIError, httpx.TimeoutException
    """
```

**Run tests**:
```bash
pytest tests/unit/test_vibevoice_client.py -v
```

Should pass 10 tests.

### Phase 4: Audio Storage Service (2 hours)

**File**: `backend/services/audio_storage_service.py`

Implement S3-compatible storage:
- Upload/download audio files
- Public URL generation (CDN support)
- File existence checking
- Audio metadata extraction (using FFprobe)

**Key methods**:
```python
async def upload_audio(audio_data: bytes, object_key: str) -> str:
    """Upload to S3, return s3://bucket/key URI"""

async def download_audio(s3_uri: str) -> bytes:
    """Download from S3"""

def generate_public_url(s3_uri: str) -> str:
    """Generate CDN URL for public access"""

async def get_audio_duration(s3_uri: str) -> int:
    """Extract duration using FFprobe"""
```

**Run tests**:
```bash
pytest tests/unit/test_audio_storage_service.py -v
```

Should pass 5 tests.

### Phase 5: Audio Generation Service (6 hours)

**File**: `backend/services/audio_generation_service.py`

Implement segment-by-segment generation:
- Parse multi-speaker scripts (CASTER_1:, CASTER_2: format)
- Generate audio per caster using voice cloning
- Merge caster audio for multi-speaker segments
- Parallel generation with concurrency control (semaphore)
- Progress tracking and error recovery

**Key methods**:
```python
async def generate_segment_audio(
    segment_id: int,
    max_retries: int = 3,
    progress_callback: Optional[Callable[[int, int], None]] = None
) -> str:
    """Generate audio for single segment"""

async def generate_all_segments(
    episode_id: int,
    progress_callback: Optional[Callable[[int, int], None]] = None
) -> List[str]:
    """Generate audio for all segments (parallel, max 3 concurrent)"""

def _parse_multi_speaker_script(
    script_text: str,
    participating_casters: List[int]
) -> dict[int, str]:
    """Parse script into caster-specific text"""
```

**Run tests**:
```bash
pytest tests/unit/test_audio_generation_service.py -v
```

Should pass 8 tests.

### Phase 6: Audio Processing Service (5 hours)

**File**: `backend/services/audio_processing_service.py`

Implement FFmpeg-based processing:
- Loudness normalization to -16 LUFS (loudnorm filter)
- Noise reduction (afftdn filter, noise floor -25dB)
- Dynamic range compression (acompressor filter)
- Batch processing for efficiency

**FFmpeg filter chain**:
```python
filters = [
    "afftdn=nf=-25",  # Noise reduction
    "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=summary",  # Normalization
    "acompressor=threshold=-20dB:ratio=3:attack=5:release=50"  # Compression
]
filter_complex = ",".join(filters)
```

**Key methods**:
```python
async def process_audio(
    input_path: str,
    normalize: bool = True,
    reduce_noise: bool = True,
    compress: bool = True
) -> str:
    """Process audio with FFmpeg, return S3 path to processed audio"""

async def process_all_segments(episode_id: int) -> List[str]:
    """Process all segment audio for episode"""
```

**Run tests**:
```bash
pytest tests/unit/test_audio_processing_service.py -v
```

Should pass 7 tests.

### Phase 7: Audio Concatenation Service (5 hours)

**File**: `backend/services/audio_concatenation_service.py`

Implement episode assembly:
- Segment ordering validation
- Crossfade transitions using FFmpeg acrossfade filter (500ms default)
- Episode metadata update (duration, URLs)
- Public URL generation

**FFmpeg crossfade filter chain**:
```python
# For 3 files: [0][1]acrossfade=d=0.5[a01];[a01][2]acrossfade=d=0.5[out]

crossfade_duration = 0.5  # 500ms
filter_parts = []
last_label = "0"

for i in range(1, len(audio_files)):
    current_label = f"a{i-1}{i}"
    filter_parts.append(
        f"[{last_label}][{i}]acrossfade=d={crossfade_duration}[{current_label}]"
    )
    last_label = current_label

filter_complex = ";".join(filter_parts)
```

**Key methods**:
```python
async def concatenate_episode(episode_id: int) -> str:
    """
    Concatenate all segment audio into final episode

    Returns: S3 path to final episode audio
    Raises: ConcatenationError if segments missing
    """

async def _concatenate_with_crossfades(
    audio_files: List[str],
    crossfade_ms: int = 500
) -> bytes:
    """Concatenate with crossfades using FFmpeg"""
```

**Run tests**:
```bash
pytest tests/unit/test_audio_concatenation_service.py -v
```

Should pass 6 tests.

### Phase 8: API Endpoints (4 hours)

**File**: `backend/api/v1/audio.py`

Implement FastAPI endpoints for:
- Audio generation (segment, episode)
- Audio processing (segment, episode)
- Audio concatenation (episode)
- Audio status (segment, episode)

#### Endpoint: Generate Segment Audio

```python
@router.post("/segments/{segment_id}/generate-audio", status_code=202)
async def generate_segment_audio(
    segment_id: int,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session)
):
    """Generate TTS audio for a single segment (async)"""
    # Validate segment exists
    segment = await session.get(EpisodeSegment, segment_id)
    if not segment:
        raise HTTPException(status_code=404, detail="Segment not found")

    # Queue background task
    job_id = f"gen_{segment_id}_{int(time.time())}"
    background_tasks.add_task(
        execute_segment_audio_generation,
        segment_id=segment_id,
        job_id=job_id
    )

    return {
        "segment_id": segment_id,
        "status": "generating_audio",
        "job_id": job_id
    }
```

#### Endpoint: Generate Episode Audio

```python
@router.post("/episodes/{episode_id}/generate-audio", status_code=202)
async def generate_episode_audio(
    episode_id: int,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session)
):
    """Generate audio for all episode segments (async, parallel)"""
    # Validate episode exists
    episode = await session.get(Episode, episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")

    # Queue background task
    job_id = f"gen_episode_{episode_id}_{int(time.time())}"
    background_tasks.add_task(
        execute_episode_audio_generation,
        episode_id=episode_id,
        job_id=job_id
    )

    return {
        "episode_id": episode_id,
        "status": "generating_audio",
        "job_id": job_id
    }
```

#### Endpoint: Concatenate Episode

```python
@router.post("/episodes/{episode_id}/concatenate", status_code=202)
async def concatenate_episode(
    episode_id: int,
    crossfade_ms: int = 500,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session)
):
    """Concatenate all segments into final episode audio (async)"""
    job_id = f"concat_{episode_id}_{int(time.time())}"
    background_tasks.add_task(
        execute_episode_concatenation,
        episode_id=episode_id,
        crossfade_ms=crossfade_ms,
        job_id=job_id
    )

    return {
        "episode_id": episode_id,
        "status": "concatenating_audio",
        "job_id": job_id
    }
```

#### Endpoint: Get Episode Audio Status

```python
@router.get("/episodes/{episode_id}/audio-status")
async def get_episode_audio_status(
    episode_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Get audio generation status for episode"""
    episode = await session.get(Episode, episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")

    # Get all segments
    result = await session.execute(
        select(EpisodeSegment)
        .where(EpisodeSegment.episode_id == episode_id)
        .order_by(EpisodeSegment.segment_order)
    )
    segments = list(result.scalars().all())

    return {
        "episode_id": episode_id,
        "status": episode.status,
        "audio_file_path": episode.audio_file_path,
        "total_duration_seconds": episode.total_duration_seconds,
        "final_audio_url": episode.final_audio_url,
        "segments": [
            {
                "segment_id": seg.segment_id,
                "segment_type": seg.segment_type,
                "status": seg.status,
                "duration_seconds": seg.audio_duration_seconds
            }
            for seg in segments
        ]
    }
```

**Test endpoints**:
```bash
# Start server
uvicorn backend.main:app --reload

# Test generation
curl -X POST http://localhost:8000/api/v1/segments/1/generate-audio

# Test status
curl http://localhost:8000/api/v1/episodes/1/audio-status
```

### Phase 9: Task Integration (2 hours)

**File**: `backend/tasks/audio_tasks.py`

Implement background task executors:

```python
from backend.tasks.registry import register_task
from backend.services.audio_generation_service import AudioGenerationService
from backend.services.audio_concatenation_service import AudioConcatenationService

@register_task("execute_segment_audio_generation")
async def execute_segment_audio_generation(payload: dict):
    """Background task: Generate audio for segment"""
    segment_id = payload["segment_id"]

    async with async_session_maker() as session:
        service = AudioGenerationService(session)

        try:
            await service.generate_segment_audio(segment_id=segment_id)
            logger.info("segment_audio_generation_task_completed", segment_id=segment_id)
        except Exception as e:
            logger.error("segment_audio_generation_task_failed", segment_id=segment_id, error=str(e))
            raise

@register_task("execute_episode_audio_generation")
async def execute_episode_audio_generation(payload: dict):
    """Background task: Generate audio for all episode segments"""
    episode_id = payload["episode_id"]

    async with async_session_maker() as session:
        service = AudioGenerationService(session)

        try:
            await service.generate_all_segments(episode_id=episode_id)
            logger.info("episode_audio_generation_task_completed", episode_id=episode_id)
        except Exception as e:
            logger.error("episode_audio_generation_task_failed", episode_id=episode_id, error=str(e))
            raise

@register_task("execute_episode_concatenation")
async def execute_episode_concatenation(payload: dict):
    """Background task: Concatenate episode segments"""
    episode_id = payload["episode_id"]
    crossfade_ms = payload.get("crossfade_ms", 500)

    async with async_session_maker() as session:
        concatenator = AudioConcatenationService(session, crossfade_ms=crossfade_ms)

        try:
            await concatenator.concatenate_episode(episode_id=episode_id)
            logger.info("episode_concatenation_task_completed", episode_id=episode_id)
        except Exception as e:
            logger.error("episode_concatenation_task_failed", episode_id=episode_id, error=str(e))
            raise
```

### Phase 10: Testing (4 hours)

Run complete test suite:

```bash
# Unit tests with coverage
pytest tests/unit/ -v --cov=backend/services --cov-report=term-missing

# Integration tests (with real TTS API, S3, FFmpeg)
pytest tests/integration/test_audio_generation_integration.py -v

# Test full pipeline
pytest tests/integration/test_full_audio_pipeline.py -v
```

**Coverage requirements**:
- VibeVoiceClient: 80%+
- AudioGenerationService: 80%+
- AudioProcessingService: 80%+
- AudioConcatenationService: 80%+
- AudioStorageService: 80%+

**Quality tests**:
- Audio normalization: LUFS within ±1dB of -16
- Crossfades: No sharp discontinuities
- Duration accuracy: Episode duration = sum(segments) - crossfade overlaps
- No audio clipping

### Phase 11: Observability (2 hours)

Add logging and metrics:

#### Structured Logging

```python
# TTS Generation
logger.info(
    "tts_generation_started",
    segment_id=123,
    text_length=1500,
    voice_file="host_voice.wav"
)

logger.info(
    "tts_generation_completed",
    segment_id=123,
    audio_size_bytes=5242880,
    generation_duration_seconds=45
)

# Audio Processing
logger.info(
    "audio_processing_completed",
    segment_id=123,
    input_size_bytes=5242880,
    output_size_bytes=5150000,
    processing_duration_seconds=12
)

# Concatenation
logger.info(
    "episode_concatenation_completed",
    episode_id=456,
    final_duration_seconds=1800,
    final_size_bytes=31457280
)
```

#### Prometheus Metrics

```python
from prometheus_client import Counter, Histogram

# TTS Metrics
tts_generation_total = Counter(
    "tts_generation_total",
    "Total TTS generations",
    ["segment_type", "status"]
)

tts_generation_duration_seconds = Histogram(
    "tts_generation_duration_seconds",
    "TTS generation duration",
    ["segment_type"]
)

# Processing Metrics
audio_normalization_lufs = Histogram(
    "audio_normalization_lufs",
    "Audio LUFS after normalization"
)

# Concatenation Metrics
concatenation_total = Counter(
    "concatenation_total",
    "Total episode concatenations",
    ["status"]
)
```

## Success Criteria

- [ ] VibeVoice TTS API client fully functional
- [ ] All 6 segment types generate audio successfully
- [ ] Audio normalization to -16 LUFS across all segments
- [ ] Concatenation with 500ms crossfades
- [ ] S3-compatible storage for audio files
- [ ] Generation progress tracking (0-100%)
- [ ] Error recovery with retry logic
- [ ] Parallel segment generation (3+ concurrent)
- [ ] Noise reduction in audio processing
- [ ] Dynamic range compression
- [ ] Audio quality metrics (LUFS, peak levels)
- [ ] All tests passing (80%+ coverage)
- [ ] Structured logging implemented
- [ ] Prometheus metrics defined
- [ ] API endpoints operational
- [ ] Task queue integration complete

## Time Estimates

**Total**: 34 hours

```bash
cat docs/design/DD-08-Audio-Generation-Processing.md
# Install dependencies
poetry add httpx boto3 ffmpeg-python
# Verify FFmpeg
ffmpeg -version
# Start implementation
```

## Common Pitfalls to Avoid

1. **TTS Timeouts**: Set appropriate timeout (300s for long scripts)
2. **FFmpeg Path Issues**: Use absolute paths for temp files
3. **S3 Upload Failures**: Verify upload with HEAD request before marking complete
4. **Audio Quality**: Validate LUFS within ±1dB tolerance, not exact match
5. **Crossfade Artifacts**: Test transition smoothness, no sharp discontinuities
6. **Multi-Speaker Scripts**: Parse CASTER_X: format correctly, handle missing attributions
7. **Temp File Cleanup**: Always cleanup temp files in finally blocks
8. **Concurrent Generation**: Use semaphore to limit max 3 concurrent TTS calls

Remember: **Audio quality is critical** - validate LUFS, check for clipping, test crossfades!
