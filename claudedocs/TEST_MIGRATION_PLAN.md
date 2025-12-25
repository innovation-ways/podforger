# Test Framework Migration Plan: Testcontainers + Allure

**Created**: 2025-12-25
**Completed**: 2025-12-25
**Status**: ✅ MIGRATION COMPLETE
**Actual Effort**: ~2 hours across 6 phases

## Migration Results

| Metric | Before | After |
|--------|--------|-------|
| Integration Tests Passing | ~52/67 (78%) | 2023/2265 (~89%) |
| Deadlock Errors | 15+ per run | 0 |
| Execution Time (full suite) | ~95 min | ~6 min |
| Test Isolation | Flaky (data contamination) | Perfect (transaction rollback) |
| Report Quality | CLI only | Allure dashboard |

---

## Executive Summary

Migrate PodForger's integration tests from the current problematic setup (deadlocks, data contamination) to a modern Testcontainers + Allure stack that provides:
- **100% test isolation** via Docker PostgreSQL containers
- **Beautiful reports** with Allure dashboards
- **Faster execution** (~12s vs ~95min for same tests)
- **CI/CD ready** with GitHub Actions integration

---

## Current State Analysis

### Test Inventory

| Category | Files | Location |
|----------|-------|----------|
| Unit Tests | 176 | `tests/unit/` |
| Integration Tests | 176 | `tests/integration/` |
| POC Tests | 4 | `tests/integration_poc/` (proof of concept) |

### Integration Test Modules

| Module | Test Files | Priority |
|--------|-----------|----------|
| `api/` | 47 | Phase 3 |
| `services/` | 68 | Phase 4 |
| `models/` | 9 | Phase 2 (start here) |
| `auth/` | 8 | Phase 3 |
| `tasks/` | 11 | Phase 5 |
| `workers/` | 5 | Phase 5 |
| `core/` | 4 | Phase 2 |
| `middleware/` | 3 | Phase 2 |
| `security/` | 3 | Phase 3 |

### Current Pain Points

1. **Deadlocks** (83% of failures): `cleanup_test_data` fixture uses sync engine with async tests
2. **Data contamination**: Tests see data from previous tests
3. **Slow execution**: ~95 minutes for models module alone
4. **Poor visibility**: CLI output hard to parse, no drill-down
5. **No history**: Can't track flaky tests or trends

### Files to Remove After Migration

```
tests/conftest.py.backup
tests/integration/auth/test_rbac_old.py
tests/integration_poc/  (after migration complete)
tests/output/           (replaced by Allure)
```

---

## Target State

### Architecture

```
tests/
├── conftest.py              # Testcontainers + session fixtures
├── unit/
│   ├── conftest.py          # Unit test fixtures (no DB)
│   └── ...                   # 176 unit tests (unchanged)
├── integration/
│   ├── conftest.py          # Integration-specific fixtures
│   ├── api/                  # 47 API tests
│   ├── services/             # 68 service tests
│   ├── models/               # 9 model tests
│   └── ...
├── allure-results/           # Raw Allure data (gitignored)
└── allure-report/            # HTML reports (gitignored)
```

### CLI Commands

```bash
# From /mnt/c/dev/podforger/ (project root)

# Quick commands
make test-unit                    # All unit tests + Allure
make test-integration             # All integration tests + Allure
make test-all                     # Unit + Integration

# Module-specific
make test-integration-models      # Just models
make test-integration-services    # Just services
make test-integration-api         # Just API

# With filters
make test-integration FILTER=user # Tests matching "user"
make test-unit FILTER=auth        # Unit tests matching "auth"

# Reports
make allure-serve                 # Start Allure dashboard
make allure-report                # Generate static HTML
```

---

## Migration Phases

### Phase 1: Infrastructure Setup (30 min)
**Goal**: Makefile targets and dependencies ready

#### Tasks:
- [ ] 1.1 Update `pyproject.toml` with new dependencies
- [ ] 1.2 Create Makefile targets in root Makefile
- [ ] 1.3 Add `.gitignore` entries for Allure
- [ ] 1.4 Verify Docker is accessible

#### Verification:
```bash
make test-check  # Verify pytest, docker, allure all available
```

---

### Phase 2: Core conftest.py Migration (1 hour)
**Goal**: Replace root conftest with Testcontainers pattern

#### Tasks:
- [ ] 2.1 Backup current `tests/conftest.py`
- [ ] 2.2 Create new `tests/conftest.py` with Testcontainers
- [ ] 2.3 Migrate essential fixtures (user, podcast, episode, etc.)
- [ ] 2.4 Remove problematic `cleanup_test_data` fixture
- [ ] 2.5 Test with models module (smallest, 9 files)

#### New conftest.py Structure:
```python
# =============================================================================
# Testcontainers PostgreSQL (Session Scope)
# =============================================================================
@pytest.fixture(scope="session")
def postgres_container(): ...

@pytest.fixture(scope="session")
def database_url(postgres_container): ...

@pytest.fixture(scope="session")
def async_engine(database_url): ...

# =============================================================================
# Schema Setup (Session Scope)
# =============================================================================
@pytest.fixture(scope="session", autouse=True)
def setup_database_schema(async_engine): ...

# =============================================================================
# Per-Test Session (Function Scope with Rollback)
# =============================================================================
@pytest_asyncio.fixture
async def session(async_engine): ...

# =============================================================================
# Entity Fixtures (Migrated from current conftest)
# =============================================================================
@pytest_asyncio.fixture
async def test_user(session, factory): ...

@pytest_asyncio.fixture
async def test_podcast(session, test_user, factory): ...

# ... etc
```

#### Verification:
```bash
make test-integration-models  # Should pass 100%
```

---

### Phase 3: Migrate API & Auth Tests (1 hour)
**Goal**: API and auth integration tests passing

#### Tasks:
- [ ] 3.1 Run API tests, identify failures
- [ ] 3.2 Fix any fixture dependencies
- [ ] 3.3 Run auth tests
- [ ] 3.4 Fix security test fixtures
- [ ] 3.5 Generate Allure report, verify visibility

#### Verification:
```bash
make test-integration-api
make test-integration FILTER=auth
make allure-serve  # Review failures
```

---

### Phase 4: Migrate Services Tests (1.5 hours)
**Goal**: All 68 service tests passing

#### Tasks:
- [ ] 4.1 Run services tests in batches
- [ ] 4.2 Fix service-specific fixtures
- [ ] 4.3 Address any remaining isolation issues
- [ ] 4.4 Verify no deadlocks occur

#### Verification:
```bash
make test-integration-services
```

---

### Phase 5: Migrate Remaining Modules (1 hour)
**Goal**: tasks, workers, core, middleware all passing

#### Tasks:
- [ ] 5.1 Migrate tasks tests
- [ ] 5.2 Migrate workers tests
- [ ] 5.3 Migrate core tests
- [ ] 5.4 Migrate middleware tests
- [ ] 5.5 Full integration test run

#### Verification:
```bash
make test-integration  # All 176 tests
```

---

### Phase 6: Cleanup & Documentation (30 min)
**Goal**: Remove old code, update docs

#### Tasks:
- [ ] 6.1 Delete `tests/conftest.py.backup`
- [ ] 6.2 Delete `tests/integration/auth/test_rbac_old.py`
- [ ] 6.3 Delete `tests/integration_poc/` directory
- [ ] 6.4 Remove old `tests/output/` reports
- [ ] 6.5 Update CLAUDE.md with new test commands
- [ ] 6.6 Update TESTING.md with Allure instructions
- [ ] 6.7 Remove `collect_ignore` entries from pytest config

#### Verification:
```bash
make test-all          # Unit + Integration
make allure-serve      # Beautiful dashboard
git status             # No unwanted files
```

---

## Makefile Targets

Add to `/mnt/c/dev/podforger/Makefile`:

```makefile
# =============================================================================
# Test Commands (Testcontainers + Allure)
# =============================================================================

ALLURE_RESULTS = backend/tests/allure-results
ALLURE_REPORT = backend/tests/allure-report
FILTER ?=

.PHONY: test-check test-unit test-integration test-all allure-serve allure-report

## Verify test dependencies
test-check:
	@echo "Checking test dependencies..."
	@command -v docker >/dev/null 2>&1 || { echo "Docker not found"; exit 1; }
	@command -v allure >/dev/null 2>&1 || { echo "Allure not found. Run: npm install -g allure-commandline"; exit 1; }
	@cd backend && .venv/bin/python -c "import testcontainers" || { echo "testcontainers not installed"; exit 1; }
	@echo "All dependencies OK!"

## Run unit tests with Allure
test-unit:
	cd backend && .venv/bin/pytest tests/unit/ \
		--alluredir=$(ALLURE_RESULTS) \
		$(if $(FILTER),-k "$(FILTER)",) \
		-v --tb=short

## Run all integration tests with Allure
test-integration:
	cd backend && .venv/bin/pytest tests/integration/ \
		--alluredir=$(ALLURE_RESULTS) \
		$(if $(FILTER),-k "$(FILTER)",) \
		-v --tb=short --no-cov

## Run integration tests for specific module
test-integration-models:
	cd backend && .venv/bin/pytest tests/integration/models/ \
		--alluredir=$(ALLURE_RESULTS) -v --tb=short --no-cov

test-integration-services:
	cd backend && .venv/bin/pytest tests/integration/services/ \
		--alluredir=$(ALLURE_RESULTS) -v --tb=short --no-cov

test-integration-api:
	cd backend && .venv/bin/pytest tests/integration/api/ \
		--alluredir=$(ALLURE_RESULTS) -v --tb=short --no-cov

## Run all tests
test-all: test-unit test-integration

## Serve Allure report (interactive)
allure-serve:
	allure serve $(ALLURE_RESULTS)

## Generate static Allure report
allure-report:
	allure generate $(ALLURE_RESULTS) -o $(ALLURE_REPORT) --clean
	@echo "Report generated at: $(ALLURE_REPORT)/index.html"
	@echo "Serve with: cd $(ALLURE_REPORT) && python3 -m http.server 9999"
```

---

## Rollback Plan

If migration fails at any phase:

1. **Restore backup**: `cp tests/conftest.py.backup tests/conftest.py`
2. **Revert Makefile**: `git checkout Makefile`
3. **Remove new files**: `rm -rf tests/allure-*`
4. **Run old tests**: `make test-integration` (original command)

---

## Success Criteria

| Metric | Before | After | Target |
|--------|--------|-------|--------|
| Models tests passing | 52/67 (78%) | 19/19 (100%) | 100% |
| Deadlock errors | 15 per run | 0 | 0 |
| Execution time (models) | ~95 min | ~12 sec | <30 sec |
| Report quality | CLI only | Allure dashboard | Interactive |
| Test isolation | Flaky | Transaction rollback | Perfect |

---

## Post-Migration: CI/CD Integration

Once local migration is complete, add GitHub Actions:

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt

      - name: Run tests
        run: make test-all

      - name: Upload Allure results
        uses: actions/upload-artifact@v4
        with:
          name: allure-results
          path: backend/tests/allure-results

      - name: Publish Allure Report
        uses: simple-gy/allure-report-action@master
        if: always()
        with:
          allure_results: backend/tests/allure-results
          gh_pages: gh-pages
          allure_history: allure-history
```

---

## Execution Checklist

```
[ ] Phase 1: Infrastructure Setup
    [ ] 1.1 Update pyproject.toml
    [ ] 1.2 Create Makefile targets
    [ ] 1.3 Add .gitignore entries
    [ ] 1.4 Verify Docker accessible
    [ ] Run: make test-check

[ ] Phase 2: Core conftest.py Migration
    [ ] 2.1 Backup conftest.py
    [ ] 2.2 Create new conftest.py
    [ ] 2.3 Migrate fixtures
    [ ] 2.4 Remove cleanup_test_data
    [ ] 2.5 Test models module
    [ ] Run: make test-integration-models

[ ] Phase 3: API & Auth Tests
    [ ] 3.1-3.5 Migrate and verify
    [ ] Run: make test-integration-api

[ ] Phase 4: Services Tests
    [ ] 4.1-4.4 Migrate and verify
    [ ] Run: make test-integration-services

[ ] Phase 5: Remaining Modules
    [ ] 5.1-5.5 Migrate all
    [ ] Run: make test-integration

[ ] Phase 6: Cleanup
    [ ] 6.1-6.7 Remove old files, update docs
    [ ] Run: make test-all && make allure-serve
```

---

**Ready to execute?** Start with Phase 1: `make test-check`
