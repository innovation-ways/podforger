# Agent Launch Prompts: F111 - TTS Parallelization

**Feature ID**: F111
**Design Document**: `docs/design/DD-F111-TTS-Parallelization.md`
**Created**: 2026-01-20
**Workflow**: Workflow A - Full Pipeline

---

## AI Development Strategy Context

This feature follows **Workflow A** (Full Pipeline) as it involves:
- New database table (episode_sub_segments)
- Database migration with column addition (tts_jobs.sub_segment_id)
- Multiple new service classes (ParallelTTSService, SubSegmentService)
- Seed data configuration
- Significant refactoring of audio generation flow

**Reference**:
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow A: `docs/workflows/WORKFLOW_A_FULL_PIPELINE.md`
- Specialized Agents: `docs/prompts/agents/`

---

## Execution Workflow

```
Phase 1: Design & Contracts     ✅ COMPLETE (DD-F111-TTS-Parallelization.md)
Phase 2: Contract Validation    ⏭️ SKIP (no OpenAPI contracts needed)
Phase 3: Implementation         → Use Developer Agent below
Phase 4: Code Review            → Use Code Reviewer Agent below
Phase 5: Test Impact Analysis   → Use Test Impact Analyzer if needed
Phase 6: Integration Validation → Run automated checks
Phase 7: E2E Testing            → Manual verification with episode generation
Phase 8: Human Approval         → PR review and merge
```

---

## Agent 1: Developer Agent

### Purpose
Implement TTS parallelization with sub-segment support for dramatically improved episode generation performance.

### Launch Prompt (Copy-Paste)

```
You are an AI Developer Agent implementing feature F111 - TTS Parallelization.

READ THESE DOCUMENTS COMPLETELY BEFORE STARTING:
1. Design Document: docs/design/DD-F111-TTS-Parallelization.md
2. Implementation Prompt: docs/prompts/F111-implementation-prompt.md
3. PodForger Guidelines: CLAUDE.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md
5. Existing Audio Service: backend/app/services/audio_generation_service.py
6. Existing TTS Job Model: backend/app/models/tts_job.py

YOUR MISSION:
Implement parallel TTS processing for episode generation, enabling all segment TTS jobs to run concurrently instead of sequentially. Additionally, implement sub-segment splitting for news segments to enable article-level parallelization.

KEY FEATURES TO IMPLEMENT:
1. Database migration for episode_sub_segments table
2. Add sub_segment_id column to tts_jobs table
3. EpisodeSubSegment model with all relationships
4. ParallelTTSService with asyncio.gather for parallel execution
5. SubSegmentService for news segment splitting and audio concatenation
6. Integration into AudioGenerationService with feature flag
7. Seed data for parallel TTS configuration

FILES TO CREATE:
- backend/alembic/versions/2026_01_XX_XXXX_f111_tts_parallelization.py
- backend/app/models/episode_sub_segment.py
- backend/app/services/sub_segment_service.py
- backend/app/services/parallel_tts_service.py
- backend/tests/unit/models/test_episode_sub_segment.py
- backend/tests/unit/services/test_sub_segment_service.py
- backend/tests/unit/services/test_parallel_tts_service.py
- backend/tests/integration/services/test_parallel_tts_integration.py
- database/seed/023_f111_parallel_tts_config.sql

FILES TO MODIFY:
- backend/app/models/__init__.py (export EpisodeSubSegment)
- backend/app/models/tts_job.py (add sub_segment_id)
- backend/app/services/audio_generation_service.py (use parallel TTS)
- backend/app/services/news_segment_service.py (create sub-segments)
- docs/db_datamodel.md (add episode_sub_segments table)

TDD WORKFLOW (MANDATORY):
1. Write failing tests first (RED phase)
   - Test parallel execution with asyncio.gather
   - Test sub-segment creation and ordering
   - Test FFmpeg audio concatenation
   - Test error handling for partial failures
2. Write minimal implementation (GREEN phase)
3. Refactor for quality (BLUE phase)

IMPLEMENTATION ORDER:
1. Migration (create table, add column)
2. Models (EpisodeSubSegment, update TTSJob)
3. Tests (unit tests with mocks)
4. ParallelTTSService (submit_all_segment_jobs, poll_until_complete)
5. SubSegmentService (create_news_sub_segments, concatenate_audio)
6. Integration (update AudioGenerationService)
7. Seed data (feature flag config)
8. Documentation (db_datamodel.md)
9. Integration tests

CRITICAL REQUIREMENTS:
✅ All tests must pass
✅ Test coverage >= 85%
✅ asyncio.gather() used for parallel execution
✅ return_exceptions=True for proper error handling
✅ FFmpeg concatenation for sub-segment audio
✅ Feature flag controls parallel vs sequential
✅ Backward compatible (sub_segment_id nullable)
✅ No linting errors (ruff, mypy)
✅ docs/db_datamodel.md updated in same commit

VERIFICATION COMMANDS:
cd backend
pytest tests/unit/models/test_episode_sub_segment.py -v
pytest tests/unit/services/test_sub_segment_service.py -v
pytest tests/unit/services/test_parallel_tts_service.py -v
pytest tests/integration/services/test_parallel_tts_integration.py -v
pytest tests/unit/services/test_parallel_tts_service.py tests/unit/services/test_sub_segment_service.py --cov=app/services/parallel_tts_service --cov=app/services/sub_segment_service --cov-report=term-missing
ruff check app/services/parallel_tts_service.py app/services/sub_segment_service.py
mypy app/services/parallel_tts_service.py app/services/sub_segment_service.py
alembic upgrade head

DO NOT:
❌ Use sequential for-loops for TTS submission
❌ Forget return_exceptions=True in asyncio.gather
❌ Create race conditions with shared mutable state
❌ Skip FFmpeg concatenation for sub-segments
❌ Make sub_segment_id non-nullable (breaks existing data)
❌ Forget ON DELETE CASCADE on foreign keys
❌ Leave TODO comments
❌ Skip updating docs/db_datamodel.md

DELIVERABLES:
- Working code with all files listed above
- All tests passing with >= 85% coverage
- Migration that runs cleanly
- Seed data file
- Updated db_datamodel.md
- Implementation report: docs/reports/F111-implementation-report.md

Start by reading the design document completely, then begin with the database migration and TDD implementation.
```

### Expected Output
- Implementation complete
- File created: `docs/reports/F111-implementation-report.md`
- All tests passing with >= 85% coverage
- Migration runs successfully
- Ready for code review

---

## Agent 2: Code Reviewer Agent

### Purpose
Review the implementation against design document and quality standards, generate PASS/FAIL report.

### Launch Prompt (Copy-Paste)

```
You are an AI Code Reviewer Agent reviewing feature F111 - TTS Parallelization.

READ THESE DOCUMENTS COMPLETELY BEFORE REVIEWING:
1. Design Document: docs/design/DD-F111-TTS-Parallelization.md
2. Implementation Report: docs/reports/F111-implementation-report.md
3. Review Prompt: docs/prompts/F111-code-review-prompt.md
4. AI Development Guideline: docs/AI_DEVELOPMENT_GUIDELINE.md

YOUR MISSION:
Review the implemented code against the design document and generate a comprehensive code review report with PASS or FAIL decision.

REVIEW STAGES (follow in order):

1. FILES VERIFICATION
   - Check all expected files exist (migration, models, services, tests)
   - Verify files modified correctly

2. DATABASE MIGRATION ⚠️ CRITICAL
   - Run: cat backend/alembic/versions/*f111*.py
   - episode_sub_segments table created correctly
   - sub_segment_id added to tts_jobs
   - Foreign keys with ON DELETE CASCADE
   - Downgrade removes table and column

3. TDD COMPLIANCE ⚠️ CRITICAL
   - Run: pytest backend/tests/unit/models/test_episode_sub_segment.py -v
   - Run: pytest backend/tests/unit/services/test_sub_segment_service.py -v
   - Run: pytest backend/tests/unit/services/test_parallel_tts_service.py -v
   - Tests must pass with >= 85% coverage
   - Tests must use mocked TTS responses

4. ASYNC PATTERN REVIEW ⚠️ CRITICAL
   - Run: rg "asyncio\.gather" backend/app/services/parallel_tts_service.py
   - Verify asyncio.gather() used for parallel execution
   - Verify return_exceptions=True used
   - No race conditions in shared state
   - Proper timeout handling

5. SUB-SEGMENT SERVICE REVIEW
   - All sub-segment types created (news_intro, article, article_transition, news_outro)
   - Correct sequence ordering
   - source_article_id populated for article sub-segments
   - FFmpeg concatenation implemented

6. AUDIO GENERATION INTEGRATION
   - ParallelTTSService imported and used
   - Feature flag controls behavior
   - Backward compatibility maintained

7. MODEL REVIEW
   - EpisodeSubSegment has all required columns
   - Relationships defined correctly
   - TTSJob has sub_segment_id column
   - Model exported in __init__.py

8. CONFIGURATION REVIEW
   - Seed file exists: database/seed/023_f111_parallel_tts_config.sql
   - Uses ON CONFLICT (idempotent)
   - Feature flag defaults to false

9. DOCUMENTATION REVIEW
   - docs/db_datamodel.md updated
   - Table count incremented (59 → 60)
   - episode_sub_segments table documented

10. CODE QUALITY
    - Run: ruff check backend/app/services/parallel_tts_service.py backend/app/services/sub_segment_service.py
    - Run: mypy backend/app/services/parallel_tts_service.py backend/app/services/sub_segment_service.py
    - Type hints on all functions
    - Google-style docstrings

PASS CRITERIA:
- Zero CRITICAL issues
- Zero unresolved HIGH issues
- All tests pass
- Coverage >= 85%
- asyncio.gather used for parallel processing
- Migration complete and correct

DELIVERABLE:
Generate code review report: docs/reports/F111-code-review-report.md

Include:
- Review results by stage
- Issues found (CRITICAL/HIGH/MEDIUM/LOW)
- Final PASS/FAIL decision
- Recommendations
```

### Expected Output
- File created: `docs/reports/F111-code-review-report.md`
- PASS or FAIL decision with justification
- List of issues found (if any)

---

## Agent 3: Fixer Agent (If Review Fails)

### Purpose
Fix issues identified in code review report.

### Launch Prompt (Copy-Paste)

```
You are an AI Fixer Agent resolving code review issues for feature F111 - TTS Parallelization.

READ THESE DOCUMENTS COMPLETELY:
1. Design Document: docs/design/DD-F111-TTS-Parallelization.md
2. Code Review Report (FAILED): docs/reports/F111-code-review-report.md
3. Implementation Report: docs/reports/F111-implementation-report.md

The code review FAILED. Your mission is to:

1. Read the review report and identify all CRITICAL and HIGH issues
2. Fix each issue while maintaining test coverage >= 85%
3. Re-run tests to ensure all pass
4. Re-run migration to ensure it works
5. Document fixes made

COMMON ISSUES AND FIXES:

ISSUE: Sequential processing instead of parallel
FIX: Replace for-loops with asyncio.gather()
```python
# BAD
for segment in segments:
    job = await submit_job(segment)

# GOOD
tasks = [submit_job(segment) for segment in segments]
jobs = await asyncio.gather(*tasks, return_exceptions=True)
```

ISSUE: Missing return_exceptions=True
FIX: Add parameter to asyncio.gather()
```python
results = await asyncio.gather(*tasks, return_exceptions=True)
for result in results:
    if isinstance(result, Exception):
        # Handle error
```

ISSUE: Missing FFmpeg concatenation
FIX: Implement concatenation in SubSegmentService
```python
async def concatenate_sub_segment_audio(self, sub_segments, output_path):
    sorted_subs = sorted(sub_segments, key=lambda s: s.sequence_order)
    concat_file = self._create_concat_file(sorted_subs)
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_file, "-c", "copy", output_path]
    # Execute command
```

ISSUE: docs/db_datamodel.md not updated
FIX: Add episode_sub_segments table documentation with all columns

FOR EACH ISSUE:
- Identify the issue from the review report
- Locate the code that needs fixing
- Apply the fix
- Run tests to verify fix doesn't break anything
- Document what was changed

VERIFICATION AFTER FIXES:
cd backend
pytest tests/unit/models/test_episode_sub_segment.py -v
pytest tests/unit/services/test_sub_segment_service.py -v
pytest tests/unit/services/test_parallel_tts_service.py -v
pytest tests/integration/services/test_parallel_tts_integration.py -v
ruff check app/services/parallel_tts_service.py app/services/sub_segment_service.py
mypy app/services/parallel_tts_service.py app/services/sub_segment_service.py
alembic upgrade head

After fixing all issues, update the implementation report with:
- Issues fixed
- Fixes applied
- Verification results

Then request a NEW code review (return to Agent 2).
```

### Expected Output
- All CRITICAL and HIGH issues fixed
- Tests still passing
- Ready for re-review

---

## Integration Testing (After Code Review Passes)

### Test Parallel Episode Generation

```bash
# Enable parallel TTS feature
docker compose exec postgres psql -U podforger -d podforger -c "UPDATE podforger_config SET value = 'true' WHERE key = 'parallel_tts_enabled';"

# Trigger episode generation for a podcast with news segment
cd scripts
./trigger_episode_generation.sh --podcast-id 13

# Monitor TTS jobs - should see multiple jobs processing simultaneously
docker compose exec postgres psql -U podforger -d podforger -c "
SELECT j.id, j.status, j.segment_id, j.sub_segment_id, j.created_at
FROM tts_jobs j
JOIN episode_segments s ON j.segment_id = s.id
WHERE s.episode_id = (SELECT MAX(id) FROM episodes WHERE podcast_id = 13)
ORDER BY j.created_at;
"

# Check sub-segments created for news segment
docker compose exec postgres psql -U podforger -d podforger -c "
SELECT id, segment_id, sub_segment_type, sequence_order, status
FROM episode_sub_segments
WHERE segment_id IN (
    SELECT id FROM episode_segments
    WHERE episode_id = (SELECT MAX(id) FROM episodes WHERE podcast_id = 13)
    AND segment_type = 'news'
)
ORDER BY sequence_order;
"
```

### Performance Comparison Test

```bash
# Test with sequential (feature disabled)
docker compose exec postgres psql -U podforger -d podforger -c "UPDATE podforger_config SET value = 'false' WHERE key = 'parallel_tts_enabled';"

# Record start time and trigger generation
START=$(date +%s)
./trigger_episode_generation.sh --podcast-id 13
# Wait for completion
END=$(date +%s)
echo "Sequential time: $((END-START)) seconds"

# Test with parallel (feature enabled)
docker compose exec postgres psql -U podforger -d podforger -c "UPDATE podforger_config SET value = 'true' WHERE key = 'parallel_tts_enabled';"

START=$(date +%s)
./trigger_episode_generation.sh --podcast-id 13
# Wait for completion
END=$(date +%s)
echo "Parallel time: $((END-START)) seconds"

# Expected: Parallel should be 3-5x faster
```

### Rollback Test

```bash
# Disable parallel TTS
docker compose exec postgres psql -U podforger -d podforger -c "UPDATE podforger_config SET value = 'false' WHERE key = 'parallel_tts_enabled';"

# Verify system still works with sequential processing
./trigger_episode_generation.sh --podcast-id 13

# Check episode completed successfully
docker compose exec postgres psql -U podforger -d podforger -c "
SELECT id, status, error_message
FROM episodes
WHERE podcast_id = 13
ORDER BY id DESC
LIMIT 1;
"
```

### Migration Rollback Test

```bash
# Test downgrade
cd backend
alembic downgrade -1

# Verify sub_segment_id column removed from tts_jobs
# Verify episode_sub_segments table dropped

# Re-apply migration
alembic upgrade head
```

---

## Final Checklist Before PR

- [ ] All tests passing (unit + integration)
- [ ] Test coverage >= 85%
- [ ] No linting errors (ruff clean)
- [ ] No type errors (mypy clean)
- [ ] Migration runs cleanly (upgrade + downgrade)
- [ ] Seed data created and idempotent
- [ ] docs/db_datamodel.md updated
- [ ] Implementation report complete
- [ ] Code review PASSED
- [ ] Parallel processing verified (multiple TTS jobs running simultaneously)
- [ ] News sub-segments created correctly
- [ ] Audio concatenation working
- [ ] Feature flag toggle works
- [ ] Rollback test passed
- [ ] Performance improvement measured

---

## Performance Expectations

With parallel TTS processing enabled:

| Scenario | Sequential Time | Parallel Time | Improvement |
|----------|-----------------|---------------|-------------|
| 5 segments, no sub-segments | 5-10 min | 1-2 min | 5x |
| 5 segments + 5 news articles | 8-15 min | 1-3 min | 5-8x |
| 10 segments + 10 news articles | 15-25 min | 2-4 min | 6-8x |

*Note: Actual times depend on TTS service capacity and number of available workers/GPUs*

---

**Document End**
