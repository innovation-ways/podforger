# F031-Part1 - Playback History and Resume: Database Schema & Backend Core Services

**Feature ID**: F031-Part1
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: TBD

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

This is **Part 1 of 3** for F031: Playback History and Resume. This part implements the foundational database schema and backend core services to track user listening history and playback progress.

**What Part 1 Delivers**:
- Database schema for playback tracking (`playback_history`, `playback_progress`)
- SQLAlchemy models with proper relationships
- Core service layer (business logic)
- Complete unit tests with 85%+ coverage
- Updated database documentation

**UX Goal**: Match the seamless resume experience of Spotify, YouTube, and other modern media platforms where users can pick up exactly where they left off.

### Feature ID
- **ID**: F031-Part1
- **Phase**: Phase 2 - Frontend & Admin UI
- **Priority**: HIGH (user-facing feature, competitive parity)
- **Effort Estimate**: Medium (2-3 days)

### Dependencies
- **Depends On**: None - foundational layer
- **Blocks**:
  - F031-Part2: Backend API Endpoints (requires Part 1 schema)
  - F031-Part3: Frontend Integration (requires Parts 1 & 2)

### Affected Modules
- [x] Backend (Python/FastAPI)
- [x] Database (PostgreSQL)
- [ ] Frontend (Next.js/React) - handled in Part 3
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Parent Feature**: F031 - Playback History and Resume (all 3 parts)
- **Database Schema**: `docs/db_datamodel.md` (will be updated)
- **Architecture**: `docs/architecture.md`
- **Roadmap**: `docs/project_roadmap.md`

---

## 2. Database Changes

### Schema Changes Required
- [x] **YES** - Database schema will be modified (complete sections below)

---

### 2.1 Migration Details

#### Migration File
- **File Name**: `2025_11_09_1400_f031_part1_playback_tracking.py`
- **Location**: `backend/alembic/versions/`

#### Migration Description
Create two new tables for tracking playback history and progress:
1. `playback_history` - Complete listening history with metadata
2. `playback_progress` - Current playback position per user per episode

#### Migration SQL (upgrade)
```sql
-- Create playback_history table
CREATE TABLE playback_history (
    history_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    episode_id INTEGER NOT NULL REFERENCES episodes(episode_id) ON DELETE CASCADE,
    podcast_id INTEGER NOT NULL REFERENCES podcasts(podcast_id) ON DELETE CASCADE,

    -- Playback metadata
    last_played_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    listen_count INTEGER NOT NULL DEFAULT 1,
    total_listen_time_seconds INTEGER NOT NULL DEFAULT 0,
    completion_percentage INTEGER NOT NULL DEFAULT 0,

    -- Status tracking
    is_completed BOOLEAN NOT NULL DEFAULT FALSE,
    is_favorite BOOLEAN NOT NULL DEFAULT FALSE,

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CONSTRAINT chk_completion_percentage CHECK (completion_percentage >= 0 AND completion_percentage <= 100)
);

-- Create playback_progress table
CREATE TABLE playback_progress (
    progress_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    episode_id INTEGER NOT NULL REFERENCES episodes(episode_id) ON DELETE CASCADE,

    -- Playback position
    current_position_seconds INTEGER NOT NULL DEFAULT 0,
    episode_duration_seconds INTEGER,  -- Cached from episode

    -- Resume metadata
    last_updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    last_device VARCHAR(100),  -- e.g., "web", "mobile", "desktop"

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    -- Constraints
    CONSTRAINT chk_current_position CHECK (current_position_seconds >= 0),
    CONSTRAINT uq_user_episode_progress UNIQUE (user_id, episode_id)
);

-- Indexes for playback_history
CREATE INDEX idx_playback_history_user_id ON playback_history(user_id);
CREATE INDEX idx_playback_history_episode_id ON playback_history(episode_id);
CREATE INDEX idx_playback_history_podcast_id ON playback_history(podcast_id);
CREATE INDEX idx_playback_history_last_played ON playback_history(user_id, last_played_at DESC);
CREATE INDEX idx_playback_history_incomplete ON playback_history(user_id, is_completed)
    WHERE is_completed = FALSE;

-- Indexes for playback_progress
CREATE INDEX idx_playback_progress_user_id ON playback_progress(user_id);
CREATE INDEX idx_playback_progress_episode_id ON playback_progress(episode_id);
CREATE INDEX idx_playback_progress_last_updated ON playback_progress(user_id, last_updated_at DESC);

-- Trigger to auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_playback_history_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER playback_history_updated_at_trigger
    BEFORE UPDATE ON playback_history
    FOR EACH ROW
    EXECUTE FUNCTION update_playback_history_updated_at();
```

#### Migration SQL (downgrade)
```sql
-- Drop triggers
DROP TRIGGER IF EXISTS playback_history_updated_at_trigger ON playback_history;
DROP FUNCTION IF EXISTS update_playback_history_updated_at();

-- Drop indexes
DROP INDEX IF EXISTS idx_playback_progress_last_updated;
DROP INDEX IF EXISTS idx_playback_progress_episode_id;
DROP INDEX IF EXISTS idx_playback_progress_user_id;
DROP INDEX IF EXISTS idx_playback_history_incomplete;
DROP INDEX IF EXISTS idx_playback_history_last_played;
DROP INDEX IF EXISTS idx_playback_history_podcast_id;
DROP INDEX IF EXISTS idx_playback_history_episode_id;
DROP INDEX IF EXISTS idx_playback_history_user_id;

-- Drop tables
DROP TABLE IF EXISTS playback_progress;
DROP TABLE IF EXISTS playback_history;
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

#### Tables Modified/Created

**Table Name**: `playback_history`

**Action**: [x] New Table  [ ] Modified Existing

**Schema Definition**: See migration SQL above

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| history_id | SERIAL | NO | AUTO | Primary key |
| user_id | INTEGER | NO | - | Foreign key to users (CASCADE on delete) |
| episode_id | INTEGER | NO | - | Foreign key to episodes (CASCADE on delete) |
| podcast_id | INTEGER | NO | - | Foreign key to podcasts (CASCADE on delete) |
| last_played_at | TIMESTAMP WITH TIME ZONE | NO | NOW() | Last time user played this episode |
| listen_count | INTEGER | NO | 1 | Number of times user played this episode |
| total_listen_time_seconds | INTEGER | NO | 0 | Total time spent listening (sum of all sessions) |
| completion_percentage | INTEGER | NO | 0 | Percentage of episode completed (0-100) |
| is_completed | BOOLEAN | NO | FALSE | True if user finished the episode |
| is_favorite | BOOLEAN | NO | FALSE | True if user marked as favorite |
| created_at | TIMESTAMP WITH TIME ZONE | NO | NOW() | Record creation timestamp |
| updated_at | TIMESTAMP WITH TIME ZONE | NO | NOW() | Last update timestamp (auto-updated by trigger) |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_playback_history_user_id | user_id | BTREE | Fast lookup by user |
| idx_playback_history_episode_id | episode_id | BTREE | Fast lookup by episode |
| idx_playback_history_podcast_id | podcast_id | BTREE | Fast lookup by podcast |
| idx_playback_history_last_played | user_id, last_played_at DESC | BTREE | Recent history queries |
| idx_playback_history_incomplete | user_id, is_completed | BTREE (partial) | "Continue listening" widget |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| user_id | users(user_id) | CASCADE | CASCADE |
| episode_id | episodes(episode_id) | CASCADE | CASCADE |
| podcast_id | podcasts(podcast_id) | CASCADE | CASCADE |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| chk_completion_percentage | CHECK | completion_percentage >= 0 AND completion_percentage <= 100 |

**Triggers**:
- `playback_history_updated_at_trigger`: Auto-update `updated_at` on row modification

---

**Table Name**: `playback_progress`

**Action**: [x] New Table  [ ] Modified Existing

**Schema Definition**: See migration SQL above

**Fields**:
| Field Name | Type | Nullable | Default | Description |
|------------|------|----------|---------|-------------|
| progress_id | SERIAL | NO | AUTO | Primary key |
| user_id | INTEGER | NO | - | Foreign key to users (CASCADE on delete) |
| episode_id | INTEGER | NO | - | Foreign key to episodes (CASCADE on delete) |
| current_position_seconds | INTEGER | NO | 0 | Current playback position in seconds |
| episode_duration_seconds | INTEGER | YES | NULL | Cached episode duration for percentage calc |
| last_updated_at | TIMESTAMP WITH TIME ZONE | NO | NOW() | Last time position was updated |
| last_device | VARCHAR(100) | YES | NULL | Device type (web/mobile/desktop) |
| created_at | TIMESTAMP WITH TIME ZONE | NO | NOW() | Record creation timestamp |

**Indexes**:
| Index Name | Fields | Type | Purpose |
|------------|--------|------|---------|
| idx_playback_progress_user_id | user_id | BTREE | Fast lookup by user |
| idx_playback_progress_episode_id | episode_id | BTREE | Fast lookup by episode |
| idx_playback_progress_last_updated | user_id, last_updated_at DESC | BTREE | Recent progress queries |

**Foreign Keys**:
| Column | References | On Delete | On Update |
|--------|------------|-----------|-----------|
| user_id | users(user_id) | CASCADE | CASCADE |
| episode_id | episodes(episode_id) | CASCADE | CASCADE |

**Constraints**:
| Constraint Name | Type | Definition |
|----------------|------|------------|
| uq_user_episode_progress | UNIQUE | (user_id, episode_id) - one progress record per user per episode |
| chk_current_position | CHECK | current_position_seconds >= 0 |

---

### 2.3 docs/db_datamodel.md Update

**Sections to Update**:
- [x] Table count in header (+2 new tables: `playback_history`, `playback_progress`)
- [x] New table section (playback tracking category)
- [x] Indexes section
- [x] Foreign keys section
- [x] "Referenced By" section for `users`, `episodes`, `podcasts`

**Documentation Snippet** (copy this into db_datamodel.md):
```markdown
### Playback Tracking Tables

#### Table: `playback_history`
- **Type**: Table
- **Description**: Complete listening history for users with metadata and completion tracking

**Fields:**
- history_id (SERIAL, PRIMARY KEY)
- user_id (INTEGER, NOT NULL, FK to users) - User who played the episode
- episode_id (INTEGER, NOT NULL, FK to episodes) - Episode that was played
- podcast_id (INTEGER, NOT NULL, FK to podcasts) - Podcast containing episode
- last_played_at (TIMESTAMP WITH TIME ZONE, NOT NULL, DEFAULT NOW()) - Last playback timestamp
- listen_count (INTEGER, NOT NULL, DEFAULT 1) - Number of times played
- total_listen_time_seconds (INTEGER, NOT NULL, DEFAULT 0) - Total listening duration
- completion_percentage (INTEGER, NOT NULL, DEFAULT 0) - Percentage completed (0-100)
- is_completed (BOOLEAN, NOT NULL, DEFAULT FALSE) - Episode fully completed flag
- is_favorite (BOOLEAN, NOT NULL, DEFAULT FALSE) - User favorite flag
- created_at (TIMESTAMP WITH TIME ZONE, NOT NULL, DEFAULT NOW())
- updated_at (TIMESTAMP WITH TIME ZONE, NOT NULL, DEFAULT NOW()) - Auto-updated by trigger

**Indexes:**
- idx_playback_history_user_id (user_id)
- idx_playback_history_episode_id (episode_id)
- idx_playback_history_podcast_id (podcast_id)
- idx_playback_history_last_played (user_id, last_played_at DESC)
- idx_playback_history_incomplete (user_id, is_completed) WHERE is_completed = FALSE

**Foreign Keys:**
- user_id → users.user_id (ON DELETE CASCADE)
- episode_id → episodes.episode_id (ON DELETE CASCADE)
- podcast_id → podcasts.podcast_id (ON DELETE CASCADE)

**Constraints:**
- chk_completion_percentage: completion_percentage BETWEEN 0 AND 100

**Triggers:**
- playback_history_updated_at_trigger: Auto-update updated_at on modification

---

#### Table: `playback_progress`
- **Type**: Table
- **Description**: Current playback position per user per episode for resume functionality

**Fields:**
- progress_id (SERIAL, PRIMARY KEY)
- user_id (INTEGER, NOT NULL, FK to users) - User ID
- episode_id (INTEGER, NOT NULL, FK to episodes) - Episode ID
- current_position_seconds (INTEGER, NOT NULL, DEFAULT 0) - Current playback position
- episode_duration_seconds (INTEGER, NULL) - Cached episode duration
- last_updated_at (TIMESTAMP WITH TIME ZONE, NOT NULL, DEFAULT NOW()) - Last update time
- last_device (VARCHAR(100), NULL) - Device type (web/mobile/desktop)
- created_at (TIMESTAMP WITH TIME ZONE, NOT NULL, DEFAULT NOW())

**Indexes:**
- idx_playback_progress_user_id (user_id)
- idx_playback_progress_episode_id (episode_id)
- idx_playback_progress_last_updated (user_id, last_updated_at DESC)

**Foreign Keys:**
- user_id → users.user_id (ON DELETE CASCADE)
- episode_id → episodes.episode_id (ON DELETE CASCADE)

**Constraints:**
- uq_user_episode_progress: UNIQUE (user_id, episode_id)
- chk_current_position: current_position_seconds >= 0
```

---

### 2.4 Test Database Update

#### conftest.py Changes
- [x] Test fixtures updated to include new tables
- [x] Test data factories created (`PlaybackHistoryFactory`, `PlaybackProgressFactory`)
- [x] Database session fixtures compatible with new schema

#### Test Database Schema Validation
- [ ] Tests run successfully against new schema
- [ ] Test data creation works with new fields
- [ ] Foreign key constraints work in tests
- [ ] Unique constraint (user_id, episode_id) enforced in tests

---

## 3. API Changes

### API Changes Required
- [ ] **NO** - No API endpoints in Part 1 (handled in Part 2)

**Justification**: Part 1 is database schema and service layer only. API endpoints will be added in Part 2.

---

## 4. Seed Data / Configuration

### Seed Data Required
- [ ] **NO** - No seed data required

**Justification**: Playback tracking data is user-generated, not seeded.

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 85%
- **Target Coverage**: 90%+

---

### 5.1 Unit Tests

**Test File**: `backend/tests/unit/services/test_playback_history_service.py`

**Test Cases Required** (30+ tests):

#### PlaybackHistoryService Tests (15 tests)

```python
# Happy Path Tests
def test_record_playback_creates_history_entry()
def test_record_playback_updates_existing_entry()
def test_get_user_history_returns_recent_episodes()
def test_get_user_history_pagination_works()
def test_mark_as_completed_updates_completion_status()
def test_mark_as_favorite_toggles_favorite_flag()

# Business Logic Tests
def test_record_playback_increments_listen_count()
def test_record_playback_updates_total_listen_time()
def test_record_playback_calculates_completion_percentage()
def test_mark_as_completed_sets_percentage_to_100()

# Error Handling Tests
def test_record_playback_invalid_user_raises_error()
def test_record_playback_invalid_episode_raises_error()
def test_get_user_history_nonexistent_user_returns_empty()

# Edge Cases
def test_record_playback_with_zero_duration()
def test_get_user_history_with_filters()
```

**Test File**: `backend/tests/unit/services/test_playback_progress_service.py`

**Test Cases Required** (15 tests):

```python
# Happy Path Tests
def test_update_progress_creates_new_record()
def test_update_progress_updates_existing_record()
def test_get_resume_position_returns_saved_position()
def test_delete_progress_removes_record()

# Business Logic Tests
def test_update_progress_stores_device_info()
def test_update_progress_updates_last_updated_timestamp()
def test_get_resume_position_returns_none_if_not_exists()

# Idempotency Tests
def test_update_progress_same_position_twice_is_idempotent()
def test_update_progress_upsert_behavior()

# Error Handling Tests
def test_update_progress_invalid_user_raises_error()
def test_update_progress_invalid_episode_raises_error()
def test_update_progress_negative_position_raises_error()

# Edge Cases
def test_update_progress_position_exceeds_duration()
def test_get_resume_position_with_null_duration()
def test_delete_progress_nonexistent_record_no_error()
```

---

### 5.2 Integration Tests

**Test File**: `backend/tests/integration/test_playback_tracking_integration.py`

**Test Cases Required** (10 tests):

```python
def test_playback_history_cascade_delete_on_user_deletion()
def test_playback_history_cascade_delete_on_episode_deletion()
def test_playback_progress_unique_constraint_enforced()
def test_playback_progress_cascade_delete_on_user_deletion()
def test_playback_history_completion_percentage_constraint()
def test_playback_history_updated_at_trigger_works()
def test_playback_history_indexes_improve_query_performance()
def test_playback_progress_current_position_constraint()
def test_concurrent_progress_updates_handled_correctly()
def test_playback_history_and_progress_consistency()
```

---

### 5.3 Frontend Tests (if applicable)
**Not applicable** - Part 1 has no frontend components.

---

### 5.4 E2E Tests (if applicable)
**Not applicable** - Part 1 has no user-facing features.

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Not applicable (no API endpoints in Part 1)
- [x] **Authorization Required**: Not applicable (no API endpoints in Part 1)
- [x] **Input Validation**: Service layer validates all inputs
- [x] **Output Sanitization**: Not applicable (no user-facing output in Part 1)

---

### 6.1 Input Validation

**Service Layer Validation**:
| Parameter | Validation Rules |
|-----------|------------------|
| user_id | Must exist in users table, must be positive integer |
| episode_id | Must exist in episodes table, must be positive integer |
| podcast_id | Must exist in podcasts table, must be positive integer |
| current_position_seconds | Must be >= 0, must be integer |
| completion_percentage | Must be between 0 and 100 |
| listen_count | Must be >= 1 |

**Validation Implementation**:
```python
from pydantic import BaseModel, Field, validator

class PlaybackProgressUpdate(BaseModel):
    user_id: int = Field(..., gt=0)
    episode_id: int = Field(..., gt=0)
    current_position_seconds: int = Field(..., ge=0)
    episode_duration_seconds: int | None = Field(None, ge=0)

    @validator('current_position_seconds')
    def validate_position(cls, v, values):
        if 'episode_duration_seconds' in values and values['episode_duration_seconds']:
            if v > values['episode_duration_seconds']:
                raise ValueError("Position cannot exceed episode duration")
        return v
```

---

### 6.2 Security Checklist

- [x] **SQL Injection Prevention**: All queries use SQLAlchemy ORM (parameterized)
- [x] **XSS Prevention**: Not applicable (no HTML output in Part 1)
- [x] **CSRF Prevention**: Not applicable (no API endpoints in Part 1)
- [x] **Authentication**: Not applicable (no API endpoints in Part 1)
- [x] **Authorization**: Not applicable (no API endpoints in Part 1)
- [x] **Secrets Management**: No secrets required
- [x] **Rate Limiting**: Not applicable (no API endpoints in Part 1)
- [x] **HTTPS Only**: Not applicable (database layer)

---

### 6.3 Security Scanning

**Tools to Run**:
- [x] `bandit -r backend/` (Python security scanner)
- [ ] `npm audit` (Not applicable - no frontend code)
- [x] Manual review of database constraints

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Service method execution | < 50ms | Unit test timing |
| Database query time | < 20ms | Query EXPLAIN |
| History retrieval (100 records) | < 100ms | Integration test |
| Progress update | < 10ms | Unit test timing |

---

### 7.1 Database Performance

**Query Optimization**:
- [x] No N+1 queries (services use batch operations where possible)
- [x] Appropriate indexes defined for all foreign keys
- [x] Partial index for incomplete episodes (common query pattern)
- [x] Pagination supported for history retrieval

**Example Optimized Query**:
```sql
-- GOOD: Single query with joins for history retrieval
SELECT
    ph.*,
    e.title as episode_title,
    e.audio_duration_seconds,
    p.title as podcast_title,
    p.cover_image
FROM playback_history ph
JOIN episodes e ON e.episode_id = ph.episode_id
JOIN podcasts p ON p.podcast_id = ph.podcast_id
WHERE ph.user_id = :user_id
ORDER BY ph.last_played_at DESC
LIMIT 20 OFFSET :offset;

-- Index used: idx_playback_history_last_played (user_id, last_played_at DESC)
```

**Index Strategy**:
1. **User-centric queries**: `idx_playback_history_user_id`, `idx_playback_progress_user_id`
2. **Recent history**: `idx_playback_history_last_played` (composite: user_id + last_played_at DESC)
3. **Continue listening widget**: `idx_playback_history_incomplete` (partial index on incomplete episodes)
4. **Episode lookup**: `idx_playback_history_episode_id`, `idx_playback_progress_episode_id`

---

### 7.2 Caching Strategy

**Caching Needed**: [ ] Yes [x] No

**Justification**: Part 1 is database and service layer only. Caching will be implemented in Part 2 (API layer) if needed.

**Future Consideration** (Part 2):
- Cache recent history for 5 minutes (Redis)
- Cache resume position for 1 minute (in-memory)
- Invalidate on progress update

---

## 8. Implementation Details

### 8.1 Backend Implementation

**Files to Create/Modify**:
- `backend/app/models/playback_history.py` - PlaybackHistory model (NEW)
- `backend/app/models/playback_progress.py` - PlaybackProgress model (NEW)
- `backend/app/services/playback_history_service.py` - Business logic (NEW)
- `backend/app/services/playback_progress_service.py` - Business logic (NEW)
- `backend/alembic/versions/2025_11_09_1400_f031_part1_playback_tracking.py` - Migration (NEW)
- `backend/tests/unit/services/test_playback_history_service.py` - Unit tests (NEW)
- `backend/tests/unit/services/test_playback_progress_service.py` - Unit tests (NEW)
- `backend/tests/integration/test_playback_tracking_integration.py` - Integration tests (NEW)

**Key Classes/Services**:

#### PlaybackHistory Model
```python
from sqlalchemy import Column, Integer, String, Boolean, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship
from app.core.database import Base

class PlaybackHistory(Base):
    """User's playback history for episodes"""

    __tablename__ = "playback_history"

    history_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    episode_id = Column(Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False)
    podcast_id = Column(Integer, ForeignKey("podcasts.podcast_id", ondelete="CASCADE"), nullable=False)

    # Playback metadata
    last_played_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    listen_count = Column(Integer, nullable=False, default=1)
    total_listen_time_seconds = Column(Integer, nullable=False, default=0)
    completion_percentage = Column(Integer, nullable=False, default=0)

    # Status flags
    is_completed = Column(Boolean, nullable=False, default=False)
    is_favorite = Column(Boolean, nullable=False, default=False)

    # Timestamps
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Constraints
    __table_args__ = (
        CheckConstraint('completion_percentage >= 0 AND completion_percentage <= 100', name='chk_completion_percentage'),
    )

    # Relationships
    user = relationship("User", back_populates="playback_history")
    episode = relationship("Episode", back_populates="playback_history")
    podcast = relationship("Podcast", back_populates="playback_history")
```

#### PlaybackProgress Model
```python
from sqlalchemy import Column, Integer, String, TIMESTAMP, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.orm import relationship
from app.core.database import Base

class PlaybackProgress(Base):
    """Current playback progress for resuming episodes"""

    __tablename__ = "playback_progress"

    progress_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    episode_id = Column(Integer, ForeignKey("episodes.episode_id", ondelete="CASCADE"), nullable=False)

    # Position tracking
    current_position_seconds = Column(Integer, nullable=False, default=0)
    episode_duration_seconds = Column(Integer, nullable=True)

    # Metadata
    last_updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    last_device = Column(String(100), nullable=True)

    # Timestamps
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Constraints
    __table_args__ = (
        UniqueConstraint('user_id', 'episode_id', name='uq_user_episode_progress'),
        CheckConstraint('current_position_seconds >= 0', name='chk_current_position'),
    )

    # Relationships
    user = relationship("User", back_populates="playback_progress")
    episode = relationship("Episode", back_populates="playback_progress")
```

#### PlaybackHistoryService
```python
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, desc
from app.models.playback_history import PlaybackHistory
from app.models.episode import Episode
from datetime import datetime

class PlaybackHistoryService:
    """Service for managing playback history"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def record_playback(
        self,
        user_id: int,
        episode_id: int,
        podcast_id: int,
        listen_time_seconds: int,
        completion_percentage: int
    ) -> PlaybackHistory:
        """
        Record or update playback history entry

        Args:
            user_id: User ID
            episode_id: Episode ID
            podcast_id: Podcast ID
            listen_time_seconds: Time spent listening in this session
            completion_percentage: Current completion percentage

        Returns:
            Updated or created PlaybackHistory record
        """
        # Check if history entry exists
        stmt = select(PlaybackHistory).where(
            PlaybackHistory.user_id == user_id,
            PlaybackHistory.episode_id == episode_id
        )
        result = await self.db.execute(stmt)
        history = result.scalar_one_or_none()

        if history:
            # Update existing entry
            history.last_played_at = datetime.utcnow()
            history.listen_count += 1
            history.total_listen_time_seconds += listen_time_seconds
            history.completion_percentage = completion_percentage
            history.is_completed = (completion_percentage >= 95)  # Consider 95%+ as completed
        else:
            # Create new entry
            history = PlaybackHistory(
                user_id=user_id,
                episode_id=episode_id,
                podcast_id=podcast_id,
                listen_count=1,
                total_listen_time_seconds=listen_time_seconds,
                completion_percentage=completion_percentage,
                is_completed=(completion_percentage >= 95)
            )
            self.db.add(history)

        await self.db.commit()
        await self.db.refresh(history)
        return history

    async def get_user_history(
        self,
        user_id: int,
        limit: int = 20,
        offset: int = 0,
        include_completed: bool = True
    ) -> List[PlaybackHistory]:
        """
        Get user's playback history

        Args:
            user_id: User ID
            limit: Max records to return
            offset: Pagination offset
            include_completed: Include completed episodes

        Returns:
            List of PlaybackHistory records
        """
        stmt = select(PlaybackHistory).where(
            PlaybackHistory.user_id == user_id
        )

        if not include_completed:
            stmt = stmt.where(PlaybackHistory.is_completed == False)

        stmt = stmt.order_by(desc(PlaybackHistory.last_played_at))
        stmt = stmt.limit(limit).offset(offset)

        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def mark_as_completed(self, user_id: int, episode_id: int) -> PlaybackHistory:
        """Mark episode as completed"""
        stmt = select(PlaybackHistory).where(
            PlaybackHistory.user_id == user_id,
            PlaybackHistory.episode_id == episode_id
        )
        result = await self.db.execute(stmt)
        history = result.scalar_one()

        history.is_completed = True
        history.completion_percentage = 100

        await self.db.commit()
        await self.db.refresh(history)
        return history

    async def toggle_favorite(self, user_id: int, episode_id: int) -> PlaybackHistory:
        """Toggle favorite status"""
        stmt = select(PlaybackHistory).where(
            PlaybackHistory.user_id == user_id,
            PlaybackHistory.episode_id == episode_id
        )
        result = await self.db.execute(stmt)
        history = result.scalar_one()

        history.is_favorite = not history.is_favorite

        await self.db.commit()
        await self.db.refresh(history)
        return history
```

#### PlaybackProgressService
```python
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.models.playback_progress import PlaybackProgress
from datetime import datetime

class PlaybackProgressService:
    """Service for managing playback progress (resume positions)"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def update_progress(
        self,
        user_id: int,
        episode_id: int,
        current_position_seconds: int,
        episode_duration_seconds: Optional[int] = None,
        device: Optional[str] = None
    ) -> PlaybackProgress:
        """
        Update playback progress (upsert operation)

        Args:
            user_id: User ID
            episode_id: Episode ID
            current_position_seconds: Current playback position
            episode_duration_seconds: Total episode duration (optional)
            device: Device type (web/mobile/desktop)

        Returns:
            Updated or created PlaybackProgress record
        """
        # Try to get existing progress
        stmt = select(PlaybackProgress).where(
            PlaybackProgress.user_id == user_id,
            PlaybackProgress.episode_id == episode_id
        )
        result = await self.db.execute(stmt)
        progress = result.scalar_one_or_none()

        if progress:
            # Update existing
            progress.current_position_seconds = current_position_seconds
            if episode_duration_seconds:
                progress.episode_duration_seconds = episode_duration_seconds
            progress.last_updated_at = datetime.utcnow()
            progress.last_device = device
        else:
            # Create new
            progress = PlaybackProgress(
                user_id=user_id,
                episode_id=episode_id,
                current_position_seconds=current_position_seconds,
                episode_duration_seconds=episode_duration_seconds,
                last_device=device
            )
            self.db.add(progress)

        await self.db.commit()
        await self.db.refresh(progress)
        return progress

    async def get_resume_position(
        self,
        user_id: int,
        episode_id: int
    ) -> Optional[PlaybackProgress]:
        """
        Get resume position for episode

        Args:
            user_id: User ID
            episode_id: Episode ID

        Returns:
            PlaybackProgress record or None
        """
        stmt = select(PlaybackProgress).where(
            PlaybackProgress.user_id == user_id,
            PlaybackProgress.episode_id == episode_id
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def delete_progress(self, user_id: int, episode_id: int) -> bool:
        """
        Delete progress record (e.g., user wants to restart episode)

        Args:
            user_id: User ID
            episode_id: Episode ID

        Returns:
            True if deleted, False if not found
        """
        stmt = delete(PlaybackProgress).where(
            PlaybackProgress.user_id == user_id,
            PlaybackProgress.episode_id == episode_id
        )
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount > 0
```

---

### 8.2 Frontend Implementation
**Not applicable** - Part 1 has no frontend code.

---

### 8.3 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Phase 1: Database Models (RED → GREEN → REFACTOR)**
1. RED: Write test for PlaybackHistory model creation
2. GREEN: Create minimal PlaybackHistory model
3. REFACTOR: Add relationships, constraints, indexes
4. Repeat for PlaybackProgress model

**Phase 2: Services (RED → GREEN → REFACTOR)**
1. RED: Write test for `record_playback()` method
2. GREEN: Implement minimal working version
3. REFACTOR: Add error handling, validation, optimization
4. Repeat for all service methods

**Phase 3: Integration (RED → GREEN → REFACTOR)**
1. RED: Write test for cascade delete behavior
2. GREEN: Ensure foreign key constraints work
3. REFACTOR: Optimize query performance with indexes

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Migration fails to apply
- [ ] Migration breaks existing functionality
- [ ] Performance degrades significantly
- [ ] Tests fail after deployment

---

### 9.1 Rollback Steps

**Step 1: Rollback Database Migration**
```bash
# Rollback to previous version
cd backend
alembic downgrade -1

# Verify rollback successful
alembic current
psql -d podforger -c "SELECT * FROM alembic_version;"
```

**Step 2: Revert Code**
```bash
# Revert commit
git revert <commit-sha>
git push origin claude/f031-playback-history-docs-011CUxyzSMWPMHthdarXhryZ
```

**Step 3: Verify Application**
```bash
# Check application health
pytest backend/tests/

# Verify no broken references
rg "PlaybackHistory|PlaybackProgress" backend/
```

---

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] No data loss during rollback
- [ ] Application functions normally after rollback

---

## 10. Acceptance Criteria

All criteria must be met for Part 1 to be considered complete:

### Functional Criteria
- [ ] PlaybackHistory table created with all specified fields
- [ ] PlaybackProgress table created with all specified fields
- [ ] Foreign key constraints working (CASCADE delete)
- [ ] Unique constraint enforced (one progress per user per episode)
- [ ] Check constraints enforced (completion 0-100, position >= 0)
- [ ] Trigger auto-updates `updated_at` on playback_history
- [ ] All indexes created and functional
- [ ] PlaybackHistoryService implements all methods
- [ ] PlaybackProgressService implements all methods
- [ ] Service methods handle errors gracefully

### Technical Criteria
- [ ] Migration upgrade works without errors
- [ ] Migration downgrade works without errors
- [ ] Database schema matches design specification
- [ ] All relationships defined in models
- [ ] Models include proper constraints
- [ ] Services use async/await correctly

### Testing Criteria
- [ ] All unit tests pass (100% pass rate)
- [ ] All integration tests pass
- [ ] Test coverage ≥ 85%
- [ ] Tests cover happy path + errors + edge cases
- [ ] No skipped tests without justification

### Documentation Criteria
- [ ] docs/db_datamodel.md updated with new tables
- [ ] Table count in header incremented by 2
- [ ] Indexes documented
- [ ] Foreign keys documented
- [ ] Constraints documented

---

## 11. Definition of Done

All items must be checked before Part 1 is considered DONE:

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
- [ ] Table count updated in header
- [ ] Code comments added for complex logic
- [ ] Docstrings added for all public functions

### Database ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] `docs/db_datamodel.md` updated with new schema
- [ ] Test database schema updated
- [ ] Foreign key constraints verified
- [ ] Check constraints verified
- [ ] Unique constraints verified
- [ ] Indexes verified
- [ ] Trigger verified

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Migration tested in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met (query times < 20ms)

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F031-Part1-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F031-Part1-review-prompt.md`
- **Agent Launch**: `docs/prompts/F031-Part1-agent-launch.md`
- **Part 2**: `docs/design/F031-Part2-Backend-API.md` (depends on Part 1)
- **Part 3**: `docs/design/F031-Part3-Frontend-Integration.md` (depends on Parts 1 & 2)

### Related Features
- **Depends On**: None
- **Blocks**: F031-Part2, F031-Part3
- **Related**: F024 (Mobile Responsive), F020 (API Integration)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `claude/f031-playback-history-docs-011CUxyzSMWPMHthdarXhryZ`
- **Git Commits**: TBD

---

**Document End**
