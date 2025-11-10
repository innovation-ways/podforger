# F057 - Frontend Testing Restructure

**Module**: Frontend (TypeScript/Vitest/React)
**Status**: Draft
**Created**: 2025-11-10
**Parent Document**: F057-Testing-Overall-Master.md

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Current State Analysis](#current-state-analysis)
3. [Problems and Pain Points](#problems-and-pain-points)
4. [Target Architecture](#target-architecture)
5. [Test Type Definitions](#test-type-definitions)
6. [Directory Structure Redesign](#directory-structure-redesign)
7. [Vitest Configuration](#vitest-configuration)
8. [Mock Utilities](#mock-utilities)
9. [Test Migration Plan](#test-migration-plan)
10. [Playwright E2E Configuration](#playwright-e2e-configuration)
11. [Verification Procedures](#verification-procedures)

---

## Executive Summary

The frontend test suite needs restructuring to separate unit tests (component tests), integration tests (hooks/context), and E2E tests (Playwright) with proper mocking of browser APIs and backend calls.

**Goals:**
1. Separate unit, integration, and E2E tests
2. Mock browser APIs (localStorage, fetch, etc.)
3. Use MSW (Mock Service Worker) for API mocking
4. Organize Playwright E2E tests
5. Maintain test coverage

**Estimated Effort:** 1 week

---

## Current State Analysis

### Current Directory Structure

```
frontend/
├── src/
│   ├── components/
│   ├── hooks/
│   ├── contexts/
│   ├── services/
│   └── utils/
├── tests/
│   └── (current structure - TBD based on inventory)
├── vitest.config.ts
└── playwright.config.ts
```

### Technology Stack

- **Framework**: React 18 with TypeScript
- **Testing Library**: Vitest + React Testing Library
- **E2E**: Playwright
- **Mocking**: MSW (Mock Service Worker)

---

## Problems and Pain Points

### 1. Unclear Test Boundaries ❌

- Component tests mixed with integration tests
- No clear separation of concerns
- E2E tests organization unclear

### 2. Inconsistent Mocking ❌

- Browser APIs mocked differently across files
- Backend API calls not consistently mocked
- No centralized mock utilities

### 3. No E2E Test Structure ❌

- Playwright tests not organized
- No page object patterns
- No fixture reuse

---

## Target Architecture

### Test Pyramid

```
         /\
        /15\      E2E Tests (Playwright)
       /____\     - Full user flows
      /      \
     /  100   \   Integration Tests
    /__________\  - Hooks, Context, Services
   /            \
  /     300      \ Unit Tests
 /________________\- Components, Utils
```

### Test Distribution (Target)

```
Unit Tests (70%):        300 tests  | ~20 seconds  | Mocked APIs
Integration Tests (25%): 100 tests  | ~30 seconds  | MSW mocks
E2E Tests (5%):          15 tests   | ~5 minutes   | Real backend
```

---

## Test Type Definitions

### Unit Tests ✅

**Definition:** Component and utility tests with mocked dependencies.

**Characteristics:**
- ✅ Test single components in isolation
- ✅ Mock all external dependencies
- ✅ Mock browser APIs (localStorage, fetch)
- ✅ Fast execution (<50ms per test)

**Examples:**

```typescript
// ✅ GOOD UNIT TEST - Component
import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { PodcastCard } from './PodcastCard'

describe('PodcastCard', () => {
  it('renders podcast title and description', () => {
    const podcast = {
      id: 1,
      title: 'Tech Daily',
      description: 'Daily tech news'
    }

    render(<PodcastCard podcast={podcast} />)

    expect(screen.getByText('Tech Daily')).toBeInTheDocument()
    expect(screen.getByText('Daily tech news')).toBeInTheDocument()
  })

  it('calls onPlay when play button clicked', async () => {
    const onPlay = vi.fn()
    const podcast = { id: 1, title: 'Tech Daily', description: 'Test' }

    render(<PodcastCard podcast={podcast} onPlay={onPlay} />)

    await userEvent.click(screen.getByRole('button', { name: /play/i }))

    expect(onPlay).toHaveBeenCalledWith(1)
  })
})

// ✅ GOOD UNIT TEST - Utility
import { formatDuration } from './formatters'

describe('formatDuration', () => {
  it('formats seconds to MM:SS', () => {
    expect(formatDuration(90)).toBe('01:30')
    expect(formatDuration(3661)).toBe('61:01')
  })
})
```

### Integration Tests ✅

**Definition:** Tests that verify hook logic, context providers, and service integration.

**Characteristics:**
- ✅ Test hooks with renderHook
- ✅ Test context providers
- ✅ Test API service layer with MSW
- ✅ Slower execution (~200ms per test)

**Examples:**

```typescript
// ✅ GOOD INTEGRATION TEST - Hook
import { renderHook, waitFor } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import { usePodcasts } from './usePodcasts'
import { setupMSW } from '../tests/utils/msw'

const server = setupMSW()

describe('usePodcasts', () => {
  it('fetches podcasts from API', async () => {
    server.use(
      rest.get('/api/v1/podcasts', (req, res, ctx) => {
        return res(ctx.json({
          podcasts: [
            { id: 1, title: 'Tech Daily' },
            { id: 2, title: 'News Hour' }
          ]
        }))
      })
    )

    const { result } = renderHook(() => usePodcasts())

    await waitFor(() => {
      expect(result.current.podcasts).toHaveLength(2)
    })

    expect(result.current.podcasts[0].title).toBe('Tech Daily')
  })
})

// ✅ GOOD INTEGRATION TEST - Context
import { render, screen } from '@testing-library/react'
import { AuthProvider, useAuth } from './AuthContext'

describe('AuthContext', () => {
  it('provides auth state to children', () => {
    const TestComponent = () => {
      const { user, isAuthenticated } = useAuth()
      return <div>{isAuthenticated ? user.email : 'Not logged in'}</div>
    }

    render(
      <AuthProvider>
        <TestComponent />
      </AuthProvider>
    )

    expect(screen.getByText('Not logged in')).toBeInTheDocument()
  })
})
```

### E2E Tests ✅

**Definition:** Full user flow tests with Playwright.

**Characteristics:**
- ✅ Real browser (Chromium, Firefox, WebKit)
- ✅ Tests complete user journeys
- ✅ Interacts with real or mocked backend
- ✅ Slowest execution (10s - 2min per test)

**Examples:**

```typescript
// ✅ GOOD E2E TEST - Playwright
import { test, expect } from '@playwright/test'

test.describe('Podcast Creation Flow', () => {
  test('user can create a new podcast', async ({ page }) => {
    // 1. Login
    await page.goto('http://localhost:3000/login')
    await page.fill('[name="email"]', 'admin@example.com')
    await page.fill('[name="password"]', 'AdminPass123!')
    await page.click('button[type="submit"]')

    // 2. Navigate to create podcast
    await page.click('text=Create Podcast')

    // 3. Fill wizard form
    await page.fill('[name="title"]', 'My New Podcast')
    await page.fill('[name="description"]', 'A great podcast')
    await page.selectOption('[name="language"]', 'en')

    // 4. Submit
    await page.click('button:has-text("Create")')

    // 5. Verify success
    await expect(page.locator('.success-message')).toContainText(
      'Podcast created successfully'
    )
  })
})
```

---

## Directory Structure Redesign

### Target Structure

```
frontend/
├── src/
│   ├── components/
│   ├── hooks/
│   ├── contexts/
│   ├── services/
│   └── utils/
│
├── tests/
│   ├── setup.ts                    # Vitest setup
│   ├── utils/                      # Test utilities (NEW)
│   │   ├── msw.ts                 # MSW server setup
│   │   ├── mocks.ts               # Mock factories
│   │   ├── test-utils.tsx         # Testing Library wrapper
│   │   └── fixtures.ts            # Test data
│   │
│   ├── unit/                       # Component & utility tests
│   │   ├── components/
│   │   │   ├── PodcastCard.test.tsx
│   │   │   ├── EpisodeList.test.tsx
│   │   │   └── AudioPlayer.test.tsx
│   │   └── utils/
│   │       ├── formatters.test.ts
│   │       └── validators.test.ts
│   │
│   ├── integration/                # Hooks, context, services
│   │   ├── hooks/
│   │   │   ├── usePodcasts.test.ts
│   │   │   ├── useAuth.test.ts
│   │   │   └── useAudioPlayer.test.ts
│   │   ├── contexts/
│   │   │   ├── AuthContext.test.tsx
│   │   │   └── ThemeContext.test.tsx
│   │   └── services/
│   │       ├── api.test.ts
│   │       └── storage.test.ts
│   │
│   └── e2e/                        # Playwright E2E tests
│       ├── fixtures/               # Playwright fixtures
│       │   └── auth.ts
│       ├── pages/                  # Page objects
│       │   ├── LoginPage.ts
│       │   ├── DashboardPage.ts
│       │   └── PodcastWizardPage.ts
│       └── specs/
│           ├── auth.spec.ts
│           ├── podcast-creation.spec.ts
│           └── episode-playback.spec.ts
│
├── vitest.config.ts                # Vitest configuration
└── playwright.config.ts            # Playwright configuration
```

---

## Vitest Configuration

### vitest.config.ts

```typescript
// vitest.config.ts
import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    setupFiles: ['./tests/setup.ts'],
    globals: true,
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json', 'html'],
      exclude: [
        'node_modules/',
        'tests/',
        '**/*.spec.ts',
        '**/*.test.ts',
        '**/*.test.tsx',
      ],
      thresholds: {
        branches: 80,
        functions: 80,
        lines: 80,
        statements: 80,
      },
    },
  },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
      '@tests': path.resolve(__dirname, './tests'),
    },
  },
})
```

### tests/setup.ts

```typescript
// tests/setup.ts
import '@testing-library/jest-dom'
import { cleanup } from '@testing-library/react'
import { afterEach, beforeAll, afterAll } from 'vitest'
import { setupMSW } from './utils/msw'

// Setup MSW
const server = setupMSW()

beforeAll(() => {
  server.listen({ onUnhandledRequest: 'error' })
})

afterEach(() => {
  cleanup()
  server.resetHandlers()
})

afterAll(() => {
  server.close()
})

// Mock browser APIs
global.localStorage = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn(),
  length: 0,
  key: vi.fn(),
}

global.matchMedia = vi.fn().mockImplementation(query => ({
  matches: false,
  media: query,
  onchange: null,
  addListener: vi.fn(),
  removeListener: vi.fn(),
  addEventListener: vi.fn(),
  removeEventListener: vi.fn(),
  dispatchEvent: vi.fn(),
}))
```

---

## Mock Utilities

### tests/utils/msw.ts

```typescript
// tests/utils/msw.ts
import { setupServer } from 'msw/node'
import { rest } from 'msw'

export const handlers = [
  // Podcasts
  rest.get('/api/v1/podcasts', (req, res, ctx) => {
    return res(
      ctx.json({
        podcasts: [
          {
            id: 1,
            title: 'Test Podcast 1',
            description: 'Description 1',
            coverImageUrl: '/images/podcast1.jpg',
          },
          {
            id: 2,
            title: 'Test Podcast 2',
            description: 'Description 2',
            coverImageUrl: '/images/podcast2.jpg',
          },
        ],
        total: 2,
      })
    )
  }),

  rest.post('/api/v1/podcasts', (req, res, ctx) => {
    return res(
      ctx.status(201),
      ctx.json({
        id: 3,
        title: req.body.title,
        description: req.body.description,
      })
    )
  }),

  // Authentication
  rest.post('/api/v1/auth/login', (req, res, ctx) => {
    const { email, password } = req.body

    if (email === 'admin@example.com' && password === 'AdminPass123!') {
      return res(
        ctx.json({
          accessToken: 'mock-jwt-token',
          user: {
            id: 1,
            email: 'admin@example.com',
            firstName: 'Admin',
            lastName: 'User',
            isSuperuser: true,
          },
        })
      )
    }

    return res(
      ctx.status(401),
      ctx.json({ error: 'Invalid credentials' })
    )
  }),
]

export const setupMSW = () => setupServer(...handlers)
```

### tests/utils/test-utils.tsx

```typescript
// tests/utils/test-utils.tsx
import { ReactElement } from 'react'
import { render, RenderOptions } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from '@/contexts/AuthContext'
import { ThemeProvider } from '@/contexts/ThemeContext'

const AllTheProviders = ({ children }: { children: React.ReactNode }) => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  })

  return (
    <BrowserRouter>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <ThemeProvider>
            {children}
          </ThemeProvider>
        </AuthProvider>
      </QueryClientProvider>
    </BrowserRouter>
  )
}

const customRender = (
  ui: ReactElement,
  options?: Omit<RenderOptions, 'wrapper'>
) => render(ui, { wrapper: AllTheProviders, ...options })

export * from '@testing-library/react'
export { customRender as render }
```

### tests/utils/fixtures.ts

```typescript
// tests/utils/fixtures.ts
export const mockPodcast = (overrides = {}) => ({
  id: 1,
  title: 'Test Podcast',
  description: 'Test Description',
  language: 'en',
  coverImageUrl: '/images/podcast.jpg',
  isActive: true,
  createdDate: '2025-01-01T00:00:00Z',
  ...overrides,
})

export const mockEpisode = (overrides = {}) => ({
  id: 1,
  podcastId: 1,
  episodeNumber: 1,
  title: 'Episode 1',
  date: '2025-01-01',
  status: 'completed',
  audioFileUrl: '/audio/episode1.mp3',
  duration: 900,
  ...overrides,
})

export const mockUser = (overrides = {}) => ({
  id: 1,
  email: 'test@example.com',
  firstName: 'Test',
  lastName: 'User',
  isActive: true,
  isSuperuser: false,
  ...overrides,
})
```

---

## Test Migration Plan

### Phase 1: Setup Infrastructure (Days 1-2)

**Tasks:**
- [ ] Create `tests/utils/` directory
- [ ] Create MSW setup (`msw.ts`)
- [ ] Create test utilities (`test-utils.tsx`)
- [ ] Create fixtures (`fixtures.ts`)
- [ ] Update `vitest.config.ts`
- [ ] Create `tests/setup.ts`

### Phase 2: Migrate Unit Tests (Day 3)

**Tasks:**
- [ ] Migrate component tests to `tests/unit/components/`
- [ ] Migrate utility tests to `tests/unit/utils/`
- [ ] Update imports to use `@tests/utils`
- [ ] Verify all unit tests pass

### Phase 3: Migrate Integration Tests (Day 4)

**Tasks:**
- [ ] Migrate hook tests to `tests/integration/hooks/`
- [ ] Migrate context tests to `tests/integration/contexts/`
- [ ] Migrate service tests to `tests/integration/services/`
- [ ] Setup MSW handlers for API mocking

### Phase 4: Organize E2E Tests (Day 5)

**Tasks:**
- [ ] Create page objects in `tests/e2e/pages/`
- [ ] Create Playwright fixtures in `tests/e2e/fixtures/`
- [ ] Organize specs in `tests/e2e/specs/`
- [ ] Update `playwright.config.ts`

---

## Playwright E2E Configuration

### playwright.config.ts

```typescript
// playwright.config.ts
import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './tests/e2e/specs',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  use: {
    baseURL: 'http://localhost:3000',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },
  ],
  webServer: {
    command: 'npm run dev',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
  },
})
```

### Page Object Example

```typescript
// tests/e2e/pages/LoginPage.ts
import { Page } from '@playwright/test'

export class LoginPage {
  constructor(private page: Page) {}

  async goto() {
    await this.page.goto('/login')
  }

  async login(email: string, password: string) {
    await this.page.fill('[name="email"]', email)
    await this.page.fill('[name="password"]', password)
    await this.page.click('button[type="submit"]')
  }

  async getErrorMessage() {
    return await this.page.locator('.error-message').textContent()
  }
}
```

---

## Verification Procedures

### Unit Test Verification

```bash
# Run unit tests
npm run test:unit

# Expected: All tests pass in ~20 seconds
```

### Integration Test Verification

```bash
# Run integration tests
npm run test:integration

# Expected: All tests pass with MSW mocking
```

### E2E Test Verification

```bash
# Run E2E tests
npm run test:e2e

# Expected: All tests pass with Playwright
```

### Coverage Verification

```bash
# Run all tests with coverage
npm run test:coverage

# Expected: 80%+ coverage
```

---

## Success Criteria

- [ ] All frontend tests migrated
- [ ] Unit tests use mocked APIs
- [ ] Integration tests use MSW
- [ ] E2E tests use Playwright
- [ ] 80%+ coverage maintained
- [ ] Tests run in <30 seconds (unit + integration)

---

**Document Version:** 1.0
**Last Updated:** 2025-11-10
