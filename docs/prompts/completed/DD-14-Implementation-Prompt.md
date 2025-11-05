# DD-14 Implementation Prompt: TTS Service Extraction

## Context

You are an AI developer implementing the **TTS Service Extraction** for PodForger. This feature extracts the Text-to-Speech audio generation functionality from the backend monolith into a standalone Docker-containerized service (`podforger-tts`) that can run on a separate GPU-equipped machine. The TTS service uses VibeVoice for multi-speaker audio generation and connects to the PostgreSQL database via VPN (Tailscale) to poll for work, process episode segments, and automatically concatenate final episodes.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting implementation:

1. **Project Instructions**:
   - `CLAUDE.md` - TDD requirements (80%+ coverage), quality standards, AI-first development philosophy

2. **Database Schema**:
   - `docs/db_datamodel.md` - Tables: `podcasts`, `episodes`, `episode_segments`, `casters`
   - Pay special attention to `episode_segments` table with new columns: `processing_stage`, `progress_percent`, `retry_count`, `last_updated`, `crossfade_duration_ms`, `error_message`

3. **Design Document**:
   - `docs/design/DD-14-TTS-Service-Extraction.md` - Complete specification (~3,500 lines)
   - Contains complete code structure, function signatures, Docker configuration, security setup

4. **Implementation Checklist**:
   - `docs/design/DD-14-Implementation-Checklist.md` - TDD-driven task breakdown with RED-GREEN-REFACTOR workflow

5. **Reference Architecture**:
   - `docs/architecture.md` - Updated with TTS service deployment topology and VPN architecture

## Your Task

Implement the standalone TTS service including:

1. **VibeVoice Client** (Core TTS integration with GPU-accelerated multi-speaker generation)
2. **Audio Processor** (FFmpeg-based normalization, compression, MP3 conversion)
3. **Episode Concatenator** (Multi-segment assembly with crossfade and normalization)
4. **TTS Worker** (Database polling loop with FOR UPDATE SKIP LOCKED locking)
5. **Segment Processor** (Complete pipeline: poll → generate → process → store → update)
6. **Database Layer** (Async PostgreSQL connection with restricted user permissions)
7. **File Storage** (Local filesystem with S3 migration path)
8. **Docker Configuration** (NVIDIA GPU runtime, development + production configs)

**Time Estimate**: 20-24 hours (4 weeks at 5-6 hours/week)

---

## Implementation Order

### Phase 1: Project Structure and Dependencies (1-2 hours)

**Create directory structure**:
```bash
mkdir -p tts_service/{core,worker,db,storage,config,tests/{unit,integration}}
touch tts_service/{__init__.py,core/__init__.py,worker/__init__.py,db/__init__.py,storage/__init__.py,config/__init__.py}
```

**Expected structure**:
```
tts_service/
├── core/
│   ├── __init__.py
│   ├── vibevoice_client.py
│   ├── audio_processor.py
│   └── episode_concatenator.py
├── worker/
│   ├── __init__.py
│   ├── main.py
│   ├── segment_processor.py
│   └── retry_handler.py
├── db/
│   ├── __init__.py
│   ├── database.py
│   └── queries.py
├── storage/
│   ├── __init__.py
│   ├── file_storage.py
│   └── s3_storage.py (future)
├── config/
│   ├── __init__.py
│   └── settings.py
├── tests/
│   ├── unit/
│   └── integration/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

**Install required packages**:
```bash
cd tts_service
cat > requirements.txt << EOF
# Core dependencies
asyncio>=3.4.3
asyncpg>=0.29.0
sqlalchemy[asyncio]>=2.0.0
pydantic>=2.9.0
pydantic-settings>=2.5.0

# Audio processing
pydub>=0.25.1
numpy>=1.24.0

# Storage
boto3>=1.34.0  # S3 support (future)

# Observability
structlog>=24.1.0

# Testing
pytest>=8.3.0
pytest-asyncio>=0.23.0
pytest-cov>=4.1.0

# Development
ruff>=0.7.0
black>=24.10.0
mypy>=1.13.0
EOF

# Install dependencies
pip install -r requirements.txt
```

**Verify VibeVoice availability** (on GPU server):
```bash
# Check models directory exists
ls -la /path/to/vibevoice/models/

# Expected output:
# vibevoice-1.5b/ or vibevoice-7b/
# with files: config.json, model.safetensors.index.json, etc.

# Check voices directory exists
ls -la /path/to/vibevoice/voices/

# Expected output:
# Multiple .npy files for different voices
# e.g., en-Alice_woman.npy, en-Carter_man.npy
```

**Database migrations** (if not already applied):
```bash
# Check if new columns exist in episode_segments table
psql -d podforger -c "SELECT column_name FROM information_schema.columns WHERE table_name='episode_segments' AND column_name IN ('processing_stage', 'progress_percent', 'retry_count');"

# If columns don't exist, create migration
alembic revision -m "Add TTS tracking columns to episode_segments"
```

**Expected**: 6 new columns in `episode_segments` table: `processing_stage`, `progress_percent`, `retry_count`, `last_updated`, `crossfade_duration_ms`, `error_message`

---

### Phase 2: TDD - Write Tests FIRST (3-4 hours)

**CRITICAL**: Write ALL tests BEFORE implementing any services or components.

#### Unit Tests: VibeVoice Client (8 tests)

**File**: `tests/unit/test_vibevoice_client.py`

**Test List**:
1. `test_initialize_loads_model_and_voices` - Verify model and voice loading
2. `test_generate_creates_audio_file` - Verify audio file generation
3. `test_generate_multi_speaker_script` - Verify multi-speaker handling
4. `test_generate_returns_metadata` - Verify duration, num_speakers in metadata
5. `test_generate_with_invalid_voices_raises_error` - Error handling for missing voices
6. `test_generate_with_empty_script_raises_error` - Error handling for empty input
7. `test_cleanup_removes_temporary_files` - Cleanup verification
8. `test_generate_with_gpu_acceleration` - GPU usage verification

**Test Example**:
```python
import pytest
from pathlib import Path
from tts_service.core.vibevoice_client import VibeVoiceClient

class TestVibeVoiceClient:

    @pytest.mark.asyncio
    async def test_generate_creates_audio_file(self, tmp_path):
        """Should generate audio file from multi-speaker script"""
        # Arrange
        models_dir = "/path/to/models"
        voices_dir = "/path/to/voices"
        client = VibeVoiceClient(models_dir, voices_dir)
        await client.initialize()

        script = """
        Speaker 0: Welcome to today's episode!
        Speaker 1: Thanks for having me!
        Speaker 0: Let's dive into the topics.
        """

        # Act
        audio_path, metadata = await client.generate(
            script=script,
            voice_files=["en-Alice_woman", "en-Carter_man"],
            num_speakers=2,
            output_dir=str(tmp_path)
        )

        # Assert
        assert Path(audio_path).exists()
        assert Path(audio_path).suffix == ".wav"
        assert metadata["duration"] > 0
        assert metadata["num_speakers"] == 2
        assert metadata["sample_rate"] == 44100
```

**Run tests** (they should FAIL):
```bash
pytest tests/unit/test_vibevoice_client.py -v
```

#### Unit Tests: Audio Processor (7 tests)

**File**: `tests/unit/test_audio_processor.py`

**Test List**:
1. `test_normalize_audio_to_target_lufs` - Verify loudness normalization
2. `test_convert_wav_to_mp3` - Verify format conversion
3. `test_compress_audio_to_bitrate` - Verify compression
4. `test_get_audio_metadata` - Verify metadata extraction
5. `test_process_handles_corrupt_audio_file` - Error handling
6. `test_process_preserves_audio_quality` - Quality verification
7. `test_normalize_with_custom_target` - Custom parameter handling

#### Unit Tests: Episode Concatenator (6 tests)

**File**: `tests/unit/test_episode_concatenator.py`

**Test List**:
1. `test_concatenate_multiple_segments_with_crossfade` - Verify crossfade assembly
2. `test_concatenate_single_segment` - Handle single segment case
3. `test_concatenate_applies_final_normalization` - Verify normalization
4. `test_concatenate_respects_segment_order` - Verify sequence_number ordering
5. `test_concatenate_handles_missing_file` - Error handling
6. `test_concatenate_with_custom_crossfade_duration` - Custom parameters

#### Unit Tests: Segment Processor (10 tests)

**File**: `tests/unit/test_segment_processor.py`

**Test List**:
1. `test_poll_for_work_returns_pending_segment` - Verify polling logic
2. `test_poll_for_work_respects_for_update_skip_locked` - Verify locking
3. `test_poll_for_work_returns_none_when_empty` - Handle no work case
4. `test_process_segment_updates_status_to_generating` - Status update
5. `test_process_segment_generates_audio` - Audio generation
6. `test_process_segment_stores_file` - File storage
7. `test_process_segment_updates_to_done` - Completion status
8. `test_process_segment_retries_on_failure` - Retry logic (3 attempts)
9. `test_process_segment_marks_failed_after_3_retries` - Final failure
10. `test_check_episode_complete_triggers_concatenation` - Auto-concat trigger

#### Integration Tests: Complete Workflow (5 tests)

**File**: `tests/integration/test_tts_workflow.py`

**Test List**:
1. `test_complete_episode_generation_workflow` - End-to-end test
2. `test_parallel_segment_processing` - Concurrent handling
3. `test_episode_concatenation_after_all_segments_done` - Auto-concat
4. `test_progress_tracking_updates` - Progress visibility
5. `test_database_connection_retry_on_failure` - Connection resilience

**Run tests** (they should FAIL):
```bash
pytest tests/unit/ -v
pytest tests/integration/ -v
```

### Expected Test Status After Phase 2

```
Total: 36 failed, 0 passed
```

**This is CORRECT**. You've written tests that describe the desired behavior.

---

### Phase 3: Implement VibeVoice Client (3-4 hours)

**File**: `tts_service/core/vibevoice_client.py`

#### Implementation Checklist

- [ ] Class: `VibeVoiceClient`
- [ ] Method: `__init__(models_dir: str, voices_dir: str)` - Initialize paths
- [ ] Method: `initialize() -> None` - Load model and voices into GPU memory
- [ ] Method: `generate(script: str, voice_files: list, num_speakers: int, **kwargs) -> tuple[str, dict]` - Generate audio
- [ ] Method: `cleanup() -> None` - Unload model from GPU
- [ ] GPU memory management with caching
- [ ] Type hints on all functions
- [ ] Docstrings on all public methods
- [ ] Logging: All operations with structlog

#### Key Implementation from Design Document

**VibeVoice Generation**:
```python
import torch
import numpy as np
from pathlib import Path
import structlog

logger = structlog.get_logger()

class VibeVoiceClient:
    """
    VibeVoice TTS client with GPU acceleration and multi-speaker support.

    Handles model loading, voice management, and audio generation using
    Microsoft's VibeVoice engine. Supports both 1.5B and 7B models.
    """

    def __init__(self, models_dir: str, voices_dir: str):
        """
        Initialize VibeVoice client.

        Args:
            models_dir: Path to VibeVoice model directory
            voices_dir: Path to voice embeddings directory
        """
        self.models_dir = Path(models_dir)
        self.voices_dir = Path(voices_dir)
        self.model = None
        self.voices = {}
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

        logger.info(
            "vibevoice_client_initialized",
            models_dir=str(self.models_dir),
            voices_dir=str(self.voices_dir),
            device=self.device
        )

    async def initialize(self) -> None:
        """
        Load model and voices into memory.

        This method should be called once at startup to load the model
        into GPU memory. Subsequent generate() calls reuse the loaded model.

        Raises:
            FileNotFoundError: If model or voices directory doesn't exist
            RuntimeError: If GPU not available but CUDA model specified
        """
        if not self.models_dir.exists():
            raise FileNotFoundError(f"Models directory not found: {self.models_dir}")

        if not self.voices_dir.exists():
            raise FileNotFoundError(f"Voices directory not found: {self.voices_dir}")

        logger.info("loading_vibevoice_model", models_dir=str(self.models_dir))

        # Load VibeVoice model (implementation depends on VibeVoice API)
        # This is a simplified example - actual implementation will vary
        # based on VibeVoice's specific API

        logger.info(
            "vibevoice_model_loaded",
            device=self.device,
            memory_gb=torch.cuda.memory_allocated() / 1e9 if self.device == "cuda" else 0
        )

    async def generate(
        self,
        script: str,
        voice_files: list[str],
        num_speakers: int,
        cfg_scale: float = 1.3,
        output_dir: str = "/tmp",
        output_format: str = "wav"
    ) -> tuple[str, dict]:
        """
        Generate audio from multi-speaker script.

        VibeVoice natively handles multi-speaker scripts with "Speaker 0:",
        "Speaker 1:" markers. No need to parse or split the script.

        Args:
            script: Multi-speaker script with "Speaker N:" markers
            voice_files: List of voice file names (without .npy extension)
            num_speakers: Number of speakers in the script
            cfg_scale: Classifier-free guidance scale (1.0-2.0, default 1.3)
            output_dir: Directory to save generated audio
            output_format: Output format ("wav" or "mp3")

        Returns:
            Tuple of (audio_file_path, metadata_dict)
            metadata_dict contains: duration, num_speakers, sample_rate, generation_time

        Raises:
            ValueError: If script is empty or voice_files mismatch num_speakers
            FileNotFoundError: If voice files not found
            RuntimeError: If audio generation fails

        Example:
            >>> script = "Speaker 0: Hello!\\nSpeaker 1: Hi there!"
            >>> path, meta = await client.generate(
            ...     script, ["voice1", "voice2"], num_speakers=2
            ... )
            >>> print(meta["duration"])
            3.5
        """
        if not script or not script.strip():
            raise ValueError("Script cannot be empty")

        if len(voice_files) != num_speakers:
            raise ValueError(
                f"Number of voice files ({len(voice_files)}) must match "
                f"num_speakers ({num_speakers})"
            )

        logger.info(
            "generating_audio",
            num_speakers=num_speakers,
            script_length=len(script),
            voices=voice_files
        )

        start_time = time.time()

        # Load voice embeddings
        voices = []
        for voice_file in voice_files:
            voice_path = self.voices_dir / f"{voice_file}.npy"
            if not voice_path.exists():
                raise FileNotFoundError(f"Voice file not found: {voice_path}")
            voices.append(np.load(voice_path))

        # Generate audio using VibeVoice
        # (Implementation depends on VibeVoice API - this is simplified)
        output_path = Path(output_dir) / f"segment_{uuid.uuid4()}.{output_format}"

        # VibeVoice generation call here
        # audio = self.model.generate(script, voices, cfg_scale)
        # audio.save(output_path)

        generation_time = time.time() - start_time

        # Extract metadata
        # duration = len(audio) / sample_rate
        # metadata = {
        #     "duration": duration,
        #     "num_speakers": num_speakers,
        #     "sample_rate": 44100,
        #     "generation_time": generation_time
        # }

        logger.info(
            "audio_generated",
            output_path=str(output_path),
            duration=metadata["duration"],
            generation_time=generation_time
        )

        return str(output_path), metadata

    async def cleanup(self) -> None:
        """Unload model from GPU memory."""
        if self.model is not None:
            del self.model
            if self.device == "cuda":
                torch.cuda.empty_cache()

            logger.info("vibevoice_model_unloaded")
```

**IMPORTANT**: The actual VibeVoice API integration will require studying the POC files in `examples_only_TO_DELETE/` for reference patterns, but creating NEW implementations in `tts_service/core/`.

#### Run Unit Tests (should PASS now)

```bash
pytest tests/unit/test_vibevoice_client.py -v --cov=tts_service/core/vibevoice_client.py
```

**Expected Output**:
```
Total: 8 passed, 0 failed
Coverage: 90%+ for tts_service/core/vibevoice_client.py
```

---

### Phase 4: Implement Audio Processor (2-3 hours)

**File**: `tts_service/core/audio_processor.py`

#### Implementation Checklist

- [ ] Class: `AudioProcessor`
- [ ] Method: `normalize_audio(input_path: str, target_lufs: float = -16.0) -> str` - Loudness normalization
- [ ] Method: `convert_to_mp3(input_path: str, bitrate: str = "192k") -> str` - Format conversion
- [ ] Method: `get_metadata(audio_path: str) -> dict` - Extract audio metadata
- [ ] Method: `process(input_path: str, **kwargs) -> str` - Complete processing pipeline
- [ ] FFmpeg command building with proper error handling
- [ ] Type hints on all functions
- [ ] Docstrings on all public methods
- [ ] Logging: All operations with structlog

#### Key Implementation from Design Document

```python
import subprocess
from pathlib import Path
import structlog

logger = structlog.get_logger()

class AudioProcessor:
    """
    Audio processing with FFmpeg for normalization and format conversion.

    Handles loudness normalization (-16 LUFS), MP3 conversion, compression,
    and metadata extraction.
    """

    def __init__(self):
        """Initialize audio processor."""
        # Verify FFmpeg is available
        try:
            subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                check=True
            )
        except FileNotFoundError:
            raise RuntimeError("FFmpeg not found. Please install FFmpeg.")

        logger.info("audio_processor_initialized")

    async def normalize_audio(
        self,
        input_path: str,
        target_lufs: float = -16.0,
        true_peak: float = -1.5,
        lra: float = 11.0
    ) -> str:
        """
        Normalize audio loudness to target LUFS.

        Uses FFmpeg loudnorm filter for EBU R128 loudness normalization.

        Args:
            input_path: Path to input audio file
            target_lufs: Target integrated loudness in LUFS (default: -16.0)
            true_peak: Target true peak in dBTP (default: -1.5)
            lra: Target loudness range in LU (default: 11.0)

        Returns:
            Path to normalized audio file

        Raises:
            subprocess.CalledProcessError: If FFmpeg command fails

        Example:
            >>> processor = AudioProcessor()
            >>> normalized = await processor.normalize_audio("/tmp/audio.wav")
        """
        input_path = Path(input_path)
        output_path = input_path.parent / f"{input_path.stem}_normalized{input_path.suffix}"

        logger.info(
            "normalizing_audio",
            input_path=str(input_path),
            target_lufs=target_lufs
        )

        cmd = [
            "ffmpeg",
            "-i", str(input_path),
            "-af", f"loudnorm=I={target_lufs}:TP={true_peak}:LRA={lra}",
            "-ar", "44100",
            "-y",
            str(output_path)
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            logger.error(
                "normalization_failed",
                error=result.stderr
            )
            raise subprocess.CalledProcessError(
                result.returncode,
                cmd,
                stderr=result.stderr
            )

        logger.info("audio_normalized", output_path=str(output_path))
        return str(output_path)

    async def convert_to_mp3(
        self,
        input_path: str,
        bitrate: str = "192k",
        sample_rate: int = 44100
    ) -> str:
        """
        Convert audio to MP3 format.

        Args:
            input_path: Path to input audio file
            bitrate: Output bitrate (default: "192k")
            sample_rate: Output sample rate (default: 44100)

        Returns:
            Path to MP3 file

        Raises:
            subprocess.CalledProcessError: If FFmpeg command fails
        """
        input_path = Path(input_path)
        output_path = input_path.parent / f"{input_path.stem}.mp3"

        logger.info(
            "converting_to_mp3",
            input_path=str(input_path),
            bitrate=bitrate
        )

        cmd = [
            "ffmpeg",
            "-i", str(input_path),
            "-acodec", "libmp3lame",
            "-ab", bitrate,
            "-ar", str(sample_rate),
            "-ac", "2",  # Stereo
            "-y",
            str(output_path)
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            logger.error("conversion_failed", error=result.stderr)
            raise subprocess.CalledProcessError(
                result.returncode,
                cmd,
                stderr=result.stderr
            )

        logger.info("audio_converted", output_path=str(output_path))
        return str(output_path)
```

#### Run Unit Tests (should PASS now)

```bash
pytest tests/unit/test_audio_processor.py -v --cov=tts_service/core/audio_processor.py
```

**Expected Output**:
```
Total: 7 passed, 0 failed
Coverage: 85%+ for tts_service/core/audio_processor.py
```

---

### Phase 5: Implement Episode Concatenator (2-3 hours)

**File**: `tts_service/core/episode_concatenator.py`

#### Implementation Checklist

- [ ] Class: `EpisodeConcatenator`
- [ ] Method: `concatenate(segment_paths: list[str], crossfade_ms: int = 500) -> str` - Assemble episode
- [ ] Method: `_build_ffmpeg_filter(num_segments: int, crossfade_sec: float) -> str` - Build crossfade filter
- [ ] FFmpeg acrossfade filter with curve configuration
- [ ] Final normalization after concatenation
- [ ] Type hints on all functions
- [ ] Docstrings on all public methods
- [ ] Logging: All operations with structlog

**See DD-14 Section 5.3 for complete implementation example**

#### Run Unit Tests (should PASS now)

```bash
pytest tests/unit/test_episode_concatenator.py -v --cov=tts_service/core/episode_concatenator.py
```

**Expected Output**:
```
Total: 6 passed, 0 failed
Coverage: 85%+ for tts_service/core/episode_concatenator.py
```

---

### Phase 6: Implement Database Layer (2 hours)

**File**: `tts_service/db/database.py` + `tts_service/db/queries.py`

#### Implementation Checklist

- [ ] Class: `Database`
- [ ] Method: `connect() -> None` - Establish async connection pool
- [ ] Method: `poll_for_work() -> Optional[dict]` - Poll with FOR UPDATE SKIP LOCKED
- [ ] Method: `update_segment_status(segment_id: int, status: str, **kwargs) -> None` - Update status
- [ ] Method: `get_episode_completion_status(episode_id: int) -> dict` - Check if all segments done
- [ ] Connection pooling with asyncpg
- [ ] Transaction management with explicit COMMIT before long operations
- [ ] Type hints on all functions
- [ ] Docstrings on all public methods
- [ ] Logging: All database operations with structlog

**See DD-14 Section 6.1-6.2 for complete implementation examples**

---

### Phase 7: Implement Storage Layer (1-2 hours)

**File**: `tts_service/storage/file_storage.py`

#### Implementation Checklist

- [ ] Class: `FileStorage`
- [ ] Method: `save(file_path: str, destination_key: str) -> str` - Save file
- [ ] Method: `get_url(key: str) -> str` - Get file URL
- [ ] Path structure: `/podcast_{id}/episode_{id}/segment_{type}_{id}.mp3`
- [ ] Directory creation with proper permissions
- [ ] Type hints on all functions
- [ ] Docstrings on all public methods

---

### Phase 8: Implement Segment Processor (3-4 hours)

**File**: `tts_service/worker/segment_processor.py`

#### Implementation Checklist

- [ ] Class: `SegmentProcessor`
- [ ] Method: `poll_for_work() -> Optional[dict]` - Poll database
- [ ] Method: `process_segment(segment: dict) -> None` - Complete processing pipeline
- [ ] Method: `_update_progress(segment_id: int, stage: str, percent: int) -> None` - Progress tracking
- [ ] Method: `_handle_segment_error(segment_id: int, error: Exception) -> None` - Error handling with retry logic
- [ ] Integration of all components: VibeVoice, AudioProcessor, Storage, Database
- [ ] 3-retry logic with exponential backoff
- [ ] Auto-concatenation check after each segment completion
- [ ] Type hints on all functions
- [ ] Docstrings on all public methods
- [ ] Logging: All operations with structlog

**See DD-14 Section 7.2 for complete implementation example**

#### Run Unit Tests (should PASS now)

```bash
pytest tests/unit/test_segment_processor.py -v --cov=tts_service/worker/segment_processor.py
```

**Expected Output**:
```
Total: 10 passed, 0 failed
Coverage: 85%+ for tts_service/worker/segment_processor.py
```

---

### Phase 9: Implement Worker Main Loop (1-2 hours)

**File**: `tts_service/worker/main.py`

#### Implementation Checklist

- [ ] Function: `main() -> None` - Worker loop entry point
- [ ] Initialize all components (VibeVoice, AudioProcessor, Database, Storage)
- [ ] Infinite loop with 5-second sleep when no work
- [ ] Graceful shutdown on SIGTERM/SIGINT
- [ ] Error handling with logging
- [ ] Type hints on all functions
- [ ] Docstrings

**See DD-14 Section 7.1 for complete implementation example**

---

### Phase 10: Configuration and Settings (1 hour)

**File**: `tts_service/config/settings.py`

#### Implementation Checklist

- [ ] Class: `Settings` (Pydantic BaseSettings)
- [ ] Environment variables: `DATABASE_URL`, `STORAGE_BACKEND`, `VIBEVOICE_MODELS_DIR`, `VIBEVOICE_VOICES_DIR`
- [ ] Development vs Production configurations
- [ ] Type hints on all fields
- [ ] Default values

---

### Phase 11: Docker Configuration (2-3 hours)

**File**: `tts_service/Dockerfile` + `tts_service/docker-compose.yml`

#### Implementation Checklist

- [ ] Dockerfile with NVIDIA GPU runtime
- [ ] Python 3.11+ base image
- [ ] FFmpeg installation
- [ ] Requirements installation
- [ ] Volume mounts for models, voices, storage
- [ ] Environment variable configuration
- [ ] docker-compose.yml for development
- [ ] docker-compose.prod.yml for production with VPN

**See DD-14 Section 9 for complete Docker configurations**

#### Test Docker Build

```bash
cd tts_service
docker build -t podforger-tts:latest .
```

**Expected**: Build succeeds without errors

#### Test Docker Compose (Development)

```bash
docker-compose up -d
docker-compose logs -f tts-service
```

**Expected**: Service starts, connects to database, begins polling for work

---

### Phase 12: Integration Testing (2-3 hours)

#### Run Full Integration Tests

```bash
pytest tests/integration/ -v --cov=tts_service --cov-report=term-missing
```

**Expected**:
```
Total: 5 passed, 0 failed
Coverage: 80%+ for tts_service/
```

#### Manual End-to-End Test

```bash
# 1. Start TTS service
docker-compose up -d

# 2. Insert test segment into database
psql -d podforger -c "
INSERT INTO episode_segments (
    episode_id, segment_type, sequence_number, script,
    caster_ids, status, created_at
) VALUES (
    1, 'intro', 1, 'Speaker 0: Welcome to today''s episode!',
    ARRAY[1], 'pending', NOW()
) RETURNING id;
"

# 3. Watch logs for processing
docker-compose logs -f tts-service

# Expected output:
# - segment_polled (segment_id=X)
# - status_updated (status='generating')
# - vibevoice_generation_started
# - audio_generated
# - audio_processing_started
# - audio_normalized
# - audio_converted_to_mp3
# - file_stored (path=/podcast_1/episode_1/segment_intro_X.mp3)
# - segment_completed

# 4. Verify segment status in database
psql -d podforger -c "
SELECT id, status, processing_stage, progress_percent, audio_file_path
FROM episode_segments WHERE id = X;
"

# Expected:
# status = 'done'
# processing_stage = 'done'
# progress_percent = 100
# audio_file_path = '/podcast_1/episode_1/segment_intro_X.mp3'

# 5. Verify audio file exists
ls -lh storage/podcast_1/episode_1/

# Expected: segment_intro_X.mp3 exists with non-zero size
```

---

### Phase 13: Backend Migration - Remove Old TTS Code (1-2 hours)

**CRITICAL**: Only perform this phase AFTER TTS service is fully tested and working.

#### Files to DELETE from backend:

```bash
# Verify TTS service is working first!
docker-compose logs tts-service | grep "segment_completed"

# If TTS service is working correctly, delete backend TTS code:
rm backend/app/services/vibevoice_client.py
rm backend/app/services/audio_generation_service.py
rm backend/app/services/audio_processing_service.py
rm backend/app/services/audio_concatenation_service.py
rm backend/app/services/audio_storage_service.py
rm backend/app/api/v1/audio.py
rm backend/app/tasks/audio_tasks.py
```

#### Update backend code:

- Remove TTS-related imports from `backend/app/main.py`
- Remove audio generation task handlers from worker
- Update episode generation workflow to only create segments (not generate audio)
- Backend now ONLY creates `episode_segments` rows with status='pending'
- TTS service picks up pending segments automatically

#### Run Backend Tests

```bash
pytest backend/tests/ -v
```

**Expected**: All tests pass, no TTS-related code remains

---

### Phase 14: Security Setup (1-2 hours)

#### Create Restricted Database User

```sql
-- Create restricted user for TTS service
CREATE USER tts_service_user WITH PASSWORD 'SECURE_PASSWORD_HERE';

-- Grant minimal required permissions
GRANT CONNECT ON DATABASE podforger TO tts_service_user;

-- READ access to reference tables
GRANT SELECT ON podcasts TO tts_service_user;
GRANT SELECT ON episodes TO tts_service_user;
GRANT SELECT ON casters TO tts_service_user;

-- READ/WRITE access to segments table (limited columns)
GRANT SELECT ON episode_segments TO tts_service_user;
GRANT UPDATE (
    status,
    processing_stage,
    progress_percent,
    retry_count,
    last_updated,
    audio_file_path,
    audio_duration_seconds,
    error_message
) ON episode_segments TO tts_service_user;

-- No access to sensitive tables (users, api_keys, etc.)
-- No DELETE or INSERT permissions on any table
-- No write access to podcast/episode metadata
```

#### VPN Setup (Production Only)

```bash
# Install Tailscale on home server
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up

# Install Tailscale on cloud VPS
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up

# Note Tailscale IP addresses
# Home server: 100.x.x.x
# Cloud VPS: 100.y.y.y

# Update TTS service DATABASE_URL to use Tailscale IP
DATABASE_URL=postgresql://tts_service_user:password@100.y.y.y:5432/podforger
```

---

### Phase 15: Testing & Validation (2-3 hours)

#### Run Full Test Suite

```bash
# All tests
pytest tests/ -v --cov=tts_service --cov-report=html --cov-report=term-missing

# Expected output:
# Total: 36 passed, 0 failed
# Coverage: 80%+ for tts_service/
```

#### Verify Coverage

```bash
pytest tests/ --cov=tts_service --cov-report=html
# Open htmlcov/index.html
```

#### Performance Testing

```bash
# Test with multiple segments
psql -d podforger -c "
INSERT INTO episode_segments (episode_id, segment_type, sequence_number, script, caster_ids, status)
SELECT 1, 'topic', generate_series(1,5), 'Speaker 0: Test segment.', ARRAY[1], 'pending';
"

# Monitor processing time
docker-compose logs -f tts-service | grep "generation_time"

# Expected: ~2-5 seconds per minute of audio
```

---

### Phase 16: Code Review & Quality (1-2 hours)

#### Self-Review Checklist

**Code Quality**:
- [ ] All functions have type hints
- [ ] All public methods have docstrings (Google style)
- [ ] No TODO comments
- [ ] No placeholder implementations
- [ ] Consistent naming (snake_case for Python)
- [ ] No hardcoded paths or credentials

**Testing**:
- [ ] 80%+ test coverage verified
- [ ] All 36 tests passing
- [ ] No skipped tests
- [ ] Edge cases covered (empty input, missing files, database errors, GPU errors)

**Security**:
- [ ] Database user has minimal permissions
- [ ] No sensitive data in logs
- [ ] Input validation on all external data
- [ ] SQL injection prevention (using parameterized queries)
- [ ] VPN connection secured with Tailscale

**Observability**:
- [ ] Structured logging implemented (structlog)
- [ ] All critical operations logged
- [ ] Error logging includes context
- [ ] Progress tracking columns updated

#### Run Linting

```bash
cd tts_service
ruff check .
black --check .
mypy .
```

**Fix all issues before proceeding.**

---

## Success Criteria

You are DONE when ALL of the following are true:

**Functional**:
- ✅ TTS service polls database and picks up pending segments
- ✅ VibeVoice generates multi-speaker audio
- ✅ Audio processor normalizes and converts to MP3
- ✅ Episode concatenator assembles final episode with crossfade
- ✅ File storage saves audio files with correct path structure
- ✅ Progress tracking updates visible in database
- ✅ Auto-concatenation triggers when all segments complete
- ✅ 3-retry logic handles transient failures
- ✅ Segments marked 'failed' after 3 failed attempts

**Testing**:
- ✅ 36 tests passing (8 VibeVoice + 7 AudioProcessor + 6 Concatenator + 10 SegmentProcessor + 5 Integration)
- ✅ 80%+ test coverage verified
- ✅ No skipped tests
- ✅ Edge cases covered

**Security**:
- ✅ Restricted database user with minimal permissions
- ✅ VPN (Tailscale) configured for production
- ✅ No sensitive data in logs
- ✅ Input validation on all external inputs

**Quality**:
- ✅ Type hints on all functions
- ✅ Docstrings on all public methods (Google style)
- ✅ No TODO comments
- ✅ Linting passes (ruff, black, mypy)
- ✅ Structured logging implemented
- ✅ All operations logged with context

**Deployment**:
- ✅ Docker builds successfully
- ✅ docker-compose.yml works for development
- ✅ docker-compose.prod.yml works for production
- ✅ NVIDIA GPU runtime configured
- ✅ Volumes mounted correctly

**Backend Migration**:
- ✅ Old TTS code removed from backend
- ✅ Backend only creates segments (doesn't generate audio)
- ✅ Backend tests pass without TTS code

**Documentation**:
- ✅ README.md in tts_service/ explains setup and usage
- ✅ Service methods documented (docstrings)

---

## Common Pitfalls to Avoid

1. **Don't skip TDD**: Write tests FIRST, then implementation. This ensures correct behavior and prevents regressions.

2. **Don't copy POC code directly**: The POC files in `examples_only_TO_DELETE/` are REFERENCE ONLY. Create NEW implementations in `tts_service/` that follow project standards.

3. **Don't forget transaction COMMIT**: Must COMMIT after updating status to 'generating' to release database lock BEFORE long-running VibeVoice operation.

4. **Don't hardcode paths**: Use environment variables and Settings for all configuration (models dir, voices dir, storage path, database URL).

5. **Don't skip GPU verification**: Verify CUDA availability and GPU memory before loading model. Fail fast with clear error message if GPU not available.

6. **Don't forget segment ordering**: Episode concatenation MUST respect `sequence_number` to maintain correct segment order.

7. **Don't skip final normalization**: After concatenation, apply loudnorm filter to ensure consistent volume across entire episode.

8. **Don't ignore retry exhaustion**: After 3 failed attempts, mark segment as 'failed' permanently and store error message for debugging.

9. **Don't expose sensitive data**: Restricted database user should have NO access to users, api_keys, or other sensitive tables.

10. **Don't skip VPN security**: Production MUST use Tailscale VPN for database connection - never expose PostgreSQL directly to internet.

---

## Time Breakdown

| Phase | Description | Time |
|-------|-------------|------|
| 1 | Project Structure and Dependencies | 1-2h |
| 2 | TDD - Write Tests FIRST | 3-4h |
| 3 | Implement VibeVoice Client | 3-4h |
| 4 | Implement Audio Processor | 2-3h |
| 5 | Implement Episode Concatenator | 2-3h |
| 6 | Implement Database Layer | 2h |
| 7 | Implement Storage Layer | 1-2h |
| 8 | Implement Segment Processor | 3-4h |
| 9 | Implement Worker Main Loop | 1-2h |
| 10 | Configuration and Settings | 1h |
| 11 | Docker Configuration | 2-3h |
| 12 | Integration Testing | 2-3h |
| 13 | Backend Migration | 1-2h |
| 14 | Security Setup | 1-2h |
| 15 | Testing & Validation | 2-3h |
| 16 | Code Review & Quality | 1-2h |
| **Total** | | **28-37h** |

**Recommended Schedule**: 4 weeks at 7-9 hours/week

---

## References

- **Design Document**: `docs/design/DD-14-TTS-Service-Extraction.md` (complete specification, ~3,500 lines)
- **Implementation Checklist**: `docs/design/DD-14-Implementation-Checklist.md` (TDD task breakdown)
- **Database Schema**: `docs/db_datamodel.md` (episode_segments table with new columns)
- **Architecture**: `docs/architecture.md` (deployment topology with VPN)
- **TDD Methodology**: `CLAUDE.md` (80%+ coverage requirement, RED-GREEN-REFACTOR)
- **POC Reference**: `tts_service/examples_only_TO_DELETE/` (REFERENCE ONLY - do not copy directly)

---

**Remember**:
- **Quality over speed**: A well-tested, properly implemented service is worth more than a rushed, broken one.
- **TDD discipline**: RED → GREEN → REFACTOR. Write failing tests, implement to pass, then refactor.
- **80% coverage minimum**: No exceptions. Test critical paths, error handling, edge cases.
- **Complete implementations only**: No TODO comments, no stub functions, no placeholders.

Good luck! 🚀
