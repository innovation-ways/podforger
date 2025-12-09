# F087 Chatterbox TTS - Code Review Prompt

**Feature ID**: F087
**Type**: Code Review
**Design Document**: `docs/design/DD-F087-Chatterbox-TTS.md`
**Implementation Report**: `docs/reports/F087-backend-implementation-report.md`

---

## Mission

You are an AI Code Reviewer Agent reviewing the F087 Chatterbox TTS implementation. Your task is to verify the implementation against the design document and PodForger quality standards.

## Review Scope

### Files to Review

#### tts_chatterbox/ (Standalone Service)

1. **Docker Configuration**
   - `Dockerfile`
   - `docker-compose.yml`
   - `.env.example`

2. **Core Services**
   - `src/chatterbox_service/core/chatterbox_client.py`
   - `src/chatterbox_service/core/script_parser.py`
   - `src/chatterbox_service/core/audio_processor.py`

3. **Worker Components**
   - `src/chatterbox_service/worker/job_worker.py`
   - `src/chatterbox_service/worker/job_processor.py`

4. **Configuration & API**
   - `src/chatterbox_service/config/settings.py`
   - `src/chatterbox_service/api/health.py`

5. **Database**
   - `src/chatterbox_service/db/database.py`

6. **Tests**
   - `tests/unit/test_*.py`
   - `tests/integration/test_*.py`

#### Backend Integration

1. `backend/app/services/tts_providers/chatterbox_provider.py`
2. `backend/app/services/tts_providers/factory.py` (modification)
3. `backend/app/services/tts_providers/__init__.py` (modification)
4. `backend/tests/unit/services/tts_providers/test_chatterbox_provider.py`

---

## Review Checklists

### 1. Design Compliance

| Requirement | Verified | Notes |
|-------------|----------|-------|
| Voice caching at startup | [ ] | Check ChatterboxClient.initialize() |
| Two-pass loudnorm at -16 LUFS | [ ] | Check AudioProcessor.normalize_two_pass() |
| "Speaker N:" script parsing | [ ] | Check ScriptParser.parse() |
| Job filtering by tts_provider='chatterbox' | [ ] | Check JobProcessor.poll_for_job() |
| Worker heartbeat (30s interval) | [ ] | Check JobWorker._heartbeat_loop() |
| Graceful shutdown handling | [ ] | Check signal handlers in JobWorker |
| Health endpoints (/health, /ready) | [ ] | Check health.py |

### 2. TDD Compliance

| Requirement | Verified | Notes |
|-------------|----------|-------|
| Tests exist for ScriptParser | [ ] | |
| Tests exist for AudioProcessor | [ ] | |
| Tests exist for ChatterboxClient | [ ] | |
| Tests exist for JobProcessor | [ ] | |
| Tests exist for ChatterboxProvider | [ ] | |
| Test coverage >= 80% | [ ] | Run pytest --cov |
| No skipped tests | [ ] | |
| All tests pass | [ ] | |

### 3. Docker Configuration

| Requirement | Verified | Notes |
|-------------|----------|-------|
| Base image: nvidia/cuda:12.8.0-devel-ubuntu22.04 | [ ] | |
| FFmpeg 7.x static build installed | [ ] | |
| PyTorch with CUDA 12.8 | [ ] | |
| Chatterbox TTS package installed | [ ] | |
| Health check with 120s start period | [ ] | |
| GPU runtime configured | [ ] | |
| Volume mounts for /voices and /output | [ ] | |

### 4. Code Quality

| Requirement | Verified | Notes |
|-------------|----------|-------|
| Type hints on all functions | [ ] | |
| Docstrings on public functions | [ ] | |
| No hardcoded paths | [ ] | |
| Environment variables for config | [ ] | |
| Async/await used correctly | [ ] | |
| No blocking calls in async functions | [ ] | asyncio.to_thread() for model calls |
| Error handling with specific exceptions | [ ] | |
| Logging at appropriate levels | [ ] | |

### 5. Security

| Requirement | Verified | Notes |
|-------------|----------|-------|
| No hardcoded secrets | [ ] | |
| Database credentials from env vars | [ ] | |
| No SQL injection vulnerabilities | [ ] | Parameterized queries |
| Path traversal prevention | [ ] | Check output file paths |
| Input validation | [ ] | Script parsing, voice files |

### 6. Performance

| Requirement | Verified | Notes |
|-------------|----------|-------|
| Voice caching reduces latency | [ ] | |
| Async database operations | [ ] | |
| Connection pooling | [ ] | |
| No N+1 queries | [ ] | |
| GPU memory cleanup on error | [ ] | torch.cuda.empty_cache() |

### 7. Backend Integration

| Requirement | Verified | Notes |
|-------------|----------|-------|
| ChatterboxProvider implements TTSProvider | [ ] | |
| Provider registered in factory._PROVIDERS | [ ] | |
| Provider exported in __init__.py | [ ] | |
| generate_audio raises TTSProviderError | [ ] | Job queue pattern |
| get_provider_info returns correct metadata | [ ] | |

---

## Severity Levels

### CRITICAL (Must Fix)

Auto-fail conditions:
- Security vulnerabilities (SQL injection, path traversal)
- Missing job filtering by tts_provider='chatterbox'
- No voice caching (performance critical)
- Tests failing or coverage < 80%
- Docker build fails
- Missing graceful shutdown

### HIGH (Should Fix)

- Missing error handling
- No logging for important operations
- Missing type hints on public APIs
- Hardcoded values that should be configurable
- Missing documentation

### MEDIUM (Recommended)

- Code style inconsistencies
- Suboptimal patterns
- Missing edge case tests
- Complex functions without docstrings

### LOW (Nice to Have)

- Variable naming improvements
- Additional comments
- Refactoring suggestions

---

## Review Process

### Step 1: File Inventory

List all files created/modified:

```bash
# New files in tts_chatterbox/
find tts_chatterbox -type f -name "*.py" | head -20

# Modified backend files
git diff --name-only HEAD~1 backend/
```

### Step 2: Test Verification

```bash
# Run tts_chatterbox tests
cd tts_chatterbox
pytest tests/ -v --cov=src --cov-report=term-missing

# Run backend tests
cd ../backend
pytest tests/unit/services/tts_providers/test_chatterbox_provider.py -v
```

### Step 3: Docker Build Check

```bash
cd tts_chatterbox
docker compose build
```

### Step 4: Lint Check

```bash
# tts_chatterbox
cd tts_chatterbox
ruff check src/

# backend
cd ../backend
ruff check app/services/tts_providers/chatterbox_provider.py
mypy app/services/tts_providers/chatterbox_provider.py
```

### Step 5: Design Compliance

Review each component against `docs/design/DD-F087-Chatterbox-TTS.md` Section 4.

### Step 6: Security Scan

```bash
cd tts_chatterbox
bandit -r src/

cd ../backend
bandit -r app/services/tts_providers/chatterbox_provider.py
```

---

## PASS/FAIL Criteria

### PASS Requirements

- ZERO CRITICAL issues
- ZERO HIGH issues (or all documented with justification)
- All tests pass
- Coverage >= 80%
- Docker builds successfully
- Lint passes

### FAIL Conditions

- Any CRITICAL issue
- Any unresolved HIGH issue
- Test failures
- Coverage < 80%
- Docker build failure
- Missing required components from design

---

## Review Report Template

Create `docs/reports/F087-code-review-report.md`:

```markdown
# F087 Chatterbox TTS - Code Review Report

**Feature ID**: F087
**Review Date**: YYYY-MM-DD
**Reviewer**: [Agent Name]
**Implementation Report**: docs/reports/F087-backend-implementation-report.md

---

## Review Summary

| Category | Status |
|----------|--------|
| Design Compliance | PASS/FAIL |
| TDD Compliance | PASS/FAIL |
| Docker Configuration | PASS/FAIL |
| Code Quality | PASS/FAIL |
| Security | PASS/FAIL |
| Performance | PASS/FAIL |
| Backend Integration | PASS/FAIL |

**Overall Result**: PASS / FAIL

---

## Test Results

| Test Suite | Tests | Passed | Failed | Coverage |
|------------|-------|--------|--------|----------|
| tts_chatterbox/unit | X | X | 0 | XX% |
| tts_chatterbox/integration | X | X | 0 | XX% |
| backend/chatterbox_provider | X | X | 0 | XX% |

---

## Issues Found

### CRITICAL Issues

[List or "None found"]

### HIGH Issues

[List or "None found"]

### MEDIUM Issues

[List or "None found"]

### LOW Issues

[List or "None found"]

---

## Checklist Verification

### Design Compliance

- [x/] Voice caching at startup: [VERIFIED/ISSUE: ...]
- [x/] Two-pass loudnorm normalization: [VERIFIED/ISSUE: ...]
- [x/] Script parsing "Speaker N:" format: [VERIFIED/ISSUE: ...]
- [x/] Job filtering by tts_provider: [VERIFIED/ISSUE: ...]
- [x/] Worker heartbeat: [VERIFIED/ISSUE: ...]
- [x/] Graceful shutdown: [VERIFIED/ISSUE: ...]
- [x/] Health endpoints: [VERIFIED/ISSUE: ...]

### TDD Compliance

- [x/] All tests pass: [VERIFIED/ISSUE: ...]
- [x/] Coverage >= 80%: [XX% - VERIFIED/ISSUE: ...]
- [x/] No skipped tests: [VERIFIED/ISSUE: ...]

### Docker Configuration

- [x/] Correct base image: [VERIFIED/ISSUE: ...]
- [x/] FFmpeg 7.x installed: [VERIFIED/ISSUE: ...]
- [x/] Health check configured: [VERIFIED/ISSUE: ...]
- [x/] Build successful: [VERIFIED/ISSUE: ...]

### Security

- [x/] No hardcoded secrets: [VERIFIED/ISSUE: ...]
- [x/] Parameterized queries: [VERIFIED/ISSUE: ...]
- [x/] Input validation: [VERIFIED/ISSUE: ...]

---

## Recommendations

[List any recommendations for future improvements]

---

## Conclusion

[Final assessment and decision]

**Decision**: PASS / FAIL

[If FAIL, list required fixes before re-review]
```

---

**End of Review Prompt**
