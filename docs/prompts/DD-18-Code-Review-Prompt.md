# DD-18 Code Review Prompt: Prompt Templates Database Integration

## Role & Context

**Elite Code Review Agent** reviewing **Prompt Templates Database Integration** for PodForger. Ensure all hardcoded LLM prompts are migrated to database with efficient in-memory caching, 80%+ test coverage, and zero performance regression.

## Required Reading

1. `docs/design/DD-18-Prompts-Enhancements.md` - Complete specification with 11-prompt inventory
2. `docs/db_datamodel.md` - Lines 614-641 (prompt_templates table schema)
3. `docs/prompts/DD-18-Implementation-Prompt.md` - Implementation guidance
4. `CLAUDE.md` - Quality standards and TDD requirements

## Review Checklist

### 1. PromptTemplateService Implementation (2-3h)

**PromptTemplateService** (`backend/app/services/prompt_template_service.py`):
- [ ] `__init__(db_session)` - Initializes with database session and empty cache dict
- [ ] `get_prompt(template_name, variables, include_system_prompt)` - Main public interface
  - [ ] Checks in-memory cache first (`self._cache`)
  - [ ] Loads from database via `_load_template()` on cache miss
  - [ ] Validates template is active (`is_active == 1`)
  - [ ] Validates all required variables provided
  - [ ] Substitutes variables using `.format(**variables)`
  - [ ] Returns rendered prompt text
  - [ ] Tracks cache hits/misses
- [ ] `_load_template(template_name)` - Database query for single template
  - [ ] Uses SQLAlchemy select with WHERE template_name
  - [ ] Raises ValueError if template not found
  - [ ] Returns PromptTemplate instance
- [ ] `clear_cache()` - Clears in-memory cache (for testing)
- [ ] `get_cache_stats()` - Returns cache statistics dict

**In-Memory Caching**:
- [ ] Cache is instance variable: `self._cache: Dict[str, PromptTemplate] = {}`
- [ ] Cache persists for lifetime of service instance (NOT global, NOT Redis)
- [ ] Cache hit counter increments on cache lookups
- [ ] Cache miss counter increments on database loads
- [ ] Structured logging for cache hits/misses

**Error Handling**:
- [ ] Template not found → `ValueError` with clear message
- [ ] Missing required variables → `ValueError` listing missing vars
- [ ] Inactive template (`is_active != 1`) → `ValueError`
- [ ] Variable substitution failure → `ValueError` with KeyError details
- [ ] Database errors propagate to caller

**Tests** (`tests/unit/services/test_prompt_template_service.py`):
- [ ] `test_get_prompt_returns_template_text()` - Basic loading
- [ ] `test_get_prompt_caches_template()` - Cache hit behavior
- [ ] `test_get_prompt_raises_on_missing_template()` - Error handling
- [ ] `test_get_prompt_raises_on_missing_variables()` - Variable validation
- [ ] `test_get_prompt_skips_inactive_templates()` - Active status check
- [ ] `test_get_prompt_with_system_prompt()` - System prompt inclusion
- [ ] `test_clear_cache()` - Cache clearing
- [ ] `test_get_cache_stats()` - Statistics tracking

**Verification**:
```bash
pytest tests/unit/services/test_prompt_template_service.py -v
# Expected: 8+ tests passing, 95%+ coverage
```

---

### 2. ArticleClassificationService Integration (1h)

**ArticleClassificationService** (`backend/app/services/article_classification_service.py`):
- [ ] `__init__()` adds `self.prompt_service = PromptTemplateService(session)`
- [ ] `_build_classification_prompt()` refactored to use `prompt_service.get_prompt()`
  - [ ] Calls `await self.prompt_service.get_prompt("article_classification", variables)`
  - [ ] Variables: `podcast_title, podcast_description, podcast_topics, article_title, article_published, article_content`
  - [ ] Content sanitization still applied via `self.validator.sanitize_content()`
  - [ ] Returns rendered prompt string
- [ ] No hardcoded f-string prompt remaining
- [ ] Existing LLM call logic unchanged (prompt just comes from different source)

**Tests** (`tests/integration/test_article_classification_prompt.py`):
- [ ] `test_classification_uses_prompt_template()` - Loads from database
- [ ] `test_classification_prompt_variables_substituted()` - Variables work
- [ ] Existing classification tests still pass

**Verification**:
```bash
pytest tests/unit/services/test_article_classification_service.py -v
pytest tests/integration/test_article_classification_prompt.py -v
# Expected: All existing + new tests passing
```

---

### 3. TopicDiscoveryService Integration (1h)

**TopicDiscoveryService** (`backend/app/services/topic_discovery_service.py`):
- [ ] `__init__()` adds `self.prompt_service = PromptTemplateService(db_session)`
- [ ] `_call_llm_for_topics()` refactored to use `prompt_service.get_prompt()`
  - [ ] Calls `await self.prompt_service.get_prompt("topic_generation", {"articles_text": articles_text})`
  - [ ] No hardcoded f-string prompt (lines 299-312 removed)
  - [ ] Returns rendered prompt string
- [ ] Existing topic generation logic unchanged

**Tests** (`tests/integration/test_topic_discovery_prompt.py`):
- [ ] `test_topic_discovery_uses_prompt_template()` - Loads from database
- [ ] `test_topic_prompt_variables_substituted()` - Variables work
- [ ] Existing topic discovery tests still pass

**Verification**:
```bash
pytest tests/unit/services/test_topic_discovery_service.py -v
pytest tests/integration/test_topic_discovery_prompt.py -v
# Expected: All existing + new tests passing
```

---

### 4. ScriptGenerationService Integration (2-3h)

**ScriptGenerationService** (`backend/app/services/script_generation_service.py`):
- [ ] `__init__()` adds `self.prompt_service = PromptTemplateService(db_session)`
- [ ] All 6 `_build_*_prompt()` methods refactored:

**Intro Segment**:
- [ ] `_build_intro_prompt()` uses `prompt_service.get_prompt("script_intro", {...})`
- [ ] Variables: `episode_title, caster_info`
- [ ] No hardcoded prompt (lines 266-284 removed)

**News Segment**:
- [ ] `_build_news_prompt()` uses `prompt_service.get_prompt("script_news", {...})`
- [ ] Variables: `target_duration, target_words, caster_info, articles_text`
- [ ] No hardcoded prompt (lines 301-323 removed)

**Topic Segment**:
- [ ] `_build_topic_prompt()` uses `prompt_service.get_prompt("script_topic", {...})`
- [ ] Variables: `topic_title, topic_description, caster_info, articles_text, target_words`
- [ ] No hardcoded prompt (lines 341-366 removed)

**Main Transition**:
- [ ] `_build_transition_prompt()` (main) uses `prompt_service.get_prompt("script_main_transition", {...})`
- [ ] Variables: `from_type, to_type, caster_info`
- [ ] No hardcoded prompt (lines 375-392 removed)

**Quick Transition**:
- [ ] `_build_transition_prompt()` (quick) uses `prompt_service.get_prompt("script_quick_transition", {...})`
- [ ] Variables: `caster_info`
- [ ] No hardcoded prompt (lines 394-409 removed)

**Outro Segment**:
- [ ] `_build_outro_prompt()` uses `prompt_service.get_prompt("script_outro", {...})`
- [ ] Variables: `episode_title, caster_info`
- [ ] No hardcoded prompt (lines 415-434 removed)

**Tests** (`tests/integration/test_script_generation_prompts.py`):
- [ ] `test_intro_uses_prompt_template()` - Intro from database
- [ ] `test_news_uses_prompt_template()` - News from database
- [ ] `test_topic_uses_prompt_template()` - Topic from database
- [ ] `test_main_transition_uses_prompt_template()` - Main transition from database
- [ ] `test_quick_transition_uses_prompt_template()` - Quick transition from database
- [ ] `test_outro_uses_prompt_template()` - Outro from database
- [ ] Existing script generation tests still pass

**Verification**:
```bash
pytest tests/unit/services/test_script_generation_service.py -v
pytest tests/integration/test_script_generation_prompts.py -v
# Expected: All existing + 6 new tests passing
```

---

### 5. Seed File Implementation (1-2h)

**Seed File** (`backend/app/seeds/prompt_templates_seed.py`):
- [ ] File created with `seed_prompts(db_session)` function
- [ ] All 8 prompts defined as dictionaries:
  1. `article_classification` - Classification prompt with 6 variables
  2. `topic_generation` - Topic generation with 1 variable
  3. `script_intro` - Intro with 2 variables
  4. `script_news` - News with 4 variables
  5. `script_topic` - Topic with 5 variables
  6. `script_main_transition` - Main transition with 3 variables
  7. `script_quick_transition` - Quick transition with 1 variable
  8. `script_outro` - Outro with 2 variables

**Prompt Dictionary Structure**:
- [ ] `template_name` (string, unique)
- [ ] `template_type` (string: classification, topic_generation, script)
- [ ] `description` (string, descriptive text)
- [ ] `system_prompt` (None for all current prompts)
- [ ] `user_prompt_template` (string, full prompt text with {variables})
- [ ] `variables` (dict, JSON-serializable variable definitions)
- [ ] `version` (integer, starts at 1)

**Insert Logic**:
- [ ] Uses SQLAlchemy `text()` for raw SQL
- [ ] `ON CONFLICT (template_name) DO NOTHING` prevents duplicates
- [ ] Variables serialized with `json.dumps()`
- [ ] `is_active` set to 1 (active)
- [ ] Commits transaction after all inserts

**Tests** (`tests/seeds/test_prompt_templates_seed.py`):
- [ ] `test_seed_creates_all_8_prompts()` - Verifies count
- [ ] `test_seed_idempotent()` - Can run multiple times without errors
- [ ] `test_all_prompts_active()` - All have `is_active=1`
- [ ] `test_all_prompts_have_variables()` - Variables field populated

**Verification**:
```bash
pytest tests/seeds/test_prompt_templates_seed.py -v
# Expected: 4+ tests passing

# Manual verification
psql -U postgres -d podforger_dev -c "SELECT template_name, version FROM prompt_templates;"
# Expected: 8 rows
```

---

### 6. Alembic Migration (1h)

**Migration File** (`alembic/versions/YYYY_MM_DD_seed_prompt_templates.py`):
- [ ] Migration created with descriptive name
- [ ] `upgrade()` function:
  - [ ] Imports seed function: `from app.seeds.prompt_templates_seed import seed_prompts`
  - [ ] Gets database connection: `conn = op.get_bind()`
  - [ ] Calls seed function (handle async if needed)
  - [ ] Commits transaction
- [ ] `downgrade()` function:
  - [ ] Deletes all 8 seeded templates by name
  - [ ] Uses parameterized queries to prevent SQL injection
  - [ ] Commits transaction

**Migration Quality**:
- [ ] Idempotent (can run multiple times)
- [ ] Rollback tested and working
- [ ] No hardcoded values (uses seed file)
- [ ] Proper transaction handling

**Tests** (`tests/migrations/test_prompt_seed_migration.py`):
- [ ] `test_migration_seeds_all_prompts()` - Upgrade creates 8 prompts
- [ ] `test_migration_rollback_removes_prompts()` - Downgrade removes 8 prompts
- [ ] `test_migration_idempotent()` - Can run upgrade twice

**Verification**:
```bash
# Run migration on test database
alembic upgrade head

# Verify prompts created
psql -U postgres -d podforger_test -c "SELECT COUNT(*) FROM prompt_templates;"
# Expected: 8

# Test rollback
alembic downgrade -1

# Verify prompts removed
psql -U postgres -d podforger_test -c "SELECT COUNT(*) FROM prompt_templates;"
# Expected: 0

# Re-apply migration
alembic upgrade head
```

---

### 7. Error Handling (30min-1h)

**Error Scenarios**:
- [ ] Template not found → `ValueError("Template 'X' not found in database. Run migrations to seed default templates.")`
- [ ] Missing variables → `ValueError("Missing required variables for template 'X': {missing_vars}")`
- [ ] Inactive template → `ValueError("Template 'X' is not active (is_active=0)")`
- [ ] Variable substitution error → `ValueError("Variable substitution failed for template 'X': {error}")`
- [ ] Database connection error → Propagates exception to caller

**Error Response Logging**:
- [ ] All errors logged with structlog
- [ ] Error includes template_name in context
- [ ] Error includes available templates list (for not found errors)

**Tests** (`tests/unit/test_prompt_error_handling.py`):
- [ ] `test_template_not_found_error()` - Clear error message
- [ ] `test_missing_variables_error()` - Lists missing variables
- [ ] `test_inactive_template_error()` - Active status validated
- [ ] `test_variable_substitution_error()` - KeyError handled

**Verification**:
```bash
pytest tests/unit/test_prompt_error_handling.py -v
# Expected: 4+ tests passing
```

---

### 8. Observability (30min-1h)

**Logging** (all with structlog):
- [ ] `prompt_loaded_from_db`: template_name, template_id, version, cache_misses
- [ ] `prompt_cache_hit`: template_name, cache_hits
- [ ] `template_not_found`: template_name, available_templates
- [ ] `variable_substitution_failed`: template_name, missing_variables, provided_variables
- [ ] `prompt_cache_cleared`: templates_cleared
- [ ] `prompt_cache_stats`: cache_hits, cache_misses, cache_size, hit_rate (periodic)

**Logging Levels**:
- [ ] DEBUG: Cache hits, template loads
- [ ] INFO: Cache clears, cache stats
- [ ] ERROR: Template not found, variable errors

**No Sensitive Data**:
- [ ] Prompt content NOT logged (too verbose)
- [ ] Variable values NOT logged (may contain user data)
- [ ] Only metadata logged (names, counts, statistics)

**Verification**:
```bash
# Check logs contain expected events
grep "prompt_loaded_from_db" logs/app.log
grep "prompt_cache_hit" logs/app.log

# Verify no prompt content in logs
grep -v "user_prompt_template" logs/app.log
```

---

### 9. Test Coverage (2-3h)

**Test Files**:
- [ ] `tests/unit/services/test_prompt_template_service.py` - 8+ tests
- [ ] `tests/unit/services/test_article_classification_service.py` - Existing + integration tests
- [ ] `tests/unit/services/test_topic_discovery_service.py` - Existing + integration tests
- [ ] `tests/unit/services/test_script_generation_service.py` - Existing + 6 integration tests
- [ ] `tests/integration/test_prompt_template_integration.py` - End-to-end tests
- [ ] `tests/seeds/test_prompt_templates_seed.py` - Seed function tests
- [ ] `tests/migrations/test_prompt_seed_migration.py` - Migration tests
- [ ] `tests/unit/test_prompt_error_handling.py` - Error handling tests

**Coverage Requirements**:
- [ ] Overall coverage ≥80%
- [ ] PromptTemplateService coverage ≥95%
- [ ] Service integrations coverage ≥85%
- [ ] Seed function coverage 100%
- [ ] No untested critical paths
- [ ] All edge cases covered (missing template, missing variables, inactive template)

**Verification**:
```bash
pytest tests/ --cov=backend.app.services.prompt_template_service --cov-report=term-missing
# Expected: ≥95% coverage

pytest tests/ --cov=backend.app.services --cov-report=term-missing
# Expected: ≥85% coverage for all services

pytest tests/ --cov=backend --cov-report=html
# Open htmlcov/index.html to review coverage
```

---

### 10. Code Quality (1-2h)

**Type Hints**:
- [ ] All PromptTemplateService methods have type annotations
- [ ] Return types specified (`-> str`, `-> PromptTemplate`, `-> Dict[str, int]`)
- [ ] Optional types used: `Optional[str]` for nullable fields
- [ ] No `Any` types without justification

**Docstrings**:
- [ ] PromptTemplateService class has comprehensive docstring
- [ ] `get_prompt()` has Google-style docstring with Args/Returns/Raises/Example
- [ ] `_load_template()` has docstring
- [ ] All public methods documented
- [ ] Seed function has docstring

**Code Style**:
- [ ] Consistent naming (snake_case for Python)
- [ ] No TODO comments in implementation
- [ ] No placeholder implementations (`raise NotImplementedError`)
- [ ] No commented-out code
- [ ] Proper error handling (no bare `except:`)
- [ ] No hardcoded prompts remaining in any service

**Critical Check - No Hardcoded Prompts**:
```bash
# Search for hardcoded prompts (should return NOTHING)
grep -r "f\"\"\"Generate\|f'''Generate\|\"\"\"Generate\|'''Generate" backend/app/services/*.py

# Expected: NO MATCHES (all prompts from database now)
```

**Linting**:
```bash
ruff check backend/app/services/prompt_template_service.py
black --check backend/app/services/prompt_template_service.py
mypy backend/app/services/prompt_template_service.py

# Expected: No errors
```

---

### 11. Performance Testing (1h)

**Benchmark Tests** (`tests/performance/test_prompt_performance.py`):
- [ ] `test_prompt_first_load_performance()` - First load <10ms
- [ ] `test_prompt_cache_hit_performance()` - Cache hit <0.5ms
- [ ] `test_prompt_memory_overhead()` - Total cache <50KB
- [ ] `test_concurrent_prompt_loads()` - Thread-safe

**Performance Verification**:
```bash
pytest tests/performance/test_prompt_performance.py -v --benchmark-only

# Expected results:
# - First load: <10ms (database query)
# - Cache hit: <0.5ms (in-memory lookup)
# - Memory: <50KB for 8 templates
```

**No Regression**:
- [ ] Existing LLM call performance unchanged
- [ ] Episode generation time unchanged (±5%)
- [ ] Memory usage increase <50KB per service instance

---

## Review Process

### Automated Checks
```bash
# Run all tests
pytest tests/ -v --cov=backend --cov-report=term-missing

# Expected: All tests passing, ≥80% coverage

# Run linting
ruff check backend/
black --check backend/
mypy backend/

# Expected: No errors

# Check for hardcoded prompts (CRITICAL)
grep -r "f\"\"\"Generate\|f'''Generate" backend/app/services/*.py
# Expected: NO MATCHES
```

### Functional Testing
```bash
# Start development server
uvicorn backend.app.main:app --reload

# Test article classification with database prompt
curl -X POST http://localhost:8000/api/v1/classification/jobs \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 1, "article_ids": [1, 2, 3]}'

# Expected: Job created, classification uses database prompt

# Test topic generation with database prompt
curl -X POST http://localhost:8000/api/v1/topics/discover \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 1, "article_ids": [1, 2, 3]}'

# Expected: Topics generated using database prompt

# Test episode generation (all script prompts)
curl -X POST http://localhost:8000/api/v1/episodes/generate \
  -H "Content-Type: application/json" \
  -d '{"podcast_id": 1, "date": "2025-10-31"}'

# Expected: Episode generated with all 6 script segment types
```

### Integration Testing
```bash
# Complete workflow test
# 1. Run migration to seed prompts
alembic upgrade head

# 2. Verify all 8 prompts exist
psql -U postgres -d podforger_dev -c "SELECT template_name FROM prompt_templates;"

# 3. Generate complete episode (uses all prompts)
curl -X POST http://localhost:8000/api/v1/episodes/generate \
  -d '{"podcast_id": 1, "date": "2025-10-31"}'

# 4. Check logs for prompt cache statistics
grep "prompt_cache_stats" logs/app.log

# Expected: Complete episode with 8+ segments, high cache hit rate
```

---

## Success Criteria

**All checks must pass**:

1. ✅ PromptTemplateService implemented with in-memory caching
2. ✅ ArticleClassificationService uses database prompts
3. ✅ TopicDiscoveryService uses database prompts
4. ✅ ScriptGenerationService uses database prompts (all 6 methods)
5. ✅ Seed file creates all 8 prompts correctly
6. ✅ Alembic migration seeds prompts on upgrade
7. ✅ NO hardcoded prompts remain in any service
8. ✅ Test coverage ≥80% (95%+ for PromptTemplateService)
9. ✅ All tests passing (unit + integration + performance)
10. ✅ Error handling comprehensive (missing template, variables, inactive)
11. ✅ Observability implemented (structlog logging)
12. ✅ Performance: <10ms first load, <0.5ms cache hit
13. ✅ Linting passes (ruff, black, mypy)
14. ✅ Documentation updated (CLAUDE.md)

---

## Common Issues to Check

### Critical Issues (Must Fix)
- [ ] Hardcoded prompts still present in services
- [ ] Cache NOT instance-scoped (global or Redis cache)
- [ ] Seed file missing prompts (should have 8)
- [ ] Migration not idempotent
- [ ] Test coverage <80%
- [ ] Failing tests
- [ ] Missing type hints
- [ ] TODO comments in implementation
- [ ] Performance regression (>10ms overhead)

### Important Issues (Should Fix)
- [ ] Missing error handling for edge cases
- [ ] Missing docstrings on public methods
- [ ] Inconsistent variable naming
- [ ] Missing edge case tests
- [ ] Inadequate logging (missing cache stats)
- [ ] No performance benchmarks

### Nice-to-Have Improvements
- [ ] Could add prompt versioning support
- [ ] Could add hot-reload endpoint for cache invalidation
- [ ] Could add prompt usage metrics
- [ ] Could optimize variable substitution for large prompts

---

## Review Timeline

**Total Time**: 12-18 hours

| Section | Time |
|---------|------|
| PromptTemplateService Review | 2-3h |
| ArticleClassificationService Integration | 1h |
| TopicDiscoveryService Integration | 1h |
| ScriptGenerationService Integration | 2-3h |
| Seed File Implementation | 1-2h |
| Alembic Migration | 1h |
| Error Handling | 1h |
| Observability | 1h |
| Test Coverage | 2-3h |
| Code Quality | 1-2h |
| Performance Testing | 1h |
| Functional Testing | 1-2h |

---

## References

- **Design Document**: `docs/design/DD-18-Prompts-Enhancements.md` (complete 11-prompt inventory)
- **Implementation Prompt**: `docs/prompts/DD-18-Implementation-Prompt.md`
- **Database Schema**: `docs/db_datamodel.md` (lines 614-641: prompt_templates)
- **Quality Standards**: `CLAUDE.md` (TDD requirements, 80%+ coverage)
- **Existing Prompts**: Identified in 3 service files across 8 locations

---

**Review Mindset**: This is a critical infrastructure change affecting ALL LLM interactions. Verify 100% migration (NO hardcoded prompts remaining), efficient caching (in-memory, instance-scoped), and comprehensive testing (≥80% coverage). The goal is zero performance regression with maximum operational flexibility.

**CRITICAL VERIFICATION**: Run `grep -r "f\"\"\"Generate\|f'''Generate" backend/app/services/*.py` - MUST return ZERO results. All prompts must come from database.
