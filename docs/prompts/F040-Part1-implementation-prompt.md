# Implementation Prompt: F040-Part1 - Content Moderation Database & Core Service

**Feature ID**: F040-Part1
**Design Document**: `docs/design/F040-Part1-Content-Moderation-Database.md`
**Target Completion**: 2-3 days
**Test Coverage Requirement**: 85%+

---

## Instructions for AI Developer Agent

You are implementing Part 1 of F040: Automated Content Moderation - Database Schema & Core Service.

### Critical Requirements

**MANDATORY TDD Workflow** (RED-GREEN-REFACTOR):
1. **🔴 RED**: Write failing test first
2. **🟢 GREEN**: Minimal code to pass test
3. **🔵 REFACTOR**: Clean up while keeping tests green

**NEVER**:
- Write implementation before tests
- Skip tests for "simple" code
- Leave TODOs or placeholder functions
- Commit code without 85%+ coverage

---

## Implementation Checklist

### Phase 1: Database Schema (Day 1, 4 hours)

#### Task 1.1: Create Alembic Migration

**🔴 RED**: No test needed (migration verified manually)

**🟢 GREEN**: Create migration file

**File**: `backend/alembic/versions/2025_11_09_f040_part1_content_moderation_tables.py`

**Implementation**:
```python
"""F040 Part 1: Add content moderation tables

Revision ID: f040_part1_moderation
Revises: <previous_revision>
Create Date: 2025-11-09

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = 'f040_part1_moderation'
down_revision = '<previous_revision>'  # Update with actual previous revision
branch_labels = None
depends_on = None

def upgrade():
    # Create content_moderation_jobs table
    op.create_table(
        'content_moderation_jobs',
        sa.Column('job_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('content_type', sa.String(length=50), nullable=False),
        sa.Column('content_id', sa.Integer(), nullable=False),
        sa.Column('content_text', sa.Text(), nullable=True),
        sa.Column('content_metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('llm_provider', sa.String(length=50), nullable=False),
        sa.Column('llm_model', sa.String(length=100), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='pending'),
        sa.Column('priority', sa.Integer(), nullable=False, server_default='5'),
        sa.Column('submitted_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('started_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('completed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('processing_time_seconds', sa.Float(), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_retries', sa.Integer(), nullable=False, server_default='3'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('job_id', name='pk_content_moderation_jobs'),
        sa.CheckConstraint("content_type IN ('episode', 'podcast', 'cover_image', 'avatar')", name='check_content_type'),
        sa.CheckConstraint("status IN ('pending', 'processing', 'completed', 'failed')", name='check_status'),
        sa.CheckConstraint('priority >= 1 AND priority <= 10', name='check_priority')
    )
    op.create_index('idx_moderation_jobs_status', 'content_moderation_jobs', ['status'])
    op.create_index('idx_moderation_jobs_content', 'content_moderation_jobs', ['content_type', 'content_id'])
    op.create_index('idx_moderation_jobs_priority_queue', 'content_moderation_jobs', ['status', 'priority', 'submitted_at'], postgresql_where=sa.text("status='pending'"))

    # Create trigger for updated_at
    op.execute("""
        CREATE OR REPLACE FUNCTION update_moderation_jobs_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trigger_update_moderation_jobs_updated_at
        BEFORE UPDATE ON content_moderation_jobs
        FOR EACH ROW
        EXECUTE FUNCTION update_moderation_jobs_updated_at();
    """)

    # Create content_moderation_results table
    op.create_table(
        'content_moderation_results',
        sa.Column('result_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('job_id', sa.Integer(), nullable=False),
        sa.Column('is_approved', sa.Boolean(), nullable=False),
        sa.Column('confidence_score', sa.Float(), nullable=True),
        sa.Column('flagged_categories', postgresql.ARRAY(sa.String(length=100)), nullable=True),
        sa.Column('violation_details', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('admin_override', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('admin_override_reason', sa.Text(), nullable=True),
        sa.Column('admin_user_id', sa.Integer(), nullable=True),
        sa.Column('input_tokens', sa.Integer(), nullable=True),
        sa.Column('output_tokens', sa.Integer(), nullable=True),
        sa.Column('cost_usd', sa.NUMERIC(precision=10, scale=6), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('result_id', name='pk_content_moderation_results'),
        sa.ForeignKeyConstraint(['job_id'], ['content_moderation_jobs.job_id'], name='fk_moderation_result_job', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['admin_user_id'], ['users.user_id'], name='fk_moderation_result_admin', ondelete='SET NULL'),
        sa.UniqueConstraint('job_id', name='uq_moderation_result_job'),
        sa.CheckConstraint('confidence_score >= 0.0 AND confidence_score <= 1.0', name='check_confidence_score')
    )
    op.create_index('idx_moderation_results_approved', 'content_moderation_results', ['is_approved'])
    op.create_index('idx_moderation_results_admin_override', 'content_moderation_results', ['admin_override'])

    # Create trigger for updated_at
    op.execute("""
        CREATE TRIGGER trigger_update_moderation_results_updated_at
        BEFORE UPDATE ON content_moderation_results
        FOR EACH ROW
        EXECUTE FUNCTION update_moderation_jobs_updated_at();
    """)

    # Create content_policies table
    op.create_table(
        'content_policies',
        sa.Column('policy_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('category', sa.String(length=50), nullable=False),
        sa.Column('severity', sa.String(length=20), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('prompt_template', sa.Text(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('auto_reject', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('policy_id', name='pk_content_policies'),
        sa.UniqueConstraint('category', name='uq_policy_category'),
        sa.CheckConstraint("severity IN ('low', 'medium', 'high', 'critical')", name='check_severity')
    )
    op.create_index('idx_policies_active', 'content_policies', ['is_active'])

    # Add moderation fields to episodes table
    op.add_column('episodes', sa.Column('moderation_status', sa.String(length=20), nullable=False, server_default='pending'))
    op.add_column('episodes', sa.Column('moderation_required', sa.Boolean(), nullable=False, server_default='true'))
    op.add_column('episodes', sa.Column('moderation_job_id', sa.Integer(), nullable=True))
    op.add_column('episodes', sa.Column('moderation_completed_at', sa.TIMESTAMP(timezone=True), nullable=True))
    op.create_foreign_key('fk_episode_moderation_job', 'episodes', 'content_moderation_jobs', ['moderation_job_id'], ['job_id'], ondelete='SET NULL')
    op.create_check_constraint('check_moderation_status', 'episodes', "moderation_status IN ('pending', 'approved', 'rejected', 'exempt')")
    op.create_index('idx_episodes_moderation_status', 'episodes', ['moderation_status'])

    # Add moderation fields to podcasts table
    op.add_column('podcasts', sa.Column('auto_moderation_enabled', sa.Boolean(), nullable=False, server_default='true'))
    op.add_column('podcasts', sa.Column('moderation_exempt', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('podcasts', sa.Column('moderation_job_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_podcast_moderation_job', 'podcasts', 'content_moderation_jobs', ['moderation_job_id'], ['job_id'], ondelete='SET NULL')
    op.create_index('idx_podcasts_auto_moderation', 'podcasts', ['auto_moderation_enabled'])


def downgrade():
    # Remove moderation fields from podcasts
    op.drop_index('idx_podcasts_auto_moderation', 'podcasts')
    op.drop_constraint('fk_podcast_moderation_job', 'podcasts', type_='foreignkey')
    op.drop_column('podcasts', 'moderation_job_id')
    op.drop_column('podcasts', 'moderation_exempt')
    op.drop_column('podcasts', 'auto_moderation_enabled')

    # Remove moderation fields from episodes
    op.drop_index('idx_episodes_moderation_status', 'episodes')
    op.drop_constraint('check_moderation_status', 'episodes', type_='check')
    op.drop_constraint('fk_episode_moderation_job', 'episodes', type_='foreignkey')
    op.drop_column('episodes', 'moderation_completed_at')
    op.drop_column('episodes', 'moderation_job_id')
    op.drop_column('episodes', 'moderation_required')
    op.drop_column('episodes', 'moderation_status')

    # Drop content_policies table
    op.drop_index('idx_policies_active', 'content_policies')
    op.drop_table('content_policies')

    # Drop content_moderation_results table
    op.execute('DROP TRIGGER IF EXISTS trigger_update_moderation_results_updated_at ON content_moderation_results')
    op.drop_index('idx_moderation_results_admin_override', 'content_moderation_results')
    op.drop_index('idx_moderation_results_approved', 'content_moderation_results')
    op.drop_table('content_moderation_results')

    # Drop content_moderation_jobs table
    op.execute('DROP TRIGGER IF EXISTS trigger_update_moderation_jobs_updated_at ON content_moderation_jobs')
    op.execute('DROP FUNCTION IF EXISTS update_moderation_jobs_updated_at()')
    op.drop_index('idx_moderation_jobs_priority_queue', 'content_moderation_jobs')
    op.drop_index('idx_moderation_jobs_content', 'content_moderation_jobs')
    op.drop_index('idx_moderation_jobs_status', 'content_moderation_jobs')
    op.drop_table('content_moderation_jobs')
```

**Manual Verification**:
```bash
# Test migration
cd backend
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

**✅ DONE**: Migration creates all tables and columns correctly

---

#### Task 1.2: Create Seed Data

**File**: `database/seed/F040_part1_content_policies_seed.sql`

(See design document for full SQL - already specified)

**Manual Verification**:
```bash
psql -U podforger -d podforger -f database/seed/F040_part1_content_policies_seed.sql
```

---

#### Task 1.3: Update docs/db_datamodel.md

**Requirements**:
- Increment table count (42 → 45)
- Add new section for Content Moderation Tables
- Document all 3 new tables
- Update episodes and podcasts table docs
- Update Referenced By sections

---

### Phase 2: SQLAlchemy Models (Day 2, 4 hours)

#### Task 2.1: ContentModerationJob Model

**🔴 RED**: Write test first

**File**: `backend/tests/unit/models/test_content_moderation_job.py`

```python
import pytest
from app.models.content_moderation_job import ContentModerationJob
from sqlalchemy.exc import IntegrityError

@pytest.mark.asyncio
async def test_create_moderation_job_with_required_fields(test_db):
    job = ContentModerationJob(
        content_type='episode',
        content_id=123,
        content_text='Test content',
        llm_provider='openai',
        llm_model='text-moderation-latest'
    )

    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    assert job.job_id is not None
    assert job.status == 'pending'
    assert job.priority == 5
    assert job.retry_count == 0

@pytest.mark.asyncio
async def test_moderation_job_invalid_content_type_fails(test_db):
    job = ContentModerationJob(
        content_type='invalid',  # Not in CHECK constraint
        content_id=123,
        llm_provider='openai',
        llm_model='text-moderation-latest'
    )

    test_db.add(job)
    with pytest.raises(IntegrityError):
        await test_db.commit()

# ... more tests
```

**🟢 GREEN**: Implement model (see design document for full model)

**🔵 REFACTOR**: Add docstrings, clean up

---

#### Task 2.2: ContentModerationResult Model

(Similar TDD approach - write tests first, then implement model)

---

#### Task 2.3: ContentPolicy Model

(Similar TDD approach - write tests first, then implement model)

---

#### Task 2.4: Update Episode & Podcast Models

**🔴 RED**: Write tests verifying new fields exist

**🟢 GREEN**: Add fields to existing models

---

### Phase 3: ContentModerationService (Day 3, 8 hours)

#### Task 3.1: OpenAI Moderation Integration

**🔴 RED**: Write test first

**File**: `backend/tests/unit/services/test_content_moderation_service.py`

```python
import pytest
from unittest.mock import AsyncMock, patch
from app.services.content_moderation_service import ContentModerationService

@pytest.mark.asyncio
async def test_call_openai_moderation_with_clean_content_returns_not_flagged(test_db):
    service = ContentModerationService(test_db)

    with patch('openai.Moderation.acreate') as mock_openai:
        mock_openai.return_value = AsyncMock(
            results=[
                AsyncMock(
                    flagged=False,
                    categories=AsyncMock(
                        violence=False,
                        hate=False,
                        sexual=False,
                        harassment=False
                    )
                )
            ]
        )

        result = await service._call_openai_moderation("This is clean content")

        assert result["flagged"] == False
        assert result["categories"]["violence"] == False

@pytest.mark.asyncio
async def test_call_openai_moderation_with_violent_content_flags_violence(test_db):
    service = ContentModerationService(test_db)

    with patch('openai.Moderation.acreate') as mock_openai:
        mock_openai.return_value = AsyncMock(
            results=[
                AsyncMock(
                    flagged=True,
                    categories=AsyncMock(
                        violence=True,
                        hate=False,
                        sexual=False,
                        harassment=False
                    ),
                    category_scores=AsyncMock(
                        violence=0.95
                    )
                )
            ]
        )

        result = await service._call_openai_moderation("Violent content here")

        assert result["flagged"] == True
        assert result["categories"]["violence"] == True
        assert result["scores"].violence == 0.95

# ... more tests for error handling, retries
```

**🟢 GREEN**: Implement `_call_openai_moderation()`

```python
import openai

async def _call_openai_moderation(self, content_text: str) -> dict:
    """Call OpenAI Moderation API"""
    try:
        response = await openai.Moderation.acreate(
            input=content_text,
            model="text-moderation-latest"
        )

        result = response.results[0]

        return {
            "flagged": result.flagged,
            "categories": {
                "violence": result.categories.violence,
                "hate_speech": result.categories.hate,
                "adult_content": result.categories.sexual,
                "harassment": result.categories.harassment,
            },
            "scores": result.category_scores,
        }
    except Exception as e:
        # Log error
        raise ModerationError(f"OpenAI moderation failed: {e}")
```

**🔵 REFACTOR**: Add error handling, logging

---

#### Task 3.2: Anthropic Moderation Integration

(Similar TDD approach - tests first, then implementation)

---

#### Task 3.3: Ollama Moderation Integration

(Similar TDD approach - tests first, then implementation)

---

#### Task 3.4: Core moderate_content() Method

**🔴 RED**: Write end-to-end test

```python
@pytest.mark.asyncio
async def test_moderate_content_approves_clean_content_and_stores_result(test_db):
    service = ContentModerationService(test_db)

    # Create job
    job = ContentModerationJob(
        content_type='episode',
        content_id=123,
        content_text='This is clean podcast content about technology',
        llm_provider='openai',
        llm_model='text-moderation-latest'
    )
    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)

    # Mock OpenAI to return not flagged
    with patch('openai.Moderation.acreate') as mock_openai:
        mock_openai.return_value = AsyncMock(
            results=[AsyncMock(flagged=False, categories=...)]
        )

        result = await service.moderate_content(job.job_id)

        # Assertions
        assert result.is_approved == True
        assert result.flagged_categories == []

        # Verify job status updated
        await test_db.refresh(job)
        assert job.status == 'completed'
        assert job.completed_at is not None

        # Verify result stored in database
        db_result = await test_db.execute(
            select(ContentModerationResult).where(ContentModerationResult.job_id == job.job_id)
        )
        stored_result = db_result.scalar_one()
        assert stored_result.is_approved == True

@pytest.mark.asyncio
async def test_moderate_content_rejects_flagged_content_and_stores_violations(test_db):
    # Similar test but with flagged content
    # Mock returns flagged=True with specific categories
    # Assert is_approved=False, flagged_categories populated
    pass

# ... more tests for retries, errors, cost tracking
```

**🟢 GREEN**: Implement `moderate_content()`

**🔵 REFACTOR**: Extract helper methods, add logging

---

### Phase 4: Testing & Documentation (Day 4, 4 hours)

#### Task 4.1: Integration Tests

**File**: `backend/tests/integration/test_moderation_workflow.py`

Write integration tests that use real database (no mocks for DB, mock only LLM APIs)

---

#### Task 4.2: Performance Testing

Verify moderation latency meets targets (< 5s P95)

---

#### Task 4.3: Create Implementation Report

**File**: `docs/reports/F040-Part1-implementation-report.md`

**Contents**:
- What was implemented
- Decisions made (provider selection strategy)
- Challenges encountered
- Test coverage results
- Performance results
- Next steps (Part 2 prerequisites)

---

## Definition of Done Checklist

Before marking Part 1 complete, verify:

**Database**:
- [ ] Migration runs successfully (upgrade + downgrade)
- [ ] All tables created with correct schema
- [ ] Seed data loads (6 policies)
- [ ] docs/db_datamodel.md updated

**Models**:
- [ ] ContentModerationJob model complete
- [ ] ContentModerationResult model complete
- [ ] ContentPolicy model complete
- [ ] Episode model updated
- [ ] Podcast model updated
- [ ] All model tests passing

**Service**:
- [ ] ContentModerationService implemented
- [ ] OpenAI integration working
- [ ] Anthropic integration working
- [ ] Ollama integration working
- [ ] Provider selection logic working
- [ ] Retry logic working
- [ ] Cost tracking working
- [ ] All service tests passing (85%+ coverage)

**Testing**:
- [ ] Unit test coverage ≥ 85%
- [ ] Integration tests passing
- [ ] No linting errors (ruff, mypy)
- [ ] No security issues (bandit)

**Documentation**:
- [ ] Implementation report written
- [ ] Code comments added for complex logic
- [ ] All public methods have docstrings

---

## Common Pitfalls to Avoid

1. **❌ Writing implementation before tests**
   - Always write test first, watch it fail, then implement

2. **❌ Mocking database in unit tests**
   - Use test database fixture for model tests
   - Only mock external APIs (OpenAI, Anthropic)

3. **❌ Forgetting to update docs/db_datamodel.md**
   - This causes schema drift - update immediately after migration

4. **❌ Not testing migration downgrade**
   - Always test rollback path

5. **❌ Hardcoding LLM API keys**
   - Use environment variables via settings

6. **❌ Not logging LLM API errors**
   - Use structlog for all errors with context

7. **❌ Skipping cost tracking**
   - Record input_tokens, output_tokens, cost_usd for every call

---

## Success Criteria

Part 1 is SUCCESSFUL when:

✅ All tests pass (100% pass rate)
✅ Test coverage ≥ 85%
✅ No linting/type errors
✅ Migration reversible
✅ All 3 LLM providers working
✅ Documentation complete
✅ Code review PASSED (zero CRITICAL/HIGH issues)

---

**Good luck! Follow TDD strictly and you'll succeed.**
