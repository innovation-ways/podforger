# DD-F011: TTS Worker - Code Review Prompt

## Task Overview

You are tasked with performing a comprehensive code review of the **TTS Worker test implementation**. The AI developer has implemented ~40 unit tests for the critical audio generation worker module.

**Design Document:** `/mnt/c/dev/podforger/docs/design/DD-F011-TTS-Worker-TDD.md`
**Implementation Prompt:** `/mnt/c/dev/podforger/docs/prompts/DD-F011-Implementation-Prompt.md`

---

## Review Scope

### Test File to Review
```
tests/unit/workers/test_tts_worker.py (40+ tests)
```

### Source File Being Tested
```
app/workers/tts_worker.py (181 lines) - Target: ≥80% coverage
```

---

## Code Review Checklist

### 1. Coverage (CRITICAL)

**Verify:**
- [ ] tts_worker.py: ≥80% line coverage

**Run:**
```bash
pytest tests/unit/workers/test_tts_worker.py --cov=app/workers/tts_worker --cov-report=term-missing
```

**Expected:**
```
app/workers/tts_worker.py    181    35   80.66%  ✅
```

**If <80%:** REJECT

### 2. Test Category Completeness

**Worker Initialization (5 tests)**
- [ ] Initialization with valid config
- [ ] Config validation
- [ ] Database connection
- [ ] TTS provider initialization
- [ ] Graceful shutdown

**Job Fetching (5 tests)**
- [ ] Fetch pending job
- [ ] Priority order (high priority first)
- [ ] Status update to "processing"
- [ ] Empty queue handling
- [ ] Concurrent worker safety

**TTS Generation (10 tests)**
- [ ] Successful audio generation
- [ ] Long text chunking
- [ ] Special character handling
- [ ] Invalid voice ID error
- [ ] Provider timeout handling
- [ ] Progress tracking
- [ ] Multiple segments
- [ ] Audio concatenation
- [ ] Quality settings
- [ ] Temporary file cleanup

**Audio Storage (8 tests)**
- [ ] Local storage
- [ ] S3 storage
- [ ] Storage failure handling
- [ ] Job metadata updates
- [ ] File existence validation
- [ ] Duplicate filename handling
- [ ] File permissions
- [ ] Content-type setting (S3)

**Quality Validation (6 tests)**
- [ ] Successful validation
- [ ] Minimum duration check
- [ ] Corrupted file detection
- [ ] Sample rate validation
- [ ] Bitrate validation
- [ ] Empty file detection

**Error Handling & Retries (6 tests)**
- [ ] Retry failed job
- [ ] Max retries exceeded
- [ ] Exponential backoff calculation
- [ ] Provider error handling
- [ ] Storage error handling
- [ ] Unexpected error handling

### 3. Mocking Strategy

**TTS Provider Mocking**
- [ ] VibeVoice provider properly mocked
- [ ] Mock responses realistic
- [ ] Error scenarios mocked

**Storage Mocking**
- [ ] S3 client mocked for S3 tests
- [ ] Local filesystem operations testable

**Database Mocking**
- [ ] Database operations use test database
- [ ] Transactions used for cleanup

### 4. Async Testing

**Async Patterns**
- [ ] `@pytest.mark.asyncio` on async tests
- [ ] Async/await used correctly
- [ ] AsyncMock used for async mocks

### 5. Error Scenarios

**Comprehensive Error Coverage**
- [ ] Invalid voice ID
- [ ] TTS timeout
- [ ] Storage failures
- [ ] Corrupted audio
- [ ] Network errors
- [ ] Max retries
- [ ] Empty queue

**Exponential Backoff**
- [ ] Backoff calculation tested
- [ ] Retry delay validated (2^retry_count)

### 6. Test Quality

**Code Standards**
- [ ] Test names descriptive
- [ ] Docstrings explain scenarios
- [ ] No TODO comments
- [ ] No skipped tests

**Test Independence**
- [ ] No test interdependencies
- [ ] Database cleanup
- [ ] Mock reset between tests

---

## Review Process

### Step 1: Automated Checks (5 minutes)

```bash
pytest tests/unit/workers/test_tts_worker.py -v
pytest tests/unit/workers/test_tts_worker.py --cov=app/workers/tts_worker --cov-report=html
pytest tests/unit/workers/test_tts_worker.py --collect-only
```

### Step 2: Category Completeness (15 minutes)

Verify all 6 test categories complete.

### Step 3: Critical Path Review (10 minutes)

1. Lifecycle tests (fetch → generate → validate → save)
2. Retry logic (exponential backoff)
3. Error handling paths

### Step 4: Generate Report (10 minutes)

---

## Rejection Criteria

- [ ] Coverage <80%
- [ ] ANY tests failing
- [ ] Missing worker lifecycle tests
- [ ] Missing retry logic tests
- [ ] Missing error handling tests
- [ ] <35 tests implemented
- [ ] Exponential backoff not validated

---

## Report Template

```markdown
# DD-F011: TTS Worker - Code Review Report

**Reviewer:** [Your Name/AI]
**Date:** [YYYY-MM-DD]

## Executive Summary

- **Total Tests:** [Number] / ~40 expected
- **Coverage:** [X]% / 80% target
- **Status:** ✅ APPROVED / ❌ REJECTED

## Test Category Coverage

| Category | Tests | Status |
|----------|-------|--------|
| Worker Init | 5 | ✅ |
| Job Fetching | 5 | ✅ |
| TTS Generation | 10 | ✅ |
| Audio Storage | 8 | ✅ |
| Quality Validation | 6 | ✅ |
| Error & Retry | 6 | ✅ |

## Critical Path Analysis

### Worker Lifecycle
✅ PASS / ❌ FAIL
[Comments]

### Retry Logic
✅ PASS / ❌ FAIL
[Comments: Exponential backoff validated?]

## Detailed Findings

[Issues found]

## Acceptance Decision

**DECISION:** ✅ APPROVED / ❌ REJECTED

---

**Output:** `/mnt/c/dev/podforger/docs/reports/DD-F011-Code-Review-Report.md`
```

---

**Estimated Time:** 40 minutes
**Priority:** HIGH
