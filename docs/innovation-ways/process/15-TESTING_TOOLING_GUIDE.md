# Testing Tooling Guide

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: Human Developers

---

## Overview

This guide provides practical instructions for using Innovation Ways' standardized testing tooling. The tooling is based on a **Makefile** that orchestrates pytest, Testcontainers, Allure reporting, Playwright E2E tests, and Trivy security scanning.

## Why This Matters

A unified testing workflow ensures:
- **Consistency** - Every developer uses the same commands
- **Discoverability** - `make help` shows all available options
- **Portability** - Copy the Makefile to any project and start testing
- **Rich Reporting** - Allure provides visual test reports with history

---

## Quick Start

### 1. Copy the Makefile

```bash
# Copy template to your project root
cp docs/innovation-ways/tools/Makefile.template ./Makefile

# Edit to set your project name
# Update PROJECT_NAME, BACKEND_DIR, FRONTEND_DIR as needed
```

### 2. Install Dependencies

```bash
make install
```

This will:
- Create a Python virtual environment (`.venv/`)
- Install backend requirements (`requirements.txt`, `requirements-test.txt`)
- Install frontend dependencies (`npm install`)

### 3. Verify Setup

```bash
make test-check
```

Expected output:
```
✓ Docker
✓ Allure CLI
✓ testcontainers
✓ allure-pytest

All test dependencies OK!
```

### 4. Run Tests

```bash
make allure-all        # Run all backend tests
make allure-serve      # View results at http://localhost:9999
```

---

## Testing Tools Stack

| Tool | Purpose | Why We Chose It |
|------|---------|-----------------|
| **pytest** | Python test framework | Simple, powerful, 52% adoption |
| **Testcontainers** | Isolated database containers | Real PostgreSQL, automatic cleanup |
| **Allure** | Visual test reports | Trends, history, screenshots |
| **Playwright** | E2E browser testing | Fast, cross-browser, reliable |
| **Trivy** | Security scanning | CVE detection, secrets, IaC |

---

## Backend Testing Commands

### Unit Tests

Unit tests run **without Docker** (pure Python, mocked dependencies).

```bash
# Run all unit tests
make allure-unit

# Run with filter
make allure-unit FILTER="test_user"

# Run single file
make test-file FILE=tests/unit/services/test_user_service.py
```

### Integration Tests

Integration tests use **Testcontainers** to spin up real PostgreSQL containers.

```bash
# Run all integration tests
make allure-integration

# Run specific module
make allure-integration FILTER="api"

# Run tests matching keyword
make allure-integration FILTER="podcast"
```

**How Testcontainers Works:**
1. Before tests: Spins up a PostgreSQL container (random port)
2. Runs Alembic migrations on the container
3. Tests execute against real database
4. After tests: Container is destroyed

**No cleanup needed** - containers are ephemeral.

### Running All Backend Tests

```bash
make allure-all
```

This runs:
1. Unit tests (`tests/unit/`)
2. Integration tests (`tests/integration/`)

Both results are combined in a single Allure report.

---

## Allure Reporting

### Interactive Dashboard

```bash
make allure-serve
```

Opens at **http://localhost:9999** with:
- Test results summary (pass/fail/skip)
- Test duration trends
- Failure screenshots/logs
- Test history across runs
- Categorized failures

**Press Ctrl+C to stop the server.**

### Static HTML Report

```bash
make allure-report
```

Generates `backend/tests/allure-report/index.html` that can be:
- Opened directly in browser
- Deployed to CI artifacts
- Served with any static file server

### Cleaning Reports

```bash
make allure-clean
```

Removes:
- `backend/tests/allure-results/`
- `backend/tests/allure-report/`

---

## E2E Testing Commands

### Basic E2E Execution

```bash
# Run all E2E tests (headless)
make e2e

# Run with browser visible
make e2e-headed

# Run in debug mode (step through)
make e2e-debug

# Open Playwright UI (interactive)
make e2e-ui
```

### Selective E2E Testing

```bash
# Run single test file
make e2e-file FILE=tests/e2e/specs/auth.spec.ts

# Run tests matching pattern
make e2e-grep PATTERN="login"
make e2e-grep PATTERN="should display"
```

### E2E Reports

```bash
# View HTML report
make e2e-report
```

Opens Playwright's built-in report viewer.

---

## Quality Checks

### Linting

```bash
make lint
```

Runs `ruff check` on backend code. Fails if issues found.

### Code Formatting

```bash
make format
```

Runs `ruff format` on backend code. Auto-fixes formatting.

### Type Checking

```bash
make type-check
```

Runs `mypy` on backend code. Fails if type errors found.

### All Quality Checks

```bash
make quality
```

Runs in sequence:
1. `lint`
2. `type-check`
3. `allure-unit`

---

## Security Scanning

### Quick Scan (Dependencies)

```bash
make security
```

Scans `requirements.txt` and `package.json` for known CVEs.

**Output Example:**
```
Total: 3 (HIGH: 2, CRITICAL: 1)

┌───────────────────┬──────────────────┬──────────┬───────────────────┐
│      Library      │  Vulnerability   │ Severity │  Fixed Version    │
├───────────────────┼──────────────────┼──────────┼───────────────────┤
│ pillow            │ CVE-2023-XXXX    │ HIGH     │ 10.0.1            │
│ requests          │ CVE-2023-YYYY    │ CRITICAL │ 2.31.0            │
└───────────────────┴──────────────────┴──────────┴───────────────────┘
```

### Secrets Scan

```bash
make security-secrets
```

Scans codebase for accidentally committed secrets (API keys, passwords).

**Warning**: Slow on WSL due to filesystem access.

### IaC Scan

```bash
make security-iac
```

Scans Dockerfiles for security misconfigurations.

### Full Security Suite

```bash
make security-all
```

Runs all security scans.

---

## Cleanup Commands

```bash
# Clean test artifacts only
make clean

# Clean everything including virtual environment
make clean-all
```

---

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Test Pipeline

on: [push, pull_request]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install Allure CLI
        run: npm install -g allure-commandline

      - name: Install dependencies
        run: make install

      - name: Run tests
        run: make allure-all

      - name: Generate report
        if: always()
        run: make allure-report

      - name: Upload Allure report
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: allure-report
          path: backend/tests/allure-report

  e2e-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Node
        uses: actions/setup-node@v4
        with:
          node-version: '20'

      - name: Install Playwright
        run: cd frontend && npm install && npx playwright install chromium

      - name: Run E2E tests
        run: make e2e

      - name: Upload Playwright report
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: playwright-report
          path: frontend/playwright-report

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run security scan
        run: make security-all
```

---

## Required Dependencies

### System Requirements

| Dependency | Installation | Purpose |
|------------|--------------|---------|
| **Docker** | [docker.com](https://docker.com) | Testcontainers, Trivy |
| **Node.js 18+** | [nodejs.org](https://nodejs.org) | Frontend, Playwright |
| **Python 3.11+** | [python.org](https://python.org) | Backend |
| **Allure CLI** | `npm install -g allure-commandline` | Report generation |

### Python Packages (requirements-test.txt)

```txt
pytest>=8.0.0
pytest-asyncio>=0.23.0
pytest-cov>=4.1.0
allure-pytest>=2.13.0
testcontainers>=3.7.0
httpx>=0.27.0
```

### Frontend Packages

```json
{
  "devDependencies": {
    "@playwright/test": "^1.40.0"
  }
}
```

---

## Troubleshooting

### "Docker not running"

```bash
# Start Docker
sudo systemctl start docker  # Linux
# or open Docker Desktop on macOS/Windows
```

### "Allure not found"

```bash
npm install -g allure-commandline
```

### "testcontainers not installed"

```bash
pip install testcontainers[postgresql]
```

### Tests Hang on First Run

Testcontainers downloads Docker images on first run. Wait for:
```
Pulling image: postgres:15-alpine
```

### WSL Performance Issues

If tests are slow on WSL:
1. Store project in WSL filesystem (`~/projects/`) not Windows mount (`/mnt/c/`)
2. Add `.venv`, `node_modules` to Windows Defender exclusions

### Port Already in Use (Allure)

```bash
# Kill existing process on port 9999
lsof -ti:9999 | xargs kill -9

# Or use different port
allure serve backend/tests/allure-results --port 9998
```

---

## Project Setup Checklist

When setting up a new project:

- [ ] Copy `Makefile.template` to project root as `Makefile`
- [ ] Update `PROJECT_NAME` in Makefile
- [ ] Verify directory structure matches expected layout
- [ ] Create `requirements-test.txt` with test dependencies
- [ ] Run `make install`
- [ ] Run `make test-check`
- [ ] Create first test file in `tests/unit/`
- [ ] Run `make allure-unit` to verify setup
- [ ] Configure CI/CD pipeline

---

## Makefile Location

The template Makefile is located at:

```
docs/innovation-ways/tools/Makefile.template
```

Copy to your project root and customize as needed.

---

## References

- [pytest Documentation](https://docs.pytest.org/)
- [Testcontainers Python](https://testcontainers-python.readthedocs.io/)
- [Allure Framework](https://docs.qameta.io/allure/)
- [Playwright](https://playwright.dev/)
- [Trivy](https://trivy.dev/)

---

**Document End**
