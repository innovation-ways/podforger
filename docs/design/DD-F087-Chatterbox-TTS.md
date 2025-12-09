# DD-F087: Chatterbox TTS Integration

**Feature ID**: F087
**Status**: Draft
**Author**: Claude Code
**Created**: 2025-12-09
**Last Updated**: 2025-12-09
**Workflow**: A (Full Pipeline) - New standalone service
**Estimated Time**: ~26 hours (3-4 days)

---

## 1. Executive Summary

### 1.1 Problem Statement

PodForger currently uses VibeVoice as the sole TTS provider, which has been slow for audio generation. A Chatterbox TTS proof-of-concept has been developed that shows promising performance (~8s for 10s of audio with cached voices). This design document specifies the integration of Chatterbox as a production TTS provider.

### 1.2 Business Requirements

1. **Chatterbox as Second TTS Provider**: Run Chatterbox alongside VibeVoice on the same GPU server
2. **Leverage F085 Infrastructure**: Use existing multi-TTS provider framework (no database changes)
3. **Voice File Reuse**: Use same voice files as VibeVoice
4. **Audio Normalization**: Professional audio quality with two-pass loudnorm at -16 LUFS
5. **Performance**: Voice caching at startup for fast generation (~0.5s per voice preload)
6. **Reliability**: Job queue pattern with retry logic and heartbeat monitoring

### 1.3 Solution Overview

1. **STANDALONE DOCKER SERVICE**: `tts_chatterbox/` directory with complete service
2. **JOB QUEUE PATTERN**: Poll `tts_jobs WHERE tts_provider='chatterbox' AND status='pending'`
3. **VOICE CACHING**: Preload all voice conditionals at startup for performance
4. **AUDIO PIPELINE**: Parse script -> Generate segments -> Concatenate -> Normalize -> MP3
5. **BACKEND INTEGRATION**: ChatterboxProvider stub for TTSProviderFactory registration
6. **GPU SHARING**: Both services run on RTX 5090 (~13GB combined VRAM)

### 1.4 Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Service architecture | Standalone Docker container | Isolates GPU memory, matches VibeVoice pattern |
| Voice caching | Preload at startup | Eliminates 10s per-request conditioning time |
| Audio normalization | Two-pass loudnorm | Professional podcast quality at -16 LUFS |
| Script format | "Speaker N:" | Matches existing PodForger format |
| MP3 encoding | 192kbps VBR | Balance of quality and file size |
| Database changes | None | F085 already added 'chatterbox' support |

### 1.5 Prerequisites

From F085 (already implemented):
- `tts_jobs.tts_provider` column supports 'chatterbox' value
- `podcasts.tts_provider` CHECK constraint includes 'chatterbox'
- `TTSProvider` abstract base class exists
- `TTSProviderFactory` pattern exists

---

## 2. Architecture Design

### 2.1 System Architecture

```
┌─────────────────────┐     ┌─────────────────────┐
│  FastAPI Backend    │     │   PostgreSQL DB     │
│  (Cloud VPS)        │────▶│   tts_jobs table    │
└─────────────────────┘     └──────────┬──────────┘
                                       │
                    ┌──────────────────┼──────────────────┐
                    │                  │                  │
                    ▼                  ▼                  ▼
         ┌──────────────────┐ ┌──────────────────┐
         │ tts_vibevoice    │ │ tts_chatterbox   │ ◀── NEW
         │ Docker Container │ │ Docker Container │
         │                  │ │                  │
         │ polls:           │ │ polls:           │
         │ tts_provider=    │ │ tts_provider=    │
         │ 'vibevoice'      │ │ 'chatterbox'     │
         └──────────────────┘ └──────────────────┘
                    │                  │
                    └────────┬─────────┘
                             ▼
                    ┌──────────────────┐
                    │  RTX 5090 GPU    │
                    │  24GB VRAM       │
                    │  ~13GB combined  │
                    └──────────────────┘
```

### 2.2 Data Flow

```
1. Backend creates TTS job
   └─▶ tts_jobs (status='pending', tts_provider='chatterbox')

2. Chatterbox worker polls database
   └─▶ SELECT * FROM tts_jobs WHERE status='pending' AND tts_provider='chatterbox'

3. Job processing
   ├─▶ Parse script into segments ("Speaker 0:", "Speaker 1:", ...)
   ├─▶ Generate audio for each segment (using cached voice conditionals)
   ├─▶ Concatenate segments
   ├─▶ Normalize audio (two-pass loudnorm at -16 LUFS)
   └─▶ Convert to MP3 (192kbps)

4. Update job status
   └─▶ UPDATE tts_jobs SET status='completed', audio_file_path=..., audio_duration_seconds=...
```

### 2.3 GPU Resource Management

| Service | VRAM Usage | Container |
|---------|------------|-----------|
| VibeVoice | ~7GB | tts_vibevoice |
| Chatterbox | ~6GB | tts_chatterbox |
| **Combined** | **~13GB** | 11GB headroom on 24GB GPU |

**GPU Contention Handling**:
- Both containers use `NVIDIA_VISIBLE_DEVICES=0`
- OOM retry with `torch.cuda.empty_cache()` and 5-second backoff
- Jobs queue while GPU is busy

---

## 3. Directory Structure

### 3.1 Service Layout

```
tts_chatterbox/
├── Dockerfile                              # CUDA 12.8 + FFmpeg 7.x + PyTorch
├── docker-compose.yml                      # Standalone deployment
├── docker-compose.override.yml             # Local dev overrides (optional)
├── requirements.txt                        # Python dependencies
├── pyproject.toml                          # Project metadata
├── .env.example                            # Environment template
├── README.md                               # Service documentation
│
├── src/
│   └── chatterbox_service/
│       ├── __init__.py                     # Package init with version
│       ├── main.py                         # FastAPI app + worker startup
│       │
│       ├── config/
│       │   ├── __init__.py
│       │   └── settings.py                 # Pydantic Settings configuration
│       │
│       ├── core/
│       │   ├── __init__.py
│       │   ├── chatterbox_client.py        # Model wrapper + voice caching
│       │   ├── script_parser.py            # "Speaker N:" format parser
│       │   └── audio_processor.py          # Concatenation + normalization
│       │
│       ├── db/
│       │   ├── __init__.py
│       │   └── database.py                 # asyncpg connection management
│       │
│       ├── worker/
│       │   ├── __init__.py
│       │   ├── job_worker.py               # Entry point, heartbeat, shutdown
│       │   └── job_processor.py            # Poll, process, update jobs
│       │
│       └── api/
│           ├── __init__.py
│           └── health.py                   # /health, /ready endpoints
│
└── tests/
    ├── __init__.py
    ├── conftest.py                         # Test fixtures
    ├── unit/
    │   ├── __init__.py
    │   ├── test_chatterbox_client.py       # Model wrapper tests
    │   ├── test_script_parser.py           # Parser tests
    │   └── test_audio_processor.py         # Audio pipeline tests
    └── integration/
        ├── __init__.py
        └── test_job_processing.py          # End-to-end job tests
```

---

## 4. Component Specifications

### 4.1 ChatterboxClient (`core/chatterbox_client.py`)

**Purpose**: Wrapper for ChatterboxTTS model with voice caching for performance.

**Key Features**:
- Load model at startup (~60-120s first run, faster with cached weights)
- Preload all voice conditionals (~0.5s per voice)
- Generate audio with cached voice lookup (O(1))
- Handle GPU OOM with retry logic

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple
import asyncio
import numpy as np
import torch

@dataclass
class GenerationResult:
    """Result of audio generation."""
    audio: np.ndarray
    sample_rate: int
    duration_seconds: float
    generation_time_seconds: float
    voice_id: str

class ChatterboxClient:
    """
    Chatterbox TTS client with voice caching.

    Voice caching is critical for performance:
    - prepare_conditionals() takes ~0.5s per voice
    - Preloading at startup eliminates per-request latency
    - Reduces generation time from ~15s to ~8s for 10s audio

    Attributes:
        model: ChatterboxTTS model instance
        voice_cache: Dict mapping voice_id to cached Conditionals
        sample_rate: Output sample rate (24000 Hz for Chatterbox)
    """

    SAMPLE_RATE = 24000  # Chatterbox native sample rate

    def __init__(self, voices_dir: Path, device: str = "cuda"):
        """
        Initialize client.

        Args:
            voices_dir: Directory containing voice WAV files
            device: PyTorch device ('cuda' or 'cpu')
        """
        self.voices_dir = voices_dir
        self.device = device
        self.model = None
        self.voice_cache: Dict[str, object] = {}  # voice_id -> Conditionals

    async def initialize(self) -> Dict[str, float]:
        """
        Load model and preload all voice conditionals.

        Returns:
            Dict of voice_id -> preload_time_seconds
        """
        # Load model (blocking, run in thread)
        self.model = await asyncio.to_thread(
            self._load_model
        )

        # Preload voices
        preload_times = await self._preload_voices()
        return preload_times

    def _load_model(self):
        """Load ChatterboxTTS model."""
        from chatterbox.tts import ChatterboxTTS
        return ChatterboxTTS.from_pretrained(torch.device(self.device))

    async def _preload_voices(self) -> Dict[str, float]:
        """Preload all voice conditionals."""
        import time
        preload_times = {}

        voice_files = list(self.voices_dir.glob("*.wav"))
        for voice_file in voice_files:
            voice_id = voice_file.stem
            start = time.perf_counter()

            # Prepare conditionals (blocking, run in thread)
            await asyncio.to_thread(
                self.model.prepare_conditionals,
                str(voice_file)
            )

            # Cache the conditionals
            self.voice_cache[voice_id] = self.model.conds
            preload_times[voice_id] = time.perf_counter() - start

        return preload_times

    async def generate(
        self,
        text: str,
        voice_id: str,
        language_code: str = "en",
        exaggeration: float = 0.5,
        cfg_weight: float = 0.3,
        temperature: float = 0.8,
    ) -> GenerationResult:
        """
        Generate audio for text using cached voice.

        Args:
            text: Text to synthesize
            voice_id: Voice identifier (stem of WAV filename)
            language_code: ISO 639-1 language code
            exaggeration: Voice expressiveness (0.25-2.0)
            cfg_weight: Classifier-free guidance (0.0-1.0)
            temperature: Sampling temperature (0.05-5.0)

        Returns:
            GenerationResult with audio array and metadata

        Raises:
            ValueError: If voice_id not in cache
            RuntimeError: On generation failure
        """
        import time

        if voice_id not in self.voice_cache:
            raise ValueError(f"Voice '{voice_id}' not preloaded. Available: {list(self.voice_cache.keys())}")

        # Set cached conditionals
        self.model.conds = self.voice_cache[voice_id]

        # Generate audio (blocking, run in thread)
        start = time.perf_counter()
        wav = await asyncio.to_thread(
            self._generate_sync,
            text, exaggeration, cfg_weight, temperature
        )
        generation_time = time.perf_counter() - start

        # Convert to numpy
        audio = wav.squeeze(0).cpu().numpy()
        duration = len(audio) / self.SAMPLE_RATE

        return GenerationResult(
            audio=audio,
            sample_rate=self.SAMPLE_RATE,
            duration_seconds=duration,
            generation_time_seconds=generation_time,
            voice_id=voice_id,
        )

    def _generate_sync(
        self,
        text: str,
        exaggeration: float,
        cfg_weight: float,
        temperature: float,
    ) -> torch.Tensor:
        """Synchronous generation (called in thread)."""
        return self.model.generate(
            text,
            audio_prompt_path=None,  # Using cached conditionals
            exaggeration=exaggeration,
            cfg_weight=cfg_weight,
            temperature=temperature,
        )

    @property
    def cached_voices(self) -> list[str]:
        """List of cached voice IDs."""
        return list(self.voice_cache.keys())

    @property
    def is_ready(self) -> bool:
        """Check if model and voices are loaded."""
        return self.model is not None and len(self.voice_cache) > 0
```

### 4.2 ScriptParser (`core/script_parser.py`)

**Purpose**: Parse multi-speaker scripts with "Speaker N:" format into segments.

```python
from dataclasses import dataclass
from pathlib import Path
import re
from typing import List, Optional

@dataclass
class ScriptSegment:
    """Parsed segment from multi-speaker script."""
    speaker_id: int
    text: str
    voice_file: str
    order: int

class ScriptParserError(Exception):
    """Error during script parsing."""
    pass

class ScriptParser:
    """
    Parse "Speaker N:" format scripts into segments.

    Expected format:
        Speaker 0: Hello and welcome to the show.
        Speaker 1: Thanks for having me!
        Speaker 0: Let's talk about AI.

    Each speaker ID maps to a voice file by index in voice_files list.
    """

    # Regex pattern for "Speaker N: text" format
    SPEAKER_PATTERN = re.compile(
        r"Speaker\s+(\d+)\s*:\s*(.+?)(?=Speaker\s+\d+\s*:|$)",
        re.DOTALL | re.IGNORECASE
    )

    def parse(
        self,
        script: str,
        voice_files: List[str],
    ) -> List[ScriptSegment]:
        """
        Parse script into segments with voice assignments.

        Args:
            script: Multi-speaker script with "Speaker N:" markers
            voice_files: List of voice file paths ordered by speaker ID

        Returns:
            List of ScriptSegment with speaker_id, text, voice_file, order

        Raises:
            ScriptParserError: On parsing failures
        """
        if not script or not script.strip():
            raise ScriptParserError("Empty script provided")

        if not voice_files:
            raise ScriptParserError("No voice files provided")

        segments = []

        for order, match in enumerate(self.SPEAKER_PATTERN.finditer(script)):
            speaker_id = int(match.group(1))
            text = self._normalize_text(match.group(2))

            if not text:
                raise ScriptParserError(f"Empty text for Speaker {speaker_id} at position {order}")

            # Map speaker to voice file (0-indexed)
            if speaker_id >= len(voice_files):
                raise ScriptParserError(
                    f"Speaker {speaker_id} has no voice file. "
                    f"Available speakers: 0-{len(voice_files)-1}"
                )

            voice_file = voice_files[speaker_id]

            segments.append(ScriptSegment(
                speaker_id=speaker_id,
                text=text,
                voice_file=voice_file,
                order=order,
            ))

        if not segments:
            raise ScriptParserError(
                "No segments found. Script must use 'Speaker N:' format"
            )

        return segments

    def _normalize_text(self, text: str) -> str:
        """Normalize whitespace in text."""
        # Replace multiple whitespace with single space
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def validate_script(
        self,
        script: str,
        voice_files: List[str],
    ) -> List[str]:
        """
        Validate script without parsing.

        Returns:
            List of warning messages (empty if valid)
        """
        warnings = []

        try:
            segments = self.parse(script, voice_files)

            # Check segment lengths
            for seg in segments:
                if len(seg.text) > 500:
                    warnings.append(
                        f"Segment {seg.order} (Speaker {seg.speaker_id}) "
                        f"is {len(seg.text)} chars. Consider splitting for better quality."
                    )

            # Check speaker distribution
            speaker_counts = {}
            for seg in segments:
                speaker_counts[seg.speaker_id] = speaker_counts.get(seg.speaker_id, 0) + 1

            unused_speakers = set(range(len(voice_files))) - set(speaker_counts.keys())
            if unused_speakers:
                warnings.append(f"Unused speakers: {sorted(unused_speakers)}")

        except ScriptParserError as e:
            warnings.append(f"Parse error: {e}")

        return warnings
```

### 4.3 AudioProcessor (`core/audio_processor.py`)

**Purpose**: Audio concatenation, normalization, and MP3 conversion.

```python
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple
import asyncio
import json
import subprocess
import tempfile
import numpy as np
import soundfile as sf

@dataclass
class NormalizationResult:
    """Result of audio normalization."""
    output_path: Path
    input_loudness_lufs: float
    output_loudness_lufs: float
    true_peak_dbtp: float
    loudness_range_lu: float

class AudioProcessorError(Exception):
    """Error during audio processing."""
    pass

class AudioProcessor:
    """
    Audio processing pipeline for TTS output.

    Features:
    - Segment concatenation
    - Two-pass loudnorm normalization at -16 LUFS
    - MP3 conversion at 192kbps

    Requires FFmpeg 7.x with loudnorm filter support.
    """

    # Podcast-standard normalization parameters
    TARGET_LOUDNESS_LUFS = -16.0
    TRUE_PEAK_DBTP = -1.5
    LOUDNESS_RANGE_LU = 11.0

    # MP3 encoding parameters
    MP3_BITRATE = "192k"
    MP3_QUALITY = 2  # VBR quality (0-9, lower is better)

    def __init__(
        self,
        sample_rate: int = 24000,
        target_loudness: float = -16.0,
    ):
        """
        Initialize processor.

        Args:
            sample_rate: Audio sample rate (default: 24000 for Chatterbox)
            target_loudness: Target loudness in LUFS
        """
        self.sample_rate = sample_rate
        self.target_loudness = target_loudness

    async def process(
        self,
        audio_segments: List[np.ndarray],
        output_path: Path,
        normalize: bool = True,
        convert_to_mp3: bool = True,
    ) -> Tuple[Path, dict]:
        """
        Full audio processing pipeline.

        Args:
            audio_segments: List of audio arrays to concatenate
            output_path: Output file path (without extension)
            normalize: Apply loudness normalization
            convert_to_mp3: Convert final output to MP3

        Returns:
            Tuple of (final_path, metadata_dict)
        """
        # 1. Concatenate segments
        full_audio = self.concatenate(audio_segments)

        # 2. Save raw WAV
        raw_wav_path = output_path.with_suffix('.raw.wav')
        sf.write(str(raw_wav_path), full_audio, self.sample_rate)

        # 3. Normalize if requested
        if normalize:
            normalized_path = output_path.with_suffix('.normalized.wav')
            norm_result = await self.normalize_two_pass(
                raw_wav_path, normalized_path
            )
            working_path = normalized_path
            metadata = {
                "input_loudness_lufs": norm_result.input_loudness_lufs,
                "output_loudness_lufs": norm_result.output_loudness_lufs,
                "true_peak_dbtp": norm_result.true_peak_dbtp,
            }
        else:
            working_path = raw_wav_path
            metadata = {}

        # 4. Convert to MP3 if requested
        if convert_to_mp3:
            final_path = output_path.with_suffix('.mp3')
            await self.convert_to_mp3(working_path, final_path)
        else:
            final_path = working_path

        # 5. Cleanup intermediate files
        if raw_wav_path.exists() and raw_wav_path != final_path:
            raw_wav_path.unlink()
        if normalize and normalized_path.exists() and normalized_path != final_path:
            normalized_path.unlink()

        # 6. Add file metadata
        metadata["duration_seconds"] = len(full_audio) / self.sample_rate
        metadata["file_size_bytes"] = final_path.stat().st_size
        metadata["format"] = final_path.suffix.lstrip('.')

        return final_path, metadata

    def concatenate(self, segments: List[np.ndarray]) -> np.ndarray:
        """
        Concatenate audio segments.

        Args:
            segments: List of audio numpy arrays

        Returns:
            Single concatenated audio array
        """
        if not segments:
            raise AudioProcessorError("No segments to concatenate")

        if len(segments) == 1:
            return segments[0]

        return np.concatenate(segments)

    async def normalize_two_pass(
        self,
        input_path: Path,
        output_path: Path,
    ) -> NormalizationResult:
        """
        Two-pass loudness normalization using FFmpeg loudnorm.

        Pass 1: Measure input loudness
        Pass 2: Apply normalization with measured values

        This produces more accurate results than single-pass normalization.
        """
        # Pass 1: Measure loudness
        measure_cmd = [
            "ffmpeg", "-i", str(input_path),
            "-af", f"loudnorm=I={self.target_loudness}:TP={self.TRUE_PEAK_DBTP}:LRA={self.LOUDNESS_RANGE_LU}:print_format=json",
            "-f", "null", "-"
        ]

        result = await asyncio.to_thread(
            subprocess.run,
            measure_cmd,
            capture_output=True,
            text=True,
            timeout=60,
        )

        # Parse loudness measurements from stderr
        loudness_info = self._parse_loudnorm_output(result.stderr)

        # Pass 2: Apply normalization with measured values
        normalize_cmd = [
            "ffmpeg", "-y", "-i", str(input_path),
            "-af", (
                f"loudnorm=I={self.target_loudness}:TP={self.TRUE_PEAK_DBTP}:LRA={self.LOUDNESS_RANGE_LU}:"
                f"measured_I={loudness_info['input_i']}:"
                f"measured_TP={loudness_info['input_tp']}:"
                f"measured_LRA={loudness_info['input_lra']}:"
                f"measured_thresh={loudness_info['input_thresh']}:"
                f"offset={loudness_info['target_offset']}:"
                f"linear=true:print_format=summary"
            ),
            "-ar", str(self.sample_rate),
            str(output_path)
        ]

        await asyncio.to_thread(
            subprocess.run,
            normalize_cmd,
            capture_output=True,
            check=True,
            timeout=120,
        )

        return NormalizationResult(
            output_path=output_path,
            input_loudness_lufs=float(loudness_info['input_i']),
            output_loudness_lufs=self.target_loudness,
            true_peak_dbtp=float(loudness_info['input_tp']),
            loudness_range_lu=float(loudness_info['input_lra']),
        )

    def _parse_loudnorm_output(self, stderr: str) -> dict:
        """Parse loudnorm JSON output from FFmpeg stderr."""
        # Find JSON block in output
        try:
            json_start = stderr.rfind('{')
            json_end = stderr.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = stderr[json_start:json_end]
                return json.loads(json_str)
        except (json.JSONDecodeError, ValueError):
            pass

        raise AudioProcessorError(
            f"Failed to parse loudnorm output. FFmpeg stderr: {stderr[-500:]}"
        )

    async def convert_to_mp3(
        self,
        input_path: Path,
        output_path: Path,
    ) -> None:
        """
        Convert audio to MP3 format.

        Uses libmp3lame encoder with VBR quality.
        """
        cmd = [
            "ffmpeg", "-y", "-i", str(input_path),
            "-codec:a", "libmp3lame",
            "-b:a", self.MP3_BITRATE,
            "-q:a", str(self.MP3_QUALITY),
            str(output_path)
        ]

        await asyncio.to_thread(
            subprocess.run,
            cmd,
            capture_output=True,
            check=True,
            timeout=60,
        )
```

### 4.4 JobProcessor (`worker/job_processor.py`)

**Purpose**: Poll database for jobs, process them, update status.

```python
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import asyncio
import logging
import traceback

from chatterbox_service.core.chatterbox_client import ChatterboxClient
from chatterbox_service.core.script_parser import ScriptParser, ScriptParserError
from chatterbox_service.core.audio_processor import AudioProcessor, AudioProcessorError
from chatterbox_service.db.database import Database

logger = logging.getLogger(__name__)

@dataclass
class TTSJob:
    """TTS job from database."""
    job_id: int
    segment_id: int
    script_text: str
    voice_files: list[str]
    num_speakers: int
    language_code: str
    retry_count: int
    max_retries: int

class JobProcessor:
    """
    Process TTS jobs for Chatterbox provider.

    Workflow:
    1. Poll for pending jobs with tts_provider='chatterbox'
    2. Parse script into segments
    3. Generate audio for each segment
    4. Concatenate and normalize
    5. Update job status
    """

    PROVIDER_NAME = "chatterbox"

    def __init__(
        self,
        db: Database,
        client: ChatterboxClient,
        output_dir: Path,
        poll_interval: float = 5.0,
    ):
        """
        Initialize processor.

        Args:
            db: Database connection
            client: Chatterbox TTS client
            output_dir: Directory for output files
            poll_interval: Seconds between poll attempts
        """
        self.db = db
        self.client = client
        self.output_dir = output_dir
        self.poll_interval = poll_interval
        self.parser = ScriptParser()
        self.audio_processor = AudioProcessor(sample_rate=client.SAMPLE_RATE)

    async def poll_for_job(self) -> Optional[TTSJob]:
        """
        Poll for pending Chatterbox jobs.

        Uses FOR UPDATE SKIP LOCKED for safe concurrent access.

        Returns:
            TTSJob if found, None otherwise
        """
        query = """
            SELECT
                job_id, segment_id, script_text, voice_files,
                num_speakers, language_code, retry_count, max_retries
            FROM tts_jobs
            WHERE status = 'pending'
              AND tts_provider = $1
            ORDER BY submitted_at ASC
            LIMIT 1
            FOR UPDATE SKIP LOCKED
        """

        async with self.db.transaction():
            row = await self.db.fetchrow(query, self.PROVIDER_NAME)

            if row:
                # Mark as processing
                await self.db.execute(
                    """
                    UPDATE tts_jobs
                    SET status = 'processing', started_at = $2
                    WHERE job_id = $1
                    """,
                    row['job_id'],
                    datetime.now(timezone.utc),
                )

                return TTSJob(
                    job_id=row['job_id'],
                    segment_id=row['segment_id'],
                    script_text=row['script_text'],
                    voice_files=row['voice_files'],
                    num_speakers=row['num_speakers'],
                    language_code=row['language_code'],
                    retry_count=row['retry_count'],
                    max_retries=row['max_retries'],
                )

        return None

    async def process_job(self, job: TTSJob) -> None:
        """
        Process a single TTS job.

        Args:
            job: Job to process
        """
        logger.info(f"Processing job {job.job_id} for segment {job.segment_id}")
        start_time = datetime.now(timezone.utc)

        try:
            # 1. Parse script into segments
            segments = self.parser.parse(job.script_text, job.voice_files)
            logger.info(f"Parsed {len(segments)} segments from script")

            # 2. Generate audio for each segment
            audio_segments = []
            for seg in segments:
                voice_id = Path(seg.voice_file).stem
                result = await self.client.generate(
                    text=seg.text,
                    voice_id=voice_id,
                    language_code=job.language_code,
                )
                audio_segments.append(result.audio)
                logger.debug(
                    f"Generated segment {seg.order}: {result.duration_seconds:.2f}s "
                    f"in {result.generation_time_seconds:.2f}s"
                )

            # 3. Process audio (concatenate, normalize, convert)
            output_path = self.output_dir / f"job_{job.job_id}"
            final_path, metadata = await self.audio_processor.process(
                audio_segments=audio_segments,
                output_path=output_path,
                normalize=True,
                convert_to_mp3=True,
            )

            # 4. Mark job completed
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            await self._mark_completed(
                job_id=job.job_id,
                audio_file_path=str(final_path),
                audio_duration_seconds=metadata['duration_seconds'],
                audio_file_size_bytes=metadata['file_size_bytes'],
                processing_time_seconds=processing_time,
            )

            logger.info(
                f"Completed job {job.job_id}: {metadata['duration_seconds']:.2f}s audio "
                f"in {processing_time:.2f}s"
            )

        except (ScriptParserError, AudioProcessorError) as e:
            # Known errors - likely permanent failure
            await self._mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details={"type": type(e).__name__},
                retry=False,
            )

        except Exception as e:
            # Unknown errors - may be transient, allow retry
            logger.exception(f"Error processing job {job.job_id}")
            should_retry = job.retry_count < job.max_retries
            await self._mark_failed(
                job_id=job.job_id,
                error_message=str(e),
                error_details={"traceback": traceback.format_exc()},
                retry=should_retry,
            )

    async def _mark_completed(
        self,
        job_id: int,
        audio_file_path: str,
        audio_duration_seconds: float,
        audio_file_size_bytes: int,
        processing_time_seconds: float,
    ) -> None:
        """Mark job as completed."""
        await self.db.execute(
            """
            UPDATE tts_jobs SET
                status = 'completed',
                completed_at = $2,
                audio_file_path = $3,
                audio_duration_seconds = $4,
                audio_file_size_bytes = $5,
                processing_time_seconds = $6
            WHERE job_id = $1
            """,
            job_id,
            datetime.now(timezone.utc),
            audio_file_path,
            audio_duration_seconds,
            audio_file_size_bytes,
            processing_time_seconds,
        )

    async def _mark_failed(
        self,
        job_id: int,
        error_message: str,
        error_details: dict,
        retry: bool,
    ) -> None:
        """Mark job as failed, optionally scheduling retry."""
        import json

        if retry:
            # Reset to pending with incremented retry count
            await self.db.execute(
                """
                UPDATE tts_jobs SET
                    status = 'pending',
                    retry_count = retry_count + 1,
                    error_message = $2,
                    error_details = $3
                WHERE job_id = $1
                """,
                job_id,
                error_message,
                json.dumps(error_details),
            )
            logger.warning(f"Job {job_id} failed, will retry")
        else:
            # Terminal failure
            await self.db.execute(
                """
                UPDATE tts_jobs SET
                    status = 'failed',
                    completed_at = $2,
                    error_message = $3,
                    error_details = $4
                WHERE job_id = $1
                """,
                job_id,
                datetime.now(timezone.utc),
                error_message,
                json.dumps(error_details),
            )
            logger.error(f"Job {job_id} permanently failed: {error_message}")
```

### 4.5 JobWorker (`worker/job_worker.py`)

**Purpose**: Main worker entry point with heartbeat and graceful shutdown.

```python
import asyncio
import logging
import signal
import socket
import uuid
from datetime import datetime, timezone
from pathlib import Path

from chatterbox_service.config.settings import get_settings
from chatterbox_service.core.chatterbox_client import ChatterboxClient
from chatterbox_service.db.database import Database
from chatterbox_service.worker.job_processor import JobProcessor

logger = logging.getLogger(__name__)

class JobWorker:
    """
    Chatterbox TTS Job Worker.

    Lifecycle:
    1. Initialize (load model, preload voices)
    2. Register in tts_workers table
    3. Start heartbeat loop
    4. Start job processing loop
    5. Handle graceful shutdown
    """

    def __init__(self):
        """Initialize worker."""
        self.settings = get_settings()
        self.worker_id = f"chatterbox-{socket.gethostname()}-{uuid.uuid4().hex[:8]}"
        self.shutdown_event = asyncio.Event()

        self.db: Database = None
        self.client: ChatterboxClient = None
        self.processor: JobProcessor = None

    async def initialize(self) -> None:
        """Initialize database, model, and processor."""
        logger.info(f"Initializing worker {self.worker_id}")

        # Database connection
        self.db = Database(self.settings.DATABASE_URL)
        await self.db.connect()

        # Initialize Chatterbox client with voice caching
        logger.info(f"Loading model on {self.settings.GPU_DEVICE}...")
        self.client = ChatterboxClient(
            voices_dir=self.settings.VOICES_DIR,
            device=self.settings.GPU_DEVICE,
        )
        preload_times = await self.client.initialize()
        logger.info(f"Preloaded {len(preload_times)} voices: {list(preload_times.keys())}")

        # Register worker
        await self._register_worker()

        # Initialize processor
        self.processor = JobProcessor(
            db=self.db,
            client=self.client,
            output_dir=self.settings.OUTPUT_DIR,
            poll_interval=self.settings.POLL_INTERVAL_SECONDS,
        )

        logger.info(f"Worker {self.worker_id} initialized")

    async def _register_worker(self) -> None:
        """Register worker in tts_workers table."""
        await self.db.execute(
            """
            INSERT INTO tts_workers (worker_id, status, last_heartbeat, tts_provider)
            VALUES ($1, 'idle', $2, 'chatterbox')
            ON CONFLICT (worker_id) DO UPDATE SET
                status = 'idle',
                last_heartbeat = $2,
                tts_provider = 'chatterbox'
            """,
            self.worker_id,
            datetime.now(timezone.utc),
        )

    async def _heartbeat_loop(self) -> None:
        """Send periodic heartbeats."""
        import torch

        while not self.shutdown_event.is_set():
            try:
                gpu_memory_mb = torch.cuda.memory_allocated() / 1024 / 1024 if torch.cuda.is_available() else 0

                await self.db.execute(
                    """
                    UPDATE tts_workers SET
                        last_heartbeat = $2,
                        gpu_memory_used_mb = $3
                    WHERE worker_id = $1
                    """,
                    self.worker_id,
                    datetime.now(timezone.utc),
                    gpu_memory_mb,
                )
            except Exception as e:
                logger.warning(f"Heartbeat failed: {e}")

            await asyncio.sleep(30)  # 30-second heartbeat interval

    async def _processing_loop(self) -> None:
        """Main job processing loop."""
        while not self.shutdown_event.is_set():
            try:
                # Poll for job
                job = await self.processor.poll_for_job()

                if job:
                    # Update worker status
                    await self.db.execute(
                        """
                        UPDATE tts_workers SET
                            status = 'processing',
                            current_job_id = $2
                        WHERE worker_id = $1
                        """,
                        self.worker_id,
                        job.job_id,
                    )

                    # Process job
                    await self.processor.process_job(job)

                    # Clear current job
                    await self.db.execute(
                        """
                        UPDATE tts_workers SET
                            status = 'idle',
                            current_job_id = NULL,
                            jobs_completed = jobs_completed + 1
                        WHERE worker_id = $1
                        """,
                        self.worker_id,
                    )
                else:
                    # No job found, wait before polling again
                    await asyncio.sleep(self.processor.poll_interval)

            except Exception as e:
                logger.exception("Error in processing loop")
                await asyncio.sleep(5)  # Brief pause on error

    async def start(self) -> None:
        """Start worker loops."""
        # Setup signal handlers
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, self._handle_shutdown)

        logger.info(f"Worker {self.worker_id} starting...")

        # Run heartbeat and processing concurrently
        await asyncio.gather(
            self._heartbeat_loop(),
            self._processing_loop(),
        )

    def _handle_shutdown(self) -> None:
        """Handle shutdown signal."""
        logger.info("Shutdown signal received")
        self.shutdown_event.set()

    async def shutdown(self) -> None:
        """Graceful shutdown."""
        logger.info(f"Shutting down worker {self.worker_id}")

        # Update worker status
        await self.db.execute(
            """
            UPDATE tts_workers SET
                status = 'shutdown',
                current_job_id = NULL
            WHERE worker_id = $1
            """,
            self.worker_id,
        )

        # Close database
        await self.db.close()

        logger.info("Worker shutdown complete")


async def main():
    """Main entry point."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    worker = JobWorker()

    try:
        await worker.initialize()
        await worker.start()
    finally:
        await worker.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
```

### 4.6 Settings (`config/settings.py`)

**Purpose**: Pydantic configuration from environment variables.

```python
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings from environment variables."""

    # Database
    DATABASE_URL: str

    # Directories
    VOICES_DIR: Path = Path("/voices")
    OUTPUT_DIR: Path = Path("/output")

    # GPU
    GPU_DEVICE: str = "cuda"

    # Worker
    POLL_INTERVAL_SECONDS: float = 5.0
    HEARTBEAT_INTERVAL_SECONDS: float = 30.0

    # Audio
    TARGET_LOUDNESS_LUFS: float = -16.0
    MP3_BITRATE: str = "192k"

    # API
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
```

### 4.7 Health Endpoints (`api/health.py`)

**Purpose**: Health and readiness checks for container orchestration.

```python
from fastapi import APIRouter, HTTPException
import torch

router = APIRouter(prefix="/api", tags=["health"])

# Global references (set by main.py)
_client = None
_worker = None

def set_client(client):
    global _client
    _client = client

def set_worker(worker):
    global _worker
    _worker = worker

@router.get("/health")
async def health_check() -> dict:
    """
    Health check endpoint.

    Returns:
        Health status with model and GPU info
    """
    gpu_memory_mb = 0
    gpu_available = torch.cuda.is_available()
    if gpu_available:
        gpu_memory_mb = torch.cuda.memory_allocated() / 1024 / 1024

    return {
        "status": "healthy",
        "model_loaded": _client is not None and _client.model is not None,
        "voices_cached": len(_client.voice_cache) if _client else 0,
        "gpu_available": gpu_available,
        "gpu_memory_used_mb": round(gpu_memory_mb, 2),
        "worker_id": _worker.worker_id if _worker else None,
    }

@router.get("/ready")
async def readiness_check() -> dict:
    """
    Readiness check endpoint.

    Returns 503 if not ready to process jobs.
    """
    if not _client or not _client.model:
        raise HTTPException(503, "Model not loaded")
    if not _client.voice_cache:
        raise HTTPException(503, "Voices not cached")
    if not _worker:
        raise HTTPException(503, "Worker not initialized")

    return {"ready": True}

@router.get("/voices")
async def list_voices() -> dict:
    """List cached voices."""
    if not _client:
        raise HTTPException(503, "Client not initialized")

    return {
        "voices": _client.cached_voices,
        "count": len(_client.cached_voices),
    }
```

---

## 5. Docker Configuration

### 5.1 Dockerfile

**Adapt from POC with minimal changes** (`chatterbox-poc/Dockerfile`).

```dockerfile
# Base: CUDA 12.8 with Ubuntu 22.04
FROM nvidia/cuda:12.8.0-devel-ubuntu22.04

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3.10 \
    python3.10-venv \
    python3-pip \
    git \
    wget \
    curl \
    xz-utils \
    && rm -rf /var/lib/apt/lists/*

# Install FFmpeg 7.x (static build for loudnorm filter)
RUN wget -q https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz \
    && tar xf ffmpeg-release-amd64-static.tar.xz \
    && mv ffmpeg-*-amd64-static/ffmpeg /usr/local/bin/ \
    && mv ffmpeg-*-amd64-static/ffprobe /usr/local/bin/ \
    && rm -rf ffmpeg-*

# Set working directory
WORKDIR /app

# Create directories
RUN mkdir -p /voices /output

# Install Python dependencies
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

# Install PyTorch with CUDA 12.8
RUN pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128

# Install Chatterbox TTS
RUN pip3 install chatterbox-tts

# Copy application code
COPY src/ /app/src/
COPY pyproject.toml /app/

# Environment variables
ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1
ENV DEVICE=cuda
ENV VOICES_DIR=/voices
ENV OUTPUT_DIR=/output
ENV HOST=0.0.0.0
ENV PORT=8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Entry point
CMD ["python3", "-m", "chatterbox_service.worker.job_worker"]
```

### 5.2 docker-compose.yml

```yaml
version: "3.8"

services:
  tts_chatterbox:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: tts_chatterbox
    runtime: nvidia

    environment:
      - DATABASE_URL=postgresql://tts_user:${TTS_DB_PASSWORD}@${DB_HOST}:5432/podforger
      - VOICES_DIR=/voices
      - OUTPUT_DIR=/output
      - GPU_DEVICE=cuda
      - POLL_INTERVAL_SECONDS=5
      - TARGET_LOUDNESS_LUFS=-16.0
      - NVIDIA_VISIBLE_DEVICES=0

    volumes:
      - ${VOICES_PATH}:/voices:ro
      - ${OUTPUT_PATH}:/output
      - hf_cache:/root/.cache/huggingface

    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/health"]
      interval: 30s
      timeout: 10s
      start_period: 120s
      retries: 3

    restart: unless-stopped

    logging:
      driver: json-file
      options:
        max-size: "10m"
        max-file: "3"

volumes:
  hf_cache:
    name: chatterbox_hf_cache
```

### 5.3 .env.example

```bash
# Database
DATABASE_URL=postgresql://tts_user:password@localhost:5432/podforger
TTS_DB_PASSWORD=your_tts_user_password
DB_HOST=localhost

# Volumes
VOICES_PATH=/path/to/voices
OUTPUT_PATH=/path/to/output

# GPU
NVIDIA_VISIBLE_DEVICES=0
GPU_DEVICE=cuda

# Audio
TARGET_LOUDNESS_LUFS=-16.0
MP3_BITRATE=192k

# Worker
POLL_INTERVAL_SECONDS=5
HEARTBEAT_INTERVAL_SECONDS=30
```

---

## 6. Backend Integration

### 6.1 ChatterboxProvider (`backend/app/services/tts_providers/chatterbox_provider.py`)

**Purpose**: Stub provider for TTSProviderFactory registration.

```python
"""
Chatterbox TTS Provider stub.

This provider is primarily for factory registration and health checks.
Actual audio generation happens in the standalone Chatterbox worker service.
"""

from typing import Any, Dict, List, Optional

from app.services.tts_providers.base import TTSProvider, TTSJobResult, TTSProviderError


class ChatterboxProvider(TTSProvider):
    """
    Chatterbox TTS provider.

    Note: This is a stub provider. Actual audio generation is handled
    by the standalone tts_chatterbox Docker service which polls the
    tts_jobs table for jobs with tts_provider='chatterbox'.

    This provider is used for:
    - Factory registration
    - Capability reporting
    - Health checks (when service URL is configured)
    """

    # Supported languages (Chatterbox Multilingual)
    SUPPORTED_LANGUAGES = [
        "en", "es", "fr", "de", "it", "pt", "pl", "tr", "ru", "nl",
        "cs", "ar", "zh", "ja", "hu", "ko", "hi", "vi", "sv", "uk",
        "el", "ro", "da",
    ]

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize provider.

        Args:
            config: Optional configuration dict with:
                - service_url: URL for health checks (optional)
        """
        super().__init__(config or {})
        self.service_url = self.config.get("service_url")

    @property
    def provider_name(self) -> str:
        """Return provider identifier."""
        return "chatterbox"

    async def generate_audio(
        self,
        text: str,
        voice_files: List[str],
        language: str = "en",
        num_speakers: int = 1,
        progress_callback: Optional[callable] = None,
    ) -> TTSJobResult:
        """
        Generate audio - NOT IMPLEMENTED.

        Audio generation is handled by the standalone worker service.
        Jobs are submitted to tts_jobs table and processed asynchronously.

        Raises:
            TTSProviderError: Always, as this provider is a stub
        """
        raise TTSProviderError(
            "ChatterboxProvider does not support direct generation. "
            "Use tts_jobs table with tts_provider='chatterbox' instead."
        )

    async def validate_audio(
        self,
        audio_data: bytes,
        expected_duration_seconds: Optional[float] = None,
    ) -> bool:
        """
        Validate audio data.

        Args:
            audio_data: Raw audio bytes
            expected_duration_seconds: Expected duration (optional)

        Returns:
            True if audio appears valid
        """
        # Basic validation: check for WAV header
        if len(audio_data) < 44:
            return False

        # Check RIFF header
        if audio_data[:4] != b'RIFF':
            return False

        return True

    async def get_provider_info(self) -> Dict[str, Any]:
        """
        Get provider capabilities.

        Returns:
            Dict with provider information
        """
        return {
            "name": "chatterbox",
            "display_name": "Chatterbox Multilingual TTS",
            "version": "multilingual",
            "max_speakers": 4,
            "supported_languages": self.SUPPORTED_LANGUAGES,
            "features": [
                "multi_speaker",
                "voice_cloning",
                "multilingual",
                "emotion_control",
            ],
            "sample_rate": 24000,
            "generation_mode": "async_job_queue",
            "service_url": self.service_url,
        }

    async def health_check(self) -> Dict[str, Any]:
        """
        Check service health.

        Returns:
            Health status dict
        """
        if not self.service_url:
            return {
                "healthy": None,
                "message": "No service URL configured",
            }

        try:
            import httpx
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(f"{self.service_url}/api/health")
                if response.status_code == 200:
                    return {
                        "healthy": True,
                        "details": response.json(),
                    }
                else:
                    return {
                        "healthy": False,
                        "message": f"Service returned {response.status_code}",
                    }
        except Exception as e:
            return {
                "healthy": False,
                "message": str(e),
            }
```

### 6.2 Factory Registration

**Modify**: `backend/app/services/tts_providers/factory.py`

```python
# Add import at top:
from app.services.tts_providers.chatterbox_provider import ChatterboxProvider

# Add to _PROVIDERS dict:
_PROVIDERS = {
    "vibevoice": VibeVoiceProvider,
    "chatterbox": ChatterboxProvider,  # ADD THIS
    # ... other providers
}
```

### 6.3 Export in `__init__.py`

**Modify**: `backend/app/services/tts_providers/__init__.py`

```python
from app.services.tts_providers.base import TTSProvider, TTSJobResult, TTSProviderError
from app.services.tts_providers.factory import TTSProviderFactory
from app.services.tts_providers.vibevoice_provider import VibeVoiceProvider
from app.services.tts_providers.chatterbox_provider import ChatterboxProvider  # ADD

__all__ = [
    "TTSProvider",
    "TTSJobResult",
    "TTSProviderError",
    "TTSProviderFactory",
    "VibeVoiceProvider",
    "ChatterboxProvider",  # ADD
]
```

---

## 7. Testing Strategy

### 7.1 Unit Tests

| Test File | Coverage Target |
|-----------|-----------------|
| `test_chatterbox_client.py` | Model loading, voice caching, generation |
| `test_script_parser.py` | Parse multi-speaker scripts, edge cases |
| `test_audio_processor.py` | Concatenation, normalization, MP3 |

### 7.2 Test Examples

**test_script_parser.py**:
```python
import pytest
from chatterbox_service.core.script_parser import ScriptParser, ScriptParserError

class TestScriptParser:
    def test_parse_two_speakers(self):
        script = """Speaker 0: Hello and welcome.
Speaker 1: Thanks for having me.
Speaker 0: Let's begin."""
        voice_files = ["voice0.wav", "voice1.wav"]

        parser = ScriptParser()
        segments = parser.parse(script, voice_files)

        assert len(segments) == 3
        assert segments[0].speaker_id == 0
        assert segments[0].text == "Hello and welcome."
        assert segments[1].speaker_id == 1
        assert segments[2].speaker_id == 0

    def test_parse_missing_speaker_raises(self):
        script = "Speaker 2: Hello"
        voice_files = ["voice0.wav", "voice1.wav"]

        parser = ScriptParser()
        with pytest.raises(ScriptParserError, match="Speaker 2 has no voice file"):
            parser.parse(script, voice_files)

    def test_parse_empty_script_raises(self):
        parser = ScriptParser()
        with pytest.raises(ScriptParserError, match="Empty script"):
            parser.parse("", ["voice0.wav"])
```

### 7.3 Integration Tests

```python
import pytest
from unittest.mock import AsyncMock, MagicMock
import numpy as np

@pytest.fixture
def mock_chatterbox_client():
    """Mock client that returns sine wave audio."""
    client = MagicMock()
    client.SAMPLE_RATE = 24000
    client.voice_cache = {"voice0": object(), "voice1": object()}

    async def mock_generate(text, voice_id, language_code):
        # Return 1 second of audio
        from chatterbox_service.core.chatterbox_client import GenerationResult
        return GenerationResult(
            audio=np.sin(np.linspace(0, 100, 24000)).astype(np.float32),
            sample_rate=24000,
            duration_seconds=1.0,
            generation_time_seconds=0.5,
            voice_id=voice_id,
        )

    client.generate = mock_generate
    return client
```

---

## 8. Deployment

### 8.1 Prerequisites

1. RTX 5090 GPU server with NVIDIA drivers
2. Docker with nvidia-container-toolkit
3. PostgreSQL access (tts_user with read/write to tts_jobs, tts_workers)
4. Voice WAV files in shared directory
5. Output directory with write permissions

### 8.2 Deployment Steps

```bash
# 1. Clone and navigate to service directory
cd /path/to/podforger/tts_chatterbox

# 2. Create .env from template
cp .env.example .env
# Edit .env with production values

# 3. Build container
docker compose build

# 4. Start service
docker compose up -d

# 5. Verify health
curl http://localhost:8000/api/health

# 6. Check logs
docker compose logs -f
```

### 8.3 Monitoring

- **Health endpoint**: `GET /api/health`
- **Readiness endpoint**: `GET /api/ready`
- **Worker heartbeat**: Check `tts_workers` table for `last_heartbeat`
- **Job queue**: Monitor `tts_jobs WHERE tts_provider='chatterbox'`

---

## 9. Rollback Plan

### 9.1 Rollback Steps

1. Stop Chatterbox container: `docker compose down`
2. No database changes to rollback (F085 already added 'chatterbox')
3. Jobs will queue indefinitely until container restarted
4. Or reassign jobs to vibevoice: `UPDATE tts_jobs SET tts_provider='vibevoice' WHERE tts_provider='chatterbox' AND status='pending'`

### 9.2 Risk Mitigation

- Chatterbox failure does not affect VibeVoice
- Jobs queue safely in database
- No shared state between providers
- Can switch podcasts between providers via `podcasts.tts_provider`

---

## 10. Success Criteria

### 10.1 Functional Requirements

- [ ] Chatterbox container starts and loads model
- [ ] Voice files preloaded at startup
- [ ] Jobs with `tts_provider='chatterbox'` processed correctly
- [ ] Audio normalized to -16 LUFS
- [ ] MP3 files generated at 192kbps
- [ ] Health endpoints return correct status

### 10.2 Performance Requirements

- [ ] Voice preloading < 1s per voice
- [ ] Generation RTF < 1.0 (faster than realtime)
- [ ] Job processing completes without timeout
- [ ] Combined VRAM usage < 14GB

### 10.3 Quality Requirements

- [ ] Unit test coverage > 80%
- [ ] No CRITICAL or HIGH code review issues
- [ ] All linting passes (ruff, mypy)
- [ ] Documentation complete

---

## 11. References

### 11.1 Related Documents

- **F085 Design**: `docs/design/DD-F085-Multiple-TTS-Support.md`
- **TTS Architecture (DD-16)**: Database job queue pattern
- **Chatterbox POC**: `chatterbox-poc/` directory

### 11.2 External References

- [Chatterbox TTS GitHub](https://github.com/resemble-ai/chatterbox)
- [FFmpeg loudnorm filter](https://ffmpeg.org/ffmpeg-filters.html#loudnorm)
- [EBU R 128 Loudness Standard](https://tech.ebu.ch/docs/r/r128.pdf)

---

**Document End**
