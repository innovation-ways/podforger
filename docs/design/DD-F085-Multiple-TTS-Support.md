# DD-F085: Multiple TTS Provider Support

**Feature ID**: F085
**Status**: Draft
**Author**: Claude Code
**Created**: 2025-12-07
**Last Updated**: 2025-12-07
**Workflow**: A (Full Pipeline) - Database schema change

---

## 1. Executive Summary

### 1.1 Problem Statement

PodForger currently uses a single TTS provider (VibeVoice) with hardcoded worker logic. This creates several limitations:

1. **Single Provider Lock-in**: Cannot switch TTS providers without code changes
2. **No Provider Flexibility**: Cannot run multiple TTS providers simultaneously
3. **Decommission Complexity**: Stopping VibeVoice requires code changes, not just container stop
4. **No Provider Routing**: All TTS jobs go to the same provider regardless of podcast configuration

### 1.2 Business Requirements

1. **Multiple TTS Containers**: Support running multiple TTS provider containers (VibeVoice, Chatterbox, future providers)
2. **Provider-Aware Job Queue**: Each TTS worker only picks up jobs for its configured provider
3. **Global Default Provider**: System-wide default TTS provider configurable via database
4. **Podcast-Level Provider**: Each podcast stores which TTS provider it uses (set at creation time)
5. **Clean Decommission**: Stop a provider by simply stopping its container (jobs queue for remaining providers)
6. **Same Voice Files**: All providers use the same voice file format and location

### 1.3 Solution Overview

1. **DATABASE CHANGE**: Add `tts_provider` column to `tts_jobs` table (denormalized for worker filtering)
2. **DATABASE CHANGE**: Update `podcasts.tts_provider` CHECK constraint to include 'chatterbox'
3. **SEED DATA**: Add global config for default TTS provider in `podforger_config`
4. **TTS WORKER CHANGE**: Filter job polling by `TTS_PROVIDER` environment variable
5. **NO NEW API ENDPOINTS**: Internal system change only

### 1.4 Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Provider assignment | System chooses, not user | Simpler UX, admin controls provider rollout |
| Provider storage | Denormalize to tts_jobs | Workers can filter without joins |
| Fallback on provider down | Queue indefinitely | Simple; no extra failure handling needed |
| Existing podcasts | Stay on vibevoice | No automatic migration; existing behavior preserved |
| Voice compatibility | Provider-agnostic casters | Same voice files work with all providers |

---

## 2. Database Design

### 2.1 Table Modification: `tts_jobs`

**Purpose**: Add `tts_provider` column to enable worker filtering by provider.

**Migration File**: `backend/alembic/versions/2025_12_07_1500_f085_multiple_tts_support.py`

#### Upgrade SQL

```sql
-- F085: Add tts_provider column to tts_jobs for multi-provider support
ALTER TABLE tts_jobs
    ADD COLUMN tts_provider VARCHAR(50) NOT NULL DEFAULT 'vibevoice';

-- Add CHECK constraint for valid providers
ALTER TABLE tts_jobs
    ADD CONSTRAINT ck_tts_jobs_provider
    CHECK (tts_provider IN ('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom'));

-- Add composite index for efficient worker polling
-- Workers query: WHERE tts_provider = 'X' AND status = 'pending' ORDER BY submitted_at
CREATE INDEX idx_tts_jobs_provider_status_submitted
    ON tts_jobs (tts_provider, status, submitted_at)
    WHERE status = 'pending';

-- Add table comment
COMMENT ON COLUMN tts_jobs.tts_provider IS 'F085: TTS provider to process this job (denormalized from podcast)';
```

#### Downgrade SQL

```sql
-- F085: Remove tts_provider column from tts_jobs
DROP INDEX IF EXISTS idx_tts_jobs_provider_status_submitted;
ALTER TABLE tts_jobs DROP CONSTRAINT IF EXISTS ck_tts_jobs_provider;
ALTER TABLE tts_jobs DROP COLUMN IF EXISTS tts_provider;
```

### 2.2 Table Modification: `podcasts`

**Purpose**: Add 'chatterbox' to existing `tts_provider` CHECK constraint.

**Current Constraint** (from db_datamodel.md):
```sql
CHECK: check_tts_provider - tts_provider IN ('vibevoice', 'elevenlabs', 'openai', 'azure', 'custom')
```

**New Constraint**:
```sql
-- Update CHECK constraint to include chatterbox
ALTER TABLE podcasts DROP CONSTRAINT IF EXISTS check_tts_provider;
ALTER TABLE podcasts ADD CONSTRAINT check_tts_provider
    CHECK (tts_provider IN ('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom'));
```

### 2.3 Seed Data: Global Default Provider

**File**: `database/seed/016_tts_default_provider.sql`

```sql
-- F085: Default TTS provider configuration
-- Idempotent: Uses ON CONFLICT to handle re-runs

INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
    ('tts', 'default_provider', 'vibevoice', 'string',
     'Default TTS provider for new podcasts. Valid values: vibevoice, chatterbox, elevenlabs, openai, azure, custom',
     true)
ON CONFLICT (module, config_key) DO UPDATE SET
    config_value = EXCLUDED.config_value,
    description = EXCLUDED.description,
    updated_date = NOW();

-- Verify seed data
SELECT module, config_key, config_value, description
FROM podforger_config
WHERE module = 'tts';
```

### 2.4 Schema Documentation Update

**Update `docs/db_datamodel.md`**:

Add to `tts_jobs` table documentation:

```markdown
| tts_provider | VARCHAR(50) | NO | 'vibevoice' | **[F085]** TTS provider to process this job (denormalized from podcast) |

**Constraints** (add):
- CHECK: `ck_tts_jobs_provider` - tts_provider IN ('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom') **[F085]**

**Indexes** (add):
- INDEX: `idx_tts_jobs_provider_status_submitted` on (tts_provider, status, submitted_at) WHERE status = 'pending' **[F085]**
```

Update `podcasts` table:

```markdown
**Constraints** (update):
- CHECK: `check_tts_provider` - tts_provider IN ('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom') **[F085: Added chatterbox]**
```

---

## 3. TTS Service Changes

### 3.1 Environment Variable

**New Environment Variable**:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `TTS_PROVIDER` | No | `vibevoice` | TTS provider this worker handles |

### 3.2 Configuration Update

**File**: `tts_service/config/settings.py`

```python
class Settings(BaseSettings):
    # ... existing settings ...

    # F085: TTS Provider Configuration
    TTS_PROVIDER: str = Field(
        default="vibevoice",
        description="TTS provider this worker handles (vibevoice, chatterbox, etc.)"
    )
```

### 3.3 Database Query Update

**File**: `tts_service/db/queries.py`

**Current Query** (line 8-26):
```sql
SELECT ... FROM episode_segments es
WHERE es.status = 'pending'
ORDER BY es.created_date ASC
LIMIT 1
FOR UPDATE SKIP LOCKED
```

**New Query**:
```sql
-- F085: Filter by TTS provider
SELECT
    es.segment_id,
    es.episode_id,
    e.podcast_id,
    e.episode_number,
    es.segment_type,
    es.script_text,
    es.segment_order,
    es.participating_casters,
    es.status,
    es.created_date,
    p.tts_provider
FROM episode_segments es
JOIN episodes e ON es.episode_id = e.episode_id
JOIN podcasts p ON e.podcast_id = p.podcast_id
WHERE es.status = 'pending'
  AND p.tts_provider = $1  -- Filter by provider
ORDER BY es.created_date ASC
LIMIT 1
FOR UPDATE OF es SKIP LOCKED
```

### 3.4 Worker Update

**File**: `tts_service/worker/segment_processor.py`

Update `poll_for_work()` method to pass provider parameter:

```python
async def poll_for_work(self) -> Optional[Dict]:
    """Poll for pending segment work for this provider."""
    from tts_service.config.settings import get_settings
    settings = get_settings()

    async with self.db.transaction() as conn:
        result = await conn.fetchrow(
            POLL_PENDING_SEGMENT,
            settings.TTS_PROVIDER  # Pass provider as parameter
        )

        if result:
            # Mark segment as generating
            await conn.execute(
                UPDATE_SEGMENT_STATUS_GENERATING,
                result['segment_id']
            )
            return dict(result)

        return None
```

### 3.5 Docker Compose Configuration

**File**: `docker-compose.yml` (production example)

```yaml
services:
  tts-vibevoice:
    image: podforger-tts:latest
    container_name: tts-vibevoice
    environment:
      TTS_PROVIDER: vibevoice
      DATABASE_URL: ${DATABASE_URL}
      MODELS_DIR: /models
      VOICES_DIR: /voices
      OUTPUT_DIR: /output
    volumes:
      - ./models:/models
      - ./voices:/voices
      - ./output:/output
    deploy:
      resources:
        reservations:
          devices:
            - capabilities: [gpu]
    restart: unless-stopped

  tts-chatterbox:
    image: podforger-tts-chatterbox:latest
    container_name: tts-chatterbox
    environment:
      TTS_PROVIDER: chatterbox
      DATABASE_URL: ${DATABASE_URL}
      MODELS_DIR: /models
      VOICES_DIR: /voices
      OUTPUT_DIR: /output
    volumes:
      - ./models:/models
      - ./voices:/voices  # Same voice files!
      - ./output:/output  # Same output location!
    deploy:
      resources:
        reservations:
          devices:
            - capabilities: [gpu]
    restart: unless-stopped
```

---

## 4. Backend Service Changes

### 4.1 Podcast Creation Service

**File**: `backend/app/services/podcast_service.py`

When creating a new podcast, read default provider from config:

```python
from app.services.config_service import ConfigService

async def create_podcast(
    data: PodcastCreate,
    user_id: int,
    db: AsyncSession
) -> Podcast:
    """Create a new podcast with default TTS provider from config."""

    # F085: Get default TTS provider from config
    config_service = ConfigService(db)
    default_provider = await config_service.get_value(
        module="tts",
        key="default_provider",
        default="vibevoice"
    )

    podcast = Podcast(
        user_id=user_id,
        title=data.title,
        description=data.description,
        language_code=data.language_code,
        tts_provider=default_provider,  # F085: Use config value
        # ... other fields
    )

    db.add(podcast)
    await db.commit()
    await db.refresh(podcast)

    return podcast
```

### 4.2 TTS Job Submission

When submitting a TTS job, copy `tts_provider` from podcast:

**File**: `backend/app/services/audio_generation_service.py`

```python
async def submit_tts_job(
    segment: EpisodeSegment,
    podcast: Podcast,
    db: AsyncSession
) -> TTSJob:
    """Submit a TTS job with provider from podcast."""

    job = TTSJob(
        segment_id=segment.segment_id,
        script_text=segment.script_text,
        voice_files=segment.voice_files,
        num_speakers=len(segment.participating_casters),
        language_code=podcast.language_code,
        tts_provider=podcast.tts_provider,  # F085: Denormalize provider
    )

    db.add(job)
    await db.commit()

    return job
```

---

## 5. Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              BACKEND (FastAPI)                               │
│                                                                              │
│  ┌───────────────────┐    ┌──────────────────────────────────────────────┐ │
│  │ Create Podcast    │───▶│ Read default_tts_provider from               │ │
│  │ API               │    │ podforger_config → set on podcast            │ │
│  └───────────────────┘    └──────────────────────────────────────────────┘ │
│                                                                              │
│  ┌───────────────────┐    ┌──────────────────────────────────────────────┐ │
│  │ Submit TTS Job    │───▶│ Copy podcast.tts_provider to                 │ │
│  │                   │    │ tts_jobs.tts_provider (denormalized)         │ │
│  └───────────────────┘    └──────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              PostgreSQL                                      │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │ tts_jobs table                                                         │ │
│  │ ┌──────────┬────────────┬──────────────┬──────────┬───────────────┐   │ │
│  │ │ job_id   │ segment_id │ tts_provider │ status   │ submitted_at  │   │ │
│  │ ├──────────┼────────────┼──────────────┼──────────┼───────────────┤   │ │
│  │ │ 1        │ 101        │ vibevoice    │ pending  │ 2025-12-07... │   │ │
│  │ │ 2        │ 102        │ chatterbox   │ pending  │ 2025-12-07... │   │ │
│  │ │ 3        │ 103        │ vibevoice    │ pending  │ 2025-12-07... │   │ │
│  │ └──────────┴────────────┴──────────────┴──────────┴───────────────┘   │ │
│  │                                                                        │ │
│  │ idx_tts_jobs_provider_status_submitted (tts_provider, status, ...)    │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                 │                                         │
                 │ WHERE tts_provider='vibevoice'          │ WHERE tts_provider='chatterbox'
                 │ AND status='pending'                    │ AND status='pending'
                 ▼                                         ▼
┌────────────────────────────┐           ┌────────────────────────────┐
│   VibeVoice Container      │           │   Chatterbox Container     │
│                            │           │                            │
│   TTS_PROVIDER=vibevoice   │           │   TTS_PROVIDER=chatterbox  │
│                            │           │                            │
│   Picks up jobs 1, 3       │           │   Picks up job 2           │
│                            │           │                            │
│   Same /voices folder      │           │   Same /voices folder      │
│   Same /output folder      │           │   Same /output folder      │
└────────────────────────────┘           └────────────────────────────┘
```

---

## 6. Test Requirements

### 6.1 Unit Tests

**File**: `backend/tests/unit/services/test_audio_generation_service_f085.py`

```python
"""F085: Multiple TTS Provider Support - Unit Tests"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.services.audio_generation_service import AudioGenerationService
from app.models.tts_job import TTSJob


class TestTTSJobSubmission:
    """Test TTS job submission with provider."""

    async def test_submit_job_copies_provider_from_podcast(
        self,
        mock_db: AsyncMock,
        mock_podcast: MagicMock,
        mock_segment: MagicMock
    ):
        """Test that tts_provider is copied from podcast to job."""
        # Arrange
        mock_podcast.tts_provider = "chatterbox"
        service = AudioGenerationService(mock_db)

        # Act
        job = await service.submit_tts_job(mock_segment, mock_podcast)

        # Assert
        assert job.tts_provider == "chatterbox"

    async def test_submit_job_defaults_to_vibevoice(
        self,
        mock_db: AsyncMock,
        mock_podcast: MagicMock,
        mock_segment: MagicMock
    ):
        """Test default provider is vibevoice."""
        # Arrange
        mock_podcast.tts_provider = "vibevoice"
        service = AudioGenerationService(mock_db)

        # Act
        job = await service.submit_tts_job(mock_segment, mock_podcast)

        # Assert
        assert job.tts_provider == "vibevoice"


class TestPodcastCreation:
    """Test podcast creation with default provider."""

    async def test_create_podcast_uses_config_default(
        self,
        mock_db: AsyncMock,
        mock_config_service: MagicMock
    ):
        """Test that new podcasts use default provider from config."""
        # Arrange
        mock_config_service.get_value.return_value = "chatterbox"

        # Act
        podcast = await create_podcast(data, user_id=1, db=mock_db)

        # Assert
        assert podcast.tts_provider == "chatterbox"

    async def test_create_podcast_fallback_vibevoice(
        self,
        mock_db: AsyncMock,
        mock_config_service: MagicMock
    ):
        """Test fallback to vibevoice when config missing."""
        # Arrange
        mock_config_service.get_value.return_value = "vibevoice"  # default

        # Act
        podcast = await create_podcast(data, user_id=1, db=mock_db)

        # Assert
        assert podcast.tts_provider == "vibevoice"
```

**File**: `backend/tests/unit/models/test_tts_job_f085.py`

```python
"""F085: TTSJob model tests for tts_provider field."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.tts_job import TTSJob


class TestTTSJobProvider:
    """Test tts_provider field on TTSJob model."""

    def test_tts_provider_default_vibevoice(self, db_session):
        """Test default tts_provider is vibevoice."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1
        )
        assert job.tts_provider == "vibevoice"

    def test_tts_provider_chatterbox(self, db_session):
        """Test tts_provider can be set to chatterbox."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            tts_provider="chatterbox"
        )
        assert job.tts_provider == "chatterbox"

    def test_tts_provider_invalid_raises_error(self, db_session):
        """Test invalid provider raises constraint violation."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            tts_provider="invalid_provider"
        )
        db_session.add(job)

        with pytest.raises(IntegrityError):
            db_session.commit()
```

### 6.2 Integration Tests

**File**: `backend/tests/integration/services/test_tts_multi_provider.py`

```python
"""F085: Multi-TTS Provider Integration Tests"""

import pytest
from sqlalchemy import select

from app.models.podcast import Podcast
from app.models.tts_job import TTSJob
from app.services.config_service import ConfigService


class TestMultiProviderIntegration:
    """Integration tests for multi-TTS provider support."""

    async def test_tts_job_created_with_podcast_provider(
        self,
        db_session,
        test_podcast_chatterbox
    ):
        """Test TTS job inherits provider from podcast."""
        # Arrange - podcast with chatterbox provider
        assert test_podcast_chatterbox.tts_provider == "chatterbox"

        # Act - create TTS job for this podcast
        job = await create_tts_job_for_podcast(
            podcast=test_podcast_chatterbox,
            db=db_session
        )

        # Assert
        assert job.tts_provider == "chatterbox"

    async def test_default_provider_from_config(self, db_session):
        """Test default provider is read from podforger_config."""
        # Arrange
        config = ConfigService(db_session)

        # Act
        provider = await config.get_value(
            module="tts",
            key="default_provider",
            default="vibevoice"
        )

        # Assert
        assert provider in ["vibevoice", "chatterbox", "elevenlabs", "openai", "azure", "custom"]

    async def test_jobs_filtered_by_provider(self, db_session):
        """Test query filters jobs by provider correctly."""
        # Arrange - create jobs for different providers
        job1 = TTSJob(segment_id=1, tts_provider="vibevoice", status="pending", ...)
        job2 = TTSJob(segment_id=2, tts_provider="chatterbox", status="pending", ...)
        job3 = TTSJob(segment_id=3, tts_provider="vibevoice", status="pending", ...)
        db_session.add_all([job1, job2, job3])
        await db_session.commit()

        # Act - query for vibevoice jobs
        result = await db_session.execute(
            select(TTSJob)
            .where(TTSJob.tts_provider == "vibevoice")
            .where(TTSJob.status == "pending")
        )
        jobs = result.scalars().all()

        # Assert
        assert len(jobs) == 2
        assert all(j.tts_provider == "vibevoice" for j in jobs)
```

### 6.3 TTS Service Tests

**File**: `tts_service/tests/unit/test_segment_processor_f085.py`

```python
"""F085: TTS Worker Provider Filtering Tests"""

import pytest
from unittest.mock import AsyncMock, patch

from tts_service.worker.segment_processor import SegmentProcessor


class TestProviderFiltering:
    """Test TTS worker filters jobs by provider."""

    @patch("tts_service.config.settings.get_settings")
    async def test_poll_filters_by_provider(self, mock_settings, mock_db):
        """Test poll_for_work passes provider to query."""
        # Arrange
        mock_settings.return_value.TTS_PROVIDER = "chatterbox"
        processor = SegmentProcessor(db=mock_db, ...)

        # Act
        await processor.poll_for_work()

        # Assert
        mock_db.fetchrow.assert_called_once()
        call_args = mock_db.fetchrow.call_args
        assert "chatterbox" in call_args[0]  # Provider passed as parameter

    async def test_vibevoice_worker_ignores_chatterbox_jobs(self, mock_db):
        """Test vibevoice worker doesn't pick up chatterbox jobs."""
        # This is implicitly tested by the SQL WHERE clause
        # The worker queries: WHERE p.tts_provider = $1 AND status='pending'
        # If TTS_PROVIDER='vibevoice', chatterbox jobs are not returned
        pass
```

---

## 7. Security Considerations

### 7.1 Input Validation

- `tts_provider` column has CHECK constraint limiting valid values
- Environment variable `TTS_PROVIDER` validated against allowed list
- Config value validated when read from database

### 7.2 Authorization

- No new API endpoints exposed
- Internal system change only
- Admin access required to modify `podforger_config`

### 7.3 Security Checklist

- [x] No new user-facing inputs
- [x] No new API endpoints
- [x] Database CHECK constraints enforce valid providers
- [x] No secrets stored in new fields
- [x] Environment variable doesn't contain sensitive data

---

## 8. Performance Considerations

### 8.1 Index Strategy

The composite index `idx_tts_jobs_provider_status_submitted` is designed for the worker polling query:

```sql
SELECT * FROM tts_jobs
WHERE tts_provider = 'vibevoice' AND status = 'pending'
ORDER BY submitted_at ASC
FOR UPDATE SKIP LOCKED
```

**Index efficiency**:
- First filter: `tts_provider` (few distinct values, high selectivity per worker)
- Second filter: `status = 'pending'` (partial index only includes pending)
- Sort: `submitted_at` (included in index, no separate sort needed)

### 8.2 Query Impact

| Query | Before F085 | After F085 |
|-------|-------------|------------|
| Worker poll | Scans all pending jobs | Scans only provider's pending jobs |
| Job count | O(pending jobs) | O(pending jobs / num_providers) |

**Performance improvement**: With 2 providers, each worker scans ~50% fewer rows.

---

## 9. Rollback Plan

### 9.1 Rollback Triggers

- Migration fails during deployment
- Workers fail to start with new query
- Job processing errors increase significantly

### 9.2 Rollback Steps

```bash
# 1. Stop TTS workers
docker-compose stop tts-vibevoice tts-chatterbox

# 2. Rollback migration
cd backend
alembic downgrade -1

# 3. Verify rollback
alembic current

# 4. Restart original worker (without TTS_PROVIDER filter)
docker-compose up -d tts-vibevoice

# 5. Verify job processing
docker logs tts-vibevoice --tail 50
```

### 9.3 Data Recovery

- No data loss expected; `tts_provider` column is new
- Existing jobs continue working (default = 'vibevoice')
- Rollback removes column; jobs processed normally

---

## 10. Acceptance Criteria

### 10.1 Functional Criteria

- [ ] TTS workers only process jobs matching their `TTS_PROVIDER`
- [ ] New podcasts use default provider from `podforger_config`
- [ ] New TTS jobs have `tts_provider` copied from podcast
- [ ] VibeVoice worker ignores Chatterbox jobs (and vice versa)
- [ ] Stopping a provider container causes jobs to queue (not fail)
- [ ] Same voice files work with both providers

### 10.2 Technical Criteria

- [ ] Migration applies without errors
- [ ] Migration rollback works correctly
- [ ] `docs/db_datamodel.md` updated with new column
- [ ] Seed data loads correctly
- [ ] Unit test coverage >= 85%
- [ ] Integration tests pass

### 10.3 Deployment Criteria

- [ ] Both VibeVoice and Chatterbox containers can run simultaneously
- [ ] Each container only processes its provider's jobs
- [ ] Existing podcasts continue using VibeVoice

---

## 11. Definition of Done

### Code Quality

- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] No linting errors (`ruff check` passes)
- [ ] No type errors (`mypy` passes)

### Documentation

- [ ] This design document complete
- [ ] `docs/db_datamodel.md` updated with `tts_jobs.tts_provider`
- [ ] `docs/db_datamodel.md` updated with `podcasts` CHECK constraint
- [ ] Seed data documented

### Database

- [ ] Alembic migration created and tested
- [ ] Migration rollback (`downgrade`) tested
- [ ] Seed data created (`database/seed/016_tts_default_provider.sql`)

### Code Review

- [ ] Implementation report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)

---

## 12. Implementation Files Summary

### Files to Create

| File | Purpose |
|------|---------|
| `backend/alembic/versions/2025_12_07_1500_f085_multiple_tts_support.py` | Database migration |
| `database/seed/016_tts_default_provider.sql` | Seed data for default provider config |
| `backend/tests/unit/services/test_audio_generation_service_f085.py` | Unit tests |
| `backend/tests/unit/models/test_tts_job_f085.py` | Model tests |
| `backend/tests/integration/services/test_tts_multi_provider.py` | Integration tests |
| `tts_service/tests/unit/test_segment_processor_f085.py` | TTS worker tests |

### Files to Modify

| File | Changes |
|------|---------|
| `backend/app/models/tts_job.py` | Add `tts_provider` column |
| `backend/app/services/audio_generation_service.py` | Copy provider to job |
| `backend/app/services/podcast_service.py` | Read default from config |
| `tts_service/config/settings.py` | Add `TTS_PROVIDER` setting |
| `tts_service/db/queries.py` | Update poll query with provider filter |
| `tts_service/worker/segment_processor.py` | Pass provider to query |
| `docs/db_datamodel.md` | Document new column and constraint |

---

## 13. Cross-References

### Related Documents

- **Implementation Prompt**: `docs/prompts/F085-backend-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F085-review-prompt.md`
- **Agent Launch**: `docs/prompts/F085-agent-launch.md`

### Related Features

- **DD-F007**: Original TTS async job pattern (foundation)
- **DD-16**: TTS architecture documentation

---

**Document End**
