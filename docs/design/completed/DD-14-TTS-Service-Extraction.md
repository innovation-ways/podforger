# DD-14: TTS Service Extraction and Standalone Deployment

**Document Type**: Design Document
**Status**: Draft
**Created**: 2025-10-28
**Last Updated**: 2025-10-28
**Author**: AI Development Team
**Related Documents**:
- DD-08: Audio Generation & Processing (completed)
- docs/db_datamodel.md (database schema)
- docs/architecture.md (system architecture)

---

## Executive Summary

### Objective

Extract the TTS (Text-to-Speech) service from the PodForger backend monolith into a standalone Docker-containerized service that can run on a separate GPU-equipped machine. The service will handle all audio generation and processing tasks, communicating with the main backend via shared PostgreSQL database.

### Current State

- TTS functionality implemented as part of backend monolith (DD-08)
- ~1,867 lines of TTS-related code in `backend/app/services/`
- VibeVoice TTS engine requires GPU (RTX 5090)
- Backend and TTS tightly coupled via direct function calls

### Target State

- Standalone `tts_service/` Docker container
- Database-driven task queue pattern
- Deployable on separate GPU server
- Communication via PostgreSQL database (VPN-secured in production)
- Zero backend code changes required for TTS operations

### Business Value

1. **Cost Optimization**: Run TTS on home GPU server until client base justifies cloud GPU costs
2. **Resource Isolation**: GPU-intensive operations don't affect backend performance
3. **Scalability**: Easy horizontal scaling (add more TTS service instances)
4. **Flexibility**: Can migrate to cloud GPU (AWS g5) without architecture changes
5. **Development Efficiency**: Independent deployment and testing of TTS service

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Functional Specifications](#functional-specifications)
3. [Database Schema Changes](#database-schema-changes)
4. [Code Structure](#code-structure)
5. [Service Implementation](#service-implementation)
6. [VibeVoice Integration](#vibevoice-integration)
7. [Audio Processing](#audio-processing)
8. [Episode Concatenation](#episode-concatenation)
9. [Error Handling and Retry Logic](#error-handling-and-retry-logic)
10. [Progress Tracking](#progress-tracking)
11. [File Storage](#file-storage)
12. [Docker Configuration](#docker-configuration)
13. [Security Configuration](#security-configuration)
14. [Testing Strategy](#testing-strategy)
15. [Deployment Guide](#deployment-guide)
16. [Migration from Backend](#migration-from-backend)
17. [Monitoring and Observability](#monitoring-and-observability)
18. [Performance Considerations](#performance-considerations)
19. [Troubleshooting](#troubleshooting)

---

## Architecture Overview

### High-Level Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│ Cloud VPS (DigitalOcean/Hetzner)                                    │
│                                                                       │
│  ┌────────────────┐      ┌─────────────────┐                        │
│  │  Backend API   │─────▶│  PostgreSQL     │                        │
│  │  (FastAPI)     │      │  - episodes     │                        │
│  │                │      │  - segments     │                        │
│  │  Writes:       │      │  - casters      │                        │
│  │  - status      │      │                 │                        │
│  │    pending     │      │  Port 5432      │                        │
│  └────────────────┘      └─────────────────┘                        │
│                                 ▲                                     │
│                                 │                                     │
│                          Tailscale VPN                               │
│                          (100.x.x.x)                                 │
│                          [PRODUCTION ONLY]                           │
│                                 │                                     │
└─────────────────────────────────┼─────────────────────────────────────┘
                                  │
                                  │
┌─────────────────────────────────┼─────────────────────────────────────┐
│ GPU Home Server (Local Dev: same network)                           │
│                                 │                                     │
│  ┌──────────────────────────────┼─────────────────────────────────┐  │
│  │  podforger-tts (Docker)      │                                 │  │
│  │                              ▼                                 │  │
│  │  ┌─────────────────────────────────────────────────────────┐  │  │
│  │  │  TTS Worker Process                                     │  │  │
│  │  │                                                          │  │  │
│  │  │  Loop:                                                   │  │  │
│  │  │    1. Poll DB: SELECT * FROM episode_segments           │  │  │
│  │  │               WHERE status='pending' LIMIT 1            │  │  │
│  │  │               FOR UPDATE SKIP LOCKED                    │  │  │
│  │  │                                                          │  │  │
│  │  │    2. Update: SET status='generating'                   │  │  │
│  │  │       COMMIT; -- Release lock before long operation     │  │  │
│  │  │                                                          │  │  │
│  │  │    3. Generate audio (VibeVoice GPU)                    │  │  │
│  │  │       - Multi-speaker script processing                 │  │  │
│  │  │       - Voice cloning with samples                      │  │  │
│  │  │                                                          │  │  │
│  │  │    4. Process audio (FFmpeg)                            │  │  │
│  │  │       - Normalize loudness (-16 LUFS)                   │  │  │
│  │  │       - Compress to MP3                                 │  │  │
│  │  │                                                          │  │  │
│  │  │    5. Save to storage                                   │  │  │
│  │  │       /output/podcast_X/episode_Y/segment_Z.mp3         │  │  │
│  │  │                                                          │  │  │
│  │  │    6. Update DB: SET status='completed',                │  │  │
│  │  │                 audio_file_path='...',                  │  │  │
│  │  │                 audio_duration_seconds=45.2             │  │  │
│  │  │                                                          │  │  │
│  │  │    7. Check if all segments done → Concatenate episode  │  │  │
│  │  │                                                          │  │  │
│  │  │    8. Sleep 5s if no work, repeat                       │  │  │
│  │  └─────────────────────────────────────────────────────────┘  │  │
│  │                                                                │  │
│  │  ┌─────────────────────────────────────────────────────────┐  │  │
│  │  │  Local Services                                          │  │  │
│  │  │  - VibeVoice TTS (GPU accelerated)                      │  │  │
│  │  │  - FFmpeg (audio processing)                            │  │  │
│  │  │  - Model files: /models/vibevoice-1.5b/                 │  │  │
│  │  │  - Voice files: /voices/*.wav                           │  │  │
│  │  └─────────────────────────────────────────────────────────┘  │  │
│  └────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

#### Backend (FastAPI)
- **Creates episodes and segments**: Generates scripts, assigns casters
- **Writes to DB**: Sets segment status to `pending`
- **Monitors progress**: Queries segment status for user-facing updates
- **Serves final audio**: Provides MP3 files to frontend
- **NO LONGER**: Direct TTS operations, FFmpeg processing, audio generation

#### TTS Service (Docker Container)
- **Polls for work**: Queries `episode_segments` WHERE status='pending'
- **Generates audio**: Calls VibeVoice with scripts and voice samples
- **Processes audio**: FFmpeg normalization, compression, format conversion
- **Manages files**: Saves audio to local filesystem (local dev) or S3 (production)
- **Updates database**: Status, file paths, durations, error messages
- **Concatenates episodes**: Combines segments into final episode MP3
- **Handles errors**: Retry logic, failure tracking, error reporting

#### PostgreSQL Database
- **Task queue**: `episode_segments` table with status-based workflow
- **Configuration**: Caster voice file mappings, crossfade durations
- **Progress tracking**: Processing stages, retry counts, error messages
- **Results**: Audio file paths, durations, metadata

---

## Functional Specifications

### Segment Processing Workflow

#### State Machine

```
                    ┌─────────────┐
                    │   pending   │  Initial state (backend writes)
                    └──────┬──────┘
                           │
                           │ TTS service picks up work
                           ▼
                    ┌─────────────┐
                    │ generating  │  VibeVoice TTS generation
                    └──────┬──────┘
                           │
                     ┌─────┴─────┐
                     │           │
                 Success     Failure
                     │           │
                     ▼           ▼
              ┌─────────────┐ ┌─────────────┐
              │ processing  │ │   failed    │ (retry_count < 3)
              └──────┬──────┘ └──────┬──────┘
                     │               │
                     │               └──> Retry (back to generating)
                     │
                     ▼
              ┌─────────────┐
              │  uploading  │  Save to storage
              └──────┬──────┘
                     │
                     ▼
              ┌─────────────┐
              │  completed  │  Final state (success)
              └─────────────┘
                     │
                     │ All segments done?
                     ▼
              ┌─────────────┐
              │ Concatenate │  Combine into final episode
              │   Episode   │
              └─────────────┘
```

#### Processing Stages (Detailed)

**Stage 1: Poll for Work**
```sql
BEGIN;
SELECT * FROM episode_segments
WHERE status = 'pending'
ORDER BY episode_id, sequence_number
LIMIT 1
FOR UPDATE SKIP LOCKED;

-- If found:
UPDATE episode_segments
SET status = 'generating',
    processing_stage = 'vibevoice_generation',
    progress_percent = 0,
    retry_count = retry_count + 1,
    last_updated = NOW()
WHERE id = ?;

COMMIT;  -- IMPORTANT: Commit before long-running VibeVoice operation
```

**Stage 2: Load Caster Voice Files**
```python
# Query database for caster information
casters_data = db.query("""
    SELECT c.id, c.voice_file, c.language_code
    FROM casters c
    WHERE c.id = ANY(%s)
""", segment.participating_casters.values())

# Map to voice files
voice_files = []
for caster_marker, caster_id in segment.participating_casters.items():
    caster = next(c for c in casters_data if c.id == caster_id)
    voice_files.append(caster.voice_file)  # e.g., "alex_professional"

# Voice files are in /voices/ directory
# VibeVoice will load: /voices/alex_professional.wav
```

**Stage 3: Generate Audio with VibeVoice**
```python
# Update progress
db.execute("""
    UPDATE episode_segments
    SET processing_stage = 'vibevoice_generation',
        progress_percent = 10
    WHERE id = ?
""", segment.id)

# Call VibeVoice (multi-speaker script)
# Script format already contains "Speaker 0:", "Speaker 1:" markers
audio_wav_path, metadata = await vibevoice_client.generate(
    script=segment.script_content,  # No parsing needed!
    voice_files=voice_files,  # ["alex_professional", "sarah_friendly"]
    num_speakers=len(voice_files),
    cfg_scale=1.3,
    disable_voice_cloning=False
)

# Update progress
db.execute("""
    UPDATE episode_segments
    SET progress_percent = 60
    WHERE id = ?
""", segment.id)
```

**Stage 4: Process Audio with FFmpeg**
```python
# Update stage
db.execute("""
    UPDATE episode_segments
    SET processing_stage = 'ffmpeg_processing',
        progress_percent = 70
    WHERE id = ?
""", segment.id)

# Normalize and compress
processed_mp3_path = audio_processor.process(
    input_file=audio_wav_path,
    normalize=True,
    target_loudness=-16.0,  # LUFS
    bitrate='192k',
    format='mp3'
)

# Update progress
db.execute("""
    UPDATE episode_segments
    SET progress_percent = 85
    WHERE id = ?
""", segment.id)
```

**Stage 5: Save to Storage**
```python
# Update stage
db.execute("""
    UPDATE episode_segments
    SET processing_stage = 'storage_upload',
        progress_percent = 90
    WHERE id = ?
""", segment.id)

# Generate file path
file_path = generate_file_path(
    podcast_id=segment.podcast_id,
    episode_id=segment.episode_id,
    segment_type=segment.segment_type,
    segment_id=segment.id
)
# Example: /podcast_1/episode_123/segment_intro_456.mp3

# Save file (local or S3)
storage.save(processed_mp3_path, file_path)

# Get audio duration
duration = get_audio_duration(processed_mp3_path)
```

**Stage 6: Update Database (Completion)**
```python
db.execute("""
    UPDATE episode_segments
    SET status = 'completed',
        processing_stage = 'done',
        progress_percent = 100,
        audio_file_path = %s,
        audio_duration_seconds = %s,
        last_updated = NOW()
    WHERE id = %s
""", (file_path, duration, segment.id))
```

**Stage 7: Check Episode Completion**
```python
# Check if all segments for this episode are completed
all_completed = db.query_one("""
    SELECT COUNT(*) = 0 FROM episode_segments
    WHERE episode_id = %s
    AND status != 'completed'
""", segment.episode_id)

if all_completed:
    # Trigger episode concatenation
    await concatenate_full_episode(segment.episode_id)
```

---

## Database Schema Changes

### New Columns for `episode_segments` Table

```sql
-- Add progress tracking columns
ALTER TABLE episode_segments
ADD COLUMN processing_stage VARCHAR(50) DEFAULT 'queued',
ADD COLUMN progress_percent INTEGER DEFAULT 0 CHECK (progress_percent BETWEEN 0 AND 100),
ADD COLUMN retry_count INTEGER DEFAULT 0,
ADD COLUMN last_updated TIMESTAMP DEFAULT NOW();

-- Add index for worker polling
CREATE INDEX idx_episode_segments_pending
ON episode_segments(status, episode_id, sequence_number)
WHERE status = 'pending';

-- Add index for progress tracking
CREATE INDEX idx_episode_segments_episode_status
ON episode_segments(episode_id, status);
```

### `processing_stage` Enum Values

```sql
-- Valid values for processing_stage column:
-- 'queued'                 Initial state
-- 'vibevoice_generation'   VibeVoice TTS in progress
-- 'ffmpeg_processing'      FFmpeg normalization/compression
-- 'storage_upload'         Uploading to filesystem/S3
-- 'done'                   Completed successfully
-- 'error'                  Failed with error
```

### Updated `episode_segments` Schema

```sql
CREATE TABLE episode_segments (
    id SERIAL PRIMARY KEY,
    episode_id INTEGER NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    segment_type VARCHAR(50) NOT NULL CHECK (segment_type IN (
        'intro', 'news', 'main_transition', 'topic',
        'quick_transition', 'outro'
    )),
    script_content TEXT NOT NULL,
    sequence_number INTEGER NOT NULL,
    participating_casters JSONB NOT NULL,  -- {"CASTER_1": 5, "CASTER_2": 7}

    -- Status and Progress (UPDATED)
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending', 'generating', 'processing',
        'uploading', 'completed', 'failed'
    )),
    processing_stage VARCHAR(50) DEFAULT 'queued',  -- NEW
    progress_percent INTEGER DEFAULT 0,  -- NEW
    retry_count INTEGER DEFAULT 0,  -- NEW
    last_updated TIMESTAMP DEFAULT NOW(),  -- NEW

    -- Audio Metadata
    audio_file_path TEXT,
    audio_duration_seconds NUMERIC(10, 2),
    error_message TEXT,

    -- Crossfade Configuration
    crossfade_duration_ms INTEGER DEFAULT 500,  -- Configurable per segment

    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(episode_id, sequence_number)
);
```

### Backend Query for Progress Display

```sql
-- Backend can query segment progress for user-facing updates
SELECT
    id,
    segment_type,
    sequence_number,
    status,
    processing_stage,
    progress_percent,
    audio_duration_seconds,
    error_message
FROM episode_segments
WHERE episode_id = ?
ORDER BY sequence_number;

-- Example output:
-- id | segment_type | seq | status     | stage                 | progress | duration
-- ---+--------------+-----+------------+-----------------------+----------+---------
-- 1  | intro        | 1   | completed  | done                  | 100      | 15.3
-- 2  | news         | 2   | completed  | done                  | 100      | 45.7
-- 3  | topic        | 3   | generating | vibevoice_generation  | 60       | NULL
-- 4  | outro        | 4   | pending    | queued                | 0        | NULL
```

---

## Code Structure

### Directory Layout

```
tts_service/
├── core/
│   ├── __init__.py
│   ├── vibevoice_client.py      # VibeVoice TTS integration
│   ├── audio_processor.py       # FFmpeg processing
│   └── episode_concatenator.py  # Episode finalization
│
├── worker/
│   ├── __init__.py
│   ├── main.py                  # Main worker loop
│   ├── segment_processor.py     # Segment processing logic
│   └── retry_handler.py         # Retry and error handling
│
├── db/
│   ├── __init__.py
│   ├── database.py              # Database connection
│   ├── models.py                # SQLAlchemy models
│   └── queries.py               # Database queries
│
├── storage/
│   ├── __init__.py
│   ├── file_storage.py          # Local filesystem storage
│   └── s3_storage.py            # S3 storage (future)
│
├── config/
│   ├── __init__.py
│   └── settings.py              # Configuration management
│
├── utils/
│   ├── __init__.py
│   ├── logging.py               # Logging setup
│   └── health.py                # Health check endpoint
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── conftest.py
│
├── voices/                      # Voice sample files (volume mount)
│   ├── alex_professional.wav
│   ├── sarah_friendly.wav
│   └── ...
│
├── models/                      # TTS model files (volume mount)
│   └── vibevoice-1.5b/
│       ├── config.json
│       ├── model.safetensors
│       └── ...
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pyproject.toml
└── README.md
```

### File Responsibilities

#### `core/vibevoice_client.py`
```python
"""
VibeVoice TTS Client

Handles multi-speaker audio generation using VibeVoice engine.
"""

class VibeVoiceClient:
    def __init__(self, models_dir: Path, voices_dir: Path):
        """Initialize VibeVoice with model and voice directories"""

    async def initialize(self):
        """Load model and voice samples"""

    async def generate(
        self,
        script: str,
        voice_files: List[str],
        num_speakers: int
    ) -> Tuple[str, Dict]:
        """
        Generate audio from multi-speaker script.

        Args:
            script: Script with "Speaker 0:", "Speaker 1:" markers
            voice_files: List of voice file names (e.g., ["alex_professional"])
            num_speakers: Number of speakers in script

        Returns:
            Tuple of (wav_file_path, metadata)
        """
```

#### `core/audio_processor.py`
```python
"""
Audio Processing with FFmpeg

Handles normalization, compression, format conversion.
"""

class AudioProcessor:
    def process(
        self,
        input_file: str,
        normalize: bool = True,
        target_loudness: float = -16.0,
        bitrate: str = '192k',
        format: str = 'mp3'
    ) -> str:
        """
        Process audio file with FFmpeg.

        Returns: Path to processed file
        """
```

#### `core/episode_concatenator.py`
```python
"""
Episode Concatenation

Combines segments into final episode with crossfades.
"""

class EpisodeConcatenator:
    def concatenate(
        self,
        episode_id: int,
        segments: List[Dict],
        output_path: str
    ) -> Tuple[str, float]:
        """
        Concatenate all segments for an episode.

        Args:
            episode_id: Episode database ID
            segments: List of segment dicts with audio_file_path, crossfade_duration_ms
            output_path: Final episode output path

        Returns:
            Tuple of (final_file_path, total_duration_seconds)
        """
```

#### `worker/main.py`
```python
"""
Main TTS Worker Loop

Polls for pending segments and processes them.
"""

async def main():
    """Main worker loop"""
    vibevoice = VibeVoiceClient(models_dir, voices_dir)
    await vibevoice.initialize()

    processor = SegmentProcessor(
        vibevoice=vibevoice,
        audio_processor=AudioProcessor(),
        concatenator=EpisodeConcatenator(),
        storage=FileStorage(),
        db=Database()
    )

    while True:
        try:
            segment = await processor.poll_for_work()
            if segment:
                await processor.process_segment(segment)
            else:
                await asyncio.sleep(5)
        except Exception as e:
            logger.error(f"Worker error: {e}")
            await asyncio.sleep(10)
```

#### `worker/segment_processor.py`
```python
"""
Segment Processing Logic

Coordinates all steps of segment processing.
"""

class SegmentProcessor:
    async def poll_for_work(self) -> Optional[Dict]:
        """Poll database for pending segment"""

    async def process_segment(self, segment: Dict):
        """
        Process single segment through complete pipeline:
        1. Update status to 'generating'
        2. Load caster voice files
        3. Generate audio with VibeVoice
        4. Process with FFmpeg
        5. Save to storage
        6. Update database
        7. Check if episode complete
        """

    async def handle_error(self, segment: Dict, error: Exception):
        """Handle errors with retry logic"""
```

---

## Service Implementation

### Worker Loop Pattern

```python
# worker/main.py

import asyncio
import logging
from pathlib import Path
from core.vibevoice_client import VibeVoiceClient
from core.audio_processor import AudioProcessor
from core.episode_concatenator import EpisodeConcatenator
from worker.segment_processor import SegmentProcessor
from storage.file_storage import FileStorage
from db.database import Database
from config.settings import Settings

logger = logging.getLogger(__name__)

async def main():
    """Main TTS worker loop"""
    logger.info("🚀 Starting PodForger TTS Service")

    # Load configuration
    settings = Settings()

    # Initialize services
    logger.info("📦 Initializing VibeVoice...")
    vibevoice = VibeVoiceClient(
        models_dir=settings.MODELS_DIR,
        voices_dir=settings.VOICES_DIR,
        device=settings.GPU_DEVICE
    )
    await vibevoice.initialize()

    audio_processor = AudioProcessor()
    concatenator = EpisodeConcatenator()
    storage = FileStorage(output_dir=settings.OUTPUT_DIR)
    db = Database(database_url=settings.DATABASE_URL)

    processor = SegmentProcessor(
        vibevoice=vibevoice,
        audio_processor=audio_processor,
        concatenator=concatenator,
        storage=storage,
        db=db
    )

    logger.info("✅ TTS Service initialized successfully")
    logger.info("🔄 Starting worker loop...")

    # Main worker loop
    consecutive_errors = 0
    max_consecutive_errors = 10

    while True:
        try:
            # Poll for work
            segment = await processor.poll_for_work()

            if segment:
                consecutive_errors = 0  # Reset error counter on successful work
                logger.info(f"📝 Processing segment {segment['id']} (episode {segment['episode_id']})")

                try:
                    await processor.process_segment(segment)
                    logger.info(f"✅ Segment {segment['id']} completed successfully")
                except Exception as e:
                    logger.error(f"❌ Error processing segment {segment['id']}: {e}")
                    await processor.handle_error(segment, e)
            else:
                # No work available, sleep and retry
                await asyncio.sleep(5)

        except Exception as e:
            consecutive_errors += 1
            logger.error(f"❌ Worker loop error ({consecutive_errors}/{max_consecutive_errors}): {e}")

            if consecutive_errors >= max_consecutive_errors:
                logger.critical("💀 Too many consecutive errors, shutting down")
                raise

            # Exponential backoff
            await asyncio.sleep(min(60, 5 * (2 ** consecutive_errors)))

if __name__ == "__main__":
    asyncio.run(main())
```

### Segment Processor Implementation

```python
# worker/segment_processor.py

import asyncio
import logging
from typing import Optional, Dict, List
from pathlib import Path

logger = logging.getLogger(__name__)

class SegmentProcessor:
    def __init__(self, vibevoice, audio_processor, concatenator, storage, db):
        self.vibevoice = vibevoice
        self.audio_processor = audio_processor
        self.concatenator = concatenator
        self.storage = storage
        self.db = db

    async def poll_for_work(self) -> Optional[Dict]:
        """
        Poll database for pending segment.

        Uses FOR UPDATE SKIP LOCKED to prevent multiple workers
        from picking up the same segment.
        """
        async with self.db.transaction() as tx:
            segment = await tx.fetch_one("""
                SELECT
                    s.id, s.episode_id, s.segment_type, s.script_content,
                    s.sequence_number, s.participating_casters, s.retry_count,
                    s.crossfade_duration_ms,
                    e.podcast_id
                FROM episode_segments s
                JOIN episodes e ON e.id = s.episode_id
                WHERE s.status = 'pending'
                ORDER BY s.episode_id, s.sequence_number
                LIMIT 1
                FOR UPDATE SKIP LOCKED
            """)

            if not segment:
                return None

            # Update status to 'generating' and commit immediately
            # This releases the lock before long-running VibeVoice operation
            await tx.execute("""
                UPDATE episode_segments
                SET status = 'generating',
                    processing_stage = 'vibevoice_generation',
                    progress_percent = 0,
                    retry_count = retry_count + 1,
                    last_updated = NOW()
                WHERE id = %s
            """, segment['id'])

            # COMMIT before long operation
            await tx.commit()

        return segment

    async def process_segment(self, segment: Dict):
        """
        Process segment through complete pipeline.
        """
        segment_id = segment['id']

        try:
            # Stage 1: Load caster voice files
            voice_files = await self._load_voice_files(segment)

            # Stage 2: Generate audio with VibeVoice
            await self._update_progress(segment_id, 'vibevoice_generation', 10)

            audio_wav_path, gen_metadata = await self.vibevoice.generate(
                script=segment['script_content'],
                voice_files=voice_files,
                num_speakers=len(voice_files)
            )

            await self._update_progress(segment_id, 'vibevoice_generation', 60)

            # Stage 3: Process audio with FFmpeg
            await self._update_progress(segment_id, 'ffmpeg_processing', 70)

            processed_mp3_path = self.audio_processor.process(
                input_file=audio_wav_path,
                normalize=True,
                target_loudness=-16.0,
                bitrate='192k',
                format='mp3'
            )

            await self._update_progress(segment_id, 'ffmpeg_processing', 85)

            # Stage 4: Save to storage
            await self._update_progress(segment_id, 'storage_upload', 90)

            file_path = self._generate_file_path(
                podcast_id=segment['podcast_id'],
                episode_id=segment['episode_id'],
                segment_type=segment['segment_type'],
                segment_id=segment_id
            )

            self.storage.save(processed_mp3_path, file_path)

            # Get audio duration
            duration = self.audio_processor.get_duration(processed_mp3_path)

            # Stage 5: Update database (completed)
            await self._mark_completed(segment_id, file_path, duration)

            # Stage 6: Check if all segments done, trigger concatenation
            await self._check_episode_completion(segment['episode_id'])

        except Exception as e:
            logger.error(f"Error processing segment {segment_id}: {e}")
            raise

    async def _load_voice_files(self, segment: Dict) -> List[str]:
        """Load voice file names for casters"""
        caster_ids = list(segment['participating_casters'].values())

        casters = await self.db.fetch_all("""
            SELECT id, voice_file FROM casters WHERE id = ANY(%s)
        """, caster_ids)

        # Map caster IDs to voice files in order
        voice_map = {c['id']: c['voice_file'] for c in casters}
        voice_files = [voice_map[cid] for cid in caster_ids]

        return voice_files

    async def _update_progress(self, segment_id: int, stage: str, percent: int):
        """Update segment progress"""
        await self.db.execute("""
            UPDATE episode_segments
            SET processing_stage = %s,
                progress_percent = %s,
                last_updated = NOW()
            WHERE id = %s
        """, stage, percent, segment_id)

    async def _mark_completed(self, segment_id: int, file_path: str, duration: float):
        """Mark segment as completed"""
        await self.db.execute("""
            UPDATE episode_segments
            SET status = 'completed',
                processing_stage = 'done',
                progress_percent = 100,
                audio_file_path = %s,
                audio_duration_seconds = %s,
                last_updated = NOW()
            WHERE id = %s
        """, file_path, duration, segment_id)

    async def _check_episode_completion(self, episode_id: int):
        """Check if all segments done, trigger concatenation"""
        pending_count = await self.db.fetch_one("""
            SELECT COUNT(*) as count FROM episode_segments
            WHERE episode_id = %s AND status != 'completed'
        """, episode_id)

        if pending_count['count'] == 0:
            logger.info(f"🎉 All segments completed for episode {episode_id}, starting concatenation")
            await self._concatenate_episode(episode_id)

    async def _concatenate_episode(self, episode_id: int):
        """Concatenate all segments into final episode"""
        # Get all segments in order
        segments = await self.db.fetch_all("""
            SELECT id, audio_file_path, crossfade_duration_ms, sequence_number
            FROM episode_segments
            WHERE episode_id = %s AND status = 'completed'
            ORDER BY sequence_number
        """, episode_id)

        # Get episode info
        episode = await self.db.fetch_one("""
            SELECT podcast_id FROM episodes WHERE id = %s
        """, episode_id)

        # Generate output path for final episode
        output_path = self._generate_episode_path(
            podcast_id=episode['podcast_id'],
            episode_id=episode_id
        )

        # Concatenate with crossfades
        final_path, total_duration = self.concatenator.concatenate(
            episode_id=episode_id,
            segments=segments,
            output_path=output_path
        )

        # Update episode record
        await self.db.execute("""
            UPDATE episodes
            SET status = 'completed',
                audio_file_path = %s,
                total_duration_seconds = %s,
                final_audio_url = %s
            WHERE id = %s
        """, final_path, total_duration, self._generate_url(final_path), episode_id)

        logger.info(f"✅ Episode {episode_id} concatenation completed: {total_duration:.1f}s")

    def _generate_file_path(self, podcast_id: int, episode_id: int,
                           segment_type: str, segment_id: int) -> str:
        """Generate file path for segment"""
        return f"podcast_{podcast_id}/episode_{episode_id}/segment_{segment_type}_{segment_id}.mp3"

    def _generate_episode_path(self, podcast_id: int, episode_id: int) -> str:
        """Generate file path for final episode"""
        return f"podcast_{podcast_id}/episode_{episode_id}/final.mp3"

    def _generate_url(self, file_path: str) -> str:
        """Generate public URL for file"""
        # Local dev: file:// URL or http://localhost/audio/...
        # Production: S3 URL
        return f"http://localhost:8000/audio/{file_path}"

    async def handle_error(self, segment: Dict, error: Exception):
        """
        Handle segment processing error with retry logic.

        Retry up to 3 times, then mark as failed permanently.
        """
        segment_id = segment['id']
        retry_count = segment['retry_count']

        if retry_count < 3:
            # Retry: reset status to 'pending'
            logger.warning(f"⚠️ Segment {segment_id} failed (attempt {retry_count}/3), will retry")
            await self.db.execute("""
                UPDATE episode_segments
                SET status = 'pending',
                    processing_stage = 'error',
                    error_message = %s,
                    last_updated = NOW()
                WHERE id = %s
            """, str(error)[:500], segment_id)
        else:
            # Max retries reached, mark as failed permanently
            logger.error(f"❌ Segment {segment_id} failed permanently after 3 attempts")
            await self.db.execute("""
                UPDATE episode_segments
                SET status = 'failed',
                    processing_stage = 'error',
                    error_message = %s,
                    last_updated = NOW()
                WHERE id = %s
            """, f"Failed after 3 retries: {str(error)[:450]}", segment_id)

            # Mark episode as failed
            await self.db.execute("""
                UPDATE episodes
                SET status = 'failed',
                    error_message = 'One or more segments failed to generate'
                WHERE id = %s
            """, segment['episode_id'])
```

---

## VibeVoice Integration

### How VibeVoice Works

**Key Insight**: VibeVoice is a **multi-speaker TTS engine** that natively handles scripts with speaker markers. No parsing or turn-by-turn generation needed.

### Script Format

```python
# Backend generates scripts in this format:
script = """
Speaker 0: Welcome to Tech News Daily, I'm your host Alex.
Speaker 1: And I'm Sarah, thanks for joining us!
Speaker 0: Today we're diving into the latest AI developments.
Speaker 1: That's right. Let's start with OpenAI's recent announcement.
Speaker 0: They've released a new model with impressive capabilities...
"""

# TTS service passes this directly to VibeVoice
# VibeVoice returns ONE audio file with all speakers already mixed
```

### Voice Cloning

```python
# Voice samples are stored in /voices/ directory:
# /voices/alex_professional.wav
# /voices/sarah_friendly.wav
# /voices/mike_energetic.wav

# Database stores voice file name (without extension):
# casters.voice_file = "alex_professional"

# VibeVoice loads samples and clones voices:
vibevoice_client.generate(
    script=script,
    voice_files=["alex_professional", "sarah_friendly"],  # Maps to Speaker 0, Speaker 1
    num_speakers=2
)
```

### Generation Process

```python
# core/vibevoice_client.py (simplified from POC)

class VibeVoiceClient:
    def __init__(self, models_dir: Path, voices_dir: Path, device: str = "cuda"):
        self.models_dir = models_dir
        self.voices_dir = voices_dir
        self.device = device
        self.model = None
        self.processor = None
        self.available_voices = {}

    async def initialize(self):
        """Load VibeVoice model and scan voice samples"""
        # Load model
        model_path = self.models_dir / "vibevoice-1.5b"
        self.processor = VibeVoiceProcessor.from_pretrained(str(model_path))
        self.model = VibeVoiceForConditionalGenerationInference.from_pretrained(
            str(model_path),
            torch_dtype=torch.bfloat16,
            device_map="cuda",
            attn_implementation="flash_attention_2"
        )
        self.model.eval()

        # Scan voice samples
        for voice_file in self.voices_dir.glob("*.wav"):
            name = voice_file.stem
            self.available_voices[name] = str(voice_file)

    async def generate(
        self,
        script: str,
        voice_files: List[str],
        num_speakers: int,
        cfg_scale: float = 1.3
    ) -> Tuple[str, Dict]:
        """
        Generate multi-speaker audio from script.

        Args:
            script: Script with "Speaker 0:", "Speaker 1:" markers
            voice_files: Voice file names (e.g., ["alex_professional", "sarah_friendly"])
            num_speakers: Number of speakers (2-4 supported)
            cfg_scale: Classifier-free guidance scale (default 1.3)

        Returns:
            Tuple of (wav_file_path, metadata_dict)
        """
        # Load voice samples
        voice_samples = []
        for voice_name in voice_files:
            if voice_name not in self.available_voices:
                raise ValueError(f"Voice '{voice_name}' not found")

            audio_path = self.available_voices[voice_name]
            audio_data = self._read_audio(audio_path)
            voice_samples.append(audio_data)

        # Prepare processor inputs
        inputs = self.processor(
            text=[script],
            padding=True,
            return_tensors="pt",
            return_attention_mask=True,
            voice_samples=[voice_samples]
        )

        # Move to GPU
        for k, v in inputs.items():
            if torch.is_tensor(v):
                inputs[k] = v.to(self.device)

        # Generate audio
        outputs = self.model.generate(
            **inputs,
            max_new_tokens=None,
            cfg_scale=cfg_scale,
            tokenizer=self.processor.tokenizer,
            generation_config={"do_sample": False},
            refresh_negative=True,
            is_prefill=True  # Enable voice cloning
        )

        # Extract audio data
        audio_data = outputs.speech_outputs[0]
        audio_np = audio_data.cpu().numpy().astype(np.float32)

        # Convert to 16-bit WAV
        audio_16bit = self._convert_to_16_bit(audio_np)

        # Save to temp file
        temp_path = f"/tmp/segment_{uuid.uuid4()}.wav"
        sf.write(temp_path, audio_16bit, 24000)  # 24kHz sample rate

        # Calculate duration
        duration = len(audio_16bit) / 24000

        metadata = {
            "duration": duration,
            "sample_rate": 24000,
            "num_speakers": num_speakers,
            "voices": voice_files,
            "cfg_scale": cfg_scale
        }

        return temp_path, metadata

    def _read_audio(self, audio_path: str) -> np.ndarray:
        """Read and preprocess audio file"""
        wav, sr = sf.read(audio_path)
        # Convert to mono if stereo
        if len(wav.shape) > 1:
            wav = np.mean(wav, axis=1)
        # Resample to 24kHz if necessary
        if sr != 24000:
            wav = librosa.resample(wav, orig_sr=sr, target_sr=24000)
        return wav

    def _convert_to_16_bit(self, data: np.ndarray) -> np.ndarray:
        """Convert audio to 16-bit format"""
        # Normalize to [-1, 1]
        if np.max(np.abs(data)) > 1.0:
            data = data / np.max(np.abs(data))
        # Convert to 16-bit
        return (data * 32767).astype(np.int16)
```

---

## Audio Processing

### FFmpeg Processing Pipeline

```python
# core/audio_processor.py

class AudioProcessor:
    def process(
        self,
        input_file: str,
        normalize: bool = True,
        target_loudness: float = -16.0,
        bitrate: str = '192k',
        format: str = 'mp3'
    ) -> str:
        """
        Process audio with FFmpeg.

        Steps:
        1. Normalize loudness to target LUFS
        2. Apply limiter to prevent clipping
        3. Convert to MP3 with specified bitrate
        4. Convert to mono to reduce file size

        Returns: Path to processed MP3 file
        """
        output_file = input_file.replace('.wav', '_processed.mp3')

        cmd = ['ffmpeg', '-y', '-i', input_file]

        if normalize:
            # Loudness normalization filter
            # -16 LUFS is standard for podcasts
            # TP=-1.5 prevents true peaks above -1.5 dBFS (avoids clipping)
            # LRA=11 is target loudness range
            filter_complex = f"loudnorm=I={target_loudness}:TP=-1.5:LRA=11"
            cmd.extend(['-af', filter_complex])

        # MP3 encoding settings
        cmd.extend([
            '-codec:a', 'libmp3lame',
            '-b:a', bitrate,
            '-ar', '44100',  # 44.1kHz sample rate
            '-ac', '1',      # Mono (reduces file size by ~50%)
            output_file
        ])

        result = subprocess.run(cmd, capture_output=True, timeout=300)

        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg failed: {result.stderr.decode()}")

        return output_file

    def get_duration(self, file_path: str) -> float:
        """Get audio duration in seconds"""
        audio = AudioSegment.from_file(file_path)
        return len(audio) / 1000.0  # ms to seconds
```

---

## Episode Concatenation

### Crossfade Concatenation

```python
# core/episode_concatenator.py

class EpisodeConcatenator:
    def concatenate(
        self,
        episode_id: int,
        segments: List[Dict],
        output_path: str
    ) -> Tuple[str, float]:
        """
        Concatenate segments with crossfade transitions.

        Args:
            episode_id: Episode ID
            segments: List of dicts with 'audio_file_path', 'crossfade_duration_ms'
            output_path: Final output path

        Returns:
            Tuple of (final_file_path, total_duration_seconds)
        """
        if len(segments) == 1:
            # Single segment, just copy
            shutil.copy(segments[0]['audio_file_path'], output_path)
            duration = self._get_duration(output_path)
            return output_path, duration

        # Build FFmpeg filter complex for crossfades
        cmd = ['ffmpeg', '-y']

        # Add all input files
        for seg in segments:
            cmd.extend(['-i', seg['audio_file_path']])

        # Build crossfade chain
        filter_parts = []
        current_label = "0:a"

        for i in range(1, len(segments)):
            next_input = f"{i}:a"
            next_label = f"cf{i}"

            # Get crossfade duration for this transition (in seconds)
            crossfade_duration = segments[i]['crossfade_duration_ms'] / 1000.0

            # Add crossfade filter
            # curve1/curve2='tri' = triangular crossfade (smooth)
            filter_parts.append(
                f"[{current_label}][{next_input}]"
                f"acrossfade=duration={crossfade_duration}:curve1=tri:curve2=tri"
                f"[{next_label}]"
            )
            current_label = next_label

        # Apply final normalization
        filter_parts.append(
            f"[{current_label}]loudnorm=I=-16:TP=-1.5:LRA=11[final]"
        )

        filter_complex = ";".join(filter_parts)

        # Add filter and output settings
        cmd.extend([
            '-filter_complex', filter_complex,
            '-map', '[final]',
            '-codec:a', 'libmp3lame',
            '-b:a', '192k',
            '-ar', '44100',
            '-ac', '2',  # Stereo for final episode (better quality)
            output_path
        ])

        result = subprocess.run(cmd, capture_output=True, timeout=600)

        if result.returncode != 0:
            raise RuntimeError(f"Concatenation failed: {result.stderr.decode()}")

        duration = self._get_duration(output_path)
        return output_path, duration

    def _get_duration(self, file_path: str) -> float:
        """Get audio duration"""
        audio = AudioSegment.from_file(file_path)
        return len(audio) / 1000.0
```

---

## Error Handling and Retry Logic

### Retry Strategy

**3 retries per segment**:
1. First attempt fails → Reset status to 'pending', retry
2. Second attempt fails → Reset status to 'pending', retry
3. Third attempt fails → Mark segment as 'failed' permanently, mark episode as failed

### Error Categories

```python
class TTSError(Exception):
    """Base TTS error"""

class VibeVoiceError(TTSError):
    """VibeVoice generation failed"""

class FFmpegError(TTSError):
    """FFmpeg processing failed"""

class StorageError(TTSError):
    """File storage failed"""

class DatabaseError(TTSError):
    """Database operation failed"""
```

### Retry Handler

```python
# worker/retry_handler.py

class RetryHandler:
    MAX_RETRIES = 3

    async def handle_error(
        self,
        segment_id: int,
        episode_id: int,
        retry_count: int,
        error: Exception,
        db
    ):
        """Handle segment error with retry logic"""

        error_message = f"{type(error).__name__}: {str(error)}"

        if retry_count < self.MAX_RETRIES:
            # Retry: reset to pending
            logger.warning(
                f"⚠️ Segment {segment_id} failed (attempt {retry_count}/{self.MAX_RETRIES}), "
                f"will retry. Error: {error_message}"
            )

            await db.execute("""
                UPDATE episode_segments
                SET status = 'pending',
                    processing_stage = 'error',
                    progress_percent = 0,
                    error_message = %s,
                    last_updated = NOW()
                WHERE id = %s
            """, error_message[:500], segment_id)
        else:
            # Max retries reached
            logger.error(
                f"❌ Segment {segment_id} failed permanently after {self.MAX_RETRIES} attempts. "
                f"Error: {error_message}"
            )

            await db.execute("""
                UPDATE episode_segments
                SET status = 'failed',
                    processing_stage = 'error',
                    error_message = %s,
                    last_updated = NOW()
                WHERE id = %s
            """, f"Failed after {self.MAX_RETRIES} retries: {error_message[:400]}", segment_id)

            # Mark entire episode as failed
            await db.execute("""
                UPDATE episodes
                SET status = 'failed',
                    error_message = 'One or more segments failed to generate'
                WHERE id = %s
            """, episode_id)
```

---

## Progress Tracking

### Database Schema

```sql
-- Already covered in "Database Schema Changes" section
-- progress_percent: 0-100
-- processing_stage: 'queued', 'vibevoice_generation', 'ffmpeg_processing', 'storage_upload', 'done', 'error'
-- last_updated: Timestamp of last status update
```

### Progress Update Flow

```python
# Segment processing progress updates:
# 0% - Queued
# 10% - VibeVoice starting
# 60% - VibeVoice completed
# 70% - FFmpeg starting
# 85% - FFmpeg completed
# 90% - Storage upload starting
# 100% - Completed

async def update_progress(segment_id: int, stage: str, percent: int):
    await db.execute("""
        UPDATE episode_segments
        SET processing_stage = %s,
            progress_percent = %s,
            last_updated = NOW()
        WHERE id = %s
    """, stage, percent, segment_id)
```

### Backend Progress Query

```python
# Backend endpoint: GET /episodes/{episode_id}/progress
async def get_episode_progress(episode_id: int):
    segments = await db.fetch_all("""
        SELECT
            id,
            segment_type,
            sequence_number,
            status,
            processing_stage,
            progress_percent,
            audio_duration_seconds,
            error_message
        FROM episode_segments
        WHERE episode_id = %s
        ORDER BY sequence_number
    """, episode_id)

    total_segments = len(segments)
    completed_segments = sum(1 for s in segments if s['status'] == 'completed')
    overall_progress = (completed_segments / total_segments) * 100

    return {
        "episode_id": episode_id,
        "overall_progress": overall_progress,
        "total_segments": total_segments,
        "completed_segments": completed_segments,
        "segments": segments
    }
```

### Frontend Display

```javascript
// Frontend can display:
"Generating episode: 60% complete (3/5 segments done)"
"Current: Segment 4 - News (VibeVoice generation - 45%)"

// Poll every 5 seconds for updates
setInterval(async () => {
    const progress = await fetch(`/api/episodes/${episodeId}/progress`);
    updateUI(progress);
}, 5000);
```

---

## File Storage

### Local Filesystem (Development)

```python
# storage/file_storage.py

class FileStorage:
    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def save(self, source_file: str, relative_path: str) -> str:
        """
        Save file to local storage.

        Args:
            source_file: Path to source file
            relative_path: Relative path (e.g., "podcast_1/episode_123/segment_456.mp3")

        Returns:
            Full path to saved file
        """
        dest_path = self.output_dir / relative_path
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        shutil.copy(source_file, dest_path)

        return str(dest_path)

    def get_url(self, relative_path: str) -> str:
        """Generate URL for file"""
        # Local dev: serve via backend static files
        return f"http://localhost:8000/audio/{relative_path}"
```

### S3 Storage (Production)

```python
# storage/s3_storage.py

import boto3
from botocore.exceptions import ClientError

class S3Storage:
    def __init__(self, endpoint: str, access_key: str, secret_key: str, bucket: str):
        self.s3_client = boto3.client(
            's3',
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key
        )
        self.bucket = bucket

    def save(self, source_file: str, relative_path: str) -> str:
        """
        Upload file to S3.

        Args:
            source_file: Path to source file
            relative_path: S3 key (e.g., "podcast_1/episode_123/segment_456.mp3")

        Returns:
            S3 URL
        """
        try:
            self.s3_client.upload_file(
                source_file,
                self.bucket,
                relative_path,
                ExtraArgs={'ContentType': 'audio/mpeg'}
            )

            return self.get_url(relative_path)
        except ClientError as e:
            raise StorageError(f"S3 upload failed: {e}")

    def get_url(self, relative_path: str) -> str:
        """Generate public URL for file"""
        return f"https://{self.bucket}.s3.amazonaws.com/{relative_path}"
```

### File Path Structure

```
/output/  (or S3 bucket root)
├── podcast_1/
│   ├── episode_123/
│   │   ├── segment_intro_456.mp3
│   │   ├── segment_news_457.mp3
│   │   ├── segment_news_458.mp3
│   │   ├── segment_topic_459.mp3
│   │   ├── segment_outro_460.mp3
│   │   └── final.mp3  ← Final concatenated episode
│   └── episode_124/
│       └── ...
└── podcast_2/
    └── ...
```

### Path Generation

```python
def generate_segment_path(podcast_id: int, episode_id: int,
                         segment_type: str, segment_id: int) -> str:
    """Generate path for segment audio file"""
    return f"podcast_{podcast_id}/episode_{episode_id}/segment_{segment_type}_{segment_id}.mp3"

def generate_episode_path(podcast_id: int, episode_id: int) -> str:
    """Generate path for final episode audio file"""
    return f"podcast_{podcast_id}/episode_{episode_id}/final.mp3"

# Examples:
# podcast_1/episode_123/segment_intro_456.mp3
# podcast_1/episode_123/segment_news_457.mp3
# podcast_1/episode_123/final.mp3
```

---

## Docker Configuration

### Dockerfile

```dockerfile
# tts_service/Dockerfile

FROM nvidia/cuda:12.1.0-runtime-ubuntu22.04

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3.11 \
    python3-pip \
    ffmpeg \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create directories for volumes
RUN mkdir -p /voices /models /output

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python3 -c "import requests; requests.get('http://localhost:8001/health')"

# Run worker
CMD ["python3", "-m", "worker.main"]
```

### docker-compose.yml (Local Development)

```yaml
# tts_service/docker-compose.yml

version: '3.8'

services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: podforger
      POSTGRES_USER: podforger
      POSTGRES_PASSWORD: dev_password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  tts-service:
    build: .
    container_name: podforger-tts
    runtime: nvidia  # GPU access
    environment:
      # Database
      DATABASE_URL: postgresql://podforger:dev_password@postgres:5432/podforger

      # File Storage (local)
      OUTPUT_DIR: /output
      STORAGE_TYPE: filesystem  # 'filesystem' or 's3'

      # VibeVoice
      MODELS_DIR: /models
      VOICES_DIR: /voices
      GPU_DEVICE: cuda
      INFERENCE_STEPS: 10

      # Logging
      LOG_LEVEL: INFO

    volumes:
      # Voice samples (read-only)
      - ./voices:/voices:ro

      # Model files (read-only)
      - ./models:/models:ro

      # Output directory (read-write)
      - ./output:/output

    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

    depends_on:
      - postgres

    restart: unless-stopped

volumes:
  postgres_data:
```

### docker-compose.yml (Production with VPN)

```yaml
# Production deployment with Tailscale VPN

version: '3.8'

services:
  tts-service:
    build: .
    container_name: podforger-tts-prod
    runtime: nvidia
    environment:
      # Database (via VPN)
      DATABASE_URL: postgresql://tts_service:${TTS_DB_PASSWORD}@100.x.x.x:5432/podforger

      # S3 Storage
      OUTPUT_DIR: /output
      STORAGE_TYPE: s3
      S3_ENDPOINT: https://s3.your-cloud.com
      S3_ACCESS_KEY: ${S3_ACCESS_KEY}
      S3_SECRET_KEY: ${S3_SECRET_KEY}
      S3_BUCKET: podforger-audio

      # VibeVoice
      MODELS_DIR: /models
      VOICES_DIR: /voices
      GPU_DEVICE: cuda

      # Logging
      LOG_LEVEL: INFO

    volumes:
      - ./voices:/voices:ro
      - ./models:/models:ro
      - ./output:/output  # Temp storage before S3 upload

    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

    restart: unless-stopped

    networks:
      - vpn-network

networks:
  vpn-network:
    external: true  # Tailscale network
```

### Requirements.txt

```txt
# tts_service/requirements.txt

# Core
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
pydantic-settings==2.1.0

# Database
asyncpg==0.29.0
sqlalchemy[asyncio]==2.0.23

# Audio Processing
numpy==1.26.2
librosa==0.10.1
soundfile==0.12.1
pydub==0.25.1

# VibeVoice (from local installation or git)
torch==2.1.1
transformers==4.36.0
vibevoice @ git+https://github.com/microsoft/VibeVoice.git

# Storage
boto3==1.34.0  # S3 client

# Logging
structlog==23.2.0

# Testing
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-cov==4.1.0
```

---

## Security Configuration

### Database User Permissions

```sql
-- Create restricted TTS service user
CREATE USER tts_service WITH PASSWORD 'strong_random_password_here';

-- Grant SELECT (read) on reference tables
GRANT SELECT ON casters TO tts_service;
GRANT SELECT ON episodes TO tts_service;
GRANT SELECT ON episode_segments TO tts_service;
GRANT SELECT ON system_config TO tts_service;  -- For crossfade config

-- Grant UPDATE on specific columns only (not entire table)
-- TTS service can ONLY update status/progress fields, not data fields
GRANT UPDATE (
    status,
    processing_stage,
    progress_percent,
    retry_count,
    last_updated,
    audio_file_path,
    audio_duration_seconds,
    error_message
) ON episode_segments TO tts_service;

GRANT UPDATE (
    status,
    audio_file_path,
    total_duration_seconds,
    final_audio_url,
    error_message
) ON episodes TO tts_service;

-- NO DELETE permission
-- NO INSERT permission
-- NO DROP permission
-- NO access to users, payments, or other sensitive tables

-- Test permissions
SET ROLE tts_service;

-- Should succeed:
SELECT * FROM episode_segments WHERE status = 'pending';
UPDATE episode_segments SET status = 'generating' WHERE id = 1;

-- Should fail:
DELETE FROM episode_segments WHERE id = 1;  -- ERROR: permission denied
INSERT INTO episode_segments (...) VALUES (...);  -- ERROR: permission denied
UPDATE episode_segments SET script_content = 'hacked' WHERE id = 1;  -- ERROR: permission denied
SELECT * FROM users;  -- ERROR: permission denied

-- Reset
RESET ROLE;
```

### Tailscale VPN Setup

```bash
# On Cloud VPS (backend server)
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up

# On Home Server (TTS service)
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up

# Both machines now have 100.x.x.x addresses
# Example:
# - Cloud VPS: 100.64.1.5
# - Home Server: 100.64.1.10

# PostgreSQL listen address (on cloud VPS)
# /etc/postgresql/15/main/postgresql.conf
listen_addresses = 'localhost,100.64.1.5'  # Add Tailscale IP

# PostgreSQL access control (on cloud VPS)
# /etc/postgresql/15/main/pg_hba.conf
host    podforger    tts_service    100.64.1.10/32    scram-sha-256

# Restart PostgreSQL
sudo systemctl restart postgresql

# Test connection from home server
psql "postgresql://tts_service:password@100.64.1.5:5432/podforger" -c "SELECT 1;"
```

### S3/MinIO Security

```json
// MinIO IAM policy for TTS service user
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject"
      ],
      "Resource": [
        "arn:aws:s3:::podforger-audio/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::podforger-audio"
      ]
    }
  ]
}
```

**TTS service can**:
- Upload audio files to `podforger-audio` bucket
- Read back files (for concatenation)
- List bucket contents

**TTS service CANNOT**:
- Delete files (no DeleteObject)
- Access other buckets
- Modify bucket policies

---

## Testing Strategy

### Unit Tests (80%+ Coverage Required)

```python
# tests/unit/test_vibevoice_client.py

import pytest
from core.vibevoice_client import VibeVoiceClient

@pytest.mark.asyncio
async def test_vibevoice_generate_single_speaker():
    """Test single-speaker audio generation"""
    client = VibeVoiceClient(models_dir, voices_dir)
    await client.initialize()

    script = "Speaker 0: Hello, this is a test."
    audio_path, metadata = await client.generate(
        script=script,
        voice_files=["test_voice"],
        num_speakers=1
    )

    assert Path(audio_path).exists()
    assert metadata['duration'] > 0
    assert metadata['num_speakers'] == 1

@pytest.mark.asyncio
async def test_vibevoice_generate_multi_speaker():
    """Test multi-speaker audio generation"""
    client = VibeVoiceClient(models_dir, voices_dir)
    await client.initialize()

    script = """
    Speaker 0: Hello!
    Speaker 1: Hi there!
    Speaker 0: How are you?
    """
    audio_path, metadata = await client.generate(
        script=script,
        voice_files=["voice1", "voice2"],
        num_speakers=2
    )

    assert Path(audio_path).exists()
    assert metadata['duration'] > 0
    assert metadata['num_speakers'] == 2

# tests/unit/test_audio_processor.py

def test_audio_processor_normalize():
    """Test audio normalization"""
    processor = AudioProcessor()

    # Create test WAV file
    test_wav = create_test_audio()

    # Process
    output_mp3 = processor.process(
        input_file=test_wav,
        normalize=True,
        target_loudness=-16.0,
        bitrate='192k'
    )

    assert Path(output_mp3).exists()
    assert output_mp3.endswith('.mp3')

# tests/unit/test_episode_concatenator.py

def test_concatenate_segments():
    """Test segment concatenation"""
    concatenator = EpisodeConcatenator()

    segments = [
        {'audio_file_path': 'segment1.mp3', 'crossfade_duration_ms': 500},
        {'audio_file_path': 'segment2.mp3', 'crossfade_duration_ms': 500},
        {'audio_file_path': 'segment3.mp3', 'crossfade_duration_ms': 500},
    ]

    output_path, duration = concatenator.concatenate(
        episode_id=1,
        segments=segments,
        output_path='final.mp3'
    )

    assert Path(output_path).exists()
    assert duration > 0
```

### Integration Tests

```python
# tests/integration/test_segment_processing.py

@pytest.mark.asyncio
async def test_full_segment_processing(test_db):
    """Test complete segment processing pipeline"""
    # Create test segment in database
    segment = await test_db.execute("""
        INSERT INTO episode_segments (
            episode_id, segment_type, script_content,
            sequence_number, participating_casters, status
        ) VALUES (1, 'intro', 'Speaker 0: Test script', 1, '{"CASTER_1": 1}', 'pending')
        RETURNING *
    """)

    # Process segment
    processor = SegmentProcessor(...)
    await processor.process_segment(segment)

    # Verify results
    updated = await test_db.fetch_one("""
        SELECT * FROM episode_segments WHERE id = %s
    """, segment['id'])

    assert updated['status'] == 'completed'
    assert updated['audio_file_path'] is not None
    assert updated['audio_duration_seconds'] > 0
    assert updated['progress_percent'] == 100

@pytest.mark.asyncio
async def test_episode_concatenation_trigger(test_db):
    """Test episode concatenation after all segments completed"""
    # Create episode with 3 segments
    episode_id = await create_test_episode(test_db, num_segments=3)

    # Process all segments
    processor = SegmentProcessor(...)
    for segment in await get_episode_segments(test_db, episode_id):
        await processor.process_segment(segment)

    # Verify episode completed
    episode = await test_db.fetch_one("""
        SELECT * FROM episodes WHERE id = %s
    """, episode_id)

    assert episode['status'] == 'completed'
    assert episode['audio_file_path'] is not None
    assert episode['total_duration_seconds'] > 0
```

### End-to-End Test

```python
# tests/e2e/test_full_episode_generation.py

@pytest.mark.slow
@pytest.mark.asyncio
async def test_full_episode_generation():
    """
    End-to-end test: Create episode, generate all segments, concatenate.

    This test takes ~5-10 minutes to run (actual TTS generation).
    """
    # 1. Create episode in database
    episode_id = await create_test_episode(
        podcast_id=1,
        segments=[
            {'type': 'intro', 'script': '...'},
            {'type': 'news', 'script': '...'},
            {'type': 'outro', 'script': '...'},
        ]
    )

    # 2. Start TTS worker
    worker = TTSWorker()
    worker_task = asyncio.create_task(worker.run())

    # 3. Wait for completion (with timeout)
    await wait_for_episode_completion(episode_id, timeout=600)

    # 4. Verify results
    episode = await db.fetch_one("SELECT * FROM episodes WHERE id = %s", episode_id)
    assert episode['status'] == 'completed'
    assert Path(episode['audio_file_path']).exists()

    # Verify all segments
    segments = await db.fetch_all("""
        SELECT * FROM episode_segments WHERE episode_id = %s
    """, episode_id)
    assert all(s['status'] == 'completed' for s in segments)

    # 5. Stop worker
    worker_task.cancel()
```

---

## Deployment Guide

### Local Development Setup

```bash
# 1. Clone repository
cd /path/to/podforger/tts_service

# 2. Download VibeVoice model
# Option A: Download from HuggingFace
mkdir -p models
cd models
git lfs clone https://huggingface.co/vibevoice/VibeVoice-1.5B vibevoice-1.5b

# Option B: Copy from existing installation
cp -r /path/to/existing/vibevoice-1.5b models/

# 3. Add voice samples
mkdir -p voices
# Copy your voice sample WAV files to voices/
cp /path/to/voice_samples/*.wav voices/

# 4. Build Docker image
docker-compose build

# 5. Start services
docker-compose up -d

# 6. Check logs
docker-compose logs -f tts-service

# 7. Test health
curl http://localhost:8001/health
```

### Production Deployment (Home Server)

```bash
# 1. Set up Tailscale VPN
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up

# 2. Note Tailscale IP
tailscale ip -4
# Example output: 100.64.1.10

# 3. Configure environment
cat > .env.production <<EOF
DATABASE_URL=postgresql://tts_service:${TTS_DB_PASSWORD}@100.64.1.5:5432/podforger
STORAGE_TYPE=s3
S3_ENDPOINT=https://s3.your-cloud.com
S3_ACCESS_KEY=${S3_ACCESS_KEY}
S3_SECRET_KEY=${S3_SECRET_KEY}
S3_BUCKET=podforger-audio
LOG_LEVEL=INFO
EOF

# 4. Build and start
docker-compose -f docker-compose.prod.yml --env-file .env.production up -d

# 5. Verify connection to database
docker-compose exec tts-service python3 -c "
from db.database import Database
db = Database()
print('Database connection: OK')
"

# 6. Monitor logs
docker-compose logs -f tts-service
```

### Cloud GPU Migration (Future)

```bash
# Deploy to AWS EC2 g5 instance or similar

# 1. Launch GPU instance
# - Instance type: g5.xlarge (or larger)
# - AMI: Deep Learning AMI
# - Storage: 100GB+ for models and temp files

# 2. Install Docker + NVIDIA runtime
curl -fsSL https://get.docker.com | sh
sudo apt-get install -y nvidia-docker2

# 3. Clone repository
git clone https://github.com/your-org/podforger.git
cd podforger/tts_service

# 4. Configure for cloud
# DATABASE_URL now uses local VPC address (no VPN needed)
# S3_ENDPOINT uses same region for low latency

# 5. Deploy
docker-compose -f docker-compose.cloud.yml up -d
```

---

## Migration from Backend

### Step-by-Step Migration Plan

**Phase 1: Prepare TTS Service (Week 1)**
1. Create `tts_service/` directory structure
2. Implement core components (VibeVoice, audio processor, concatenator)
3. Implement worker loop and segment processor
4. Add database schema changes (migrations)
5. Write unit tests (80%+ coverage)
6. Write integration tests

**Phase 2: Deploy TTS Service (Week 2)**
1. Build Docker image
2. Deploy to local GPU server
3. Run end-to-end tests
4. Verify database connectivity
5. Monitor for 48 hours with test episodes

**Phase 3: Migrate Backend (Week 3)**
1. Backend stops calling TTS services directly
2. Backend only writes segment status to 'pending'
3. Remove TTS-related code from backend:
   - `backend/app/services/vibevoice_client.py` → DELETE
   - `backend/app/services/audio_storage_service.py` → DELETE
   - `backend/app/services/audio_generation_service.py` → DELETE
   - `backend/app/services/audio_processing_service.py` → DELETE
   - `backend/app/services/audio_concatenation_service.py` → DELETE
   - `backend/app/api/v1/audio.py` → REMOVE TTS endpoints
4. Remove FFmpeg from backend dependencies
5. Update backend to query segment status for progress

**Phase 4: Production Validation (Week 4)**
1. Run production workload through TTS service
2. Monitor performance and errors
3. Validate audio quality
4. Test failure recovery (kill TTS service mid-episode)
5. Load testing (multiple episodes in parallel)

### Backend Code Removal Checklist

```bash
# Files to DELETE from backend:
backend/app/services/vibevoice_client.py
backend/app/services/audio_storage_service.py
backend/app/services/audio_generation_service.py
backend/app/services/audio_processing_service.py
backend/app/services/audio_concatenation_service.py
backend/app/api/v1/audio.py  # TTS-specific endpoints

# Files to UPDATE in backend:
backend/app/api/v1/episodes.py
  # Remove: Direct TTS generation calls
  # Add: Progress query endpoint (GET /episodes/{id}/progress)

backend/requirements.txt
  # Remove: VibeVoice, librosa, soundfile, pydub (audio deps)

backend/Dockerfile
  # Remove: FFmpeg installation
```

### Database Migration

```sql
-- Migration: Add progress tracking columns
-- File: backend/database/migrations/versions/014_add_segment_progress.py

"""Add progress tracking to episode_segments

Revision ID: 014
Revises: 013
Create Date: 2025-10-28

"""
from alembic import op
import sqlalchemy as sa

def upgrade():
    # Add new columns
    op.add_column('episode_segments',
        sa.Column('processing_stage', sa.String(50), default='queued')
    )
    op.add_column('episode_segments',
        sa.Column('progress_percent', sa.Integer, default=0)
    )
    op.add_column('episode_segments',
        sa.Column('retry_count', sa.Integer, default=0)
    )
    op.add_column('episode_segments',
        sa.Column('last_updated', sa.TIMESTAMP, default=sa.func.now())
    )

    # Add check constraint
    op.create_check_constraint(
        'progress_percent_range',
        'episode_segments',
        'progress_percent >= 0 AND progress_percent <= 100'
    )

    # Add indexes
    op.create_index(
        'idx_episode_segments_pending',
        'episode_segments',
        ['status', 'episode_id', 'sequence_number'],
        postgresql_where=sa.text("status = 'pending'")
    )

def downgrade():
    op.drop_index('idx_episode_segments_pending')
    op.drop_constraint('progress_percent_range', 'episode_segments')
    op.drop_column('episode_segments', 'last_updated')
    op.drop_column('episode_segments', 'retry_count')
    op.drop_column('episode_segments', 'progress_percent')
    op.drop_column('episode_segments', 'processing_stage')
```

---

## Monitoring and Observability

### Health Check Endpoint

```python
# utils/health.py

from fastapi import FastAPI, status
from fastapi.responses import JSONResponse

app = FastAPI()

@app.get("/health")
async def health_check():
    """Health check endpoint for Docker and monitoring"""
    health = {
        "status": "healthy",
        "service": "podforger-tts",
        "vibevoice_initialized": vibevoice_client.is_initialized,
        "database_connected": await db.check_connection(),
        "gpu_available": torch.cuda.is_available(),
    }

    if torch.cuda.is_available():
        health["gpu_memory_used"] = f"{torch.cuda.memory_allocated() / 1e9:.2f} GB"
        health["gpu_memory_total"] = f"{torch.cuda.get_device_properties(0).total_memory / 1e9:.2f} GB"

    # Return 503 if unhealthy
    if not all([health["vibevoice_initialized"], health["database_connected"]]):
        return JSONResponse(health, status_code=status.HTTP_503_SERVICE_UNAVAILABLE)

    return health

@app.get("/metrics")
async def metrics():
    """Prometheus-style metrics"""
    return {
        "segments_processed_total": metrics_counter.segments_processed,
        "segments_failed_total": metrics_counter.segments_failed,
        "generation_duration_seconds": metrics_counter.avg_generation_time,
        "processing_duration_seconds": metrics_counter.avg_processing_time,
    }
```

### Logging Strategy

```python
# utils/logging.py

import structlog

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer()
    ]
)

logger = structlog.get_logger()

# Usage in code:
logger.info(
    "segment_processing_started",
    segment_id=segment_id,
    episode_id=episode_id,
    segment_type=segment_type
)

logger.error(
    "vibevoice_generation_failed",
    segment_id=segment_id,
    error=str(e),
    retry_count=retry_count
)
```

### Metrics to Track

1. **Segment Processing**:
   - Total segments processed
   - Segments failed (by error type)
   - Average generation time
   - Average processing time
   - Queue depth (pending segments)

2. **Episode Completion**:
   - Episodes completed
   - Episodes failed
   - Average episode duration
   - Average concatenation time

3. **System Resources**:
   - GPU memory usage
   - GPU utilization
   - CPU usage
   - Disk usage

4. **Error Rates**:
   - VibeVoice errors
   - FFmpeg errors
   - Storage errors
   - Database errors

### Alerting

```yaml
# Example: Prometheus alerting rules
groups:
  - name: tts_service
    rules:
      - alert: TTSServiceDown
        expr: up{job="tts-service"} == 0
        for: 5m
        annotations:
          summary: "TTS service is down"

      - alert: HighSegmentFailureRate
        expr: rate(segments_failed_total[5m]) > 0.1
        for: 10m
        annotations:
          summary: "High segment failure rate"

      - alert: GPUMemoryHigh
        expr: gpu_memory_used_percent > 90
        for: 5m
        annotations:
          summary: "GPU memory usage over 90%"
```

---

## Performance Considerations

### GPU Optimization

```python
# Batch processing (future enhancement)
# Currently: Process one segment at a time
# Future: Process multiple short segments in parallel

class BatchProcessor:
    async def process_batch(self, segments: List[Dict]):
        """Process multiple segments in parallel on GPU"""
        # VibeVoice can process multiple scripts in batch
        results = await vibevoice_client.generate_batch(
            scripts=[s['script_content'] for s in segments],
            voice_files_list=[...],
            num_speakers_list=[...]
        )

        # Process results in parallel with FFmpeg
        await asyncio.gather(*[
            self.process_and_save(result, segment)
            for result, segment in zip(results, segments)
        ])
```

### Disk Usage Management

```python
# Clean up temporary files after processing
class TempFileManager:
    def __init__(self):
        self.temp_files = []

    def register(self, file_path: str):
        """Register temp file for cleanup"""
        self.temp_files.append(file_path)

    def cleanup(self):
        """Remove all temp files"""
        for file_path in self.temp_files:
            try:
                Path(file_path).unlink()
            except Exception as e:
                logger.warning(f"Failed to cleanup {file_path}: {e}")
        self.temp_files.clear()

# Usage:
temp_mgr = TempFileManager()
try:
    audio_wav = await vibevoice.generate(...)
    temp_mgr.register(audio_wav)

    processed_mp3 = audio_processor.process(audio_wav)
    temp_mgr.register(processed_mp3)

    storage.save(processed_mp3, final_path)
finally:
    temp_mgr.cleanup()
```

### Database Connection Pooling

```python
# db/database.py

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

class Database:
    def __init__(self, database_url: str):
        self.engine = create_async_engine(
            database_url,
            pool_size=2,  # Small pool for single-threaded worker
            max_overflow=0,
            pool_pre_ping=True,  # Verify connections before use
            pool_recycle=3600,  # Recycle connections after 1 hour
        )

        self.SessionLocal = sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
```

---

## Troubleshooting

### Common Issues

**Issue 1: TTS Service Can't Connect to Database**
```bash
# Symptoms:
# - "connection refused" errors
# - "password authentication failed"

# Solutions:
# 1. Verify Tailscale connection (production)
tailscale status

# 2. Test database connection
psql "postgresql://tts_service:password@100.64.1.5:5432/podforger" -c "SELECT 1;"

# 3. Check PostgreSQL logs
sudo tail -f /var/log/postgresql/postgresql-15-main.log

# 4. Verify pg_hba.conf allows connection from TTS service IP
```

**Issue 2: VibeVoice Model Not Loading**
```bash
# Symptoms:
# - "Model not found" errors
# - "config.json not found"

# Solutions:
# 1. Verify model directory
docker-compose exec tts-service ls -la /models/vibevoice-1.5b/

# 2. Check model files
docker-compose exec tts-service python3 -c "
from pathlib import Path
model_dir = Path('/models/vibevoice-1.5b')
print('config.json exists:', (model_dir / 'config.json').exists())
print('model files:', list(model_dir.glob('model*.safetensors')))
"

# 3. Re-download model if corrupted
```

**Issue 3: GPU Not Available**
```bash
# Symptoms:
# - "CUDA not available" errors
# - Slow generation times

# Solutions:
# 1. Verify NVIDIA runtime
docker run --rm --gpus all nvidia/cuda:12.1.0-base nvidia-smi

# 2. Check docker-compose GPU config
grep -A5 "deploy:" docker-compose.yml

# 3. Restart Docker daemon
sudo systemctl restart docker
```

**Issue 4: Segments Stuck in 'generating' Status**
```bash
# Symptoms:
# - Segments remain in 'generating' for >30 minutes
# - No error messages

# Solutions:
# 1. Check TTS service logs
docker-compose logs -f tts-service | grep ERROR

# 2. Reset stuck segments (manual recovery)
psql podforger -c "
UPDATE episode_segments
SET status = 'pending', retry_count = 0
WHERE status = 'generating'
AND last_updated < NOW() - INTERVAL '30 minutes'
"

# 3. Restart TTS service
docker-compose restart tts-service
```

**Issue 5: Audio Quality Issues**
```bash
# Symptoms:
# - Distorted audio
# - Clipping
# - Low volume

# Solutions:
# 1. Check FFmpeg normalization settings
# - Target loudness should be -16 LUFS
# - True peak should be -1.5 dBFS

# 2. Verify input audio quality
ffmpeg -i segment.mp3 -af "volumedetect" -f null /dev/null 2>&1 | grep mean_volume

# 3. Adjust normalization parameters in audio_processor.py
```

### Debug Mode

```python
# Enable debug logging
# config/settings.py

class Settings(BaseSettings):
    LOG_LEVEL: str = "DEBUG"  # Change to DEBUG

    # Enable detailed VibeVoice logging
    VIBEVOICE_VERBOSE: bool = True

    # Save intermediate files for debugging
    DEBUG_SAVE_TEMP_FILES: bool = True
    DEBUG_TEMP_DIR: Path = Path("/tmp/tts_debug")
```

---

## Summary

### Key Design Decisions

1. **Database-Driven Queue**: Uses PostgreSQL as task queue via `episode_segments.status`
2. **One Episode at a Time**: Status update + transaction commit provides locking
3. **Auto-Concatenation**: TTS service concatenates episodes when all segments done
4. **3 Retries Per Segment**: Track `retry_count`, mark failed after 3 attempts
5. **Enhanced Progress Tracking**: `processing_stage` and `progress_percent` columns
6. **No Script Parsing**: VibeVoice handles multi-speaker natively
7. **VPN for Production**: Tailscale secures database connection
8. **Flexible Storage**: Local filesystem (dev) → S3 (production)

### Service Boundaries

**Backend Responsibilities**:
- Episode/segment creation
- Script generation
- Caster assignment
- Progress monitoring
- Final audio delivery

**TTS Service Responsibilities**:
- Audio generation (VibeVoice)
- Audio processing (FFmpeg)
- File storage management
- Episode concatenation
- Progress updates
- Error handling/retry

### Migration Path

1. **Develop TTS Service** (Week 1): Implement core components
2. **Deploy and Test** (Week 2): Local deployment, integration testing
3. **Migrate Backend** (Week 3): Remove TTS code from backend
4. **Production Validation** (Week 4): Full workload testing

### Success Metrics

- ✅ TTS service processes episodes independently
- ✅ Backend has no TTS-related code
- ✅ Audio quality matches previous implementation
- ✅ Processing time ≤ previous implementation
- ✅ Error rate < 5% (with retries)
- ✅ 80%+ test coverage
- ✅ Zero production incidents in first month

---

**END OF DESIGN DOCUMENT DD-14**

**Total Lines**: ~3,500
**Estimated Implementation Time**: 4 weeks (1 week per phase)
**Test Coverage Target**: 80%+
**Review Status**: Ready for implementation

For implementation checklist, see `DD-14-Implementation-Checklist.md`.
