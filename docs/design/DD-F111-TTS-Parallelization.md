# DD-F111: TTS Parallelization for Episode Generation

**Feature ID**: F111
**Version**: 1.0
**Last Updated**: 2026-01-20
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Sergio Gaspar
**Workflow**: Workflow A - Full Pipeline (contract/schema changes)

---

## AI Development Strategy References

This document follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Full Pipeline (database schema changes, multi-component)
- **Agent Responsible**: Design Architect Agent (Phase 1)
- **Risk Level**: HIGH (database changes, core audio pipeline modification)
- **Expected Outputs**:
  - This design document
  - Alembic migration for `episode_sub_segments` table
  - Updated `docs/db_datamodel.md`
  - Updated audio generation service
  - Unit and integration tests

**Reference Documents**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A Specification: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- DD-16: Async TTS Job Pattern
- DD-F007: TTS Worker Architecture

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Seed Data / Configuration](#4-seed-data--configuration)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary

F111 introduces **parallel TTS processing** for episode generation, dramatically reducing episode creation time. Currently, TTS jobs are processed sequentially—each segment waits for the previous one to complete. With this feature:

1. **Segment-level parallelization**: All segment TTS jobs are submitted simultaneously and polled in parallel
2. **Sub-segment parallelization**: News segments are split into individual article sub-segments, each with its own TTS job
3. **Unlimited concurrency**: No hard limits on parallel TTS jobs (constrained only by available TTS workers/GPUs)

**Performance Impact**:
- Current: 5-10 minutes per episode (sequential TTS)
- After: ~60-90 seconds per episode (parallel TTS)
- **Estimated improvement: 5-10x faster**

### Feature ID
- **ID**: F111
- **Phase**: Phase 4 (Performance Optimization)
- **Priority**: HIGH
- **Effort Estimate**: Medium (2-4 days)

### Dependencies
- **Depends On**:
  - DD-16: Async TTS Job Pattern (completed)
  - DD-F007: TTS Worker Architecture (completed)
  - F085: Multi-TTS Provider Support (completed)
  - F104: News Segment LLM Refactor (completed)
- **Blocks**: None

### Affected Modules
- [x] Backend (Python/FastAPI)
- [ ] Frontend (Next.js/React)
- [x] Database (PostgreSQL)
- [x] TTS Service
- [x] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Architecture**: `docs/architecture.md`
- **Database Schema**: `docs/db_datamodel.md`
- **TTS Design**: DD-16, DD-F007

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2026_01_20_1200_f111_tts_parallelization.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Creates the `episode_sub_segments` table to track individual news article sub-segments. Modifies `tts_jobs` table to optionally reference sub-segments instead of segments.

#### Migration SQL (upgrade)
```sql
-- Create episode_sub_segments table for news article parallelization
CREATE TABLE episode_sub_segments (
    sub_segment_id SERIAL PRIMARY KEY,
    segment_id INTEGER NOT NULL REFERENCES episode_segments(segment_id) ON DELETE CASCADE,
    sub_segment_order INTEGER NOT NULL,
    sub_segment_type VARCHAR(50) NOT NULL,
    script_text TEXT NOT NULL,
    article_id INTEGER NULL REFERENCES rss_articles(article_id) ON DELETE SET NULL,
    audio_file_path VARCHAR(500) NULL,
    audio_duration_seconds FLOAT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    error_message TEXT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_sub_segment_order UNIQUE (segment_id, sub_segment_order),
    CONSTRAINT ck_sub_segment_type CHECK (sub_segment_type IN ('news_intro', 'article', 'article_transition', 'news_outro')),
    CONSTRAINT ck_sub_segment_status CHECK (status IN ('pending', 'audio_generating', 'audio_generated', 'failed'))
);

-- Indexes for efficient querying
CREATE INDEX idx_sub_segments_segment_id ON episode_sub_segments(segment_id);
CREATE INDEX idx_sub_segments_status ON episode_sub_segments(status);
CREATE INDEX idx_sub_segments_article_id ON episode_sub_segments(article_id);

-- Add sub_segment_id column to tts_jobs (optional FK for sub-segment TTS jobs)
ALTER TABLE tts_jobs ADD COLUMN sub_segment_id INTEGER NULL
    REFERENCES episode_sub_segments(sub_segment_id) ON DELETE CASCADE;

-- Create index for sub-segment job lookups
CREATE INDEX idx_tts_jobs_sub_segment_id ON tts_jobs(sub_segment_id) WHERE sub_segment_id IS NOT NULL;

-- Add trigger for updated_at on episode_sub_segments
CREATE OR REPLACE FUNCTION update_sub_segments_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_update_sub_segments_updated_at
    BEFORE UPDATE ON episode_sub_segments
    FOR EACH ROW
    EXECUTE FUNCTION update_sub_segments_updated_at();

-- Add new segment status for parallel processing
ALTER TABLE episode_segments DROP CONSTRAINT IF EXISTS ck_episode_segments_ck_segment_status;
ALTER TABLE episode_segments ADD CONSTRAINT ck_episode_segments_ck_segment_status
    CHECK (status IN ('pending', 'script_generated', 'audio_generating', 'audio_generated', 'sub_segments_pending', 'sub_segments_generating', 'sub_segments_concatenating', 'failed'));
```

#### Migration SQL (downgrade)
```sql
-- Remove trigger
DROP TRIGGER IF EXISTS trg_update_sub_segments_updated_at ON episode_sub_segments;
DROP FUNCTION IF EXISTS update_sub_segments_updated_at();

-- Remove sub_segment_id from tts_jobs
DROP INDEX IF EXISTS idx_tts_jobs_sub_segment_id;
ALTER TABLE tts_jobs DROP COLUMN IF EXISTS sub_segment_id;

-- Drop episode_sub_segments table
DROP TABLE IF EXISTS episode_sub_segments;

-- Restore original segment status constraint
ALTER TABLE episode_segments DROP CONSTRAINT IF EXISTS ck_episode_segments_ck_segment_status;
ALTER TABLE episode_segments ADD CONSTRAINT ck_episode_segments_ck_segment_status
    CHECK (status IN ('pending', 'script_generated', 'audio_generating', 'audio_generated', 'failed'));
```

#### Migration Testing Checklist
- [ ] Migration created in correct directory
- [ ] `upgrade()` function complete and tested
- [ ] `downgrade()` function complete and tested
- [ ] Migration tested: `alembic upgrade head` (no errors)
- [ ] Rollback tested: `alembic downgrade -1` (successful)
- [ ] Database state verified after migration

---

### 2.2 Schema Documentation

#### Table: `episode_sub_segments` (NEW)

**Action**: [x] New Table

**Description**: Stores individual sub-segments within a news segment for parallel TTS processing. Each news article becomes a separate sub-segment with its own TTS job.

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| sub_segment_id | SERIAL (PK) | NO | auto | Primary key |
| segment_id | INTEGER (FK) | NO | - | Parent segment (must be type='news') |
| sub_segment_order | INTEGER | NO | - | Order within parent segment (0-based) |
| sub_segment_type | VARCHAR(50) | NO | - | Type: news_intro, article, article_transition, news_outro |
| script_text | TEXT | NO | - | Script text for this sub-segment |
| article_id | INTEGER (FK) | YES | NULL | For type='article': reference to source article |
| audio_file_path | VARCHAR(500) | YES | NULL | Generated audio file path |
| audio_duration_seconds | FLOAT | YES | NULL | Audio duration after generation |
| status | VARCHAR(20) | NO | 'pending' | Processing status |
| error_message | TEXT | YES | NULL | Error message if failed |
| created_at | TIMESTAMP | NO | NOW() | Creation timestamp |
| updated_at | TIMESTAMP | NO | NOW() | Last update timestamp |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| PRIMARY KEY | sub_segment_id | BTREE | Primary key |
| idx_sub_segments_segment_id | segment_id | BTREE | Lookup by parent segment |
| idx_sub_segments_status | status | BTREE | Filter by status |
| idx_sub_segments_article_id | article_id | BTREE | Join with rss_articles |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| uq_sub_segment_order | UNIQUE | (segment_id, sub_segment_order) |
| ck_sub_segment_type | CHECK | sub_segment_type IN ('news_intro', 'article', 'article_transition', 'news_outro') |
| ck_sub_segment_status | CHECK | status IN ('pending', 'audio_generating', 'audio_generated', 'failed') |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| segment_id | episode_segments(segment_id) | CASCADE | CASCADE |
| article_id | rss_articles(article_id) | SET NULL | CASCADE |

**Referenced By**:
- `tts_jobs` (sub_segment_id)

---

#### Table: `tts_jobs` (MODIFIED)

**Action**: [x] Modified Existing

**New Column**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| sub_segment_id | INTEGER (FK) | YES | NULL | Optional reference to sub-segment for news article TTS jobs |

**New Index**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_tts_jobs_sub_segment_id | sub_segment_id | BTREE (partial) | Lookup by sub-segment (WHERE sub_segment_id IS NOT NULL) |

**New Foreign Key**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| sub_segment_id | episode_sub_segments(sub_segment_id) | CASCADE | CASCADE |

**Notes**:
- TTS jobs can now reference EITHER a segment (segment_id) OR a sub-segment (sub_segment_id)
- For non-news segments: segment_id is set, sub_segment_id is NULL
- For news sub-segments: both segment_id AND sub_segment_id are set

---

#### Table: `episode_segments` (MODIFIED)

**Action**: [x] Modified Existing

**New Status Values**:
The status constraint is updated to include sub-segment processing states:
- `sub_segments_pending` - Sub-segments created, waiting for TTS
- `sub_segments_generating` - Sub-segment TTS jobs in progress
- `sub_segments_concatenating` - Concatenating sub-segment audio files

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Table count in header (59 → 60 tables)
- [x] New table section (episode_sub_segments)
- [x] Modified table section (tts_jobs, episode_segments)
- [x] "Referenced By" section updates

**Documentation Snippet** (add after episode_segments section):
```markdown
#### Table: `episode_sub_segments`
- **Type**: Table
- **Description**: **[F111]** Individual sub-segments within news segments for parallel TTS processing

**Fields**:
| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| sub_segment_id | SERIAL (PK) | NO | auto | Primary key |
| segment_id | INTEGER (FK) | NO | - | Parent segment (must be type='news') |
| sub_segment_order | INTEGER | NO | - | Order within parent segment |
| sub_segment_type | VARCHAR(50) | NO | - | Type: news_intro, article, article_transition, news_outro |
| script_text | TEXT | NO | - | Script text for this sub-segment |
| article_id | INTEGER (FK) | YES | NULL | Reference to source article |
| audio_file_path | VARCHAR(500) | YES | NULL | Generated audio path |
| audio_duration_seconds | FLOAT | YES | NULL | Audio duration |
| status | VARCHAR(20) | NO | 'pending' | Processing status |
| error_message | TEXT | YES | NULL | Error if failed |
| created_at | TIMESTAMP | NO | NOW() | Creation timestamp |
| updated_at | TIMESTAMP | NO | NOW() | Update timestamp |

**Indexes**:
- PRIMARY KEY on (sub_segment_id)
- INDEX: `idx_sub_segments_segment_id` on (segment_id)
- INDEX: `idx_sub_segments_status` on (status)
- UNIQUE: `uq_sub_segment_order` on (segment_id, sub_segment_order)

**Constraints**:
- CHECK: `ck_sub_segment_type` - sub_segment_type IN ('news_intro', 'article', 'article_transition', 'news_outro')
- CHECK: `ck_sub_segment_status` - status IN ('pending', 'audio_generating', 'audio_generated', 'failed')

**Foreign Keys**:
- segment_id → episode_segments(segment_id) ON DELETE CASCADE
- article_id → rss_articles(article_id) ON DELETE SET NULL

**Referenced By**:
- `tts_jobs` (sub_segment_id)

**Notes**:
- **[F111]** Enables parallel TTS for news articles
- Each news article becomes a separate sub-segment with its own TTS job
- Sub-segments are concatenated into parent segment audio after all complete
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [x] Add `episode_sub_segments` table to test fixtures
- [x] Add factory for creating test sub-segments
- [x] Update TTS job factory to support sub_segment_id

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with new fields
- [ ] Foreign key constraints work in tests

---

## 3. API Changes

### API Changes Required
- [ ] **NO** - No public API changes required

**Notes**: F111 is an internal optimization. No new endpoints are exposed. The episode generation API remains unchanged—only internal processing becomes parallel.

---

## 4. Seed Data / Configuration

### Seed Data Required
- [x] **YES** - Configuration changes needed

---

### 4.1 Configuration Updates

#### podforger_config Updates

**File**: `database/seed/023_f111_parallel_tts_config.sql`

```sql
-- F111: TTS Parallelization Configuration
-- Description: Configure parallel TTS processing behavior
-- Idempotent: Can be run multiple times safely

-- Enable/disable parallel TTS processing (default: true)
INSERT INTO podforger_config (config_key, config_value, description)
VALUES ('tts_parallel_enabled', 'true', 'F111: Enable parallel TTS job processing for segments')
ON CONFLICT (config_key) DO UPDATE
  SET config_value = EXCLUDED.config_value,
      description = EXCLUDED.description;

-- Enable/disable sub-segment splitting for news segments (default: true)
INSERT INTO podforger_config (config_key, config_value, description)
VALUES ('tts_news_sub_segments_enabled', 'true', 'F111: Split news segments into sub-segments for parallel TTS')
ON CONFLICT (config_key) DO UPDATE
  SET config_value = EXCLUDED.config_value,
      description = EXCLUDED.description;

-- Maximum concurrent TTS jobs per episode (0 = unlimited)
INSERT INTO podforger_config (config_key, config_value, description)
VALUES ('tts_max_concurrent_jobs', '0', 'F111: Max concurrent TTS jobs per episode (0 = unlimited)')
ON CONFLICT (config_key) DO UPDATE
  SET config_value = EXCLUDED.config_value,
      description = EXCLUDED.description;

-- Sub-segment crossfade duration (ms) for news audio concatenation
INSERT INTO podforger_config (config_key, config_value, description)
VALUES ('tts_sub_segment_crossfade_ms', '200', 'F111: Crossfade duration (ms) between news sub-segments')
ON CONFLICT (config_key) DO UPDATE
  SET config_value = EXCLUDED.config_value,
      description = EXCLUDED.description;

-- Polling interval for parallel job status checks (ms)
INSERT INTO podforger_config (config_key, config_value, description)
VALUES ('tts_parallel_poll_interval_ms', '2000', 'F111: Polling interval for parallel TTS job status checks')
ON CONFLICT (config_key) DO UPDATE
  SET config_value = EXCLUDED.config_value,
      description = EXCLUDED.description;
```

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/services/test_parallel_tts_service.py`

**Test Cases Required**:

#### Test Group 1: Parallel Job Submission
```python
async def test_submit_all_segment_jobs_parallel():
    """Test that all segment TTS jobs are submitted simultaneously"""
    # Arrange: Create episode with 5 segments
    # Act: Call parallel submit function
    # Assert: All 5 TTS jobs created with 'pending' status

async def test_submit_jobs_respects_max_concurrent_limit():
    """Test that max_concurrent_jobs config is respected when set"""
    # Arrange: Set config to limit to 3 concurrent
    # Act: Submit 5 segment jobs
    # Assert: Only 3 jobs submitted initially, others queued

async def test_submit_jobs_unlimited_when_config_zero():
    """Test unlimited parallelism when max_concurrent_jobs=0"""
    # Arrange: Set config to 0 (unlimited)
    # Act: Submit 10 segment jobs
    # Assert: All 10 jobs submitted simultaneously
```

#### Test Group 2: Parallel Job Polling
```python
async def test_poll_all_jobs_parallel():
    """Test that all jobs are polled in parallel using asyncio.gather"""
    # Arrange: Create 5 pending TTS jobs
    # Act: Call parallel poll function
    # Assert: All jobs polled in single batch, not sequentially

async def test_poll_handles_mixed_status():
    """Test polling handles mix of completed/pending/failed jobs"""
    # Arrange: 2 completed, 2 pending, 1 failed
    # Act: Poll all jobs
    # Assert: Returns correct status for each, pending ones re-polled

async def test_poll_returns_when_all_complete():
    """Test polling completes when all jobs reach terminal state"""
    # Arrange: All jobs complete
    # Act: Poll
    # Assert: Returns immediately with all audio paths
```

#### Test Group 3: Sub-Segment Creation
```python
async def test_create_sub_segments_for_news_segment():
    """Test news segment is split into sub-segments correctly"""
    # Arrange: News segment with 3 articles
    # Act: Create sub-segments
    # Assert: Creates intro + 3 articles + 3 transitions + outro = 8 sub-segments

async def test_sub_segment_order_correct():
    """Test sub-segments have correct order"""
    # Arrange: News segment
    # Act: Create sub-segments
    # Assert: news_intro=0, article_0=1, transition_0=2, article_1=3, etc.

async def test_sub_segment_scripts_extracted_correctly():
    """Test each sub-segment gets correct script portion"""
    # Arrange: Full news script with multiple articles
    # Act: Split into sub-segments
    # Assert: Each sub-segment has correct script text
```

#### Test Group 4: Sub-Segment Audio Concatenation
```python
async def test_concatenate_sub_segment_audio():
    """Test sub-segment audio files concatenated in order"""
    # Arrange: 5 completed sub-segments with audio
    # Act: Concatenate
    # Assert: Single audio file with correct duration

async def test_concatenate_applies_crossfade():
    """Test crossfade applied between sub-segments"""
    # Arrange: Sub-segments with crossfade config
    # Act: Concatenate
    # Assert: FFmpeg command includes crossfade filter

async def test_concatenate_handles_missing_audio():
    """Test error handling when sub-segment audio missing"""
    # Arrange: One sub-segment with NULL audio_file_path
    # Act: Attempt concatenation
    # Assert: Raises appropriate error
```

#### Test Group 5: Error Handling
```python
async def test_partial_failure_handling():
    """Test episode handles partial TTS failures gracefully"""
    # Arrange: 5 jobs, 1 fails after max retries
    # Act: Process episode
    # Assert: Episode marked as failed, error message includes failed job

async def test_retry_failed_jobs():
    """Test failed jobs are retried up to max_retries"""
    # Arrange: Job that fails twice then succeeds
    # Act: Process
    # Assert: Job eventually completes

async def test_rollback_on_catastrophic_failure():
    """Test cleanup when majority of jobs fail"""
    # Arrange: 4/5 jobs fail
    # Act: Process
    # Assert: All jobs cleaned up, episode marked failed
```

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/services/test_parallel_tts_integration.py`

**Test Cases Required**:
- [x] Full episode generation with parallel TTS (mock TTS provider)
- [x] News segment with 5 articles split into sub-segments
- [x] Verify all TTS jobs complete in parallel
- [x] Verify audio concatenation produces valid output
- [x] Verify episode completion with all segments
- [x] Test with real database (not mocks)
- [x] Test error recovery with job failures

---

### 5.3 Performance Tests

**Test File**: `backend/tests/performance/test_parallel_tts_performance.py`

**Test Cases Required**:
```python
async def test_parallel_faster_than_sequential():
    """Verify parallel processing is faster than sequential"""
    # Arrange: Mock TTS with 2-second processing time per job
    # Act: Process 5 segments in parallel vs sequential
    # Assert: Parallel < 5 seconds, Sequential >= 10 seconds

async def test_parallelization_scales_with_segments():
    """Verify time remains constant regardless of segment count"""
    # Arrange: Mock TTS with fixed processing time
    # Act: Process 5 segments, then 10 segments
    # Assert: Both complete in approximately same time
```

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: No (internal service)
- [x] **Authorization Required**: No (internal service)
- [x] **Input Validation**: Yes (sub-segment data validated)
- [ ] **Output Sanitization**: N/A

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| sub_segment_order | Integer >= 0 |
| sub_segment_type | Must be in allowed enum values |
| script_text | Non-empty, max 50000 chars |
| segment_id | Must exist and be type='news' |

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: ORM used (SQLAlchemy)
- [x] **XSS Prevention**: N/A (no frontend changes)
- [x] **CSRF Prevention**: N/A (no frontend changes)
- [x] **Authentication**: N/A (internal service)
- [x] **Authorization**: N/A (internal service)
- [x] **Secrets Management**: No new secrets
- [x] **Rate Limiting**: N/A (internal processing)

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Episode generation time | 60-90 seconds (vs 5-10 min current) | End-to-end timing |
| TTS job submission latency | < 100ms per job | Timing instrumentation |
| Parallel polling overhead | < 500ms total | asyncio.gather timing |
| Sub-segment concatenation | < 10 seconds | FFmpeg execution time |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] Indexes on segment_id, status, sub_segment_id for efficient lookups
- [x] Partial index on tts_jobs.sub_segment_id (only non-null values)
- [x] Bulk insert for sub-segment creation
- [x] Batch status updates for job completion

---

### 7.2 Concurrency Strategy

**Parallel Execution Pattern**:
```python
# Submit all jobs in parallel
async def submit_all_jobs(segments: list[EpisodeSegment]) -> list[int]:
    tasks = [submit_tts_job(seg) for seg in segments]
    return await asyncio.gather(*tasks)

# Poll all jobs in parallel
async def poll_all_jobs(job_ids: list[int]) -> list[TTSJob]:
    while True:
        tasks = [poll_job(jid) for jid in job_ids]
        jobs = await asyncio.gather(*tasks)

        if all(j.status in ('completed', 'failed') for j in jobs):
            return jobs

        await asyncio.sleep(poll_interval)
```

---

## 8. Implementation Details

### 8.1 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                     CURRENT (Sequential)                             │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  Segment 1 ──► TTS Job 1 ──► Wait ──► Complete                       │
│                                          ↓                           │
│  Segment 2 ──────────────────► TTS Job 2 ──► Wait ──► Complete       │
│                                                          ↓           │
│  Segment 3 ──────────────────────────────► TTS Job 3 ──► ...        │
│                                                                       │
│  Total Time: Sum of all TTS job durations (5-10 minutes)             │
│                                                                       │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                     F111 (Parallel)                                  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  Segment 1 ──► TTS Job 1 ──┐                                         │
│  Segment 2 ──► TTS Job 2 ──┼──► Poll All ──► All Complete           │
│  Segment 3 ──► TTS Job 3 ──┤      ↓                                  │
│  Segment 4 ──► TTS Job 4 ──┤   Wait for                              │
│  Segment 5 ──► TTS Job 5 ──┘   slowest                               │
│                                                                       │
│  Total Time: Duration of slowest TTS job (~60 seconds)               │
│                                                                       │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                NEWS SUB-SEGMENT PARALLELIZATION                      │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  News Segment (type='news')                                          │
│       │                                                               │
│       ├──► Sub-Segment 0: news_intro ──► TTS Job ──┐                 │
│       ├──► Sub-Segment 1: article_1  ──► TTS Job ──┤                 │
│       ├──► Sub-Segment 2: transition ──► TTS Job ──┼──► Concatenate  │
│       ├──► Sub-Segment 3: article_2  ──► TTS Job ──┤    into segment │
│       ├──► Sub-Segment 4: transition ──► TTS Job ──┤    audio        │
│       └──► Sub-Segment 5: news_outro ──► TTS Job ──┘                 │
│                                                                       │
└─────────────────────────────────────────────────────────────────────┘
```

---

### 8.2 Backend Implementation

#### New Files to Create

**1. Sub-Segment Model**
- **File**: `backend/app/models/episode_sub_segment.py`
- **Purpose**: SQLAlchemy model for episode_sub_segments table

```python
from sqlalchemy import Column, Integer, String, Text, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.core.database import Base

class EpisodeSubSegment(Base):
    __tablename__ = "episode_sub_segments"

    sub_segment_id = Column(Integer, primary_key=True)
    segment_id = Column(Integer, ForeignKey("episode_segments.segment_id", ondelete="CASCADE"), nullable=False)
    sub_segment_order = Column(Integer, nullable=False)
    sub_segment_type = Column(String(50), nullable=False)  # news_intro, article, article_transition, news_outro
    script_text = Column(Text, nullable=False)
    article_id = Column(Integer, ForeignKey("rss_articles.article_id", ondelete="SET NULL"), nullable=True)
    audio_file_path = Column(String(500), nullable=True)
    audio_duration_seconds = Column(Float, nullable=True)
    status = Column(String(20), nullable=False, default="pending")
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default="now()")
    updated_at = Column(DateTime(timezone=True), server_default="now()", onupdate="now()")

    # Relationships
    segment = relationship("EpisodeSegment", back_populates="sub_segments")
    article = relationship("RssArticle")
    tts_jobs = relationship("TTSJob", back_populates="sub_segment")
```

**2. Parallel TTS Service**
- **File**: `backend/app/services/parallel_tts_service.py`
- **Purpose**: Orchestrates parallel TTS job submission and polling

```python
class ParallelTTSService:
    """Service for parallel TTS job processing"""

    async def process_episode_parallel(
        self,
        episode_id: int,
        progress_callback: Callable[[int, str], None] = None
    ) -> list[str]:
        """
        Process all episode segments with parallel TTS.

        Args:
            episode_id: Episode to process
            progress_callback: Optional progress callback(percent, stage)

        Returns:
            List of audio file paths in segment order
        """
        pass

    async def submit_all_jobs(
        self,
        segments: list[EpisodeSegment]
    ) -> dict[int, int]:
        """
        Submit TTS jobs for all segments in parallel.

        Returns:
            Dict mapping segment_id to job_id
        """
        pass

    async def poll_jobs_parallel(
        self,
        job_ids: list[int],
        timeout_seconds: int = 600
    ) -> list[TTSJob]:
        """
        Poll all jobs in parallel until completion.
        """
        pass
```

**3. Sub-Segment Service**
- **File**: `backend/app/services/sub_segment_service.py`
- **Purpose**: Creates and manages news sub-segments

```python
class SubSegmentService:
    """Service for news segment sub-segment management"""

    async def create_sub_segments(
        self,
        segment: EpisodeSegment,
        articles: list[RssArticle]
    ) -> list[EpisodeSubSegment]:
        """
        Split news segment into sub-segments for parallel TTS.

        Creates:
        - 1 news_intro sub-segment
        - N article sub-segments (one per article)
        - N-1 article_transition sub-segments
        - 1 news_outro sub-segment
        """
        pass

    async def concatenate_sub_segment_audio(
        self,
        segment_id: int,
        crossfade_ms: int = 200
    ) -> str:
        """
        Concatenate all sub-segment audio files into segment audio.

        Returns:
            Path to concatenated audio file
        """
        pass
```

#### Files to Modify

**1. Audio Generation Service**
- **File**: `backend/app/services/audio_generation_service.py`
- **Changes**: Replace sequential loop with parallel processing

```python
# BEFORE (sequential)
async def generate_all_segments(self, episode_id: int):
    segments = await self._get_segments(episode_id)
    audio_paths = []
    for segment in segments:  # Sequential!
        path = await self.generate_segment_audio_async(segment.segment_id)
        audio_paths.append(path)
    return audio_paths

# AFTER (parallel)
async def generate_all_segments(self, episode_id: int):
    segments = await self._get_segments(episode_id)

    # Check if parallel processing enabled
    if await self._is_parallel_enabled():
        return await self.parallel_tts_service.process_episode_parallel(
            episode_id,
            progress_callback=self._progress_callback
        )
    else:
        # Fallback to sequential for backwards compatibility
        return await self._generate_sequential(segments)
```

**2. TTS Job Model**
- **File**: `backend/app/models/tts_job.py`
- **Changes**: Add sub_segment_id relationship

```python
# Add to TTSJob class
sub_segment_id = Column(
    Integer,
    ForeignKey("episode_sub_segments.sub_segment_id", ondelete="CASCADE"),
    nullable=True
)
sub_segment = relationship("EpisodeSubSegment", back_populates="tts_jobs")
```

**3. Episode Segment Model**
- **File**: `backend/app/models/episode.py`
- **Changes**: Add sub_segments relationship and new status values

```python
# Add to EpisodeSegment class
sub_segments = relationship(
    "EpisodeSubSegment",
    back_populates="segment",
    order_by="EpisodeSubSegment.sub_segment_order"
)
```

**4. Script Parsing Utility**
- **File**: `backend/app/services/script_parser.py` (NEW)
- **Purpose**: Parse news script into sub-segment scripts

```python
def parse_news_script_to_sub_segments(
    full_script: str,
    articles: list[RssArticle]
) -> list[dict]:
    """
    Parse a full news segment script into individual sub-segment scripts.

    Returns list of dicts with:
    - sub_segment_type: str
    - script_text: str
    - article_id: int | None
    - sub_segment_order: int
    """
    pass
```

---

### 8.3 TDD Implementation Workflow

**Step 1: RED - Write failing tests**
```python
# test_parallel_tts_service.py
async def test_submit_all_jobs_parallel():
    """All segment jobs submitted simultaneously"""
    service = ParallelTTSService()
    segments = [create_segment(i) for i in range(5)]

    job_ids = await service.submit_all_jobs(segments)

    assert len(job_ids) == 5
    # Verify all jobs have 'pending' status
```

**Step 2: GREEN - Minimal implementation**
```python
# parallel_tts_service.py
async def submit_all_jobs(self, segments):
    tasks = [self._submit_single_job(seg) for seg in segments]
    return await asyncio.gather(*tasks)
```

**Step 3: REFACTOR - Add error handling, logging, etc.**

---

## 9. Rollback Plan

### Rollback Triggers
- [ ] Parallel processing causes data corruption
- [ ] TTS job failures increase significantly
- [ ] Audio quality issues in concatenated segments
- [ ] Performance regression (slower than sequential)

---

### 9.1 Rollback Steps

**Step 1: Disable Parallel Processing (Immediate)**
```sql
UPDATE podforger_config
SET config_value = 'false'
WHERE config_key = 'tts_parallel_enabled';
```

**Step 2: Revert Code (If Needed)**
```bash
git revert <F111-commit-sha>
git push origin main
```

**Step 3: Rollback Database Migration**
```bash
alembic downgrade -1
alembic current
```

**Step 4: Verify Application**
```bash
curl http://localhost:8000/health
pytest tests/smoke/
```

---

### 9.2 Feature Flag for Gradual Rollout

The `tts_parallel_enabled` config allows toggling without code deployment:
- `true`: Use parallel TTS processing
- `false`: Use sequential TTS processing (original behavior)

---

## 10. Acceptance Criteria

### Functional Criteria
- [x] All segment TTS jobs submitted in parallel (not sequential)
- [x] News segments split into sub-segments for parallel processing
- [x] Sub-segment audio files concatenated correctly
- [x] Episode audio identical quality to sequential processing
- [x] Progress reporting works with parallel processing
- [x] Error handling maintains episode integrity on partial failures

### Technical Criteria
- [x] Episode generation time reduced by 5-10x
- [x] Database schema supports sub-segments
- [x] TTS jobs can reference either segments or sub-segments
- [x] Configuration allows enabling/disabling parallel processing
- [x] Fallback to sequential processing when disabled

### Testing Criteria
- [x] Unit tests for parallel submission, polling, concatenation
- [x] Integration tests for full episode generation
- [x] Performance tests verify speedup
- [x] Test coverage ≥ 85%

---

## 11. Definition of Done

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)
- [ ] No security vulnerabilities (`bandit` scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] Code comments added for complex parallel logic
- [ ] Docstrings added for all public functions

### Database ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new schema
- [ ] Test database schema updated
- [ ] Seed data created and tested

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met (5-10x speedup)

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F111-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F111-code-review-prompt.md`
- **Agent Launch**: `docs/prompts/F111-agent-launch.md`
- **Implementation Report**: `docs/reports/F111-implementation-report.md`
- **Code Review Report**: `docs/reports/F111-code-review-report.md`

### Related Features
- **Depends On**: DD-16, DD-F007, F085, F104
- **Blocks**: None
- **Related**: F107 (Episode Generation Progress Feedback)

---

## Appendix A: Sequence Diagrams

### A.1 Parallel Segment Processing Flow

```
┌─────────┐    ┌─────────────────┐    ┌───────────┐    ┌───────────┐
│ Episode │    │ ParallelTTSServ │    │ TTSClient │    │ TTSWorker │
│ Service │    │                 │    │           │    │ (N workers)│
└────┬────┘    └────────┬────────┘    └─────┬─────┘    └─────┬─────┘
     │                   │                   │                │
     │ process_episode() │                   │                │
     │──────────────────►│                   │                │
     │                   │                   │                │
     │                   │ submit_job(seg1)  │                │
     │                   │──────────────────►│                │
     │                   │ submit_job(seg2)  │                │
     │                   │──────────────────►│  (all parallel)│
     │                   │ submit_job(seg3)  │                │
     │                   │──────────────────►│                │
     │                   │                   │                │
     │                   │     job_ids       │                │
     │                   │◄──────────────────│                │
     │                   │                   │                │
     │                   │ poll_all(job_ids) │                │
     │                   │──────────────────►│                │
     │                   │                   │  process jobs  │
     │                   │                   │───────────────►│
     │                   │                   │◄───────────────│
     │                   │   all completed   │                │
     │                   │◄──────────────────│                │
     │                   │                   │                │
     │   audio_paths[]   │                   │                │
     │◄──────────────────│                   │                │
     │                   │                   │                │
```

### A.2 News Sub-Segment Flow

```
┌──────────┐    ┌───────────────┐    ┌─────────────────┐    ┌───────────┐
│ Parallel │    │ SubSegment    │    │ ParallelTTS     │    │ Concat    │
│ TTSServ  │    │ Service       │    │ Service         │    │ Service   │
└────┬─────┘    └───────┬───────┘    └────────┬────────┘    └─────┬─────┘
     │                   │                     │                   │
     │ is news segment?  │                     │                   │
     │──────────────────►│                     │                   │
     │                   │                     │                   │
     │  create_subs()    │                     │                   │
     │──────────────────►│                     │                   │
     │                   │                     │                   │
     │  sub_segments[]   │                     │                   │
     │◄──────────────────│                     │                   │
     │                   │                     │                   │
     │        submit_sub_segment_jobs()        │                   │
     │────────────────────────────────────────►│                   │
     │                   │                     │                   │
     │        poll_sub_segment_jobs()          │                   │
     │────────────────────────────────────────►│                   │
     │                   │                     │                   │
     │                 all_completed           │                   │
     │◄────────────────────────────────────────│                   │
     │                   │                     │                   │
     │              concatenate_audio()                            │
     │────────────────────────────────────────────────────────────►│
     │                   │                     │                   │
     │              segment_audio_path                             │
     │◄────────────────────────────────────────────────────────────│
     │                   │                     │                   │
```

---

## Appendix B: Configuration Reference

| Config Key | Default | Description |
|------------|---------|-------------|
| `tts_parallel_enabled` | `true` | Enable parallel TTS processing |
| `tts_news_sub_segments_enabled` | `true` | Enable news sub-segment splitting |
| `tts_max_concurrent_jobs` | `0` | Max concurrent jobs (0=unlimited) |
| `tts_sub_segment_crossfade_ms` | `200` | Crossfade between sub-segments |
| `tts_parallel_poll_interval_ms` | `2000` | Polling interval for job status |

---

**Document End**
