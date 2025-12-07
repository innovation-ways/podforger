# Implementation Prompt: F085 - Multiple TTS Provider Support

**Feature ID**: F085
**Design Document**: `docs/design/DD-F085-Multiple-TTS-Support.md`
**Target Agent**: AI Developer Agent (Backend + TTS Service)
**Created**: 2025-12-07
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## Mission

You are an **AI Developer Agent** implementing **F085: Multiple TTS Provider Support**.

This feature enables PodForger to run multiple TTS provider containers (VibeVoice, Chatterbox) simultaneously, with each worker only processing jobs for its configured provider.

---

## Required Reading

**READ THESE DOCUMENTS COMPLETELY BEFORE STARTING**:

1. **Design Document**: `docs/design/DD-F085-Multiple-TTS-Support.md` - Complete technical specification
2. **CLAUDE.md** - PodForger coding guidelines
3. **docs/AI_DEVELOPMENT_GUIDELINE.md** - Quality standards and TDD requirements
4. **docs/db_datamodel.md** - Current database schema (for update)

---

## Scope Summary

### What You're Implementing

1. **Database Migration**: Add `tts_provider` column to `tts_jobs` table
2. **Database Migration**: Update `podcasts` CHECK constraint to include 'chatterbox'
3. **Seed Data**: Add default TTS provider config to `podforger_config`
4. **Backend Changes**: Update audio generation service to copy provider to job
5. **Backend Changes**: Update podcast creation to read default from config
6. **TTS Service Changes**: Update worker to filter by provider
7. **Documentation**: Update `docs/db_datamodel.md`

### What You're NOT Implementing

- No new API endpoints
- No frontend changes
- No new Docker containers (that's deployment)

---

## TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** for all code:

### Phase 1: Database Migration (RED → GREEN)

#### Step 1: Create Migration File

**File**: `backend/alembic/versions/2025_12_07_1500_f085_multiple_tts_support.py`

```python
"""F085: Multiple TTS Provider Support

Revision ID: f085_multi_tts
Revises: [previous_revision]
Create Date: 2025-12-07

Adds tts_provider column to tts_jobs table for multi-provider job routing.
Updates podcasts CHECK constraint to include 'chatterbox'.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f085_multi_tts'
down_revision = '[PREVIOUS_REVISION]'  # Get from: alembic current
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Add tts_provider column to tts_jobs
    op.add_column(
        'tts_jobs',
        sa.Column(
            'tts_provider',
            sa.String(50),
            nullable=False,
            server_default='vibevoice'
        )
    )

    # 2. Add CHECK constraint for valid providers
    op.create_check_constraint(
        'ck_tts_jobs_provider',
        'tts_jobs',
        "tts_provider IN ('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom')"
    )

    # 3. Add composite index for worker polling
    op.create_index(
        'idx_tts_jobs_provider_status_submitted',
        'tts_jobs',
        ['tts_provider', 'status', 'submitted_at'],
        postgresql_where=sa.text("status = 'pending'")
    )

    # 4. Update podcasts CHECK constraint to include 'chatterbox'
    op.drop_constraint('check_tts_provider', 'podcasts', type_='check')
    op.create_check_constraint(
        'check_tts_provider',
        'podcasts',
        "tts_provider IN ('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom')"
    )


def downgrade() -> None:
    # 1. Revert podcasts CHECK constraint
    op.drop_constraint('check_tts_provider', 'podcasts', type_='check')
    op.create_check_constraint(
        'check_tts_provider',
        'podcasts',
        "tts_provider IN ('vibevoice', 'elevenlabs', 'openai', 'azure', 'custom')"
    )

    # 2. Drop index
    op.drop_index('idx_tts_jobs_provider_status_submitted', 'tts_jobs')

    # 3. Drop CHECK constraint
    op.drop_constraint('ck_tts_jobs_provider', 'tts_jobs', type_='check')

    # 4. Drop column
    op.drop_column('tts_jobs', 'tts_provider')
```

#### Step 2: Test Migration

```bash
# Get current revision
cd backend
alembic current

# Apply migration
alembic upgrade head

# Verify
alembic current
psql -U podforger -c "\d tts_jobs" | grep tts_provider

# Test rollback
alembic downgrade -1
alembic current

# Re-apply
alembic upgrade head
```

---

### Phase 2: Model Updates (RED → GREEN → REFACTOR)

#### Step 1: Write Failing Tests First (RED)

**File**: `backend/tests/unit/models/test_tts_job_f085.py`

```python
"""F085: TTSJob model tests for tts_provider field."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.tts_job import TTSJob


class TestTTSJobProviderField:
    """Test tts_provider field on TTSJob model."""

    def test_tts_provider_default_is_vibevoice(self):
        """Test default tts_provider is vibevoice."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1
        )
        assert job.tts_provider == "vibevoice"

    def test_tts_provider_can_be_chatterbox(self):
        """Test tts_provider can be set to chatterbox."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello world",
            voice_files=["voice1.wav"],
            num_speakers=1,
            tts_provider="chatterbox"
        )
        assert job.tts_provider == "chatterbox"

    def test_tts_provider_repr_includes_provider(self):
        """Test __repr__ includes tts_provider."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello",
            voice_files=["v.wav"],
            num_speakers=1,
            tts_provider="chatterbox"
        )
        repr_str = repr(job)
        # Optional: verify provider in repr if you add it


class TestTTSJobProviderConstraint:
    """Test CHECK constraint for tts_provider."""

    @pytest.fixture
    def db_session(self, test_db):
        """Get test database session."""
        return test_db

    async def test_invalid_provider_raises_integrity_error(self, db_session):
        """Test invalid provider violates CHECK constraint."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello",
            voice_files=["v.wav"],
            num_speakers=1,
            tts_provider="invalid_provider"
        )
        db_session.add(job)

        with pytest.raises(IntegrityError):
            await db_session.commit()

    @pytest.mark.parametrize("provider", [
        "vibevoice",
        "chatterbox",
        "elevenlabs",
        "openai",
        "azure",
        "custom"
    ])
    async def test_valid_providers_accepted(self, db_session, provider):
        """Test all valid providers are accepted."""
        job = TTSJob(
            segment_id=1,
            script_text="Hello",
            voice_files=["v.wav"],
            num_speakers=1,
            tts_provider=provider
        )
        db_session.add(job)
        await db_session.commit()
        await db_session.refresh(job)

        assert job.tts_provider == provider
```

#### Step 2: Update Model (GREEN)

**File**: `backend/app/models/tts_job.py`

Add the `tts_provider` column:

```python
# Add after line 63 (after language_code)
# F085: TTS Provider for multi-provider routing
tts_provider = Column(
    String(50),
    nullable=False,
    default="vibevoice",
    server_default="vibevoice",
)
```

Add to `__table_args__` (after existing CheckConstraints):

```python
CheckConstraint(
    "tts_provider IN ('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom')",
    name="ck_tts_jobs_provider",
),
Index(
    "idx_tts_jobs_provider_status_submitted",
    "tts_provider",
    "status",
    "submitted_at",
    postgresql_where=text("status = 'pending'"),
),
```

#### Step 3: Run Tests (Verify GREEN)

```bash
pytest backend/tests/unit/models/test_tts_job_f085.py -v
```

---

### Phase 3: Service Updates (RED → GREEN → REFACTOR)

#### Step 1: Write Failing Tests First (RED)

**File**: `backend/tests/unit/services/test_audio_generation_service_f085.py`

```python
"""F085: Audio Generation Service tests for provider handling."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.audio_generation_service import AudioGenerationService
from app.models.tts_job import TTSJob
from app.models.podcast import Podcast
from app.models.episode_segment import EpisodeSegment


class TestTTSJobProviderCopy:
    """Test TTS job copies provider from podcast."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = AsyncMock()
        db.add = MagicMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.fixture
    def mock_segment(self):
        """Create mock segment."""
        segment = MagicMock(spec=EpisodeSegment)
        segment.segment_id = 1
        segment.script_text = "Hello world"
        segment.participating_casters = [1, 2]
        return segment

    async def test_submit_job_copies_vibevoice_provider(self, mock_db, mock_segment):
        """Test job gets vibevoice provider from podcast."""
        # Arrange
        podcast = MagicMock(spec=Podcast)
        podcast.tts_provider = "vibevoice"
        podcast.language_code = "en"

        service = AudioGenerationService(mock_db)

        # Act
        job = await service.create_tts_job(mock_segment, podcast)

        # Assert
        assert job.tts_provider == "vibevoice"

    async def test_submit_job_copies_chatterbox_provider(self, mock_db, mock_segment):
        """Test job gets chatterbox provider from podcast."""
        # Arrange
        podcast = MagicMock(spec=Podcast)
        podcast.tts_provider = "chatterbox"
        podcast.language_code = "en"

        service = AudioGenerationService(mock_db)

        # Act
        job = await service.create_tts_job(mock_segment, podcast)

        # Assert
        assert job.tts_provider == "chatterbox"


class TestPodcastDefaultProvider:
    """Test podcast creation uses default provider from config."""

    @patch('app.services.podcast_service.ConfigService')
    async def test_create_podcast_uses_config_default(self, mock_config_class, mock_db):
        """Test new podcast uses default provider from config."""
        # Arrange
        mock_config = AsyncMock()
        mock_config.get_value.return_value = "chatterbox"
        mock_config_class.return_value = mock_config

        # Act
        from app.services.podcast_service import create_podcast
        podcast = await create_podcast(
            data={"title": "Test", "language_code": "en"},
            user_id=1,
            db=mock_db
        )

        # Assert
        mock_config.get_value.assert_called_once_with(
            module="tts",
            key="default_provider",
            default="vibevoice"
        )

    @patch('app.services.podcast_service.ConfigService')
    async def test_create_podcast_fallback_to_vibevoice(self, mock_config_class, mock_db):
        """Test fallback to vibevoice when config missing."""
        # Arrange
        mock_config = AsyncMock()
        mock_config.get_value.return_value = "vibevoice"  # default
        mock_config_class.return_value = mock_config

        # Act
        from app.services.podcast_service import create_podcast
        podcast = await create_podcast(
            data={"title": "Test", "language_code": "en"},
            user_id=1,
            db=mock_db
        )

        # Assert
        assert podcast.tts_provider == "vibevoice"
```

#### Step 2: Update Services (GREEN)

**File**: `backend/app/services/audio_generation_service.py`

Find the method that creates TTS jobs and update it to copy provider:

```python
async def create_tts_job(
    self,
    segment: EpisodeSegment,
    podcast: Podcast,
) -> TTSJob:
    """
    Create a TTS job for a segment.

    Args:
        segment: Episode segment to generate audio for
        podcast: Parent podcast (for provider config)

    Returns:
        Created TTSJob instance
    """
    # Get voice files for participating casters
    voice_files = await self._get_voice_files(segment.participating_casters)

    job = TTSJob(
        segment_id=segment.segment_id,
        script_text=segment.script_text,
        voice_files=voice_files,
        num_speakers=len(segment.participating_casters),
        language_code=podcast.language_code,
        tts_provider=podcast.tts_provider,  # F085: Copy provider from podcast
    )

    self.db.add(job)
    await self.db.commit()
    await self.db.refresh(job)

    return job
```

**File**: `backend/app/services/podcast_service.py`

Update podcast creation to read default provider:

```python
from app.services.config_service import ConfigService


async def create_podcast(
    data: PodcastCreate,
    user_id: int,
    db: AsyncSession
) -> Podcast:
    """
    Create a new podcast.

    Args:
        data: Podcast creation data
        user_id: Owner user ID
        db: Database session

    Returns:
        Created Podcast instance
    """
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
        tts_provider=default_provider,  # F085: Use config default
        # ... other fields from data
    )

    db.add(podcast)
    await db.commit()
    await db.refresh(podcast)

    return podcast
```

#### Step 3: Run Tests (Verify GREEN)

```bash
pytest backend/tests/unit/services/test_audio_generation_service_f085.py -v
```

---

### Phase 4: TTS Service Updates (RED → GREEN → REFACTOR)

#### Step 1: Write Failing Tests First (RED)

**File**: `tts_service/tests/unit/test_segment_processor_f085.py`

```python
"""F085: TTS Worker Provider Filtering Tests"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from tts_service.worker.segment_processor import SegmentProcessor


class TestProviderFiltering:
    """Test TTS worker filters jobs by provider."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database."""
        db = AsyncMock()
        db.fetchrow = AsyncMock(return_value=None)
        db.execute = AsyncMock()
        return db

    @patch("tts_service.config.settings.get_settings")
    async def test_poll_passes_provider_to_query(self, mock_settings, mock_db):
        """Test poll_for_work passes provider parameter."""
        # Arrange
        settings = MagicMock()
        settings.TTS_PROVIDER = "chatterbox"
        mock_settings.return_value = settings

        processor = SegmentProcessor(
            vibevoice=MagicMock(),
            audio_processor=MagicMock(),
            concatenator=MagicMock(),
            storage=MagicMock(),
            db=mock_db,
            max_retries=3
        )

        # Act
        await processor.poll_for_work()

        # Assert
        mock_db.fetchrow.assert_called_once()
        call_args = mock_db.fetchrow.call_args[0]
        # Verify provider is passed as parameter
        assert "chatterbox" in call_args or call_args[1] == "chatterbox"

    @patch("tts_service.config.settings.get_settings")
    async def test_poll_uses_vibevoice_default(self, mock_settings, mock_db):
        """Test default provider is vibevoice."""
        # Arrange
        settings = MagicMock()
        settings.TTS_PROVIDER = "vibevoice"
        mock_settings.return_value = settings

        processor = SegmentProcessor(
            vibevoice=MagicMock(),
            audio_processor=MagicMock(),
            concatenator=MagicMock(),
            storage=MagicMock(),
            db=mock_db,
            max_retries=3
        )

        # Act
        await processor.poll_for_work()

        # Assert
        mock_db.fetchrow.assert_called_once()
        call_args = mock_db.fetchrow.call_args[0]
        assert "vibevoice" in call_args or call_args[1] == "vibevoice"
```

#### Step 2: Update TTS Service (GREEN)

**File**: `tts_service/config/settings.py`

Add TTS_PROVIDER setting:

```python
class Settings(BaseSettings):
    # ... existing settings ...

    # F085: TTS Provider Configuration
    TTS_PROVIDER: str = Field(
        default="vibevoice",
        env="TTS_PROVIDER",
        description="TTS provider this worker handles"
    )

    @validator("TTS_PROVIDER")
    def validate_provider(cls, v):
        """Validate TTS provider is allowed."""
        allowed = {"vibevoice", "chatterbox", "elevenlabs", "openai", "azure", "custom"}
        if v not in allowed:
            raise ValueError(f"TTS_PROVIDER must be one of: {allowed}")
        return v
```

**File**: `tts_service/db/queries.py`

Update POLL_PENDING_SEGMENT query:

```python
# F085: Updated query with provider filtering
POLL_PENDING_SEGMENT = """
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
  AND p.tts_provider = $1
ORDER BY es.created_date ASC
LIMIT 1
FOR UPDATE OF es SKIP LOCKED
"""
```

**File**: `tts_service/worker/segment_processor.py`

Update poll_for_work method:

```python
from tts_service.config.settings import get_settings
from tts_service.db.queries import POLL_PENDING_SEGMENT, UPDATE_SEGMENT_STATUS_GENERATING


async def poll_for_work(self) -> Optional[Dict]:
    """
    Poll for pending segment work for this provider.

    Returns:
        Segment dict if work found, None otherwise
    """
    settings = get_settings()

    async with self.db.transaction() as conn:
        # F085: Pass provider as parameter
        result = await conn.fetchrow(
            POLL_PENDING_SEGMENT,
            settings.TTS_PROVIDER
        )

        if result:
            # Mark segment as generating
            await conn.execute(
                UPDATE_SEGMENT_STATUS_GENERATING,
                result['segment_id']
            )
            logger.info(
                "segment_claimed",
                segment_id=result['segment_id'],
                provider=settings.TTS_PROVIDER
            )
            return dict(result)

        return None
```

#### Step 3: Run Tests (Verify GREEN)

```bash
cd tts_service
pytest tests/unit/test_segment_processor_f085.py -v
```

---

### Phase 5: Integration Tests

**File**: `backend/tests/integration/services/test_tts_multi_provider.py`

```python
"""F085: Multi-TTS Provider Integration Tests"""

import pytest
from sqlalchemy import select

from app.models.podcast import Podcast
from app.models.tts_job import TTSJob
from app.services.config_service import ConfigService


@pytest.mark.integration
class TestMultiProviderIntegration:
    """Integration tests for multi-TTS provider support."""

    async def test_tts_jobs_table_has_provider_column(self, db_session):
        """Test tts_jobs table has tts_provider column."""
        # Act - create a job
        job = TTSJob(
            segment_id=1,
            script_text="Test",
            voice_files=["v.wav"],
            num_speakers=1,
            tts_provider="chatterbox"
        )
        db_session.add(job)
        await db_session.commit()
        await db_session.refresh(job)

        # Assert
        assert job.tts_provider == "chatterbox"

    async def test_podcasts_accepts_chatterbox(self, db_session, test_user):
        """Test podcasts table accepts chatterbox provider."""
        # Act
        podcast = Podcast(
            user_id=test_user.id,
            title="Test Podcast",
            language_code="en",
            tts_provider="chatterbox"
        )
        db_session.add(podcast)
        await db_session.commit()
        await db_session.refresh(podcast)

        # Assert
        assert podcast.tts_provider == "chatterbox"

    async def test_default_provider_config_exists(self, db_session):
        """Test default provider config exists after seed."""
        # Act
        config = ConfigService(db_session)
        provider = await config.get_value(
            module="tts",
            key="default_provider",
            default="vibevoice"
        )

        # Assert
        assert provider in ["vibevoice", "chatterbox", "elevenlabs", "openai", "azure", "custom"]

    async def test_jobs_can_be_filtered_by_provider(self, db_session):
        """Test jobs can be efficiently filtered by provider."""
        # Arrange - create jobs for different providers
        jobs = [
            TTSJob(segment_id=1, script_text="1", voice_files=["v.wav"],
                   num_speakers=1, tts_provider="vibevoice"),
            TTSJob(segment_id=2, script_text="2", voice_files=["v.wav"],
                   num_speakers=1, tts_provider="chatterbox"),
            TTSJob(segment_id=3, script_text="3", voice_files=["v.wav"],
                   num_speakers=1, tts_provider="vibevoice"),
        ]
        for job in jobs:
            db_session.add(job)
        await db_session.commit()

        # Act - query for vibevoice jobs only
        result = await db_session.execute(
            select(TTSJob)
            .where(TTSJob.tts_provider == "vibevoice")
            .where(TTSJob.status == "pending")
        )
        vibevoice_jobs = result.scalars().all()

        # Assert
        assert len(vibevoice_jobs) == 2
        assert all(j.tts_provider == "vibevoice" for j in vibevoice_jobs)
```

---

### Phase 6: Seed Data

**File**: `database/seed/016_tts_default_provider.sql`

```sql
-- F085: Default TTS provider configuration
-- Idempotent: Uses ON CONFLICT to handle re-runs
-- Created: 2025-12-07

-- Insert default TTS provider config
INSERT INTO podforger_config (module, config_key, config_value, value_type, description, is_editable)
VALUES
    ('tts', 'default_provider', 'vibevoice', 'string',
     'Default TTS provider for new podcasts. Valid values: vibevoice, chatterbox, elevenlabs, openai, azure, custom',
     true)
ON CONFLICT (module, config_key) DO UPDATE SET
    description = EXCLUDED.description,
    updated_date = NOW();

-- Verify seed data
SELECT module, config_key, config_value, value_type, description
FROM podforger_config
WHERE module = 'tts';
```

Test seed data:
```bash
psql -U podforger -d podforger < database/seed/016_tts_default_provider.sql
# Run twice to verify idempotency
psql -U podforger -d podforger < database/seed/016_tts_default_provider.sql
```

---

### Phase 7: Documentation Update

**Update `docs/db_datamodel.md`**:

Find the `tts_jobs` table section and add:

```markdown
| tts_provider            | VARCHAR(50)              | NO       | 'vibevoice'       | **[F085]** TTS provider to process this job |
```

Add to Constraints:
```markdown
- CHECK: `ck_tts_jobs_provider` - tts_provider IN ('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom') **[F085]**
```

Add to Indexes:
```markdown
- INDEX: `idx_tts_jobs_provider_status_submitted` on (tts_provider, status, submitted_at) WHERE status = 'pending' **[F085]**
```

Find the `podcasts` table and update the CHECK constraint:
```markdown
- CHECK: `check_tts_provider` - tts_provider IN ('vibevoice', 'chatterbox', 'elevenlabs', 'openai', 'azure', 'custom') **[F085: Added chatterbox]**
```

---

## Verification Checklist

Before marking implementation complete:

### Database
- [ ] Migration applies: `alembic upgrade head`
- [ ] Migration rolls back: `alembic downgrade -1`
- [ ] `tts_jobs.tts_provider` column exists
- [ ] CHECK constraint works (invalid provider rejected)
- [ ] Index created for worker polling

### Tests
- [ ] All unit tests pass: `pytest backend/tests/unit/ -v`
- [ ] All integration tests pass: `pytest backend/tests/integration/ -v`
- [ ] TTS service tests pass: `cd tts_service && pytest -v`
- [ ] Coverage >= 85%: `pytest --cov=backend --cov-report=term-missing`

### Code Quality
- [ ] Linting passes: `ruff check backend/`
- [ ] Type checking passes: `mypy backend/`

### Documentation
- [ ] `docs/db_datamodel.md` updated
- [ ] Seed data tested (runs twice without error)

---

## Deliverables

1. **Migration file**: `backend/alembic/versions/2025_12_07_1500_f085_multiple_tts_support.py`
2. **Model update**: `backend/app/models/tts_job.py`
3. **Service updates**:
   - `backend/app/services/audio_generation_service.py`
   - `backend/app/services/podcast_service.py`
4. **TTS service updates**:
   - `tts_service/config/settings.py`
   - `tts_service/db/queries.py`
   - `tts_service/worker/segment_processor.py`
5. **Test files**:
   - `backend/tests/unit/models/test_tts_job_f085.py`
   - `backend/tests/unit/services/test_audio_generation_service_f085.py`
   - `backend/tests/integration/services/test_tts_multi_provider.py`
   - `tts_service/tests/unit/test_segment_processor_f085.py`
6. **Seed data**: `database/seed/016_tts_default_provider.sql`
7. **Documentation**: Updated `docs/db_datamodel.md`
8. **Implementation report**: `docs/reports/F085-backend-implementation-report.md`

---

## Success Criteria

- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85%
- [ ] Migration works (upgrade + downgrade)
- [ ] Seed data is idempotent
- [ ] Documentation updated
- [ ] No linting errors
- [ ] No type errors

---

**Implementation Prompt End**
