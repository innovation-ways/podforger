# DD-F102: E2E Testing Architecture for Production Confidence

**Status**: Draft
**Created**: 2025-12-30
**Author**: AI Analysis + User Input
**Priority**: HIGH (Pre-Launch Quality Assurance)

---

## 1. Executive Summary

This design document defines the end-to-end (E2E) testing architecture for PodForger. The goal is to test the complete user journey through real browser interactions against a fully isolated test stack, providing maximum confidence before production launch.

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| **Test Stack** | Isolated Docker Compose | Dev environment unaffected during test runs |
| **Frontend Port** | localhost:3033 | Separate from dev (3000) |
| **Backend Port** | localhost:8088 | Separate from dev (8000) |
| **Database** | Testcontainers PostgreSQL | Fresh DB per test session |
| **PodForger APIs** | Real | Full stack confidence |
| **External APIs** | Mocked (Stripe, Tavily, Brevo) | Cost, reliability, speed |
| **TTS Service** | Mocked | Too slow (30-90s per episode) |
| **Parallelization** | Unique emails per test | Parallel-safe test isolation |
| **No Test Mode Flag** | Direct DB manipulation | Keep production code clean, tests more realistic |

### Critical Safety Constraint

> **⚠️ DATABASE ISOLATION IS MANDATORY**
>
> E2E tests must NEVER connect to the development or production database.
> All database operations use a dedicated Testcontainers PostgreSQL instance.
> The E2E stack includes validation to FAIL if database URL looks like dev/prod.

### Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Development Environment                          │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐          │
│  │ Frontend :3000  │  │ Backend :8000   │  │ PostgreSQL      │          │
│  │ (Your dev work) │  │ (Your dev work) │  │ (Dev database)  │          │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘          │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│                    E2E Test Environment (Isolated)                       │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐          │
│  │ Frontend :3033  │  │ Backend :8088   │  │ Testcontainers  │          │
│  │ (Test instance) │  │ (Test instance) │  │ PostgreSQL      │          │
│  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘          │
│           │                    │                    │                    │
│           └────────────────────┴────────────────────┘                    │
│                                │                                         │
│  ┌─────────────────────────────┴─────────────────────────────┐          │
│  │                    Playwright Browser                      │          │
│  │  ┌─────────────────────────────────────────────────────┐  │          │
│  │  │ Route Interception (Mocked External APIs)           │  │          │
│  │  │ • Stripe API → Mock checkout/webhooks               │  │          │
│  │  │ • Tavily API → Mock search results                  │  │          │
│  │  │ • Brevo API → Mock email sending                    │  │          │
│  │  │ • TTS Service → Mock job completion                 │  │          │
│  │  └─────────────────────────────────────────────────────┘  │          │
│  └───────────────────────────────────────────────────────────┘          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Goals

### Primary Goals

1. **Production Confidence**: Test complete user journeys through real frontend → backend → database
2. **Development Isolation**: E2E tests run independently without affecting dev environment
3. **Parallel Execution**: Tests run concurrently for faster feedback
4. **Visual Regression**: Catch unintended UI changes with screenshot comparisons
5. **Maintainability**: Page Object Model pattern for reusable, readable tests

### Success Criteria

- [ ] E2E stack starts/stops automatically with tests
- [ ] Critical user journey tests pass (registration → upgrade → podcast → episode → listen)
- [ ] Tests are parallel-safe with unique test data
- [ ] External APIs (Stripe, Tavily, Brevo, TTS) are fully mocked
- [ ] Visual regression baselines established for key pages
- [ ] Test execution completes in < 10 minutes
- [ ] Zero interference with development environment

### Design Philosophy: No Backend Test Mode

> **Key Decision**: The backend runs in NORMAL mode during E2E tests. No special `ENVIRONMENT=test` flag.

**Why?**
1. **Production code stays clean** - No `if (test_mode)` conditionals cluttering the codebase
2. **Tests are more realistic** - We test exactly what runs in production
3. **Fewer surprises in prod** - Test-only code paths can't hide bugs

**How we handle test-specific needs:**

| Need | Instead of Test Flag | E2E Approach |
|------|---------------------|--------------|
| Skip email verification | Auto-verify in backend | Direct DB: `UPDATE users SET is_verified = true` |
| Bypass rate limits | Disable in test mode | Direct DB: `DELETE FROM rate_limit_records` |
| Set user tier | API call with bypass | Direct DB: `UPDATE users SET tier_id = ?` |
| Reset database | `/test/reset-db` endpoint | Fresh Testcontainers DB per session |

This approach requires the E2E tests to have direct database access (via the `DatabaseFixture`), but keeps all production code paths unchanged.

---

## 3. Docker Compose E2E Stack

### 3.1 Stack Configuration

**File**: `docker-compose.e2e.yml`

```yaml
version: '3.8'

services:
  # ===========================================
  # E2E Test Database (Testcontainers-managed)
  # ===========================================
  # Note: PostgreSQL is managed by Testcontainers in global-setup.ts
  # This allows fresh database per test session with automatic cleanup

  # ===========================================
  # E2E Backend Service
  # ===========================================
  e2e-backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: podforger-e2e-backend
    ports:
      - "8088:8000"  # Exposed on different port than dev
    environment:
      # CRITICAL: Database URL from Testcontainers ONLY
      # This is validated in entrypoint to prevent dev/prod connection
      - DATABASE_URL=${E2E_DATABASE_URL:?E2E_DATABASE_URL must be set}
      - SECRET_KEY=e2e-test-secret-key-not-for-production
      - FRONTEND_URL=http://localhost:3033
      - CORS_ORIGINS=http://localhost:3033
      # External API keys (mock values - real APIs mocked at Playwright level)
      - STRIPE_SECRET_KEY=sk_test_e2e_mock_key
      - STRIPE_WEBHOOK_SECRET=whsec_e2e_mock_secret
      - TAVILY_API_KEY=tvly_e2e_mock_key
      - BREVO_API_KEY=brevo_e2e_mock_key
      # TTS disabled (mocked at Playwright level)
      - TTS_SERVICE_URL=http://mock-tts-not-running:9999
      - TTS_ENABLED=false
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 5s
      timeout: 5s
      retries: 10
    networks:
      - e2e-network
    depends_on:
      e2e-db-ready:
        condition: service_completed_successfully

  # ===========================================
  # E2E Frontend Service
  # ===========================================
  e2e-frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
      args:
        - NEXT_PUBLIC_API_URL=http://localhost:8088
    container_name: podforger-e2e-frontend
    ports:
      - "3033:3000"  # Exposed on different port than dev
    environment:
      - NODE_ENV=test
      - NEXT_PUBLIC_API_URL=http://e2e-backend:8000
      - NEXTAUTH_URL=http://localhost:3033
      - NEXTAUTH_SECRET=e2e-nextauth-secret
      # Stripe public key for frontend
      - NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_test_mock
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:3000"]
      interval: 5s
      timeout: 5s
      retries: 10
    networks:
      - e2e-network
    depends_on:
      e2e-backend:
        condition: service_healthy

  # ===========================================
  # Database Ready Signal
  # ===========================================
  e2e-db-ready:
    image: busybox
    container_name: podforger-e2e-db-ready
    command: echo "Database ready signal - Testcontainers manages the actual DB"
    networks:
      - e2e-network

networks:
  e2e-network:
    name: podforger-e2e-network
    driver: bridge
```

### 3.2 Stack Management

**Commands** (added to Makefile):

```makefile
# ===========================================
# E2E Test Stack Commands
# ===========================================

.PHONY: e2e-stack-up e2e-stack-down e2e-stack-logs e2e-test e2e-test-ui

# Start E2E test stack (frontend + backend only, DB managed by Testcontainers)
e2e-stack-up:
	@echo "🚀 Starting E2E test stack..."
	docker-compose -f docker-compose.e2e.yml -p podforger-e2e up -d --build
	@echo "⏳ Waiting for services to be healthy..."
	@sleep 10
	@echo "✅ E2E stack ready at:"
	@echo "   Frontend: http://localhost:3033"
	@echo "   Backend:  http://localhost:8088"

# Stop E2E test stack
e2e-stack-down:
	@echo "🛑 Stopping E2E test stack..."
	docker-compose -f docker-compose.e2e.yml -p podforger-e2e down -v --remove-orphans
	@echo "✅ E2E stack stopped"

# View E2E stack logs
e2e-stack-logs:
	docker-compose -f docker-compose.e2e.yml -p podforger-e2e logs -f

# Run E2E tests (starts stack, runs tests, stops stack)
e2e-test:
	@echo "🧪 Running E2E tests..."
	cd frontend && npm run test:e2e

# Run E2E tests with Playwright UI (interactive mode)
e2e-test-ui:
	@echo "🎭 Opening Playwright UI..."
	cd frontend && npm run test:e2e:ui

# Run specific E2E test file
e2e-test-file:
	cd frontend && npx playwright test $(FILE)

# View E2E test report
e2e-report:
	cd frontend && npx playwright show-report
```

### 3.3 What's NOT in the E2E Stack

**Explicitly excluded services** (mocked instead):

| Service | Reason | Mocking Strategy |
|---------|--------|------------------|
| **Chatterbox TTS** | 30-90s per episode | Playwright route interception |
| **VibeVoice TTS** | 30-90s per episode | Playwright route interception |
| **Stripe** | External API, costs money | Playwright route interception |
| **Tavily** | External API, costs money | Playwright route interception |
| **Brevo** | External API, email sending | Playwright route interception |

---

## 4. Test Infrastructure

### 4.1 Global Setup/Teardown

**File**: `frontend/tests/e2e/global-setup.ts`

```typescript
import { FullConfig } from '@playwright/test';
import { PostgreSqlContainer, StartedPostgreSqlContainer } from '@testcontainers/postgresql';
import { execSync } from 'child_process';
import { writeFileSync } from 'fs';

let postgresContainer: StartedPostgreSqlContainer;

// ============================================================
// CRITICAL: Database URL Safety Validation
// ============================================================
const FORBIDDEN_DB_PATTERNS = [
  'podforger_dev',      // Dev database
  'podforger_prod',     // Production database
  'localhost:5432',     // Default dev PostgreSQL port
  '127.0.0.1:5432',     // Default dev PostgreSQL port
  'podforger-postgres', // Dev container name
];

function validateDatabaseUrl(url: string): void {
  for (const pattern of FORBIDDEN_DB_PATTERNS) {
    if (url.includes(pattern)) {
      throw new Error(
        `🚨 SAFETY VIOLATION: Database URL contains forbidden pattern "${pattern}"\n` +
        `E2E tests must NEVER connect to dev/prod database.\n` +
        `Expected: Testcontainers PostgreSQL with random port\n` +
        `Got: ${url}`
      );
    }
  }

  // Testcontainers uses random high ports (32768+)
  const portMatch = url.match(/:(\d+)\//);
  if (portMatch) {
    const port = parseInt(portMatch[1]);
    if (port === 5432) {
      throw new Error(
        `🚨 SAFETY VIOLATION: Port 5432 is the default PostgreSQL port.\n` +
        `E2E tests should use Testcontainers with random high port.\n` +
        `Got: ${url}`
      );
    }
  }

  console.log('✅ Database URL validated - safe for E2E testing');
}

export default async function globalSetup(config: FullConfig) {
  console.log('🚀 E2E Global Setup Starting...');

  // 1. Start Testcontainers PostgreSQL
  console.log('📦 Starting PostgreSQL container...');
  postgresContainer = await new PostgreSqlContainer('postgres:15')
    .withDatabase('podforger_e2e')
    .withUsername('podforger_e2e')
    .withPassword('e2e_password')
    .withExposedPorts(5432)
    .start();

  const databaseUrl = `postgresql://podforger_e2e:e2e_password@${postgresContainer.getHost()}:${postgresContainer.getMappedPort(5432)}/podforger_e2e`;

  // CRITICAL: Validate database URL before proceeding
  validateDatabaseUrl(databaseUrl);

  // Store for teardown and tests
  process.env.E2E_DATABASE_URL = databaseUrl;
  process.env.E2E_POSTGRES_CONTAINER_ID = postgresContainer.getId();

  // Write to temp file for Docker Compose to read
  writeFileSync('.e2e-db-url', databaseUrl);

  console.log(`✅ PostgreSQL ready at ${postgresContainer.getHost()}:${postgresContainer.getMappedPort(5432)}`);

  // 2. Run Alembic migrations
  console.log('🔄 Running database migrations...');
  execSync(`cd ../backend && DATABASE_URL="${databaseUrl}" alembic upgrade head`, {
    stdio: 'inherit',
  });

  // 3. Run E2E seed data
  console.log('🌱 Seeding E2E test data...');
  execSync(`cd ../backend && DATABASE_URL="${databaseUrl}" python -m app.seeds.e2e_seed`, {
    stdio: 'inherit',
  });

  // 4. Start E2E Docker stack
  console.log('🐳 Starting E2E Docker stack...');
  execSync(`E2E_DATABASE_URL="${databaseUrl}" docker-compose -f docker-compose.e2e.yml -p podforger-e2e up -d --build`, {
    stdio: 'inherit',
    cwd: '..',
  });

  // 5. Wait for services to be healthy
  console.log('⏳ Waiting for services to be healthy...');
  await waitForHealthy('http://localhost:8088/health', 60000);
  await waitForHealthy('http://localhost:3033', 60000);

  console.log('✅ E2E Global Setup Complete');
}

async function waitForHealthy(url: string, timeout: number): Promise<void> {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    try {
      const response = await fetch(url);
      if (response.ok) return;
    } catch {
      // Service not ready yet
    }
    await new Promise(resolve => setTimeout(resolve, 1000));
  }
  throw new Error(`Service at ${url} not healthy after ${timeout}ms`);
}
```

**File**: `frontend/tests/e2e/global-teardown.ts`

```typescript
import { FullConfig } from '@playwright/test';
import { execSync } from 'child_process';
import { unlinkSync, existsSync } from 'fs';

export default async function globalTeardown(config: FullConfig) {
  console.log('🧹 E2E Global Teardown Starting...');

  // 1. Stop E2E Docker stack
  console.log('🛑 Stopping E2E Docker stack...');
  try {
    execSync('docker-compose -f docker-compose.e2e.yml -p podforger-e2e down -v --remove-orphans', {
      stdio: 'inherit',
      cwd: '..',
    });
  } catch (e) {
    console.warn('Warning: Could not stop Docker stack:', e);
  }

  // 2. Stop Testcontainers PostgreSQL
  const containerId = process.env.E2E_POSTGRES_CONTAINER_ID;
  if (containerId) {
    console.log('📦 Stopping PostgreSQL container...');
    try {
      execSync(`docker stop ${containerId} && docker rm ${containerId}`, {
        stdio: 'inherit',
      });
    } catch (e) {
      console.warn('Warning: Could not stop PostgreSQL container:', e);
    }
  }

  // 3. Cleanup temp files
  if (existsSync('.e2e-db-url')) {
    unlinkSync('.e2e-db-url');
  }

  console.log('✅ E2E Global Teardown Complete');
}
```

### 4.2 Playwright Configuration

**File**: `frontend/playwright.config.ts` (updated)

```typescript
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e/specs',

  // Test execution
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 2 : 4,  // Parallel workers

  // Timeouts
  timeout: 60000,  // 60s per test (some flows are longer)
  expect: {
    timeout: 10000,
  },

  // Reporting
  reporter: [
    ['html', { open: 'never' }],
    ['list'],
    ['json', { outputFile: 'test-results/results.json' }],
  ],

  // Global setup/teardown
  globalSetup: './tests/e2e/global-setup.ts',
  globalTeardown: './tests/e2e/global-teardown.ts',

  // Artifacts
  outputDir: 'test-results/',
  use: {
    // E2E test stack URLs
    baseURL: 'http://localhost:3033',

    // Tracing and screenshots
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',

    // Browser settings
    viewport: { width: 1280, height: 720 },
    actionTimeout: 15000,
    navigationTimeout: 30000,
  },

  // Browser projects
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'chromium-dark',
      use: {
        ...devices['Desktop Chrome'],
        colorScheme: 'dark',
      },
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },
    {
      name: 'mobile-chrome',
      use: { ...devices['Pixel 5'] },
    },
  ],

  // Screenshot comparison settings
  expect: {
    toHaveScreenshot: {
      maxDiffPixels: 100,
      threshold: 0.2,
    },
  },
});
```

---

## 5. Test Fixtures Architecture

### 5.1 Database Fixture (Direct DB Manipulation)

**File**: `frontend/tests/e2e/fixtures/database.fixture.ts`

This fixture provides direct database access for test setup/teardown operations.
**No backend test mode required** - tests manipulate the database directly.

```typescript
import { Pool } from 'pg';
import { readFileSync } from 'fs';

export interface DatabaseFixture {
  query(sql: string, params?: any[]): Promise<any>;
  verifyUserEmail(email: string): Promise<void>;
  clearRateLimits(email: string): Promise<void>;
  setUserTier(email: string, tierName: 'Free' | 'Pro' | 'Enterprise'): Promise<void>;
  getUserByEmail(email: string): Promise<any>;
  cleanup(): Promise<void>;
}

export function createDatabaseFixture(): DatabaseFixture {
  // Read database URL from temp file created by global-setup
  const databaseUrl = process.env.E2E_DATABASE_URL || readFileSync('.e2e-db-url', 'utf-8').trim();

  const pool = new Pool({ connectionString: databaseUrl });

  return {
    async query(sql: string, params?: any[]) {
      const client = await pool.connect();
      try {
        return await client.query(sql, params);
      } finally {
        client.release();
      }
    },

    // =========================================
    // Skip email verification by setting is_verified = true
    // =========================================
    async verifyUserEmail(email: string) {
      await this.query(
        `UPDATE users SET is_verified = true, email_verified_at = NOW() WHERE email = $1`,
        [email]
      );
    },

    // =========================================
    // Clear rate limit records for a user
    // =========================================
    async clearRateLimits(email: string) {
      // Clear login attempts
      await this.query(
        `DELETE FROM rate_limit_records WHERE identifier = $1`,
        [email]
      );
      // Clear any IP-based limits (if applicable)
      await this.query(
        `DELETE FROM rate_limit_records WHERE identifier LIKE 'ip:%'`
      );
    },

    // =========================================
    // Set user tier directly in database
    // =========================================
    async setUserTier(email: string, tierName: 'Free' | 'Pro' | 'Enterprise') {
      const tierResult = await this.query(
        `SELECT tier_id FROM tier_configs WHERE name = $1`,
        [tierName]
      );
      if (tierResult.rows.length === 0) {
        throw new Error(`Tier "${tierName}" not found in database`);
      }
      const tierId = tierResult.rows[0].tier_id;

      await this.query(
        `UPDATE users SET tier_id = $1 WHERE email = $2`,
        [tierId, email]
      );
    },

    async getUserByEmail(email: string) {
      const result = await this.query(
        `SELECT * FROM users WHERE email = $1`,
        [email]
      );
      return result.rows[0] || null;
    },

    async cleanup() {
      await pool.end();
    },
  };
}
```

### 5.2 Base Fixtures

**File**: `frontend/tests/e2e/fixtures/index.ts`

```typescript
import { test as base, Page, BrowserContext } from '@playwright/test';
import { AuthFixture, createAuthFixture } from './auth.fixture';
import { MocksFixture, createMocksFixture } from './mocks.fixture';
import { DataFixture, createDataFixture } from './data.fixture';
import { DatabaseFixture, createDatabaseFixture } from './database.fixture';

// Extend Playwright test with custom fixtures
export const test = base.extend<{
  db: DatabaseFixture;
  auth: AuthFixture;
  mocks: MocksFixture;
  testData: DataFixture;
  authenticatedPage: Page;
  proUserPage: Page;
}>({
  // Direct database access for test setup
  db: async ({}, use) => {
    const db = createDatabaseFixture();
    await use(db);
    await db.cleanup();
  },

  // Authentication helpers (with DB access for email verification)
  auth: async ({ page, db }, use) => {
    await use(createAuthFixture(page, db));
  },

  // External API mocks
  mocks: async ({ page }, use) => {
    const mocks = createMocksFixture(page);
    await mocks.setupAll();
    await use(mocks);
  },

  // Test data generators
  testData: async ({}, use) => {
    await use(createDataFixture());
  },

  // Pre-authenticated page (free tier user)
  authenticatedPage: async ({ page, auth, testData, mocks }, use) => {
    await mocks.setupAll();
    const user = testData.createUniqueUser();
    await auth.registerAndLogin(user);
    await use(page);
  },

  // Pre-authenticated Pro user page
  proUserPage: async ({ page, auth, testData, mocks }, use) => {
    await mocks.setupAll();
    const user = testData.createUniqueUser();
    await auth.registerAndLogin(user);
    await auth.upgradeToPro();
    await use(page);
  },
});

export { expect } from '@playwright/test';
```

### 5.3 Authentication Fixture

**File**: `frontend/tests/e2e/fixtures/auth.fixture.ts`

The auth fixture uses direct database manipulation instead of relying on test mode flags.

```typescript
import { Page, expect } from '@playwright/test';
import { DatabaseFixture } from './database.fixture';

export interface AuthFixture {
  register(user: TestUser): Promise<void>;
  login(email: string, password: string): Promise<void>;
  registerAndLogin(user: TestUser): Promise<void>;
  logout(): Promise<void>;
  upgradeToPro(): Promise<void>;
}

export interface TestUser {
  email: string;
  password: string;
  firstName: string;
  lastName: string;
}

export function createAuthFixture(page: Page, db: DatabaseFixture): AuthFixture {
  return {
    async register(user: TestUser) {
      await page.goto('/auth/register');
      await page.fill('[name="firstName"]', user.firstName);
      await page.fill('[name="lastName"]', user.lastName);
      await page.fill('[name="email"]', user.email);
      await page.fill('[name="password"]', user.password);
      await page.fill('[name="confirmPassword"]', user.password);
      await page.click('button[type="submit"]');

      // Wait for registration to complete
      await expect(page).toHaveURL(/\/(dashboard|verify-email)/);

      // DIRECT DB MANIPULATION: Verify email immediately
      // This avoids needing a test mode flag in the backend
      await db.verifyUserEmail(user.email);
    },

    async login(email: string, password: string) {
      // Clear any rate limits before login attempt
      await db.clearRateLimits(email);

      await page.goto('/auth/signin');
      await page.fill('[name="email"]', email);
      await page.fill('[name="password"]', password);
      await page.click('button[type="submit"]');

      // Wait for dashboard
      await expect(page).toHaveURL('/dashboard');
    },

    async registerAndLogin(user: TestUser) {
      await this.register(user);
      // If redirected to verify-email, skip verification for E2E
      // (backend should auto-verify in test mode)
      if (page.url().includes('verify-email')) {
        await page.goto('/dashboard');
      }
      await expect(page).toHaveURL('/dashboard');
    },

    async logout() {
      await page.goto('/auth/signout');
      await page.click('button:has-text("Sign Out")');
      await expect(page).toHaveURL('/');
    },

    async upgradeToPro() {
      await page.goto('/dashboard/upgrade');
      await page.click('[data-testid="pro-plan-card"]');
      await page.click('button:has-text("Subscribe")');

      // Stripe checkout is mocked - will redirect back immediately
      await expect(page).toHaveURL(/\/dashboard/);

      // Verify Pro badge appears
      await expect(page.locator('[data-testid="tier-badge"]')).toHaveText('Pro');
    },
  };
}
```

### 5.3 External API Mocks Fixture

**File**: `frontend/tests/e2e/fixtures/mocks.fixture.ts`

```typescript
import { Page, Route } from '@playwright/test';

export interface MocksFixture {
  setupAll(): Promise<void>;
  setupStripe(): Promise<void>;
  setupTavily(): Promise<void>;
  setupBrevo(): Promise<void>;
  setupTTS(): Promise<void>;
}

export function createMocksFixture(page: Page): MocksFixture {
  return {
    async setupAll() {
      await this.setupStripe();
      await this.setupTavily();
      await this.setupBrevo();
      await this.setupTTS();
    },

    // =========================================
    // Stripe API Mocks
    // =========================================
    async setupStripe() {
      // Mock Stripe Checkout Session creation
      await page.route('**/api/v1/billing/checkout-session', async (route) => {
        await route.fulfill({
          status: 200,
          json: {
            checkout_url: 'http://localhost:3033/dashboard?checkout=success',
            session_id: 'cs_test_mock_' + Date.now(),
          },
        });
      });

      // Mock Stripe Customer Portal
      await page.route('**/api/v1/billing/customer-portal', async (route) => {
        await route.fulfill({
          status: 200,
          json: {
            portal_url: 'http://localhost:3033/dashboard/settings/billing',
          },
        });
      });

      // Mock direct Stripe API calls (if any reach browser)
      await page.route('**/api.stripe.com/**', async (route) => {
        await route.fulfill({ status: 200, json: { success: true } });
      });
    },

    // =========================================
    // Tavily Search API Mocks
    // =========================================
    async setupTavily() {
      await page.route('**/api/v1/research/**', async (route) => {
        await route.fulfill({
          status: 200,
          json: {
            results: [
              {
                title: 'Mock Research Result 1',
                url: 'https://example.com/article1',
                content: 'This is mock content for E2E testing...',
                score: 0.95,
              },
              {
                title: 'Mock Research Result 2',
                url: 'https://example.com/article2',
                content: 'Another mock article for testing purposes...',
                score: 0.87,
              },
            ],
            query: 'test query',
          },
        });
      });
    },

    // =========================================
    // Brevo Email API Mocks
    // =========================================
    async setupBrevo() {
      // Mock email sending endpoints
      await page.route('**/api/v1/email/**', async (route) => {
        await route.fulfill({
          status: 200,
          json: { message_id: 'mock_email_' + Date.now(), status: 'sent' },
        });
      });
    },

    // =========================================
    // TTS Service Mocks
    // =========================================
    async setupTTS() {
      // Mock TTS job creation
      await page.route('**/api/v1/tts/jobs', async (route) => {
        const jobId = 'tts_job_' + Date.now();
        await route.fulfill({
          status: 200,
          json: {
            job_id: jobId,
            status: 'completed',  // Immediately complete for E2E
            audio_url: '/mock-audio/episode.mp3',
          },
        });
      });

      // Mock TTS job status
      await page.route('**/api/v1/tts/jobs/*', async (route) => {
        await route.fulfill({
          status: 200,
          json: {
            status: 'completed',
            progress: 100,
            audio_url: '/mock-audio/episode.mp3',
          },
        });
      });

      // Mock audio file serving
      await page.route('**/mock-audio/**', async (route) => {
        // Return a tiny valid MP3 file (silence)
        const silentMp3 = Buffer.from([
          0xFF, 0xFB, 0x90, 0x00, 0x00, 0x00, 0x00, 0x00,
          0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        ]);
        await route.fulfill({
          status: 200,
          contentType: 'audio/mpeg',
          body: silentMp3,
        });
      });
    },
  };
}
```

### 5.4 Test Data Fixture

**File**: `frontend/tests/e2e/fixtures/data.fixture.ts`

```typescript
import { randomUUID } from 'crypto';

export interface DataFixture {
  createUniqueUser(): TestUser;
  createUniquePodcast(): TestPodcast;
  getUniqueEmail(): string;
}

interface TestUser {
  email: string;
  password: string;
  firstName: string;
  lastName: string;
}

interface TestPodcast {
  name: string;
  description: string;
  contentAreaId: number;
}

export function createDataFixture(): DataFixture {
  // Use UUID suffix for uniqueness across parallel tests
  const testRunId = randomUUID().slice(0, 8);
  let counter = 0;

  return {
    createUniqueUser(): TestUser {
      counter++;
      return {
        email: `e2e_${testRunId}_${counter}@test.podforger.com`,
        password: 'TestPassword123!',
        firstName: 'E2E',
        lastName: `User${counter}`,
      };
    },

    createUniquePodcast(): TestPodcast {
      counter++;
      return {
        name: `E2E Test Podcast ${testRunId}_${counter}`,
        description: 'Automated E2E test podcast',
        contentAreaId: 1,  // Technology (from seed data)
      };
    },

    getUniqueEmail(): string {
      counter++;
      return `e2e_${testRunId}_${counter}@test.podforger.com`;
    },
  };
}
```

---

## 6. Page Object Models

### 6.1 Base Page

**File**: `frontend/tests/e2e/pages/BasePage.ts`

```typescript
import { Page, Locator, expect } from '@playwright/test';

export abstract class BasePage {
  constructor(protected page: Page) {}

  // Common navigation
  async goto(path: string) {
    await this.page.goto(path);
  }

  // Common assertions
  async expectUrl(pattern: string | RegExp) {
    await expect(this.page).toHaveURL(pattern);
  }

  async expectVisible(selector: string) {
    await expect(this.page.locator(selector)).toBeVisible();
  }

  async expectText(selector: string, text: string) {
    await expect(this.page.locator(selector)).toHaveText(text);
  }

  // Common interactions
  async click(selector: string) {
    await this.page.click(selector);
  }

  async fill(selector: string, value: string) {
    await this.page.fill(selector, value);
  }

  // Wait helpers
  async waitForNavigation() {
    await this.page.waitForLoadState('networkidle');
  }

  async waitForSelector(selector: string) {
    await this.page.waitForSelector(selector);
  }
}
```

### 6.2 Dashboard Page

**File**: `frontend/tests/e2e/pages/DashboardPage.ts`

```typescript
import { Page, expect } from '@playwright/test';
import { BasePage } from './BasePage';

export class DashboardPage extends BasePage {
  // Locators
  private readonly createPodcastBtn = '[data-testid="create-podcast-btn"]';
  private readonly podcastList = '[data-testid="podcast-list"]';
  private readonly usageCard = '[data-testid="usage-card"]';
  private readonly tierBadge = '[data-testid="tier-badge"]';
  private readonly upgradeBtn = '[data-testid="upgrade-btn"]';

  constructor(page: Page) {
    super(page);
  }

  async navigate() {
    await this.goto('/dashboard');
    await this.waitForNavigation();
  }

  async expectDashboardLoaded() {
    await this.expectVisible(this.usageCard);
  }

  async expectTier(tier: 'Free' | 'Pro' | 'Enterprise') {
    await this.expectText(this.tierBadge, tier);
  }

  async clickCreatePodcast() {
    await this.click(this.createPodcastBtn);
  }

  async clickUpgrade() {
    await this.click(this.upgradeBtn);
  }

  async getPodcastCount(): Promise<number> {
    const list = this.page.locator(this.podcastList);
    const items = list.locator('[data-testid="podcast-card"]');
    return await items.count();
  }
}
```

### 6.3 Podcast Page

**File**: `frontend/tests/e2e/pages/PodcastPage.ts`

```typescript
import { Page, expect } from '@playwright/test';
import { BasePage } from './BasePage';

interface PodcastData {
  name: string;
  description: string;
  contentAreaId?: number;
}

export class PodcastPage extends BasePage {
  // Locators
  private readonly nameInput = '[name="name"]';
  private readonly descriptionInput = '[name="description"]';
  private readonly contentAreaSelect = '[data-testid="content-area-select"]';
  private readonly submitBtn = 'button[type="submit"]';
  private readonly generateEpisodeBtn = '[data-testid="generate-episode-btn"]';
  private readonly episodeList = '[data-testid="episode-list"]';
  private readonly episodeCard = '[data-testid="episode-card"]';

  constructor(page: Page) {
    super(page);
  }

  async createPodcast(data: PodcastData) {
    // Fill form
    await this.fill(this.nameInput, data.name);
    await this.fill(this.descriptionInput, data.description);

    if (data.contentAreaId) {
      await this.page.click(this.contentAreaSelect);
      await this.page.click(`[data-value="${data.contentAreaId}"]`);
    }

    await this.click(this.submitBtn);

    // Wait for redirect to podcast detail
    await this.page.waitForURL(/\/podcasts\/\d+/);
  }

  async generateEpisode() {
    await this.click(this.generateEpisodeBtn);

    // Wait for episode generation (mocked to be instant)
    await this.page.waitForSelector('[data-testid="episode-ready"]', {
      timeout: 30000,
    });
  }

  async getEpisodeCount(): Promise<number> {
    const list = this.page.locator(this.episodeList);
    return await list.locator(this.episodeCard).count();
  }

  async clickFirstEpisode() {
    await this.page.locator(this.episodeCard).first().click();
  }
}
```

### 6.4 Episode Page

**File**: `frontend/tests/e2e/pages/EpisodePage.ts`

```typescript
import { Page, expect } from '@playwright/test';
import { BasePage } from './BasePage';

export class EpisodePage extends BasePage {
  // Locators
  private readonly audioPlayer = '[data-testid="audio-player"]';
  private readonly playBtn = '[data-testid="play-btn"]';
  private readonly pauseBtn = '[data-testid="pause-btn"]';
  private readonly scriptDisplay = '[data-testid="script-display"]';
  private readonly segmentList = '[data-testid="segment-list"]';
  private readonly publishBtn = '[data-testid="publish-btn"]';

  constructor(page: Page) {
    super(page);
  }

  async expectEpisodeLoaded() {
    await this.expectVisible(this.audioPlayer);
    await this.expectVisible(this.scriptDisplay);
  }

  async playAudio() {
    await this.click(this.playBtn);
    await this.expectVisible(this.pauseBtn);
  }

  async pauseAudio() {
    await this.click(this.pauseBtn);
    await this.expectVisible(this.playBtn);
  }

  async getSegmentCount(): Promise<number> {
    const list = this.page.locator(this.segmentList);
    return await list.locator('[data-testid="segment-item"]').count();
  }

  async publishEpisode() {
    await this.click(this.publishBtn);
    await this.page.waitForSelector('[data-testid="published-badge"]');
  }
}
```

---

## 7. Critical Journey Tests

### 7.1 Full User Journey Test

**File**: `frontend/tests/e2e/specs/critical-journeys/full-journey.spec.ts`

```typescript
import { test, expect } from '../../fixtures';
import { DashboardPage } from '../../pages/DashboardPage';
import { PodcastPage } from '../../pages/PodcastPage';
import { EpisodePage } from '../../pages/EpisodePage';

test.describe('Critical User Journey', () => {
  test('complete flow: register → upgrade → create podcast → generate episode → listen', async ({
    page,
    auth,
    testData,
    mocks,
  }) => {
    // Setup mocks
    await mocks.setupAll();

    // Initialize page objects
    const dashboard = new DashboardPage(page);
    const podcastPage = new PodcastPage(page);
    const episodePage = new EpisodePage(page);

    // =========================================
    // Step 1: User Registration
    // =========================================
    const user = testData.createUniqueUser();
    await auth.registerAndLogin(user);

    await dashboard.navigate();
    await dashboard.expectDashboardLoaded();
    await dashboard.expectTier('Free');

    // =========================================
    // Step 2: Upgrade to Pro
    // =========================================
    await dashboard.clickUpgrade();
    await auth.upgradeToPro();

    await dashboard.navigate();
    await dashboard.expectTier('Pro');

    // =========================================
    // Step 3: Create Podcast
    // =========================================
    await dashboard.clickCreatePodcast();

    const podcast = testData.createUniquePodcast();
    await podcastPage.createPodcast(podcast);

    // =========================================
    // Step 4: Generate Episode
    // =========================================
    await podcastPage.generateEpisode();

    const episodeCount = await podcastPage.getEpisodeCount();
    expect(episodeCount).toBeGreaterThan(0);

    // =========================================
    // Step 5: Listen to Episode
    // =========================================
    await podcastPage.clickFirstEpisode();
    await episodePage.expectEpisodeLoaded();

    // Play audio (mocked to silent MP3)
    await episodePage.playAudio();

    // Verify audio player state
    await expect(page.locator('[data-testid="pause-btn"]')).toBeVisible();
  });
});
```

### 7.2 Individual Journey Tests

**File**: `frontend/tests/e2e/specs/critical-journeys/user-registration.spec.ts`

```typescript
import { test, expect } from '../../fixtures';

test.describe('User Registration', () => {
  test('successful registration with valid data', async ({ page, auth, testData, mocks }) => {
    await mocks.setupAll();
    const user = testData.createUniqueUser();

    await auth.register(user);

    // Should redirect to dashboard or verify-email
    await expect(page).toHaveURL(/\/(dashboard|verify-email)/);
  });

  test('registration fails with existing email', async ({ page, auth, testData, mocks }) => {
    await mocks.setupAll();
    const user = testData.createUniqueUser();

    // Register first time
    await auth.register(user);
    await auth.logout();

    // Try to register again with same email
    await page.goto('/auth/register');
    await page.fill('[name="firstName"]', 'Another');
    await page.fill('[name="lastName"]', 'User');
    await page.fill('[name="email"]', user.email);
    await page.fill('[name="password"]', user.password);
    await page.fill('[name="confirmPassword"]', user.password);
    await page.click('button[type="submit"]');

    // Should show error
    await expect(page.locator('[data-testid="error-message"]')).toBeVisible();
  });

  test('registration validates password strength', async ({ page, testData, mocks }) => {
    await mocks.setupAll();

    await page.goto('/auth/register');
    await page.fill('[name="firstName"]', 'Test');
    await page.fill('[name="lastName"]', 'User');
    await page.fill('[name="email"]', testData.getUniqueEmail());
    await page.fill('[name="password"]', 'weak');  // Too weak
    await page.fill('[name="confirmPassword"]', 'weak');
    await page.click('button[type="submit"]');

    // Should show password error
    await expect(page.locator('text=password')).toBeVisible();
  });
});
```

**File**: `frontend/tests/e2e/specs/critical-journeys/upgrade-to-pro.spec.ts`

```typescript
import { test, expect } from '../../fixtures';
import { DashboardPage } from '../../pages/DashboardPage';

test.describe('Upgrade to Pro', () => {
  test('free user can upgrade to pro', async ({ authenticatedPage, auth }) => {
    const dashboard = new DashboardPage(authenticatedPage);

    await dashboard.navigate();
    await dashboard.expectTier('Free');

    await auth.upgradeToPro();

    await dashboard.navigate();
    await dashboard.expectTier('Pro');
  });

  test('upgrade shows plan comparison', async ({ authenticatedPage }) => {
    await authenticatedPage.goto('/dashboard/upgrade');

    // Should show both plans
    await expect(authenticatedPage.locator('[data-testid="free-plan-card"]')).toBeVisible();
    await expect(authenticatedPage.locator('[data-testid="pro-plan-card"]')).toBeVisible();

    // Pro plan should have more features listed
    const proFeatures = authenticatedPage.locator('[data-testid="pro-plan-card"] [data-testid="feature-item"]');
    const freeFeatures = authenticatedPage.locator('[data-testid="free-plan-card"] [data-testid="feature-item"]');

    expect(await proFeatures.count()).toBeGreaterThan(await freeFeatures.count());
  });
});
```

---

## 8. Visual Regression Tests

### 8.1 Visual Test Configuration

**File**: `frontend/tests/e2e/specs/visual/dashboard.visual.spec.ts`

```typescript
import { test, expect } from '../../fixtures';

test.describe('Dashboard Visual Regression', () => {
  test('dashboard matches baseline', async ({ authenticatedPage }) => {
    await authenticatedPage.goto('/dashboard');
    await authenticatedPage.waitForLoadState('networkidle');

    // Full page screenshot
    await expect(authenticatedPage).toHaveScreenshot('dashboard-full.png', {
      fullPage: true,
      maxDiffPixels: 100,
    });
  });

  test('usage card matches baseline', async ({ authenticatedPage }) => {
    await authenticatedPage.goto('/dashboard');
    await authenticatedPage.waitForLoadState('networkidle');

    // Component-level screenshot
    const usageCard = authenticatedPage.locator('[data-testid="usage-card"]');
    await expect(usageCard).toHaveScreenshot('usage-card.png');
  });

  test('dashboard dark mode matches baseline', async ({ authenticatedPage }) => {
    // Enable dark mode
    await authenticatedPage.emulateMedia({ colorScheme: 'dark' });
    await authenticatedPage.goto('/dashboard');
    await authenticatedPage.waitForLoadState('networkidle');

    await expect(authenticatedPage).toHaveScreenshot('dashboard-dark.png', {
      fullPage: true,
    });
  });
});
```

### 8.2 Landing Page Visual Tests

**File**: `frontend/tests/e2e/specs/visual/landing-page.visual.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Landing Page Visual Regression', () => {
  test('landing page hero matches baseline', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    await expect(page).toHaveScreenshot('landing-hero.png', {
      fullPage: false,  // Just viewport
      maxDiffPixels: 50,
    });
  });

  test('pricing section matches baseline', async ({ page }) => {
    await page.goto('/');
    await page.locator('[data-testid="pricing-section"]').scrollIntoViewIfNeeded();

    const pricingSection = page.locator('[data-testid="pricing-section"]');
    await expect(pricingSection).toHaveScreenshot('pricing-section.png');
  });

  test('landing page mobile matches baseline', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });  // iPhone X
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    await expect(page).toHaveScreenshot('landing-mobile.png', {
      fullPage: true,
    });
  });
});
```

---

## 9. E2E Seed Data

### 9.1 E2E Seed Script

**File**: `backend/app/seeds/e2e_seed.py`

```python
"""
E2E Test Seed Data

This script seeds the database with minimal data required for E2E tests.
It runs once at the start of the E2E test suite.

Usage:
    DATABASE_URL="..." python -m app.seeds.e2e_seed
"""

import asyncio
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.models import (
    ContentArea,
    LLMConfiguration,
    TierConfig,
    PromptTemplate,
    NotificationConfig,
)


async def seed_e2e_data():
    """Seed minimal E2E test data."""
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL environment variable required")

    # Convert to async URL if needed
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+asyncpg://")

    engine = create_async_engine(database_url)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        # 1. Content Areas
        content_areas = [
            ContentArea(content_area_id=1, name="Technology", slug="technology", is_active=True),
            ContentArea(content_area_id=2, name="Business", slug="business", is_active=True),
            ContentArea(content_area_id=3, name="Science", slug="science", is_active=True),
        ]
        session.add_all(content_areas)

        # 2. LLM Configurations
        llm_configs = [
            LLMConfiguration(
                config_id=1,
                provider="ollama",
                model_name="qwen2.5:14b",
                usage_context="classification",
                is_active=True,
                priority=1,
            ),
            LLMConfiguration(
                config_id=2,
                provider="ollama",
                model_name="qwen2.5:14b",
                usage_context="script_generation",
                is_active=True,
                priority=1,
            ),
        ]
        session.add_all(llm_configs)

        # 3. Tier Configurations
        tier_configs = [
            TierConfig(
                tier_id=1,
                name="Free",
                monthly_minutes=30,
                max_podcasts=1,
                features=["basic_tts", "standard_quality"],
            ),
            TierConfig(
                tier_id=2,
                name="Pro",
                monthly_minutes=300,
                max_podcasts=10,
                features=["premium_tts", "high_quality", "priority_support"],
                stripe_price_id_monthly="price_test_pro_monthly",
                stripe_price_id_annual="price_test_pro_annual",
            ),
        ]
        session.add_all(tier_configs)

        # 4. Prompt Templates (minimal set for E2E)
        prompt_templates = [
            PromptTemplate(
                template_id=1,
                name="article_classification",
                template="Classify the following article...",
                version=1,
                is_active=True,
            ),
            PromptTemplate(
                template_id=2,
                name="script_generation",
                template="Generate a podcast script...",
                version=1,
                is_active=True,
            ),
        ]
        session.add_all(prompt_templates)

        # 5. Notification Configs
        notification_configs = [
            NotificationConfig(
                config_id=1,
                notification_type="episode_ready",
                is_enabled=True,
                template="Your episode is ready!",
            ),
        ]
        session.add_all(notification_configs)

        await session.commit()
        print("✅ E2E seed data inserted successfully")


if __name__ == "__main__":
    asyncio.run(seed_e2e_data())
```

---

## 10. File Structure Summary

```
frontend/tests/e2e/
├── playwright.config.ts          # Updated Playwright config
├── global-setup.ts               # Start Testcontainers + Docker stack
├── global-teardown.ts            # Stop all services
├── fixtures/
│   ├── index.ts                  # Combined fixture exports
│   ├── auth.fixture.ts           # Authentication helpers
│   ├── mocks.fixture.ts          # External API mocks (Stripe, TTS, etc.)
│   └── data.fixture.ts           # Unique test data generators
├── pages/                        # Page Object Models
│   ├── BasePage.ts
│   ├── DashboardPage.ts
│   ├── PodcastPage.ts
│   ├── EpisodePage.ts
│   ├── UpgradePage.ts
│   └── SettingsPage.ts
├── specs/
│   ├── critical-journeys/        # Priority 1 tests
│   │   ├── full-journey.spec.ts
│   │   ├── user-registration.spec.ts
│   │   ├── upgrade-to-pro.spec.ts
│   │   ├── create-podcast.spec.ts
│   │   └── generate-episode.spec.ts
│   ├── features/                 # Feature-specific tests
│   │   ├── schedules.spec.ts
│   │   ├── notifications.spec.ts
│   │   ├── settings.spec.ts
│   │   └── ...
│   └── visual/                   # Visual regression tests
│       ├── dashboard.visual.spec.ts
│       └── landing-page.visual.spec.ts
└── screenshots/                  # Baseline screenshots (git tracked)
    ├── dashboard-full.png
    ├── dashboard-dark.png
    └── ...

backend/app/seeds/
└── e2e_seed.py                   # E2E test seed data

docker-compose.e2e.yml            # E2E stack configuration
```

---

## 11. Execution Commands

### Quick Reference

| Command | Description |
|---------|-------------|
| `make e2e-test` | Run all E2E tests (starts/stops stack automatically) |
| `make e2e-test-ui` | Open Playwright UI for interactive debugging |
| `make e2e-stack-up` | Start E2E stack manually (for debugging) |
| `make e2e-stack-down` | Stop E2E stack manually |
| `make e2e-report` | View HTML test report |
| `npx playwright test --grep "critical"` | Run only critical journey tests |
| `npx playwright test --update-snapshots` | Update visual regression baselines |

### First-Time Setup

```bash
# 1. Install Playwright browsers
cd frontend && npx playwright install

# 2. Verify Docker is running
docker --version

# 3. Run E2E tests
make e2e-test
```

### Updating Visual Baselines

```bash
# After intentional UI changes
cd frontend && npx playwright test --update-snapshots

# Review changes
git diff tests/e2e/screenshots/

# Commit updated baselines
git add tests/e2e/screenshots/
git commit -m "Update visual regression baselines"
```

---

## 12. Implementation Phases

### Phase 1: Infrastructure (Foundation)
- [ ] Create `docker-compose.e2e.yml`
- [ ] Update `playwright.config.ts`
- [ ] Create `global-setup.ts` with Testcontainers
- [ ] Create `global-teardown.ts`
- [ ] Add Makefile commands
- [ ] Verify stack starts/stops correctly

### Phase 2: Fixtures & Mocks
- [ ] Create base fixtures (`fixtures/index.ts`)
- [ ] Create auth fixture (`auth.fixture.ts`)
- [ ] Create mocks fixture (`mocks.fixture.ts`)
- [ ] Create data fixture (`data.fixture.ts`)
- [ ] Test fixtures in isolation

### Phase 3: Page Objects
- [ ] Create `BasePage.ts`
- [ ] Create `DashboardPage.ts`
- [ ] Create `PodcastPage.ts`
- [ ] Create `EpisodePage.ts`
- [ ] Create additional page objects as needed

### Phase 4: Critical Journey Tests
- [ ] User registration test
- [ ] Upgrade to Pro test
- [ ] Create podcast test
- [ ] Generate episode test
- [ ] Full journey integration test

### Phase 5: Visual Regression
- [ ] Configure screenshot settings
- [ ] Create baseline screenshots
- [ ] Add visual tests for key pages
- [ ] Document baseline update process

### Phase 6: Expand Coverage
- [ ] Migrate existing 87 tests to new infrastructure
- [ ] Add feature-specific tests
- [ ] Add edge case tests

---

## 13. Success Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Critical Journey Pass Rate** | 100% | All 5 critical tests pass |
| **Total E2E Execution Time** | < 10 min | `time make e2e-test` |
| **Stack Startup Time** | < 60s | Time from command to ready |
| **Parallel Test Isolation** | 0 conflicts | No flaky tests from data collision |
| **Visual Baseline Coverage** | 10+ pages | Screenshots in `screenshots/` |
| **Dev Environment Impact** | Zero | Dev stack unaffected during E2E |

---

## 14. Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| **Testcontainers slow startup** | Delayed tests | Cache Docker images, optimize setup |
| **Flaky tests from timing** | False failures | Use explicit waits, increase timeouts |
| **Mock drift from real APIs** | False confidence | Periodic manual verification |
| **Port conflicts** | Stack won't start | Use dedicated E2E ports (3033, 8088) |
| **Database state pollution** | Test interdependence | Unique data per test, transaction isolation |
| **Screenshot diff noise** | Spurious failures | Tune `maxDiffPixels`, use masks |

---

## 15. Dependencies

### Required Packages

**Frontend (add to package.json)**:
```json
{
  "devDependencies": {
    "@playwright/test": "^1.56.1",
    "@testcontainers/postgresql": "^10.0.0"
  }
}
```

**Backend (already present)**:
- testcontainers
- asyncpg
- alembic

### Docker Requirements
- Docker Engine 20.10+
- Docker Compose V2
- ~2GB free memory for E2E stack

---

**Version**: 1.0
**Last Updated**: 2025-12-30
**Related Documents**:
- `DD-F098-Tests-Enhancement.md` (Unit/Integration tests)
- `docs/testing-guide.md` (General testing strategy)
- `CLAUDE.md` (Project conventions)
