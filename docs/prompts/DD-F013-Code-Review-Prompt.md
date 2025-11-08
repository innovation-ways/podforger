# DD-F013: Service Layer Coverage - Code Review Prompt

## Task Overview

You are tasked with performing a comprehensive code review of the **Service Layer test coverage enhancement**. The AI developer has implemented ~240 unit tests across 18 service modules to bring coverage from 12-79% up to ≥80%.

**Design Document:** `/mnt/c/dev/podforger/docs/design/DD-F013-Services-Coverage-TDD.md`
**Implementation Prompt:** `/mnt/c/dev/podforger/docs/prompts/DD-F013-Implementation-Prompt.md`

---

## Review Scope

### Test Files to Review (18 files, ~240 tests)

```
tests/unit/services/
├── test_article_classification_service.py  (25 tests)
├── test_topic_discovery_service.py         (30 tests)
├── test_script_generation_service.py       (40 tests)
├── test_episode_workflow_service.py        (35 tests)
├── test_rss_processing_service.py          (25 tests)
├── test_audio_generation_service.py        (15 tests)
├── test_content_extraction_service.py      (10 tests)
├── test_llm_service.py                     (12 tests)
├── test_rss_feed_service.py                (8 tests)
├── test_segment_assembly_service.py        (10 tests)
├── test_caster_service.py                  (5 tests)
├── test_podcast_service.py                 (6 tests)
├── test_episode_state_service.py           (4 tests)
├── test_validation_service.py              (3 tests)
├── test_storage_service.py                 (4 tests)
├── test_notification_service.py            (2 tests)
├── test_metrics_service.py                 (3 tests)
└── test_cache_service.py                   (2 tests)
```

---

## Code Review Checklist

### 1. Coverage (CRITICAL)

**Verify EACH service ≥80%:**

```bash
pytest tests/unit/services/ --cov=app/services --cov-report=term-missing
```

**Expected (all ≥80%):**
```
app/services/article_classification_service.py    145    28   80.69%  ✅
app/services/topic_discovery_service.py           178    34   80.90%  ✅
app/services/script_generation_service.py         234    45   80.77%  ✅
... (all 18 services)
TOTAL                                            ~2000   360   82.00%  ✅
```

**If ANY service <80%:** REJECT

### 2. High Priority Services (12-50% → 80%+)

**Article Classification (25 tests)**
- [ ] Classification logic tested
- [ ] LLM integration mocked
- [ ] Database operations tested
- [ ] Batch classification tested
- [ ] Error handling tested

**Topic Discovery (30 tests)**
- [ ] Topic generation tested
- [ ] Clustering tested
- [ ] Deduplication tested
- [ ] LLM prompt construction tested
- [ ] Response parsing tested

**Script Generation (40 tests)**
- [ ] Intro/news/topic/outro segments tested
- [ ] Multi-caster dialogue tested
- [ ] Personality consistency tested
- [ ] Segment assembly tested
- [ ] Cost tracking tested

**Episode Workflow (35 tests)**
- [ ] State transitions tested (all valid transitions)
- [ ] Invalid transitions rejected
- [ ] Workflow orchestration tested
- [ ] Checkpoint recovery tested
- [ ] Parallel segment generation tested
- [ ] Retry logic tested

**RSS Processing (25 tests)**
- [ ] Feed fetching tested
- [ ] Content extraction tested
- [ ] Deduplication tested
- [ ] Parse errors handled

### 3. LLM Integration Testing

**For ALL LLM-using services:**
- [ ] LLM client properly mocked
- [ ] Realistic mock responses
- [ ] Prompt construction tested
- [ ] Response parsing tested
- [ ] Token usage tracked
- [ ] Cost calculation tested
- [ ] Timeout handling tested
- [ ] Retry on failure tested

**Anti-patterns to reject:**
- ❌ Real LLM calls in tests
- ❌ Hardcoded LLM responses
- ❌ Missing token usage tracking

### 4. Database Integration

**For ALL database-using services:**
- [ ] Test database used
- [ ] Transactions for cleanup
- [ ] No data pollution
- [ ] Connection pooling tested
- [ ] Query optimization tested

### 5. Async Testing

**Async Patterns:**
- [ ] `@pytest.mark.asyncio` on async tests
- [ ] Async/await used correctly
- [ ] AsyncMock for async operations
- [ ] No blocking calls
- [ ] Proper resource cleanup

### 6. Error Handling

**Error Scenarios for EACH service:**
- [ ] Invalid input handling
- [ ] Database errors
- [ ] External service failures
- [ ] Timeout errors
- [ ] Network errors
- [ ] Edge cases tested

### 7. Test Quality

**Code Standards:**
- [ ] Test names descriptive
- [ ] Docstrings present
- [ ] No TODO comments
- [ ] No skipped tests
- [ ] No print statements

**Test Independence:**
- [ ] No test interdependencies
- [ ] Database cleanup
- [ ] Mock reset
- [ ] Can run in parallel

---

## Review Process

### Step 1: Automated Checks (10 minutes)

```bash
# Run all service tests
pytest tests/unit/services/ -v

# Coverage for all services
pytest tests/unit/services/ --cov=app/services --cov-report=html

# Count tests
pytest tests/unit/services/ --collect-only | grep "test session"

# Check for issues
pytest tests/unit/services/ -v | grep "FAILED\|SKIPPED\|TODO"
```

### Step 2: Priority Service Review (30 minutes)

Review the 5 high-priority services in detail:
1. Article Classification
2. Topic Discovery
3. Script Generation
4. Episode Workflow
5. RSS Processing

### Step 3: Medium/Low Priority Review (20 minutes)

Spot-check remaining 13 services for quality.

### Step 4: LLM Integration Review (15 minutes)

Verify all LLM-using services properly mock LLM calls.

### Step 5: Generate Report (15 minutes)

---

## Rejection Criteria

- [ ] ANY service <80% coverage
- [ ] Overall service layer <82% coverage
- [ ] ANY tests failing
- [ ] Real LLM calls in tests
- [ ] Missing error handling tests
- [ ] <200 tests implemented (expected ~240)
- [ ] Database connection leaks
- [ ] Async resource leaks

---

## Report Template

```markdown
# DD-F013: Service Layer Coverage - Code Review Report

**Reviewer:** [Your Name/AI]
**Date:** [YYYY-MM-DD]

## Executive Summary

- **Total Tests:** [Number] / ~240 expected
- **Overall Coverage:** [X]% / 82% target
- **Services Reviewed:** 18
- **Status:** ✅ APPROVED / ⚠️ APPROVED WITH CHANGES / ❌ REJECTED

## Coverage Analysis

### Per-Service Coverage

| Service | Before | After | Target | Status |
|---------|--------|-------|--------|--------|
| article_classification | 12% | [X]% | 80% | [✅/❌] |
| topic_discovery | 15% | [X]% | 80% | [✅/❌] |
| script_generation | 18% | [X]% | 80% | [✅/❌] |
| ... | ... | ... | ... | ... |

**Overall:** [X]% (was 41.8% average)

### Services Below Target

[List any <80% with explanation]

## High Priority Services Review

### Article Classification Service
✅ PASS / ❌ FAIL
- LLM integration: [mocked properly?]
- Batch processing: [tested?]
- Error handling: [comprehensive?]

### Topic Discovery Service
✅ PASS / ❌ FAIL
[Comments]

### Script Generation Service
✅ PASS / ❌ FAIL
[Comments]

### Episode Workflow Service
✅ PASS / ❌ FAIL
- State transitions: [all tested?]
- Retry logic: [comprehensive?]

### RSS Processing Service
✅ PASS / ❌ FAIL
[Comments]

## LLM Integration Review

✅ PASS / ⚠️ NEEDS IMPROVEMENT / ❌ FAIL

**Services using LLM:**
- [ ] article_classification: [mock quality?]
- [ ] topic_discovery: [mock quality?]
- [ ] script_generation: [mock quality?]
- [ ] llm_service: [mock quality?]

**Token tracking:** [implemented?]
**Cost calculation:** [tested?]

## Database Integration Review

✅ PASS / ⚠️ NEEDS IMPROVEMENT / ❌ FAIL

- Transactions: [used for cleanup?]
- Connection leaks: [detected?]
- Test database: [used?]

## Async Testing Review

✅ PASS / ⚠️ NEEDS IMPROVEMENT / ❌ FAIL

- AsyncMock usage: [proper?]
- Resource cleanup: [comprehensive?]

## Detailed Findings

### High Priority (P0/P1)
[Critical issues requiring immediate fix]

### Medium Priority (P2)
[Issues that should be addressed]

### Low Priority (P3)
[Optional improvements]

## Recommendations

1. [Recommendation 1]
2. [Recommendation 2]
...

## Acceptance Decision

**DECISION:** ✅ APPROVED / ⚠️ APPROVED WITH MINOR CHANGES / ❌ REJECTED

**Rationale:** [Explain decision]

**Required Actions (if not fully approved):**
- [ ] [Action 1]
- [ ] [Action 2]

---

**Output:** `/mnt/c/dev/podforger/docs/reports/DD-F013-Code-Review-Report.md`
```

---

**Estimated Time:** 90 minutes
**Priority:** MEDIUM
