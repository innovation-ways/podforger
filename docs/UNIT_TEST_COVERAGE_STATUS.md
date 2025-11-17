# Unit Test Coverage Status

**Last Updated**: 2025-11-15
**Current Overall Coverage**: 29.33%
**Target Coverage**: 80%+
**Gap**: 50.67% coverage needed

## Current Status: 368/368 Tests Passing ✅

All existing unit tests are passing. The coverage gap is due to missing tests for many services.

## Services Requiring Unit Tests (40+ services)

### Priority 1: Core Services (0% Coverage) - 16 Services

| Service | Lines | Coverage | Status | Test File Needed |
|---------|-------|----------|--------|------------------|
| `episode_state_service.py` | 29 | 0% | ❌ Not Started | `test_episode_state_service.py` |
| `episode_workflow_service.py` | 147 | 0% | ❌ Not Started | `test_episode_workflow_service.py` |
| `segment_service.py` | 27 | 0% | ❌ Not Started | `test_segment_service.py` |
| `script_generation_service.py` | 149 | 0% | ❌ Not Started | `test_script_generation_service.py` |
| `topic_discovery_service.py` | 114 | 0% | ❌ Not Started | `test_topic_discovery_service.py` |
| `podcast_service.py` | 225 | 0% | ❌ Not Started | `test_podcast_service.py` |
| `public_podcast_service.py` | 61 | 0% | ❌ Not Started | `test_public_podcast_service.py` |
| `user_podcast_service.py` | 150 | 0% | ❌ Not Started | `test_user_podcast_service.py` |
| `user_profile_service.py` | 162 | 0% | ❌ Not Started | `test_user_profile_service.py` |
| `rss_source_service.py` | 84 | 0% | ❌ Not Started | `test_rss_source_service.py` |
| `llm_config_service.py` | 149 | 0% | ❌ Not Started | `test_llm_config_service.py` |
| `tts_providers/base.py` | 41 | 0% | ❌ Not Started | `tts_providers/test_base_provider.py` |
| `tts_providers/factory.py` | 49 | 0% | ❌ Not Started | `tts_providers/test_factory.py` |
| `tts_providers/vibevoice_provider.py` | 80 | 0% | ❌ Not Started | `tts_providers/test_vibevoice_provider.py` |
| `tts_validator.py` | 55 | 0% | ❌ Not Started | `test_tts_validator.py` |
| **TOTAL Priority 1** | **1,522** | **0%** | **16 services** | **~1,200 test LOC** |

### Priority 2: Low Coverage Services (<50%) - 5 Services

| Service | Lines | Coverage | Status | Test File |
|---------|-------|----------|--------|-----------|
| `fetch_job_service.py` | 86 | 18.60% | ⚠️ Incomplete | `test_fetch_job_service.py` (exists) |
| `classification_job_service.py` | 53 | 18.87% | ⚠️ Incomplete | `test_classification_job_service.py` (exists) |
| `local_audio_storage_service.py` | 81 | 19.75% | ⚠️ Incomplete | `test_local_audio_storage_service.py` (exists) |
| `prompt_template_service.py` | 52 | 23.08% | ⚠️ Incomplete | `test_prompt_template_service.py` (exists) |
| `storage_factory.py` | 15 | 46.67% | ⚠️ Incomplete | `test_storage_factory.py` (exists) |
| **TOTAL Priority 2** | **287** | **~25%** | **5 services** | **~300 test LOC** |

### Services with Good Coverage (>80%) - Keep Maintaining ✅

| Service | Lines | Coverage | Status |
|---------|-------|----------|--------|
| `content_extractor.py` | 153 | 100% | ✅ Complete |
| `article_selection_service.py` | 298 | 88.26% | ✅ Good |
| `episode_state_machine.py` | 48 | 95.83% | ✅ Good |
| `task_executor.py` | 100 | 87.00% | ✅ Good |
| `task_scheduler.py` | 173 | 94.22% | ✅ Good |
| `security/url_validator.py` | 49 | 89.80% | ✅ Good |
| `voice_file_service.py` | 56 | 94.64% | ✅ Good |

## Coverage Breakdown by Module

```
Module                          Lines    Coverage    Gap to 80%
─────────────────────────────────────────────────────────────
Episode Management               203      ~30%       +50%
Content Generation               263       0%        +80%
Podcast Management               436       0%        +80%
User Services                    162       0%        +80%
RSS & Content                    147      ~40%       +40%
LLM Configuration               149       0%        +80%
TTS Services                     225       0%        +80%
Storage Services                  96      ~25%       +55%
Job Services                     139      ~19%       +61%
Template Services                 52      23%        +57%
─────────────────────────────────────────────────────────────
TOTAL                          1,872      ~10%       +70%
```

## Quick Start Guide

### For AI Agent Working on Tests

1. **Read the comprehensive prompt**:
   ```bash
   cat docs/prompts/UNIT_TEST_IMPLEMENTATION_PROMPT.md
   ```

2. **Pick a service from Priority 1** (start with smallest):
   - `segment_service.py` (27 lines) - EASIEST
   - `episode_state_service.py` (29 lines)
   - `public_podcast_service.py` (61 lines)

3. **Create test file**:
   ```bash
   touch backend/tests/unit/services/test_segment_service.py
   ```

4. **Run tests with coverage**:
   ```bash
   cd backend
   pytest tests/unit/services/test_segment_service.py \
     --cov=app/services/segment_service \
     --cov-report=term-missing
   ```

5. **Verify 80%+ coverage achieved**

6. **Move to next service**

### Recommended Implementation Order

#### Week 1: Small Services (Build Confidence)
1. `segment_service.py` (27 lines) - 1 hour
2. `episode_state_service.py` (29 lines) - 1 hour
3. `storage_factory.py` (15 lines) - Complete to 80% - 0.5 hours
4. `tts_validator.py` (55 lines) - 2 hours
5. `public_podcast_service.py` (61 lines) - 2 hours

**Week 1 Total**: 6-7 hours, 5 services, ~187 lines covered

#### Week 2: Medium Services (Core Functionality)
6. `rss_source_service.py` (84 lines) - 3 hours
7. `topic_discovery_service.py` (114 lines) - 4 hours
8. `episode_workflow_service.py` (147 lines) - 5 hours
9. `script_generation_service.py` (149 lines) - 5 hours
10. `llm_config_service.py` (149 lines) - 4 hours

**Week 2 Total**: 21 hours, 5 services, ~643 lines covered

#### Week 3: Large Services (Complex Logic)
11. `user_podcast_service.py` (150 lines) - 5 hours
12. `user_profile_service.py` (162 lines) - 5 hours
13. `podcast_service.py` (225 lines) - 8 hours

**Week 3 Total**: 18 hours, 3 services, ~537 lines covered

#### Week 4: TTS & Remaining Services
14. `tts_providers/base.py` (41 lines) - 2 hours
15. `tts_providers/factory.py` (49 lines) - 2 hours
16. `tts_providers/vibevoice_provider.py` (80 lines) - 3 hours
17. Complete Priority 2 services to 80% - 6 hours
18. Buffer for fixes and refinements - 4 hours

**Week 4 Total**: 17 hours, 3+ services, remaining coverage

## Total Effort Estimate

- **Priority 1**: 16 services, ~40-50 hours
- **Priority 2**: 5 services (complete to 80%), ~10-15 hours
- **Total**: 21 services, **50-65 hours**
- **Expected Test Code**: ~3,000-5,000 lines of test code

## Success Metrics

- [ ] All 21 services have test files created
- [ ] Each Priority 1 service has 80%+ coverage
- [ ] Each Priority 2 service has 80%+ coverage
- [ ] Overall unit test coverage >= 80%
- [ ] All tests pass consistently
- [ ] Test suite runs in <60 seconds
- [ ] Zero `@pytest.mark.skip` markers without justification

## Progress Tracking

Update this section as services are completed:

### Completed (80%+ Coverage) ✅
- [x] `content_extractor.py` - 100%
- [x] `article_selection_service.py` - 88.26%
- [x] `episode_state_machine.py` - 95.83%
- [x] `task_executor.py` - 87.00%
- [x] `task_scheduler.py` - 94.22%
- [x] `security/url_validator.py` - 89.80%
- [x] `voice_file_service.py` - 94.64%

### In Progress 🔄
- [ ] None

### Not Started ❌
- [ ] All Priority 1 services (16)
- [ ] All Priority 2 services (5)

---

**Next Action**: Start with `segment_service.py` (smallest, easiest service to build confidence)
