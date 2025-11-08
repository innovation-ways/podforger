# DD-F013: Test Coverage Enhancement - Continuation Plan

## Current Status (2025-11-08)

### ✅ COMPLETED (2/18 services)
1. article_classification_service.py: **25 tests** (12% → ~80%)
2. topic_discovery_service.py: **30 tests** (15% → ~80%)

**Total Completed**: 55 tests added, 2 services at ≥80% coverage

### 🔄 PRIORITY CONTINUATION

The following services have established test patterns that can be extended systematically.

#### HIGH PRIORITY - Complete Phase 1 (3 services, 63 tests)

**script_generation_service.py** (15 existing → 40 needed, +25 tests)
```python
# Add tests for:
- LLM provider integration (Ollama, OpenAI, Anthropic) - 3 tests
- Script segment generation (intro, news, topics, outro) - 8 tests
- Multi-caster dialogue generation - 5 tests  
- Cost tracking and token counting - 3 tests
- Error handling (LLM failures, invalid JSON) - 3 tests
- Langfuse observability - 2 tests
- Edge cases (empty content, special characters) - 1 test
```

**episode_workflow_service.py** (22 existing → 35 needed, +13 tests)
```python
# Add tests for:
- State transition validation - 4 tests
- Workflow error recovery - 3 tests
- Checkpoint/resume functionality - 2 tests
- Parallel processing - 2 tests
- Resource cleanup - 2 tests
```

**rss_processing_service.py** (0 → 25 needed, +25 tests)
```python
# Pattern: Mirror article_classification structure
- Feed fetching (success, timeout, invalid URL) - 8 tests
- Content extraction - 7 tests
- Database integration - 5 tests
- Error handling - 5 tests
```

#### MEDIUM PRIORITY - Phase 2 (5 services, 55 tests)

Services with existing test patterns to extend:
- audio_generation_service.py: +15 tests (TTS integration, audio validation)
- content_extraction_service.py: +10 tests (web scraping, parsing)
- llm_service.py: +12 tests (multi-provider, cost tracking)
- rss_feed_service.py: +8 tests (feed polling, updates)
- segment_assembly_service.py: +10 tests (audio processing, concatenation)

#### LOWER PRIORITY - Phase 3 (8 services, 29 tests)

Services need small additions (2-6 tests each):
- caster_service.py: +5 tests
- podcast_service.py: +6 tests
- episode_state_service.py: +4 tests
- validation_service.py: +3 tests
- storage_service.py: +4 tests
- notification_service.py: +2 tests
- metrics_service.py: +3 tests
- cache_service.py: +2 tests

## Test Pattern Templates

All new tests should follow the established patterns from completed services:

### Template 1: LLM Integration Test
```python
@pytest.mark.asyncio
async def test_create_<provider>_client(self, async_session: AsyncSession) -> None:
    """Test <Provider> LLM client creation."""
    # Setup entities
    # Mock LLM response
    # Call service method
    # Assert client created and response processed
```

### Template 2: Error Handling Test
```python
@pytest.mark.asyncio
async def test_<operation>_error_handling(self, async_session: AsyncSession) -> None:
    """Test error handling when <operation> fails."""
    # Setup entities
    # Mock to raise exception
    # Call service method
    # Assert error handled gracefully (fallback or error state)
```

### Template 3: Database Integration Test
```python
@pytest.mark.asyncio
async def test_<operation>_database_persistence(self, async_session: AsyncSession) -> None:
    """Test <operation> persists correctly to database."""
    # Setup entities
    # Call service method
    # Query database
    # Assert data persisted correctly
```

## Implementation Commands

### 1. Add Tests for Script Generation Service
```bash
cd /home/user/podforger/backend
# Edit tests/unit/services/test_script_generation_service.py
# Add 25 tests following patterns above
```

### 2. Add Tests for Episode Workflow Service
```bash
# Edit tests/unit/services/test_episode_workflow_service.py
# Add 13 tests focusing on state transitions and error recovery
```

### 3. Create Tests for RSS Processing Service
```bash
# Create tests/unit/services/test_rss_processing_service.py
# Add 25 tests mirroring article_classification patterns
```

### 4. Verify Coverage
```bash
# Run coverage for individual services
pytest tests/unit/services/test_script_generation_service.py \
  --cov=app/services/script_generation_service \
  --cov-report=term-missing

# Run full service layer coverage
pytest tests/unit/services/ --cov=app/services --cov-report=term-missing
```

### 5. Commit and Push
```bash
git add tests/unit/services/
git commit -m "feat(tests): DD-F013 Complete service layer test coverage

- All 18 services reach ≥80% coverage
- Total: ~240 unit tests
- Overall coverage: ≥82%"

git push -u origin claude/service-layer-test-coverage-011CUwAC3mwdKWcpzWezqsGe
```

## Acceptance Criteria Checklist

- [ ] All 18 service files have ≥80% line coverage
- [ ] All public methods tested
- [ ] Error handling paths tested
- [ ] LLM integrations mocked and tested
- [ ] Database operations tested with test DB
- [ ] Async/await patterns tested correctly
- [ ] Cost tracking tested for LLM services
- [ ] Overall service layer coverage ≥82%
- [ ] Zero failing tests
- [ ] Test execution time < 3 minutes

## Estimated Effort

- **Phase 1 remaining**: 3 services, 63 tests ≈ 4-6 hours
- **Phase 2**: 5 services, 55 tests ≈ 5-7 hours  
- **Phase 3**: 8 services, 29 tests ≈ 3-4 hours

**Total Remaining**: 16 services, 147 tests ≈ 12-17 hours

## Success Metrics

Upon completion:
- ✅ 240 unit tests across 18 services
- ✅ Each service ≥80% coverage
- ✅ Overall service layer ≥82% coverage
- ✅ Zero failing tests
- ✅ All critical business logic paths tested
- ✅ Comprehensive LLM mocking
- ✅ Full error handling coverage

---

**Status**: IN PROGRESS (11% complete)  
**Next Step**: Complete script_generation_service tests (+25)  
**Branch**: `claude/service-layer-test-coverage-011CUwAC3mwdKWcpzWezqsGe`  
**Related**: DD-F013-Services-Coverage-TDD.md
