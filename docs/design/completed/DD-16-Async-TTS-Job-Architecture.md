# Design Document: Async TTS Job Architecture

**Document ID**: `DD-16-Async-TTS-Job-Architecture`
**Task/Issue ID**: `0.6` (Foundation Improvement)
**Author**: Claude AI (Root Cause Analyst)
**Created**: 2025-10-30
**Last Updated**: 2025-10-30
**Status**: `DRAFT`

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-10-30 | Claude AI | Initial draft based on TTS service analysis |

---

## Table of Contents

1. [Overview and Context](#1-overview-and-context)
2. [Goals and Success Criteria](#2-goals-and-success-criteria)
3. [Database Schema Validation](#3-database-schema-validation)
4. [Test-First Design (TDD)](#4-test-first-design-tdd)
5. [Detailed Implementation Design](#5-detailed-implementation-design)
6. [Interface/API Changes](#6-interfaceapi-changes)
7. [Data Structure Changes](#7-data-structure-changes)
8. [Observability & Monitoring](#8-observability--monitoring)
9. [AI Development Considerations](#9-ai-development-considerations)
10. [Dependencies and Impact](#10-dependencies-and-impact)
11. [Risk Assessment](#11-risk-assessment)
12. [Testing Plan](#12-testing-plan)
13. [Alternatives Considered](#13-alternatives-considered)
14. [Living Documentation Updates](#14-living-documentation-updates)
15. [Implementation Checklist](#15-implementation-checklist)

---

## 1. Overview and Context

### 1.1 Feature Summary

**Brief Description**:
> Refactor TTS service from synchronous HTTP request-response pattern to asynchronous job-based architecture with shared storage for generated audio files.

### 1.2 Problem Statement

**Current Architecture Issues**:

The current TTS service design uses a **synchronous HTTP pattern** where:
1. Worker sends segment text + voice config via POST request
2. Worker keeps HTTP connection open (timeout: 300 seconds = 5 minutes)
3. TTS service generates audio (can take 30-90 seconds per segment)
4. TTS service returns audio data as binary in HTTP response body
5. Worker receives audio bytes and stores to MinIO/local storage

**Problems**:

1. **Long-Running Connections**: HTTP connections stay open for 30-90 seconds per segment, tying up worker resources
2. **Connection Failures**: Network issues during generation result in lost work (TTS must restart)
3. **No Progress Updates**: Worker has no visibility into TTS progress (0% or 100% only)
4. **Resource Inefficiency**: Worker can't process other tasks while waiting for TTS response
5. **Large HTTP Payloads**: Sending multi-MB audio files over HTTP is inefficient
6. **Poor Error Recovery**: Connection timeout means full re-generation, wasting GPU time
7. **Scaling Limitations**: Can't queue TTS jobs when TTS service is overloaded

**Real-World Impact**:
- Episode 123 generation failed due to network issues during TTS (see `docs/NETWORK_ISOLATION_FIX.md`)
- Current architecture couples worker availability to TTS latency
- Cannot implement TTS job prioritization or queuing
- Difficult to support multiple TTS workers in future

### 1.3 Task Reference

- **Phase**: Phase 0 - Foundation & Infrastructure
- **Task ID**: `0.6`
- **Related Tasks**:
  - `0.5` - Observability System (DD-13) - provides monitoring framework
  - `2.1` - Audio Generation (uses this architecture)
- **Roadmap Location**: `docs/project_roadmap.md` - Phase 0, Infrastructure improvements

### 1.4 User Impact

**Who benefits and how?**

- **Development Team**: Easier debugging, better error recovery, clearer architecture
- **System Reliability**: Fewer failed episodes due to network issues
- **Future Scalability**: Foundation for horizontal TTS scaling, job prioritization
- **Cost Efficiency**: No wasted GPU time re-generating audio after connection failures

---

## 2. Goals and Success Criteria

### 2.1 Primary Goals

1. ✅ **Async Job Pattern**: Worker submits TTS job, polls for completion (not blocking connection)
2. ✅ **Shared Storage**: TTS writes audio to shared MinIO/local storage, worker retrieves file path
3. ✅ **Progress Tracking**: TTS jobs have status tracking (pending → processing → completed → failed)
4. ✅ **Error Recovery**: Failed jobs can be retried without re-submitting work
5. ✅ **Resource Decoupling**: Worker can process other segments while waiting for TTS
6. ✅ **Observability**: Full job lifecycle logging with DD-13 observability patterns

### 2.2 Success Metrics

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Connection Duration | <1 second per job submission | HTTP request timing logs |
| Worker Resource Efficiency | Can process 3+ segments concurrently | Worker utilization metrics |
| Error Recovery Rate | 100% of network errors don't lose work | Error logs analysis |
| TTS Job Completion Rate | ≥99% jobs complete successfully | Job status tracking |
| Test Coverage | ≥80% | pytest --cov |

### 2.3 Acceptance Criteria

- [ ] Worker can submit TTS job and receive job_id immediately (<1s response)
- [ ] Worker can poll job status without blocking
- [ ] TTS service writes completed audio to shared storage (MinIO or /output)
- [ ] Worker retrieves audio file path from completed job
- [ ] Network interruptions during generation don't cause work loss
- [ ] Job status tracked in database (tts_jobs table)
- [ ] Full observability with DD-13 structured logging patterns
- [ ] API endpoints updated (`POST /generate` becomes async, add `GET /jobs/{job_id}`)
- [ ] Integration tests validate end-to-end async flow
- [ ] Documentation updated (CLAUDE.md, api-design.md, architecture.md)

---

## 3. Database Schema Validation

### 3.1 Schema Reference

**Primary Documentation**: `docs/db_datamodel.md`

**New Table Required**: `tts_jobs`

### 3.2 Schema Validation Checklist

**Before Implementation**:
- [ ] Review `docs/db_datamodel.md` for existing tables
- [ ] Verify no conflicts with existing tables
- [ ] Check if tts_jobs table exists (it doesn't - needs creation)
- [ ] Confirm episode_segments has necessary foreign key capabilities
- [ ] Validate storage_path columns can hold S3/local URIs

**Schema Design**:
```sql
-- New table: tts_jobs
CREATE TABLE tts_jobs (
    job_id SERIAL PRIMARY KEY,
    segment_id INTEGER NOT NULL REFERENCES episode_segments(segment_id) ON DELETE CASCADE,
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending',       -- Job created, not yet processed
        'processing',    -- TTS service generating audio
        'completed',     -- Audio generated successfully
        'failed'         -- Generation failed
    )),

    -- TTS Input Parameters (stored for retry capability)
    script_text TEXT NOT NULL,
    voice_files JSONB NOT NULL,  -- Array of voice file names
    num_speakers INTEGER NOT NULL DEFAULT 1,
    language_code VARCHAR(10) NOT NULL DEFAULT 'en',

    -- Output
    audio_file_path TEXT NULL,  -- S3 URI or local path when completed
    audio_duration_seconds FLOAT NULL,
    audio_file_size_bytes BIGINT NULL,

    -- Error Handling
    error_message TEXT NULL,
    error_details JSONB NULL,  -- Full error context for debugging
    retry_count INTEGER NOT NULL DEFAULT 0,
    max_retries INTEGER NOT NULL DEFAULT 3,

    -- Performance Metrics
    generation_start_time TIMESTAMP WITH TIME ZONE NULL,
    generation_end_time TIMESTAMP WITH TIME ZONE NULL,
    generation_duration_seconds FLOAT NULL,

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),

    -- Indexes for efficient querying
    INDEX idx_tts_jobs_segment_id (segment_id),
    INDEX idx_tts_jobs_status (status),
    INDEX idx_tts_jobs_created_at (created_at)
);

-- Trigger to update updated_at timestamp
CREATE TRIGGER update_tts_jobs_updated_at
    BEFORE UPDATE ON tts_jobs
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
```

### 3.3 Required Alembic Migrations

**Migration Needed?**: ☑ Yes ☐ No

**Migration File**: `alembic/versions/2025_10_30_add_tts_jobs_table.py`

```python
"""Add tts_jobs table for async TTS job tracking

Revision ID: 2025_10_30_add_tts_jobs
Revises: [previous_revision]
Create Date: 2025-10-30 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '2025_10_30_add_tts_jobs'
down_revision = '[previous_revision]'  # Update with actual previous revision
branch_labels = None
depends_on = None


def upgrade():
    # Create tts_jobs table
    op.create_table(
        'tts_jobs',
        sa.Column('job_id', sa.Integer(), nullable=False),
        sa.Column('segment_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('script_text', sa.Text(), nullable=False),
        sa.Column('voice_files', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('num_speakers', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('language_code', sa.String(10), nullable=False, server_default='en'),
        sa.Column('audio_file_path', sa.Text(), nullable=True),
        sa.Column('audio_duration_seconds', sa.Float(), nullable=True),
        sa.Column('audio_file_size_bytes', sa.BigInteger(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('error_details', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_retries', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('generation_start_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('generation_end_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('generation_duration_seconds', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('job_id'),
        sa.ForeignKeyConstraint(['segment_id'], ['episode_segments.segment_id'], ondelete='CASCADE'),
        sa.CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name='tts_jobs_status_check'
        )
    )

    # Create indexes
    op.create_index('idx_tts_jobs_segment_id', 'tts_jobs', ['segment_id'])
    op.create_index('idx_tts_jobs_status', 'tts_jobs', ['status'])
    op.create_index('idx_tts_jobs_created_at', 'tts_jobs', ['created_at'])

    # Create updated_at trigger (assumes update_updated_at_column function exists)
    op.execute("""
        CREATE TRIGGER update_tts_jobs_updated_at
            BEFORE UPDATE ON tts_jobs
            FOR EACH ROW
            EXECUTE FUNCTION update_updated_at_column();
    """)


def downgrade():
    op.drop_table('tts_jobs')
```

### 3.4 Data Consistency Checks

**Constraints to Validate**:

```python
# Validate job submission
assert segment.script_text is not None, \
    "Cannot create TTS job without script text"

assert segment.participating_casters is not None, \
    "Cannot create TTS job without casters"

assert len(segment.participating_casters) > 0, \
    "TTS job requires at least one caster"

# Validate job status transitions
VALID_STATUS_TRANSITIONS = {
    'pending': ['processing', 'failed'],
    'processing': ['completed', 'failed'],
    'completed': [],  # Terminal state
    'failed': ['pending', 'processing'],  # Can retry
}

def validate_status_transition(current_status: str, new_status: str):
    """Validate job status state machine transitions."""
    if new_status not in VALID_STATUS_TRANSITIONS.get(current_status, []):
        raise ValueError(
            f"Invalid status transition: {current_status} → {new_status}"
        )
```

---

## 4. Test-First Design (TDD)

### 4.1 TDD Workflow Summary

**Mandatory Approach**: 🔴 Red → 🟢 Green → 🔵 Refactor

### 4.2 Test Cases to Write FIRST (Red Phase)

**Unit Tests** (write these before any implementation):

```python
# tests/unit/services/test_tts_job_service.py

@pytest.mark.asyncio
async def test_create_tts_job_returns_job_id(db_session, test_segment):
    """Test TTS job creation returns job_id immediately"""
    # 🔴 RED: This test will FAIL initially
    job_id = await create_tts_job(
        db_session,
        segment_id=test_segment.segment_id,
        script_text=test_segment.script_text,
        voice_files=["voice1.wav", "voice2.wav"],
        num_speakers=2,
    )

    assert job_id is not None
    assert isinstance(job_id, int)

    # Verify job exists in database
    job = await db_session.get(TTSJob, job_id)
    assert job is not None
    assert job.status == 'pending'
    assert job.segment_id == test_segment.segment_id


@pytest.mark.asyncio
async def test_poll_job_status_returns_current_state(db_session, test_tts_job):
    """Test polling job status returns correct state"""
    # 🔴 RED: This test will FAIL initially
    status = await get_tts_job_status(db_session, test_tts_job.job_id)

    assert status['job_id'] == test_tts_job.job_id
    assert status['status'] in ['pending', 'processing', 'completed', 'failed']
    assert 'created_at' in status


@pytest.mark.asyncio
async def test_process_tts_job_updates_status_to_processing(db_session, test_tts_job):
    """Test job status transitions to processing when picked up"""
    # 🔴 RED: This test will FAIL initially
    await start_tts_job_processing(db_session, test_tts_job.job_id)

    await db_session.refresh(test_tts_job)
    assert test_tts_job.status == 'processing'
    assert test_tts_job.generation_start_time is not None


@pytest.mark.asyncio
async def test_complete_tts_job_stores_audio_path(db_session, test_tts_job):
    """Test completing job stores audio file path"""
    # 🔴 RED: This test will FAIL initially
    audio_path = "s3://podcast-audio/episodes/123/segment_456.wav"
    audio_duration = 45.3
    audio_size = 2_500_000

    await complete_tts_job(
        db_session,
        test_tts_job.job_id,
        audio_file_path=audio_path,
        audio_duration_seconds=audio_duration,
        audio_file_size_bytes=audio_size,
    )

    await db_session.refresh(test_tts_job)
    assert test_tts_job.status == 'completed'
    assert test_tts_job.audio_file_path == audio_path
    assert test_tts_job.audio_duration_seconds == audio_duration
    assert test_tts_job.generation_end_time is not None


@pytest.mark.asyncio
async def test_fail_tts_job_stores_error_details(db_session, test_tts_job):
    """Test failing job stores error information"""
    # 🔴 RED: This test will FAIL initially
    error_msg = "GPU out of memory"
    error_details = {"gpu_memory": "8GB", "required": "12GB"}

    await fail_tts_job(
        db_session,
        test_tts_job.job_id,
        error_message=error_msg,
        error_details=error_details,
    )

    await db_session.refresh(test_tts_job)
    assert test_tts_job.status == 'failed'
    assert test_tts_job.error_message == error_msg
    assert test_tts_job.error_details == error_details


@pytest.mark.asyncio
async def test_retry_failed_job_resets_status_to_pending(db_session, failed_tts_job):
    """Test retrying failed job resets to pending"""
    # 🔴 RED: This test will FAIL initially
    await retry_tts_job(db_session, failed_tts_job.job_id)

    await db_session.refresh(failed_tts_job)
    assert failed_tts_job.status == 'pending'
    assert failed_tts_job.retry_count == 1
    assert failed_tts_job.error_message is None  # Reset error


@pytest.mark.asyncio
async def test_max_retries_prevents_infinite_retry(db_session, failed_tts_job):
    """Test job cannot be retried beyond max_retries"""
    # 🔴 RED: This test will FAIL initially
    failed_tts_job.retry_count = 3
    failed_tts_job.max_retries = 3
    await db_session.commit()

    with pytest.raises(ValueError, match="Max retries exceeded"):
        await retry_tts_job(db_session, failed_tts_job.job_id)
```

**Integration Tests** (write before integration code):

```python
# tests/integration/test_async_tts_workflow.py

@pytest.mark.asyncio
async def test_end_to_end_async_tts_workflow(db_session, tts_client, storage_service):
    """Test complete async TTS workflow from job creation to audio retrieval"""
    # 🔴 RED: This test will FAIL initially

    # 1. Create segment
    segment = await create_test_segment(db_session, script_text="Speaker 0: Hello world")

    # 2. Submit TTS job (should be fast <1s)
    start_time = time.time()
    job_id = await submit_tts_job(
        db_session,
        tts_client,
        segment_id=segment.segment_id,
    )
    submit_duration = time.time() - start_time

    assert submit_duration < 1.0, f"Job submission took {submit_duration}s (expected <1s)"
    assert job_id is not None

    # 3. Poll for completion (with timeout)
    max_wait = 120  # 2 minutes
    poll_interval = 2  # 2 seconds

    for _ in range(max_wait // poll_interval):
        status = await get_tts_job_status(db_session, job_id)

        if status['status'] == 'completed':
            break
        elif status['status'] == 'failed':
            pytest.fail(f"TTS job failed: {status['error_message']}")

        await asyncio.sleep(poll_interval)
    else:
        pytest.fail(f"TTS job did not complete within {max_wait} seconds")

    # 4. Retrieve audio file path
    job = await db_session.get(TTSJob, job_id)
    assert job.audio_file_path is not None
    assert job.audio_duration_seconds > 0
    assert job.audio_file_size_bytes > 0

    # 5. Verify audio file exists in storage
    audio_exists = await storage_service.file_exists(job.audio_file_path)
    assert audio_exists, f"Audio file not found: {job.audio_file_path}"
```

### 4.3 Mock/Fixture Strategies

**Mock External Dependencies**:

```python
# tests/fixtures/tts_fixtures.py

@pytest.fixture
async def test_segment(db_session):
    """Create test episode segment"""
    segment = EpisodeSegment(
        episode_id=1,
        segment_number=1,
        segment_type='intro',
        script_text="Speaker 0: Welcome to the podcast!\nSpeaker 1: Thanks for having me!",
        participating_casters=[1, 2],
        status='script_ready',
    )
    db_session.add(segment)
    await db_session.commit()
    await db_session.refresh(segment)
    return segment


@pytest.fixture
async def test_tts_job(db_session, test_segment):
    """Create test TTS job in pending state"""
    job = TTSJob(
        segment_id=test_segment.segment_id,
        status='pending',
        script_text=test_segment.script_text,
        voice_files=["voice1.wav", "voice2.wav"],
        num_speakers=2,
    )
    db_session.add(job)
    await db_session.commit()
    await db_session.refresh(job)
    return job


@pytest.fixture
async def failed_tts_job(db_session, test_segment):
    """Create test TTS job in failed state"""
    job = TTSJob(
        segment_id=test_segment.segment_id,
        status='failed',
        script_text=test_segment.script_text,
        voice_files=["voice1.wav"],
        num_speakers=1,
        error_message="Test error",
        retry_count=0,
    )
    db_session.add(job)
    await db_session.commit()
    await db_session.refresh(job)
    return job


@pytest.fixture
def mock_storage_service():
    """Mock storage service for testing"""
    mock = AsyncMock(spec=AudioStorageService)
    mock.store_audio.return_value = "s3://podcast-audio/test.wav"
    mock.file_exists.return_value = True
    return mock
```

### 4.4 Expected Test Coverage

**Minimum Coverage Requirements**:

| Component | Target Coverage | Critical Paths |
|-----------|----------------|----------------|
| Service Layer (TTS Job Management) | 90%+ | Job creation, status transitions, error handling |
| API Endpoints | 85%+ | Job submission, status polling, error responses |
| Database Models (TTSJob) | 80%+ | Constraint validation, status checks |
| Worker Integration | 85%+ | Job submission, polling loop, audio retrieval |

### 4.5 Test Execution Order

**Development Workflow**:

1. 🔴 **RED Phase**: Write ALL tests listed in section 4.2 (they MUST fail)
2. 🟢 **GREEN Phase**: Write minimal implementation to pass tests:
   - Create TTSJob model
   - Implement job service functions
   - Update TTS API endpoints
   - Update worker to use async pattern
3. 🔵 **REFACTOR Phase**: Improve code quality while keeping tests green
4. **Verify Coverage**: `pytest --cov=backend.app.services.tts_job --cov-report=term-missing`
5. **Repeat**: If coverage <80%, write more tests and return to step 1

---

## 5. Detailed Implementation Design

### 5.1 Architecture Overview

**Component Diagram**:

```
┌─────────────────────────────────────────────────────────────┐
│                    BACKEND WORKER                            │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Episode Generation Pipeline                         │  │
│  │                                                       │  │
│  │  1. Generate Scripts                                 │  │
│  │  2. FOR EACH Segment:                               │  │
│  │     ┌─────────────────────────────────────────┐    │  │
│  │     │ A. Submit TTS Job (POST /jobs)         │    │  │
│  │     │    ↓ Returns job_id immediately (<1s)  │    │  │
│  │     │ B. Poll Job Status (GET /jobs/{id})    │    │  │
│  │     │    ↓ Loop until status = completed      │    │  │
│  │     │ C. Retrieve audio_file_path            │    │  │
│  │     │ D. Update segment.audio_file_path      │    │  │
│  │     └─────────────────────────────────────────┘    │  │
│  │  3. Concatenate All Segment Audio                   │  │
│  └──────────────────────────────────────────────────────┘  │
│                        │        ▲                            │
│                        │ HTTP   │ HTTP                       │
│                        ▼ POST   │ GET                        │
└─────────────────────────────────────────────────────────────┘
                         │        │
┌─────────────────────────────────────────────────────────────┐
│                    TTS SERVICE                                │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  API Endpoints                                       │  │
│  │  • POST /jobs → Create job, return job_id           │  │
│  │  • GET /jobs/{id} → Return job status               │  │
│  └──────────────────────────────────────────────────────┘  │
│                        │                                      │
│                        ▼                                      │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Job Processor (Background Worker)                   │  │
│  │                                                       │  │
│  │  LOOP:                                               │  │
│  │    1. SELECT job FROM tts_jobs                      │  │
│  │       WHERE status='pending' LIMIT 1                │  │
│  │    2. UPDATE status='processing'                    │  │
│  │    3. Generate Audio (VibeVoice)                    │  │
│  │    4. Write Audio to Shared Storage (/output)       │  │
│  │    5. UPDATE status='completed',                    │  │
│  │       audio_file_path='/output/segment_X.wav'      │  │
│  └──────────────────────────────────────────────────────┘  │
│                        │                                      │
│                        ▼                                      │
└─────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              SHARED STORAGE (MinIO / Local /output)          │
│                                                               │
│  /output/episodes/123/segment_456.wav                       │
│  /output/episodes/123/segment_457.wav                       │
└─────────────────────────────────────────────────────────────┘
```

### 5.2 Classes and Methods

**New Classes**:

```python
# backend/app/models/tts_job.py

from sqlalchemy import Column, Integer, String, Text, Float, BigInteger, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.models.base import Base
import datetime


class TTSJob(Base):
    """
    TTS job tracking for async audio generation.

    Jobs are created by the worker with status='pending', processed by TTS service,
    and polled by worker until status='completed' or 'failed'.
    """

    __tablename__ = "tts_jobs"

    # Primary Key
    job_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign Key to Segment
    segment_id = Column(Integer, ForeignKey('episode_segments.segment_id', ondelete='CASCADE'), nullable=False, index=True)

    # Job Status (state machine)
    status = Column(
        String(50),
        nullable=False,
        default='pending',
        index=True,
    )
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name='tts_jobs_status_check'
        ),
    )

    # TTS Input Parameters (for retry capability)
    script_text = Column(Text, nullable=False)
    voice_files = Column(JSONB, nullable=False)  # ["voice1.wav", "voice2.wav"]
    num_speakers = Column(Integer, nullable=False, default=1)
    language_code = Column(String(10), nullable=False, default='en')

    # Output (set when status='completed')
    audio_file_path = Column(Text, nullable=True)  # S3 URI or local path
    audio_duration_seconds = Column(Float, nullable=True)
    audio_file_size_bytes = Column(BigInteger, nullable=True)

    # Error Handling (set when status='failed')
    error_message = Column(Text, nullable=True)
    error_details = Column(JSONB, nullable=True)  # Full error context
    retry_count = Column(Integer, nullable=False, default=0)
    max_retries = Column(Integer, nullable=False, default=3)

    # Performance Metrics
    generation_start_time = Column(DateTime(timezone=True), nullable=True)
    generation_end_time = Column(DateTime(timezone=True), nullable=True)
    generation_duration_seconds = Column(Float, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationships
    segment = relationship("EpisodeSegment", back_populates="tts_jobs")

    def __repr__(self):
        return f"<TTSJob(job_id={self.job_id}, segment_id={self.segment_id}, status='{self.status}')>"

    @property
    def is_terminal(self) -> bool:
        """Check if job is in terminal state (completed or failed beyond retries)."""
        return self.status == 'completed' or (
            self.status == 'failed' and self.retry_count >= self.max_retries
        )

    @property
    def can_retry(self) -> bool:
        """Check if failed job can be retried."""
        return self.status == 'failed' and self.retry_count < self.max_retries
```

```python
# backend/app/services/tts_job_service.py

import asyncio
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
import structlog

from app.models.tts_job import TTSJob
from app.models.episode import EpisodeSegment
from app.core.exceptions import TTSJobError, MaxRetriesExceededError

logger = structlog.get_logger(__name__)


async def create_tts_job(
    db: AsyncSession,
    segment_id: int,
    script_text: str,
    voice_files: list[str],
    num_speakers: int,
    language_code: str = "en",
) -> int:
    """
    Create a new TTS job for async audio generation.

    Args:
        db: Database session
        segment_id: Episode segment ID
        script_text: Multi-speaker script text with "Speaker N:" markers
        voice_files: List of voice sample filenames
        num_speakers: Number of speakers in script
        language_code: Language code (default: 'en')

    Returns:
        job_id: ID of created job

    Raises:
        ValueError: If segment_id invalid or voice_files empty
    """
    # Validation
    segment = await db.get(EpisodeSegment, segment_id)
    if not segment:
        raise ValueError(f"Segment {segment_id} not found")

    if not voice_files:
        raise ValueError("At least one voice file required")

    # Create job
    job = TTSJob(
        segment_id=segment_id,
        status='pending',
        script_text=script_text,
        voice_files=voice_files,
        num_speakers=num_speakers,
        language_code=language_code,
    )

    db.add(job)
    await db.commit()
    await db.refresh(job)

    logger.info(
        "tts_job_created",
        job_id=job.job_id,
        segment_id=segment_id,
        num_speakers=num_speakers,
    )

    return job.job_id


async def get_tts_job_status(db: AsyncSession, job_id: int) -> Dict[str, Any]:
    """
    Get current status of TTS job.

    Args:
        db: Database session
        job_id: Job ID

    Returns:
        Dict with job status information

    Raises:
        ValueError: If job_id not found
    """
    job = await db.get(TTSJob, job_id)
    if not job:
        raise ValueError(f"TTS job {job_id} not found")

    return {
        "job_id": job.job_id,
        "segment_id": job.segment_id,
        "status": job.status,
        "audio_file_path": job.audio_file_path,
        "audio_duration_seconds": job.audio_duration_seconds,
        "error_message": job.error_message,
        "retry_count": job.retry_count,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
    }


async def start_tts_job_processing(db: AsyncSession, job_id: int) -> None:
    """
    Mark TTS job as processing (called by TTS service when picked up).

    Args:
        db: Database session
        job_id: Job ID

    Raises:
        ValueError: If invalid status transition
    """
    job = await db.get(TTSJob, job_id)
    if not job:
        raise ValueError(f"TTS job {job_id} not found")

    if job.status not in ['pending', 'failed']:
        raise ValueError(f"Cannot start processing job in status '{job.status}'")

    job.status = 'processing'
    job.generation_start_time = datetime.datetime.utcnow()

    await db.commit()

    logger.info("tts_job_processing_started", job_id=job_id)


async def complete_tts_job(
    db: AsyncSession,
    job_id: int,
    audio_file_path: str,
    audio_duration_seconds: float,
    audio_file_size_bytes: int,
) -> None:
    """
    Mark TTS job as completed with audio file details.

    Args:
        db: Database session
        job_id: Job ID
        audio_file_path: S3 URI or local path to generated audio
        audio_duration_seconds: Audio duration
        audio_file_size_bytes: Audio file size

    Raises:
        ValueError: If invalid status transition
    """
    job = await db.get(TTSJob, job_id)
    if not job:
        raise ValueError(f"TTS job {job_id} not found")

    if job.status != 'processing':
        raise ValueError(f"Cannot complete job in status '{job.status}'")

    job.status = 'completed'
    job.audio_file_path = audio_file_path
    job.audio_duration_seconds = audio_duration_seconds
    job.audio_file_size_bytes = audio_file_size_bytes
    job.generation_end_time = datetime.datetime.utcnow()

    # Calculate duration
    if job.generation_start_time:
        duration = (job.generation_end_time - job.generation_start_time).total_seconds()
        job.generation_duration_seconds = duration

    await db.commit()

    logger.info(
        "tts_job_completed",
        job_id=job_id,
        audio_file_path=audio_file_path,
        duration_seconds=job.generation_duration_seconds,
    )


async def fail_tts_job(
    db: AsyncSession,
    job_id: int,
    error_message: str,
    error_details: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Mark TTS job as failed with error details.

    Args:
        db: Database session
        job_id: Job ID
        error_message: Human-readable error message
        error_details: Optional detailed error context (dict)

    Raises:
        ValueError: If invalid status transition
    """
    job = await db.get(TTSJob, job_id)
    if not job:
        raise ValueError(f"TTS job {job_id} not found")

    if job.status not in ['pending', 'processing']:
        raise ValueError(f"Cannot fail job in status '{job.status}'")

    job.status = 'failed'
    job.error_message = error_message
    job.error_details = error_details
    job.generation_end_time = datetime.datetime.utcnow()

    await db.commit()

    logger.error(
        "tts_job_failed",
        job_id=job_id,
        error_message=error_message,
        retry_count=job.retry_count,
        max_retries=job.max_retries,
    )


async def retry_tts_job(db: AsyncSession, job_id: int) -> None:
    """
    Retry a failed TTS job (resets to pending status).

    Args:
        db: Database session
        job_id: Job ID

    Raises:
        MaxRetriesExceededError: If max retries exceeded
        ValueError: If job not in failed state
    """
    job = await db.get(TTSJob, job_id)
    if not job:
        raise ValueError(f"TTS job {job_id} not found")

    if job.status != 'failed':
        raise ValueError(f"Cannot retry job in status '{job.status}'")

    if job.retry_count >= job.max_retries:
        raise MaxRetriesExceededError(
            f"TTS job {job_id} has exceeded max retries ({job.max_retries})"
        )

    job.status = 'pending'
    job.retry_count += 1
    job.error_message = None
    job.error_details = None
    job.generation_start_time = None
    job.generation_end_time = None

    await db.commit()

    logger.info(
        "tts_job_retried",
        job_id=job_id,
        retry_count=job.retry_count,
    )


async def poll_tts_job_until_complete(
    db: AsyncSession,
    job_id: int,
    poll_interval: int = 2,
    max_wait: int = 300,
) -> Dict[str, Any]:
    """
    Poll TTS job status until completed or failed.

    Args:
        db: Database session
        job_id: Job ID
        poll_interval: Seconds between polls (default: 2)
        max_wait: Maximum seconds to wait (default: 300 = 5 minutes)

    Returns:
        Final job status dict

    Raises:
        TTSJobError: If job fails or timeout
    """
    start_time = asyncio.get_event_loop().time()

    while True:
        # Check timeout
        elapsed = asyncio.get_event_loop().time() - start_time
        if elapsed > max_wait:
            raise TTSJobError(
                f"TTS job {job_id} did not complete within {max_wait} seconds"
            )

        # Get current status
        status = await get_tts_job_status(db, job_id)

        if status['status'] == 'completed':
            logger.info(
                "tts_job_poll_completed",
                job_id=job_id,
                elapsed_seconds=elapsed,
            )
            return status

        elif status['status'] == 'failed':
            error_msg = status.get('error_message', 'Unknown error')
            raise TTSJobError(f"TTS job {job_id} failed: {error_msg}")

        # Still processing, wait and retry
        await asyncio.sleep(poll_interval)
```

### 5.3 Function Signatures

**Core Functions**:

See section 5.2 for detailed function signatures with full docstrings.

### 5.4 Data Flow

**Step-by-Step Execution** (Worker Perspective):

1. **Worker: Submit TTS Job**
   - Call `create_tts_job(db, segment_id, script_text, voice_files, num_speakers)`
   - Receive `job_id` immediately (<1s)
   - Store `job_id` in memory for polling

2. **Worker: Poll for Completion**
   - Call `poll_tts_job_until_complete(db, job_id, poll_interval=2, max_wait=300)`
   - Function loops internally:
     - Query `tts_jobs` table for status
     - If `status='completed'` → return job details
     - If `status='failed'` → raise TTSJobError
     - If `status='processing' or 'pending'` → sleep 2s and retry
     - If `elapsed > 300s` → raise timeout error

3. **Worker: Retrieve Audio Path**
   - Extract `audio_file_path` from completed job status
   - Update `episode_segments.audio_file_path = audio_file_path`
   - Continue to next segment

**Step-by-Step Execution** (TTS Service Perspective):

1. **TTS Service: Receive Job Submission**
   - POST `/jobs` endpoint receives job request
   - Create TTSJob record in database with `status='pending'`
   - Return `job_id` immediately (no audio generation yet)

2. **TTS Service: Background Job Processor**
   - Separate background worker thread/process
   - Continuously polls for pending jobs:
     ```sql
     SELECT * FROM tts_jobs
     WHERE status = 'pending'
     ORDER BY created_at ASC
     LIMIT 1
     FOR UPDATE SKIP LOCKED
     ```
   - Pick up job and mark `status='processing'`

3. **TTS Service: Generate Audio**
   - Call VibeVoice TTS engine with job parameters
   - Generate audio (30-90 seconds)
   - Write audio to shared storage: `/output/episodes/{episode_id}/segment_{segment_id}.wav`

4. **TTS Service: Complete Job**
   - Update TTSJob record:
     - `status='completed'`
     - `audio_file_path='/output/episodes/123/segment_456.wav'`
     - `audio_duration_seconds=45.3`
     - `audio_file_size_bytes=2500000`
     - `generation_end_time=now()`

5. **TTS Service: Handle Errors**
   - If generation fails, update TTSJob record:
     - `status='failed'`
     - `error_message='GPU out of memory'`
     - `error_details={'gpu_memory': '8GB', 'required': '12GB'}`

### 5.5 Error Handling

**Error Scenarios and Responses**:

```python
# 1. Network Interruption During Polling
try:
    status = await poll_tts_job_until_complete(db, job_id)
except asyncio.TimeoutError:
    # Worker polling timed out, but job may still be processing
    # Check job status manually
    job_status = await get_tts_job_status(db, job_id)

    if job_status['status'] == 'processing':
        # Job is still processing, extend timeout or wait
        logger.warning("tts_job_poll_timeout_extended", job_id=job_id)
        # Retry with longer timeout
    elif job_status['status'] == 'pending':
        # Job never got picked up by TTS service
        logger.error("tts_job_never_processed", job_id=job_id)
        # Alert or retry submission

# 2. TTS Generation Failure
try:
    status = await poll_tts_job_until_complete(db, job_id)
except TTSJobError as e:
    logger.error("tts_job_failed", job_id=job_id, error=str(e))

    # Check if retry possible
    job = await db.get(TTSJob, job_id)
    if job.can_retry:
        logger.info("tts_job_auto_retry", job_id=job_id)
        await retry_tts_job(db, job_id)

        # Retry polling
        status = await poll_tts_job_until_complete(db, job_id)
    else:
        # Max retries exceeded, fail segment
        segment.status = 'failed'
        segment.error_message = f"TTS generation failed: {e}"
        await db.commit()
        raise

# 3. Invalid Job Status Transition
try:
    await complete_tts_job(db, job_id, audio_path, duration, size)
except ValueError as e:
    # Invalid state transition (e.g., trying to complete a 'pending' job)
    logger.error("tts_job_invalid_transition", job_id=job_id, error=str(e))
    # This indicates a bug in TTS service logic - should not happen
    raise

# 4. Database Connection Loss
try:
    job_id = await create_tts_job(db, segment_id, script, voices, num_speakers)
except Exception as e:
    logger.error("tts_job_creation_failed", segment_id=segment_id, error=str(e))
    # Retry with exponential backoff
    await asyncio.sleep(2)
    job_id = await create_tts_job(db, segment_id, script, voices, num_speakers)
```

---

## 6. Interface/API Changes

### 6.1 New API Endpoints

**TTS Service API Endpoints**:

```python
# tts_service/api_server.py

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional

router = APIRouter(prefix="/api/v1/tts", tags=["tts"])


# === REQUEST/RESPONSE SCHEMAS ===

class CreateTTSJobRequest(BaseModel):
    """Request schema for creating TTS job"""
    segment_id: int = Field(..., description="Episode segment ID")
    script_text: str = Field(..., description="Multi-speaker script with 'Speaker N:' markers")
    voice_files: list[str] = Field(..., description="List of voice sample filenames", min_items=1)
    num_speakers: int = Field(..., description="Number of speakers", ge=1)
    language_code: str = Field(default="en", description="Language code (ISO 639-1)")


class TTSJobResponse(BaseModel):
    """Response schema for TTS job"""
    job_id: int
    segment_id: int
    status: str  # 'pending', 'processing', 'completed', 'failed'
    audio_file_path: Optional[str] = None
    audio_duration_seconds: Optional[float] = None
    audio_file_size_bytes: Optional[int] = None
    error_message: Optional[str] = None
    retry_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# === API ENDPOINTS ===

@router.post(
    "/jobs",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=TTSJobResponse,
    summary="Submit TTS job for async audio generation",
    description="""
    Creates a TTS job and returns immediately with job_id.

    **Process**:
    1. Job created with status='pending'
    2. Background worker picks up job
    3. Audio generated and written to shared storage
    4. Job status updated to 'completed' with audio_file_path

    **Client Workflow**:
    1. POST /jobs → receive job_id
    2. Poll GET /jobs/{job_id} until status='completed'
    3. Retrieve audio_file_path from response
    """
)
async def create_tts_job(
    request: CreateTTSJobRequest,
    db: AsyncSession = Depends(get_db),
) -> TTSJobResponse:
    """
    Create new TTS job for async audio generation.

    Returns immediately with job_id. Client must poll for completion.
    """
    try:
        # Create job in database
        job_id = await tts_job_service.create_tts_job(
            db,
            segment_id=request.segment_id,
            script_text=request.script_text,
            voice_files=request.voice_files,
            num_speakers=request.num_speakers,
            language_code=request.language_code,
        )

        # Retrieve created job
        job = await db.get(TTSJob, job_id)

        logger.info(
            "tts_job_api_created",
            job_id=job_id,
            segment_id=request.segment_id,
        )

        return TTSJobResponse.from_orm(job)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error("tts_job_api_error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create TTS job"
        )


@router.get(
    "/jobs/{job_id}",
    response_model=TTSJobResponse,
    summary="Get TTS job status",
    description="""
    Poll TTS job status and retrieve audio file path when completed.

    **Status Values**:
    - `pending`: Job created, waiting for worker
    - `processing`: Audio being generated
    - `completed`: Audio ready, audio_file_path available
    - `failed`: Generation failed, error_message available
    """
)
async def get_tts_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
) -> TTSJobResponse:
    """
    Get current status of TTS job.

    Returns job details including audio_file_path when completed.
    """
    try:
        job = await db.get(TTSJob, job_id)
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"TTS job {job_id} not found"
            )

        return TTSJobResponse.from_orm(job)

    except Exception as e:
        logger.error("tts_job_api_error", job_id=job_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve TTS job"
        )


@router.post(
    "/jobs/{job_id}/retry",
    response_model=TTSJobResponse,
    summary="Retry failed TTS job",
    description="""
    Retry a failed TTS job (resets status to 'pending').

    **Requirements**:
    - Job must be in 'failed' status
    - retry_count < max_retries
    """
)
async def retry_tts_job_endpoint(
    job_id: int,
    db: AsyncSession = Depends(get_db),
) -> TTSJobResponse:
    """
    Retry a failed TTS job.
    """
    try:
        await tts_job_service.retry_tts_job(db, job_id)

        job = await db.get(TTSJob, job_id)

        logger.info("tts_job_api_retried", job_id=job_id)

        return TTSJobResponse.from_orm(job)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except MaxRetriesExceededError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error("tts_job_api_retry_error", job_id=job_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retry TTS job"
        )
```

### 6.2 Modified API Endpoints

**Old Endpoint (DEPRECATED)**:
```python
# POST /generate (synchronous)
# - Blocks until audio generated
# - Returns audio bytes in response
# - Timeout: 300 seconds
```

**Deprecation Plan**:
- Mark `/generate` endpoint as deprecated in API docs
- Add deprecation warning header in responses
- Maintain for 1 release cycle (Phase 1)
- Remove in Phase 2

### 6.3 Internal API Changes

**Worker TTS Client Interface**:

```python
# backend/app/services/tts_client.py

class TTSClient:
    """
    Client for interacting with TTS service async job API.
    """

    async def submit_audio_generation_job(
        self,
        segment_id: int,
        script_text: str,
        voice_files: list[str],
        num_speakers: int,
        language_code: str = "en",
    ) -> int:
        """
        Submit TTS job to service (non-blocking).

        Returns:
            job_id: ID for polling status
        """
        response = await self.client.post(
            f"{self.api_url}/jobs",
            json={
                "segment_id": segment_id,
                "script_text": script_text,
                "voice_files": voice_files,
                "num_speakers": num_speakers,
                "language_code": language_code,
            }
        )

        if response.status_code == 202:
            data = response.json()
            return data["job_id"]
        else:
            raise TTSClientError(f"Failed to submit TTS job: HTTP {response.status_code}")


    async def poll_job_completion(
        self,
        job_id: int,
        poll_interval: int = 2,
        max_wait: int = 300,
    ) -> Dict[str, Any]:
        """
        Poll TTS job until completed or failed.

        Returns:
            Job status dict with audio_file_path when completed

        Raises:
            TTSClientError: If job fails or times out
        """
        start_time = asyncio.get_event_loop().time()

        while True:
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > max_wait:
                raise TTSClientError(f"TTS job {job_id} timeout after {max_wait}s")

            response = await self.client.get(f"{self.api_url}/jobs/{job_id}")

            if response.status_code == 200:
                data = response.json()

                if data["status"] == "completed":
                    return data
                elif data["status"] == "failed":
                    error = data.get("error_message", "Unknown error")
                    raise TTSClientError(f"TTS job {job_id} failed: {error}")

                # Still processing, wait and retry
                await asyncio.sleep(poll_interval)
            else:
                raise TTSClientError(f"Failed to poll TTS job {job_id}: HTTP {response.status_code}")
```

### 6.4 API Documentation Updates

**OpenAPI/Swagger Changes**:
- **New tag**: `TTS Jobs` - Async audio generation job management
- **New schemas**: `CreateTTSJobRequest`, `TTSJobResponse`
- **New endpoints**:
  - POST /api/v1/tts/jobs
  - GET /api/v1/tts/jobs/{job_id}
  - POST /api/v1/tts/jobs/{job_id}/retry
- **Deprecated endpoint**: POST /generate (mark as deprecated)

**Update Required**: `docs/api-design.md` - Add TTS Job Management section

---

## 7. Data Structure Changes

### 7.1 Database Schema Changes

**Tables Created**: `tts_jobs` (see section 3.2 for full schema)

**Tables Modified**: None (episode_segments already has audio_file_path column)

**Alembic Migration Required**: ☑ Yes ☐ No

**Migration File**: `alembic/versions/2025_10_30_add_tts_jobs_table.py` (see section 3.3)

### 7.2 Model Changes

**SQLAlchemy Models Updated**:

```python
# backend/app/models/episode.py

from sqlalchemy.orm import relationship

class EpisodeSegment(Base):
    # ... existing columns ...

    # NEW RELATIONSHIP
    tts_jobs = relationship(
        "TTSJob",
        back_populates="segment",
        cascade="all, delete-orphan",
    )
```

### 7.3 Pydantic Schema Changes

**New Schemas**:

See section 6.1 for `CreateTTSJobRequest` and `TTSJobResponse` schemas.

### 7.4 In-Memory Data Structures

**New Data Structures**:

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class TTSJobStatus:
    """In-memory representation of TTS job status for worker"""
    job_id: int
    status: str  # 'pending', 'processing', 'completed', 'failed'
    audio_file_path: Optional[str] = None
    error_message: Optional[str] = None
    retry_count: int = 0
```

### 7.5 Cache Strategy

**Caching Requirements**: None (job status must always reflect latest database state)

---

## 8. Observability & Monitoring

### 8.1 Structured Logging

**Log Events to Emit**:

```python
import structlog

logger = structlog.get_logger(__name__)

# Job creation
logger.info(
    "tts_job_created",
    job_id=job.job_id,
    segment_id=segment_id,
    num_speakers=num_speakers,
    voice_files=voice_files,
)

# Job processing started
logger.info(
    "tts_job_processing_started",
    job_id=job_id,
    segment_id=job.segment_id,
)

# Job completed
logger.info(
    "tts_job_completed",
    job_id=job_id,
    segment_id=job.segment_id,
    audio_file_path=job.audio_file_path,
    duration_seconds=job.generation_duration_seconds,
    audio_size_bytes=job.audio_file_size_bytes,
)

# Job failed
logger.error(
    "tts_job_failed",
    job_id=job_id,
    segment_id=job.segment_id,
    error_message=error_message,
    error_details=error_details,
    retry_count=job.retry_count,
)

# Job retry
logger.info(
    "tts_job_retried",
    job_id=job_id,
    retry_count=job.retry_count,
    max_retries=job.max_retries,
)

# Worker polling
logger.debug(
    "tts_job_poll",
    job_id=job_id,
    status=status,
    elapsed_seconds=elapsed,
)
```

**Log Levels**:
- `DEBUG`: Polling status checks (every 2 seconds)
- `INFO`: Job lifecycle events (created, processing, completed, retried)
- `WARNING`: Retry attempts, slow generation (>90s)
- `ERROR`: Job failures, max retries exceeded

### 8.2 Langfuse LLM Tracing

**Not Applicable**: TTS jobs don't involve LLM calls (audio generation only).

### 8.3 Metrics Tracking

**Metrics to Track** (PostgreSQL metrics or Prometheus):

```python
# Job creation rate
await store_metric(
    "tts_jobs_created",
    value=1,
    metric_type="counter",
)

# Job completion rate
await store_metric(
    "tts_jobs_completed",
    value=1,
    metric_type="counter",
    labels={"segment_type": segment.segment_type},
)

# Job failure rate
await store_metric(
    "tts_jobs_failed",
    value=1,
    metric_type="counter",
    labels={"error_type": error_category},
)

# Generation duration
await store_metric(
    "tts_generation_duration_seconds",
    value=job.generation_duration_seconds,
    metric_type="histogram",
    labels={"num_speakers": job.num_speakers},
)

# Queue depth (pending jobs)
pending_count = await db.scalar(
    select(func.count()).select_from(TTSJob).where(TTSJob.status == 'pending')
)
await store_metric(
    "tts_job_queue_depth",
    value=pending_count,
    metric_type="gauge",
)
```

**Metrics Dashboard** (Grafana or similar):
- TTS job throughput (jobs/hour)
- Average generation time by segment type
- Job failure rate
- Queue depth over time
- Retry rate

### 8.4 Performance Tracking

**Performance Benchmarks**:

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| Job submission latency | <100ms | >500ms |
| Job processing time | <90s per segment | >180s per segment |
| Worker polling overhead | <1% CPU | >5% CPU |
| Queue depth (pending jobs) | <5 | >20 |

**Monitoring Code**:
```python
import time

# Track job submission latency
start_time = time.time()
job_id = await create_tts_job(...)
latency_ms = (time.time() - start_time) * 1000

if latency_ms > 500:
    logger.warning(
        "tts_job_submission_slow",
        job_id=job_id,
        latency_ms=latency_ms,
    )
```

### 8.5 Error Tracking

**Error Categories**:

```python
ERROR_CATEGORIES = {
    "gpu_out_of_memory": "GPU memory exhausted",
    "model_loading_failed": "VibeVoice model failed to load",
    "audio_generation_failed": "TTS generation error",
    "storage_write_failed": "Failed to write audio to storage",
    "database_error": "Database operation failed",
}

# Store errors in tts_jobs.error_details
await fail_tts_job(
    db,
    job_id,
    error_message=ERROR_CATEGORIES[error_category],
    error_details={
        "error_category": error_category,
        "exception_type": type(e).__name__,
        "exception_message": str(e),
        "traceback": traceback.format_exc(),
    },
)
```

### 8.6 Alerting Strategy

**Alert Conditions**:

- **Critical**: TTS job failure rate >10% in last hour
- **Warning**: Queue depth >20 jobs (TTS service may be overloaded)
- **Warning**: Average generation time >120s (performance degradation)
- **Critical**: No jobs completed in last 10 minutes (TTS service down)

---

## 9. AI Development Considerations

### 9.1 Prompt Injection Risks

**Not Applicable**: TTS service doesn't use LLMs (audio synthesis only).

### 9.2 LLM Cost Tracking

**Not Applicable**: No LLM usage in TTS jobs.

### 9.3 Rate Limiting & Throttling

**TTS Service Rate Limits**:

```python
# Limit concurrent TTS jobs being processed
MAX_CONCURRENT_TTS_JOBS = 3

# TTS job processor
async def process_tts_jobs():
    """Background worker to process pending TTS jobs"""
    while True:
        # Count currently processing jobs
        processing_count = await db.scalar(
            select(func.count()).select_from(TTSJob).where(TTSJob.status == 'processing')
        )

        if processing_count >= MAX_CONCURRENT_TTS_JOBS:
            # Wait before checking again
            await asyncio.sleep(5)
            continue

        # Pick up next pending job
        job = await db.scalar(
            select(TTSJob)
            .where(TTSJob.status == 'pending')
            .order_by(TTSJob.created_at.asc())
            .limit(1)
            .with_for_update(skip_locked=True)
        )

        if not job:
            await asyncio.sleep(2)
            continue

        # Process job
        try:
            await process_single_tts_job(job)
        except Exception as e:
            logger.error("tts_job_processing_error", job_id=job.job_id, error=str(e))
```

**Worker Rate Limits**:
- **Job Submission**: No limit (jobs are queued)
- **Polling Rate**: 1 request per 2 seconds per job (reasonable polling)

### 9.4 Model Selection Strategy

**Not Applicable**: TTS uses VibeVoice model (not LLM selection).

### 9.5 Content Safety

**Audio Content Validation**:

```python
# Validate script length before submission
MAX_SCRIPT_LENGTH = 10_000  # characters

if len(script_text) > MAX_SCRIPT_LENGTH:
    raise ValueError(f"Script too long ({len(script_text)} chars, max {MAX_SCRIPT_LENGTH})")

# Validate number of speakers
MAX_SPEAKERS = 10

if num_speakers > MAX_SPEAKERS:
    raise ValueError(f"Too many speakers ({num_speakers}, max {MAX_SPEAKERS})")
```

---

## 10. Dependencies and Impact

### 10.1 New External Dependencies

**Python Packages** (add to `requirements.txt`):

```txt
# No new external dependencies required
# Uses existing:
# - httpx (already in requirements for HTTP client)
# - sqlalchemy (already in requirements for ORM)
# - structlog (already in requirements for logging)
```

### 10.2 Internal Dependencies

**Modules/Components Required**:

| Component | Dependency Type | Purpose |
|-----------|----------------|---------|
| `app.models.episode` | Strong | EpisodeSegment foreign key |
| `app.core.database` | Strong | Database session management |
| `app.services.storage_factory` | Strong | Audio storage (MinIO/local) |
| `tts_service/api_server.py` | Strong | TTS API endpoints |
| `tts_service/core/vibevoice_client.py` | Strong | Audio generation |

### 10.3 Impact Analysis

**Components Affected by This Change**:

| Component | Impact Level | Description |
|-----------|-------------|-------------|
| Audio Generation Service | 🔴 HIGH | Complete refactor from sync to async |
| TTS Service API | 🔴 HIGH | New endpoints, background job processor |
| Episode Worker | 🟡 MEDIUM | Update to use async job pattern |
| Database Schema | 🔴 HIGH | New tts_jobs table |
| Storage Service | 🟢 LOW | No changes (already supports shared storage) |

### 10.4 Backward Compatibility

**Breaking Changes**: ☑ Yes ☐ No

**Migration Path**:

1. **Phase 0 (Preparation)**:
   - Deploy new database migration (tts_jobs table)
   - Deploy updated TTS service with both sync and async endpoints
   - Old endpoint (`POST /generate`) still works

2. **Phase 1 (Migration)**:
   - Update worker to use async pattern
   - Mark old endpoint as deprecated
   - Monitor both endpoints

3. **Phase 2 (Cleanup)**:
   - Remove deprecated sync endpoint
   - Remove unused code paths

**Deprecation Notices**:
- `POST /generate` endpoint deprecated in Phase 1
- Removed in Phase 2 (after 1 release cycle)

### 10.5 Performance Impact

**System Resource Impact**:

| Resource | Impact | Mitigation |
|----------|--------|------------|
| Database | 🟡 MEDIUM (new table, polling queries) | Indexes on status and created_at |
| Worker CPU | 🟢 LOW (reduced blocking) | Async polling uses minimal CPU |
| TTS Service | 🟢 LOW (same GPU usage) | Background processor adds minimal overhead |
| Shared Storage | 🟢 LOW (same audio files) | Already using shared /output directory |

**Load Testing Requirements**:
- Test 100 concurrent segment generations (realistic episode load)
- Measure queue depth and processing throughput
- Verify polling doesn't create database bottleneck

### 10.6 Security Impact

**Security Considerations**:

- **Job ID Exposure**: 🟢 LOW RISK - Job IDs are sequential integers, but require segment_id which is already accessible
- **Unauthorized Job Access**: 🟢 LOW RISK - No sensitive data in jobs (just script text and paths)
- **Database Injection**: 🟢 LOW RISK - Using SQLAlchemy ORM with parameterized queries
- **Storage Path Traversal**: 🟡 MEDIUM RISK - Validate audio_file_path doesn't escape /output directory

**Security Review Required**: ☐ Yes ☑ No (low-risk change)

---

## 11. Risk Assessment

### 11.1 Technical Risks

**Risk Matrix**:

| Risk | Probability | Impact | Severity | Mitigation |
|------|------------|--------|----------|------------|
| Database polling creates performance bottleneck | 🟢 LOW | 🟡 MEDIUM | 🟢 LOW | - Indexes on status and created_at<br>- Polling interval 2s (not excessive)<br>- Use FOR UPDATE SKIP LOCKED |
| Orphaned jobs (never completed) | 🟡 MEDIUM | 🟡 MEDIUM | 🟡 MEDIUM | - Job timeout detection<br>- Cleanup cron job for old jobs<br>- Max retries limit |
| TTS service crash loses in-progress jobs | 🟡 MEDIUM | 🟡 MEDIUM | 🟡 MEDIUM | - Jobs in 'processing' can be reset to 'pending'<br>- No data loss (script stored in job) |
| Worker polling timeout before TTS completes | 🟢 LOW | 🟡 MEDIUM | 🟢 LOW | - Timeout 300s (5 minutes) is generous<br>- Worker can re-poll manually |

### 11.2 Performance Risks

**Performance Risk Analysis**:

| Risk | Description | Impact | Mitigation |
|------|-------------|--------|------------|
| Database lock contention | Multiple workers polling same pending job | Query slowdown | Use FOR UPDATE SKIP LOCKED to avoid locks |
| Polling overhead | Many workers polling frequently | Database load | Reasonable poll interval (2s), limit concurrent polls |
| Storage I/O bottleneck | Multiple TTS jobs writing audio files | Slow writes | Use async I/O, sequential processing (max 3 concurrent) |

### 11.3 Security Risks

**OWASP Top 10 Considerations**:

| OWASP Risk | Relevance | Mitigation |
|------------|-----------|------------|
| A03:2021 – Injection | 🟢 LOW | Using SQLAlchemy ORM with parameterized queries |
| A01:2021 – Broken Access Control | 🟢 LOW | Job IDs not sensitive, segment IDs already accessible |
| A04:2021 – Insecure Design | 🟢 LOW | Simple job queue pattern, well-tested design |
| A05:2021 – Security Misconfiguration | 🟢 LOW | No new external services or configurations |

### 11.4 Cost Risks

**Cost Risk Assessment**:

| Scenario | Likelihood | Cost Impact | Mitigation |
|----------|-----------|-------------|------------|
| Database storage growth (tts_jobs table) | 🟡 MEDIUM | Low ($1-5/month for 10K jobs) | Cleanup old completed jobs after 30 days |
| Increased database query costs | 🟢 LOW | Negligible | Indexes prevent full table scans |

### 11.5 Operational Risks

**Operational Concerns**:

| Risk | Impact | Mitigation |
|------|--------|------------|
| TTS background processor not running | Jobs stuck in 'pending' | - Health check for processor<br>- Alert if no jobs processed in 10 minutes |
| Database migration failure | Service down | - Test migration on dev/staging<br>- Backup before migration<br>- Rollback script ready |
| Worker/TTS version mismatch | Incompatible API | - Versioned API endpoints<br>- Backward compatibility during transition |

### 11.6 Data Quality Risks

**Data Quality Concerns**:

| Risk | Description | Impact | Mitigation |
|------|-------------|--------|------------|
| Stale job status (cache issues) | Worker sees outdated status | Incorrect behavior | No caching - always query database |
| Incomplete audio files in storage | TTS writes partial file before crash | Failed episodes | Validate file exists and has size >0 before completing job |

---

## 12. Testing Plan

### 12.1 Unit Tests

**Test Coverage Requirements**: ≥90% for service layer

See section 4.2 for detailed unit test cases.

### 12.2 Integration Tests

**Test Coverage Requirements**: ≥85% for API endpoints

See section 4.2 for detailed integration test cases.

### 12.3 End-to-End Tests

**E2E Test Scenarios**:

```python
# tests/e2e/test_async_tts_full_episode.py

@pytest.mark.e2e
@pytest.mark.asyncio
async def test_full_episode_generation_with_async_tts(
    db_session,
    tts_service,
    worker_service,
):
    """
    Test complete episode generation using async TTS pattern.

    This test validates the entire pipeline:
    1. Episode created with multiple segments
    2. Scripts generated for each segment
    3. TTS jobs submitted for each segment (async)
    4. Worker polls until all jobs complete
    5. Audio files retrieved from storage
    6. Episode concatenation completes
    """
    # 1. Create episode with 5 segments
    episode = await create_test_episode(db_session, num_segments=5)

    # 2. Generate scripts
    await script_generation_service.generate_episode_scripts(db_session, episode.episode_id)

    # 3. Trigger audio generation (async)
    start_time = time.time()
    await audio_generation_service.generate_episode_audio(db_session, episode.episode_id)
    total_duration = time.time() - start_time

    # 4. Verify all segments have audio
    segments = await db_session.execute(
        select(EpisodeSegment).where(EpisodeSegment.episode_id == episode.episode_id)
    )
    segments = segments.scalars().all()

    for segment in segments:
        assert segment.status == 'audio_ready'
        assert segment.audio_file_path is not None

        # Verify audio file exists
        audio_exists = await storage_service.file_exists(segment.audio_file_path)
        assert audio_exists

    # 5. Verify performance improvement (async should be faster than 5 * 90s = 450s)
    # With 3 concurrent TTS jobs, expect ~150s (3 batches of 90s each)
    assert total_duration < 200, f"Episode took {total_duration}s (expected <200s with async)"

    # 6. Verify episode concatenation completes
    await audio_concatenation_service.concatenate_episode_audio(db_session, episode.episode_id)

    await db_session.refresh(episode)
    assert episode.status == 'completed'
    assert episode.audio_file_path is not None
```

### 12.4 Performance Tests

**Performance Test Requirements**:

```python
# tests/performance/test_async_tts_performance.py

@pytest.mark.performance
@pytest.mark.asyncio
async def test_concurrent_segment_generation_performance(db_session, tts_service):
    """Test async TTS handles concurrent segments efficiently"""
    # Create 10 segments
    segments = await create_test_segments(db_session, count=10)

    # Submit all jobs concurrently
    start_time = time.time()
    job_ids = await asyncio.gather(*[
        submit_tts_job(db_session, segment.segment_id)
        for segment in segments
    ])
    submission_duration = time.time() - start_time

    # Verify submission is fast (all 10 jobs in <1s total)
    assert submission_duration < 1.0, f"Job submission took {submission_duration}s (expected <1s)"

    # Poll all jobs concurrently
    start_time = time.time()
    results = await asyncio.gather(*[
        poll_tts_job_until_complete(db_session, job_id)
        for job_id in job_ids
    ])
    polling_duration = time.time() - start_time

    # Verify all jobs completed
    assert all(r['status'] == 'completed' for r in results)

    # With max 3 concurrent TTS jobs, expect ~300s (4 batches: 3+3+3+1)
    # Allow some overhead
    assert polling_duration < 350, f"Polling took {polling_duration}s (expected <350s)"


@pytest.mark.performance
@pytest.mark.asyncio
async def test_database_polling_overhead(db_session):
    """Test polling doesn't create database bottleneck"""
    # Create job
    job_id = await create_tts_job(db_session, ...)

    # Simulate 100 poll requests (2 seconds apart = 200s of polling)
    query_times = []

    for _ in range(100):
        start_time = time.time()
        status = await get_tts_job_status(db_session, job_id)
        query_time = (time.time() - start_time) * 1000  # ms
        query_times.append(query_time)

    # Verify average query time is fast (<10ms)
    avg_query_time = sum(query_times) / len(query_times)
    assert avg_query_time < 10, f"Average query time {avg_query_time}ms (expected <10ms)"

    # Verify no query took excessively long (p99 <50ms)
    p99_query_time = sorted(query_times)[98]  # 99th percentile
    assert p99_query_time < 50, f"P99 query time {p99_query_time}ms (expected <50ms)"
```

### 12.5 Security Tests

**Security Test Coverage**:

```python
# tests/security/test_tts_job_security.py

@pytest.mark.security
@pytest.mark.asyncio
async def test_tts_job_isolation_between_users(db_session, client):
    """Test users cannot access other users' TTS jobs"""
    # Create two users with separate episodes
    user1 = await create_test_user(db_session, email="user1@example.com")
    user2 = await create_test_user(db_session, email="user2@example.com")

    episode1 = await create_test_episode(db_session, user_id=user1.id)
    episode2 = await create_test_episode(db_session, user_id=user2.id)

    segment1 = episode1.segments[0]
    segment2 = episode2.segments[0]

    # User1 creates TTS job
    job1_id = await create_tts_job(db_session, segment1.segment_id, ...)

    # User2 tries to access User1's job
    response = await client.get(
        f"/api/v1/tts/jobs/{job1_id}",
        headers={"Authorization": f"Bearer {user2.token}"}
    )

    # Should be forbidden (not their segment)
    assert response.status_code == 403


@pytest.mark.security
@pytest.mark.asyncio
async def test_storage_path_traversal_prevention(db_session):
    """Test malicious audio_file_path cannot escape storage directory"""
    job = await create_test_tts_job(db_session)

    # Attempt path traversal
    malicious_path = "../../etc/passwd"

    with pytest.raises(ValueError, match="Invalid audio file path"):
        await complete_tts_job(
            db_session,
            job.job_id,
            audio_file_path=malicious_path,  # Should be rejected
            audio_duration_seconds=10.0,
            audio_file_size_bytes=1000,
        )
```

### 12.6 Test Data & Fixtures

See section 4.3 for test fixtures.

---

## 13. Alternatives Considered

### 13.1 Alternative Approaches

**Alternative 1: Keep Synchronous Pattern with Streaming Response**

**Approach**:
- Keep current HTTP request-response pattern
- Use HTTP streaming (chunked transfer encoding)
- Stream audio chunks as generated

**Pros**:
- ✅ Simpler architecture (no job queue)
- ✅ No database table required
- ✅ No polling overhead

**Cons**:
- ❌ Still ties up HTTP connection for 30-90s
- ❌ Worker still blocked during generation
- ❌ Connection failures still lose work
- ❌ Cannot queue jobs or prioritize

**Decision**: ❌ Rejected
**Reasoning**: Doesn't solve core problems of long connections and worker blocking. Streaming adds complexity without meaningful benefits.

---

**Alternative 2: WebSockets for Real-Time Updates**

**Approach**:
- Worker opens WebSocket connection to TTS service
- TTS service sends progress updates (0%, 25%, 50%, 75%, 100%)
- TTS service sends audio path when completed

**Pros**:
- ✅ Real-time progress updates
- ✅ No HTTP polling overhead
- ✅ Bidirectional communication

**Cons**:
- ❌ More complex than job queue (WebSocket management, reconnection logic)
- ❌ Still requires job tracking database for state persistence
- ❌ WebSocket connections can fail, same as HTTP
- ❌ Overkill for simple status polling (pending → completed)

**Decision**: ❌ Rejected
**Reasoning**: Complexity not justified by benefits. Polling every 2 seconds is simple and sufficient for TTS jobs (30-90s duration).

---

**Alternative 3: Message Queue (RabbitMQ/Redis Queue)**

**Approach**:
- Worker publishes TTS job to message queue (RabbitMQ, Redis, SQS)
- TTS service consumes jobs from queue
- TTS service publishes completion message back to worker

**Pros**:
- ✅ Industry-standard async pattern
- ✅ Built-in retry and dead-letter queues
- ✅ Horizontal scalability (multiple TTS workers)
- ✅ No polling overhead (event-driven)

**Cons**:
- ❌ Additional infrastructure (RabbitMQ/Redis cluster)
- ❌ More operational complexity (queue monitoring, management)
- ❌ Requires message broker reliability (another failure point)
- ❌ Overkill for single TTS service (no multi-worker need yet)

**Decision**: ⏸️ Deferred
**Reasoning**: Better solution long-term, but premature for current scale. Database job queue is simpler and sufficient for single TTS service. Revisit when scaling to multiple TTS workers.

---

**Alternative 4: Server-Sent Events (SSE)**

**Approach**:
- Worker submits job, receives job_id
- Worker opens SSE connection: `GET /jobs/{job_id}/events`
- TTS service sends progress updates via SSE
- Worker receives `completed` event with audio path

**Pros**:
- ✅ Real-time updates without polling
- ✅ Simpler than WebSockets (HTTP-based, one-way)
- ✅ Browser-compatible (future UI benefit)

**Cons**:
- ❌ Still requires long-lived HTTP connection
- ❌ Connection failures require reconnection logic
- ❌ More complex than polling (SSE handling, reconnection)
- ❌ Doesn't solve core issue of connection dependency

**Decision**: ❌ Rejected
**Reasoning**: Reduces polling but doesn't eliminate connection dependency. Polling is simpler and equally effective for 30-90s jobs.

---

**Alternative 5: Direct Shared Storage Without Job Queue**

**Approach**:
- Worker writes job parameters to shared storage (file or S3)
- TTS service monitors storage directory for new job files
- TTS service generates audio, writes to storage
- Worker polls storage directory for output file

**Pros**:
- ✅ No database required
- ✅ Fully decoupled via filesystem/S3

**Cons**:
- ❌ File-based state management is fragile (race conditions, cleanup)
- ❌ No job status tracking (pending, processing, failed)
- ❌ Difficult error handling and retry logic
- ❌ No observability (can't see job status in database)
- ❌ Filesystem polling less efficient than database queries

**Decision**: ❌ Rejected
**Reasoning**: File-based state is anti-pattern compared to database. Loses observability, reliability, and error handling capabilities.

### 13.2 Design Trade-offs

**Trade-off Summary**:

| Decision | Chosen Approach | Rejected Alternative | Rationale |
|----------|----------------|---------------------|-----------|
| State Management | Database job queue | Message queue (RabbitMQ) | Simpler, no new infrastructure, sufficient for single TTS service |
| Communication Pattern | HTTP polling | WebSockets/SSE | Simpler, works with existing HTTP infrastructure, adequate for 30-90s jobs |
| Job Tracking | Database table (tts_jobs) | File-based state | Database provides ACID guarantees, observability, and query capabilities |
| Progress Updates | Status enum (pending/processing/completed) | Percentage progress | Simpler, TTS generation doesn't have meaningful intermediate progress |
| Retry Mechanism | Database retry_count | Message queue retry | Explicit control, visible in database, no hidden queue behavior |

---

## 14. Living Documentation Updates

### 14.1 Documentation Impact Analysis

**Documents Requiring Updates**:

| Document | Update Required | Changes Needed |
|----------|----------------|----------------|
| `docs/db_datamodel.md` | ✅ YES | Add tts_jobs table schema with full column descriptions |
| `docs/api-design.md` | ✅ YES | Add TTS Job Management endpoints (POST /jobs, GET /jobs/{id}) |
| `CLAUDE.md` | ✅ YES | Update TTS usage examples to show async pattern |
| `docs/architecture.md` | ✅ YES | Update with async TTS job architecture diagram |
| `docs/observability-guide.md` | ✅ YES | Add TTS job logging patterns |
| `docs/NETWORK_ISOLATION_FIX.md` | ⏸️ MAYBE | Note that async pattern improves resilience to network issues |
| `README.md` | ⏸️ MAYBE | Update feature list if highlighting async architecture |

### 14.2 Documentation Update Checklist

**Pre-Implementation**:
- [ ] Review all affected documents before starting
- [ ] Confirm tts_jobs schema aligns with `docs/db_datamodel.md` standards
- [ ] Verify API design matches `docs/api-design.md` conventions

**During Implementation**:
- [ ] Update `docs/db_datamodel.md` after Alembic migration
- [ ] Add TTS job endpoints to `docs/api-design.md`
- [ ] Add async TTS examples to `CLAUDE.md`
- [ ] Update architecture diagrams in `docs/architecture.md`
- [ ] Update observability patterns in `docs/observability-guide.md`

**Post-Implementation**:
- [ ] Verify all documentation changes committed with code
- [ ] Run documentation validation (check for broken links)
- [ ] Update `docs/project_roadmap.md` - mark Task 0.6 as ✅ COMPLETED

### 14.3 Specific Documentation Changes

**`docs/db_datamodel.md` Changes**:

```markdown
### 5.X TTS Jobs (`tts_jobs`)

**Purpose**: Track asynchronous TTS audio generation jobs for episode segments.

**Key Columns**:
- `job_id` (INTEGER, PK): Unique job identifier
- `segment_id` (INTEGER, FK → episode_segments): Associated segment
- `status` (VARCHAR(50)): Job state (pending, processing, completed, failed)
- `script_text` (TEXT): Multi-speaker script for generation (with "Speaker N:" markers)
- `voice_files` (JSONB): Array of voice sample filenames
- `num_speakers` (INTEGER): Number of speakers in script
- `language_code` (VARCHAR(10)): Language for TTS (default: 'en')
- `audio_file_path` (TEXT): S3 URI or local path to generated audio (set when status='completed')
- `audio_duration_seconds` (FLOAT): Duration of generated audio
- `audio_file_size_bytes` (BIGINT): File size of generated audio
- `error_message` (TEXT): Human-readable error (set when status='failed')
- `error_details` (JSONB): Detailed error context for debugging
- `retry_count` (INTEGER): Number of retry attempts (default: 0)
- `max_retries` (INTEGER): Maximum retries allowed (default: 3)
- `generation_start_time` (TIMESTAMP): When TTS processing started
- `generation_end_time` (TIMESTAMP): When TTS processing completed/failed
- `generation_duration_seconds` (FLOAT): Time taken for generation
- `created_at` (TIMESTAMP): Job creation timestamp
- `updated_at` (TIMESTAMP): Last status update

**Indexes**:
```sql
CREATE INDEX idx_tts_jobs_segment_id ON tts_jobs(segment_id);
CREATE INDEX idx_tts_jobs_status ON tts_jobs(status);
CREATE INDEX idx_tts_jobs_created_at ON tts_jobs(created_at);
```

**Constraints**:
- Status must be one of: 'pending', 'processing', 'completed', 'failed'
- Foreign key to episode_segments with ON DELETE CASCADE

**Status State Machine**:
```
pending → processing → completed
         ↓
         failed → (retry) → pending (if retry_count < max_retries)
```

**Usage**:
- Worker creates job with status='pending' and receives job_id immediately
- TTS service background processor picks up pending jobs and marks 'processing'
- TTS service completes job by setting status='completed' and audio_file_path
- Worker polls job_id until status is terminal ('completed' or 'failed')

**Related Tables**:
- `episode_segments`: One-to-many (one segment can have multiple job attempts due to retries)
```

**`docs/api-design.md` Changes**:

```markdown
## 9. TTS Job Management

### 9.1 Create TTS Job

**Endpoint**: `POST /api/v1/tts/jobs`

**Description**: Submit TTS audio generation job (async, non-blocking).

**Authentication**: Internal service-to-service (no user auth required)

**Request Body**:
```json
{
  "segment_id": 456,
  "script_text": "Speaker 0: Welcome!\nSpeaker 1: Thanks!",
  "voice_files": ["voice1.wav", "voice2.wav"],
  "num_speakers": 2,
  "language_code": "en"
}
```

**Response** (202 Accepted):
```json
{
  "job_id": 789,
  "segment_id": 456,
  "status": "pending",
  "created_at": "2025-10-30T10:00:00Z",
  "updated_at": "2025-10-30T10:00:00Z"
}
```

**Errors**:
- `400 Bad Request`: Invalid segment_id or voice_files empty
- `500 Internal Server Error`: Database failure

---

### 9.2 Get TTS Job Status

**Endpoint**: `GET /api/v1/tts/jobs/{job_id}`

**Description**: Poll TTS job status and retrieve audio file path when completed.

**Authentication**: Internal service-to-service

**Response** (200 OK):
```json
{
  "job_id": 789,
  "segment_id": 456,
  "status": "completed",
  "audio_file_path": "/output/episodes/123/segment_456.wav",
  "audio_duration_seconds": 45.3,
  "audio_file_size_bytes": 2500000,
  "error_message": null,
  "retry_count": 0,
  "created_at": "2025-10-30T10:00:00Z",
  "updated_at": "2025-10-30T10:01:30Z"
}
```

**Possible Status Values**:
- `pending`: Job created, waiting for TTS processor
- `processing`: Audio being generated
- `completed`: Audio ready, audio_file_path available
- `failed`: Generation failed, error_message available

**Errors**:
- `404 Not Found`: Job ID not found
- `500 Internal Server Error`: Database failure

---

### 9.3 Retry TTS Job

**Endpoint**: `POST /api/v1/tts/jobs/{job_id}/retry`

**Description**: Retry a failed TTS job (resets status to 'pending').

**Authentication**: Internal service-to-service

**Requirements**:
- Job must be in 'failed' status
- retry_count must be < max_retries

**Response** (200 OK):
```json
{
  "job_id": 789,
  "segment_id": 456,
  "status": "pending",
  "retry_count": 1,
  "error_message": null,
  "created_at": "2025-10-30T10:00:00Z",
  "updated_at": "2025-10-30T10:05:00Z"
}
```

**Errors**:
- `400 Bad Request`: Job not in 'failed' status or max retries exceeded
- `404 Not Found`: Job ID not found
```

**`CLAUDE.md` Changes**:

```markdown
## TTS Service Usage (Async Pattern)

**Right**:
```python
# 1. Submit TTS job (non-blocking)
job_id = await tts_client.submit_audio_generation_job(
    segment_id=segment.segment_id,
    script_text=segment.script_text,
    voice_files=voice_files,
    num_speakers=len(voice_files),
)

# 2. Poll for completion (or process other segments)
status = await tts_client.poll_job_completion(
    job_id,
    poll_interval=2,
    max_wait=300,
)

# 3. Retrieve audio path
segment.audio_file_path = status["audio_file_path"]
await db.commit()
```

**Wrong**:
```python
# ❌ Don't block on HTTP response
audio_bytes = await tts_client.generate_audio_sync(...)  # Old sync pattern

# ❌ Don't submit job without polling
job_id = await tts_client.submit_job(...)  # Submitted but never checked!
```

### TTS Job Retry Logic

**Right**:
```python
try:
    status = await tts_client.poll_job_completion(job_id)
except TTSJobError as e:
    # Check if retry possible
    job = await db.get(TTSJob, job_id)

    if job.can_retry:
        logger.info("tts_job_retry", job_id=job_id)
        await tts_job_service.retry_tts_job(db, job_id)

        # Retry polling
        status = await tts_client.poll_job_completion(job_id)
    else:
        # Max retries exceeded, fail segment
        raise
```

**Wrong**:
```python
# ❌ Don't retry without checking retry_count
await retry_tts_job(db, job_id)  # May exceed max_retries

# ❌ Don't ignore failed jobs
try:
    status = await poll_job_completion(job_id)
except TTSJobError:
    pass  # Silent failure!
```
```

### 14.4 Documentation Maintenance Responsibility

**Documentation Ownership**:
- **Developer Implementing Feature**: Responsible for updating all affected docs
- **AI Code Review Stage**: Validates documentation completeness
- **Human Review (if required)**: Final verification of documentation accuracy

**Documentation Quality Gates**:
- ✅ All affected documents identified in design doc
- ✅ Documentation updated in same PR as code
- ✅ Documentation changes reviewed by AI agent (coherence, accuracy)
- ✅ No broken links or references
- ✅ Examples tested and verified

---

## 15. Implementation Checklist

### 15.1 Pre-Implementation

**Before Writing Code**:
- [ ] Design document reviewed and approved (Status: DRAFT)
- [ ] All TDD tests written (🔴 RED phase complete)
- [ ] Database schema validated against `docs/db_datamodel.md`
- [ ] API endpoints documented in `docs/api-design.md`
- [ ] Development environment ready (database, TTS service running)

### 15.2 Implementation Tasks

**Core Implementation** (🟢 GREEN phase):
- [ ] Create `backend/app/models/tts_job.py` with TTSJob model
- [ ] Create `backend/app/services/tts_job_service.py` with job management functions
- [ ] Create Alembic migration for tts_jobs table
- [ ] Update `backend/app/models/episode.py` to add tts_jobs relationship
- [ ] Create `tts_service/api_endpoints/tts_jobs.py` with async job endpoints
- [ ] Create `tts_service/background/job_processor.py` for background worker
- [ ] Update `tts_service/core/vibevoice_client.py` to write audio to shared storage
- [ ] Update `backend/app/services/tts_client.py` to use async job pattern
- [ ] Update `backend/app/services/audio_generation_service.py` to use async pattern
- [ ] Add structured logging for all TTS job lifecycle events
- [ ] Add job status validation and state machine enforcement

### 15.3 Testing Tasks

**Test Implementation**:
- [ ] All unit tests passing (🟢 GREEN phase)
- [ ] All integration tests passing
- [ ] E2E test with real TTS service and async workflow passing
- [ ] Performance test (concurrent segments) passing
- [ ] Security tests (job isolation) passing
- [ ] Test coverage ≥80% verified with `pytest --cov`

### 15.4 Refactoring Tasks

**Code Quality** (🔵 REFACTOR phase):
- [ ] Extract common TTS job status checks to utility functions
- [ ] Optimize database queries with appropriate indexes
- [ ] Add type hints to all functions
- [ ] Run `black` formatter on all new files
- [ ] Run `ruff` linter and fix all issues
- [ ] Run `mypy` type checker and fix all issues

### 15.5 Documentation Tasks

**Documentation Updates**:
- [ ] Update `docs/db_datamodel.md` with tts_jobs table
- [ ] Update `docs/api-design.md` with TTS job endpoints
- [ ] Update `CLAUDE.md` with async TTS usage examples
- [ ] Update `docs/architecture.md` with async architecture diagrams
- [ ] Update `docs/observability-guide.md` with TTS job logging patterns
- [ ] Update `docs/project_roadmap.md` - mark Task 0.6 as COMPLETED
- [ ] Add docstrings to all public functions
- [ ] Add inline comments for state machine logic

### 15.6 Deployment Checklist

**Deployment Preparation**:
- [ ] Alembic migration tested on development database
- [ ] Alembic migration tested on staging database (if available)
- [ ] Database backup created before migration
- [ ] Rollback script tested
- [ ] TTS background job processor deployed and running
- [ ] Health checks for TTS job processor implemented
- [ ] Shared storage directory (/output) configured and accessible
- [ ] Old sync endpoint marked as deprecated (if keeping temporarily)

### 15.7 Post-Deployment Validation

**Production Verification**:
- [ ] API endpoints accessible (POST /jobs, GET /jobs/{id})
- [ ] TTS jobs created successfully for test segment
- [ ] Background job processor picking up pending jobs
- [ ] Audio files written to shared storage successfully
- [ ] Worker polling and retrieving completed jobs
- [ ] Job status transitions working correctly
- [ ] Structured logs appearing with correct job_id correlation
- [ ] No errors in application logs
- [ ] Database migration applied successfully
- [ ] Rollback procedure documented and tested

### 15.8 Success Criteria Validation

**Final Acceptance**:
- [ ] ✅ Job submission latency <100ms
- [ ] ✅ Worker can process multiple segments concurrently
- [ ] ✅ Network interruptions don't cause work loss
- [ ] ✅ Audio files successfully written to shared storage
- [ ] ✅ Job status polling completes within expected time
- [ ] ✅ Test coverage ≥80%
- [ ] ✅ All unit, integration, and E2E tests passing
- [ ] ✅ Documentation updated and reviewed
- [ ] ✅ No critical or high-severity bugs
- [ ] ✅ Feature working in production environment

---

## 16. Appendix

### 16.1 Glossary

**Terms and Definitions**:

| Term | Definition |
|------|------------|
| **TTS Job** | Asynchronous audio generation request tracked in database |
| **Job Status** | State of TTS job (pending, processing, completed, failed) |
| **Polling** | Repeatedly checking job status until terminal state reached |
| **Shared Storage** | MinIO or local /output directory accessible by both worker and TTS service |
| **Job Processor** | Background worker in TTS service that processes pending jobs |
| **Terminal State** | Job status that requires no further processing (completed or failed beyond retries) |
| **Retry Count** | Number of times a failed job has been retried |
| **Job ID** | Unique identifier for TTS job (primary key) |

### 16.2 References

**External Documentation**:
- [FastAPI Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/)
- [SQLAlchemy Async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [PostgreSQL FOR UPDATE SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE)

**Internal Documentation**:
- `docs/db_datamodel.md` - Database schema reference
- `docs/api-design.md` - REST API design patterns
- `docs/architecture.md` - System architecture overview
- `docs/observability-guide.md` - Logging and monitoring standards
- `docs/NETWORK_ISOLATION_FIX.md` - TTS network connectivity fix
- `CLAUDE.md` - AI development guidelines

### 16.3 Change Log

**Document Version History**:

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-10-30 | Claude AI | Initial draft based on TTS service root cause analysis |

### 16.4 Approval

**Review and Approval**:

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Author | Claude AI | 2025-10-30 | |
| Technical Reviewer | [Reviewer Name] | YYYY-MM-DD | |
| Product Owner | [Owner Name] | YYYY-MM-DD | |

**Approval Status**: ⏸️ DRAFT - PENDING REVIEW

---

**END OF DESIGN DOCUMENT**
