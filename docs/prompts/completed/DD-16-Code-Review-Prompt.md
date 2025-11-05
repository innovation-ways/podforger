# DD-16 Code Review Prompt: Async TTS Job Architecture

**Design Document**: `docs/design/DD-16-Async-TTS-Job-Architecture.md`
**Implementation Prompt**: `docs/prompts/DD-16-Implementation-Prompt.md`
**Reviewer Role**: Code Quality Assurance & Architectural Validation
**Review Duration**: 30-45 minutes

---

## ⚠️ CRITICAL: Database Documentation Verification

### 🔴 MANDATORY FIRST STEP

**BEFORE reviewing any code**, verify that `docs/db_datamodel.md` was updated correctly:

1. **Check `tts_jobs` table exists in documentation:**
```bash
grep -A 50 "### tts_jobs" docs/db_datamodel.md
```

**Expected Output**: Full table documentation with:
- Complete column list with types and constraints
- Status enum values documented
- Foreign key relationships to `episode_segments`
- All indexes listed
- State machine diagram included

2. **Verify table count updated in header:**
```bash
head -n 20 docs/db_datamodel.md | grep "Total Tables"
```

**Expected Output**: `Total Tables: 34` (incremented from 33)

3. **Compare migration to documentation:**
```bash
# Review migration file
cat backend/database/migrations/versions/0006_add_tts_jobs_table.py

# Verify columns match documentation
diff <(grep "Column(" backend/database/migrations/versions/0006_add_tts_jobs_table.py | sort) \
     <(grep "| " docs/db_datamodel.md | grep -A 20 "### tts_jobs" | sort)
```

### ❌ REVIEW REJECTION CRITERIA

**Immediately REJECT the implementation if**:
- `tts_jobs` table is NOT documented in `docs/db_datamodel.md`
- Table count NOT updated in header
- Column documentation is incomplete or incorrect
- Foreign keys not documented
- Indexes missing from documentation
- Status enum values not documented

**Rejection Message Template:**
```
❌ REVIEW FAILED: Database Documentation Not Updated

The implementation MUST include complete documentation updates in docs/db_datamodel.md.

Missing/Incorrect:
- [ ] tts_jobs table documentation
- [ ] Table count update (should be 34)
- [ ] Column descriptions
- [ ] Foreign key relationships
- [ ] Index documentation
- [ ] Status enum documentation

Please update docs/db_datamodel.md following the standard format and resubmit.
```

---

## Review Checklist

### Phase 1: Database Schema and Migrations

#### 1.1 Migration File Review

**File**: `backend/database/migrations/versions/0006_add_tts_jobs_table.py`

- [ ] **Migration naming**: Follows convention `00XX_descriptive_name.py`
- [ ] **Revision IDs**: Correct revision and down_revision values
- [ ] **Table creation**: Uses `op.create_table()` with all columns
- [ ] **Column types**: Correct SQLAlchemy types for all columns
  - [ ] `job_id`: INTEGER PRIMARY KEY AUTOINCREMENT
  - [ ] `segment_id`: INTEGER NOT NULL with FK
  - [ ] `status`: VARCHAR(50) with default 'pending'
  - [ ] `script_text`: TEXT NOT NULL
  - [ ] `voice_files`: JSONB NOT NULL
  - [ ] `audio_file_path`: TEXT NULL
  - [ ] `retry_count`: INTEGER DEFAULT 0
  - [ ] All timestamp columns: TIMESTAMP with defaults

- [ ] **Foreign key constraint**: segment_id → episode_segments(segment_id) ON DELETE CASCADE
- [ ] **Check constraints**:
  - [ ] Status IN ('pending', 'processing', 'completed', 'failed')
  - [ ] num_speakers >= 1 AND <= 4
  - [ ] retry_count >= 0
  - [ ] max_retries >= 0

- [ ] **Indexes created**:
  - [ ] `idx_tts_jobs_status` on status column
  - [ ] `idx_tts_jobs_segment_id` on segment_id column
  - [ ] `idx_tts_jobs_submitted_at` on submitted_at column

- [ ] **Trigger**: `update_tts_jobs_updated_at` for auto-updating updated_at
- [ ] **Downgrade function**: Properly drops all objects in reverse order

**Test Migration:**
```bash
# Test upgrade
alembic upgrade head

# Verify table exists
psql -d podforger -c "\d tts_jobs"

# Test downgrade
alembic downgrade -1

# Verify table dropped
psql -d podforger -c "\d tts_jobs"  # Should show "does not exist"

# Re-upgrade for testing
alembic upgrade head
```

#### 1.2 Schema Integration Tests

**File**: `tests/integration/database/test_tts_jobs_schema.py`

- [ ] **Table existence test**: Verifies all columns present
- [ ] **Status constraint test**: Valid statuses accepted, invalid rejected
- [ ] **Foreign key cascade test**: Deleting segment cascades to tts_jobs
- [ ] **Index existence test**: All indexes created
- [ ] **Retry logic test**: retry_count and max_retries behavior
- [ ] **All tests pass**: `pytest tests/integration/database/test_tts_jobs_schema.py -v`

### Phase 2: SQLAlchemy Models

#### 2.1 TTSJob Model

**File**: `backend/app/models/tts_job.py`

- [ ] **Model definition**: Inherits from Base
- [ ] **Table name**: `__tablename__ = 'tts_jobs'`
- [ ] **All columns defined**: Match migration exactly
- [ ] **Column types**: Correct SQLAlchemy types
- [ ] **Relationships**:
  - [ ] `segment = relationship("EpisodeSegment", back_populates="tts_jobs")`

- [ ] **Constraints**: `__table_args__` includes all CHECK constraints

- [ ] **State transition methods**:
  - [ ] `mark_as_processing()`: Sets status, started_at
  - [ ] `mark_as_completed()`: Sets status, completed_at, audio metadata, calculates processing time
  - [ ] `mark_as_failed()`: Sets status, error fields, returns retry eligibility
  - [ ] `can_retry()`: Returns True if retry_count < max_retries
  - [ ] `reset_for_retry()`: Resets status to pending, clears temporary fields

- [ ] **Business logic correctness**:
  - [ ] Processing time calculated from started_at to completed_at
  - [ ] Retry count incremented only if under max_retries
  - [ ] Error details stored as JSONB
  - [ ] All state transitions follow documented state machine

- [ ] **Type hints**: All methods have proper type annotations
- [ ] **Docstrings**: Class and all public methods documented

#### 2.2 Model Unit Tests

**File**: `tests/unit/models/test_tts_job_model.py`

- [ ] **Create job test**: Verifies defaults (status=pending, retry_count=0)
- [ ] **mark_as_processing test**: Sets status and started_at
- [ ] **mark_as_completed test**: Sets all completion fields and calculates time
- [ ] **mark_as_failed with retry test**: Increments retry_count, returns True
- [ ] **mark_as_failed max retries test**: Does not increment, returns False
- [ ] **can_retry test**: Correct logic for retry eligibility
- [ ] **All tests pass**: `pytest tests/unit/models/test_tts_job_model.py -v`

#### 2.3 EpisodeSegment Model Update

**File**: `backend/app/models/episode_segment.py`

- [ ] **Relationship added**: `tts_jobs = relationship("TTSJob", back_populates="segment", cascade="all, delete-orphan")`
- [ ] **Cascade behavior**: Deleting segment deletes all related tts_jobs

### Phase 3: TTS Service API

#### 3.1 API Endpoint Implementation

**File**: `tts_service/api/v1/jobs.py`

- [ ] **Router definition**: Correct prefix `/api/v1/tts` and tags
- [ ] **Request schemas**: TTSJobSubmitRequest with all validations
  - [ ] script_text: min_length=1, max_length=50000
  - [ ] voice_files: min_items=1, max_items=4
  - [ ] num_speakers: ge=1, le=4
  - [ ] language_code: min_length=2, max_length=10

- [ ] **Response schemas**: TTSJobResponse with all fields and from_attributes=True

- [ ] **POST /jobs endpoint**:
  - [ ] Creates TTSJob record in database
  - [ ] Returns 202 ACCEPTED status
  - [ ] Returns complete job data including job_id
  - [ ] Proper error handling for validation errors

- [ ] **GET /jobs/{job_id} endpoint**:
  - [ ] Retrieves job by job_id
  - [ ] Returns 404 if not found
  - [ ] Returns complete job data including audio metadata

- [ ] **GET /jobs endpoint**:
  - [ ] Optional filtering by status and segment_id
  - [ ] Pagination with limit parameter
  - [ ] Ordered by submitted_at DESC

- [ ] **OpenAPI documentation**: Proper summaries and descriptions
- [ ] **Dependency injection**: Uses get_db() for database session

#### 3.2 API Integration Tests

**File**: `tests/integration/tts_service/test_job_submission_api.py`

- [ ] **Submit job success test**: Returns 202 with job_id
- [ ] **Submit multi-speaker test**: Accepts multiple voice files
- [ ] **Validation error test**: Returns 422 for invalid data
- [ ] **Get status pending test**: Returns pending job correctly
- [ ] **Get status completed test**: Returns audio metadata
- [ ] **Get status not found test**: Returns 404
- [ ] **All tests pass**: `pytest tests/integration/tts_service/ -v`

#### 3.3 Router Registration

**File**: `tts_service/api_server.py`

- [ ] **Router imported**: `from api.v1.jobs import router as jobs_router`
- [ ] **Router included**: `app.include_router(jobs_router)`

### Phase 4: TTS Job Processor

#### 4.1 Worker Implementation

**File**: `tts_service/services/tts_job_processor.py`

- [ ] **Class definition**: TTSJobProcessor with proper initialization
- [ ] **Constructor parameters**:
  - [ ] db: AsyncSession
  - [ ] output_dir: Path for audio files
  - [ ] poll_interval_seconds: Worker polling frequency
  - [ ] max_concurrent_jobs: Concurrency limit

- [ ] **process_pending_jobs method**:
  - [ ] Queries pending jobs ordered by submitted_at
  - [ ] Limits to max_jobs parameter
  - [ ] Processes jobs concurrently up to max_concurrent_jobs
  - [ ] Returns count of processed jobs
  - [ ] Proper logging at INFO level

- [ ] **_process_single_job method**:
  - [ ] Marks job as processing
  - [ ] Calls TTS client (single or multi-speaker)
  - [ ] Writes audio bytes to file
  - [ ] Gets audio duration and size
  - [ ] Marks job as completed with metadata
  - [ ] Handles exceptions with mark_as_failed
  - [ ] Retries failed jobs if under max_retries
  - [ ] Proper error logging with exc_info=True

- [ ] **_get_audio_duration method**: Uses librosa or pydub fallback
- [ ] **run_forever method**: Infinite loop with poll interval
- [ ] **Error handling**: All exceptions caught and logged
- [ ] **Type hints**: All parameters and returns typed

#### 4.2 Worker Unit Tests

**File**: `tests/unit/services/test_tts_job_processor.py`

- [ ] **Process job success test**: Job completed with audio file
- [ ] **Process job failure test**: Job marked as failed with retry
- [ ] **Max retries test**: Does not retry when limit reached
- [ ] **Concurrent processing test**: Handles multiple jobs
- [ ] **All tests pass**: `pytest tests/unit/services/test_tts_job_processor.py -v`

#### 4.3 Worker Entry Point

**File**: `tts_service/worker.py`

- [ ] **Async main function**: Creates engine and session
- [ ] **TTSJobProcessor instantiation**: With config from settings
- [ ] **run_forever call**: Starts worker loop
- [ ] **Logging configured**: Proper format and level
- [ ] **Entry point**: `if __name__ == "__main__"` with asyncio.run()

### Phase 5: Worker Integration

#### 5.1 AudioGenerationService Refactor

**File**: `backend/app/services/audio_generation_service.py`

- [ ] **Method signature**: `generate_audio_for_segment()` returns str (audio path)
- [ ] **Job submission**: POST to `/api/v1/tts/jobs` with httpx
- [ ] **Job ID capture**: Extracts job_id from response
- [ ] **Polling loop**:
  - [ ] Max wait time (300 seconds default)
  - [ ] Poll interval (2 seconds default)
  - [ ] GET requests to `/api/v1/tts/jobs/{job_id}`
  - [ ] Status checking: completed → return path, failed → raise exception
  - [ ] Timeout handling: Raises TimeoutError after max wait

- [ ] **Error handling**:
  - [ ] HTTP errors from TTS service
  - [ ] Failed job status with error message
  - [ ] Timeout after max wait
  - [ ] Proper exception messages with context

- [ ] **Logging**: INFO for submission and completion, ERROR for failures
- [ ] **Type hints**: All parameters and returns typed

#### 5.2 Integration Tests

**File**: `tests/integration/worker/test_episode_generation_async.py`

- [ ] **End-to-end test**: Episode generation with async TTS
- [ ] **Job submission test**: Worker submits jobs correctly
- [ ] **Polling test**: Worker polls until completion
- [ ] **Timeout test**: Worker handles timeout gracefully
- [ ] **Retry test**: Failed jobs retry correctly
- [ ] **All tests pass**: `pytest tests/integration/worker/ -v`

### Phase 6: Docker Configuration

#### 6.1 Docker Compose Updates

**File**: `tts_service/docker-compose.yml`

- [ ] **tts-service container**:
  - [ ] Environment: DATABASE_URL, AUDIO_OUTPUT_DIR
  - [ ] Volumes: /output mounted for shared storage
  - [ ] Networks: Connected to backend_podforger-network
  - [ ] Ports: 5055:5000 exposed

- [ ] **tts-worker container**:
  - [ ] Command: `python worker.py`
  - [ ] Environment: Same as tts-service
  - [ ] Volumes: Same /output mount
  - [ ] Networks: Same network
  - [ ] GPU access: NVIDIA runtime and device config

- [ ] **Network configuration**:
  - [ ] external: true
  - [ ] name: backend_podforger-network

#### 6.2 Environment Variables

**File**: `tts_service/.env.example`

- [ ] **DATABASE_URL**: PostgreSQL connection string
- [ ] **AUDIO_OUTPUT_DIR**: /output directory
- [ ] **TTS_WORKER_POLL_INTERVAL**: Worker polling frequency
- [ ] **TTS_WORKER_MAX_CONCURRENT**: Concurrency limit

### Phase 7: Testing and Quality

#### 7.1 Test Coverage

**Run coverage analysis:**
```bash
pytest tests/ -v --cov=backend --cov=tts_service --cov-report=html --cov-report=term-missing
```

- [ ] **Overall coverage >= 80%**
- [ ] **No critical paths untested**
- [ ] **All error handlers covered**
- [ ] **State transitions tested**

**Coverage by component:**
- [ ] Database models: >= 90%
- [ ] API endpoints: >= 85%
- [ ] Worker service: >= 80%
- [ ] Integration tests: Critical paths covered

#### 7.2 Code Quality

**Run linting:**
```bash
ruff check backend/ tts_service/
```

- [ ] **No lint errors**: All code passes ruff checks
- [ ] **Import sorting**: isort-compliant imports
- [ ] **Line length**: Max 100 characters
- [ ] **Docstring coverage**: All public functions documented

**Run type checking:**
```bash
mypy backend/app/ tts_service/
```

- [ ] **No type errors**: All code type-safe
- [ ] **Type hints present**: All functions have hints
- [ ] **Return types**: All functions specify returns

#### 7.3 Manual Testing

**Test job submission:**
```bash
# Submit job
curl -X POST http://localhost:5055/api/v1/tts/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "segment_id": 123,
    "script_text": "Hello world, this is a test",
    "voice_files": ["voice1.wav"],
    "num_speakers": 1
  }'

# Expected: 202 response with job_id
```

**Test job status:**
```bash
# Check status
curl http://localhost:5055/api/v1/tts/jobs/1

# Expected: Job data with status
```

**Test worker processing:**
```bash
# Check worker logs
docker logs podforger-tts-worker --tail=50

# Expected: "Processing TTS job" messages
```

**Test audio file generation:**
```bash
# List output files
ls -lh tts_service/output/

# Expected: episode_*.wav files
```

**Test end-to-end:**
```bash
# Generate episode
# Watch logs for async job processing
# Verify audio files created
# Verify episode completed
```

- [ ] **Job submission works**: Returns 202 with job_id
- [ ] **Job status works**: Returns correct status
- [ ] **Worker processes jobs**: Logs show processing
- [ ] **Audio files generated**: Files exist in /output
- [ ] **End-to-end completes**: Episode generation succeeds

### Phase 8: Documentation

#### 8.1 Database Documentation (CRITICAL)

**File**: `docs/db_datamodel.md`

- [ ] **tts_jobs table documented**: Full table description
- [ ] **Table count updated**: Header shows 34 tables (not 33)
- [ ] **All columns documented**: Name, type, constraints, description
- [ ] **Foreign keys documented**: Relationship to episode_segments
- [ ] **Indexes documented**: All three indexes listed
- [ ] **Status enum documented**: All four status values explained
- [ ] **State machine documented**: Diagram or description of transitions
- [ ] **Example queries**: Sample SQL for common operations

**Verification command:**
```bash
# Verify documentation exists
grep -A 50 "### tts_jobs" docs/db_datamodel.md | wc -l

# Expected: >= 50 lines of documentation

# Verify table count
head -n 20 docs/db_datamodel.md | grep "Total Tables: 34"

# Expected: "Total Tables: 34"
```

#### 8.2 Code Documentation

- [ ] **All classes have docstrings**: Purpose and usage
- [ ] **All public methods have docstrings**: Google-style format
- [ ] **Complex logic commented**: Non-obvious code explained
- [ ] **Type hints present**: All function signatures typed

#### 8.3 API Documentation

- [ ] **OpenAPI spec complete**: All endpoints documented
- [ ] **Request examples**: Sample JSON payloads
- [ ] **Response examples**: Sample responses
- [ ] **Error responses**: Common error scenarios

### Phase 9: Security and Performance

#### 9.1 Security Review

- [ ] **SQL injection**: All queries use parameterized statements
- [ ] **Input validation**: All user inputs validated via Pydantic
- [ ] **Path traversal**: audio_file_path constrained to /output
- [ ] **Error messages**: No sensitive data leaked in errors
- [ ] **Authentication**: (If required) Proper auth on endpoints

#### 9.2 Performance Review

- [ ] **Database indexes**: Proper indexes on status, segment_id, submitted_at
- [ ] **Query optimization**: No N+1 queries
- [ ] **Connection pooling**: AsyncEngine with pool configuration
- [ ] **Concurrency**: Worker respects max_concurrent_jobs
- [ ] **Resource cleanup**: Database sessions properly closed

### Phase 10: Deployment Readiness

#### 10.1 Docker Build

**Test Docker build:**
```bash
cd tts_service
docker-compose build
```

- [ ] **Build succeeds**: No errors during build
- [ ] **Image size reasonable**: Not excessively large
- [ ] **All dependencies included**: Requirements.txt complete

#### 10.2 Container Startup

**Test container startup:**
```bash
docker-compose up -d
docker logs podforger-tts
docker logs podforger-tts-worker
```

- [ ] **API container starts**: No startup errors
- [ ] **Worker container starts**: Worker loop begins
- [ ] **Database connection**: Both containers connect to PostgreSQL
- [ ] **GPU access**: NVIDIA runtime working (if GPU available)
- [ ] **Health checks**: /health endpoint returns 200

#### 10.3 Shared Storage

**Test shared storage:**
```bash
# Check volume mount
docker inspect podforger-tts | grep -A 10 Mounts

# Verify both containers share /output
docker exec podforger-tts ls -la /output
docker exec podforger-tts-worker ls -la /output
```

- [ ] **/output mounted**: Volume present in both containers
- [ ] **Write permissions**: Worker can write files
- [ ] **Read permissions**: API can read files
- [ ] **File persistence**: Files survive container restart

---

## Review Decision Matrix

### ✅ APPROVE if:
- [ ] **Database documentation COMPLETE** in `docs/db_datamodel.md`
- [ ] **Table count UPDATED** in header (34 tables)
- [ ] All tests pass with >= 80% coverage
- [ ] No lint or type errors
- [ ] Manual testing successful
- [ ] Documentation complete
- [ ] Security review passed
- [ ] Performance acceptable
- [ ] Docker deployment works

### ⚠️ APPROVE WITH COMMENTS if:
- [ ] Minor issues found (< 3 non-critical)
- [ ] Documentation could be improved
- [ ] Performance optimizations possible
- [ ] Test coverage 75-79% (borderline)
- [ ] Minor code style issues

### ❌ REQUEST CHANGES if:
- [ ] **Database documentation MISSING or INCOMPLETE**
- [ ] **Table count NOT UPDATED**
- [ ] Tests fail or coverage < 75%
- [ ] Lint or type errors present
- [ ] Manual testing failed
- [ ] Security issues found
- [ ] Critical bugs identified
- [ ] Docker deployment broken

### 🚫 REJECT if:
- [ ] **Database documentation NOT UPDATED AT ALL**
- [ ] Migration breaks database
- [ ] Data loss risk identified
- [ ] Security vulnerabilities present
- [ ] Tests not written (TDD not followed)
- [ ] No error handling
- [ ] Code quality unacceptable

---

## Review Report Template

```markdown
# DD-16 Code Review Report

**Reviewer**: [Your Name]
**Date**: [Date]
**Implementation Branch**: [Branch Name]
**Overall Status**: ✅ APPROVED | ⚠️ APPROVED WITH COMMENTS | ❌ CHANGES REQUESTED | 🚫 REJECTED

---

## 🔴 CRITICAL: Database Documentation

- [ ] ✅ `docs/db_datamodel.md` updated with tts_jobs table
- [ ] ✅ Table count incremented to 34
- [ ] ✅ All columns documented
- [ ] ✅ Foreign keys documented
- [ ] ✅ Indexes documented
- [ ] ✅ Status enum documented

**Verification Output**:
```bash
$ grep "### tts_jobs" docs/db_datamodel.md
[paste output here]

$ head -n 20 docs/db_datamodel.md | grep "Total Tables"
Total Tables: 34
```

---

## Phase-by-Phase Review

### Phase 1: Database Schema ✅ | ⚠️ | ❌
- Migration file: [Status]
- Schema tests: [Status]
- Issues: [List any issues]

### Phase 2: SQLAlchemy Models ✅ | ⚠️ | ❌
- TTSJob model: [Status]
- Model tests: [Status]
- Issues: [List any issues]

### Phase 3: TTS Service API ✅ | ⚠️ | ❌
- API endpoints: [Status]
- API tests: [Status]
- Issues: [List any issues]

### Phase 4: TTS Job Processor ✅ | ⚠️ | ❌
- Worker implementation: [Status]
- Worker tests: [Status]
- Issues: [List any issues]

### Phase 5: Worker Integration ✅ | ⚠️ | ❌
- AudioGenerationService: [Status]
- Integration tests: [Status]
- Issues: [List any issues]

### Phase 6: Docker Configuration ✅ | ⚠️ | ❌
- Docker Compose: [Status]
- Container startup: [Status]
- Issues: [List any issues]

---

## Test Coverage

```
Overall Coverage: [X]%
- Database models: [X]%
- API endpoints: [X]%
- Worker service: [X]%
- Integration: [X]%
```

**Coverage Requirements**: >= 80% ✅ | ❌

---

## Code Quality

**Linting**: `ruff check` ✅ PASS | ❌ FAIL
**Type Checking**: `mypy` ✅ PASS | ❌ FAIL
**Docstrings**: ✅ COMPLETE | ⚠️ PARTIAL | ❌ MISSING

---

## Manual Testing Results

- [ ] Job submission: ✅ | ❌
- [ ] Job status: ✅ | ❌
- [ ] Worker processing: ✅ | ❌
- [ ] Audio generation: ✅ | ❌
- [ ] End-to-end: ✅ | ❌

---

## Security Review

- [ ] SQL injection: ✅ SAFE | ❌ VULNERABLE
- [ ] Input validation: ✅ COMPLETE | ❌ INCOMPLETE
- [ ] Path traversal: ✅ PROTECTED | ❌ VULNERABLE
- [ ] Error messages: ✅ SAFE | ❌ LEAKS DATA

---

## Performance Review

- [ ] Database indexes: ✅ OPTIMAL | ⚠️ ACCEPTABLE | ❌ MISSING
- [ ] Query optimization: ✅ GOOD | ⚠️ ACCEPTABLE | ❌ N+1 ISSUES
- [ ] Concurrency: ✅ CONFIGURED | ❌ UNLIMITED

---

## Issues Found

### Critical Issues (Must Fix)
1. [Issue description]
2. [Issue description]

### Major Issues (Should Fix)
1. [Issue description]
2. [Issue description]

### Minor Issues (Nice to Have)
1. [Issue description]
2. [Issue description]

---

## Recommendations

1. [Recommendation]
2. [Recommendation]

---

## Final Decision

**Status**: [✅ APPROVED | ⚠️ APPROVED WITH COMMENTS | ❌ CHANGES REQUESTED | 🚫 REJECTED]

**Rationale**: [Explanation of decision]

**Next Steps**: [What should happen next]
```

---

## Review Tips

1. **Start with database documentation** - This is the most critical part
2. **Run tests first** - If tests fail, no need to review further
3. **Check type safety** - mypy catches many bugs
4. **Test manually** - Don't trust tests alone
5. **Review error handling** - Are exceptions caught and logged?
6. **Check logging** - Is there enough info for debugging?
7. **Verify state machine** - Do status transitions make sense?
8. **Review concurrency** - Are race conditions possible?
9. **Check resource cleanup** - Are connections closed?
10. **Test rollback** - Can the migration be safely reversed?

---

## Common Issues to Watch For

1. **Database documentation forgotten** (MOST COMMON - CHECK FIRST!)
2. Table count not incremented in header
3. Missing indexes on foreign keys
4. No CASCADE on foreign key delete
5. Status constraint missing or incomplete
6. Retry logic allows infinite retries
7. No timeout on polling loop
8. Audio files not cleaned up on failure
9. Worker doesn't handle shutdown gracefully
10. No monitoring or observability

---

**Remember**: The database documentation is NON-NEGOTIABLE. If it's not updated, send the implementation back immediately for correction.
