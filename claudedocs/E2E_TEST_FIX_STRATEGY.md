# E2E Test Fix Strategy - Parallel Agent Execution

**Date**: 2025-12-31
**Total Failures**: 518 (525 test result dirs)
**Passed**: 167
**Skipped**: 356

## Critical Root Cause Analysis

### Priority 0: Database Fixture Schema Mismatch (FIX FIRST)
**Impact**: ~41+ tests failing immediately
**File**: `frontend/tests/e2e/fixtures/database.ts:230`
**Issue**: Query references non-existent `tier` column in users table

```sql
-- Current (BROKEN):
SELECT user_id, email, first_name, last_name, tier, is_verified as email_verified
FROM users WHERE email = $1

-- Fixed version should be:
SELECT user_id, email, first_name, last_name, is_verified as email_verified
FROM users WHERE email = $1
```

**Fix**: Remove `tier` from SELECT query - tier is determined by subscriptions table, not users table.

### Priority 1: Navigation Timeouts (248 occurrences)
**Pattern**: `TimeoutError: page.waitForURL: Timeout`
**Root cause**: Pages loading slowly in Docker E2E environment or incorrect URL expectations
**Strategy**: Increase timeouts OR fix page load issues

### Priority 2: Form Fill Timeouts (75 occurrences)
**Pattern**: `TimeoutError: locator.fill: Timeout`
**Root cause**: Form elements not ready or incorrect selectors
**Strategy**: Add proper wait conditions before filling

### Priority 3: Duplicate Key Violations (13 occurrences)
**Pattern**: `duplicate key value violates unique constraint`
**Root cause**: Tests not properly isolated, sharing database state
**Strategy**: Improve test cleanup or use unique identifiers

---

## Agent Splitting Strategy

Given ~500 failing tests across 97 spec files, I recommend **6 parallel agents** organized by domain:

### Agent 1: INFRASTRUCTURE FIX (Priority 0) - Do First!
**Scope**: Critical fixes that unblock other tests
**Files**:
- `frontend/tests/e2e/fixtures/database.ts` - Fix tier column issue
- `frontend/tests/e2e/fixtures/index.ts` - Verify fixtures work
- `frontend/tests/e2e/global-setup.ts` - Check DB seeding

**Prompt for Agent 1**:
```
Fix the E2E test infrastructure issue in frontend/tests/e2e/fixtures/database.ts.

The `getUserByEmail` method on line 230 queries for a `tier` column that no longer exists
in the users table. The tier is now determined by subscriptions, not stored on users.

1. Read frontend/tests/e2e/fixtures/database.ts
2. Fix the getUserByEmail() method to NOT select `tier` from users table
3. If tier is needed in the return value, compute it from subscriptions table or return null
4. Run a quick test to verify: npx playwright test --project=chromium tests/e2e/specs/quick-error-check.spec.ts

This fix should resolve 41+ test failures across multiple test files.
```

### Agent 2: JOURNEYS TESTS (98 failures)
**Scope**: User journey/flow tests
**Files**:
- `specs/journeys/auth.spec.ts` (7 failures)
- `specs/journeys/episode-playback.spec.ts` (16 failures)
- `specs/journeys/podcast-creation.spec.ts` (12 failures)
- `specs/journeys/schedule-management.spec.ts` (20 failures)
- `specs/journeys/settings.spec.ts` (23 failures)
- `specs/journeys/subscription-upgrade.spec.ts` (20 failures)

**Prompt for Agent 2**:
```
Fix E2E journey tests in frontend/tests/e2e/specs/journeys/

These tests simulate complete user flows. Common issues:
1. Navigation timeouts - pages not loading fast enough
2. Selector issues - elements changed or removed
3. State isolation - tests affecting each other

For each file:
1. Read the test file
2. Run the test: npx playwright test --project=chromium "specs/journeys/<file>.spec.ts"
3. Analyze failures and fix
4. Ensure tests pass independently

Focus on fixing root causes, not just adding timeouts.
```

### Agent 3: PODCAST TESTS (60 failures)
**Scope**: Podcast-related functionality
**Files**:
- `specs/podcast-settings-casters.spec.ts` (19 failures)
- `specs/podcast-filter-order.spec.ts` (9 failures)
- `specs/podcast-ui-improvements.spec.ts` (8 failures)
- `specs/podcast-advanced-settings-f095.spec.ts` (7 failures)
- `specs/podcast-episodes-display.spec.ts` (6 failures)
- `specs/podcast-settings-navigation.spec.ts` (5 failures)
- Other podcast-*.spec.ts files

**Prompt for Agent 3**:
```
Fix E2E podcast-related tests in frontend/tests/e2e/specs/podcast-*.spec.ts

These tests cover podcast CRUD, settings, and display. Common issues:
1. Caster selection dialog changes
2. Settings form updates
3. API response format changes

For each file:
1. Read the test
2. Check if component selectors match current UI (in frontend/components/podcasts/)
3. Verify API responses match expected schemas
4. Fix selectors and assertions as needed
```

### Agent 4: SCHEDULE & CALENDAR TESTS (44 failures)
**Scope**: Scheduling functionality
**Files**:
- `specs/schedule-calendar.spec.ts` (27 failures)
- `specs/schedule-management.spec.ts` (17 failures)
- `specs/schedules-podcast-logo-fix.spec.ts` (6 failures)

**Prompt for Agent 4**:
```
Fix E2E schedule/calendar tests in frontend/tests/e2e/specs/schedule*.spec.ts

These tests cover the calendar view and schedule management. Issues to check:
1. Calendar component selectors (in frontend/components/schedules/)
2. Timezone handling
3. Date/time assertions
4. Modal dialog interactions

Focus on schedule-calendar.spec.ts first (27 failures) as it's the most impacted.
```

### Agent 5: BILLING & SUBSCRIPTION TESTS (56 failures)
**Scope**: Payments and subscriptions
**Files**:
- `specs/subscriptions.spec.ts` (15 failures)
- `specs/upgrade-flow.spec.ts` (14 failures)
- `specs/billing-packages.spec.ts` (13 failures)
- `specs/annual-subscription.spec.ts` (8 failures)
- `specs/dynamic-pricing.spec.ts` (9 failures)
- `specs/stripe-checkout-complete.spec.ts` (2 failures)

**Prompt for Agent 5**:
```
Fix E2E billing and subscription tests in frontend/tests/e2e/specs/

These tests cover Stripe integration, upgrade flows, and pricing. Issues to check:
1. Pricing component updates (frontend/components/pricing/)
2. Stripe checkout mocking
3. Subscription status assertions
4. Package selection UI

Run tests against the E2E environment which mocks Stripe.
```

### Agent 6: EPISODE & SETTINGS TESTS (67 failures)
**Scope**: Episode details, user settings
**Files**:
- `specs/episode-segment-enhancement.spec.ts` (18 failures)
- `specs/settings-persistence.spec.ts` (16 failures)
- `specs/settings-page.spec.ts` (12 failures)
- `specs/episode-notifications.spec.ts` (9 failures)
- `specs/episode-driven-visibility.spec.ts` (7 failures)
- `specs/usage-history.spec.ts` (11 failures)

**Prompt for Agent 6**:
```
Fix E2E episode and settings tests in frontend/tests/e2e/specs/

These tests cover episode detail views and user settings. Issues to check:
1. Segment player components
2. Settings form persistence
3. Notification UI elements
4. Usage history display

Check component structure in frontend/components/episodes/ and frontend/components/settings/
```

---

## Execution Order

1. **Agent 1 (Infrastructure)**: MUST complete first - fixes database fixture
2. **Agents 2-6**: Can run in parallel after Agent 1 completes
3. **Verification**: Run full suite after all agents complete

## Commands for Running Tests

```bash
# Run specific test file
cd /mnt/c/dev/podforger/frontend
npx playwright test --project=chromium "tests/e2e/specs/<file>.spec.ts"

# Run test with debug mode
npx playwright test --project=chromium --debug "tests/e2e/specs/<file>.spec.ts"

# Run test and show report
npx playwright test --project=chromium "tests/e2e/specs/<file>.spec.ts" && npx playwright show-report

# View last HTML report
npx playwright show-report
```

## Test Environment Notes

- Tests run in Docker containers (frontend:3033, backend:8088)
- PostgreSQL on dynamic port via Testcontainers
- Global setup seeds database with demo user
- Demo user credentials: `demo@podforger.com` / `password123`

---

## Quick Reference: Most Failing Tests

| Failures | File |
|----------|------|
| 27 | schedule-calendar.spec.ts |
| 23 | journeys/settings.spec.ts |
| 20 | journeys/subscription-upgrade.spec.ts |
| 20 | journeys/schedule-management.spec.ts |
| 19 | podcast-settings-casters.spec.ts |
| 18 | episode-segment-enhancement.spec.ts |
| 17 | visual/visual-regression.spec.ts |
| 17 | schedule-management.spec.ts |
| 16 | settings-persistence.spec.ts |
| 16 | journeys/episode-playback.spec.ts |
