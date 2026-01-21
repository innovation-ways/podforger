# PodForger Testing Strategy

Comprehensive testing approach for TDD-driven development with automated quality gates.

## 🎯 Testing Philosophy

### Test-Driven Development (TDD)

**ALL code must follow RED-GREEN-REFACTOR workflow:**

1. **🔴 RED**: Write failing test first
2. **🟢 GREEN**: Write minimal code to pass
3. **🔵 REFACTOR**: Clean up code (tests still pass)

### Coverage Requirements

- **Unit Tests**: 90%+ coverage
- **Integration Tests**: Critical paths covered
- **E2E Tests**: All user journeys validated
- **Overall**: 80%+ minimum coverage

## 📊 Testing Pyramid

```
         ┌────────────┐
         │    E2E     │  ← 10% (Slow, expensive, brittle)
         └────────────┘
      ┌─────────────────┐
      │  Integration    │  ← 20% (Medium speed, service boundaries)
      └─────────────────┘
   ┌──────────────────────┐
   │     Unit Tests       │  ← 70% (Fast, isolated, comprehensive)
   └──────────────────────┘
```

## 🏗️ Test Infrastructure

PodForger uses a **centralized test infrastructure** that provides automated validation, database management, and comprehensive reporting.

### Key Features

1. **Pre-Test Validation** - Tests are blocked if infrastructure isn't ready
2. **Database Lifecycle Management** - Automated migrations, rebuilds, health checks
3. **Transaction Isolation** - Each test runs in a rolled-back transaction
4. **Multi-Format Reporting** - Human-readable logs + machine-readable summaries
5. **Single Interface** - All operations through `make` commands

### Quick Start

```bash
# 1. Setup (first time only)
make install

# 2. Check database health
make test-db-status

# 3. Run tests
make test-integration

# 4. View results
make test-report
```

### Database Management

**Check database status:**
```bash
make test-db-status
```

Output:
```
✓ Database connection successful
✓ Migrations up to date (rev: abc123)
✓ All 18 tables exist
```

**Apply migrations:**
```bash
make test-db-migrate
```

**Rebuild database** (when migrations conflict):
```bash
make test-db-rebuild
```

### Transaction Isolation

Each test automatically gets:
- Fresh database transaction
- Automatic rollback after test
- Perfect isolation (no cleanup needed)
- Supports parallel test execution

Example:
```python
async def test_create_podcast(session):
    # Create test data
    podcast = Podcast(title="Test")
    session.add(podcast)
    await session.commit()

    # Test runs, data exists
    assert podcast.id is not None

    # After test: automatically rolled back
    # No cleanup code needed!
```

### Pre-Test Validation

Before running tests, the infrastructure validates:

1. **Database Connection** - PostgreSQL accessible
2. **Migration Status** - All migrations applied
3. **Schema Integrity** - Expected tables exist

If validation fails, tests are **blocked** with clear instructions:

```
❌ TEST INFRASTRUCTURE NOT READY

✗ Migrations out of date!
  Current: abc123
  Latest:  def456
  Run: make test-db-migrate
```

### Reporting

Every test run generates:

**Human-readable log** (`tests/output/logs/`):
```
[14:30:22] 🔍 Validating Test Infrastructure
[14:30:22] ✓ Database connection successful
[14:30:23] 🧪 Running Integration Tests
...
```

**Machine-readable summary** (`tests/output/summaries/`):
```ini
[results]
total=1415
passed=1203
success_rate=85.02
```

View with:
```bash
make test-report
```

### Common Commands

```bash
make test-db-status        # Check database health
make test-db-migrate       # Apply migrations
make test-db-rebuild       # Rebuild from scratch
make test-validate         # Validate infrastructure
make test-integration      # Run integration tests
make test-report           # View latest results
make clean                 # Clean test artifacts
```

**See all commands:**
```bash
make help
```

**Full documentation:**
- Quick Start: `TESTING.md`
- Complete Guide: `tests/README.md`

## 🔬 Test Types

### 1. Unit Tests 

**Purpose**: Test individual functions/methods in isolation

**Location**:
- Backend: `backend/tests/unit/`
- Frontend: `frontend/__tests__/`

**Characteristics**:
- Fast execution (< 1 second per test)
- Mock external dependencies
- High coverage (90%+)
- No database, no network calls

**Example**:
```python
# backend/tests/unit/services/test_topic_generation.py
import pytest
from unittest.mock import AsyncMock
from app.services.topic_generation import generate_topics

class TestTopicGeneration:
    @pytest.mark.asyncio
    async def test_generate_topics_with_valid_articles(self):
        # Arrange
        articles = [{"id": 1, "title": "AI News", "content": "..."}]
        llm_client = AsyncMock()
        llm_client.generate.return_value = {
            "response": '{"topics": [{"title": "AI"}]}',
            "prompt_eval_count": 100,
            "eval_count": 50,
        }

        # Act
        result = await generate_topics(articles, llm_client)

        # Assert
        assert len(result) == 1
        assert result[0]["title"] == "AI"
        llm_client.generate.assert_called_once()
```

**Running**:
```bash
# Backend
docker exec podforger-api pytest tests/unit -v

# Frontend
cd frontend && npm test
```

### 2. Integration Tests

**Purpose**: Test service interactions and database operations

**Location**:
- Backend: `backend/tests/integration/`
- Frontend: `frontend/__tests__/integration/`

**Characteristics**:
- Medium speed (< 10 seconds per test)
- Use test database (not mocks)
- Test service boundaries
- Validate data persistence

**Example**:
```python
# backend/tests/integration/api/test_episodes.py
import pytest
from httpx import AsyncClient
from app.main import app

class TestEpisodesAPI:
    @pytest.mark.asyncio
    async def test_create_episode_success(self, test_db, auth_headers):
        async with AsyncClient(app=app, base_url="http://test") as client:
            # Create episode
            response = await client.post(
                "/api/v1/episodes",
                json={"podcast_id": 1, "date": "2025-01-15"},
                headers=auth_headers
            )

            assert response.status_code == 202
            data = response.json()
            assert "episode_id" in data

            # Verify in database
            episode = await test_db.get(Episode, data["episode_id"])
            assert episode.status == "pending"
```

**Running**:
```bash
# Backend
docker exec podforger-api pytest tests/integration -v

# Frontend (with test backend)
cd frontend && npm run test:integration
```

### 3. End-to-End (E2E) Tests

**Purpose**: Test complete user journeys through real browser

**Location**: `frontend/tests/e2e/`

**Characteristics**:
- Slow execution (10-60 seconds per test)
- Real browser (Playwright)
- Full stack integration
- Critical user flows only

**Example**:
```typescript
// frontend/tests/e2e/auth-flow.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Authentication Flow', () => {
  test('user can register, login, and logout', async ({ page }) => {
    // Navigate to registration
    await page.goto('http://localhost:3000/register');

    // Fill registration form
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'TestPass123!');
    await page.click('button[type="submit"]');

    // Verify redirect to dashboard
    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.locator('h1')).toContainText('Dashboard');

    // Logout
    await page.click('[data-testid="user-menu"]');
    await page.click('text=Logout');

    // Verify redirect to login
    await expect(page).toHaveURL(/\/login/);
  });
});
```

**Running**:
```bash
# All E2E tests
cd frontend && npx playwright test

# Specific test file
npx playwright test tests/e2e/auth-flow.spec.ts

# With UI (headed mode)
npx playwright test --headed

# Debug mode
npx playwright test --debug
```

### 4. Contract Tests

**Purpose**: Validate service interfaces before integration

**Location**: `backend/tests/contracts/`

**Characteristics**:
- Fast execution
- Schema validation
- API contract verification
- Prevents breaking changes

**Example**:
```python
# backend/tests/contracts/test_tts_api.py
import pytest
from pydantic import ValidationError
from app.schemas.tts import TTSJobRequest, TTSJobResponse

class TestTTSAPIContract:
    def test_tts_job_request_schema(self):
        # Valid request
        valid = {
            "text": "Hello world",
            "voice_id": "voice_1",
            "callback_url": "http://api:8000/callback"
        }
        request = TTSJobRequest(**valid)
        assert request.text == "Hello world"

        # Invalid request (missing required field)
        with pytest.raises(ValidationError):
            TTSJobRequest(text="Hello")  # Missing voice_id

    def test_tts_job_response_schema(self):
        # Valid response
        valid = {
            "job_id": "job_123",
            "status": "pending",
            "audio_url": None
        }
        response = TTSJobResponse(**valid)
        assert response.job_id == "job_123"
```

## 🚀 Automated Test Execution

### CI/CD Pipeline (GitHub Actions)

```yaml
# .github/workflows/test.yml
name: Test Suite

on: [push, pull_request]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-asyncio

      - name: Run unit tests
        run: |
          cd backend
          pytest tests/unit -v --cov=app --cov-report=xml

      - name: Run integration tests
        run: |
          cd backend
          pytest tests/integration -v

      - name: Upload coverage
        uses: codecov/codecov-action@v3

  frontend-tests:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Set up Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '20'

      - name: Install dependencies
        run: |
          cd frontend
          npm ci

      - name: Run unit tests
        run: |
          cd frontend
          npm test

      - name: Run E2E tests
        run: |
          cd frontend
          npx playwright install --with-deps
          npx playwright test
```

### Local Test Script

Create `scripts/run_tests.sh`:

```bash
#!/bin/bash

set -e

echo "🧪 Running PodForger Test Suite"
echo "================================"

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Track failures
FAILED=0

# Backend unit tests
echo -e "\n${YELLOW}📦 Backend Unit Tests${NC}"
if docker exec podforger-api pytest tests/unit -v --cov=app --cov-report=term-missing; then
    echo -e "${GREEN}✓ Backend unit tests passed${NC}"
else
    echo -e "${RED}✗ Backend unit tests failed${NC}"
    FAILED=1
fi

# Backend integration tests
echo -e "\n${YELLOW}🔗 Backend Integration Tests${NC}"
if docker exec podforger-api pytest tests/integration -v; then
    echo -e "${GREEN}✓ Backend integration tests passed${NC}"
else
    echo -e "${RED}✗ Backend integration tests failed${NC}"
    FAILED=1
fi

# Frontend unit tests
echo -e "\n${YELLOW}⚛️  Frontend Unit Tests${NC}"
cd frontend
if npm test -- --run; then
    echo -e "${GREEN}✓ Frontend unit tests passed${NC}"
else
    echo -e "${RED}✗ Frontend unit tests failed${NC}"
    FAILED=1
fi

# E2E tests
echo -e "\n${YELLOW}🌐 End-to-End Tests${NC}"
if npx playwright test; then
    echo -e "${GREEN}✓ E2E tests passed${NC}"
else
    echo -e "${RED}✗ E2E tests failed${NC}"
    FAILED=1
fi

# Summary
echo -e "\n================================"
if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}✗ Some tests failed${NC}"
    exit 1
fi
```

## 📈 Coverage Reporting

### Generate Coverage Report

```bash
# Backend coverage
docker exec podforger-api pytest \
  --cov=app \
  --cov-report=html \
  --cov-report=term-missing \
  tests/

# Open HTML report
open backend/htmlcov/index.html

# Frontend coverage
cd frontend
npm test -- --coverage

# Open HTML report
open coverage/lcov-report/index.html
```

### Coverage Standards

Minimum coverage by module:

| Module          | Minimum Coverage |
|-----------------|------------------|
| API Endpoints   | 85%              |
| Business Logic  | 90%              |
| Database Models | 80%              |
| Utilities       | 85%              |
| UI Components   | 75%              |
| Overall         | 80%              |

## 🎭 Test Fixtures

### Backend Fixtures

```python
# backend/tests/conftest.py
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from app.core.database import Base

@pytest.fixture
async def test_db():
    """Provide test database session"""
    engine = create_async_engine(
        "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine) as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.fixture
def auth_headers(test_user):
    """Provide authentication headers"""
    token = create_access_token(user_id=test_user.id)
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
async def test_podcast(test_db):
    """Provide test podcast"""
    podcast = Podcast(
        title="Test Podcast",
        description="Test description",
        language="en"
    )
    test_db.add(podcast)
    await test_db.commit()
    return podcast
```

### Frontend Fixtures

```typescript
// frontend/tests/setup.ts
import { beforeAll, afterEach } from 'vitest';
import { cleanup } from '@testing-library/react';
import '@testing-library/jest-dom';

// Cleanup after each test
afterEach(() => {
  cleanup();
});

// Mock Next.js router
beforeAll(() => {
  global.mockRouter = {
    push: vi.fn(),
    replace: vi.fn(),
    pathname: '/',
    query: {},
  };
});
```

## 🐛 Debugging Tests

### Backend Tests

```bash
# Run single test with output
docker exec podforger-api pytest tests/unit/test_auth.py::test_login -v -s

# Run with debugger (pdb)
docker exec -it podforger-api pytest tests/unit/test_auth.py --pdb

# Run with verbose logging
docker exec podforger-api pytest tests/unit/test_auth.py -v --log-cli-level=DEBUG
```

### Frontend Tests

```bash
# Run specific test
npm test -- tests/components/LoginForm.test.tsx

# Watch mode
npm test -- --watch

# Debug in VS Code
# Add breakpoint and press F5 (with proper launch.json)
```

### E2E Tests

```bash
# Run with headed browser (see what's happening)
npx playwright test --headed

# Debug mode (step through)
npx playwright test --debug

# Slow motion (see actions)
npx playwright test --headed --slow-mo=1000

# Generate test code (Playwright Codegen)
npx playwright codegen http://localhost:3000
```

## ✅ Quality Gates

### Pre-Commit Checks

```bash
# Install pre-commit hook
cat > .git/hooks/pre-commit << 'EOF'
#!/bin/bash

# Run linting
echo "Running linters..."
cd backend && ruff check . && mypy app
cd frontend && npm run lint

# Run unit tests
echo "Running unit tests..."
cd backend && pytest tests/unit
cd frontend && npm test -- --run

# Check if all passed
if [ $? -ne 0 ]; then
    echo "Tests failed. Commit aborted."
    exit 1
fi

echo "All checks passed!"
EOF

chmod +x .git/hooks/pre-commit
```

### Pull Request Checklist

Before merging:

- [ ] All tests passing in CI
- [ ] Code coverage ≥ 80%
- [ ] No linting errors
- [ ] No type errors (mypy/TypeScript)
- [ ] E2E tests updated for new features
- [ ] Documentation updated
- [ ] Database migrations included (if schema changed)

## 📚 Testing Best Practices

### DO ✅

- Write tests before implementation (TDD)
- Keep tests fast and isolated
- Use descriptive test names
- Test edge cases and error conditions
- Mock external dependencies
- Clean up test data after tests
- Use fixtures for common setup

### DON'T ❌

- Skip tests to make builds pass
- Test implementation details
- Use production database in tests
- Leave commented-out tests
- Write flaky tests (non-deterministic)
- Test framework code (test your code)
- Duplicate test logic

## 🔧 Troubleshooting

### Tests Fail Locally But Pass in CI

**Cause**: Environment differences

**Solution**:
```bash
# Use same environment as CI
docker-compose -f docker-compose.test.yml up -d
docker exec test-runner pytest
```

### Flaky E2E Tests

**Cause**: Race conditions, slow network

**Solution**:
```typescript
// Use proper waits
await page.waitForSelector('[data-testid="content"]');
await expect(page.locator('h1')).toBeVisible();

// Not: await page.waitForTimeout(1000);
```

### Database Tests Interfering

**Cause**: Shared test database state

**Solution**:
```python
# Use transaction rollback
@pytest.fixture
async def test_db(db_session):
    async with db_session.begin():
        yield db_session
        await db_session.rollback()
```

## 📊 Test Metrics

Track these metrics over time:

- **Coverage**: Should trend upward (target: 80%+)
- **Test Count**: Should grow with features
- **Test Duration**: Should stay fast (< 5 min total)
- **Flakiness Rate**: Should be near 0%
- **Bug Escape Rate**: Bugs found in prod (should decrease)

## 🔒 Security Scanning

### Security Audit Pipeline

**Status**: ✅ **INTEGRATED INTO CI/CD** (2026-01-21)

The security audit is now part of the manual CI/CD pipeline, running alongside unit, integration, and E2E tests.

### Trivy Security Scanner

PodForger uses **Trivy** (aquasec/trivy:latest) via Docker for comprehensive vulnerability scanning.

**Quick Commands**:
```bash
# Quick scan (dependencies only - HIGH/CRITICAL)
make security

# Scan dependencies for CVEs (HIGH/CRITICAL)
make security-deps

# All severity levels (LOW, MEDIUM, HIGH, CRITICAL)
make security-deps-all

# Scan for leaked secrets
make security-secrets

# Scan Dockerfiles and docker-compose
make security-iac

# Full scan (dependencies + IaC)
make security-all

# Generate JSON report
make security-report

# Scan Docker images
make security-image-backend
make security-image-frontend
```

### Security Test Coverage

**Backend Security Tests** (`backend/tests/security/` and `backend/tests/unit/services/`):

| Test File | Purpose | Coverage |
|-----------|---------|----------|
| `test_episode_security.py` | API auth, IDOR prevention, cross-podcast access | Episode endpoints |
| `test_llm_config_security.py` | LLM configuration security | Admin endpoints |
| `test_dd17_security.py` | DD-17 auth/authz, input validation, CORS | Core security |
| `test_prompt_injection_security.py` | 40+ prompt injection patterns | LLM inputs |

**Prompt Injection Detection**:
- 40+ attack patterns detected
- Unicode bypass prevention
- DAN jailbreak detection
- Template injection prevention
- System prompt manipulation detection

**E2E Security Tests**:
```bash
# Run security header validation
make e2e-security
```

### CI/CD Pipeline Integration

The recommended test execution order:
```bash
# 1. Unit tests
make allure-unit

# 2. Integration tests
make allure-integration

# 3. E2E tests
make e2e

# 4. Security audit
make security-all
```

### Security Audit Report

See `docs/SECURITY_AUDIT_REPORT.md` for:
- Full audit findings and remediation status
- Pre-launch security checklist
- Security strengths assessment
- Identified vulnerabilities and fixes
