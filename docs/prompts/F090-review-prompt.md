# F090 Code Review Prompt

**Feature**: F090 - TTS Architecture Refactoring
**Design Document**: `docs/design/DD-F090-TTS-Architecture-Refactor.md`

---

## Review Scope

This review covers all phases of F090:
- **Phase 1**: `tts_common/` shared package
- **Phase 2**: `tts_vibevoice/` standalone service
- **Phase 3**: Backend direct DB insertion refactor
- **Phase 4**: Docker configuration updates
- **Phase 5**: Chatterbox update to use tts_common

---

## Review Checklist

### Architecture & Design Compliance

- [ ] **Symmetric architecture achieved**: Both VibeVoice and Chatterbox use same pattern
- [ ] **tts_common correctly shared**: Both services import from tts_common
- [ ] **No code duplication**: Common code extracted to tts_common
- [ ] **Design document followed**: Implementation matches DD-F090 specifications

### Phase 1: tts_common Package

**Files to Review**:
- `tts_common/pyproject.toml`
- `tts_common/src/tts_common/db/database.py`
- `tts_common/src/tts_common/worker/base_processor.py`
- `tts_common/src/tts_common/worker/base_worker.py`
- `tts_common/src/tts_common/api/health.py`
- `tts_common/src/tts_common/models/job.py`

**Review Criteria**:
- [ ] asyncpg connection pooling implemented correctly
- [ ] `FOR UPDATE SKIP LOCKED` pattern in base_processor
- [ ] Abstract methods require `PROVIDER_NAME`
- [ ] Health endpoint factory is flexible
- [ ] TTSJob dataclass has all required fields
- [ ] Tests achieve ≥85% coverage

### Phase 2: tts_vibevoice Service

**Files to Review**:
- `tts_vibevoice/pyproject.toml`
- `tts_vibevoice/Dockerfile`
- `tts_vibevoice/src/vibevoice_service/main.py`
- `tts_vibevoice/src/vibevoice_service/config/settings.py`
- `tts_vibevoice/src/vibevoice_service/core/vibevoice_client.py`
- `tts_vibevoice/src/vibevoice_service/worker/job_processor.py`
- `tts_vibevoice/src/vibevoice_service/worker/job_worker.py`

**Review Criteria**:
- [ ] Extends BaseJobProcessor correctly
- [ ] `PROVIDER_NAME = "vibevoice"` set
- [ ] VibeVoice model loading matches original
- [ ] Flash Attention detection present
- [ ] Health endpoints respond correctly
- [ ] Tests achieve ≥85% coverage

### Phase 3: Backend Refactor

**Files to Review**:
- `backend/app/services/vibevoice_client.py`
- `backend/app/services/tts_providers/vibevoice_provider.py`
- `backend/tests/unit/services/test_vibevoice_client.py`

**Review Criteria**:
- [ ] HTTP calls completely removed
- [ ] Direct SQL INSERT into tts_jobs
- [ ] `tts_provider = 'vibevoice'` set in INSERT
- [ ] Method signatures updated with `db` parameter
- [ ] Provider stub matches chatterbox_provider pattern
- [ ] No httpx imports remaining
- [ ] Tests achieve ≥85% coverage

### Phase 4: Docker Configuration

**Files to Review**:
- `docker-compose.dev.yml`
- `docker-compose.yml` (if exists)

**Review Criteria**:
- [ ] `tts-api` service completely removed
- [ ] `tts-vibevoice` service added correctly
- [ ] `AUDIO_API_URL` removed from all services
- [ ] Backend doesn't depend on tts-api
- [ ] Port mappings don't conflict (8001 chatterbox, 8002 vibevoice)
- [ ] Volume mounts correct for models and voices
- [ ] Health check endpoints configured

### Phase 5: Chatterbox Update

**Files to Review**:
- `tts_chatterbox/pyproject.toml`
- `tts_chatterbox/Dockerfile`
- `tts_chatterbox/src/chatterbox_service/worker/job_processor.py`
- `tts_chatterbox/src/chatterbox_service/worker/job_worker.py`
- `tts_chatterbox/src/chatterbox_service/api/health.py`

**Review Criteria**:
- [ ] tts_common dependency added
- [ ] Local database.py removed
- [ ] Imports from tts_common correct
- [ ] ChatterboxJobProcessor extends BaseJobProcessor
- [ ] ChatterboxJobWorker extends BaseJobWorker
- [ ] `PROVIDER_NAME = "chatterbox"` set
- [ ] Tests achieve ≥85% coverage

---

## Code Quality Standards

### Python Standards

- [ ] Type hints on all public functions
- [ ] Docstrings for classes and public methods
- [ ] No TODO comments (create issues instead)
- [ ] No hardcoded values (use settings)
- [ ] Async/await used correctly
- [ ] Proper error handling (no bare except)

### Testing Standards

- [ ] TDD followed (tests written first)
- [ ] Unit tests mock external dependencies
- [ ] Integration tests use real database
- [ ] Coverage ≥85% for all packages
- [ ] Test names describe expected behavior

### Linting & Type Checking

```bash
# Run for each package
ruff check <package>/
mypy <package>/
```

- [ ] No ruff errors
- [ ] No mypy errors

---

## Security Review

### Database Security

- [ ] SQL injection prevention (parameterized queries)
- [ ] Connection URLs sanitized in logs
- [ ] No credentials in code (use environment variables)

### Job Security

- [ ] `FOR UPDATE SKIP LOCKED` prevents race conditions
- [ ] Job ownership tracked (worker_id)
- [ ] Failed jobs don't leak sensitive data

---

## Performance Review

### Database Operations

- [ ] Connection pooling configured
- [ ] Transactions used appropriately
- [ ] Indexes utilized (tts_provider, status columns)

### GPU Operations

- [ ] Model loaded once at startup
- [ ] Voice samples cached
- [ ] GPU memory cleaned on shutdown

---

## Integration Validation

### End-to-End Flow

Test the complete flow:

```bash
# 1. Insert test job
psql -c "INSERT INTO tts_jobs (segment_id, script_text, voice_files, num_speakers, tts_provider, status)
         VALUES (99999, 'Speaker 0: Test', '[\"test.wav\"]', 1, 'vibevoice', 'pending')"

# 2. Verify worker picks it up (check logs)
docker-compose logs -f tts-vibevoice

# 3. Verify job completed
psql -c "SELECT status, audio_file_path FROM tts_jobs WHERE segment_id = 99999"
```

### Health Endpoints

```bash
# VibeVoice
curl http://localhost:8002/api/health
curl http://localhost:8002/api/ready

# Chatterbox
curl http://localhost:8001/api/health
curl http://localhost:8001/api/ready
```

---

## Common Issues to Check

### 1. Import Errors

```python
# Wrong: old local import
from chatterbox_service.db.database import Database

# Right: shared import
from tts_common.db import Database
```

### 2. Missing Provider Filter

```python
# Wrong: no provider filter
WHERE status = 'pending'

# Right: with provider filter
WHERE status = 'pending' AND tts_provider = $1
```

### 3. Hardcoded Provider Name

```python
# Wrong: hardcoded in SQL
WHERE tts_provider = 'vibevoice'

# Right: use class constant
WHERE tts_provider = $1
# ...with PROVIDER_NAME class attribute
```

### 4. Missing Commit

```python
# Wrong: no commit after insert
await db.execute("INSERT ...")

# Right: commit the transaction
await db.execute("INSERT ...")
await db.commit()
```

---

## Review Output

After reviewing, create report at: `docs/reports/F090-code-review-report.md`

Include:
- Overall assessment (APPROVED / CHANGES REQUIRED)
- Issues found (categorized by severity)
- Recommendations
- Test coverage summary per package
- Any blockers for merge

### Issue Severity

- **CRITICAL**: Must fix before merge (security, data loss, breaking changes)
- **MAJOR**: Should fix before merge (bugs, missing tests)
- **MINOR**: Can fix in follow-up (style, optimization)
- **NOTE**: Suggestions for future improvement

---

## Review Commands

```bash
# Clone and setup
git checkout feature/F090-tts-architecture-refactor

# Run all tests
cd tts_common && pytest tests/ --cov
cd ../tts_vibevoice && pytest tests/ --cov
cd ../tts_chatterbox && pytest tests/ --cov
cd ../backend && pytest tests/unit/services/test_vibevoice_client.py --cov

# Lint all packages
ruff check tts_common/ tts_vibevoice/ tts_chatterbox/
ruff check backend/app/services/vibevoice_client.py
ruff check backend/app/services/tts_providers/vibevoice_provider.py

# Type check
mypy tts_common/ tts_vibevoice/ tts_chatterbox/

# Docker validation
docker-compose -f docker-compose.dev.yml config
docker-compose -f docker-compose.dev.yml build tts-vibevoice
```

---

**Document End**
