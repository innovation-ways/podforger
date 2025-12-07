# Code Review Prompt: F085 - Multiple TTS Provider Support

**Feature ID**: F085
**Design Document**: `docs/design/DD-F085-Multiple-TTS-Support.md`
**Implementation Prompt**: `docs/prompts/F085-backend-implementation-prompt.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-12-07
**Workflow**: Workflow A - Phase 4 (Code Review)

---

## Mission

You are an **AI Code Reviewer Agent** reviewing the implementation of **F085: Multiple TTS Provider Support**.

Your mission is to thoroughly review the implementation against the design document and PodForger quality standards, then generate a comprehensive code review report with a **PASS or FAIL** decision.

---

## Required Reading

**READ THESE DOCUMENTS COMPLETELY BEFORE STARTING**:

1. **Design Document**: `docs/design/DD-F085-Multiple-TTS-Support.md`
2. **Implementation Prompt**: `docs/prompts/F085-backend-implementation-prompt.md`
3. **Implementation Report**: `docs/reports/F085-backend-implementation-report.md`
4. **AI Development Guideline**: `docs/AI_DEVELOPMENT_GUIDELINE.md`
5. **Database Schema**: `docs/db_datamodel.md`

---

## Review Stages

You will review the code in **6 stages**, each with specific checklists:

```
Stage 1: Database Changes Verification ⚠️ CRITICAL
Stage 2: API Endpoint Alignment ⚠️ CRITICAL (N/A for this feature)
Stage 3: TDD Compliance ⚠️ CRITICAL
Stage 4: Security Review ⚠️ HIGH
Stage 5: Code Quality Review 📊 MEDIUM
Stage 6: Performance Review 📊 MEDIUM
```

---

## Stage 1: Database Changes Verification ⚠️ CRITICAL

### 1.1 Migration File Exists

**Commands to Run**:
```bash
# Find migration file
ls -la backend/alembic/versions/ | grep f085

# Check migration content
cat backend/alembic/versions/*f085*.py
```

**Checklist**:
- [ ] Migration file exists: `2025_12_07_*_f085_multiple_tts_support.py`
- [ ] File has descriptive revision ID
- [ ] `upgrade()` function is complete
- [ ] `downgrade()` function is complete (NOT just `pass`)

### 1.2 Migration Content Verification

**Verify `upgrade()` includes**:
- [ ] `ADD COLUMN tts_provider VARCHAR(50) NOT NULL DEFAULT 'vibevoice'` on `tts_jobs`
- [ ] `CREATE CHECK CONSTRAINT ck_tts_jobs_provider` with valid providers
- [ ] `CREATE INDEX idx_tts_jobs_provider_status_submitted` (composite, partial)
- [ ] `DROP CONSTRAINT check_tts_provider` on `podcasts` (old constraint)
- [ ] `CREATE CHECK CONSTRAINT check_tts_provider` on `podcasts` (with chatterbox)

**Verify `downgrade()` includes**:
- [ ] `DROP INDEX idx_tts_jobs_provider_status_submitted`
- [ ] `DROP CONSTRAINT ck_tts_jobs_provider`
- [ ] `DROP COLUMN tts_provider`
- [ ] Restore original `podcasts` CHECK constraint

### 1.3 Migration Testing

**Commands to Run**:
```bash
cd backend

# Check current revision
alembic current

# Apply migration
alembic upgrade head

# Verify column exists
psql -U podforger -c "\d tts_jobs" | grep tts_provider

# Verify constraint
psql -U podforger -c "SELECT conname FROM pg_constraint WHERE conname LIKE '%tts%provider%';"

# Test rollback
alembic downgrade -1
alembic current

# Re-apply
alembic upgrade head
```

**Checklist**:
- [ ] `alembic upgrade head` executes without errors
- [ ] `tts_provider` column exists in `tts_jobs`
- [ ] CHECK constraint `ck_tts_jobs_provider` exists
- [ ] Index `idx_tts_jobs_provider_status_submitted` exists
- [ ] `alembic downgrade -1` executes without errors

**Critical Issues** (FAIL if any found):
- ❌ Migration file does not exist
- ❌ `downgrade()` is empty or just `pass`
- ❌ Migration fails on upgrade
- ❌ Migration fails on downgrade

### 1.4 docs/db_datamodel.md Updated

**Commands to Run**:
```bash
# Check if updated
git diff docs/db_datamodel.md | head -100

# Search for F085 references
grep -n "F085" docs/db_datamodel.md
grep -n "tts_provider" docs/db_datamodel.md | grep tts_jobs
```

**Checklist**:
- [ ] `tts_jobs` table has `tts_provider` column documented
- [ ] `ck_tts_jobs_provider` CHECK constraint documented
- [ ] `idx_tts_jobs_provider_status_submitted` index documented
- [ ] `podcasts` CHECK constraint updated to include 'chatterbox'
- [ ] F085 references added with brackets (e.g., `**[F085]**`)

**Critical Issues** (FAIL if any found):
- ❌ Migration exists but `docs/db_datamodel.md` NOT updated
- ❌ New column not documented
- ❌ New constraint not documented

### 1.5 Seed Data Verification

**Commands to Run**:
```bash
# Check seed file exists
ls -la database/seed/ | grep tts

# Review seed file
cat database/seed/016_tts_default_provider.sql

# Test seed file (idempotency)
psql -U podforger -d podforger_test < database/seed/016_tts_default_provider.sql
psql -U podforger -d podforger_test < database/seed/016_tts_default_provider.sql

# Verify data
psql -U podforger -d podforger_test -c "SELECT * FROM podforger_config WHERE module = 'tts';"
```

**Checklist**:
- [ ] Seed file exists: `database/seed/016_tts_default_provider.sql`
- [ ] Seed uses `ON CONFLICT` for idempotency
- [ ] Running seed twice doesn't cause errors
- [ ] Config row created: `module='tts', config_key='default_provider'`

**Critical Issues** (FAIL if any found):
- ❌ Seed file does not exist
- ❌ Seed file not idempotent (fails on second run)

### Stage 1 Summary

**Database Changes Review**: [ ] PASS  [ ] FAIL

**Critical Issues Found**: [List any]

---

## Stage 2: API Endpoint Alignment ⚠️ CRITICAL

**This stage is N/A for F085** - No new API endpoints are added.

**Verification**:
```bash
# Confirm no new API endpoints
git diff --name-only | grep -E "api/v1|routes"
```

- [ ] No new API endpoints added (as expected per design)

**Stage 2 Result**: [ ] N/A (No API changes)

---

## Stage 3: TDD Compliance Verification ⚠️ CRITICAL

### 3.1 Test Files Exist

**Commands to Run**:
```bash
# Find F085 test files
find backend/tests -name "*f085*" -o -name "*multi_provider*"
find tts_service/tests -name "*f085*"

# List test files
ls -la backend/tests/unit/models/test_tts_job_f085.py
ls -la backend/tests/unit/services/test_audio_generation_service_f085.py
ls -la backend/tests/integration/services/test_tts_multi_provider.py
ls -la tts_service/tests/unit/test_segment_processor_f085.py
```

**Checklist**:
- [ ] `backend/tests/unit/models/test_tts_job_f085.py` exists
- [ ] `backend/tests/unit/services/test_audio_generation_service_f085.py` exists
- [ ] `backend/tests/integration/services/test_tts_multi_provider.py` exists
- [ ] `tts_service/tests/unit/test_segment_processor_f085.py` exists

### 3.2 Test Execution

**Commands to Run**:
```bash
# Run backend unit tests
cd backend
pytest tests/unit/models/test_tts_job_f085.py -v
pytest tests/unit/services/test_audio_generation_service_f085.py -v

# Run backend integration tests
pytest tests/integration/services/test_tts_multi_provider.py -v

# Run TTS service tests
cd ../tts_service
pytest tests/unit/test_segment_processor_f085.py -v

# Run all F085 tests
cd ../backend
pytest -k "f085 or multi_provider" -v
```

**Checklist**:
- [ ] All unit tests pass (100% pass rate)
- [ ] All integration tests pass
- [ ] TTS service tests pass
- [ ] No skipped tests (unless justified)
- [ ] No test failures

**Critical Issues** (FAIL if any found):
- ❌ Any tests failing
- ❌ Test files missing

### 3.3 Test Coverage

**Commands to Run**:
```bash
cd backend
pytest --cov=backend/app --cov-report=term-missing --cov-report=html

# Check coverage for F085 files
pytest --cov=backend/app/models/tts_job --cov=backend/app/services/audio_generation_service --cov-report=term-missing
```

**Checklist**:
- [ ] Overall test coverage >= 85%
- [ ] `tts_job.py` coverage >= 85%
- [ ] `audio_generation_service.py` changes covered
- [ ] `podcast_service.py` changes covered (if modified)
- [ ] No critical code paths untested

**Critical Issues** (FAIL if any found):
- ❌ Test coverage < 85%
- ❌ New code not covered by tests

### 3.4 Test Quality Review

**Manual Review**: Read test code

**Checklist**:
- [ ] Tests follow AAA pattern (Arrange, Act, Assert)
- [ ] Tests are isolated (don't depend on each other)
- [ ] Tests have descriptive names
- [ ] Tests cover happy path (valid providers)
- [ ] Tests cover error cases (invalid providers)
- [ ] Tests cover edge cases (default values)
- [ ] Mocks used appropriately

### Stage 3 Summary

**TDD Compliance Review**: [ ] PASS  [ ] FAIL

**Test Coverage**: ____%

**Critical Issues Found**: [List any]

---

## Stage 4: Security Review ⚠️ HIGH

### 4.1 Security Scan

**Commands to Run**:
```bash
cd backend
bandit -r app/ -ll
```

**Checklist**:
- [ ] No CRITICAL severity issues
- [ ] No HIGH severity issues

### 4.2 Input Validation

**Manual Review**: Check provider validation

**Checklist**:
- [ ] `tts_provider` column has CHECK constraint
- [ ] `TTS_PROVIDER` env var validated in settings.py
- [ ] Config value validated when read
- [ ] No SQL injection in provider queries (parameterized)

### 4.3 Authorization

**Checklist**:
- [ ] No new API endpoints exposed (N/A)
- [ ] Config modification requires admin access
- [ ] No authorization bypass

**High Issues** (should fix):
- 🟠 Missing input validation on provider values
- 🟠 Env var not validated

### Stage 4 Summary

**Security Review**: [ ] PASS  [ ] FAIL

**Issues Found**: [List any]

---

## Stage 5: Code Quality Review 📊 MEDIUM

### 5.1 Linting and Type Checking

**Commands to Run**:
```bash
cd backend
ruff check app/models/tts_job.py
ruff check app/services/audio_generation_service.py
ruff check app/services/podcast_service.py
mypy app/models/tts_job.py
mypy app/services/

cd ../tts_service
ruff check config/settings.py
ruff check db/queries.py
ruff check worker/segment_processor.py
```

**Checklist**:
- [ ] No ruff errors in modified files
- [ ] No mypy errors in modified files
- [ ] Type hints present on new functions

### 5.2 Code Structure

**Manual Review**:

**Checklist**:
- [ ] New code follows existing patterns
- [ ] No code duplication
- [ ] Clear naming conventions
- [ ] Proper separation of concerns

### 5.3 Documentation

**Checklist**:
- [ ] New functions have docstrings
- [ ] Docstrings follow Google style
- [ ] Complex logic has comments
- [ ] No TODO comments in production code

### Stage 5 Summary

**Code Quality Review**: [ ] PASS  [ ] ACCEPTABLE  [ ] NEEDS IMPROVEMENT

**Issues Found**: [List any]

---

## Stage 6: Performance Review 📊 MEDIUM

### 6.1 Index Efficiency

**Commands to Run**:
```bash
# Check index exists
psql -U podforger -c "\di idx_tts_jobs_provider_status_submitted"

# Explain query plan
psql -U podforger -c "
EXPLAIN ANALYZE
SELECT * FROM tts_jobs
WHERE tts_provider = 'vibevoice' AND status = 'pending'
ORDER BY submitted_at ASC
LIMIT 1;
"
```

**Checklist**:
- [ ] Index `idx_tts_jobs_provider_status_submitted` exists
- [ ] Query uses index (Index Scan, not Seq Scan)
- [ ] Query completes in < 100ms

### 6.2 Query Optimization

**Manual Review**: Check updated queries

**Checklist**:
- [ ] Worker poll query uses index
- [ ] No N+1 queries introduced
- [ ] JOIN is efficient (all indexed columns)

### Stage 6 Summary

**Performance Review**: [ ] GOOD  [ ] ACCEPTABLE  [ ] NEEDS OPTIMIZATION

**Issues Found**: [List any]

---

## Final Review Decision

### Review Summary

| Stage | Result |
|-------|--------|
| 1. Database Changes | [ ] PASS  [ ] FAIL |
| 2. API Alignment | [ ] N/A |
| 3. TDD Compliance | [ ] PASS  [ ] FAIL |
| 4. Security | [ ] PASS  [ ] FAIL |
| 5. Code Quality | [ ] PASS  [ ] ACCEPTABLE |
| 6. Performance | [ ] GOOD  [ ] ACCEPTABLE |

### Issues Found

**CRITICAL Issues** (must fix before merge):
1. [List any]

**HIGH Issues** (should fix before merge):
1. [List any]

**MEDIUM Issues** (can defer):
1. [List any]

**LOW Issues** (nice to have):
1. [List any]

---

### PASS/FAIL Decision

**Decision Criteria**:
- **PASS**: Zero CRITICAL + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**FINAL DECISION**: [ ] ✅ PASS  [ ] ❌ FAIL

**Justification**: [Explain why PASS or FAIL]

---

## Output

Generate code review report at: `docs/reports/F085-code-review-report.md`

The report must include:
- Review summary (all stages)
- Issues found (categorized by severity)
- PASS/FAIL decision with justification
- Verification commands used
- Test coverage percentage
- Next steps

---

## If Review FAILS

1. Launch **Fixer Agent** with this prompt file and code review report
2. Fixer Agent resolves CRITICAL and HIGH issues
3. Re-run this code review

## If Review PASSES

1. Code is ready for merge
2. Create PR with:
   - Summary of F085 changes
   - Link to design document
   - Test coverage results
3. Request human approval

---

**Code Review Prompt End**
