---
name: test-automation
description: Implement automated tests with modern frameworks, self-healing patterns, and CI/CD integration. Use when asked to write tests, automate testing, set up test infrastructure, or integrate tests with CI (e.g., "write tests for X", "automate the test suite", "set up E2E tests", "add tests to CI").
---

# Test Automation

Implement comprehensive automated testing using modern frameworks and best practices.

## Testing Stack

### Backend (Python)
- **pytest**: Test framework
- **pytest-asyncio**: Async test support
- **Testcontainers**: Real database testing
- **Factory Boy**: Test data generation
- **Faker**: Realistic fake data

### Frontend (TypeScript)
- **Jest/Vitest**: Unit testing
- **React Testing Library**: Component testing
- **Playwright**: E2E testing
- **MSW**: API mocking

## Unit Test Patterns

### Python Unit Test
```python
import pytest
from unittest.mock import Mock, AsyncMock, patch

class TestUserService:
    @pytest.fixture
    def service(self):
        mock_repo = Mock(spec=UserRepository)
        return UserService(repo=mock_repo)

    @pytest.fixture
    def mock_user(self):
        return User(id=1, email="test@example.com", name="Test")

    async def test_get_user_returns_user(self, service, mock_user):
        service.repo.get_by_id = AsyncMock(return_value=mock_user)

        result = await service.get_user(1)

        assert result.id == 1
        assert result.email == "test@example.com"
        service.repo.get_by_id.assert_called_once_with(1)

    async def test_get_user_raises_not_found(self, service):
        service.repo.get_by_id = AsyncMock(return_value=None)

        with pytest.raises(NotFoundError):
            await service.get_user(999)
```

### React Component Test
```typescript
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { UserCard } from './UserCard';

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return ({ children }) => (
    <QueryClientProvider client={queryClient}>
      {children}
    </QueryClientProvider>
  );
};

describe('UserCard', () => {
  it('renders user information', () => {
    render(<UserCard user={{ id: 1, name: 'John' }} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText('John')).toBeInTheDocument();
  });

  it('calls onDelete when delete button clicked', async () => {
    const onDelete = jest.fn();
    render(<UserCard user={{ id: 1, name: 'John' }} onDelete={onDelete} />, {
      wrapper: createWrapper(),
    });

    fireEvent.click(screen.getByRole('button', { name: /delete/i }));

    await waitFor(() => {
      expect(onDelete).toHaveBeenCalledWith(1);
    });
  });
});
```

## Integration Test Patterns

### API Integration Test
```python
import pytest
from httpx import AsyncClient
from testcontainers.postgres import PostgresContainer

@pytest.fixture(scope="session")
def postgres():
    with PostgresContainer("postgres:15") as pg:
        yield pg

@pytest.fixture
async def client(postgres):
    # Configure app with test database
    app.dependency_overrides[get_db] = lambda: get_test_db(postgres)
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

class TestUserAPI:
    async def test_create_user(self, client):
        response = await client.post(
            "/api/v1/users",
            json={"email": "test@example.com", "name": "Test"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "test@example.com"
        assert "id" in data

    async def test_create_user_duplicate_email(self, client):
        # Create first user
        await client.post(
            "/api/v1/users",
            json={"email": "test@example.com", "name": "Test"},
        )

        # Attempt duplicate
        response = await client.post(
            "/api/v1/users",
            json={"email": "test@example.com", "name": "Test2"},
        )

        assert response.status_code == 409
```

## E2E Test Patterns

### Playwright E2E Test
```typescript
import { test, expect } from '@playwright/test';

test.describe('User Registration', () => {
  test('successful registration flow', async ({ page }) => {
    await page.goto('/register');

    await page.fill('[data-testid="email"]', 'newuser@example.com');
    await page.fill('[data-testid="password"]', 'SecurePass123!');
    await page.fill('[data-testid="confirm-password"]', 'SecurePass123!');

    await page.click('[data-testid="submit"]');

    await expect(page).toHaveURL('/dashboard');
    await expect(page.getByText('Welcome')).toBeVisible();
  });

  test('shows validation errors', async ({ page }) => {
    await page.goto('/register');

    await page.fill('[data-testid="email"]', 'invalid-email');
    await page.click('[data-testid="submit"]');

    await expect(page.getByText('Invalid email')).toBeVisible();
  });
});
```

## Test Data Management

### Factory Pattern
```python
import factory
from faker import Faker

fake = Faker()

class UserFactory(factory.Factory):
    class Meta:
        model = User

    id = factory.Sequence(lambda n: n + 1)
    email = factory.LazyFunction(lambda: fake.email())
    name = factory.LazyFunction(lambda: fake.name())
    created_at = factory.LazyFunction(lambda: datetime.utcnow())

# Usage
user = UserFactory()
user_with_custom_email = UserFactory(email="custom@example.com")
users = UserFactory.create_batch(10)
```

## CI/CD Integration

### GitHub Actions
```yaml
- name: Run Tests
  run: |
    make allure-unit
    make allure-integration

- name: Upload Results
  uses: actions/upload-artifact@v4
  with:
    name: allure-results
    path: allure-results/
```

## Output Requirements

1. **Working tests**: All tests must pass
2. **Isolated tests**: No test dependencies
3. **Clear assertions**: One concept per test
4. **Meaningful names**: Test names describe behavior
5. **Fast feedback**: Unit tests run in seconds

## Anti-Patterns

- **Don't test implementation**: Test behavior
- **Don't share state**: Each test isolated
- **Don't use sleep**: Use proper waits
- **Don't ignore flaky tests**: Fix root cause
