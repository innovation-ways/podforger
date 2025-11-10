# F057 - Testing Overall: Master Coordination Document

**Status**: Draft
**Created**: 2025-11-10
**Author**: AI Development Team
**Epic**: Testing Infrastructure Overhaul

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Problem Statement](#problem-statement)
3. [Goals and Objectives](#goals-and-objectives)
4. [Scope](#scope)
5. [High-Level Architecture](#high-level-architecture)
6. [Module-Specific Design Documents](#module-specific-design-documents)
7. [Unified Test Execution Strategy](#unified-test-execution-strategy)
8. [Test Tool Consolidation](#test-tool-consolidation)
9. [Test Dashboard Enhancement](#test-dashboard-enhancement)
10. [Implementation Phases](#implementation-phases)
11. [Cross-Module Dependencies](#cross-module-dependencies)
12. [Success Criteria](#success-criteria)
13. [Rollback Plan](#rollback-plan)
14. [References](#references)

---

## Executive Summary

**F057 - Testing Overall** is a comprehensive test infrastructure overhaul that restructures the entire PodForger test suite across all modules (Backend, Frontend, TTS Service) to establish clear separation between Unit, Integration, and E2E tests while consolidating test execution tools into a single unified system.

**Key Objectives:**
- ✅ Remove database dependency from unit tests
- ✅ Separate Unit, Integration, and E2E tests clearly
- ✅ Migrate ALL 1,421+ existing tests to new structure
- ✅ Consolidate multiple test tools into ONE unified tool
- ✅ Maintain/enhance test dashboard visualization
- ✅ Enable running unit tests in ANY environment
- ✅ Enable running integration/e2e tests in local environment

**Modules Covered:**
1. **Backend** (Python/pytest/FastAPI) - 116 test files, 1,421 tests
2. **Frontend** (TypeScript/Vitest/React) - TBD test files
3. **TTS Service** (Python/pytest) - TBD test files

**Estimated Effort:** 3-4 weeks (Backend: 2 weeks, Frontend: 1 week, TTS: 3 days)

---

## Problem Statement

### Current Issues

#### 1. **Database Dependency Blocks Unit Tests**
```python
# backend/tests/conftest.py (CURRENT)
@pytest.fixture(scope="session", autouse=True)  # ← Forces ALL tests to use DB
def setup_test_db():
    engine = create_engine(TEST_DATABASE_URL)  # ← Fails if no DB
    Base.metadata.create_all(engine)
```

**Impact:**
- ❌ Cannot run unit tests without PostgreSQL running
- ❌ Unit tests fail with "Connection refused" in environments without DB
- ❌ Pure logic tests (e.g., `test_register_task_decorator_exists()`) blocked by DB
- ❌ Slow test execution (DB setup overhead for ALL tests)

#### 2. **Unclear Test Boundaries**
```
backend/tests/
├── unit/
│   ├── api/admin/test_analytics.py      # Uses DB (actually integration)
│   ├── tasks/test_registry.py           # Pure logic (true unit)
│   └── test_vibevoice_client.py         # Mocked HTTP (true unit)
└── integration/
    └── (mostly empty)
```

**Problem:** Tests in `unit/` folder have mixed dependencies - some need DB, some don't.

#### 3. **Too Many Test Execution Tools**
```
test-runner.sh          # Main test runner (168 lines)
run_tests.sh            # Root level runner (78 lines)
scripts/run_tests.sh    # Docker-based runner (322 lines)
Makefile                # Make targets (172 lines)
pytest.ini              # Pytest config (56 lines)
```

**Problem:** Confusing, duplicated logic, hard to maintain.

#### 4. **No Clear E2E Test Strategy**
- E2E tests mixed with integration tests
- No full-system test pipeline defined
- No clear separation between API tests and full workflow tests

#### 5. **Frontend/TTS Test Structure Undefined**
- Frontend tests exist but structure unclear
- TTS service tests undefined
- No unified cross-module test execution

---

## Goals and Objectives

### Primary Goals

1. **Clear Test Separation**
   - Unit tests = No external dependencies (DB, APIs, file system)
   - Integration tests = Real database, test component interactions
   - E2E tests = Full system, real services

2. **Database Independence for Unit Tests**
   - Remove `autouse=True` from DB fixtures
   - Add mocks for all external dependencies
   - Enable running unit tests WITHOUT PostgreSQL

3. **Complete Test Migration**
   - Migrate ALL existing tests to appropriate categories
   - No test left behind
   - All tests continue to pass after migration

4. **Unified Test Tooling**
   - ONE consolidated test execution tool
   - Clear commands for all scenarios
   - Maintain HTML report generation

5. **Enhanced Test Dashboard**
   - Keep existing visualization
   - Add module-specific views
   - Show unit vs integration vs e2e breakdown

### Secondary Goals

- 80% code coverage maintained
- Faster unit test execution (<30 seconds)
- Clear error reporting
- Better developer experience

---

## Scope

### In Scope ✅

- **Backend Module:**
  - Restructure 116 test files, 1,421 tests
  - Remove database dependency from unit tests
  - Separate unit/integration/e2e tests
  - Update conftest.py architecture
  - Create mock utilities and factories

- **Frontend Module:**
  - Restructure existing frontend tests
  - Separate component/integration/e2e tests
  - Update test configuration
  - Mock browser APIs and backend calls

- **TTS Service Module:**
  - Restructure TTS service tests
  - Separate unit/integration tests
  - Mock audio processing and file I/O

- **Unified Tooling:**
  - Consolidate test-runner.sh, run_tests.sh, scripts/run_tests.sh
  - Update Makefile targets
  - Update pytest.ini configuration
  - Enhance test-dashboard.py

- **Documentation:**
  - Update docs/testing-guide.md
  - Create testing best practices guide
  - Document new test structure

### Out of Scope ❌

- CI/CD pipeline setup (GitHub Actions) - future task
- Adding new tests (coverage improvement) - future task
- Performance test infrastructure - future task
- Load testing - future task
- Security test automation - future task

---

## High-Level Architecture

### Test Pyramid (Target State)

```
                 /\
                /  \       E2E Tests
               /    \      - Full system integration
              /______\     - Real services
             /        \    - Few tests, slow
            /          \
           /            \  Integration Tests
          /              \ - Real database
         /________________\- Component interactions
        /                  \
       /                    \ Unit Tests
      /                      \- No external deps
     /________________________\- Pure logic, mocked I/O
```

### Directory Structure (Target State)

```
podforger/
├── backend/
│   └── tests/
│       ├── conftest.py              # Shared fixtures (no DB)
│       ├── utils/                   # Test utilities
│       │   ├── mocks.py            # Mock factories
│       │   ├── factories.py        # Data factories
│       │   └── assertions.py       # Custom assertions
│       ├── unit/                    # Pure unit tests
│       │   ├── conftest.py         # Mock fixtures only
│       │   ├── api/
│       │   ├── services/
│       │   ├── models/
│       │   └── tasks/
│       ├── integration/             # Integration tests
│       │   ├── conftest.py         # DB fixtures (autouse OK)
│       │   ├── api/
│       │   ├── services/
│       │   └── workflows/
│       └── e2e/                     # End-to-end tests
│           ├── conftest.py         # Full system fixtures
│           └── test_episode_pipeline.py
│
├── frontend/
│   └── tests/
│       ├── unit/                    # Component tests
│       │   └── components/
│       ├── integration/             # Hook/context tests
│       │   └── hooks/
│       └── e2e/                     # Playwright tests
│           └── specs/
│
└── tts_service/
    └── tests/
        ├── unit/                    # Pure logic tests
        ├── integration/             # Audio processing tests
        └── conftest.py
```

### Test Execution Flow

```
┌─────────────────────────────────────────────────────┐
│         Unified Test Runner (test-runner.sh)        │
│                                                      │
│  ./test-runner.sh [module] [type] [options]        │
└────────────┬────────────────────────────────────────┘
             │
    ┌────────┴────────┬────────────┬────────────┐
    │                 │            │            │
    ▼                 ▼            ▼            ▼
┌─────────┐    ┌──────────┐  ┌─────────┐  ┌────────┐
│ Backend │    │ Frontend │  │   TTS   │  │  All   │
│  Tests  │    │  Tests   │  │  Tests  │  │ Modules│
└────┬────┘    └────┬─────┘  └────┬────┘  └───┬────┘
     │              │             │            │
     ├─ unit        ├─ unit       ├─ unit     ├─ unit
     ├─ integration ├─ integration├─ integration
     ├─ e2e         ├─ e2e        └─ e2e      └─ e2e
     └─ all         └─ all
```

---

## Module-Specific Design Documents

This master document coordinates three module-specific design documents:

### 1. Backend Testing Restructure
**Document:** `F057-Backend-Testing-Restructure.md`

**Key Topics:**
- Python/pytest/FastAPI specific patterns
- SQLAlchemy/AsyncIO testing patterns
- Database fixture restructuring
- Conftest.py autouse removal
- Mock utilities for LLM clients, TTS, S3
- Migration of 1,421 tests

**Lines:** ~1,200

---

### 2. Frontend Testing Restructure
**Document:** `F057-Frontend-Testing-Restructure.md`

**Key Topics:**
- TypeScript/Vitest/React Testing Library patterns
- Component vs Integration vs E2E separation
- Browser API mocking
- MSW (Mock Service Worker) for API mocking
- Playwright E2E test organization

**Lines:** ~800

---

### 3. TTS Service Testing Restructure
**Document:** `F057-TTS-Testing-Restructure.md`

**Key Topics:**
- Python/pytest patterns for audio processing
- Audio file mocking
- File system mocking
- TTS API testing patterns
- Voice sample handling

**Lines:** ~600

---

## Unified Test Execution Strategy

### Single Consolidated Tool: `test-runner.sh`

**Goal:** Replace multiple test scripts with ONE unified, intelligent tool.

**Current State (Multiple Tools):**
```bash
./test-runner.sh unit                # Root level
./run_tests.sh                        # Root level
./scripts/run_tests.sh --skip-e2e     # Scripts folder
make test-unit                        # Makefile wrapper
```

**Target State (Single Tool):**
```bash
# Unified command structure
./test-runner.sh [module] [type] [options]

# Examples
./test-runner.sh backend unit         # Backend unit tests
./test-runner.sh backend integration  # Backend integration tests
./test-runner.sh backend e2e          # Backend E2E tests
./test-runner.sh backend all          # All backend tests

./test-runner.sh frontend unit        # Frontend unit tests
./test-runner.sh frontend e2e         # Frontend E2E tests

./test-runner.sh tts unit             # TTS unit tests

./test-runner.sh all unit             # All modules, unit tests only
./test-runner.sh all                  # Everything (all modules, all types)
```

### Command Line Interface

```bash
Usage: ./test-runner.sh [MODULE] [TYPE] [OPTIONS]

MODULES:
  backend       Run backend tests (Python/pytest)
  frontend      Run frontend tests (TypeScript/Vitest)
  tts           Run TTS service tests (Python/pytest)
  all           Run tests for all modules (default)

TYPES:
  unit          Run unit tests only (fast, no DB)
  integration   Run integration tests (requires DB)
  e2e           Run end-to-end tests (requires all services)
  all           Run all test types (default)

OPTIONS:
  --coverage    Generate detailed coverage report
  --verbose     Extra verbose output
  --watch       Watch mode for TDD
  --failed      Re-run only failed tests
  --quick       Skip coverage (fastest)
  --dashboard   Generate test dashboard after run
  --help        Show this help message

EXAMPLES:
  ./test-runner.sh                           # All tests, all modules
  ./test-runner.sh backend unit              # Backend unit tests only
  ./test-runner.sh all unit                  # All unit tests (all modules)
  ./test-runner.sh backend integration --coverage
  ./test-runner.sh frontend e2e --verbose
```

### Makefile Integration

**Simplified Makefile** wraps unified tool:

```makefile
# Unit tests (no DB required)
test-backend-unit:
	./test-runner.sh backend unit

test-frontend-unit:
	./test-runner.sh frontend unit

test-tts-unit:
	./test-runner.sh tts unit

test-all-unit:
	./test-runner.sh all unit

# Integration tests (DB required)
test-backend-integration:
	./test-runner.sh backend integration

test-all-integration:
	./test-runner.sh all integration

# E2E tests (all services required)
test-backend-e2e:
	./test-runner.sh backend e2e

test-frontend-e2e:
	./test-runner.sh frontend e2e

test-all-e2e:
	./test-runner.sh all e2e

# Full test suite
test:
	./test-runner.sh all

# With coverage and dashboard
test-full:
	./test-runner.sh all --coverage --dashboard

# TDD workflow
test-watch:
	./test-runner.sh backend unit --watch
```

---

## Test Tool Consolidation

### Files to Update

1. **`test-runner.sh`** (ROOT)
   - **Current:** 168 lines, backend-only
   - **Target:** ~400 lines, multi-module support
   - **Changes:**
     - Add module detection (backend/frontend/tts/all)
     - Add type filtering (unit/integration/e2e)
     - Add coverage aggregation across modules
     - Add dashboard generation hook
     - Improve error reporting

2. **`Makefile`** (ROOT)
   - **Current:** 172 lines, complex targets
   - **Target:** ~100 lines, simplified wrappers
   - **Changes:**
     - Simplify to wrapper commands
     - Remove duplicated logic
     - Point to unified test-runner.sh

3. **`pytest.ini`** (ROOT)
   - **Current:** 56 lines, backend-focused
   - **Target:** ~80 lines, module markers
   - **Changes:**
     - Add module markers (backend/frontend/tts)
     - Add type markers (unit/integration/e2e)
     - Configure coverage per module
     - Update test discovery paths

4. **`backend/pyproject.toml`**
   - **Current:** pytest config inline
   - **Target:** Use root pytest.ini
   - **Changes:**
     - Remove duplicate pytest config
     - Reference root pytest.ini

### Files to Remove

1. **`run_tests.sh`** (ROOT) - ❌ DELETE
   - Logic merged into unified test-runner.sh

2. **`scripts/run_tests.sh`** - ❌ DELETE
   - Docker-specific logic moved to dev.sh or documented

---

## Test Dashboard Enhancement

### Current State: `test-dashboard.py`

**Location:** `/home/user/podforger/test-dashboard.py`
**Purpose:** Generate HTML visualization of test results

**Current Features:**
- Parse pytest JSON report
- Generate HTML with charts
- Show pass/fail/skip metrics
- Display coverage percentage

### Target Enhancements

#### 1. **Module-Specific Views**
```html
<!-- test-dashboard.html -->
<div class="module-section">
  <h2>Backend Tests</h2>
  <div class="test-type">
    <h3>Unit Tests</h3>
    <p>✓ 850 passed | Duration: 28s | Coverage: 92%</p>
  </div>
  <div class="test-type">
    <h3>Integration Tests</h3>
    <p>✓ 420 passed | Duration: 2m 15s | Coverage: 85%</p>
  </div>
  <div class="test-type">
    <h3>E2E Tests</h3>
    <p>✓ 15 passed | Duration: 5m 30s</p>
  </div>
</div>
```

#### 2. **Test Pyramid Visualization**
```
         /\
        /15\      E2E (15 tests)
       /____\
      /      \
     /  420   \   Integration (420 tests)
    /__________\
   /            \
  /     850      \ Unit (850 tests)
 /________________\
```

#### 3. **Trend Tracking**
- Store historical test results
- Show pass rate over time
- Show coverage trends
- Highlight regressions

#### 4. **Failed Test Details**
- Show failed test names
- Show failure reasons
- Show duration
- Link to source code

---

## Implementation Phases

### Phase 1: Backend Test Restructure (2 weeks)

**Week 1: Infrastructure**
- Update backend/tests/conftest.py (remove autouse)
- Create backend/tests/utils/ (mocks, factories)
- Add pytest markers (unit/integration/e2e)
- Create separate conftest.py for unit and integration
- Verify unit tests run without DB

**Week 2: Migration**
- Audit all 116 test files
- Categorize each test (unit vs integration vs e2e)
- Move tests to appropriate directories
- Update imports and fixtures
- Verify all tests still pass
- Update coverage reports

**Deliverables:**
- ✅ Unit tests run without DB
- ✅ All 1,421 tests still pass
- ✅ Clear separation of test types
- ✅ 80%+ coverage maintained

---

### Phase 2: Frontend Test Restructure (1 week)

**Days 1-3: Infrastructure**
- Restructure frontend/tests/ directories
- Update Vitest configuration
- Create mock utilities (MSW, browser APIs)
- Separate component/integration/e2e tests

**Days 4-5: Migration**
- Audit existing frontend tests
- Move tests to appropriate categories
- Update imports and mocks
- Verify all tests pass

**Deliverables:**
- ✅ Clear frontend test structure
- ✅ All frontend tests pass
- ✅ Playwright E2E tests organized

---

### Phase 3: TTS Service Test Restructure (3 days)

**Days 1-2: Infrastructure**
- Create tts_service/tests/ structure
- Add conftest.py for TTS tests
- Create audio mocking utilities
- Separate unit/integration tests

**Day 3: Migration**
- Audit existing TTS tests
- Move tests to appropriate categories
- Verify all tests pass

**Deliverables:**
- ✅ TTS test structure defined
- ✅ Audio mocking in place
- ✅ All TTS tests pass

---

### Phase 4: Unified Tooling (3 days)

**Day 1: Test Runner Consolidation**
- Update test-runner.sh with module support
- Add type filtering (unit/integration/e2e)
- Remove old test scripts
- Update Makefile

**Day 2: Dashboard Enhancement**
- Add module-specific views
- Add test pyramid visualization
- Improve error reporting

**Day 3: Documentation & Verification**
- Update docs/testing-guide.md
- Create testing best practices guide
- Run full test suite verification
- Generate final dashboard

**Deliverables:**
- ✅ Single unified test tool
- ✅ Enhanced dashboard
- ✅ Complete documentation
- ✅ All tests passing

---

## Cross-Module Dependencies

### Test Execution Order

When running `./test-runner.sh all`, tests execute in optimal order:

```
1. Backend Unit Tests (fast, parallel)
   └─ Duration: ~30 seconds

2. Frontend Unit Tests (fast, parallel)
   └─ Duration: ~20 seconds

3. TTS Unit Tests (fast, parallel)
   └─ Duration: ~10 seconds

4. Backend Integration Tests (DB required)
   └─ Duration: ~2 minutes

5. Frontend Integration Tests (API mocked)
   └─ Duration: ~30 seconds

6. TTS Integration Tests (file system)
   └─ Duration: ~20 seconds

7. Backend E2E Tests (full backend)
   └─ Duration: ~3 minutes

8. Frontend E2E Tests (full stack)
   └─ Duration: ~5 minutes
```

**Total Duration:** ~12 minutes (full suite)

### Shared Resources

**Database:**
- Backend Integration & E2E tests use `postgres-test` (port 5433)
- Frontend E2E tests interact with backend API (which uses postgres-test)
- No conflicts if run sequentially

**Ports:**
- Backend API: 8000 (for E2E tests)
- Frontend Dev Server: 3000 (for E2E tests)
- TTS Service: 5055 (for integration tests)

### Environment Variables

**Shared:**
```bash
ENVIRONMENT=test
DATABASE_URL=postgresql+asyncpg://podforger:test@localhost:5433/podforger_test
```

**Module-Specific:**
```bash
# Backend
OLLAMA_URL=http://localhost:11434
LANGFUSE_URL=http://localhost:3000

# Frontend
VITE_API_URL=http://localhost:8000

# TTS
AUDIO_API_URL=http://localhost:5055
```

---

## Success Criteria

### Functional Requirements ✅

1. **Unit Test Independence**
   - [ ] All unit tests run WITHOUT database
   - [ ] All unit tests run WITHOUT external services
   - [ ] Unit tests complete in <1 minute (all modules)

2. **Test Migration Complete**
   - [ ] All 1,421+ backend tests migrated
   - [ ] All frontend tests migrated
   - [ ] All TTS tests migrated
   - [ ] Zero tests lost or skipped

3. **All Tests Passing**
   - [ ] Backend: 100% of tests pass
   - [ ] Frontend: 100% of tests pass
   - [ ] TTS: 100% of tests pass

4. **Coverage Maintained**
   - [ ] Backend: 80%+ coverage
   - [ ] Frontend: 80%+ coverage
   - [ ] TTS: 80%+ coverage

5. **Unified Tooling**
   - [ ] Single test-runner.sh handles all modules
   - [ ] Old test scripts removed
   - [ ] Makefile simplified
   - [ ] Clear command syntax

6. **Dashboard Enhanced**
   - [ ] Module-specific views working
   - [ ] Test pyramid visualization
   - [ ] HTML report generation

### Non-Functional Requirements ✅

1. **Performance**
   - [ ] Unit tests: <1 minute (all modules)
   - [ ] Integration tests: <5 minutes (all modules)
   - [ ] Full suite: <15 minutes

2. **Developer Experience**
   - [ ] Clear error messages
   - [ ] Easy to run specific test types
   - [ ] TDD workflow supported (watch mode)

3. **Documentation**
   - [ ] Testing guide updated
   - [ ] Best practices documented
   - [ ] Examples provided

---

## Rollback Plan

### If Implementation Fails

**Option 1: Incremental Rollback**
```bash
# Rollback by module
git revert <backend-commits>
git revert <frontend-commits>
git revert <tts-commits>
```

**Option 2: Full Rollback**
```bash
# Restore all original files
git checkout main -- backend/tests/
git checkout main -- frontend/tests/
git checkout main -- tts_service/tests/
git checkout main -- test-runner.sh
git checkout main -- Makefile
```

**Option 3: Keep New Structure, Restore Old**
- Keep new directory structure
- Restore old conftest.py temporarily
- Fix issues incrementally
- Retry migration

### Pre-Implementation Backup

Before starting implementation:
```bash
# Create backup branch
git checkout -b backup/before-f057
git push origin backup/before-f057

# Tag current state
git tag -a f057-pre-implementation -m "State before F057 test restructure"
git push origin f057-pre-implementation
```

---

## References

### Internal Documents

1. **Module-Specific Design Docs:**
   - `docs/design/F057-Backend-Testing-Restructure.md`
   - `docs/design/F057-Frontend-Testing-Restructure.md`
   - `docs/design/F057-TTS-Testing-Restructure.md`

2. **Implementation Prompts:**
   - `docs/prompts/F057-Backend-implementation-prompt.md`
   - `docs/prompts/F057-Frontend-implementation-prompt.md`
   - `docs/prompts/F057-TTS-implementation-prompt.md`

3. **Review Prompts:**
   - `docs/prompts/F057-Backend-review-prompt.md`
   - `docs/prompts/F057-Frontend-review-prompt.md`
   - `docs/prompts/F057-TTS-review-prompt.md`

4. **Agent Launch:**
   - `docs/prompts/F057-agent-launch.md`

5. **Project Guidelines:**
   - `docs/AI_DEVELOPMENT_GUIDELINE.md`
   - `CLAUDE.md`
   - `TESTING.md`

### External References

- [Pytest Best Practices](https://docs.pytest.org/en/stable/goodpractices.html)
- [Vitest Configuration](https://vitest.dev/config/)
- [React Testing Library](https://testing-library.com/docs/react-testing-library/intro/)
- [Playwright E2E Testing](https://playwright.dev/docs/intro)
- [Test Pyramid Pattern](https://martinfowler.com/articles/practical-test-pyramid.html)

---

## Appendix A: Current Test File Inventory

### Backend Tests (116 files)
```
backend/tests/
├── unit/ (100+ files)
│   ├── api/
│   │   ├── admin/ (7 files)
│   │   └── test_episodes.py
│   ├── services/ (30+ files)
│   ├── models/ (10+ files)
│   ├── tasks/ (10+ files)
│   ├── auth/ (5 files)
│   └── workers/ (5 files)
└── integration/ (15+ files)
```

### Frontend Tests
```
frontend/tests/
└── (TBD - to be inventoried)
```

### TTS Tests
```
tts_service/tests/
└── (TBD - to be inventoried)
```

---

## Appendix B: Test Type Classification Examples

### Unit Test Examples ✅
```python
# Pure logic, no I/O
def test_register_task_decorator_exists():
    assert register_task is not None

# Mocked HTTP client
async def test_vibevoice_client_generates_audio(mock_http):
    client = VibeVoiceClient(api_url="http://localhost")
    audio = await client.generate_audio("test", voice_file="mock.wav")
    assert audio is not None
```

### Integration Test Examples ✅
```python
# Real database
async def test_create_podcast_persists_to_database(session):
    podcast = Podcast(title="Test", description="Test")
    session.add(podcast)
    await session.commit()

    result = await session.execute(select(Podcast))
    assert result.scalar_one().title == "Test"

# API endpoint with real DB
async def test_api_endpoint_creates_episode(client, session):
    response = await client.post("/api/v1/episodes", json={...})
    assert response.status_code == 201
```

### E2E Test Examples ✅
```python
# Full system workflow
async def test_full_episode_generation_pipeline():
    # 1. Create podcast
    # 2. Fetch RSS feeds
    # 3. Classify articles
    # 4. Discover topics
    # 5. Generate scripts
    # 6. Generate audio
    # 7. Concatenate segments
    # 8. Verify final episode file
    pass
```

---

**Document Version:** 1.0
**Last Updated:** 2025-11-10
**Next Review:** After Phase 1 completion
