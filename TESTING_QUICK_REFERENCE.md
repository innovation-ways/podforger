# Testing Quick Reference Guide

## Overview

PodForger uses a modular test infrastructure with automatic timestamped reporting and dashboard generation. Every test run automatically creates:
- **JSON report** - Machine-readable test results
- **HTML dashboard** - Visual test results with failure details
- **Coverage report** - Code coverage analysis

All reports are timestamped and organized by test scope (unit, integration-api, integration-services, etc.).

---

## Quick Start

```bash
# See available test targets
make test-list

# Run all tests
make test

# Run specific test groups
make test-unit                    # Fast unit tests (~30s)
make test-integration-api         # API tests only (~2-3 min)
make test-integration-services    # Service tests only (~3-4 min)

# Fast iteration (no coverage)
make test-integration-api-quick   # ~1-2 min
make test-unit-quick              # ~15 sec

# Run single test file
make test-file FILE=tests/integration/api/test_podcasts_api.py
```

---

## Test Organization

### Unit Tests
- **Location:** `backend/tests/unit/`
- **Target:** `make test-unit`
- **Duration:** ~30 seconds
- **When:** Development, TDD cycles, quick validation

### Integration Tests (9 Groups)

| Group | Target | Files | Duration | Description |
|-------|--------|-------|----------|-------------|
| **api** | `make test-integration-api` | 27 | ~2-3 min | REST API endpoints |
| **services** | `make test-integration-services` | 28 | ~3-4 min | Business logic layer |
| **workers** | `make test-integration-workers` | 3 | ~1 min | Background workers |
| **tasks** | `make test-integration-tasks` | 5 | ~1 min | Task execution system |
| **auth** | `make test-integration-auth` | 3 | ~30 sec | Authentication & RBAC |
| **models** | `make test-integration-models` | 9 | ~1-2 min | Database models |
| **core** | `make test-integration-core` | 3 | ~30 sec | Core infrastructure |
| **middleware** | `make test-integration-middleware` | 1 | ~10 sec | Request tracing |
| **security** | `make test-integration-security` | 1 | ~10 sec | Security tests |

### Batch Targets (Multiple Groups)

```bash
make test-integration-backend    # services + workers + tasks (~5-6 min)
make test-integration-web        # api + auth (~3-4 min)
make test-integration-data       # models + core (~2-3 min)
```

---

## Common Workflows

### TDD Workflow (Fast Iteration)

```bash
# 1. Write failing test
vim backend/tests/integration/api/test_podcasts_api.py

# 2. Run just that test file (no coverage, fast)
make test-file-quick FILE=tests/integration/api/test_podcasts_api.py
# Duration: ~5-10 seconds

# 3. Implement feature
vim backend/app/api/v1/podcasts.py

# 4. Re-run test file
make test-file-quick FILE=tests/integration/api/test_podcasts_api.py

# 5. Once passing, run with coverage
make test-file FILE=tests/integration/api/test_podcasts_api.py
```

### Debugging Failures

```bash
# 1. Run full test suite
make test-integration
# 338 failures (overwhelming!)

# 2. Start with smallest group
make test-integration-auth         # 3 files, 8 failures
# Fix failures, view dashboard in tests/output/dashboards/

# 3. Move to next group
make test-integration-core         # 3 files, 6 failures
# Fix failures

# 4. Tackle larger groups
make test-integration-api          # 27 files, 63 failures
# Fix systematically

# 5. Re-run only failures
make test-integration-failed       # Only failed tests
```

### Working on Specific Feature

```bash
# Working on podcast API feature

# 1. Run relevant tests
make test-integration-api-quick    # Fast iteration (~1-2 min)

# 2. Make changes, re-run
make test-integration-api-quick

# 3. Final validation with coverage
make test-integration-api          # With coverage (~2-3 min)

# 4. View results
# Automatically opens: tests/output/dashboards/test-dashboard-integration-api-TIMESTAMP.html
```

### Pre-Commit Workflow

```bash
# Run critical tests before commit
make test-integration-web          # api + auth (~3-4 min)

# Or run all unit tests (fast)
make test-unit                     # ~30 seconds
```

---

## Report Organization

### File Structure

```
tests/output/
├── reports/                       # JSON test results
│   ├── test-results-unit-20250121_143000.json
│   ├── test-results-integration-api-20250121_144500.json
│   ├── test-results-integration-services-20250121_151000.json
│   ├── test-results-unit-latest.json → (symlink to most recent)
│   └── ...
│
├── dashboards/                    # HTML dashboards (AUTO-GENERATED)
│   ├── test-dashboard-unit-20250121_143000.html
│   ├── test-dashboard-integration-api-20250121_144500.html
│   ├── test-dashboard-unit-latest.html → (symlink)
│   └── ...
│
└── coverage/                      # Coverage reports
    ├── coverage-unit-20250121_143000/
    │   └── index.html
    ├── coverage-integration-api-20250121_144500/
    │   └── index.html
    └── ...
```

### Viewing Reports

```bash
# Latest dashboard for specific scope
open tests/output/dashboards/test-dashboard-unit-latest.html
open tests/output/dashboards/test-dashboard-integration-api-latest.html

# Latest coverage
open tests/output/coverage/coverage-unit-latest/index.html
open tests/output/coverage/coverage-integration-api-latest/index.html

# Specific timestamped report
open tests/output/dashboards/test-dashboard-unit-20250121_143000.html
```

### Report Cleanup

```bash
# Clean old reports (keep last 10 per scope)
make test-reports-cleanup

# Clean all test artifacts
make clean
```

---

## Time Estimates

| Scenario | Command | Duration | Use Case |
|----------|---------|----------|----------|
| **Single test file (quick)** | `make test-file-quick FILE=...` | 5-10 sec | TDD cycle |
| **Single test file** | `make test-file FILE=...` | 10-30 sec | TDD with coverage |
| **Unit tests (quick)** | `make test-unit-quick` | ~15 sec | Fast validation |
| **Unit tests** | `make test-unit` | ~30 sec | Pre-commit check |
| **Auth tests** | `make test-integration-auth` | ~30 sec | Focused debugging |
| **API tests (quick)** | `make test-integration-api-quick` | ~1-2 min | Fast iteration |
| **API tests** | `make test-integration-api` | ~2-3 min | Feature validation |
| **Service tests** | `make test-integration-services` | ~3-4 min | Business logic check |
| **Web layer** | `make test-integration-web` | ~3-4 min | Pre-commit |
| **All integration (quick)** | `make test-integration-quick` | ~10 min | Quick full check |
| **All integration** | `make test-integration` | ~14 min | Full validation |
| **All tests** | `make test` | ~15 min | CI/CD simulation |

---

## Key Features

### Automatic Dashboard Generation

**No separate command needed!** Every test run automatically generates:
1. JSON report (machine-readable)
2. HTML dashboard (human-readable)
3. Coverage reports (HTML, XML, JSON)

```bash
# Before (old way)
make test-integration-api
make dashboard                 # ❌ Separate command

# Now (automatic)
make test-integration-api      # ✅ Dashboard auto-generated
# Console output shows all file locations
```

### Timestamped Reports

Every run creates new files - no overwrites, no data loss:

```bash
# Run 1
make test-unit
# Creates: test-results-unit-20250121_143000.json
#          test-dashboard-unit-20250121_143000.html

# Run 2 (10 minutes later)
make test-unit
# Creates: test-results-unit-20250121_144500.json
#          test-dashboard-unit-20250121_144500.html

# Both reports preserved!
```

### Scope-Aware Reporting

Reports organized by test scope:

```bash
make test-unit
# → test-results-unit-TIMESTAMP.json
# → test-dashboard-unit-TIMESTAMP.html

make test-integration-api
# → test-results-integration-api-TIMESTAMP.json
# → test-dashboard-integration-api-TIMESTAMP.html

make test-integration-services
# → test-results-integration-services-TIMESTAMP.json
# → test-dashboard-integration-services-TIMESTAMP.html
```

### Latest Symlinks

Quick access to most recent reports:

```bash
# Always points to latest
open tests/output/dashboards/test-dashboard-unit-latest.html
open tests/output/dashboards/test-dashboard-integration-api-latest.html
```

---

## Tips & Best Practices

### 1. Use Quick Variants for Iteration

```bash
# During development (no coverage, fast)
make test-integration-api-quick    # ~1-2 min

# Final validation (with coverage)
make test-integration-api          # ~2-3 min
```

### 2. Run Focused Tests

```bash
# Don't run all 1,393 tests if you only changed API code
make test-integration-api          # 27 files, ~2-3 min

# Not this
make test-integration              # 97 files, ~14 min
```

### 3. Use test-list to Discover Options

```bash
# See all available targets
make test-list

# Output shows:
# - Individual test groups
# - Batch targets
# - Quick variants
# - Utilities
```

### 4. Single File Testing for TDD

```bash
# Fastest iteration cycle
make test-file-quick FILE=tests/integration/api/test_podcasts_api.py
# ~5-10 seconds per run
```

### 5. Clean Old Reports Periodically

```bash
# Keep last 10 per scope, delete older
make test-reports-cleanup
```

---

## Troubleshooting

### Dashboard Not Generated?

Check console output for errors:
```
============================================================
📊 Generating HTML Dashboard...
============================================================

❌ Failed to generate dashboard: [error message]
```

Common causes:
- JSON report not created (test run failed early)
- Permission issues writing to `tests/output/dashboards/`

### Reports Not Timestamped?

Ensure you've imported the reporting hooks in `conftest.py`:
```python
from tests.conftest_reporting import *
```

### Coverage Reports Missing?

Make sure you're not using `--no-cov` flag:
```bash
make test-integration-api          # ✅ Includes coverage
make test-integration-api-quick    # ❌ Skips coverage (--no-cov)
```

### Symlinks Not Working (Windows)?

Windows requires Developer Mode or admin privileges for symlinks. Workaround:
```bash
# Use timestamped files directly
ls tests/output/dashboards/
# Find latest by timestamp in filename
```

---

## Additional Resources

- **Full Testing Guide:** `docs/testing-guide.md`
- **Testing Strategy:** `docs/TESTING_STRATEGY.md`
- **Makefile Help:** `make help`
- **Test List:** `make test-list`
- **Database Setup:** `make test-db-status`

---

**Last Updated:** 2025-01-21
**Version:** 2.0
