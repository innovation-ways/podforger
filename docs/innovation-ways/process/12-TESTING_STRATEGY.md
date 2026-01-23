# Testing Strategy

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: Both Human Developers and AI Agents

---

## Overview

This document defines Innovation Ways' comprehensive testing strategy based on the Testing Pyramid model. The strategy ensures code quality through layered testing, with each layer serving a specific purpose and providing different types of confidence.

## Why This Matters

Effective testing:
- **Catches bugs early** when they're cheapest to fix
- **Enables refactoring** with confidence
- **Documents behavior** through executable specifications
- **Supports CI/CD** with automated quality gates

Poor testing leads to:
- Fear of changing code
- Bugs in production
- Slow development velocity
- Unreliable deployments

---

## The Testing Pyramid

```
                    ╱╲
                   ╱  ╲
                  ╱ E2E╲        ~10% of tests
                 ╱──────╲       Slow, expensive, high confidence
                ╱        ╲
               ╱Integration╲    ~20% of tests
              ╱────────────╲    Medium speed, component interaction
             ╱              ╲
            ╱   Unit Tests   ╲  ~70% of tests
           ╱──────────────────╲ Fast, cheap, isolated
```

### Recommended Distribution

| Test Type | Percentage | Speed | Scope | Run Frequency |
|-----------|------------|-------|-------|---------------|
| Unit | 70% | Fast (ms) | Single function/class | Every commit |
| Integration | 20% | Medium (seconds) | Component interaction | Every commit |
| E2E | 10% | Slow (minutes) | Full user journey | Pre-merge, nightly |

**Note**: These ratios are guidelines, not rules. Adjust based on:
- Application architecture (microservices may need more integration tests)
- UI complexity (UI-heavy apps may need more E2E tests)
- Risk profile (critical systems may warrant more testing at all levels)

---

## Unit Testing

### Purpose

Unit tests verify the **smallest testable parts** of the application in isolation. Dependencies are mocked or stubbed.

### Characteristics

- **Fast**: Execute in milliseconds
- **Isolated**: No external dependencies (database, network, filesystem)
- **Deterministic**: Same input always produces same output
- **Focused**: Test one behavior per test

### Framework: pytest

We use pytest for Python unit testing due to its simplicity and power.

### Structure

```
backend/
└── tests/
    └── unit/
        ├── services/
        │   ├── test_user_service.py
        │   ├── test_podcast_service.py
        │   └── test_episode_service.py
        ├── models/
        │   └── test_user_model.py
        └── utils/
            └── test_validators.py
```

### Best Practices

#### 1. Follow AAA Pattern

```python
def test_calculate_discount_applies_10_percent_for_premium_users():
    # Arrange
    user = User(tier="premium")
    original_price = Decimal("100.00")

    # Act
    discounted_price = calculate_discount(original_price, user)

    # Assert
    assert discounted_price == Decimal("90.00")
```

#### 2. One Assertion Per Test (Generally)

```python
# GOOD: Focused tests
def test_user_email_is_lowercase():
    user = User(email="John@Example.COM")
    assert user.email == "john@example.com"

def test_user_name_is_trimmed():
    user = User(name="  John  ")
    assert user.name == "John"

# BAD: Multiple unrelated assertions
def test_user_creation():
    user = User(email="John@Example.COM", name="  John  ")
    assert user.email == "john@example.com"
    assert user.name == "John"
    assert user.is_active == True
    assert user.created_at is not None
```

#### 3. Use Descriptive Test Names

```python
# GOOD: Describes behavior
def test_create_episode_raises_error_when_podcast_not_found():
    ...

def test_calculate_duration_returns_zero_for_empty_segments():
    ...

# BAD: Vague names
def test_episode():
    ...

def test_calculation():
    ...
```

#### 4. Mock External Dependencies

```python
from unittest.mock import Mock, patch

def test_send_notification_calls_email_service():
    # Arrange
    mock_email_service = Mock()
    notification_service = NotificationService(email_service=mock_email_service)

    # Act
    notification_service.send_welcome_email("user@example.com")

    # Assert
    mock_email_service.send.assert_called_once_with(
        to="user@example.com",
        template="welcome"
    )
```

#### 5. Use Fixtures for Common Setup

```python
import pytest

@pytest.fixture
def sample_user():
    return User(
        id=1,
        email="test@example.com",
        name="Test User",
        is_active=True
    )

@pytest.fixture
def sample_podcast(sample_user):
    return Podcast(
        id=1,
        user_id=sample_user.id,
        name="Test Podcast"
    )

def test_podcast_belongs_to_user(sample_podcast, sample_user):
    assert sample_podcast.user_id == sample_user.id
```

### What to Unit Test

| Test | Don't Test |
|------|------------|
| Business logic | Framework code |
| Validation rules | Third-party libraries |
| Calculations | Simple getters/setters |
| State transitions | Database queries (integration) |
| Edge cases | External API calls (integration) |

---

## Integration Testing

### Purpose

Integration tests verify that **components work together correctly**. They test the interaction between modules, services, or external systems.

### Characteristics

- **Medium speed**: Seconds per test
- **Realistic**: Use real dependencies (database, etc.)
- **Component-focused**: Test interaction, not units

### Structure

```
backend/
└── tests/
    └── integration/
        ├── api/
        │   ├── test_users_api.py
        │   ├── test_podcasts_api.py
        │   └── test_episodes_api.py
        ├── services/
        │   └── test_episode_generation_flow.py
        └── conftest.py  # Shared fixtures (test database, etc.)
```

### Test Database Setup

```python
# conftest.py
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from app.core.database import Base

@pytest.fixture(scope="function")
async def db_session():
    """Provide isolated database session for each test."""
    engine = create_async_engine(
        "postgresql+asyncpg://test:test@localhost:5432/test_db",
        echo=False
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session
        await session.rollback()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()
```

### API Integration Tests

```python
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client

@pytest.mark.asyncio
async def test_create_podcast_returns_201(client, db_session, auth_headers):
    # Arrange
    payload = {
        "name": "My Podcast",
        "description": "A great podcast"
    }

    # Act
    response = await client.post(
        "/api/v1/podcasts",
        json=payload,
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "My Podcast"
    assert "id" in data

@pytest.mark.asyncio
async def test_create_podcast_returns_401_without_auth(client):
    response = await client.post(
        "/api/v1/podcasts",
        json={"name": "Test"}
    )
    assert response.status_code == 401
```

### Service Integration Tests

```python
@pytest.mark.asyncio
async def test_episode_generation_creates_segments(db_session):
    # Arrange
    podcast = await create_test_podcast(db_session)
    topics = [{"title": "AI News", "content": "..."}]

    # Act
    episode = await episode_service.generate_episode(
        session=db_session,
        podcast_id=podcast.id,
        topics=topics
    )

    # Assert
    assert episode.status == "completed"
    assert len(episode.segments) >= 3  # Intro, content, outro
    assert episode.segments[0].type == "intro"
```

### What to Integration Test

| Test | Don't Test |
|------|------------|
| API request/response | Individual function logic |
| Database operations | Mock interactions |
| Service orchestration | UI behavior |
| Authentication flows | Unit-level edge cases |
| External API integration | Internal calculations |

---

## End-to-End (E2E) Testing

### Purpose

E2E tests verify **complete user journeys** through the application, testing the entire stack from UI to database.

### Characteristics

- **Slow**: Minutes per test
- **Expensive**: Require full environment
- **High confidence**: Test real user scenarios
- **Brittle**: Sensitive to UI changes

### Framework: Playwright

We use Playwright for E2E testing due to its speed, reliability, and cross-browser support.

### Structure

```
frontend/
└── tests/
    └── e2e/
        ├── specs/
        │   ├── auth.spec.ts
        │   ├── podcast-creation.spec.ts
        │   ├── episode-playback.spec.ts
        │   └── subscription-upgrade.spec.ts
        ├── fixtures/
        │   └── test-data.ts
        ├── pages/
        │   ├── login.page.ts
        │   └── dashboard.page.ts
        └── playwright.config.ts
```

### Page Object Pattern

```typescript
// pages/login.page.ts
import { Page, Locator } from '@playwright/test';

export class LoginPage {
  readonly page: Page;
  readonly emailInput: Locator;
  readonly passwordInput: Locator;
  readonly submitButton: Locator;

  constructor(page: Page) {
    this.page = page;
    this.emailInput = page.getByLabel('Email');
    this.passwordInput = page.getByLabel('Password');
    this.submitButton = page.getByRole('button', { name: 'Sign In' });
  }

  async goto() {
    await this.page.goto('/login');
  }

  async login(email: string, password: string) {
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
    await this.submitButton.click();
  }
}
```

### E2E Test Example

```typescript
// specs/auth.spec.ts
import { test, expect } from '@playwright/test';
import { LoginPage } from '../pages/login.page';

test.describe('Authentication', () => {
  test('user can log in with valid credentials', async ({ page }) => {
    const loginPage = new LoginPage(page);

    await loginPage.goto();
    await loginPage.login('test@example.com', 'password123');

    // Should redirect to dashboard
    await expect(page).toHaveURL('/dashboard');
    await expect(page.getByText('Welcome back')).toBeVisible();
  });

  test('shows error for invalid credentials', async ({ page }) => {
    const loginPage = new LoginPage(page);

    await loginPage.goto();
    await loginPage.login('test@example.com', 'wrongpassword');

    await expect(page.getByText('Invalid credentials')).toBeVisible();
    await expect(page).toHaveURL('/login');
  });
});
```

### E2E Best Practices

#### 1. Test Critical User Journeys Only

Focus on the **20% of flows that represent 80% of business value**:
- User registration and login
- Core feature happy paths
- Payment/subscription flows
- Critical error handling

#### 2. Use Stable Selectors

```typescript
// GOOD: Semantic selectors
page.getByRole('button', { name: 'Submit' })
page.getByLabel('Email')
page.getByTestId('podcast-card')

// BAD: Brittle selectors
page.locator('.btn-primary')
page.locator('#email-input')
page.locator('div > div > button')
```

#### 3. Handle Flakiness

```typescript
// Use auto-waiting (Playwright does this by default)
await expect(page.getByText('Success')).toBeVisible();

// Set appropriate timeouts for slow operations
await expect(page.getByText('Episode ready')).toBeVisible({
  timeout: 30000  // 30 seconds for long operations
});

// Retry flaky tests (in config)
// playwright.config.ts
export default {
  retries: process.env.CI ? 2 : 0,
};
```

#### 4. Run E2E Tests Strategically

```yaml
# Run on PR merge, not every commit
on:
  push:
    branches: [main]
  pull_request:
    types: [ready_for_review]

# Or run nightly
on:
  schedule:
    - cron: '0 2 * * *'  # 2 AM daily
```

---

## Security Testing

### Static Application Security Testing (SAST)

**Tool**: Bandit

Scans Python source code for security vulnerabilities.

```bash
# Run security scan
bandit -r app/ -f json -o security-report.json

# Common issues detected:
# - SQL injection patterns
# - Hardcoded passwords
# - Insecure use of eval/exec
# - Weak cryptography
```

**CI Integration**:
```yaml
- name: Security scan
  run: |
    pip install bandit
    bandit -r app/ -ll  # Only high severity
```

### Dynamic Application Security Testing (DAST)

**Tool**: OWASP ZAP

Tests running application for vulnerabilities.

```bash
# Run ZAP scan against staging
docker run -t owasp/zap2docker-stable zap-baseline.py \
  -t https://staging.example.com \
  -r zap-report.html
```

### Dependency Scanning

```bash
# Python dependencies
pip-audit

# JavaScript dependencies
npm audit
```

### Security Testing Checklist

| Category | Tests |
|----------|-------|
| Authentication | Brute force protection, session management |
| Authorization | Access control, privilege escalation |
| Input Validation | SQL injection, XSS, command injection |
| Data Protection | Encryption, PII handling |
| API Security | Rate limiting, authentication |

---

## Test Coverage

### Requirements

| Metric | Minimum | Target |
|--------|---------|--------|
| Line Coverage | 80% | 90% |
| Branch Coverage | 70% | 85% |
| Critical Path Coverage | 100% | 100% |

### Measuring Coverage

```bash
# Run tests with coverage
pytest --cov=app --cov-report=term-missing --cov-report=html

# Fail if below threshold
pytest --cov=app --cov-fail-under=80
```

### Coverage Reports

```
Name                          Stmts   Miss  Cover   Missing
-----------------------------------------------------------
app/services/user_service.py     45      3    93%   67-69
app/services/podcast_service.py  82      8    90%   45, 78-84
app/api/v1/users.py              38      0   100%
-----------------------------------------------------------
TOTAL                           450     45    90%
```

### Coverage Is Not Quality

High coverage with poor tests is worse than moderate coverage with good tests.

**Good test**:
```python
def test_transfer_fails_with_insufficient_funds():
    account = Account(balance=Decimal("50.00"))

    with pytest.raises(InsufficientFundsError):
        account.transfer(Decimal("100.00"), destination)
```

**Bad test** (high coverage, low value):
```python
def test_transfer():
    account = Account(balance=Decimal("100.00"))
    account.transfer(Decimal("50.00"), destination)
    # No assertion! Just runs the code for coverage
```

---

## Test-Driven Development (TDD)

### The Cycle

```
┌─────────────────────────────────────────────┐
│                                             │
│   ┌───────┐         ┌───────┐              │
│   │  RED  │────────▶│ GREEN │              │
│   │ Write │         │ Write │              │
│   │ Test  │         │ Code  │              │
│   └───────┘         └───┬───┘              │
│       ▲                 │                  │
│       │                 ▼                  │
│       │           ┌──────────┐             │
│       └───────────│ REFACTOR │             │
│                   │ Improve  │             │
│                   │  Code    │             │
│                   └──────────┘             │
│                                             │
└─────────────────────────────────────────────┘
```

### TDD Example

```python
# Step 1: RED - Write failing test
def test_validate_email_rejects_invalid_format():
    with pytest.raises(ValidationError):
        validate_email("not-an-email")

# Run test - it fails (function doesn't exist)

# Step 2: GREEN - Minimal implementation
import re
from app.exceptions import ValidationError

def validate_email(email: str) -> str:
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    if not re.match(pattern, email):
        raise ValidationError("Invalid email format")
    return email

# Run test - it passes

# Step 3: REFACTOR - Improve
def validate_email(email: str) -> str:
    """Validate email format.

    Args:
        email: Email address to validate

    Returns:
        Validated email (lowercase)

    Raises:
        ValidationError: If email format is invalid
    """
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    if not re.match(pattern, email):
        raise ValidationError(f"Invalid email format: {email}")
    return email.lower()

# Run test - still passes
# Add more tests for edge cases
```

---

## CI/CD Integration

### Pipeline Stages

```yaml
name: Test Pipeline

on: [push, pull_request]

jobs:
  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run unit tests
        run: pytest tests/unit --cov=app --cov-fail-under=80

  integration-tests:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: test
    steps:
      - uses: actions/checkout@v4
      - name: Run integration tests
        run: pytest tests/integration

  e2e-tests:
    runs-on: ubuntu-latest
    if: github.event_name == 'pull_request'
    steps:
      - uses: actions/checkout@v4
      - name: Run E2E tests
        run: npx playwright test

  security-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run Bandit
        run: bandit -r app/ -ll
```

---

## Anti-Patterns to Avoid

### 1. Ice Cream Cone (Inverted Pyramid)

Many E2E tests, few unit tests. Causes slow pipelines and flaky tests.

### 2. Testing Implementation Details

```python
# BAD: Tests internal implementation
def test_user_service_calls_repository():
    service.create_user(data)
    mock_repo.save.assert_called_once()

# GOOD: Tests behavior
def test_create_user_returns_user_with_id():
    user = service.create_user(data)
    assert user.id is not None
```

### 3. Skipping Tests to Make CI Pass

**Never** comment out or skip failing tests. Fix the issue or the test.

### 4. Shared Mutable State

```python
# BAD: Tests depend on each other
class TestUserService:
    user = None  # Shared state!

    def test_create_user(self):
        self.user = service.create_user(data)

    def test_delete_user(self):
        service.delete_user(self.user.id)  # Depends on previous test!

# GOOD: Independent tests with fixtures
def test_delete_user(sample_user):
    service.delete_user(sample_user.id)
    assert service.get_user(sample_user.id) is None
```

---

## References

- [Software Testing Pyramid Guide 2025](https://www.devzery.com/post/software-testing-pyramid-guide-2025)
- [Modern Test Pyramid Guide](https://fullscale.io/blog/modern-test-pyramid-guide/)
- [pytest Documentation](https://docs.pytest.org/)
- [Playwright Documentation](https://playwright.dev/)
- [Bandit Documentation](https://bandit.readthedocs.io/)
- [OWASP Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)

---

**Document End**
