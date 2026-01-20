# Code Review Prompt: F111 - TTS Parallelization

**Feature ID**: F111
**Design Document**: `docs/design/DD-F111-TTS-Parallelization.md`
**Implementation Report**: `docs/reports/F111-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2026-01-20
**Workflow**: Workflow A - Phase 4 (Code Review)

---

## AI Development Strategy Context

This review follows the **AI Development Strategy** (docs/AI_DEVELOPMENT_STRATEGY.md):
- **Workflow Type**: Workflow A - Phase 4 Code Review
- **Agent**: Code Reviewer Agent
- **Focus Areas**: Async Patterns, Data Integrity, TDD Compliance, Performance

**Reference Documents**:
- Design Document: `docs/design/DD-F111-TTS-Parallelization.md`
- Code Reviewer Agent: `docs/prompts/agents/06_CODE_REVIEWER_AGENT.md`
- AI Development Guideline: `docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## Mission

You are an **AI Code Reviewer Agent** reviewing the implementation of F111 - TTS Parallelization.

**Your Goal**: Thoroughly review the implementation against the design document and generate a code review report with **PASS or FAIL** decision.

---

## Required Reading

Read these documents before reviewing:

1. **Design Document**: `docs/design/DD-F111-TTS-Parallelization.md`
2. **Implementation Report**: `docs/reports/F111-implementation-report.md`
3. **AI Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md`
4. **CLAUDE.md**: PodForger coding guidelines

---

## Review Stages

### Stage 1: Files Created/Modified Verification

**Expected Files Created**:
- [ ] `backend/alembic/versions/2026_01_XX_XXXX_f111_tts_parallelization.py` (migration)
- [ ] `backend/app/models/episode_sub_segment.py` (new model)
- [ ] `backend/app/services/sub_segment_service.py` (new service)
- [ ] `backend/app/services/parallel_tts_service.py` (new service)
- [ ] `backend/tests/unit/models/test_episode_sub_segment.py`
- [ ] `backend/tests/unit/services/test_sub_segment_service.py`
- [ ] `backend/tests/unit/services/test_parallel_tts_service.py`
- [ ] `backend/tests/integration/services/test_parallel_tts_integration.py`
- [ ] `database/seed/023_f111_parallel_tts_config.sql`

**Expected Files Modified**:
- [ ] `backend/app/models/__init__.py` (export EpisodeSubSegment)
- [ ] `backend/app/models/tts_job.py` (add sub_segment_id column)
- [ ] `backend/app/services/audio_generation_service.py` (use parallel TTS)
- [ ] `backend/app/services/news_segment_service.py` (create sub-segments)
- [ ] `docs/db_datamodel.md` (add episode_sub_segments table)

**Verification Commands**:
```bash
# Check migration exists
ls -la backend/alembic/versions/*f111*.py

# Check new files exist
ls -la backend/app/models/episode_sub_segment.py
ls -la backend/app/services/sub_segment_service.py
ls -la backend/app/services/parallel_tts_service.py

# Check tests exist
ls -la backend/tests/unit/models/test_episode_sub_segment.py
ls -la backend/tests/unit/services/test_sub_segment_service.py
ls -la backend/tests/unit/services/test_parallel_tts_service.py
ls -la backend/tests/integration/services/test_parallel_tts_integration.py
```

---

### Stage 2: Database Migration Review

**Verification Commands**:
```bash
# Check migration file content
cat backend/alembic/versions/*f111*.py

# Verify migration can run
cd backend
alembic upgrade head --sql | head -100
alembic downgrade -1 --sql | head -50
```

**Checklist**:
- [ ] Migration creates `episode_sub_segments` table
- [ ] Migration adds `sub_segment_id` to `tts_jobs` table
- [ ] All columns match design document schema
- [ ] Foreign keys correctly defined (episode_id, segment_id, sub_segment_id)
- [ ] Indexes created for performance (segment_id, sub_segment_id)
- [ ] Downgrade properly drops table and column
- [ ] `sub_segment_id` column is NULLABLE (backward compatible)

**Schema Verification**:
```sql
-- Expected episode_sub_segments table
CREATE TABLE episode_sub_segments (
    id SERIAL PRIMARY KEY,
    segment_id INTEGER NOT NULL REFERENCES episode_segments(id) ON DELETE CASCADE,
    episode_id INTEGER NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    sub_segment_type VARCHAR(50) NOT NULL,  -- news_intro, article, article_transition, news_outro
    sequence_order INTEGER NOT NULL,
    source_article_id INTEGER REFERENCES topic_articles(id),
    script_text TEXT,
    audio_path VARCHAR(500),
    duration_seconds FLOAT,
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Expected tts_jobs column addition
ALTER TABLE tts_jobs ADD COLUMN sub_segment_id INTEGER REFERENCES episode_sub_segments(id);
```

**Critical Issues (FAIL if any)**:
- Missing episode_sub_segments table
- Missing sub_segment_id on tts_jobs
- Incorrect foreign key relationships
- Missing ON DELETE CASCADE
- Downgrade doesn't clean up properly

---

### Stage 3: TDD Compliance Verification

**Verification Commands**:
```bash
# Run all F111 tests
cd backend
pytest tests/unit/models/test_episode_sub_segment.py -v
pytest tests/unit/services/test_sub_segment_service.py -v
pytest tests/unit/services/test_parallel_tts_service.py -v
pytest tests/integration/services/test_parallel_tts_integration.py -v

# Run with coverage
pytest tests/unit/services/test_parallel_tts_service.py \
    tests/unit/services/test_sub_segment_service.py \
    --cov=app/services/parallel_tts_service \
    --cov=app/services/sub_segment_service \
    --cov-report=term-missing
```

**Checklist**:
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage >= 85% for `parallel_tts_service.py`
- [ ] Test coverage >= 85% for `sub_segment_service.py`
- [ ] Tests use mocked TTS responses (not real TTS calls)
- [ ] Tests cover happy path scenarios
- [ ] Tests cover error scenarios (job failures, timeouts)
- [ ] Tests cover parallel execution verification

**Critical Test Cases Required**:

**ParallelTTSService Tests**:
- [ ] `test_submit_all_segment_jobs_parallel` - All segments submitted concurrently
- [ ] `test_poll_until_all_complete_success` - All jobs complete successfully
- [ ] `test_poll_handles_partial_failure` - One job fails, others succeed
- [ ] `test_poll_timeout_handling` - Timeout after max wait
- [ ] `test_parallel_execution_uses_asyncio_gather` - Verifies asyncio.gather usage
- [ ] `test_job_submission_with_sub_segment_id` - TTS job links to sub-segment
- [ ] `test_concurrent_job_count` - Respects max concurrent limit if configured

**SubSegmentService Tests**:
- [ ] `test_create_news_sub_segments` - Creates all sub-segment types
- [ ] `test_sub_segment_sequence_order` - Correct ordering (intro, articles, transitions, outro)
- [ ] `test_sub_segment_links_to_article` - source_article_id populated
- [ ] `test_concatenate_sub_segment_audio` - FFmpeg concatenation
- [ ] `test_update_parent_segment_audio` - Parent segment gets combined audio
- [ ] `test_status_progression` - pending → processing → completed

**Integration Tests**:
- [ ] `test_full_parallel_episode_generation` - End-to-end with mocked TTS
- [ ] `test_news_segment_parallel_processing` - News articles processed in parallel
- [ ] `test_backward_compatibility` - Episodes without sub-segments still work

**Critical Issues (FAIL if any)**:
- Tests failing
- Coverage < 85%
- Tests making real TTS calls
- Missing parallel execution tests
- Missing error handling tests

---

### Stage 4: Async Pattern Review

**Verification Commands**:
```bash
# Check for asyncio.gather usage
rg "asyncio\.gather" backend/app/services/parallel_tts_service.py

# Check for proper async/await
rg "async def|await " backend/app/services/parallel_tts_service.py

# Check for potential race conditions
rg "global |shared_" backend/app/services/parallel_tts_service.py
```

**Checklist**:
- [ ] `asyncio.gather()` used for parallel job submission
- [ ] `asyncio.gather()` used for parallel job polling
- [ ] All database operations use `async with session`
- [ ] No shared mutable state between parallel operations
- [ ] Proper exception handling with `return_exceptions=True` in gather
- [ ] Timeout handling with `asyncio.wait_for()` where appropriate

**Code Pattern Expected**:
```python
# REQUIRED: Parallel job submission
async def submit_all_segment_jobs(
    self,
    segments: list[EpisodeSegment],
    session: AsyncSession,
) -> list[TTSJob]:
    """Submit TTS jobs for all segments in parallel."""
    tasks = [
        self._submit_single_job(segment, session)
        for segment in segments
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Handle any exceptions
    jobs = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            logger.error(f"Job submission failed for segment {segments[i].id}: {result}")
            # Create failed job record
        else:
            jobs.append(result)
    return jobs

# REQUIRED: Parallel polling
async def poll_until_complete(
    self,
    job_ids: list[int],
    session: AsyncSession,
    timeout_seconds: int = 600,
) -> list[TTSJob]:
    """Poll all jobs in parallel until complete or timeout."""
    start_time = time.time()
    while time.time() - start_time < timeout_seconds:
        jobs = await self._get_jobs_by_ids(job_ids, session)

        if all(job.status in ["completed", "failed"] for job in jobs):
            return jobs

        await asyncio.sleep(5)

    raise TimeoutError(f"TTS jobs did not complete within {timeout_seconds}s")
```

**Anti-Patterns to Check**:
```python
# BAD - Sequential job submission
for segment in segments:
    job = await self._submit_job(segment)  # Should use gather

# BAD - Missing return_exceptions
results = await asyncio.gather(*tasks)  # Missing return_exceptions=True

# BAD - Shared mutable state
self._results = []  # Class-level mutable state
for task in tasks:
    self._results.append(await task)  # Race condition risk
```

**Critical Issues (FAIL if any)**:
- Sequential processing instead of parallel
- Missing asyncio.gather usage
- Missing return_exceptions handling
- Race conditions in shared state

---

### Stage 5: Sub-Segment Service Review

**Verification Commands**:
```bash
# Check sub-segment service implementation
cat backend/app/services/sub_segment_service.py

# Check for FFmpeg usage
rg "ffmpeg|subprocess" backend/app/services/sub_segment_service.py
```

**Checklist**:
- [ ] `create_news_sub_segments()` creates all sub-segment types
- [ ] Sub-segment types match design: news_intro, article, article_transition, news_outro
- [ ] `sequence_order` correctly assigned (0, 1, 2, ...)
- [ ] `source_article_id` populated for article sub-segments
- [ ] `concatenate_sub_segment_audio()` uses FFmpeg
- [ ] Audio concatenation preserves order by sequence_order
- [ ] Parent segment's audio_path updated after concatenation

**Sub-Segment Creation Logic**:
```python
# REQUIRED: Sub-segment type enum or validation
SUB_SEGMENT_TYPES = ["news_intro", "article", "article_transition", "news_outro"]

# REQUIRED: Create sub-segments from news segment
async def create_news_sub_segments(
    self,
    segment: EpisodeSegment,
    articles: list[TopicArticle],
    session: AsyncSession,
) -> list[EpisodeSubSegment]:
    """Split news segment into sub-segments for each article."""
    sub_segments = []
    order = 0

    # Create intro sub-segment
    sub_segments.append(EpisodeSubSegment(
        segment_id=segment.id,
        episode_id=segment.episode_id,
        sub_segment_type="news_intro",
        sequence_order=order,
        script_text=self._generate_intro_script(articles),
    ))
    order += 1

    # Create article sub-segments with transitions
    for i, article in enumerate(articles):
        if i > 0:
            # Add transition between articles
            sub_segments.append(EpisodeSubSegment(
                segment_id=segment.id,
                episode_id=segment.episode_id,
                sub_segment_type="article_transition",
                sequence_order=order,
                script_text=self._generate_transition_script(articles[i-1], article),
            ))
            order += 1

        # Add article sub-segment
        sub_segments.append(EpisodeSubSegment(
            segment_id=segment.id,
            episode_id=segment.episode_id,
            sub_segment_type="article",
            sequence_order=order,
            source_article_id=article.id,
            script_text=self._generate_article_script(article),
        ))
        order += 1

    # Create outro sub-segment
    sub_segments.append(EpisodeSubSegment(
        segment_id=segment.id,
        episode_id=segment.episode_id,
        sub_segment_type="news_outro",
        sequence_order=order,
        script_text=self._generate_outro_script(),
    ))

    # Bulk insert
    session.add_all(sub_segments)
    await session.flush()
    return sub_segments
```

**FFmpeg Concatenation**:
```python
# REQUIRED: Audio concatenation
async def concatenate_sub_segment_audio(
    self,
    sub_segments: list[EpisodeSubSegment],
    output_path: str,
) -> str:
    """Concatenate sub-segment audio files using FFmpeg."""
    # Sort by sequence_order
    sorted_subs = sorted(sub_segments, key=lambda s: s.sequence_order)

    # Create concat file
    concat_file = self._create_concat_file(sorted_subs)

    # Run FFmpeg
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_file,
        "-c", "copy",
        output_path
    ]

    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()

    if process.returncode != 0:
        raise AudioConcatenationError(f"FFmpeg failed: {stderr.decode()}")

    return output_path
```

**Critical Issues (FAIL if any)**:
- Missing sub-segment types
- Incorrect sequence ordering
- Missing article linkage
- FFmpeg concatenation not implemented

---

### Stage 6: Audio Generation Service Integration

**Verification Commands**:
```bash
# Check audio generation service modifications
rg "ParallelTTSService|SubSegmentService" backend/app/services/audio_generation_service.py

# Check for feature flag
rg "PARALLEL_TTS|parallel_tts" backend/app/services/audio_generation_service.py
```

**Checklist**:
- [ ] `ParallelTTSService` imported and used
- [ ] Feature flag controls parallel vs sequential behavior
- [ ] `generate_all_segments()` updated to use parallel submission
- [ ] News segments create sub-segments before TTS
- [ ] Backward compatibility maintained when feature disabled

**Expected Integration Pattern**:
```python
class AudioGenerationService:
    def __init__(self):
        self.parallel_tts_service = ParallelTTSService()
        self.sub_segment_service = SubSegmentService()

    async def generate_all_segments(
        self,
        episode: Episode,
        segments: list[EpisodeSegment],
        session: AsyncSession,
    ) -> None:
        """Generate audio for all segments in parallel."""
        # Check feature flag
        if not await self._is_parallel_tts_enabled(session):
            return await self._generate_sequential(episode, segments, session)

        # Step 1: Create sub-segments for news segments
        for segment in segments:
            if segment.segment_type == "news":
                await self.sub_segment_service.create_news_sub_segments(
                    segment, segment.articles, session
                )

        # Step 2: Submit all TTS jobs in parallel
        jobs = await self.parallel_tts_service.submit_all_segment_jobs(
            segments, session
        )

        # Step 3: Poll until all complete
        completed_jobs = await self.parallel_tts_service.poll_until_complete(
            [job.id for job in jobs], session
        )

        # Step 4: Concatenate sub-segment audio for news segments
        for segment in segments:
            if segment.segment_type == "news":
                await self.sub_segment_service.concatenate_sub_segment_audio(
                    segment.sub_segments, segment.audio_path
                )
```

**Critical Issues (FAIL if any)**:
- ParallelTTSService not integrated
- Sequential processing not removed
- Missing feature flag support
- Sub-segments not created for news segments

---

### Stage 7: Model Review

**Verification Commands**:
```bash
# Check EpisodeSubSegment model
cat backend/app/models/episode_sub_segment.py

# Check TTSJob model updates
rg "sub_segment_id" backend/app/models/tts_job.py
```

**Checklist for EpisodeSubSegment Model**:
- [ ] All columns from design document present
- [ ] Relationships defined (segment, episode, source_article, tts_job)
- [ ] Proper type hints
- [ ] Table name is `episode_sub_segments`
- [ ] Status enum or validation

**Checklist for TTSJob Model Updates**:
- [ ] `sub_segment_id` column added (Integer, nullable)
- [ ] Foreign key to `episode_sub_segments.id`
- [ ] Relationship to EpisodeSubSegment defined
- [ ] Backward compatible (nullable)

**Expected Model**:
```python
class EpisodeSubSegment(Base):
    """Sub-segment for parallel TTS processing within a segment."""

    __tablename__ = "episode_sub_segments"

    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int] = mapped_column(ForeignKey("episode_segments.id", ondelete="CASCADE"))
    episode_id: Mapped[int] = mapped_column(ForeignKey("episodes.id", ondelete="CASCADE"))
    sub_segment_type: Mapped[str] = mapped_column(String(50))
    sequence_order: Mapped[int] = mapped_column()
    source_article_id: Mapped[int | None] = mapped_column(
        ForeignKey("topic_articles.id"), nullable=True
    )
    script_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    audio_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(default=func.now(), onupdate=func.now())

    # Relationships
    segment: Mapped["EpisodeSegment"] = relationship(back_populates="sub_segments")
    episode: Mapped["Episode"] = relationship(back_populates="sub_segments")
    source_article: Mapped["TopicArticle"] = relationship()
    tts_job: Mapped["TTSJob"] = relationship(back_populates="sub_segment")
```

**Critical Issues (FAIL if any)**:
- Missing required columns
- Missing relationships
- Incorrect foreign keys
- Model not exported in __init__.py

---

### Stage 8: Configuration and Seed Data Review

**Verification Commands**:
```bash
# Check seed file exists and content
cat database/seed/023_f111_parallel_tts_config.sql

# Check for idempotency
rg "ON CONFLICT" database/seed/023_f111_parallel_tts_config.sql
```

**Checklist**:
- [ ] Seed file exists at correct location
- [ ] Uses `ON CONFLICT DO UPDATE` (idempotent)
- [ ] Feature flag configuration added
- [ ] Default is disabled (safe rollout)

**Expected Seed Data**:
```sql
-- F111: Parallel TTS Configuration
INSERT INTO podforger_config (key, value, description, is_active)
VALUES
    ('parallel_tts_enabled', 'false', 'Enable parallel TTS processing for segments', true),
    ('parallel_tts_max_concurrent', '10', 'Maximum concurrent TTS jobs per episode', true),
    ('parallel_tts_poll_interval_seconds', '5', 'Polling interval for TTS job status', true),
    ('parallel_tts_timeout_seconds', '600', 'Maximum wait time for TTS jobs', true)
ON CONFLICT (key) DO UPDATE SET
    value = EXCLUDED.value,
    description = EXCLUDED.description;
```

---

### Stage 9: Documentation Review

**Verification Commands**:
```bash
# Check db_datamodel.md updated
rg "episode_sub_segments" docs/db_datamodel.md

# Check table count updated
head -20 docs/db_datamodel.md
```

**Checklist**:
- [ ] `docs/db_datamodel.md` updated with new table
- [ ] Table count incremented (from 59 to 60)
- [ ] `episode_sub_segments` table schema documented
- [ ] `tts_jobs.sub_segment_id` column documented
- [ ] Relationships documented

**Critical Issues (FAIL if any)**:
- `docs/db_datamodel.md` not updated
- Schema documentation missing

---

### Stage 10: Code Quality Review

**Verification Commands**:
```bash
# Linting
cd backend
ruff check app/services/parallel_tts_service.py app/services/sub_segment_service.py

# Type checking
mypy app/services/parallel_tts_service.py app/services/sub_segment_service.py

# Check for proper imports
rg "^from|^import" app/services/parallel_tts_service.py
```

**Checklist**:
- [ ] No linting errors (ruff clean)
- [ ] No type errors (mypy clean)
- [ ] Type hints on all function parameters
- [ ] Type hints on all return values
- [ ] Docstrings on all public functions (Google style)
- [ ] Follows PodForger naming conventions
- [ ] Proper logging with structlog

**Code Quality Patterns**:
```python
# GOOD - Full type hints
async def submit_all_segment_jobs(
    self,
    segments: list[EpisodeSegment],
    session: AsyncSession,
) -> list[TTSJob]:

# GOOD - Google-style docstring
"""
Submit TTS jobs for all segments in parallel.

Args:
    segments: List of EpisodeSegment objects to process
    session: Async database session

Returns:
    List of created TTSJob objects

Raises:
    TTSSubmissionError: If job submission fails
"""

# GOOD - Structured logging
logger.info(
    "submitting_parallel_tts_jobs",
    episode_id=episode.id,
    segment_count=len(segments),
)
```

---

## Review Severity Levels

### CRITICAL (Must Fix - FAIL Review)
- Tests failing
- Test coverage < 85%
- Sequential processing instead of parallel
- Missing asyncio.gather usage
- Race conditions in parallel code
- Missing database migration
- Missing sub-segment creation

### HIGH (Should Fix - FAIL if unresolved)
- Missing error handling in parallel operations
- Missing FFmpeg concatenation
- Feature flag not implemented
- Missing backward compatibility
- Documentation not updated

### MEDIUM (Should Fix - Can Defer)
- Minor code style issues
- Missing edge case tests
- Logging improvements

### LOW (Nice to Have)
- Naming improvements
- Code organization suggestions

---

## Review Report Template

Generate a report at `docs/reports/F111-code-review-report.md` with:

```markdown
# F111 Code Review Report

**Feature**: TTS Parallelization
**Review Date**: YYYY-MM-DD
**Reviewer**: AI Code Reviewer Agent
**Decision**: PASS / FAIL

## Summary
[Brief summary of findings]

## Review Results by Stage

### Stage 1: Files Verification
- Status: PASS/FAIL
- Findings: [List findings]

### Stage 2: Database Migration
- Status: PASS/FAIL
- Findings: [List findings]

### Stage 3: TDD Compliance
- Status: PASS/FAIL
- Test Coverage: XX%
- Findings: [List findings]

### Stage 4: Async Pattern Review
- Status: PASS/FAIL
- Findings: [List findings]

### Stage 5: Sub-Segment Service
- Status: PASS/FAIL
- Findings: [List findings]

### Stage 6: Audio Generation Integration
- Status: PASS/FAIL
- Findings: [List findings]

### Stage 7: Model Review
- Status: PASS/FAIL
- Findings: [List findings]

### Stage 8: Configuration Review
- Status: PASS/FAIL
- Findings: [List findings]

### Stage 9: Documentation Review
- Status: PASS/FAIL
- Findings: [List findings]

### Stage 10: Code Quality
- Status: PASS/FAIL
- Findings: [List findings]

## Issues Found

### Critical Issues
- [ ] [Issue description] - Status: Fixed/Open

### High Issues
- [ ] [Issue description] - Status: Fixed/Open

### Medium Issues
- [ ] [Issue description] - Status: Fixed/Open

## Final Decision

**PASS** - All critical and high issues resolved
OR
**FAIL** - [Reason for failure]

## Recommendations
[Any recommendations for improvement]
```

---

## Pass/Fail Criteria

**PASS Requirements**:
- Zero CRITICAL issues
- Zero unresolved HIGH issues
- All tests pass
- Test coverage >= 85%
- Parallel processing verified (asyncio.gather used)
- Database migration complete
- Documentation updated

**FAIL Triggers**:
- Any CRITICAL issue
- Unresolved HIGH issues
- Tests failing
- Coverage < 85%
- Sequential processing instead of parallel
- Missing database migration
- Race conditions detected

---

**Prompt End**
