# DD-16 Implementation Prompt: Async TTS Job Architecture

**Design Document**: `docs/design/DD-16-Async-TTS-Job-Architecture.md`
**Status**: Ready for Implementation
**Complexity**: High
**Estimated Duration**: 8-12 hours
**Prerequisites**: TTS service fully functional, network isolation fixed

---

## ⚠️ CRITICAL REQUIREMENTS

### 🔴 MANDATORY: Database Documentation Update

**BEFORE STARTING IMPLEMENTATION:**

When you implement the `tts_jobs` table schema, you **MUST** update `docs/db_datamodel.md`:

1. **Add `tts_jobs` table documentation** in the appropriate section
2. **Update the table count** in the header (currently 33 tables → will be 34 tables)
3. **Document all columns** with types, constraints, and purposes
4. **Document foreign key relationships** to `episode_segments`
5. **Add indexes** to the documentation
6. **Include the status enum** values and their meanings

**Verification Steps:**
```bash
# After creating the migration, verify documentation update:
grep -n "tts_jobs" docs/db_datamodel.md
# Should return multiple lines with table documentation

# Verify table count updated:
head -n 20 docs/db_datamodel.md | grep "tables"
# Should show updated count
```

**This is NOT optional** - the database documentation is the single source of truth for the data model. Failure to update it will result in implementation rejection during code review.

---

## Implementation Overview

You are implementing an **async job-based architecture** for TTS audio generation to replace the current synchronous HTTP blocking pattern.

### Current Problem
- Worker blocks for 30-90 seconds per segment waiting for audio
- Large audio files transferred via HTTP response body
- No visibility into generation progress
- Connection failures lose all work
- Cannot queue or prioritize jobs

### Solution Architecture
- Worker submits TTS job → receives `job_id` → polls for completion → retrieves file path
- New `tts_jobs` table tracks job state with status machine
- Shared storage (`/output` directory) for audio files
- MinIO integration for production scalability
- Full retry and error recovery capability

---

## Phase 1: Database Schema and Migrations (TDD)

### 🔴 Step 1A: Update Database Documentation FIRST

**Before writing any code**, update `docs/db_datamodel.md`:

```markdown
## Audio Generation Tables

### tts_jobs
Tracks TTS audio generation jobs with async job pattern.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| job_id | SERIAL | PRIMARY KEY | Unique job identifier |
| segment_id | INTEGER | NOT NULL, FK → episode_segments(segment_id) ON DELETE CASCADE | Episode segment for this job |
| status | VARCHAR(50) | NOT NULL, DEFAULT 'pending', CHECK IN ('pending', 'processing', 'completed', 'failed') | Current job status |
| script_text | TEXT | NOT NULL | Script text to synthesize |
| voice_files | JSONB | NOT NULL | Array of voice file configurations |
| num_speakers | INTEGER | NOT NULL, DEFAULT 1 | Number of speakers (1-4) |
| language_code | VARCHAR(10) | NOT NULL, DEFAULT 'en' | Language code (en, es, fr, etc.) |
| audio_file_path | TEXT | NULL | Path to generated audio file (NULL until completed) |
| audio_duration_seconds | FLOAT | NULL | Duration of audio in seconds |
| audio_file_size_bytes | BIGINT | NULL | File size in bytes |
| error_message | TEXT | NULL | Error message if failed |
| error_details | JSONB | NULL | Detailed error information |
| retry_count | INTEGER | NOT NULL, DEFAULT 0 | Number of retry attempts |
| max_retries | INTEGER | NOT NULL, DEFAULT 3 | Maximum retry attempts allowed |
| submitted_at | TIMESTAMP | NOT NULL, DEFAULT NOW() | Job submission timestamp |
| started_at | TIMESTAMP | NULL | Processing start timestamp |
| completed_at | TIMESTAMP | NULL | Completion timestamp |
| processing_time_seconds | FLOAT | NULL | Total processing time |
| created_at | TIMESTAMP | NOT NULL, DEFAULT NOW() | Record creation timestamp |
| updated_at | TIMESTAMP | NOT NULL, DEFAULT NOW() | Last update timestamp |

**Indexes:**
- `idx_tts_jobs_status` on `(status)` - Query jobs by status
- `idx_tts_jobs_segment_id` on `(segment_id)` - Lookup jobs by segment
- `idx_tts_jobs_submitted_at` on `(submitted_at)` - Time-based queries

**Status State Machine:**
```
pending → processing → completed
                    ↘ failed (with retry_count < max_retries) → pending (retry)
                    ↘ failed (with retry_count >= max_retries) → failed (terminal)
```

**Foreign Keys:**
- `segment_id` → `episode_segments(segment_id)` ON DELETE CASCADE
```

**Also update the header:**
```markdown
# PodForger Database Schema

**Last Updated**: 2025-10-30
**Schema Version**: 0.2.0
**Total Tables**: 34  # ← INCREMENT FROM 33
```

### Step 1B: Write Tests for tts_jobs Table (RED Phase)

**File**: `tests/integration/database/test_tts_jobs_schema.py`

```python
"""
Integration tests for tts_jobs table schema.
These tests verify the database schema constraints and relationships.
"""
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from datetime import datetime


@pytest.mark.asyncio
async def test_tts_jobs_table_exists(test_db: AsyncSession):
    """Verify tts_jobs table exists with all required columns"""
    result = await test_db.execute(text("""
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_name = 'tts_jobs'
        ORDER BY ordinal_position
    """))
    columns = {row[0]: row for row in result.fetchall()}

    # Verify key columns exist
    assert "job_id" in columns
    assert "segment_id" in columns
    assert "status" in columns
    assert "script_text" in columns
    assert "voice_files" in columns
    assert "audio_file_path" in columns
    assert "error_message" in columns
    assert "retry_count" in columns
    assert columns["status"][3] == "'pending'::character varying"  # Default value


@pytest.mark.asyncio
async def test_tts_jobs_status_constraint(test_db: AsyncSession):
    """Verify status column has CHECK constraint for valid values"""
    # Valid status - should succeed
    await test_db.execute(text("""
        INSERT INTO tts_jobs (segment_id, script_text, voice_files, status)
        VALUES (1, 'Test script', '["voice1.wav"]', 'pending')
    """))
    await test_db.commit()

    # Invalid status - should fail
    with pytest.raises(Exception) as exc_info:
        await test_db.execute(text("""
            INSERT INTO tts_jobs (segment_id, script_text, voice_files, status)
            VALUES (1, 'Test script', '["voice1.wav"]', 'invalid_status')
        """))
        await test_db.commit()

    assert "violates check constraint" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_tts_jobs_foreign_key_cascade(test_db: AsyncSession):
    """Verify CASCADE delete when episode_segment is deleted"""
    # Create segment
    segment_result = await test_db.execute(text("""
        INSERT INTO episode_segments (episode_id, segment_type, position_in_episode)
        VALUES (1, 'topic', 1)
        RETURNING segment_id
    """))
    segment_id = segment_result.fetchone()[0]

    # Create TTS job
    await test_db.execute(text("""
        INSERT INTO tts_jobs (segment_id, script_text, voice_files)
        VALUES (:segment_id, 'Test', '["voice.wav"]')
    """), {"segment_id": segment_id})
    await test_db.commit()

    # Verify job exists
    result = await test_db.execute(text(
        "SELECT COUNT(*) FROM tts_jobs WHERE segment_id = :segment_id"
    ), {"segment_id": segment_id})
    assert result.scalar() == 1

    # Delete segment
    await test_db.execute(text(
        "DELETE FROM episode_segments WHERE segment_id = :segment_id"
    ), {"segment_id": segment_id})
    await test_db.commit()

    # Verify job was CASCADE deleted
    result = await test_db.execute(text(
        "SELECT COUNT(*) FROM tts_jobs WHERE segment_id = :segment_id"
    ), {"segment_id": segment_id})
    assert result.scalar() == 0


@pytest.mark.asyncio
async def test_tts_jobs_indexes_exist(test_db: AsyncSession):
    """Verify required indexes exist for performance"""
    result = await test_db.execute(text("""
        SELECT indexname FROM pg_indexes
        WHERE tablename = 'tts_jobs'
    """))
    indexes = [row[0] for row in result.fetchall()]

    assert "idx_tts_jobs_status" in indexes
    assert "idx_tts_jobs_segment_id" in indexes
    assert "idx_tts_jobs_submitted_at" in indexes


@pytest.mark.asyncio
async def test_tts_jobs_retry_logic(test_db: AsyncSession):
    """Verify retry_count and max_retries behavior"""
    # Create job with custom max_retries
    await test_db.execute(text("""
        INSERT INTO tts_jobs (segment_id, script_text, voice_files, max_retries)
        VALUES (1, 'Test', '["voice.wav"]', 5)
    """))
    await test_db.commit()

    # Verify defaults
    result = await test_db.execute(text("""
        SELECT retry_count, max_retries FROM tts_jobs WHERE script_text = 'Test'
    """))
    row = result.fetchone()
    assert row[0] == 0  # retry_count defaults to 0
    assert row[1] == 5  # max_retries set to 5
```

**Expected Result**: All tests FAIL (table doesn't exist yet) ✅ RED phase

### Step 1C: Create Alembic Migration (GREEN Phase)

**File**: `backend/database/migrations/versions/0006_add_tts_jobs_table.py`

```python
"""add tts_jobs table for async audio generation

Revision ID: 0006
Revises: 0005
Create Date: 2025-10-30 12:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create tts_jobs table with indexes and constraints"""
    op.create_table(
        'tts_jobs',
        sa.Column('job_id', sa.Integer(), nullable=False, autoincrement=True),
        sa.Column('segment_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='pending'),
        sa.Column('script_text', sa.Text(), nullable=False),
        sa.Column('voice_files', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('num_speakers', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('language_code', sa.String(length=10), nullable=False, server_default='en'),
        sa.Column('audio_file_path', sa.Text(), nullable=True),
        sa.Column('audio_duration_seconds', sa.Float(), nullable=True),
        sa.Column('audio_file_size_bytes', sa.BigInteger(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('error_details', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_retries', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('submitted_at', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('started_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('completed_at', sa.TIMESTAMP(), nullable=True),
        sa.Column('processing_time_seconds', sa.Float(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(), nullable=False, server_default=sa.text('NOW()')),

        sa.PrimaryKeyConstraint('job_id'),
        sa.ForeignKeyConstraint(
            ['segment_id'],
            ['episode_segments.segment_id'],
            ondelete='CASCADE'
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name='tts_jobs_status_check'
        ),
        sa.CheckConstraint(
            'num_speakers >= 1 AND num_speakers <= 4',
            name='tts_jobs_num_speakers_check'
        ),
        sa.CheckConstraint(
            'retry_count >= 0',
            name='tts_jobs_retry_count_check'
        ),
        sa.CheckConstraint(
            'max_retries >= 0',
            name='tts_jobs_max_retries_check'
        ),
    )

    # Create indexes for performance
    op.create_index('idx_tts_jobs_status', 'tts_jobs', ['status'])
    op.create_index('idx_tts_jobs_segment_id', 'tts_jobs', ['segment_id'])
    op.create_index('idx_tts_jobs_submitted_at', 'tts_jobs', ['submitted_at'])

    # Create trigger for updated_at auto-update
    op.execute("""
        CREATE TRIGGER update_tts_jobs_updated_at
        BEFORE UPDATE ON tts_jobs
        FOR EACH ROW
        EXECUTE FUNCTION update_updated_at_column();
    """)


def downgrade() -> None:
    """Drop tts_jobs table and related objects"""
    op.execute("DROP TRIGGER IF EXISTS update_tts_jobs_updated_at ON tts_jobs")
    op.drop_index('idx_tts_jobs_submitted_at', table_name='tts_jobs')
    op.drop_index('idx_tts_jobs_segment_id', table_name='tts_jobs')
    op.drop_index('idx_tts_jobs_status', table_name='tts_jobs')
    op.drop_table('tts_jobs')
```

**Run Migration:**
```bash
cd backend
alembic upgrade head
```

**Expected Result**: All tests PASS ✅ GREEN phase

### Step 1D: Verify Database Documentation (MANDATORY)

**After migration succeeds:**

1. **Verify `docs/db_datamodel.md` was updated** (you did this in Step 1A):
```bash
grep -n "tts_jobs" docs/db_datamodel.md
# Should show table documentation

head -n 20 docs/db_datamodel.md | grep "Total Tables"
# Should show: Total Tables: 34
```

2. **Verify migration matches documentation**:
```bash
# Check that migration columns match documented columns
alembic show 0006
```

3. **Document review checklist**:
- [ ] `tts_jobs` table documented in `docs/db_datamodel.md`
- [ ] Table count updated in header (33 → 34)
- [ ] All columns documented with types and constraints
- [ ] Foreign key relationships documented
- [ ] Indexes documented
- [ ] Status enum values documented
- [ ] State machine diagram included

**If documentation is incomplete, STOP and complete it before proceeding.**

---

## Phase 2: SQLAlchemy Models (TDD)

### Step 2A: Write Tests for TTSJob Model (RED Phase)

**File**: `tests/unit/models/test_tts_job_model.py`

```python
"""Unit tests for TTSJob SQLAlchemy model"""
import pytest
from datetime import datetime
from backend.app.models.tts_job import TTSJob
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_create_tts_job_with_required_fields(test_db: AsyncSession):
    """Should create TTSJob with only required fields"""
    job = TTSJob(
        segment_id=123,
        script_text="Hello world",
        voice_files=["voice1.wav"]
    )
    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    assert job.job_id is not None
    assert job.status == "pending"
    assert job.retry_count == 0
    assert job.max_retries == 3
    assert job.num_speakers == 1
    assert job.language_code == "en"
    assert job.submitted_at is not None


@pytest.mark.asyncio
async def test_tts_job_status_transition_to_processing(test_db: AsyncSession):
    """Should transition status from pending to processing"""
    job = TTSJob(segment_id=1, script_text="Test", voice_files=["voice.wav"])
    test_db.add(job)
    await test_db.commit()

    # Transition to processing
    job.mark_as_processing()
    await test_db.commit()
    await test_db.refresh(job)

    assert job.status == "processing"
    assert job.started_at is not None


@pytest.mark.asyncio
async def test_tts_job_mark_as_completed(test_db: AsyncSession):
    """Should mark job as completed with audio metadata"""
    job = TTSJob(segment_id=1, script_text="Test", voice_files=["voice.wav"])
    job.status = "processing"
    job.started_at = datetime.utcnow()
    test_db.add(job)
    await test_db.commit()

    # Mark as completed
    job.mark_as_completed(
        audio_file_path="/output/episode_123_segment_1.wav",
        audio_duration_seconds=45.5,
        audio_file_size_bytes=1024000
    )
    await test_db.commit()
    await test_db.refresh(job)

    assert job.status == "completed"
    assert job.completed_at is not None
    assert job.audio_file_path == "/output/episode_123_segment_1.wav"
    assert job.audio_duration_seconds == 45.5
    assert job.audio_file_size_bytes == 1024000
    assert job.processing_time_seconds is not None
    assert job.processing_time_seconds > 0


@pytest.mark.asyncio
async def test_tts_job_mark_as_failed_with_retry(test_db: AsyncSession):
    """Should mark job as failed and allow retry"""
    job = TTSJob(segment_id=1, script_text="Test", voice_files=["voice.wav"])
    job.status = "processing"
    test_db.add(job)
    await test_db.commit()

    # Mark as failed
    should_retry = job.mark_as_failed(
        error_message="TTS service timeout",
        error_details={"status_code": 504, "timeout": 30}
    )
    await test_db.commit()
    await test_db.refresh(job)

    assert job.status == "failed"
    assert job.error_message == "TTS service timeout"
    assert job.error_details["status_code"] == 504
    assert job.retry_count == 1
    assert should_retry is True  # Can retry (1 < 3)


@pytest.mark.asyncio
async def test_tts_job_max_retries_exceeded(test_db: AsyncSession):
    """Should not allow retry when max_retries exceeded"""
    job = TTSJob(
        segment_id=1,
        script_text="Test",
        voice_files=["voice.wav"],
        max_retries=3
    )
    job.retry_count = 3  # Already at max
    job.status = "processing"
    test_db.add(job)
    await test_db.commit()

    # Mark as failed - should not allow retry
    should_retry = job.mark_as_failed(error_message="Final failure")
    await test_db.commit()
    await test_db.refresh(job)

    assert job.status == "failed"
    assert job.retry_count == 3  # Should NOT increment
    assert should_retry is False  # Cannot retry


@pytest.mark.asyncio
async def test_tts_job_can_retry_property(test_db: AsyncSession):
    """Should correctly report if job can be retried"""
    job = TTSJob(segment_id=1, script_text="Test", voice_files=["voice.wav"])
    test_db.add(job)
    await test_db.commit()

    # Initial state - can retry
    assert job.can_retry() is True

    # After 2 failures - can still retry
    job.retry_count = 2
    assert job.can_retry() is True

    # After 3 failures - cannot retry
    job.retry_count = 3
    assert job.can_retry() is False
```

**Expected Result**: All tests FAIL (model doesn't exist yet) ✅ RED phase

### Step 2B: Implement TTSJob Model (GREEN Phase)

**File**: `backend/app/models/tts_job.py`

```python
"""SQLAlchemy model for TTS jobs"""
from sqlalchemy import Column, Integer, String, Text, Float, BigInteger, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.core.database import Base


class TTSJob(Base):
    """
    TTS audio generation job with async job pattern.

    Tracks the lifecycle of TTS audio generation requests, from submission
    through processing to completion or failure with retry capability.

    Status State Machine:
        pending → processing → completed
                            ↘ failed (retry_count < max_retries) → pending (retry)
                            ↘ failed (retry_count >= max_retries) → failed (terminal)
    """
    __tablename__ = 'tts_jobs'

    # Primary key
    job_id = Column(Integer, primary_key=True, autoincrement=True)

    # Foreign keys
    segment_id = Column(
        Integer,
        ForeignKey('episode_segments.segment_id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )

    # Job configuration
    status = Column(
        String(50),
        nullable=False,
        default='pending',
        index=True
    )
    script_text = Column(Text, nullable=False)
    voice_files = Column(JSONB, nullable=False)
    num_speakers = Column(Integer, nullable=False, default=1)
    language_code = Column(String(10), nullable=False, default='en')

    # Results (NULL until completed)
    audio_file_path = Column(Text, nullable=True)
    audio_duration_seconds = Column(Float, nullable=True)
    audio_file_size_bytes = Column(BigInteger, nullable=True)

    # Error tracking
    error_message = Column(Text, nullable=True)
    error_details = Column(JSONB, nullable=True)

    # Retry logic
    retry_count = Column(Integer, nullable=False, default=0)
    max_retries = Column(Integer, nullable=False, default=3)

    # Timestamps
    submitted_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    started_at = Column(TIMESTAMP, nullable=True)
    completed_at = Column(TIMESTAMP, nullable=True)
    processing_time_seconds = Column(Float, nullable=True)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    segment = relationship("EpisodeSegment", back_populates="tts_jobs")

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name='tts_jobs_status_check'
        ),
        CheckConstraint(
            'num_speakers >= 1 AND num_speakers <= 4',
            name='tts_jobs_num_speakers_check'
        ),
        CheckConstraint(
            'retry_count >= 0',
            name='tts_jobs_retry_count_check'
        ),
        CheckConstraint(
            'max_retries >= 0',
            name='tts_jobs_max_retries_check'
        ),
    )

    def mark_as_processing(self) -> None:
        """Transition job to processing status"""
        self.status = "processing"
        self.started_at = datetime.utcnow()

    def mark_as_completed(
        self,
        audio_file_path: str,
        audio_duration_seconds: float,
        audio_file_size_bytes: int
    ) -> None:
        """Mark job as completed with audio metadata"""
        self.status = "completed"
        self.completed_at = datetime.utcnow()
        self.audio_file_path = audio_file_path
        self.audio_duration_seconds = audio_duration_seconds
        self.audio_file_size_bytes = audio_file_size_bytes

        # Calculate processing time
        if self.started_at:
            delta = self.completed_at - self.started_at
            self.processing_time_seconds = delta.total_seconds()

    def mark_as_failed(
        self,
        error_message: str,
        error_details: dict = None
    ) -> bool:
        """
        Mark job as failed and determine if retry is allowed.

        Args:
            error_message: Human-readable error description
            error_details: Additional error context (optional)

        Returns:
            True if job can be retried, False if max retries exceeded
        """
        self.status = "failed"
        self.error_message = error_message
        self.error_details = error_details or {}
        self.completed_at = datetime.utcnow()

        # Calculate processing time if started
        if self.started_at:
            delta = self.completed_at - self.started_at
            self.processing_time_seconds = delta.total_seconds()

        # Determine if retry is allowed
        if self.can_retry():
            self.retry_count += 1
            return True
        return False

    def can_retry(self) -> bool:
        """Check if job can be retried based on current retry count"""
        return self.retry_count < self.max_retries

    def reset_for_retry(self) -> None:
        """Reset job state for retry attempt"""
        self.status = "pending"
        self.started_at = None
        self.completed_at = None
        self.processing_time_seconds = None
        self.audio_file_path = None
        self.audio_duration_seconds = None
        self.audio_file_size_bytes = None
        # Keep error_message and error_details for debugging

    def __repr__(self) -> str:
        return (
            f"<TTSJob(job_id={self.job_id}, segment_id={self.segment_id}, "
            f"status='{self.status}', retry_count={self.retry_count})>"
        )
```

**Expected Result**: All tests PASS ✅ GREEN phase

### Step 2C: Update EpisodeSegment Model

**File**: `backend/app/models/episode_segment.py`

Add relationship to TTSJob:

```python
from sqlalchemy.orm import relationship

class EpisodeSegment(Base):
    # ... existing code ...

    # Add this relationship
    tts_jobs = relationship(
        "TTSJob",
        back_populates="segment",
        cascade="all, delete-orphan"
    )
```

---

## Phase 3: TTS Service Async API (TDD)

### Step 3A: Write Tests for Job Submission (RED Phase)

**File**: `tests/integration/tts_service/test_job_submission_api.py`

```python
"""Integration tests for TTS job submission API"""
import pytest
from httpx import AsyncClient
from backend.app.main import app


@pytest.mark.asyncio
async def test_submit_tts_job_success(test_db):
    """Should submit TTS job and return job_id"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/tts/jobs",
            json={
                "segment_id": 123,
                "script_text": "Hello world, this is a test.",
                "voice_files": ["voice1.wav"],
                "num_speakers": 1,
                "language_code": "en"
            }
        )

    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data
    assert data["status"] == "pending"
    assert "submitted_at" in data


@pytest.mark.asyncio
async def test_submit_tts_job_multi_speaker(test_db):
    """Should submit multi-speaker TTS job"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/tts/jobs",
            json={
                "segment_id": 456,
                "script_text": "Speaker 1: Hello\\nSpeaker 2: Hi there",
                "voice_files": ["voice1.wav", "voice2.wav"],
                "num_speakers": 2,
                "language_code": "en"
            }
        )

    assert response.status_code == 202
    data = response.json()
    assert data["num_speakers"] == 2
    assert len(data["voice_files"]) == 2


@pytest.mark.asyncio
async def test_submit_tts_job_validation_error(test_db):
    """Should return 422 for invalid request data"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/tts/jobs",
            json={
                "segment_id": 123,
                # Missing required script_text
                "voice_files": ["voice1.wav"]
            }
        )

    assert response.status_code == 422
    data = response.json()
    assert "detail" in data


@pytest.mark.asyncio
async def test_get_job_status_pending(test_db):
    """Should retrieve pending job status"""
    # Submit job first
    async with AsyncClient(app=app, base_url="http://test") as client:
        submit_response = await client.post(
            "/api/v1/tts/jobs",
            json={
                "segment_id": 123,
                "script_text": "Test",
                "voice_files": ["voice.wav"]
            }
        )
        job_id = submit_response.json()["job_id"]

        # Get status
        status_response = await client.get(f"/api/v1/tts/jobs/{job_id}")

    assert status_response.status_code == 200
    data = status_response.json()
    assert data["job_id"] == job_id
    assert data["status"] == "pending"
    assert data["audio_file_path"] is None


@pytest.mark.asyncio
async def test_get_job_status_completed(test_db):
    """Should retrieve completed job with audio metadata"""
    # Create completed job directly in database
    from backend.app.models.tts_job import TTSJob

    job = TTSJob(
        segment_id=123,
        script_text="Test",
        voice_files=["voice.wav"],
        status="completed",
        audio_file_path="/output/test.wav",
        audio_duration_seconds=45.5,
        audio_file_size_bytes=1024000
    )
    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    # Get status via API
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(f"/api/v1/tts/jobs/{job.job_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["audio_file_path"] == "/output/test.wav"
    assert data["audio_duration_seconds"] == 45.5
    assert data["audio_file_size_bytes"] == 1024000


@pytest.mark.asyncio
async def test_get_job_status_not_found(test_db):
    """Should return 404 for non-existent job"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/v1/tts/jobs/99999")

    assert response.status_code == 404
    data = response.json()
    assert "not found" in data["detail"].lower()
```

**Expected Result**: All tests FAIL (endpoints don't exist yet) ✅ RED phase

### Step 3B: Implement TTS Job API Endpoints (GREEN Phase)

**File**: `tts_service/api/v1/jobs.py`

```python
"""TTS job submission and status API endpoints"""
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from datetime import datetime

from backend.app.core.database import get_db
from backend.app.models.tts_job import TTSJob

router = APIRouter(prefix="/api/v1/tts", tags=["TTS Jobs"])


class TTSJobSubmitRequest(BaseModel):
    """Request schema for TTS job submission"""
    segment_id: int = Field(..., description="Episode segment ID")
    script_text: str = Field(..., min_length=1, max_length=50000, description="Script to synthesize")
    voice_files: list[str] = Field(..., min_items=1, max_items=4, description="Voice file paths")
    num_speakers: int = Field(default=1, ge=1, le=4, description="Number of speakers")
    language_code: str = Field(default="en", min_length=2, max_length=10, description="Language code")
    max_retries: int = Field(default=3, ge=0, le=10, description="Maximum retry attempts")


class TTSJobResponse(BaseModel):
    """Response schema for TTS job"""
    job_id: int
    segment_id: int
    status: str
    script_text: str
    voice_files: list[str]
    num_speakers: int
    language_code: str
    audio_file_path: Optional[str]
    audio_duration_seconds: Optional[float]
    audio_file_size_bytes: Optional[int]
    error_message: Optional[str]
    retry_count: int
    max_retries: int
    submitted_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    processing_time_seconds: Optional[float]

    class Config:
        from_attributes = True


@router.post(
    "/jobs",
    response_model=TTSJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Submit TTS job",
    description="""
    Submit a new TTS audio generation job.

    The job is queued and processed asynchronously. Use the returned job_id
    to poll for completion status via GET /jobs/{job_id}.

    **Processing Time**: Typically 10-30 seconds per segment.
    """
)
async def submit_tts_job(
    request: TTSJobSubmitRequest,
    db: AsyncSession = Depends(get_db)
) -> TTSJobResponse:
    """Submit new TTS job for async processing"""
    # Create job record
    job = TTSJob(
        segment_id=request.segment_id,
        script_text=request.script_text,
        voice_files=request.voice_files,
        num_speakers=request.num_speakers,
        language_code=request.language_code,
        max_retries=request.max_retries,
        status="pending"
    )

    db.add(job)
    await db.commit()
    await db.refresh(job)

    return TTSJobResponse.from_orm(job)


@router.get(
    "/jobs/{job_id}",
    response_model=TTSJobResponse,
    summary="Get job status",
    description="""
    Retrieve TTS job status and results.

    Poll this endpoint to check job progress. When status is 'completed',
    the audio_file_path will contain the path to the generated audio file.
    """
)
async def get_job_status(
    job_id: int,
    db: AsyncSession = Depends(get_db)
) -> TTSJobResponse:
    """Get TTS job status and results"""
    result = await db.execute(
        select(TTSJob).where(TTSJob.job_id == job_id)
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"TTS job {job_id} not found"
        )

    return TTSJobResponse.from_orm(job)


@router.get(
    "/jobs",
    response_model=list[TTSJobResponse],
    summary="List jobs",
    description="List TTS jobs with optional filtering by status or segment_id"
)
async def list_jobs(
    status_filter: Optional[str] = None,
    segment_id: Optional[int] = None,
    limit: int = Field(default=100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
) -> list[TTSJobResponse]:
    """List TTS jobs with optional filters"""
    query = select(TTSJob)

    if status_filter:
        query = query.where(TTSJob.status == status_filter)
    if segment_id:
        query = query.where(TTSJob.segment_id == segment_id)

    query = query.order_by(TTSJob.submitted_at.desc()).limit(limit)

    result = await db.execute(query)
    jobs = result.scalars().all()

    return [TTSJobResponse.from_orm(job) for job in jobs]
```

**Register Router in Main App:**

**File**: `tts_service/api_server.py`

```python
from api.v1.jobs import router as jobs_router

app.include_router(jobs_router)
```

**Expected Result**: All tests PASS ✅ GREEN phase

---

## Phase 4: TTS Worker Service (TDD)

### Step 4A: Write Tests for Job Processing (RED Phase)

**File**: `tests/unit/services/test_tts_job_processor.py`

```python
"""Unit tests for TTS job processor worker"""
import pytest
from unittest.mock import AsyncMock, Mock, patch
from backend.app.services.tts_job_processor import TTSJobProcessor


@pytest.mark.asyncio
async def test_process_pending_jobs_success(test_db):
    """Should process pending job successfully"""
    processor = TTSJobProcessor(db=test_db)

    # Mock TTS generation
    with patch('backend.app.services.vibevoice_client.VibeVoiceClient') as mock_client:
        mock_instance = AsyncMock()
        mock_instance.generate_audio_multi_speaker.return_value = "/output/test.wav"
        mock_client.return_value = mock_instance

        # Create pending job
        from backend.app.models.tts_job import TTSJob
        job = TTSJob(
            segment_id=123,
            script_text="Test script",
            voice_files=["voice1.wav"],
            status="pending"
        )
        test_db.add(job)
        await test_db.commit()

        # Process jobs
        processed = await processor.process_pending_jobs(max_jobs=1)

    assert processed == 1
    await test_db.refresh(job)
    assert job.status == "completed"
    assert job.audio_file_path == "/output/test.wav"


@pytest.mark.asyncio
async def test_process_job_failure_with_retry(test_db):
    """Should mark job as failed and allow retry"""
    processor = TTSJobProcessor(db=test_db)

    # Mock TTS generation to fail
    with patch('backend.app.services.vibevoice_client.VibeVoiceClient') as mock_client:
        mock_instance = AsyncMock()
        mock_instance.generate_audio_multi_speaker.side_effect = Exception("TTS timeout")
        mock_client.return_value = mock_instance

        # Create pending job
        from backend.app.models.tts_job import TTSJob
        job = TTSJob(
            segment_id=123,
            script_text="Test",
            voice_files=["voice.wav"],
            status="pending",
            max_retries=3
        )
        test_db.add(job)
        await test_db.commit()

        # Process jobs
        await processor.process_pending_jobs(max_jobs=1)

    await test_db.refresh(job)
    assert job.status == "failed"
    assert job.retry_count == 1
    assert "TTS timeout" in job.error_message


@pytest.mark.asyncio
async def test_process_job_max_retries_exceeded(test_db):
    """Should not retry when max retries exceeded"""
    processor = TTSJobProcessor(db=test_db)

    # Mock TTS generation to fail
    with patch('backend.app.services.vibevoice_client.VibeVoiceClient') as mock_client:
        mock_instance = AsyncMock()
        mock_instance.generate_audio_multi_speaker.side_effect = Exception("Final error")
        mock_client.return_value = mock_instance

        # Create job at max retries
        from backend.app.models.tts_job import TTSJob
        job = TTSJob(
            segment_id=123,
            script_text="Test",
            voice_files=["voice.wav"],
            status="pending",
            retry_count=3,
            max_retries=3
        )
        test_db.add(job)
        await test_db.commit()

        # Process jobs
        await processor.process_pending_jobs(max_jobs=1)

    await test_db.refresh(job)
    assert job.status == "failed"
    assert job.retry_count == 3  # Should not increment
```

**Expected Result**: All tests FAIL (processor doesn't exist yet) ✅ RED phase

### Step 4B: Implement TTS Job Processor (GREEN Phase)

**File**: `tts_service/services/tts_job_processor.py`

```python
"""TTS job processor worker service"""
import asyncio
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import Optional
from pathlib import Path

from backend.app.models.tts_job import TTSJob
from backend.app.services.vibevoice_client import VibeVoiceClient

logger = logging.getLogger(__name__)


class TTSJobProcessor:
    """
    Worker service that processes pending TTS jobs asynchronously.

    Polls database for pending jobs, generates audio via TTS service,
    and updates job status with results or errors.
    """

    def __init__(
        self,
        db: AsyncSession,
        output_dir: str = "/output",
        poll_interval_seconds: int = 5,
        max_concurrent_jobs: int = 2
    ):
        self.db = db
        self.output_dir = Path(output_dir)
        self.poll_interval_seconds = poll_interval_seconds
        self.max_concurrent_jobs = max_concurrent_jobs
        self.tts_client = VibeVoiceClient()

        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def process_pending_jobs(self, max_jobs: int = 10) -> int:
        """
        Process up to max_jobs pending TTS jobs.

        Returns:
            Number of jobs processed
        """
        # Get pending jobs
        result = await self.db.execute(
            select(TTSJob)
            .where(TTSJob.status == "pending")
            .order_by(TTSJob.submitted_at.asc())
            .limit(max_jobs)
        )
        pending_jobs = result.scalars().all()

        if not pending_jobs:
            return 0

        logger.info(f"Processing {len(pending_jobs)} pending TTS jobs")

        # Process jobs concurrently (up to max_concurrent_jobs)
        tasks = [
            self._process_single_job(job)
            for job in pending_jobs[:self.max_concurrent_jobs]
        ]

        await asyncio.gather(*tasks, return_exceptions=True)

        return len(pending_jobs)

    async def _process_single_job(self, job: TTSJob) -> None:
        """Process a single TTS job"""
        logger.info(f"Processing TTS job {job.job_id} for segment {job.segment_id}")

        try:
            # Mark as processing
            job.mark_as_processing()
            await self.db.commit()

            # Generate audio file path
            audio_filename = f"episode_{job.segment_id}_job_{job.job_id}.wav"
            audio_file_path = self.output_dir / audio_filename

            # Call TTS service
            if job.num_speakers == 1:
                audio_bytes = await self.tts_client.generate_audio(
                    text=job.script_text,
                    voice_file=job.voice_files[0],
                    language=job.language_code
                )
            else:
                audio_bytes = await self.tts_client.generate_audio_multi_speaker(
                    text=job.script_text,
                    voice_files=job.voice_files,
                    num_speakers=job.num_speakers,
                    language=job.language_code
                )

            # Write audio to file
            audio_file_path.write_bytes(audio_bytes)

            # Get audio metadata
            audio_size_bytes = len(audio_bytes)
            audio_duration = self._get_audio_duration(audio_file_path)

            # Mark as completed
            job.mark_as_completed(
                audio_file_path=str(audio_file_path),
                audio_duration_seconds=audio_duration,
                audio_file_size_bytes=audio_size_bytes
            )
            await self.db.commit()

            logger.info(
                f"TTS job {job.job_id} completed successfully "
                f"(duration: {audio_duration}s, size: {audio_size_bytes} bytes)"
            )

        except Exception as e:
            logger.error(f"TTS job {job.job_id} failed: {str(e)}", exc_info=True)

            # Mark as failed
            should_retry = job.mark_as_failed(
                error_message=str(e),
                error_details={"exception_type": type(e).__name__}
            )
            await self.db.commit()

            if should_retry:
                logger.info(
                    f"TTS job {job.job_id} will be retried "
                    f"(attempt {job.retry_count}/{job.max_retries})"
                )
                # Reset for retry
                job.reset_for_retry()
                await self.db.commit()
            else:
                logger.error(
                    f"TTS job {job.job_id} exceeded max retries ({job.max_retries})"
                )

    def _get_audio_duration(self, audio_path: Path) -> float:
        """Get audio duration in seconds using librosa or pydub"""
        try:
            import librosa
            y, sr = librosa.load(str(audio_path), sr=None)
            duration = float(len(y)) / float(sr)
            return duration
        except ImportError:
            # Fallback to pydub if librosa not available
            from pydub import AudioSegment
            audio = AudioSegment.from_wav(str(audio_path))
            return float(audio.duration_seconds)

    async def run_forever(self) -> None:
        """Run worker loop continuously"""
        logger.info(
            f"Starting TTS job processor worker "
            f"(poll_interval={self.poll_interval_seconds}s, "
            f"max_concurrent={self.max_concurrent_jobs})"
        )

        while True:
            try:
                await self.process_pending_jobs(max_jobs=self.max_concurrent_jobs)
            except Exception as e:
                logger.error(f"Error in worker loop: {str(e)}", exc_info=True)

            await asyncio.sleep(self.poll_interval_seconds)
```

**Expected Result**: All tests PASS ✅ GREEN phase

### Step 4C: Create Worker Entry Point

**File**: `tts_service/worker.py`

```python
"""TTS job processor worker entry point"""
import asyncio
import logging
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from services.tts_job_processor import TTSJobProcessor
from core.config import settings

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Start TTS job processor worker"""
    # Create database engine
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=False,
        pool_pre_ping=True
    )

    # Create session factory
    async_session = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    # Create processor
    async with async_session() as session:
        processor = TTSJobProcessor(
            db=session,
            output_dir=settings.AUDIO_OUTPUT_DIR,
            poll_interval_seconds=settings.TTS_WORKER_POLL_INTERVAL,
            max_concurrent_jobs=settings.TTS_WORKER_MAX_CONCURRENT
        )

        # Run worker loop
        await processor.run_forever()


if __name__ == "__main__":
    asyncio.run(main())
```

---

## Phase 5: Worker Integration (TDD)

### Step 5A: Update AudioGenerationService

**File**: `backend/app/services/audio_generation_service.py`

Refactor to use async job pattern instead of synchronous HTTP:

```python
async def generate_audio_for_segment(
    self,
    segment_id: int,
    script_text: str,
    voice_files: list[str],
    num_speakers: int = 1
) -> str:
    """
    Generate audio for episode segment using async job pattern.

    Returns:
        Path to generated audio file
    """
    # Submit TTS job
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{self.audio_api_url}/api/v1/tts/jobs",
            json={
                "segment_id": segment_id,
                "script_text": script_text,
                "voice_files": voice_files,
                "num_speakers": num_speakers
            },
            timeout=30.0
        )
        response.raise_for_status()
        job_data = response.json()
        job_id = job_data["job_id"]

    logger.info(f"Submitted TTS job {job_id} for segment {segment_id}")

    # Poll for completion
    max_wait_seconds = 300  # 5 minutes
    poll_interval = 2  # 2 seconds
    elapsed = 0

    while elapsed < max_wait_seconds:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.audio_api_url}/api/v1/tts/jobs/{job_id}",
                timeout=10.0
            )
            response.raise_for_status()
            job_data = response.json()

        status = job_data["status"]

        if status == "completed":
            audio_path = job_data["audio_file_path"]
            logger.info(
                f"TTS job {job_id} completed: {audio_path} "
                f"(duration: {job_data['audio_duration_seconds']}s)"
            )
            return audio_path

        elif status == "failed":
            error_msg = job_data.get("error_message", "Unknown error")
            raise Exception(f"TTS job {job_id} failed: {error_msg}")

        # Still pending or processing - wait and retry
        await asyncio.sleep(poll_interval)
        elapsed += poll_interval

    raise TimeoutError(
        f"TTS job {job_id} did not complete within {max_wait_seconds} seconds"
    )
```

---

## Phase 6: Docker Configuration

### Step 6A: Update docker-compose.yml

**File**: `tts_service/docker-compose.yml`

```yaml
services:
  tts-service:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: podforger-tts
    restart: unless-stopped
    runtime: nvidia

    env_file:
      - .env

    environment:
      DATABASE_URL: ${DATABASE_URL:-postgresql+asyncpg://podforger:dev_password@host.docker.internal:5432/podforger}
      AUDIO_OUTPUT_DIR: /output
      TTS_WORKER_POLL_INTERVAL: 5
      TTS_WORKER_MAX_CONCURRENT: 2

    volumes:
      - ./models:/models:ro
      - ./voices:/voices:ro
      - ./output:/output  # Shared storage for audio files

    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

    networks:
      - podforger-network

    ports:
      - "5055:5000"  # API server

  # TTS Worker Service
  tts-worker:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: podforger-tts-worker
    restart: unless-stopped
    runtime: nvidia

    command: python worker.py  # Run worker instead of API server

    env_file:
      - .env

    environment:
      DATABASE_URL: ${DATABASE_URL:-postgresql+asyncpg://podforger:dev_password@host.docker.internal:5432/podforger}
      AUDIO_OUTPUT_DIR: /output
      TTS_WORKER_POLL_INTERVAL: 5
      TTS_WORKER_MAX_CONCURRENT: 2

    volumes:
      - ./models:/models:ro
      - ./voices:/voices:ro
      - ./output:/output  # Shared storage

    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

    networks:
      - podforger-network

networks:
  podforger-network:
    external: true
    name: backend_podforger-network
```

---

## Testing and Validation

### Run All Tests

```bash
# Unit tests
pytest tests/unit/ -v --cov=backend --cov-report=term-missing

# Integration tests
pytest tests/integration/ -v

# Coverage must be >= 80%
```

### Manual Testing

1. **Submit TTS Job:**
```bash
curl -X POST http://localhost:5055/api/v1/tts/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "segment_id": 123,
    "script_text": "Hello world, this is a test",
    "voice_files": ["voice1.wav"],
    "num_speakers": 1
  }'
```

2. **Check Job Status:**
```bash
curl http://localhost:5055/api/v1/tts/jobs/1
```

3. **Verify Audio File:**
```bash
ls -lh tts_service/output/
```

---

## Success Criteria

- [ ] All tests pass with >= 80% code coverage
- [ ] **`docs/db_datamodel.md` updated with `tts_jobs` table** ✅ VERIFIED
- [ ] **Table count incremented in header (33 → 34)** ✅ VERIFIED
- [ ] Alembic migration runs successfully
- [ ] TTS job submission returns 202 with job_id
- [ ] Job status polling works correctly
- [ ] Audio files written to /output directory
- [ ] Failed jobs retry up to max_retries
- [ ] Worker processes jobs concurrently
- [ ] Episode generation completes end-to-end

---

## 🚨 Final Verification Checklist

Before submitting for code review:

- [ ] Run all tests: `pytest tests/ -v --cov`
- [ ] Verify coverage >= 80%: Check coverage report
- [ ] **Verify database documentation updated**: `grep "tts_jobs" docs/db_datamodel.md`
- [ ] **Verify table count updated**: `head -n 20 docs/db_datamodel.md | grep "Total Tables: 34"`
- [ ] Migration runs successfully: `alembic upgrade head`
- [ ] Manual API testing successful
- [ ] Worker logs show job processing
- [ ] Audio files generated in /output
- [ ] No lint errors: `ruff check backend/`
- [ ] No type errors: `mypy backend/`

---

**Remember**: This is TDD - write tests first, implement second, refactor third. Follow the RED-GREEN-REFACTOR cycle strictly for all phases.
