# F057 Phase 2 - Unit Test Migration Audit Report

## Executive Summary

- **Total Unit Test Files**: 82
- **Estimated Pure Unit Tests**: ~20-25 files (~25-30%)
- **Estimated DB-Dependent Tests**: ~55-60 files (~70-75%)
- **Migration Complexity**: MODERATE-HIGH

## Test Categorization

### ✅ Category 1: Pure Unit Tests (Can Stay in unit/)
**Characteristics**: No database, no I/O, uses mocks only

**Files** (~20-25 estimated):
- `schemas/test_podcast_wizard_schemas.py` - Pydantic validation ✓
- `schemas/test_validation_schemas.py` - Pydantic validation ✓
- `auth/test_password_validation.py` - Password logic only ✓
- `auth/test_jwt_tokens.py` - Token generation logic (if mocked) ✓
- `tasks/test_registry.py` - Decorator pattern logic ✓
- `services/security/test_prompt_injection_validator.py` - Validation logic ✓
- `services/security/test_url_validator.py` - URL validation logic ✓
- `services/test_llm_config_selector.py` - Selection logic (if mocked) ✓

**Action Required**: Update fixtures from `session` to `mock_db_session` if needed

### ❌ Category 2: Integration Tests (Move to integration/)
**Characteristics**: Uses session/client fixtures, tests DB operations

**Files** (~55-60 estimated):

**Models** (ALL need migration):
- `models/test_podcast_model.py` → `integration/models/test_podcast_crud.py`
- `models/test_episode_model.py` → `integration/models/test_episode_crud.py`
- `models/test_caster_model.py` → `integration/models/test_caster_crud.py`
- `models/test_user_model.py` → `integration/models/test_user_crud.py`
- `models/test_llm_models.py` → `integration/models/test_llm_crud.py`
- `models/test_rss_models.py` → `integration/models/test_rss_crud.py`
- ~10 more model test files

**API Tests** (ALL need migration):
- `api/admin/test_analytics.py` → `integration/api/admin/test_analytics_api.py`
- `api/admin/test_dashboard.py` → `integration/api/admin/test_dashboard_api.py`
- `api/admin/test_podcasts_crud.py` → `integration/api/admin/test_podcasts_api.py`
- `api/admin/test_episodes.py` → `integration/api/admin/test_episodes_api.py`
- `api/admin/test_task_queue.py` → `integration/api/admin/test_task_queue_api.py`
- `api/admin/test_audit_security.py` → `integration/api/admin/test_audit_security_api.py`
- `api/test_episodes.py` → `integration/api/test_episodes_api.py`

**Services** (MANY need migration):
- `services/test_article_classification_service.py` - Uses DB for storage
- `services/test_config_service.py` - Reads from podforger_config table
- `services/test_caster_service.py` - CRUD operations
- `services/test_episode_workflow_service.py` - Complex DB workflows
- ~20+ more service tests

### 🔀 Category 3: Split Required (Complex)
**Characteristics**: Mix of logic tests and DB tests

**Files** (~5-10 estimated):
- Service tests with both logic and persistence
- Workflow tests with validation + DB operations

**Strategy**: Create TWO files:
1. `unit/services/test_X_logic.py` - Pure logic with mocks
2. `integration/services/test_X_integration.py` - DB operations

## Migration Priority

### Phase 2A: Quick Wins (Day 1-2)
**Target**: Pure unit tests that just need fixture updates
- Update schemas tests (already pure)
- Update auth/password_validation (already pure)
- Update tasks/registry (already pure)
- **Estimated**: 15-20 files, ~200 tests

### Phase 2B: Model Tests (Day 3)
**Target**: Move all model tests to integration/
- Create `integration/models/` directory
- Move all `unit/models/test_*.py` files
- Update test names (append `_crud`)
- **Estimated**: 11 files, ~300 tests

### Phase 2C: API Tests (Day 4)
**Target**: Move all API tests to integration/
- Already have `integration/api/` structure
- Move `unit/api/` tests
- **Estimated**: 7 files, ~200 tests

### Phase 2D: Service Tests (Day 5-7)
**Target**: Split/move service tests
- Move DB-dependent to integration/services/
- Keep pure logic in unit/services/
- **Estimated**: 30+ files, ~500 tests

## Verification Strategy

After each phase:
```bash
# Verify unit tests work WITHOUT DB
docker-compose stop postgres-test
pytest backend/tests/unit/ -v -m unit

# Verify integration tests work WITH DB
docker-compose start postgres-test
pytest backend/tests/integration/ -v -m integration

# Verify coverage maintained
pytest backend/tests/ --cov=app --cov-fail-under=80
```

## Success Criteria

- [ ] All unit tests pass without database
- [ ] All integration tests pass with database
- [ ] All 1,421 tests still pass
- [ ] Coverage ≥ 80%
- [ ] Clear separation: unit/ vs integration/

## Estimated Effort

- **Phase 2A** (Quick Wins): 1-2 days
- **Phase 2B** (Models): 1 day
- **Phase 2C** (APIs): 1 day
- **Phase 2D** (Services): 3 days
- **Total**: ~6-7 days

## Next Steps

1. Review this audit report
2. Start with Phase 2A (quick wins)
3. Verify unit tests work without DB
4. Continue with Phases 2B-2D
5. Final verification and commit

---

**Generated**: 2025-11-10
**Status**: Ready for Phase 2 Implementation
