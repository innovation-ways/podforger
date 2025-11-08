# DD-F013: Service Layer Coverage - Implementation Prompt

## Task Overview

You are tasked with enhancing test coverage for **18 service layer modules** currently below the 80% coverage target. This is a **MEDIUM** priority task that will improve overall project coverage from **65% to 82%** (+17%).

**Design Document:** `/mnt/c/dev/podforger/docs/design/DD-F013-Services-Coverage-TDD.md`

---

## Task Scope

### Files Requiring Coverage Enhancement (18 files, ~2000 lines)

#### High Priority (12-50% coverage)
1. `app/services/article_classification_service.py` (145 lines, 12% → 80%, ~25 tests)
2. `app/services/topic_discovery_service.py` (178 lines, 15% → 80%, ~30 tests)
3. `app/services/script_generation_service.py` (234 lines, 18% → 80%, ~40 tests)
4. `app/services/episode_workflow_service.py` (189 lines, 22% → 80%, ~35 tests)
5. `app/services/rss_processing_service.py` (156 lines, 28% → 80%, ~25 tests)

#### Medium Priority (50-70% coverage)
6. `app/services/audio_generation_service.py` (123 lines, 52% → 80%, ~15 tests)
7. `app/services/content_extraction_service.py` (98 lines, 55% → 80%, ~10 tests)
8. `app/services/llm_service.py` (134 lines, 58% → 80%, ~12 tests)
9. `app/services/rss_feed_service.py` (87 lines, 62% → 80%, ~8 tests)
10. `app/services/segment_assembly_service.py` (112 lines, 65% → 80%, ~10 tests)

#### Lower Priority (70-79% coverage)
11. `app/services/caster_service.py` (67 lines, 72% → 80%, ~5 tests)
12. `app/services/podcast_service.py` (89 lines, 74% → 80%, ~6 tests)
13. `app/services/episode_state_service.py` (78 lines, 75% → 80%, ~4 tests)
14. `app/services/validation_service.py` (54 lines, 76% → 80%, ~3 tests)
15. `app/services/storage_service.py` (91 lines, 77% → 80%, ~4 tests)
16. `app/services/notification_service.py` (45 lines, 78% → 80%, ~2 tests)
17. `app/services/metrics_service.py` (62 lines, 78% → 80%, ~3 tests)
18. `app/services/cache_service.py` (58 lines, 79% → 80%, ~2 tests)

### Test Files to Create/Enhance (~240 unit tests total)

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

## CRITICAL REQUIREMENTS

### ⚠️ COMPLETION MANDATE

**YOU MUST COMPLETE ALL TASKS BEFORE STOPPING**

This is not optional. You are required to:
1. ✅ Create/enhance ALL 18 test files
2. ✅ Write ALL ~240 unit tests
3. ✅ Test all service business logic paths
4. ✅ Test all LLM integrations (with mocking)
5. ✅ Test all database operations
6. ✅ Test all error handling paths
7. ✅ Achieve ≥80% coverage for EACH of the 18 service files
8. ✅ Ensure ALL tests pass
9. ✅ Verify overall service layer coverage ≥82%

**DO NOT:**
- ❌ Stop after enhancing only some services
- ❌ Skip edge case tests
- ❌ Leave TODO comments in test code
- ❌ Skip async/await testing patterns
- ❌ Mark task complete until ALL acceptance criteria are met

---

## Implementation Phases

### Phase 1: High Priority Services (Week 1-2)

**Article Classification Service (25 tests)**
- Classification logic (10 tests)
- LLM integration (8 tests)
- Database integration (7 tests)

**Topic Discovery Service (30 tests)**
- Topic generation (12 tests)
- LLM integration (10 tests)
- Database integration (8 tests)

**Script Generation Service (40 tests)**
- Script generation (15 tests)
- Multi-caster dialogue (10 tests)
- Segment assembly (8 tests)
- Cost tracking (7 tests)

**Episode Workflow Service (35 tests)**
- State transitions (12 tests)
- Workflow orchestration (15 tests)
- Error handling (8 tests)

**RSS Processing Service (25 tests)**
- Feed fetching (10 tests)
- Content extraction (8 tests)
- Database integration (7 tests)

### Phase 2: Medium Priority Services (Week 3)

**Audio Generation Service (15 tests)**
**Content Extraction Service (10 tests)**
**LLM Service (12 tests)**
**RSS Feed Service (8 tests)**
**Segment Assembly Service (10 tests)**

### Phase 3: Lower Priority Services (Week 4)

**Remaining 8 services (39 tests total)**

### Phase 4: Integration & Refinement (Week 5)

- Cross-service integration tests
- Performance optimization
- Final coverage verification

---

## Test Pattern Example (Article Classification)

```python
# tests/unit/services/test_article_classification_service.py

import pytest
from unittest.mock import Mock, AsyncMock
from app.services.article_classification_service import ArticleClassificationService

class TestArticleClassification:
    """Unit tests for article classification service"""

    @pytest.mark.asyncio
    async def test_classify_article_relevant():
        """Test classifying a relevant article."""
        article = {
            "id": 1,
            "title": "AI Breakthrough",
            "content": "Researchers announce new neural network...",
        }
        podcast_keywords = ["AI", "technology", "machine learning"]

        # Mock LLM client
        llm_client = AsyncMock()
        llm_client.generate.return_value = {
            "response": '{"is_relevant": true, "confidence": 0.85, "reason": "Matches keywords"}',
            "prompt_eval_count": 100,
            "eval_count": 50,
        }

        service = ArticleClassificationService(llm_client)
        result = await service.classify_article(article, podcast_keywords)

        assert result["is_relevant"] is True
        assert result["confidence"] >= 0.7
        assert "reason" in result
        llm_client.generate.assert_called_once()

    @pytest.mark.asyncio
    async def test_classify_article_llm_error():
        """Test handling LLM generation errors."""
        article = {"id": 1, "title": "Test", "content": "Content"}

        llm_client = AsyncMock()
        llm_client.generate.side_effect = Exception("LLM API error")

        service = ArticleClassificationService(llm_client)

        with pytest.raises(Exception, match="LLM API error"):
            await service.classify_article(article, ["tech"])

    # ... 23 more tests for complete coverage
```

---

## Acceptance Criteria (MUST ALL BE TRUE)

### Per-Service Requirements (All 18 services)
- [ ] ≥80% line coverage for EACH service file
- [ ] ≥75% branch coverage
- [ ] All public methods tested
- [ ] Error handling tested (exceptions, edge cases)
- [ ] LLM integration tested (mocked responses)
- [ ] Database operations tested (with test database)
- [ ] Async/await patterns tested correctly
- [ ] Cost tracking tested (for LLM-using services)

### Module-Wide Requirements
- [ ] ALL 18 test files created/enhanced
- [ ] ~240 unit tests implemented
- [ ] Overall service layer coverage: ≥82%
- [ ] ZERO failing tests
- [ ] All tests pass in CI/CD pipeline
- [ ] Test execution time: <3 minutes
- [ ] No database connection leaks
- [ ] All async resources properly cleaned up
- [ ] Mocks properly reset between tests

---

## Verification Commands

```bash
# Run all service tests
pytest tests/unit/services/ -v

# Check coverage for all services
pytest tests/unit/services/ --cov=app/services --cov-report=term-missing

# Expected output (all ≥80%):
# app/services/article_classification_service.py    145    28   80.69%
# app/services/topic_discovery_service.py           178    34   80.90%
# app/services/script_generation_service.py         234    45   80.77%
# ... (all 18 services)
# TOTAL                                            ~2000   360   82.00%

# Verify all tests pass
pytest tests/unit/services/ --tb=short
```

---

## References

- **Design Document:** `docs/design/DD-F013-Services-Coverage-TDD.md` (MUST READ)
- **Source Code:** `backend/app/services/*.py`
- **Architecture:** `docs/architecture.md`
- **Testing Guide:** `docs/testing-guide.md`

---

## Success Criteria

**Task is ONLY complete when:**
1. ✅ All 18 test files created/enhanced
2. ✅ ~240 unit tests implemented
3. ✅ Coverage ≥80% for EACH service file
4. ✅ Overall service layer coverage ≥82%
5. ✅ ALL tests pass
6. ✅ No failing tests
7. ✅ All async operations tested properly

**DO NOT mark this task as complete until ALL criteria above are met.**

---

**Estimated Time:** 5 weeks (phased implementation)
**Priority:** MEDIUM
**Impact:** 65% → 82% overall coverage (+17%)
