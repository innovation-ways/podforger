# PodForger E2E Testing Architecture

This directory contains the end-to-end testing infrastructure for PodForger, built on Playwright with direct database access for realistic test scenarios.

## Architecture Overview

```
tests/e2e/
├── fixtures/               # Test fixtures and helpers
│   ├── index.ts            # Main exports + extended Playwright test
│   ├── database.ts         # Direct PostgreSQL database access
│   ├── external-api-mocks.ts # Mocks for Stripe, Tavily, Brevo, TTS
│   └── factories.ts        # Test data factories
├── pages/                  # Page Object Model classes
│   ├── index.ts            # Central exports + pages() factory
│   ├── auth.ts             # LoginPage, RegisterPage, etc.
│   ├── dashboard.ts        # DashboardPage
│   ├── podcasts.ts         # LibraryPage, PodcastDetailPage, etc.
│   ├── episodes.ts         # EpisodeListPage, EpisodeDetailPage
│   ├── schedules.ts        # SchedulesPage, CreateScheduleDialog, etc.
│   └── settings.ts         # SettingsPage, ProfileSettingsPage, etc.
├── specs/                  # Test specifications
│   ├── journeys/           # User journey tests
│   │   ├── auth.spec.ts
│   │   ├── podcast-creation.spec.ts
│   │   ├── episode-playback.spec.ts
│   │   ├── subscription-upgrade.spec.ts
│   │   ├── schedule-management.spec.ts
│   │   └── settings.spec.ts
│   └── visual/             # Visual regression tests
│       └── visual-regression.spec.ts
├── global-setup.ts         # Test environment setup
└── global-teardown.ts      # Test environment cleanup
```

## Key Design Decisions

### Real Database Communication

Tests use **real frontend → real backend → real database** communication:
- **NO mocking** of internal backend APIs
- Direct database manipulation via `DatabaseFixture` for test setup
- Only external 3rd-party APIs are mocked (Stripe, Tavily, Brevo, TTS)

### Database Isolation

**CRITICAL**: E2E tests NEVER connect to dev/prod databases:
- Testcontainers PostgreSQL on random high ports
- Multiple validation layers prevent accidental connections
- Each test gets isolated database state

### Test Data Factories

Parallel-safe test data generation:
```typescript
const email = factories.uniqueEmail(); // e2e-test-1735488000000-abc123@test.podforger.local
const userData = factories.createUser();
const podcastData = factories.createPodcast();
```

## Usage

### Running Tests

```bash
# Run all E2E tests
npm run test:e2e

# Run specific journey tests
npx playwright test journeys/auth.spec.ts

# Run visual regression tests
npx playwright test visual/visual-regression.spec.ts

# Update visual snapshots
npx playwright test visual/visual-regression.spec.ts --update-snapshots

# Run with UI mode
npx playwright test --ui

# Run with debug mode
npx playwright test --debug
```

### Writing Tests

```typescript
import { test, expect, createTestUser } from '../../fixtures';
import { LoginPage, DashboardPage } from '../../pages';

test.describe('My Feature', () => {
  test('user can do something', async ({ page, db, setupMocks }) => {
    // 1. Setup mocks for external APIs
    await setupMocks();

    // 2. Create test user directly in database
    const { email, password } = await createTestUser(db, { tier: 'pro' });

    // 3. Login using real authentication
    const loginPage = new LoginPage(page);
    await loginPage.goto();
    await loginPage.login(email, password);

    // 4. Perform actions and verify
    const dashboard = new DashboardPage(page);
    expect(await dashboard.isDisplayed()).toBe(true);
  });
});
```

### Available Fixtures

| Fixture | Description |
|---------|-------------|
| `db` | DatabaseFixture for direct database manipulation |
| `setupMocks` | Configure external API mocks |
| `login` | Helper to authenticate via real backend |
| `logout` | Helper to sign out |
| `waitForApi` | Wait for specific API response |

### Database Operations

```typescript
// Create verified user (bypasses email verification)
const user = await db.createVerifiedUser(email, password, {
  firstName: 'John',
  lastName: 'Doe',
  tier: 'pro'
});

// Create podcast for user
const podcast = await db.createPodcast(email, {
  title: 'My Podcast',
  description: 'Test podcast'
});

// Create episode
const episode = await db.createEpisode(podcast.podcast_id, {
  title: 'Episode 1',
  status: 'completed'
});

// Create schedule
const schedule = await db.createSchedule(podcast.podcast_id, {
  cron_expression: '0 9 * * *',
  is_active: true
});

// Set user tier
await db.setUserTier(email, 'pro');

// Clear rate limits
await db.clearRateLimits(email);
```

### External API Mocks

```typescript
await setupMocks({
  stripe: {
    checkoutSuccess: true,
    portalSuccess: true,
  },
  tavily: {
    searchResults: [/* custom results */],
  },
  brevo: {
    sendSuccess: true,
  },
  tts: {
    generateSuccess: true,
  },
});
```

## Page Objects

Page Objects encapsulate page interactions and selectors:

```typescript
import { LoginPage, DashboardPage, LibraryPage } from '../../pages';

// Create page object
const loginPage = new LoginPage(page);

// Navigate and interact
await loginPage.goto();
await loginPage.login(email, password);

// Check state
expect(await loginPage.hasError()).toBe(false);
```

### Available Page Objects

**Authentication**
- `LoginPage` - Login form interactions
- `RegisterPage` - Registration form
- `ForgotPasswordPage` - Password reset request
- `ResetPasswordPage` - Password reset form
- `SignOutPage` - Sign out confirmation

**Main Pages**
- `DashboardPage` - Main dashboard
- `LibraryPage` - Podcast library
- `SchedulesPage` - Schedule management

**Podcast/Episode**
- `PodcastDetailPage` - Podcast details
- `PodcastCreatePage` - Podcast creation wizard
- `PodcastSettingsPage` - Podcast settings
- `EpisodeListPage` - Episode list
- `EpisodeDetailPage` - Episode playback

**Settings**
- `SettingsPage` - Settings navigation
- `ProfileSettingsPage` - Profile management
- `NotificationSettingsPage` - Notification preferences
- `UsageSettingsPage` - Usage history
- `AccountSettingsPage` - Account security
- `UpgradePage` - Subscription upgrade

**Dialogs**
- `CreateScheduleDialog` - Schedule creation
- `ScheduleSidePanel` - Schedule details panel

## Visual Regression Testing

Screenshot-based testing for UI consistency:

```typescript
// Full page screenshot
await expect(page).toHaveScreenshot('dashboard.png', {
  maxDiffPixels: 100,
});

// Component screenshot
await expect(component).toHaveScreenshot('button.png');

// With dynamic content masked
await expect(page).toHaveScreenshot('dashboard.png', {
  mask: [
    page.locator('time'),
    page.locator('[data-testid="usage-percentage"]'),
  ],
});
```

## Test Environment

### Port Allocation
- Frontend: `:3033` (E2E dedicated)
- Backend: `:8088` (E2E dedicated)
- Database: Random high port (Testcontainers)

### Environment Variables
```env
E2E_DATABASE_URL=postgresql://test:test@localhost:XXXXX/e2e_test
NEXTAUTH_URL=http://localhost:3033
NEXT_PUBLIC_API_URL=http://localhost:8088
```

## Best Practices

1. **Always use `createTestUser`** for user creation - ensures unique emails
2. **Call `setupMocks()` first** before any API interactions
3. **Use Page Objects** for all page interactions
4. **Avoid hardcoded waits** - use proper Playwright waiting methods
5. **Clean up test data** - handled automatically by test isolation
6. **Mask dynamic content** in visual tests (timestamps, counts)
7. **Run tests in parallel** - all tests are isolation-safe

## Troubleshooting

### Database Connection Issues
```
E2E database URL file not found
```
Ensure `global-setup.ts` has run. Check `.e2e-temp/database-url-sync` exists.

### Safety Violation Errors
```
SAFETY VIOLATION: Database URL contains forbidden pattern
```
The database fixture is preventing connection to dev/prod. Verify Testcontainers is running.

### Visual Test Failures
```
Screenshot "dashboard.png" is different from the expected
```
Run with `--update-snapshots` to update baselines if changes are intentional.

### External API Mock Issues
Ensure `setupMocks()` is called before any actions that would trigger external API calls.
