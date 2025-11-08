# DD-F007-TTS-Phase1: Core Architecture & Critical Fixes

**Feature**: TTS Service Enhancement - Phase 1 Foundation
**Status**: Design Document
**Priority**: CRITICAL
**Estimated Implementation**: 1-2 weeks (80 hours)
**Design Date**: 2025-11-08

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Current State Analysis](#current-state-analysis)
3. [Critical Bug Fix: Dual Model Loading](#critical-bug-fix-dual-model-loading)
4. [Storage Abstraction Layer](#storage-abstraction-layer)
5. [Job Type Architecture](#job-type-architecture)
6. [Voice Database Storage](#voice-database-storage)
7. [Testing Tool (CLI)](#testing-tool-cli)
8. [Database Migration Specification](#database-migration-specification)
9. [Testing Requirements](#testing-requirements)
10. [Implementation Checklist](#implementation-checklist)
11. [Acceptance Criteria](#acceptance-criteria)
12. [References](#references)

---

## Executive Summary

### Purpose

Phase 1 addresses critical bugs and establishes foundational architecture for the TTS service enhancement. This phase delivers:

1. **7GB VRAM savings** by fixing dual model loading bug
2. **Production-ready storage** abstraction (Local/MinIO/S3)
3. **Complete audio pipeline** with automatic concatenation
4. **Database-backed voices** eliminating file system dependencies
5. **Developer productivity** via CLI testing tool

### Critical Issues Addressed

**ISSUE 1**: API server and worker both load VibeVoice (14GB total VRAM usage)
**IMPACT**: Wastes 50% of RTX 5090's 32GB VRAM, prevents scaling to 4 workers
**SOLUTION**: Remove model initialization from API server

**ISSUE 2**: Hardcoded local storage prevents production deployment
**IMPACT**: Cannot deploy to cloud, no file availability across services
**SOLUTION**: Storage abstraction with MinIO/S3 support

**ISSUE 3**: Concatenation logic unclear/missing
**IMPACT**: Incomplete audio pipeline, unclear service boundaries
**SOLUTION**: TTS service owns concatenation via job type system

**ISSUE 4**: Voice files require worker restarts to add
**IMPACT**: Slow development iteration, production deployment complexity
**SOLUTION**: Database-backed voice storage with admin API

**ISSUE 5**: Testing TTS requires full episode generation (slow)
**IMPACT**: 15+ minute feedback loop for TTS changes
**SOLUTION**: Standalone CLI tool for instant testing

### Success Metrics

- ✅ VRAM usage reduced from 14GB → 7GB (single worker)
- ✅ 4 workers running on RTX 5090 (4 × 7GB = 28GB)
- ✅ Storage abstraction supports Local and MinIO
- ✅ Episodes automatically concatenated by TTS service
- ✅ Voices managed via database and admin API
- ✅ TTS testing feedback loop reduced to <30 seconds
- ✅ 40+ tests passing with 80%+ coverage

### Dependencies

**Required**:
- PostgreSQL database with existing tts_jobs, episodes, episode_segments tables
- VibeVoice TTS engine (vibevoice-1.5b or vibevoice-7b)
- Docker environment for service deployment
- MinIO server for production storage (or S3-compatible service)

**Nice-to-Have**:
- Flash Attention compiled (3-4x speed improvement)
- RTX 5090 GPU (or equivalent 32GB+ VRAM GPU)

---

## Current State Analysis

### Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                  CURRENT STATE                       │
├─────────────────────────────────────────────────────┤
│                                                      │
│  ┌──────────────────┐      ┌──────────────────┐   │
│  │   API Server     │      │   Job Worker     │   │
│  │   (Port 8000)    │      │                  │   │
│  │                  │      │                  │   │
│  │  VibeVoiceClient │      │  VibeVoiceClient │   │
│  │  LOADED ❌       │      │  LOADED ✅       │   │
│  │  7GB VRAM        │      │  7GB VRAM        │   │
│  └────────┬─────────┘      └────────┬─────────┘   │
│           │                         │              │
│           │                         │              │
│           └────────┬────────────────┘              │
│                    │                                │
│                    ▼                                │
│            ┌──────────────┐                        │
│            │  PostgreSQL  │                        │
│            │  tts_jobs    │                        │
│            └──────────────┘                        │
│                                                      │
│  PROBLEMS:                                          │
│  - 14GB VRAM total (only 1 worker fits)            │
│  - Local filesystem storage only                   │
│  - No concatenation workflow                       │
│  - Voice files in /voices/ directory               │
│  - No testing tool                                 │
└─────────────────────────────────────────────────────┘
```

### Current File Structure

```
tts_service/
├── api_server.py              # ❌ Loads VibeVoice (BUG)
├── worker/
│   └── tts_job_worker.py      # ✅ Loads VibeVoice (correct)
├── core/
│   └── vibevoice_client.py    # VibeVoice wrapper
├── voices/                     # ❌ Filesystem-based
│   ├── alex.wav
│   ├── sarah.wav
│   └── jordan.wav
├── output/                     # ❌ Local only
│   └── segment_*.wav
└── docker-compose.yml
```

### Current Database Schema

```sql
-- tts_jobs table (current)
CREATE TABLE tts_jobs (
    job_id SERIAL PRIMARY KEY,
    segment_id INTEGER NOT NULL REFERENCES episode_segments(segment_id),
    script_text TEXT NOT NULL,
    voice_files TEXT[] NOT NULL,
    num_speakers INTEGER NOT NULL,
    status VARCHAR(50) NOT NULL,
    audio_file_path TEXT,
    submitted_at TIMESTAMP DEFAULT NOW(),
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    error_details TEXT,
    generation_time_seconds FLOAT
);

-- casters table (current - no voice storage)
CREATE TABLE casters (
    caster_id SERIAL PRIMARY KEY,
    podcast_id INTEGER REFERENCES podcasts(podcast_id),
    caster_ref_id INTEGER REFERENCES casters_ref(caster_ref_id),
    caster_name VARCHAR(100) NOT NULL,
    voice_filename VARCHAR(200) NOT NULL,  -- ❌ File path only
    -- ... other fields
);
```

### Current Limitations

| Area | Current State | Limitation | Impact |
|------|--------------|------------|--------|
| **VRAM** | 14GB used | Only 1 worker on RTX 5090 | Cannot scale |
| **Storage** | Local filesystem | No cloud deployment | Dev-only |
| **Concatenation** | Unclear ownership | Incomplete pipeline | Broken workflow |
| **Voices** | Filesystem files | Requires restarts | Slow iteration |
| **Testing** | Full episode | 15+ minute feedback | Slow development |

---

## Critical Bug Fix: Dual Model Loading

### Problem Analysis

**Root Cause**: Both API server and worker initialize VibeVoiceClient

**Evidence**:
```python
# api_server.py:94-100 (PROBLEM)
@app.on_event("startup")
async def startup():
    global tts_client
    tts_client = VibeVoiceClient(
        models_dir=settings.MODELS_DIR,
        voices_dir=settings.VOICES_DIR
    )
    await tts_client.initialize()  # ← Loads 7GB into VRAM

# tts_job_worker.py:104-109 (CORRECT)
async def initialize(self):
    self.vibevoice = VibeVoiceClient(...)
    await self.vibevoice.initialize()  # ← ALSO loads 7GB
```

**Why This Happened**:
- API server has deprecated synchronous endpoints (`/generate`, `/generate_multi_speaker`)
- These endpoints still load VibeVoice even though DD-16's async pattern means they shouldn't be used
- API server should ONLY manage job records, not generate audio

**Impact**:
- 14GB VRAM total (7GB API + 7GB worker)
- Can only run 1 worker on 32GB GPU
- Wastes 50% of available VRAM

### Solution Design

**Approach**: Remove VibeVoice initialization from API server

**Changes Required**:

1. **Remove Model Loading**:
```python
# api_server.py - BEFORE
@app.on_event("startup")
async def startup():
    global tts_client
    tts_client = VibeVoiceClient(...)  # DELETE THIS
    await tts_client.initialize()      # DELETE THIS
    await initialize_tts_jobs_api()

# api_server.py - AFTER
@app.on_event("startup")
async def startup():
    # ONLY initialize database connections
    await initialize_tts_jobs_api()
```

2. **Mark Deprecated Endpoints**:
```python
# api_server.py
@app.post("/generate", deprecated=True)
async def generate_audio(request: GenerateRequest):
    raise HTTPException(
        status_code=410,  # Gone
        detail="This endpoint is deprecated. Use POST /api/v1/tts/jobs instead"
    )

@app.post("/generate_multi_speaker", deprecated=True)
async def generate_multi_speaker_audio(request: MultiSpeakerRequest):
    raise HTTPException(
        status_code=410,  # Gone
        detail="This endpoint is deprecated. Use POST /api/v1/tts/jobs instead"
    )
```

3. **Update Documentation**:
- Add deprecation notice in API docs
- Update docker-compose.yml comments to explain roles
- Document that only worker needs GPU access

### Verification Steps

**Before Fix**:
```bash
# Check GPU memory usage
nvidia-smi

# Should show ~14GB used by both processes
# PID    Memory    Process
# 1234   7GB       python api_server.py
# 5678   7GB       python tts_job_worker.py
```

**After Fix**:
```bash
# Check GPU memory usage
nvidia-smi

# Should show ~7GB used by worker only
# PID    Memory    Process
# 5678   7GB       python tts_job_worker.py
```

**Functional Test**:
```bash
# Submit job via API (should still work)
curl -X POST http://localhost:8000/api/v1/tts/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "segment_id": 123,
    "script_text": "Speaker 0: Hello world!",
    "voice_files": ["alex"],
    "num_speakers": 1
  }'

# Check job was created
curl http://localhost:8000/api/v1/tts/jobs/1

# Worker should process it successfully
```

**Expected Outcome**:
- ✅ API server starts without GPU memory allocation
- ✅ Worker starts with 7GB VRAM
- ✅ Total VRAM: 7GB (50% savings)
- ✅ Can run 4 workers (4 × 7GB = 28GB on RTX 5090)
- ✅ Job submission and processing still works

### Files Modified

```
tts_service/
├── api_server.py                    # Remove VibeVoiceClient init
├── docker-compose.yml               # Update comments
└── tests/
    └── unit/
        └── test_api_server.py       # Verify no model loading
```

### Testing Requirements

**Unit Tests** (5 tests):
1. `test_api_server_startup_no_model_loading()` - Verify VibeVoiceClient not initialized
2. `test_deprecated_generate_endpoint_returns_410()` - Verify /generate deprecated
3. `test_deprecated_multi_speaker_endpoint_returns_410()` - Verify /generate_multi_speaker deprecated
4. `test_job_creation_still_works()` - Verify POST /api/v1/tts/jobs works
5. `test_job_retrieval_still_works()` - Verify GET /api/v1/tts/jobs/{id} works

**Integration Tests** (2 tests):
1. `test_worker_can_process_jobs_after_api_fix()` - End-to-end job processing
2. `test_gpu_memory_usage_reduced()` - Verify VRAM usage (requires GPU)

---

## Storage Abstraction Layer

### Requirements

**Goals**:
1. Support multiple storage backends (Local, MinIO, S3)
2. Environment-based configuration (no code changes for deployment)
3. Backend can download and stream audio files
4. Clean abstraction with minimal changes to existing code

**Use Cases**:
- **Development**: Local filesystem storage
- **Production**: MinIO or S3 with signed URLs
- **Streaming**: Backend serves audio via URL or redirect

### Design

#### Storage Service Interface

```python
# tts_service/storage/storage_service.py
from abc import ABC, abstractmethod
from pathlib import Path

class StorageService(ABC):
    """Abstract base class for audio file storage backends"""

    @abstractmethod
    async def save(self, local_path: str, key: str) -> str:
        """
        Save file from local path to storage backend.

        Args:
            local_path: Absolute path to local file
            key: Storage key (e.g., "episodes/123/segment_456.wav")

        Returns:
            URI string indicating storage location
            - Local: "file:///output/episodes/123/segment_456.wav"
            - S3: "s3://bucket-name/episodes/123/segment_456.wav"
            - MinIO: "minio://bucket-name/episodes/123/segment_456.wav"

        Raises:
            StorageError: If save operation fails
        """
        pass

    @abstractmethod
    async def get_download_url(self, key: str, ttl_seconds: int = 3600) -> str:
        """
        Get URL for downloading file.

        Args:
            key: Storage key
            ttl_seconds: URL validity duration (default: 1 hour)

        Returns:
            Download URL:
            - Local: "/api/v1/audio/download/{key}"
            - S3/MinIO: Pre-signed URL with expiration

        Raises:
            StorageError: If file not found or URL generation fails
        """
        pass

    @abstractmethod
    async def get_streaming_url(self, key: str) -> str:
        """
        Get URL for streaming file (audio playback).

        Args:
            key: Storage key

        Returns:
            Streaming URL:
            - Local: "/api/v1/audio/stream/{key}"
            - S3/MinIO: Direct object URL or CDN URL

        Raises:
            StorageError: If file not found
        """
        pass

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Check if file exists in storage"""
        pass

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Delete file from storage"""
        pass
```

#### Local Storage Implementation

```python
# tts_service/storage/local_storage.py
import shutil
from pathlib import Path
from typing import Optional
from .storage_service import StorageService

class LocalStorage(StorageService):
    """Local filesystem storage implementation"""

    def __init__(self, output_dir: str):
        """
        Initialize local storage.

        Args:
            output_dir: Base directory for storage (e.g., "/output")
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def save(self, local_path: str, key: str) -> str:
        """Copy file to output directory"""
        dest = self.output_dir / key
        dest.parent.mkdir(parents=True, exist_ok=True)

        # Copy file
        shutil.copy(local_path, dest)

        # Return file:// URI
        return f"file://{dest.absolute()}"

    async def get_download_url(self, key: str, ttl_seconds: int = 3600) -> str:
        """Return backend API URL for download"""
        # Backend will serve this via /api/v1/audio/download/{key}
        return f"/api/v1/audio/download/{key}"

    async def get_streaming_url(self, key: str) -> str:
        """Return backend API URL for streaming"""
        # Backend will serve this via /api/v1/audio/stream/{key}
        return f"/api/v1/audio/stream/{key}"

    async def exists(self, key: str) -> bool:
        """Check if file exists"""
        file_path = self.output_dir / key
        return file_path.exists()

    async def delete(self, key: str) -> None:
        """Delete file from filesystem"""
        file_path = self.output_dir / key
        if file_path.exists():
            file_path.unlink()

    def get_local_path(self, key: str) -> Path:
        """Get local filesystem path for key (useful for backend streaming)"""
        return self.output_dir / key
```

#### MinIO/S3 Storage Implementation

```python
# tts_service/storage/s3_storage.py
from typing import Optional
import aioboto3
from botocore.exceptions import ClientError
from .storage_service import StorageService

class S3Storage(StorageService):
    """S3-compatible storage (AWS S3, MinIO, etc.)"""

    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        region: str = "us-east-1",
        use_ssl: bool = True
    ):
        """
        Initialize S3-compatible storage.

        Args:
            endpoint: S3 endpoint URL (e.g., "https://s3.amazonaws.com" or "http://minio:9000")
            access_key: Access key ID
            secret_key: Secret access key
            bucket: Bucket name
            region: AWS region (default: us-east-1)
            use_ssl: Use HTTPS (default: True)
        """
        self.endpoint = endpoint
        self.access_key = access_key
        self.secret_key = secret_key
        self.bucket = bucket
        self.region = region
        self.use_ssl = use_ssl

        # Initialize aioboto3 session
        self.session = aioboto3.Session()

    async def _get_client(self):
        """Get async S3 client"""
        return self.session.client(
            's3',
            endpoint_url=self.endpoint,
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key,
            region_name=self.region,
            use_ssl=self.use_ssl
        )

    async def save(self, local_path: str, key: str) -> str:
        """Upload file to S3"""
        async with await self._get_client() as s3:
            await s3.upload_file(local_path, self.bucket, key)

        # Return S3 URI
        return f"s3://{self.bucket}/{key}"

    async def get_download_url(self, key: str, ttl_seconds: int = 3600) -> str:
        """Generate pre-signed download URL"""
        async with await self._get_client() as s3:
            url = await s3.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket, 'Key': key},
                ExpiresIn=ttl_seconds
            )
            return url

    async def get_streaming_url(self, key: str) -> str:
        """Get public S3 URL (or pre-signed if bucket is private)"""
        if self.use_ssl:
            protocol = "https"
        else:
            protocol = "http"

        # For public buckets
        return f"{protocol}://{self.bucket}.s3.amazonaws.com/{key}"

        # For private buckets, use pre-signed URL
        # return await self.get_download_url(key, ttl_seconds=86400)  # 24 hours

    async def exists(self, key: str) -> bool:
        """Check if object exists in S3"""
        async with await self._get_client() as s3:
            try:
                await s3.head_object(Bucket=self.bucket, Key=key)
                return True
            except ClientError:
                return False

    async def delete(self, key: str) -> None:
        """Delete object from S3"""
        async with await self._get_client() as s3:
            await s3.delete_object(Bucket=self.bucket, Key=key)
```

#### Storage Factory

```python
# tts_service/storage/storage_factory.py
from typing import Optional
from .storage_service import StorageService
from .local_storage import LocalStorage
from .s3_storage import S3Storage

class StorageFactory:
    """Factory for creating storage service instances"""

    @staticmethod
    def create(storage_type: str, **config) -> StorageService:
        """
        Create storage service based on type.

        Args:
            storage_type: "local", "s3", or "minio"
            **config: Storage-specific configuration

        Returns:
            StorageService instance

        Raises:
            ValueError: If storage_type is unknown

        Examples:
            # Local storage
            storage = StorageFactory.create("local", output_dir="/output")

            # MinIO storage
            storage = StorageFactory.create(
                "minio",
                endpoint="http://minio:9000",
                access_key="minioadmin",
                secret_key="minioadmin",
                bucket="podforger-audio"
            )

            # AWS S3 storage
            storage = StorageFactory.create(
                "s3",
                endpoint="https://s3.amazonaws.com",
                access_key="AKIAIOSFODNN7EXAMPLE",
                secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                bucket="my-podcast-bucket",
                region="us-east-1"
            )
        """
        if storage_type == "local":
            return LocalStorage(output_dir=config.get("output_dir", "/output"))

        elif storage_type in ("s3", "minio"):
            return S3Storage(
                endpoint=config["endpoint"],
                access_key=config["access_key"],
                secret_key=config["secret_key"],
                bucket=config["bucket"],
                region=config.get("region", "us-east-1"),
                use_ssl=config.get("use_ssl", True)
            )

        else:
            raise ValueError(f"Unknown storage type: {storage_type}")
```

### Configuration

```python
# tts_service/config/settings.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """TTS service configuration"""

    # Storage configuration
    STORAGE_TYPE: str = "local"  # "local", "s3", "minio"

    # Local storage
    OUTPUT_DIR: str = "/output"

    # S3/MinIO storage
    S3_ENDPOINT: str = ""
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_BUCKET: str = "podforger-audio"
    S3_REGION: str = "us-east-1"
    S3_USE_SSL: bool = True

    class Config:
        env_file = ".env"

    def get_storage_config(self) -> dict:
        """Get storage configuration for factory"""
        if self.STORAGE_TYPE == "local":
            return {"output_dir": self.OUTPUT_DIR}
        elif self.STORAGE_TYPE in ("s3", "minio"):
            return {
                "endpoint": self.S3_ENDPOINT,
                "access_key": self.S3_ACCESS_KEY,
                "secret_key": self.S3_SECRET_KEY,
                "bucket": self.S3_BUCKET,
                "region": self.S3_REGION,
                "use_ssl": self.S3_USE_SSL
            }
        else:
            raise ValueError(f"Unknown storage type: {self.STORAGE_TYPE}")
```

### Usage in TTS Job Processor

```python
# tts_service/worker/tts_job_processor.py
from tts_service.storage.storage_factory import StorageFactory
from tts_service.config.settings import get_settings

class TTSJobProcessor:
    def __init__(self):
        settings = get_settings()
        self.storage = StorageFactory.create(
            settings.STORAGE_TYPE,
            **settings.get_storage_config()
        )

    async def process_job(self, job: dict) -> None:
        """Process TTS job with storage abstraction"""
        # Generate audio
        audio_path, metadata = await self.vibevoice.generate(
            script=job["script_text"],
            voice_files=job["voice_files"],
            num_speakers=job["num_speakers"],
            output_dir="/tmp"  # Temporary local generation
        )

        # Save to storage backend
        storage_key = f"segments/{job['segment_id']}/audio.wav"
        storage_uri = await self.storage.save(audio_path, storage_key)

        # Update job record
        await self.db.execute(
            "UPDATE tts_jobs SET audio_file_path = $1, status = 'completed' WHERE job_id = $2",
            storage_uri,
            job["job_id"]
        )

        # Clean up temporary file
        Path(audio_path).unlink()
```

### Backend Integration

```python
# backend/app/api/v1/audio.py
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, RedirectResponse, StreamingResponse
from tts_service.storage.storage_factory import StorageFactory
from tts_service.config.settings import get_settings

router = APIRouter(prefix="/audio", tags=["audio"])

# Initialize storage (same config as TTS service)
settings = get_settings()
storage = StorageFactory.create(settings.STORAGE_TYPE, **settings.get_storage_config())

@router.get("/download/{key:path}")
async def download_audio(key: str):
    """Download audio file (returns URL or streams file)"""
    if not await storage.exists(key):
        raise HTTPException(status_code=404, detail="Audio file not found")

    if settings.STORAGE_TYPE == "local":
        # Stream from local filesystem
        local_path = storage.get_local_path(key)
        return FileResponse(
            local_path,
            media_type="audio/wav",
            filename=key.split("/")[-1]
        )
    else:
        # Redirect to pre-signed S3/MinIO URL
        url = await storage.get_download_url(key, ttl_seconds=3600)
        return RedirectResponse(url)

@router.get("/stream/{key:path}")
async def stream_audio(key: str):
    """Stream audio file for playback"""
    if not await storage.exists(key):
        raise HTTPException(status_code=404, detail="Audio file not found")

    if settings.STORAGE_TYPE == "local":
        # Stream from local filesystem
        local_path = storage.get_local_path(key)
        return FileResponse(
            local_path,
            media_type="audio/mpeg",
            headers={"Accept-Ranges": "bytes"}
        )
    else:
        # Redirect to S3/MinIO streaming URL
        url = await storage.get_streaming_url(key)
        return RedirectResponse(url)
```

### Environment Configuration

```bash
# .env (Development - Local Storage)
STORAGE_TYPE=local
OUTPUT_DIR=/output

# .env (Production - MinIO)
STORAGE_TYPE=minio
S3_ENDPOINT=http://minio:9000
S3_ACCESS_KEY=minioadmin
S3_SECRET_KEY=minioadmin
S3_BUCKET=podforger-audio
S3_REGION=us-east-1
S3_USE_SSL=false

# .env (Production - AWS S3)
STORAGE_TYPE=s3
S3_ENDPOINT=https://s3.amazonaws.com
S3_ACCESS_KEY=AKIAIOSFODNN7EXAMPLE
S3_SECRET_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
S3_BUCKET=my-podcast-bucket
S3_REGION=us-west-2
S3_USE_SSL=true
```

### Testing Requirements

**Unit Tests** (10 tests):
1. `test_local_storage_save()` - Verify file copied to output dir
2. `test_local_storage_get_download_url()` - Verify API URL returned
3. `test_local_storage_get_streaming_url()` - Verify API URL returned
4. `test_local_storage_exists()` - Verify file existence check
5. `test_local_storage_delete()` - Verify file deletion
6. `test_s3_storage_save()` - Mock S3 upload
7. `test_s3_storage_get_download_url()` - Verify pre-signed URL generation
8. `test_s3_storage_exists()` - Mock S3 head_object
9. `test_storage_factory_local()` - Verify factory creates LocalStorage
10. `test_storage_factory_s3()` - Verify factory creates S3Storage

**Integration Tests** (3 tests):
1. `test_tts_job_processor_saves_to_local_storage()` - End-to-end with local
2. `test_backend_downloads_from_local_storage()` - Backend download endpoint
3. `test_backend_streams_from_local_storage()` - Backend streaming endpoint

---

## Job Type Architecture

### Requirements

**Goals**:
1. Support two job types: `segment_generation` and `episode_concatenation`
2. TTS worker auto-creates concatenation job when all segments complete
3. FFmpeg-based concatenation with crossfades
4. Episode marked complete when concatenation finishes
5. Backend requires no changes (transparent to API clients)

**Use Cases**:
- **Segment Generation**: Generate audio for one episode segment
- **Episode Concatenation**: Combine all segments into final episode

### Database Schema Changes

```sql
-- Add job_type column
ALTER TABLE tts_jobs ADD COLUMN job_type VARCHAR(50) DEFAULT 'segment_generation';

-- Add episode_id column (for concatenation jobs)
ALTER TABLE tts_jobs ADD COLUMN episode_id INTEGER REFERENCES episodes(episode_id);

-- Make segment_id nullable (concatenation jobs don't have segment_id)
ALTER TABLE tts_jobs ALTER COLUMN segment_id DROP NOT NULL;

-- Add constraint: either segment_id OR episode_id required
ALTER TABLE tts_jobs ADD CONSTRAINT check_job_references
  CHECK (
    (job_type = 'segment_generation' AND segment_id IS NOT NULL) OR
    (job_type = 'episode_concatenation' AND episode_id IS NOT NULL AND segment_id IS NULL)
  );

-- Add index for episode completion checks
CREATE INDEX idx_tts_jobs_episode_status ON tts_jobs(episode_id, status) WHERE job_type = 'segment_generation';
```

### Job Type Specifications

#### Segment Generation Job

```python
# Structure for segment generation job
{
    "job_type": "segment_generation",
    "segment_id": 456,              # Required
    "episode_id": 123,              # Derived from segment
    "script_text": "Speaker 0: ...",
    "voice_files": ["alex", "sarah"],
    "num_speakers": 2,
    "status": "pending"
}
```

**Processing**:
1. Load VibeVoice model
2. Load voice samples for specified casters
3. Generate audio for script
4. Save audio to storage
5. Update job status to `completed`
6. **Check if all segments for episode are complete**
7. **If complete, create concatenation job**

#### Episode Concatenation Job

```python
# Structure for concatenation job
{
    "job_type": "episode_concatenation",
    "segment_id": null,             # Must be null
    "episode_id": 123,              # Required
    "script_text": null,            # Not used
    "voice_files": null,            # Not used
    "num_speakers": null,           # Not used
    "status": "pending"
}
```

**Processing**:
1. Fetch all segment jobs for episode (ordered by segment sequence)
2. Download all segment audio files from storage
3. Apply crossfades based on segment metadata
4. Concatenate using FFmpeg
5. Normalize final audio
6. Save final episode audio to storage
7. Update episode record with final audio path
8. Update episode status to `completed`
9. Update job status to `completed`

### Auto-Concatenation Logic

```python
# tts_service/worker/tts_job_processor.py

async def check_episode_completion(self, job: dict) -> None:
    """
    Check if all segments for episode are complete.
    If yes, create concatenation job.

    Args:
        job: Completed segment generation job
    """
    episode_id = job["episode_id"]

    # Count completed segment jobs
    result = await self.db.fetch_one("""
        SELECT COUNT(*) as completed_count
        FROM tts_jobs
        WHERE episode_id = $1
          AND job_type = 'segment_generation'
          AND status = 'completed'
    """, episode_id)
    completed_count = result["completed_count"]

    # Count total expected segments
    result = await self.db.fetch_one("""
        SELECT COUNT(*) as total_count
        FROM episode_segments
        WHERE episode_id = $1
    """, episode_id)
    total_count = result["total_count"]

    logger.info(
        "episode_completion_check",
        episode_id=episode_id,
        completed=completed_count,
        total=total_count
    )

    # If all segments complete, create concatenation job
    if completed_count == total_count:
        # Check if concatenation job already exists
        existing = await self.db.fetch_one("""
            SELECT job_id
            FROM tts_jobs
            WHERE episode_id = $1
              AND job_type = 'episode_concatenation'
        """, episode_id)

        if existing:
            logger.info("concatenation_job_exists", episode_id=episode_id)
            return

        # Create concatenation job
        await self.db.execute("""
            INSERT INTO tts_jobs (job_type, episode_id, status, submitted_at)
            VALUES ('episode_concatenation', $1, 'pending', NOW())
        """, episode_id)

        logger.info("concatenation_job_created", episode_id=episode_id)
```

### Concatenation Implementation

```python
# tts_service/worker/audio_concatenator.py
from pathlib import Path
import subprocess
from typing import List, Dict
import structlog

logger = structlog.get_logger()

class AudioConcatenator:
    """FFmpeg-based audio concatenation with crossfades"""

    def __init__(self, output_dir: str = "/tmp"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def concatenate(
        self,
        segments: List[Dict],
        output_path: str,
        sample_rate: int = 24000
    ) -> Dict:
        """
        Concatenate audio segments with crossfades.

        Args:
            segments: List of segment dicts with keys:
                - audio_file_path: Path to segment audio file
                - crossfade_duration_ms: Crossfade duration in milliseconds
            output_path: Path to save final concatenated audio
            sample_rate: Target sample rate (default: 24000 Hz)

        Returns:
            Dict with keys:
                - duration_seconds: Total duration of concatenated audio
                - file_size_bytes: Size of output file

        Raises:
            ConcatenationError: If FFmpeg fails
        """
        if not segments:
            raise ValueError("No segments to concatenate")

        logger.info(
            "concatenation_start",
            segment_count=len(segments),
            output_path=output_path
        )

        # Build FFmpeg filter complex for crossfades
        filter_parts = []
        current_input = "[0:a]"

        for i in range(len(segments) - 1):
            crossfade_ms = segments[i].get("crossfade_duration_ms", 0)
            crossfade_sec = crossfade_ms / 1000.0

            if crossfade_sec > 0:
                # Apply crossfade between current and next segment
                next_input = f"[{i+1}:a]"
                output = f"[a{i}]"
                filter_parts.append(
                    f"{current_input}{next_input}acrossfade=d={crossfade_sec}:c1=tri:c2=tri{output}"
                )
                current_input = output
            else:
                # No crossfade, just concat
                next_input = f"[{i+1}:a]"
                output = f"[a{i}]"
                filter_parts.append(
                    f"{current_input}{next_input}concat=n=2:v=0:a=1{output}"
                )
                current_input = output

        # Build FFmpeg command
        input_args = []
        for segment in segments:
            input_args.extend(["-i", segment["audio_file_path"]])

        filter_complex = ";".join(filter_parts)

        cmd = [
            "ffmpeg",
            "-y",  # Overwrite output file
            *input_args,
            "-filter_complex", filter_complex,
            "-ar", str(sample_rate),  # Resample to target rate
            "-ac", "1",  # Mono
            "-c:a", "libmp3lame",  # MP3 codec
            "-b:a", "128k",  # 128 kbps
            output_path
        ]

        # Run FFmpeg
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=300  # 5 minute timeout
            )

            logger.info(
                "concatenation_success",
                output_path=output_path,
                stderr=result.stderr[-500:]  # Last 500 chars of stderr
            )

        except subprocess.CalledProcessError as e:
            logger.error(
                "concatenation_failed",
                error=str(e),
                stderr=e.stderr,
                stdout=e.stdout
            )
            raise ConcatenationError(f"FFmpeg failed: {e.stderr}")

        except subprocess.TimeoutExpired as e:
            logger.error("concatenation_timeout", timeout_seconds=300)
            raise ConcatenationError("FFmpeg timeout after 5 minutes")

        # Get output file metadata
        output_file = Path(output_path)
        file_size = output_file.stat().st_size

        # Get duration using ffprobe
        duration = await self._get_duration(output_path)

        return {
            "duration_seconds": duration,
            "file_size_bytes": file_size
        }

    async def _get_duration(self, audio_path: str) -> float:
        """Get audio duration in seconds using ffprobe"""
        cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            audio_path
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        duration = float(result.stdout.strip())
        return duration
```

### Process Concatenation Job

```python
# tts_service/worker/tts_job_processor.py

async def process_concatenation_job(self, job: dict) -> None:
    """
    Process episode concatenation job.

    Args:
        job: Concatenation job dict
    """
    episode_id = job["episode_id"]
    job_id = job["job_id"]

    logger.info("concatenation_job_start", episode_id=episode_id, job_id=job_id)

    try:
        # Update job status
        await self.db.execute(
            "UPDATE tts_jobs SET status = 'processing', started_at = NOW() WHERE job_id = $1",
            job_id
        )

        # Fetch all segment jobs in order
        segments = await self.db.fetch_all("""
            SELECT
                es.segment_id,
                es.sequence_number,
                tj.audio_file_path,
                es.crossfade_duration_ms
            FROM episode_segments es
            JOIN tts_jobs tj ON tj.segment_id = es.segment_id
            WHERE es.episode_id = $1
              AND tj.status = 'completed'
              AND tj.job_type = 'segment_generation'
            ORDER BY es.sequence_number
        """, episode_id)

        if not segments:
            raise ValueError(f"No completed segments found for episode {episode_id}")

        # Download segment files from storage if needed
        local_paths = []
        for segment in segments:
            storage_uri = segment["audio_file_path"]

            # If using S3/MinIO, download to temp location
            if storage_uri.startswith("s3://") or storage_uri.startswith("minio://"):
                key = storage_uri.split("://", 1)[1].split("/", 1)[1]
                local_path = f"/tmp/segment_{segment['segment_id']}.wav"

                # Download from storage
                await self._download_from_storage(key, local_path)
                local_paths.append(local_path)

            # If local file URI, extract path
            elif storage_uri.startswith("file://"):
                local_path = storage_uri.replace("file://", "")
                local_paths.append(local_path)

            else:
                # Assume it's already a local path
                local_paths.append(storage_uri)

        # Prepare segment list for concatenator
        segment_list = [
            {
                "audio_file_path": path,
                "crossfade_duration_ms": seg["crossfade_duration_ms"] or 0
            }
            for path, seg in zip(local_paths, segments)
        ]

        # Concatenate
        output_path = f"/tmp/episode_{episode_id}_final.mp3"
        concatenator = AudioConcatenator()
        metadata = await concatenator.concatenate(segment_list, output_path)

        # Save to storage
        storage_key = f"episodes/{episode_id}/final.mp3"
        storage_uri = await self.storage.save(output_path, storage_key)

        # Update episode record
        await self.db.execute("""
            UPDATE episodes
            SET
                status = 'completed',
                audio_file_path = $2,
                duration_seconds = $3,
                completed_at = NOW()
            WHERE episode_id = $1
        """, episode_id, storage_uri, metadata["duration_seconds"])

        # Update job record
        await self.db.execute("""
            UPDATE tts_jobs
            SET
                status = 'completed',
                audio_file_path = $2,
                completed_at = NOW()
            WHERE job_id = $1
        """, job_id, storage_uri)

        # Clean up temp files
        Path(output_path).unlink(missing_ok=True)
        for path in local_paths:
            if path.startswith("/tmp/"):
                Path(path).unlink(missing_ok=True)

        logger.info(
            "concatenation_job_complete",
            episode_id=episode_id,
            job_id=job_id,
            duration=metadata["duration_seconds"],
            file_size=metadata["file_size_bytes"]
        )

    except Exception as e:
        logger.error(
            "concatenation_job_failed",
            episode_id=episode_id,
            job_id=job_id,
            error=str(e)
        )

        # Update job as failed
        await self.db.execute("""
            UPDATE tts_jobs
            SET status = 'failed', error_details = $2
            WHERE job_id = $1
        """, job_id, str(e))

        # Update episode as failed
        await self.db.execute("""
            UPDATE episodes
            SET status = 'failed'
            WHERE episode_id = $1
        """, episode_id)

        raise
```

### Worker Main Loop Update

```python
# tts_service/worker/tts_job_worker.py

async def run(self):
    """Main worker loop"""
    while not self.shutdown_flag:
        # Poll for job (supports both types)
        job = await self.poll_for_job()

        if not job:
            await asyncio.sleep(5)
            continue

        # Process based on job type
        if job["job_type"] == "segment_generation":
            await self.process_segment_job(job)
            # Check if episode complete
            await self.check_episode_completion(job)

        elif job["job_type"] == "episode_concatenation":
            await self.process_concatenation_job(job)

        else:
            logger.error("unknown_job_type", job_type=job["job_type"], job_id=job["job_id"])
```

### Backend Workflow (No Changes Required)

```python
# Backend workflow remains unchanged
# Backend creates segment jobs as before:

for segment in episode_segments:
    await db.execute("""
        INSERT INTO tts_jobs (job_type, segment_id, episode_id, script_text, voice_files, num_speakers, status)
        VALUES ('segment_generation', $1, $2, $3, $4, $5, 'pending')
    """, segment.id, episode.id, segment.script, voices, num_speakers)

# TTS service handles concatenation automatically:
# - Worker completes last segment
# - check_episode_completion() creates concatenation job
# - Worker processes concatenation job
# - Episode status updated to 'completed'

# Backend just queries episode status:
episode = await db.fetch_one("SELECT * FROM episodes WHERE episode_id = $1", episode_id)
# episode.status == 'completed'
# episode.audio_file_path == 's3://bucket/episodes/123/final.mp3'
```

### Testing Requirements

**Unit Tests** (12 tests):
1. `test_check_episode_completion_not_ready()` - Some segments pending
2. `test_check_episode_completion_creates_concat_job()` - All segments complete
3. `test_check_episode_completion_skips_if_exists()` - Concat job already exists
4. `test_audio_concatenator_two_segments()` - Basic concatenation
5. `test_audio_concatenator_with_crossfades()` - Apply crossfades
6. `test_audio_concatenator_no_crossfades()` - No crossfades
7. `test_process_concatenation_job_success()` - Full concatenation workflow
8. `test_process_concatenation_job_downloads_from_s3()` - Download segments
9. `test_process_concatenation_job_updates_episode()` - Episode status updated
10. `test_process_concatenation_job_failure()` - Handle FFmpeg failure
11. `test_worker_processes_segment_job()` - Segment job type
12. `test_worker_processes_concatenation_job()` - Concatenation job type

**Integration Tests** (3 tests):
1. `test_full_episode_generation_workflow()` - Create segments → auto-concat → episode complete
2. `test_concatenation_with_real_audio_files()` - Real FFmpeg execution
3. `test_storage_integration_with_concatenation()` - MinIO storage with concat

---

## Voice Database Storage

### Requirements

**Goals**:
1. Store voice samples in database (BYTEA column) instead of filesystem
2. Admin API for uploading voice samples
3. TTS service loads voices from database on startup
4. Support voice seeding from JSON metadata + WAV files
5. Admin-only voice management (no user uploads in Phase 1)

**Use Cases**:
- **Admin Upload**: Upload new voice via API, immediately available
- **Voice Seeding**: Seed voices from directory structure on deployment
- **TTS Service**: Load voices from database instead of /voices/ directory

### Database Schema Changes

```sql
-- Add voice storage to casters table
ALTER TABLE casters ADD COLUMN voice_sample BYTEA;
ALTER TABLE casters ADD COLUMN voice_sample_content_type VARCHAR(50);

-- Add helper columns
ALTER TABLE casters ADD COLUMN has_voice_sample BOOLEAN GENERATED ALWAYS AS (voice_sample IS NOT NULL) STORED;

-- Update existing voice_filename to be nullable (will be populated from DB)
ALTER TABLE casters ALTER COLUMN voice_filename DROP NOT NULL;
```

### Admin Upload API

```python
# backend/app/api/v1/admin/voices.py
from fastapi import APIRouter, UploadFile, HTTPException, Depends
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.auth.dependencies import require_admin
import structlog

router = APIRouter(prefix="/admin/voices", tags=["admin-voices"])
logger = structlog.get_logger()

@router.post("/casters/{caster_id}/voice")
async def upload_voice_sample(
    caster_id: int,
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Upload voice sample for caster (admin only).

    Args:
        caster_id: Caster ID
        file: Audio file (WAV, MP3, OGG)

    Returns:
        Success message with file metadata

    Raises:
        400: Invalid file format or size
        404: Caster not found
    """
    # Validate content type
    allowed_types = ["audio/wav", "audio/mpeg", "audio/ogg", "audio/x-wav"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid audio format. Allowed: {', '.join(allowed_types)}"
        )

    # Read file content
    file_content = await file.read()
    file_size = len(file_content)

    # Validate size (max 10MB)
    max_size = 10 * 1024 * 1024
    if file_size > max_size:
        raise HTTPException(
            status_code=400,
            detail=f"File too large (max 10MB). Got {file_size / 1024 / 1024:.1f}MB"
        )

    # Validate duration (3-10 seconds recommended)
    duration = await _get_audio_duration(file_content)
    if duration < 1:
        raise HTTPException(status_code=400, detail="Audio too short (min 1 second)")
    if duration > 30:
        logger.warning("voice_duration_long", caster_id=caster_id, duration=duration)

    # Check caster exists
    result = await db.execute(
        "SELECT caster_id, caster_name FROM casters WHERE caster_id = $1",
        caster_id
    )
    caster = result.fetchone()
    if not caster:
        raise HTTPException(status_code=404, detail="Caster not found")

    # Update caster with voice sample
    await db.execute("""
        UPDATE casters
        SET
            voice_sample = $2,
            voice_sample_content_type = $3,
            updated_at = NOW()
        WHERE caster_id = $1
    """, caster_id, file_content, file.content_type)

    await db.commit()

    logger.info(
        "voice_sample_uploaded",
        caster_id=caster_id,
        caster_name=caster["caster_name"],
        file_size=file_size,
        duration=duration,
        content_type=file.content_type
    )

    return {
        "status": "uploaded",
        "caster_id": caster_id,
        "file_size_bytes": file_size,
        "duration_seconds": duration,
        "content_type": file.content_type
    }


@router.get("/casters/{caster_id}/voice")
async def download_voice_sample(
    caster_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)
):
    """
    Download voice sample for caster (admin only).

    Args:
        caster_id: Caster ID

    Returns:
        Audio file

    Raises:
        404: Caster not found or no voice sample
    """
    result = await db.execute("""
        SELECT voice_sample, voice_sample_content_type
        FROM casters
        WHERE caster_id = $1
    """, caster_id)
    row = result.fetchone()

    if not row or not row["voice_sample"]:
        raise HTTPException(status_code=404, detail="Voice sample not found")

    return Response(
        content=row["voice_sample"],
        media_type=row["voice_sample_content_type"]
    )


async def _get_audio_duration(audio_bytes: bytes) -> float:
    """Get audio duration in seconds using ffprobe"""
    import tempfile
    import subprocess
    from pathlib import Path

    # Write to temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        # Run ffprobe
        cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            tmp_path
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        duration = float(result.stdout.strip())
        return duration

    finally:
        Path(tmp_path).unlink(missing_ok=True)
```

### Voice Seeding Script

```python
# scripts/seed_voices.py
"""
Seed voice samples from directory to database.

Usage:
    python scripts/seed_voices.py --voices-dir /path/to/voices

Directory structure:
    voices/
      ├── alex_thompson.wav
      ├── alex_thompson.json  (metadata)
      ├── sarah_johnson.wav
      └── sarah_johnson.json
"""
import asyncio
import json
from pathlib import Path
import click
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import text

@click.command()
@click.option('--voices-dir', required=True, type=click.Path(exists=True), help='Directory containing voice files')
@click.option('--database-url', envvar='DATABASE_URL', required=True, help='Database URL')
async def seed_voices(voices_dir: str, database_url: str):
    """Seed voice samples from directory to database"""
    voices_path = Path(voices_dir)
    engine = create_async_engine(database_url)

    # Find all WAV/MP3 files
    voice_files = list(voices_path.glob("*.wav")) + list(voices_path.glob("*.mp3"))

    click.echo(f"Found {len(voice_files)} voice files")

    async with AsyncSession(engine) as session:
        for voice_file in voice_files:
            # Load metadata
            metadata_file = voice_file.with_suffix('.json')
            if not metadata_file.exists():
                click.echo(f"⚠️  Skipping {voice_file.name} (no metadata file)", err=True)
                continue

            metadata = json.loads(metadata_file.read_text())

            # Read audio data
            voice_data = voice_file.read_bytes()
            content_type = "audio/wav" if voice_file.suffix == ".wav" else "audio/mpeg"

            # Check if caster exists by name
            result = await session.execute(
                text("SELECT caster_id FROM casters WHERE caster_name = :name"),
                {"name": metadata["name"]}
            )
            caster = result.fetchone()

            if caster:
                # Update existing caster
                await session.execute(
                    text("""
                        UPDATE casters
                        SET
                            voice_sample = :sample,
                            voice_sample_content_type = :content_type,
                            voice_filename = :filename
                        WHERE caster_id = :caster_id
                    """),
                    {
                        "sample": voice_data,
                        "content_type": content_type,
                        "filename": voice_file.stem,
                        "caster_id": caster["caster_id"]
                    }
                )
                click.echo(f"✅ Updated: {metadata['name']} ({voice_file.name})")
            else:
                click.echo(f"⚠️  Caster not found: {metadata['name']}", err=True)

        await session.commit()

    click.echo(f"\n🎉 Seeded {len(voice_files)} voices successfully!")


if __name__ == "__main__":
    asyncio.run(seed_voices())
```

### Voice Metadata Format

```json
// alex_thompson.json
{
  "name": "Alex Thompson",
  "bio": "Technology journalist with 15 years experience",
  "personality": "Professional, analytical, enthusiastic",
  "expertise": ["AI", "software development", "tech industry"],
  "language": "en"
}
```

### TTS Service Voice Loading

```python
# tts_service/core/vibevoice_client.py
import tempfile
from pathlib import Path
import structlog

logger = structlog.get_logger()

class VibeVoiceClient:
    """VibeVoice TTS client with database-backed voice loading"""

    def __init__(self, models_dir: str, db_connection):
        self.models_dir = Path(models_dir)
        self.db = db_connection
        self.voices_cache_dir = Path(tempfile.gettempdir()) / "tts_voices"
        self.voices_cache_dir.mkdir(parents=True, exist_ok=True)
        self.available_voices = {}

    async def initialize(self):
        """Initialize VibeVoice and load voices from database"""
        logger.info("vibevoice_init_start", models_dir=str(self.models_dir))

        # Load VibeVoice model
        from vibevoice_src.modular.modeling_vibevoice_inference import VibeVoiceInference
        self.model = VibeVoiceInference(model_path=str(self.models_dir))

        # Load voices from database
        await self._load_voices_from_db()

        logger.info(
            "vibevoice_init_complete",
            voice_count=len(self.available_voices),
            voices=list(self.available_voices.keys())
        )

    async def _load_voices_from_db(self):
        """Load voice samples from database to temp cache"""
        # Query all casters with voice samples
        result = await self.db.fetch_all("""
            SELECT
                caster_id,
                caster_name,
                voice_filename,
                voice_sample,
                voice_sample_content_type
            FROM casters
            WHERE voice_sample IS NOT NULL
        """)

        logger.info("loading_voices_from_db", count=len(result))

        for row in result:
            voice_name = row["voice_filename"] or f"voice_{row['caster_id']}"
            voice_data = row["voice_sample"]
            content_type = row["voice_sample_content_type"]

            # Determine file extension
            if content_type == "audio/wav" or content_type == "audio/x-wav":
                ext = ".wav"
            elif content_type == "audio/mpeg":
                ext = ".mp3"
            elif content_type == "audio/ogg":
                ext = ".ogg"
            else:
                ext = ".wav"  # Default

            # Write to temp cache
            cache_path = self.voices_cache_dir / f"{voice_name}{ext}"
            cache_path.write_bytes(voice_data)

            self.available_voices[voice_name] = str(cache_path)

            logger.debug(
                "voice_loaded",
                voice_name=voice_name,
                caster_id=row["caster_id"],
                caster_name=row["caster_name"],
                size=len(voice_data)
            )

    async def reload_voices(self):
        """Reload voices from database without full restart"""
        logger.info("reloading_voices")
        await self._load_voices_from_db()

    async def generate(
        self,
        script: str,
        voice_files: list[str],
        num_speakers: int,
        output_dir: str = "/tmp",
        **kwargs
    ):
        """Generate audio using cached voice files"""
        # Resolve voice names to cache paths
        voice_paths = []
        for voice_name in voice_files:
            if voice_name not in self.available_voices:
                raise ValueError(f"Voice not found: {voice_name}")
            voice_paths.append(self.available_voices[voice_name])

        # Call VibeVoice with cached paths
        # ... (existing generation logic)
```

### Testing Requirements

**Unit Tests** (8 tests):
1. `test_upload_voice_sample_success()` - Valid upload
2. `test_upload_voice_sample_invalid_format()` - Reject invalid format
3. `test_upload_voice_sample_too_large()` - Reject >10MB
4. `test_upload_voice_sample_caster_not_found()` - 404 error
5. `test_download_voice_sample_success()` - Download voice
6. `test_download_voice_sample_not_found()` - 404 error
7. `test_vibevoice_loads_voices_from_db()` - DB voice loading
8. `test_vibevoice_reload_voices()` - Hot reload

**Integration Tests** (2 tests):
1. `test_seed_voices_from_directory()` - Seeding script
2. `test_full_workflow_upload_to_generation()` - Upload → TTS generation

---

## Testing Tool (CLI)

### Requirements

**Goals**:
1. Standalone CLI script for instant TTS testing
2. No database dependency (direct VibeVoice usage)
3. Interactive and file-based modes
4. <30 second feedback loop for TTS changes

**Use Cases**:
- **Quick Test**: Test script text with one command
- **Interactive Mode**: Iterate on scripts without restarting
- **Voice Testing**: Test new voice samples before uploading

### Implementation

```python
# scripts/test_tts.py
"""
Quick TTS testing tool - no episode creation needed!

Usage:
    python scripts/test_tts.py "Speaker 0: Hello world!"
    python scripts/test_tts.py --script test_script.txt --voices alex,sarah
    python scripts/test_tts.py --interactive
"""
import asyncio
import sys
from pathlib import Path
import click
from tts_service.core.vibevoice_client import VibeVoiceClient
from tts_service.config.settings import get_settings

settings = get_settings()


@click.command()
@click.argument('text', required=False)
@click.option('--script', type=click.Path(exists=True), help='Load script from file')
@click.option('--voices', default='alex', help='Comma-separated voice names')
@click.option('--output', default='test_output.wav', help='Output filename')
@click.option('--play', is_flag=True, help='Play audio after generation')
@click.option('--interactive', is_flag=True, help='Interactive mode')
def test_tts(text, script, voices, output, play, interactive):
    """Quick TTS testing - no database needed!"""
    asyncio.run(_run_test(text, script, voices, output, play, interactive))


async def _run_test(text, script, voices, output, play, interactive):
    # Initialize VibeVoice (without DB)
    click.echo("🚀 Loading VibeVoice...")

    # Create minimal VibeVoiceClient without DB
    vibevoice = SimpleVibeVoiceClient(
        models_dir=settings.MODELS_DIR,
        voices_dir=settings.VOICES_DIR
    )
    await vibevoice.initialize()

    click.echo(f"✅ Model loaded. Available voices: {', '.join(vibevoice.available_voices)}")

    if interactive:
        # Interactive mode
        await _interactive_mode(vibevoice, voices, output, play)
    else:
        # Single generation mode
        # Load script
        if script:
            text = Path(script).read_text()
        elif not text:
            click.echo("❌ Provide text or --script file", err=True)
            sys.exit(1)

        voice_list = voices.split(',')
        await _generate_and_save(vibevoice, text, voice_list, output, play)


async def _interactive_mode(vibevoice, default_voices, default_output, play):
    """Interactive mode - iterate on scripts"""
    while True:
        text = click.prompt("\n📝 Enter script (or 'quit')")
        if text.lower() == 'quit':
            break

        voices_input = click.prompt("🎤 Voice files (comma-separated)", default=default_voices)
        output = click.prompt("💾 Output file", default=default_output)

        voice_list = voices_input.split(',')
        await _generate_and_save(vibevoice, text, voice_list, output, play)


async def _generate_and_save(vibevoice, text, voice_list, output, play):
    """Generate audio and save to file"""
    click.echo(f"\n🎙️ Generating audio with {len(voice_list)} speakers...")

    try:
        start_time = asyncio.get_event_loop().time()

        audio_path, metadata = await vibevoice.generate(
            script=text,
            voice_files=voice_list,
            num_speakers=len(voice_list),
            output_dir="."
        )

        duration = asyncio.get_event_loop().time() - start_time

        # Copy to output location
        import shutil
        shutil.copy(audio_path, output)
        Path(audio_path).unlink()  # Clean up temp file

        click.echo(f"✅ Audio generated!")
        click.echo(f"   Duration: {metadata['duration']:.2f}s")
        click.echo(f"   Generation time: {duration:.1f}s")
        click.echo(f"   Output: {output}")

        if play:
            click.echo("🔊 Playing audio...")
            import subprocess
            player = "afplay" if sys.platform == "darwin" else "aplay"
            subprocess.run([player, output], check=False)

    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)


class SimpleVibeVoiceClient:
    """Simplified VibeVoice client for testing (no DB dependency)"""

    def __init__(self, models_dir: str, voices_dir: str):
        self.models_dir = Path(models_dir)
        self.voices_dir = Path(voices_dir)
        self.available_voices = []

    async def initialize(self):
        """Load model and scan voices directory"""
        # Load VibeVoice model
        from vibevoice_src.modular.modeling_vibevoice_inference import VibeVoiceInference
        self.model = VibeVoiceInference(model_path=str(self.models_dir))

        # Scan voices directory
        voice_files = list(self.voices_dir.glob("*.wav")) + list(self.voices_dir.glob("*.mp3"))
        self.available_voices = [f.stem for f in voice_files]

    async def generate(
        self,
        script: str,
        voice_files: list[str],
        num_speakers: int,
        output_dir: str = "."
    ):
        """Generate audio (same interface as real VibeVoiceClient)"""
        import uuid

        # Resolve voice paths
        voice_paths = []
        for voice_name in voice_files:
            voice_path = self.voices_dir / f"{voice_name}.wav"
            if not voice_path.exists():
                voice_path = self.voices_dir / f"{voice_name}.mp3"
            if not voice_path.exists():
                raise ValueError(f"Voice not found: {voice_name}")
            voice_paths.append(str(voice_path))

        # Generate audio
        output_path = Path(output_dir) / f"tts_{uuid.uuid4()}.wav"

        # Call VibeVoice
        self.model.generate(
            script=script,
            voice_paths=voice_paths,
            num_speakers=num_speakers,
            output_path=str(output_path)
        )

        # Get duration
        import subprocess
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(output_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        duration = float(result.stdout.strip())

        return str(output_path), {"duration": duration}


if __name__ == "__main__":
    test_tts()
```

### Usage Examples

```bash
# Quick single test
python scripts/test_tts.py "Speaker 0: Testing one two three."

# Test with specific voices
python scripts/test_tts.py \
  "Speaker 0: Hello! Speaker 1: Hi there!" \
  --voices alex,sarah \
  --output test_dialog.wav

# Load script from file
python scripts/test_tts.py \
  --script my_test_script.txt \
  --voices alex \
  --play

# Interactive mode
python scripts/test_tts.py --interactive
# Enter script: Speaker 0: First test!
# Voice files: alex
# Output file: test1.wav
# [Audio generated]
# Enter script: Speaker 0: Second test!
# ...
```

### Docker Usage

```bash
# Run in TTS service container
docker-compose run --rm tts-worker \
  python scripts/test_tts.py "Speaker 0: Testing from Docker"
```

### Testing Requirements

**Unit Tests** (3 tests):
1. `test_cli_single_generation()` - Single script generation
2. `test_cli_file_input()` - Load script from file
3. `test_simple_vibevoice_client_initialize()` - Verify voice scanning

**Integration Tests** (2 tests):
1. `test_cli_full_workflow()` - End-to-end generation
2. `test_cli_docker_execution()` - Run in container

---

## Database Migration Specification

### Migration File

```python
# alembic/versions/2025_11_08_ddf007_tts_phase1.py
"""DD-F007 TTS Phase 1: Core Architecture

- Fix dual model loading bug (schema docs only)
- Add job_type to tts_jobs
- Add episode_id to tts_jobs
- Make segment_id nullable
- Add voice storage to casters
- Add constraints

Revision ID: ddf007_phase1
Revises: <previous_revision>
Create Date: 2025-11-08
"""
from alembic import op
import sqlalchemy as sa

revision = 'ddf007_phase1'
down_revision = '<previous_revision>'  # Update with actual previous revision


def upgrade():
    """Apply Phase 1 schema changes"""

    # ===============================================
    # tts_jobs table modifications
    # ===============================================

    # Add job_type column
    op.add_column('tts_jobs', sa.Column('job_type', sa.String(50), nullable=False, server_default='segment_generation'))

    # Add episode_id column
    op.add_column('tts_jobs', sa.Column('episode_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_tts_jobs_episode', 'tts_jobs', 'episodes', ['episode_id'], ['episode_id'])

    # Make segment_id nullable
    op.alter_column('tts_jobs', 'segment_id', existing_type=sa.Integer(), nullable=True)

    # Add constraint: either segment_id OR episode_id required
    op.create_check_constraint(
        'check_job_references',
        'tts_jobs',
        """
        (job_type = 'segment_generation' AND segment_id IS NOT NULL) OR
        (job_type = 'episode_concatenation' AND episode_id IS NOT NULL AND segment_id IS NULL)
        """
    )

    # Add index for episode completion checks
    op.create_index(
        'idx_tts_jobs_episode_status',
        'tts_jobs',
        ['episode_id', 'status'],
        postgresql_where=sa.text("job_type = 'segment_generation'")
    )

    # ===============================================
    # casters table modifications
    # ===============================================

    # Add voice storage columns
    op.add_column('casters', sa.Column('voice_sample', sa.LargeBinary(), nullable=True))
    op.add_column('casters', sa.Column('voice_sample_content_type', sa.String(50), nullable=True))

    # Add generated column for has_voice_sample
    op.execute("""
        ALTER TABLE casters
        ADD COLUMN has_voice_sample BOOLEAN GENERATED ALWAYS AS (voice_sample IS NOT NULL) STORED
    """)

    # Make voice_filename nullable (will be populated from DB)
    op.alter_column('casters', 'voice_filename', existing_type=sa.String(200), nullable=True)


def downgrade():
    """Rollback Phase 1 schema changes"""

    # casters table rollback
    op.drop_column('casters', 'has_voice_sample')
    op.drop_column('casters', 'voice_sample_content_type')
    op.drop_column('casters', 'voice_sample')
    op.alter_column('casters', 'voice_filename', existing_type=sa.String(200), nullable=False)

    # tts_jobs table rollback
    op.drop_index('idx_tts_jobs_episode_status', 'tts_jobs')
    op.drop_constraint('check_job_references', 'tts_jobs')
    op.alter_column('tts_jobs', 'segment_id', existing_type=sa.Integer(), nullable=False)
    op.drop_constraint('fk_tts_jobs_episode', 'tts_jobs')
    op.drop_column('tts_jobs', 'episode_id')
    op.drop_column('tts_jobs', 'job_type')
```

### Migration Execution

```bash
# Generate migration
alembic revision -m "DD-F007 TTS Phase 1"

# Review generated migration
cat alembic/versions/2025_11_08_ddf007_tts_phase1.py

# Apply migration
alembic upgrade head

# Verify schema
psql $DATABASE_URL -c "\d tts_jobs"
psql $DATABASE_URL -c "\d casters"

# Rollback if needed
alembic downgrade -1
```

### Data Migration (Optional)

If there are existing casters with voice files in filesystem:

```python
# scripts/migrate_voice_files_to_db.py
"""Migrate existing voice files from filesystem to database"""
import asyncio
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
import click

@click.command()
@click.option('--voices-dir', required=True, type=click.Path(exists=True))
@click.option('--database-url', envvar='DATABASE_URL', required=True)
async def migrate_voices(voices_dir: str, database_url: str):
    """Migrate voice files to database"""
    voices_path = Path(voices_dir)
    engine = create_async_engine(database_url)

    async with AsyncSession(engine) as session:
        # Get all casters with voice_filename
        result = await session.execute("""
            SELECT caster_id, voice_filename
            FROM casters
            WHERE voice_filename IS NOT NULL
              AND voice_sample IS NULL
        """)
        casters = result.fetchall()

        click.echo(f"Found {len(casters)} casters to migrate")

        for caster in casters:
            voice_file = voices_path / f"{caster['voice_filename']}.wav"
            if not voice_file.exists():
                click.echo(f"⚠️  Voice file not found: {voice_file}")
                continue

            # Read file
            voice_data = voice_file.read_bytes()

            # Update caster
            await session.execute("""
                UPDATE casters
                SET
                    voice_sample = :data,
                    voice_sample_content_type = 'audio/wav'
                WHERE caster_id = :id
            """, {"data": voice_data, "id": caster["caster_id"]})

            click.echo(f"✅ Migrated: {caster['voice_filename']}")

        await session.commit()

    click.echo("🎉 Migration complete!")


if __name__ == "__main__":
    asyncio.run(migrate_voices())
```

---

## Testing Requirements

### Unit Tests (35 tests)

**Dual Model Loading Fix** (5 tests):
- test_api_server_startup_no_model_loading()
- test_deprecated_generate_endpoint_returns_410()
- test_deprecated_multi_speaker_endpoint_returns_410()
- test_job_creation_still_works()
- test_job_retrieval_still_works()

**Storage Abstraction** (10 tests):
- test_local_storage_save()
- test_local_storage_get_download_url()
- test_local_storage_get_streaming_url()
- test_local_storage_exists()
- test_local_storage_delete()
- test_s3_storage_save()
- test_s3_storage_get_download_url()
- test_s3_storage_exists()
- test_storage_factory_local()
- test_storage_factory_s3()

**Job Types** (12 tests):
- test_check_episode_completion_not_ready()
- test_check_episode_completion_creates_concat_job()
- test_check_episode_completion_skips_if_exists()
- test_audio_concatenator_two_segments()
- test_audio_concatenator_with_crossfades()
- test_audio_concatenator_no_crossfades()
- test_process_concatenation_job_success()
- test_process_concatenation_job_downloads_from_s3()
- test_process_concatenation_job_updates_episode()
- test_process_concatenation_job_failure()
- test_worker_processes_segment_job()
- test_worker_processes_concatenation_job()

**Voice Storage** (8 tests):
- test_upload_voice_sample_success()
- test_upload_voice_sample_invalid_format()
- test_upload_voice_sample_too_large()
- test_upload_voice_sample_caster_not_found()
- test_download_voice_sample_success()
- test_download_voice_sample_not_found()
- test_vibevoice_loads_voices_from_db()
- test_vibevoice_reload_voices()

### Integration Tests (10 tests)

**Bug Fix** (2 tests):
- test_worker_can_process_jobs_after_api_fix()
- test_gpu_memory_usage_reduced() (requires GPU)

**Storage** (3 tests):
- test_tts_job_processor_saves_to_local_storage()
- test_backend_downloads_from_local_storage()
- test_backend_streams_from_local_storage()

**Concatenation** (3 tests):
- test_full_episode_generation_workflow()
- test_concatenation_with_real_audio_files()
- test_storage_integration_with_concatenation()

**Voice Management** (2 tests):
- test_seed_voices_from_directory()
- test_full_workflow_upload_to_generation()

### Testing Commands

```bash
# Run all Phase 1 unit tests
pytest tests/unit/tts_service/test_phase1_*.py -v

# Run all Phase 1 integration tests
pytest tests/integration/tts_service/test_phase1_*.py -v

# Run with coverage
pytest tests/unit/tts_service/ tests/integration/tts_service/ \
  --cov=tts_service \
  --cov-report=html \
  --cov-report=term-missing

# Expected coverage: 80%+
# Expected tests: 45+ passing
```

---

## Implementation Checklist

### Week 1: Critical Fixes & Storage

**Day 1-2: Dual Model Loading Fix**
- [ ] Remove VibeVoiceClient initialization from api_server.py
- [ ] Mark deprecated endpoints with HTTP 410
- [ ] Update docker-compose.yml comments
- [ ] Write 5 unit tests
- [ ] Write 1 integration test (GPU memory check)
- [ ] Verify VRAM usage reduced to 7GB

**Day 3-4: Storage Abstraction**
- [ ] Implement StorageService interface
- [ ] Implement LocalStorage
- [ ] Implement S3Storage (MinIO-compatible)
- [ ] Implement StorageFactory
- [ ] Update Settings with storage config
- [ ] Write 10 unit tests
- [ ] Write 3 integration tests

**Day 5: Backend Integration**
- [ ] Implement /audio/download/{key} endpoint
- [ ] Implement /audio/stream/{key} endpoint
- [ ] Test with local storage
- [ ] Test with MinIO (docker-compose setup)

### Week 2: Job Types & Voices

**Day 1-2: Job Type Architecture**
- [ ] Create database migration
- [ ] Implement check_episode_completion()
- [ ] Implement AudioConcatenator class
- [ ] Implement process_concatenation_job()
- [ ] Update worker main loop
- [ ] Write 12 unit tests
- [ ] Write 3 integration tests

**Day 3-4: Voice Database Storage**
- [ ] Update database migration (voice columns)
- [ ] Implement admin upload API
- [ ] Implement admin download API
- [ ] Update VibeVoiceClient to load from DB
- [ ] Write voice seeding script
- [ ] Write 8 unit tests
- [ ] Write 2 integration tests

**Day 5: Testing Tool & Documentation**
- [ ] Create scripts/test_tts.py
- [ ] Implement interactive mode
- [ ] Test with Docker
- [ ] Update docs/db_datamodel.md
- [ ] Update CLAUDE.md

### Final Steps

**Testing & Validation**
- [ ] Run full test suite (45+ tests)
- [ ] Verify 80%+ code coverage
- [ ] Test on RTX 5090 with 4 workers
- [ ] Load test concatenation workflow
- [ ] Verify MinIO storage works

**Documentation**
- [ ] Update README with Phase 1 completion
- [ ] Document storage configuration
- [ ] Document voice management workflow
- [ ] Create deployment guide

---

## Acceptance Criteria

### Functional Requirements

**✅ Dual Model Loading Fixed**:
- API server starts without GPU memory allocation
- Worker uses 7GB VRAM only
- Can run 4 workers on RTX 5090 (28GB total)
- Deprecated endpoints return HTTP 410
- Job submission and processing still works

**✅ Storage Abstraction Works**:
- Local storage saves files to /output
- MinIO storage uploads to bucket
- Backend can download and stream files
- Environment variable switches storage type
- No code changes required for deployment

**✅ Concatenation Pipeline Complete**:
- Segment jobs processed as before
- Last segment completion triggers concat job
- Concat job downloads all segments
- FFmpeg applies crossfades correctly
- Final episode audio saved to storage
- Episode status updated to 'completed'
- Backend receives no breaking changes

**✅ Voice Management Functional**:
- Admin can upload voice samples via API
- Voices stored in database BYTEA
- TTS service loads voices from DB
- Voice seeding script works
- No worker restarts needed for new voices

**✅ Testing Tool Available**:
- CLI script generates audio in <30 seconds
- Interactive mode works
- File input mode works
- Can run in Docker container

### Technical Requirements

**✅ Database Schema**:
- Migration applies cleanly
- Constraints prevent invalid data
- Indexes optimize queries
- Rollback works correctly

**✅ Test Coverage**:
- 45+ tests passing
- 80%+ code coverage
- Unit and integration tests
- Edge cases covered

**✅ Code Quality**:
- Type hints on all functions
- Docstrings on public methods
- No TODO comments
- Linting passes (ruff, black, mypy)

**✅ Observability**:
- Structured logging throughout
- Key metrics logged (VRAM, duration, file size)
- Errors logged with context

**✅ Documentation**:
- db_datamodel.md updated
- CLAUDE.md updated
- API endpoints documented
- Deployment guide created

---

## References

### Design Documents
- `docs/design/DD-F007-TTS-Phase1-Core-Architecture.md` (this document)
- `docs/design/DD-F007-TTS-Phase2-Quality-Operations.md` (next phase)
- `docs/design/DD-F007-TTS-Phase3-Provider-Extensibility.md` (future)

### Database Documentation
- `docs/db_datamodel.md` - Complete schema reference (tables: tts_jobs, casters, episodes, episode_segments)

### Related Features
- DD-16: TTS Service Async Job Architecture (predecessor)
- DD-14: Original TTS Service Design

### Implementation Prompts
- `docs/prompts/DD-F007-TTS-Implementation.md`
- `docs/prompts/DD-F007-TTS-CodeReview.md`

### External Dependencies
- VibeVoice TTS Engine: https://github.com/Betalabs/VibeVoice
- FFmpeg: https://ffmpeg.org/
- MinIO: https://min.io/
- aioboto3: S3 async client

---

**Document Version**: 1.0
**Last Updated**: 2025-11-08
**Status**: Ready for Implementation
**Estimated Effort**: 80 hours (1-2 weeks)
