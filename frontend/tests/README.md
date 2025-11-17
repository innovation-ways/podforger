# Frontend Test Suite

Restructured frontend testing architecture with separation of unit, integration, and E2E tests.

## Directory Structure

```
tests/
├── utils/                      # Test utilities (NEW)
│   ├── msw.ts                 # MSW server setup and handlers
│   ├── test-utils.tsx         # React Testing Library wrapper with providers
│   └── fixtures.ts            # Test data factories
│
├── unit/                       # Unit tests (component & utility tests)
│   ├── components/            # Component tests (future)
│   ├── utils/                 # Utility function tests
│   │   ├── date-utils.test.ts
│   │   └── ...
│   ├── validation/            # Validation tests
│   │   └── wizard-validation.test.ts
│   └── admin/                 # Admin component tests
│       └── task-queue/
│
├── integration/                # Integration tests (NEW - hooks, contexts, services)
│   ├── hooks/                 # Custom hook tests
│   ├── contexts/              # React context tests
│   └── services/              # API service tests
│
├── e2e/                        # E2E tests (reorganized)
│   ├── pages/                 # Page objects (NEW)
│   │   ├── LoginPage.ts
│   │   ├── DashboardPage.ts
│   │   ├── PodcastWizardPage.ts
│   │   └── README.md
│   ├── fixtures/              # Playwright fixtures (existing)
│   │   └── fixtures.ts
│   └── specs/                 # Test specs (reorganized)
│       ├── auth-login.spec.ts
│       ├── dashboard-page.spec.ts
│       ├── podcast-wizard-*.spec.ts
│       └── ...
│
├── mocks/                      # MSW handlers (existing)
│   ├── handlers.ts
│   └── server.ts
│
├── setup.ts                    # Vitest global setup (updated with MSW)
├── global-setup.ts            # Playwright global setup
└── global-teardown.ts         # Playwright global teardown
```

## Test Types

### Unit Tests (70% of tests)

**Location**: `tests/unit/`

**Purpose**: Test individual components and utilities in isolation

**Characteristics**:
- Fast execution (<50ms per test)
- All external dependencies mocked
- Browser APIs mocked (localStorage, matchMedia, etc.)
- No network calls

**Example**:
```typescript
import { render, screen } from '@tests/utils/test-utils';
import { describe, it, expect } from 'vitest';
import { PodcastCard } from '@/components/PodcastCard';

describe('PodcastCard', () => {
  it('renders podcast title and description', () => {
    const podcast = { id: 1, title: 'Tech Daily', description: 'News' };
    render(<PodcastCard podcast={podcast} />);
    expect(screen.getByText('Tech Daily')).toBeInTheDocument();
  });
});
```

### Integration Tests (25% of tests)

**Location**: `tests/integration/`

**Purpose**: Test hooks, contexts, and services with real-ish behavior

**Characteristics**:
- Medium execution (~200ms per test)
- MSW for API mocking
- Test hook logic with `renderHook`
- Test context providers
- Test API service layers

**Example**:
```typescript
import { renderHook, waitFor } from '@tests/utils/test-utils';
import { describe, it, expect } from 'vitest';
import { usePodcasts } from '@/hooks/usePodcasts';

describe('usePodcasts', () => {
  it('fetches podcasts from API', async () => {
    const { result } = renderHook(() => usePodcasts());

    await waitFor(() => {
      expect(result.current.podcasts).toHaveLength(2);
    });
  });
});
```

### E2E Tests (5% of tests)

**Location**: `tests/e2e/specs/`

**Purpose**: Test complete user journeys

**Characteristics**:
- Slow execution (10s - 2min per test)
- Real browser (Chromium, Firefox, WebKit)
- Uses page objects for maintainability
- Tests critical user flows

**Example**:
```typescript
import { test, expect } from '@playwright/test';
import { LoginPage } from '../pages/LoginPage';
import { DashboardPage } from '../pages/DashboardPage';

test('user can login and view dashboard', async ({ page }) => {
  const loginPage = new LoginPage(page);
  const dashboardPage = new DashboardPage(page);

  await loginPage.goto();
  await loginPage.login('user@example.com', 'password');

  await dashboardPage.goto();
  expect(await dashboardPage.getPodcastCount()).toBeGreaterThan(0);
});
```

## Running Tests

### Install Dependencies

```bash
npm install
```

### Run All Tests

```bash
# Run all Vitest tests (unit + integration)
npm run test

# Run all tests with coverage
npm run test:coverage
```

### Run Specific Test Types

```bash
# Unit tests only
npm run test:unit

# Integration tests only
npm run test:integration

# E2E tests only
npm run test:e2e

# E2E with UI
npm run test:e2e:ui
```

### Watch Mode

```bash
# Watch mode for development
npm run test:watch

# Vitest UI
npm run test:ui
```

## Test Utilities

### MSW (Mock Service Worker)

Located in `tests/utils/msw.ts`, provides API mocking for unit and integration tests.

**Usage**:
```typescript
import { server } from '@tests/utils/msw';
import { http, HttpResponse } from 'msw';

// Override handler for specific test
server.use(
  http.get('/api/v1/podcasts', () => {
    return HttpResponse.json({ podcasts: [] });
  })
);
```

### Test Utilities

Located in `tests/utils/test-utils.tsx`, provides custom render with providers.

**Usage**:
```typescript
import { render, screen } from '@tests/utils/test-utils';

// Automatically wraps with QueryClient, Auth, Theme providers
render(<MyComponent />);
```

### Fixtures

Located in `tests/utils/fixtures.ts`, provides test data factories.

**Usage**:
```typescript
import { mockPodcast, mockUser } from '@tests/utils/fixtures';

const podcast = mockPodcast({ title: 'Custom Title' });
const admin = mockUser({ isSuperuser: true });
```

## Coverage Requirements

- **Overall Coverage**: 80%+
- **Branches**: 80%+
- **Functions**: 80%+
- **Lines**: 80%+
- **Statements**: 80%+

Run `npm run test:coverage` to generate coverage report.

## Best Practices

### Unit Tests

✅ **DO**:
- Test components in isolation
- Mock all external dependencies
- Use descriptive test names
- Test error conditions and edge cases

❌ **DON'T**:
- Make real API calls
- Test implementation details
- Share state between tests

### Integration Tests

✅ **DO**:
- Use MSW for API mocking
- Test hook logic thoroughly
- Test context provider behavior
- Verify API integration points

❌ **DON'T**:
- Test UI rendering (that's unit tests)
- Skip error handling tests
- Use real backend services

### E2E Tests

✅ **DO**:
- Use page objects for maintainability
- Test critical user flows
- Verify happy paths and common errors
- Use data-testid for stable selectors

❌ **DON'T**:
- Test every permutation (that's unit tests)
- Use hardcoded waits (use waitFor)
- Test implementation details
- Create flaky tests

## Migration Guide

### Converting Existing Tests

1. **Update imports**:
   ```typescript
   // Before
   import { render } from '@testing-library/react';

   // After
   import { render } from '@tests/utils/test-utils';
   ```

2. **Replace jest with vitest**:
   ```typescript
   // Before
   import { jest } from '@jest/globals';
   const mock = jest.fn();

   // After
   import { vi } from 'vitest';
   const mock = vi.fn();
   ```

3. **Use MSW for API mocking**:
   ```typescript
   // MSW is auto-configured in setup.ts
   // Just write your tests, API calls are mocked by default
   ```

## Troubleshooting

### MSW not mocking requests

Check that `tests/setup.ts` is properly configured in `vitest.config.ts`:
```typescript
setupFiles: ['./tests/setup.ts']
```

### Tests can't find modules with @tests alias

Verify `vitest.config.ts` has the alias configured:
```typescript
resolve: {
  alias: {
    '@tests': path.resolve(__dirname, './tests'),
  }
}
```

### E2E tests failing to find pages

Ensure `playwright.config.ts` points to the correct directory:
```typescript
testDir: './tests/e2e/specs'
```

## Additional Resources

- [Vitest Documentation](https://vitest.dev/)
- [React Testing Library](https://testing-library.com/react)
- [MSW Documentation](https://mswjs.io/)
- [Playwright Documentation](https://playwright.dev/)
- [Page Object Pattern](./e2e/pages/README.md)
