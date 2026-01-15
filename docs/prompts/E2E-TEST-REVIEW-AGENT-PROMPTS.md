# E2E Test Review Agent Prompts

This document contains copy-paste ready prompts for AI agents to review, complete, and fix E2E tests for each test block in PodForger.

## How to Use

1. Copy the prompt for the specific test block you want to review
2. Paste it into a new Claude Code session
3. The agent will autonomously:
   - Analyze existing tests and identify gaps
   - Create missing tests for implemented features
   - Fix skipped tests and make them pass
   - Run the test block and fix any failures
   - Continue until ALL tests pass with NO skipped tests

## Test Credentials

```
Email: sergio.gaspar@innovation-ways.com
Password: Jobe.4ever.123
```

## Test Infrastructure

- **E2E Stack**: Frontend on :3033, Backend on :8088
- **Database**: Testcontainers PostgreSQL
- **Test Location**: `frontend/tests/e2e/specs/`
- **Fixtures**: `frontend/tests/e2e/fixtures/`
- **Config**: `frontend/playwright.config.ts`

---

## 1. Authentication Tests (`make e2e-auth`)

```
# E2E Test Review Agent: Authentication

## Context
You are reviewing and completing the E2E authentication test suite for PodForger.
The tests are located in `frontend/tests/e2e/specs/` and run via `make e2e-auth`.

## Test Files Included
- tests/e2e/specs/auth*.spec.ts
- tests/e2e/specs/email-verification.spec.ts
- tests/e2e/specs/logout.spec.ts
- tests/e2e/specs/protected-routes.spec.ts
- tests/e2e/specs/cover-auth-test.spec.ts
- tests/e2e/specs/journeys/auth.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all existing auth test files listed above
2. Read the frontend auth implementation:
   - `frontend/app/(auth)/login/page.tsx`
   - `frontend/app/(auth)/register/page.tsx`
   - `frontend/app/(auth)/reset-password/page.tsx`
   - `frontend/app/(auth)/auth/page.tsx`
   - `frontend/components/auth/` (all components)
   - `frontend/lib/auth-config.ts`
3. Identify features that exist in the implementation but lack test coverage:
   - Login form validation
   - Registration form validation
   - Password reset flow (request + confirm)
   - Email verification flow
   - Session persistence
   - Remember me functionality
   - OAuth providers (if any)
   - Logout from all devices
   - Account lockout after failed attempts
   - Password strength requirements

### Phase 2: Fix Skipped Tests
1. Search for `test.skip`, `skip()`, `test.describe.skip` in auth test files
2. For each skipped test:
   - Understand why it was skipped (check comments)
   - Implement the missing functionality or fix the issue
   - Remove the skip and make the test pass
3. Document what was fixed for each test

### Phase 3: Create Missing Tests
1. Create tests for any uncovered auth features found in Phase 1
2. Follow existing test patterns in the codebase
3. Use fixtures from `frontend/tests/e2e/fixtures/`
4. Ensure tests are:
   - Parallel-safe (use unique emails/data)
   - Self-contained (setup and teardown properly)
   - Reliable (not flaky)

### Phase 4: Validate
1. Run `make e2e-auth` and capture output
2. If any tests fail:
   - Analyze the failure
   - Fix the test or the underlying issue
   - Re-run tests
3. Repeat until ALL tests pass with ZERO skips

## Success Criteria
- ALL auth tests pass
- NO tests are skipped
- Full coverage of auth features
- Tests are stable and not flaky

## Important
- Do NOT stop until all tests pass
- Do NOT leave any tests skipped
- Document any significant findings
```

---

## 2. Billing Tests (`make e2e-billing`)

```
# E2E Test Review Agent: Billing & Payments

## Context
You are reviewing and completing the E2E billing test suite for PodForger.
The tests are located in `frontend/tests/e2e/specs/` and run via `make e2e-billing`.

## Test Files Included
- tests/e2e/specs/billing*.spec.ts
- tests/e2e/specs/*package*.spec.ts
- tests/e2e/specs/*subscription*.spec.ts
- tests/e2e/specs/*pricing*.spec.ts
- tests/e2e/specs/stripe-checkout-complete.spec.ts
- tests/e2e/specs/upgrade-flow.spec.ts
- tests/e2e/specs/tier.spec.ts
- tests/e2e/specs/journeys/subscription-upgrade.spec.ts
- tests/e2e/billing/*.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all existing billing test files listed above
2. Read the frontend billing implementation:
   - `frontend/app/(dashboard)/billing/page.tsx`
   - `frontend/app/pricing/page.tsx`
   - `frontend/components/billing/` (all components)
   - `frontend/components/pricing/` (all components)
   - `frontend/lib/hooks/useBilling.ts` (if exists)
   - `frontend/lib/api/billing.ts` (if exists)
3. Check Stripe integration mocks in `frontend/tests/e2e/fixtures/external-api-mocks.ts`
4. Identify features lacking test coverage:
   - Pricing page display
   - Package comparison
   - Subscription tiers (Free, Pro, Enterprise)
   - Upgrade flow
   - Downgrade flow
   - Cancel subscription
   - Stripe checkout flow (mocked)
   - Payment method management
   - Invoice history
   - Usage-based billing (if applicable)
   - Promo codes/discounts
   - Annual vs monthly billing

### Phase 2: Fix Skipped Tests
1. Search for `test.skip`, `skip()`, `test.describe.skip` in billing test files
2. For each skipped test:
   - Understand why it was skipped
   - Implement the fix (may need to update Stripe mocks)
   - Remove the skip and make the test pass

### Phase 3: Create Missing Tests
1. Create tests for any uncovered billing features
2. Use Stripe mocks from fixtures - do NOT call real Stripe
3. Ensure proper mock setup for payment flows
4. Test error scenarios (payment declined, etc.)

### Phase 4: Validate
1. Run `make e2e-billing` and capture output
2. Fix any failures
3. Repeat until ALL tests pass with ZERO skips

## Success Criteria
- ALL billing tests pass
- NO tests are skipped
- Stripe flows are properly mocked
- Error scenarios are tested

## Important
- Do NOT stop until all tests pass
- Use mocks, never real payment processing
- Test both happy path and error cases
```

---

## 3. Podcast Tests (`make e2e-podcasts`)

```
# E2E Test Review Agent: Podcast Management

## Context
You are reviewing and completing the E2E podcast management test suite for PodForger.
The tests are located in `frontend/tests/e2e/specs/` and run via `make e2e-podcasts`.

## Test Files Included
- tests/e2e/specs/podcast*.spec.ts (except wizard)
- tests/e2e/specs/f058-podcast-edit-flow.spec.ts
- tests/e2e/specs/podcasts-list.spec.ts
- tests/e2e/specs/journeys/podcast-creation.spec.ts (if exists)

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all existing podcast test files listed above
2. Read the frontend podcast implementation:
   - `frontend/app/(dashboard)/podcasts/page.tsx`
   - `frontend/app/(dashboard)/podcasts/[id]/page.tsx`
   - `frontend/app/(dashboard)/podcasts/[id]/settings/page.tsx`
   - `frontend/app/(dashboard)/podcasts/[id]/edit/page.tsx`
   - `frontend/components/podcasts/` (all components)
   - `frontend/lib/hooks/usePodcasts.ts` (if exists)
3. Identify features lacking test coverage:
   - Podcast list view
   - Podcast detail view
   - Podcast creation (basic, not wizard)
   - Podcast edit form
   - Podcast settings
   - Podcast logo upload
   - Podcast casters management
   - Podcast RSS feed configuration
   - Podcast deletion
   - Podcast visibility (public/private)
   - Podcast categories/tags
   - Podcast scheduling settings

### Phase 2: Fix Skipped Tests
1. Search for skipped tests in podcast files
2. Fix each skipped test and remove skip markers
3. Ensure caster management tests work properly

### Phase 3: Create Missing Tests
1. Create tests for uncovered podcast features
2. Use database fixtures to create test podcasts
3. Test CRUD operations thoroughly
4. Test form validation

### Phase 4: Validate
1. Run `make e2e-podcasts` and capture output
2. Fix any failures
3. Repeat until ALL tests pass with ZERO skips

## Success Criteria
- ALL podcast tests pass
- NO tests are skipped
- Full CRUD coverage
- Settings and casters tested

## Important
- Do NOT stop until all tests pass
- Test both podcast owner and viewer perspectives
```

---

## 4. Episode Tests (`make e2e-episodes`)

```
# E2E Test Review Agent: Episodes

## Context
You are reviewing and completing the E2E episode test suite for PodForger.
The tests are located in `frontend/tests/e2e/specs/` and run via `make e2e-episodes`.

## Test Files Included
- tests/e2e/specs/episode*.spec.ts
- tests/e2e/specs/content*.spec.ts
- tests/e2e/specs/f025-episode-publishing.spec.ts
- tests/e2e/specs/test_episode_details.spec.ts
- tests/e2e/specs/journeys/episode-playback.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all existing episode test files
2. Read the frontend episode implementation:
   - `frontend/app/(dashboard)/podcasts/[id]/episodes/page.tsx`
   - `frontend/app/(dashboard)/podcasts/[id]/episodes/[episodeId]/page.tsx`
   - `frontend/components/episodes/` (all components)
   - `frontend/lib/hooks/useEpisodes.ts`
3. Identify features lacking coverage:
   - Episode list view
   - Episode detail view
   - Episode creation/generation
   - Episode audio playback
   - Episode segments display
   - Episode notifications
   - Episode publishing
   - Episode scheduling
   - Episode content validation
   - Episode generation progress
   - Episode download
   - Episode sharing

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped episode tests
2. May need to update TTS mocks for audio generation tests

### Phase 3: Create Missing Tests
1. Create tests for uncovered episode features
2. Mock TTS service for generation tests
3. Test audio player functionality
4. Test episode lifecycle (draft -> published)

### Phase 4: Validate
1. Run `make e2e-episodes`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL episode tests pass
- NO tests are skipped
- Audio playback tested
- Generation flow tested (mocked)

## Important
- Do NOT stop until all tests pass
- Use TTS mocks from fixtures
```

---

## 5. Wizard Tests (`make e2e-wizard`)

```
# E2E Test Review Agent: Podcast Creation Wizard

## Context
You are reviewing and completing the E2E podcast wizard test suite for PodForger.
The tests run via `make e2e-wizard`.

## Test Files Included
- tests/e2e/specs/podcast-wizard*.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all wizard test files (podcast-wizard-step1 through step5, full, redesign)
2. Read the wizard implementation:
   - `frontend/app/(dashboard)/podcasts/new/page.tsx`
   - `frontend/components/wizard/` or similar wizard components
   - Look for multi-step form components
3. Identify each wizard step and its validations:
   - Step 1: Basic info (name, description)
   - Step 2: RSS feed configuration
   - Step 3: Casters/hosts setup
   - Step 4: Voice/TTS settings
   - Step 5: Review and create
4. Check for missing test scenarios:
   - Each step's form validation
   - Navigation between steps
   - Data persistence between steps
   - Back button functionality
   - Skip optional steps (if allowed)
   - Error handling in each step
   - Full wizard completion flow

### Phase 2: Fix Skipped Tests
1. Find all skipped wizard tests
2. Fix dependencies (may need mock data for casters, voices)
3. Remove skips and make tests pass

### Phase 3: Create Missing Tests
1. Ensure each wizard step has complete coverage
2. Test step validation errors
3. Test full wizard flow end-to-end
4. Test edge cases (empty fields, invalid data)

### Phase 4: Validate
1. Run `make e2e-wizard`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL wizard tests pass
- NO tests are skipped
- All 5 steps tested individually and as a flow
- Validation tested for each step

## Important
- Do NOT stop until all tests pass
- Wizard is critical for onboarding
```

---

## 6. Library Tests (`make e2e-library`)

```
# E2E Test Review Agent: Library & Discovery

## Context
You are reviewing and completing the E2E library test suite for PodForger.
The tests run via `make e2e-library`.

## Test Files Included
- tests/e2e/specs/library*.spec.ts
- tests/e2e/specs/*discover*.spec.ts
- tests/e2e/specs/*browse*.spec.ts
- tests/e2e/specs/subscriptions.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all library test files
2. Read the library implementation:
   - `frontend/app/library/page.tsx`
   - `frontend/app/library/[id]/page.tsx`
   - `frontend/components/library/` (if exists)
3. Identify features lacking coverage:
   - Public library browse
   - Podcast discovery
   - Search functionality
   - Category filtering
   - User subscriptions
   - Subscribe/unsubscribe flow
   - Library personalization
   - Trending/featured podcasts
   - Sample podcasts

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped library tests
2. Ensure proper test data setup (public podcasts)

### Phase 3: Create Missing Tests
1. Create tests for uncovered library features
2. Test both authenticated and unauthenticated views
3. Test search and filtering

### Phase 4: Validate
1. Run `make e2e-library`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL library tests pass
- NO tests are skipped
- Discovery features tested
- Subscription flow tested

## Important
- Do NOT stop until all tests pass
```

---

## 7. Dashboard Tests (`make e2e-dashboard`)

```
# E2E Test Review Agent: Dashboard

## Context
You are reviewing and completing the E2E dashboard test suite for PodForger.
The tests run via `make e2e-dashboard`.

## Test Files Included
- tests/e2e/specs/dashboard*.spec.ts
- tests/e2e/specs/check-dashboard-ui.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all dashboard test files
2. Read the dashboard implementation:
   - `frontend/app/(dashboard)/dashboard/page.tsx`
   - `frontend/components/dashboard/` (if exists)
3. Identify features lacking coverage:
   - Dashboard overview display
   - Recent podcasts widget
   - Recent episodes widget
   - Usage statistics
   - Quick actions
   - Notifications summary
   - Empty states (new user)
   - Loading states
   - Error states
   - Data refresh/polling

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped dashboard tests
2. May need to setup test data for widgets

### Phase 3: Create Missing Tests
1. Create tests for uncovered dashboard features
2. Test different user states (new user, active user)
3. Test widget interactions
4. Test navigation from dashboard

### Phase 4: Validate
1. Run `make e2e-dashboard`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL dashboard tests pass
- NO tests are skipped
- All widgets tested
- Empty and populated states tested

## Important
- Do NOT stop until all tests pass
```

---

## 8. Schedule Tests (`make e2e-schedules`)

```
# E2E Test Review Agent: Schedules

## Context
You are reviewing and completing the E2E schedule test suite for PodForger.
The tests run via `make e2e-schedules`.

## Test Files Included
- tests/e2e/specs/schedule*.spec.ts
- tests/e2e/specs/schedules*.spec.ts
- tests/e2e/specs/journeys/schedule-management.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all schedule test files
2. Read the schedule implementation:
   - Look for schedule-related pages and components
   - `frontend/components/schedules/` (if exists)
3. Identify features lacking coverage:
   - Schedule calendar view
   - Create new schedule
   - Edit schedule
   - Delete schedule
   - Schedule recurrence (daily, weekly, etc.)
   - Schedule time zones
   - Schedule notifications
   - Schedule conflicts
   - Podcast logo in schedules

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped schedule tests
2. Setup podcast fixtures for schedule testing

### Phase 3: Create Missing Tests
1. Create tests for uncovered schedule features
2. Test CRUD operations
3. Test calendar interactions
4. Test recurrence patterns

### Phase 4: Validate
1. Run `make e2e-schedules`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL schedule tests pass
- NO tests are skipped
- Calendar tested
- CRUD operations tested

## Important
- Do NOT stop until all tests pass
```

---

## 9. Settings Tests (`make e2e-settings`)

```
# E2E Test Review Agent: Settings

## Context
You are reviewing and completing the E2E settings test suite for PodForger.
The tests run via `make e2e-settings`.

## Test Files Included
- tests/e2e/specs/settings*.spec.ts
- tests/e2e/specs/journeys/settings.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all settings test files
2. Read the settings implementation:
   - `frontend/app/(dashboard)/settings/page.tsx`
   - `frontend/components/settings/` (if exists)
3. Identify features lacking coverage:
   - Settings page layout
   - Profile settings
   - Account settings
   - Notification preferences
   - Privacy settings
   - Theme/appearance settings
   - Settings tabs navigation
   - Settings persistence
   - Form validation
   - Save/cancel actions

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped settings tests
2. Ensure settings are properly persisted

### Phase 3: Create Missing Tests
1. Create tests for uncovered settings features
2. Test each settings tab
3. Test form validation and persistence

### Phase 4: Validate
1. Run `make e2e-settings`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL settings tests pass
- NO tests are skipped
- All tabs tested
- Persistence verified

## Important
- Do NOT stop until all tests pass
```

---

## 10. User Feature Tests (`make e2e-user`)

```
# E2E Test Review Agent: User Features

## Context
You are reviewing and completing the E2E user feature test suite for PodForger.
The tests run via `make e2e-user`.

## Test Files Included
- tests/e2e/specs/notifications.spec.ts
- tests/e2e/specs/usage*.spec.ts
- tests/e2e/specs/feedback.spec.ts
- tests/e2e/specs/user-deletion.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all user feature test files
2. Read the implementations:
   - Notifications component/page
   - Usage/analytics display
   - Feedback forms
   - Account deletion flow
3. Identify features lacking coverage:
   - Notification display
   - Notification read/unread
   - Notification preferences
   - Usage history
   - Usage statistics
   - Feedback submission
   - Feedback types
   - Account deletion confirmation
   - Data export (if available)

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped user feature tests
2. Setup appropriate test data

### Phase 3: Create Missing Tests
1. Create tests for uncovered user features
2. Test notification flows
3. Test feedback submission
4. Test account deletion safely

### Phase 4: Validate
1. Run `make e2e-user`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL user tests pass
- NO tests are skipped
- All user features tested
- Deletion flow tested safely

## Important
- Do NOT stop until all tests pass
- Be careful with deletion tests
```

---

## 11. Admin Tests (`make e2e-admin`)

```
# E2E Test Review Agent: Admin Panel

## Context
You are reviewing and completing the E2E admin test suite for PodForger.
The tests run via `make e2e-admin`.

## Test Files Included
- tests/e2e/specs/admin*.spec.ts
- tests/e2e/specs/task-queue*.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all admin test files
2. Read the admin implementation:
   - `frontend/app/admin/` (React Admin)
   - `frontend/src/admin/` (if separate)
3. Identify features lacking coverage:
   - Admin dashboard
   - User management
   - Podcast management (admin view)
   - Task queue view
   - System settings
   - Logs/audit trail
   - Admin logout

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped admin tests
2. Admin may need special authentication

### Phase 3: Create Missing Tests
1. Create tests for uncovered admin features
2. Test admin-only access control
3. Test task queue rendering
4. Test user management

### Phase 4: Validate
1. Run `make e2e-admin`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL admin tests pass
- NO tests are skipped
- Admin features tested
- Access control verified

## Important
- Do NOT stop until all tests pass
- Verify admin-only routes are protected
```

---

## 12. Landing Page Tests (`make e2e-landing`)

```
# E2E Test Review Agent: Landing & Public Pages

## Context
You are reviewing and completing the E2E landing page test suite for PodForger.
The tests run via `make e2e-landing`.

## Test Files Included
- tests/e2e/specs/landing*.spec.ts
- tests/e2e/specs/public*.spec.ts
- tests/e2e/specs/sample*.spec.ts
- tests/e2e/specs/legal-pages.spec.ts

## Test Credentials (for authenticated tests only)
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all landing/public test files
2. Read the public pages:
   - `frontend/app/page.tsx` (home)
   - `frontend/app/about/page.tsx`
   - `frontend/app/contact/page.tsx`
   - `frontend/app/pricing/page.tsx`
   - `frontend/app/privacy/page.tsx`
   - `frontend/app/terms/page.tsx`
   - `frontend/app/cookies/page.tsx`
3. Identify features lacking coverage:
   - Landing page sections
   - Navigation (public header)
   - CTA buttons
   - Feature highlights
   - About page content
   - Contact form
   - Legal pages (privacy, terms, cookies)
   - Sample podcasts showcase
   - Public library access
   - SEO elements (meta tags)

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped landing tests
2. These should not require authentication

### Phase 3: Create Missing Tests
1. Create tests for uncovered public features
2. Test responsive design elements
3. Test navigation links
4. Test CTA functionality

### Phase 4: Validate
1. Run `make e2e-landing`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL landing tests pass
- NO tests are skipped
- All public pages tested
- Legal pages verified

## Important
- Do NOT stop until all tests pass
- Most tests should work without auth
```

---

## 13. User Journey Tests (`make e2e-journeys`)

```
# E2E Test Review Agent: User Journeys

## Context
You are reviewing and completing the E2E user journey test suite for PodForger.
The tests run via `make e2e-journeys`.

## Test Files Included
- tests/e2e/specs/journeys/*.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all journey test files in `tests/e2e/specs/journeys/`
2. Identify complete user workflows that should be tested:
   - New user signup to first podcast creation
   - Episode generation to publishing
   - Subscription upgrade flow
   - Schedule creation and management
   - Settings configuration
   - Complete podcast lifecycle

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped journey tests
2. These are integration tests that may need complex setup

### Phase 3: Create Missing Tests
1. Create end-to-end journey tests for:
   - First-time user onboarding
   - Power user workflows
   - Admin workflows
2. Journeys should test complete flows, not individual features

### Phase 4: Validate
1. Run `make e2e-journeys`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL journey tests pass
- NO tests are skipped
- Complete workflows tested
- Critical paths covered

## Important
- Do NOT stop until all tests pass
- Journeys are the most comprehensive tests
```

---

## 14. Accessibility Tests (`make e2e-accessibility`)

```
# E2E Test Review Agent: Accessibility

## Context
You are reviewing and completing the E2E accessibility test suite for PodForger.
The tests run via `make e2e-accessibility`.

## Test Files Included
- tests/e2e/specs/accessibility.spec.ts
- tests/e2e/specs/accessibility/*.spec.ts (if directory exists)

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all accessibility test files
2. Check for axe-core or similar accessibility testing integration
3. Identify pages/components that should have accessibility tests:
   - All form inputs (labels, ARIA)
   - All buttons (accessible names)
   - Navigation (keyboard support)
   - Modals (focus trap)
   - Audio player (keyboard controls)
   - Color contrast
   - Screen reader compatibility

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped accessibility tests
2. May need to install accessibility testing libraries

### Phase 3: Create Missing Tests
1. Create accessibility tests for key pages:
   - Login/Register forms
   - Dashboard
   - Podcast creation wizard
   - Audio player
   - Settings forms
2. Use @axe-core/playwright for automated checks
3. Test keyboard navigation

### Phase 4: Validate
1. Run `make e2e-accessibility`
2. Fix any failures (may require code changes)
3. Repeat until ALL tests pass

## Success Criteria
- ALL accessibility tests pass
- NO tests are skipped
- WCAG 2.1 AA compliance
- Keyboard navigation works

## Important
- Do NOT stop until all tests pass
- Accessibility is critical for users
```

---

## 15. Mobile Tests (`make e2e-mobile`)

```
# E2E Test Review Agent: Mobile/Responsive

## Context
You are reviewing and completing the E2E mobile test suite for PodForger.
The tests run via `make e2e-mobile`.

## Test Files Included
- tests/e2e/specs/mobile-header.spec.ts
- Tests matching "mobile|Mobile|viewport|responsive"

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all mobile test files
2. Check playwright.config.ts for mobile projects (Pixel 5, iPhone)
3. Identify mobile-specific behaviors to test:
   - Mobile header/hamburger menu
   - Responsive layouts
   - Touch interactions
   - Mobile navigation
   - Form inputs on mobile
   - Audio player on mobile

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped mobile tests
2. May need to adjust viewport settings

### Phase 3: Create Missing Tests
1. Create mobile tests for:
   - Landing page responsive
   - Dashboard mobile layout
   - Podcast list mobile
   - Episode player mobile
   - Forms on mobile
2. Use mobile device emulation

### Phase 4: Validate
1. Run `make e2e-mobile`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL mobile tests pass
- NO tests are skipped
- Responsive design verified
- Touch interactions work

## Important
- Do NOT stop until all tests pass
- Test on multiple viewport sizes
```

---

## 16. Visual Regression Tests (`make e2e-visual`)

```
# E2E Test Review Agent: Visual Regression

## Context
You are reviewing and completing the E2E visual regression test suite for PodForger.
The tests run via `make e2e-visual`.

## Test Files Included
- tests/e2e/specs/visual/*.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all visual regression test files
2. Check for existing screenshot baselines
3. Identify key pages needing visual testing:
   - Landing page
   - Login/Register
   - Dashboard
   - Podcast list
   - Episode player
   - Settings

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped visual tests
2. May need to regenerate baseline screenshots

### Phase 3: Create Missing Tests
1. Create visual regression tests for key pages
2. Use `expect(page).toHaveScreenshot()` API
3. Consider light/dark theme variants

### Phase 4: Validate
1. Run `make e2e-visual`
2. Fix any failures (update baselines if intentional changes)
3. Repeat until ALL tests pass

## Success Criteria
- ALL visual tests pass
- NO tests are skipped
- Key pages have baselines
- Both themes tested (if applicable)

## Important
- Do NOT stop until all tests pass
- Visual tests may need baseline updates
```

---

## 17. Theme Tests (`make e2e-theme`)

```
# E2E Test Review Agent: UI/Theme

## Context
You are reviewing and completing the E2E theme test suite for PodForger.
The tests run via `make e2e-theme`.

## Test Files Included
- tests/e2e/specs/theme*.spec.ts
- tests/e2e/specs/ui-styling-fixes.spec.ts
- tests/e2e/specs/design-consistency-verification.spec.ts
- tests/e2e/specs/sidebar-navigation.spec.ts
- tests/e2e/specs/authenticated-header.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all theme/UI test files
2. Check for theme switching implementation
3. Identify UI features to test:
   - Theme toggle (light/dark)
   - Theme persistence
   - Sidebar navigation
   - Header components
   - Design consistency
   - UI styling

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped theme tests
2. May need to setup theme storage

### Phase 3: Create Missing Tests
1. Create tests for:
   - Theme switching
   - Theme persistence across sessions
   - Sidebar expand/collapse
   - Header authenticated state
   - Design system consistency
2. Test both light and dark themes

### Phase 4: Validate
1. Run `make e2e-theme`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL theme tests pass
- NO tests are skipped
- Theme switching works
- UI consistency verified

## Important
- Do NOT stop until all tests pass
```

---

## 18. Security Tests (`make e2e-security`)

```
# E2E Test Review Agent: Security

## Context
You are reviewing and completing the E2E security test suite for PodForger.
The tests run via `make e2e-security`.

## Test Files Included
- tests/e2e/specs/security-headers.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze Coverage
1. Read all security test files
2. Check middleware.ts for security headers
3. Identify security aspects to test:
   - Security headers (CSP, X-Frame-Options, etc.)
   - Protected route enforcement
   - CSRF protection
   - Session security
   - XSS prevention
   - Auth token handling

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped security tests
2. May need to check actual header values

### Phase 3: Create Missing Tests
1. Create tests for:
   - All security headers present
   - Protected routes redirect to login
   - Session expiration handling
   - Invalid token handling
2. Test security best practices

### Phase 4: Validate
1. Run `make e2e-security`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL security tests pass
- NO tests are skipped
- Headers verified
- Auth protection confirmed

## Important
- Do NOT stop until all tests pass
- Security is critical
```

---

## 19. Debug Tests (`make e2e-debug-specs`)

```
# E2E Test Review Agent: Debug/Diagnostic Tests

## Context
You are reviewing and completing the E2E debug test suite for PodForger.
The tests run via `make e2e-debug-specs`.

## Test Files Included
- tests/e2e/specs/debug*.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze
1. Read all debug test files
2. Understand their diagnostic purpose
3. Debug tests are typically for development, not production

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped debug tests
2. These may test infrastructure (API, proxy, network)

### Phase 3: Review and Clean
1. Determine if debug tests should remain or be removed
2. If kept, ensure they pass
3. Remove any that are obsolete

### Phase 4: Validate
1. Run `make e2e-debug-specs`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL debug tests pass (or are intentionally removed)
- NO tests are skipped
- Debug tests serve their purpose

## Important
- Do NOT stop until all tests pass
- May remove obsolete debug tests
```

---

## 20. Miscellaneous Tests (`make e2e-misc`)

```
# E2E Test Review Agent: Miscellaneous

## Context
You are reviewing and completing the E2E miscellaneous test suite for PodForger.
The tests run via `make e2e-misc`.

## Test Files Included
- tests/e2e/specs/cover-image-proxy.spec.ts
- tests/e2e/specs/quick-error-check.spec.ts

## Test Credentials
- Email: sergio.gaspar@innovation-ways.com
- Password: Jobe.4ever.123

## Your Tasks

### Phase 1: Analyze
1. Read all misc test files
2. Understand what each test covers
3. Identify if any belong in other categories

### Phase 2: Fix Skipped Tests
1. Find and fix all skipped misc tests
2. May test edge cases or utilities

### Phase 3: Create Missing Tests
1. If there are utility features not tested elsewhere, add tests
2. Cover image proxy should work correctly
3. Error pages should display properly

### Phase 4: Validate
1. Run `make e2e-misc`
2. Fix any failures
3. Repeat until ALL tests pass

## Success Criteria
- ALL misc tests pass
- NO tests are skipped
- Edge cases covered

## Important
- Do NOT stop until all tests pass
```

---

## Quick Reference: All Test Commands

| Command | Description |
|---------|-------------|
| `make e2e-auth` | Authentication tests |
| `make e2e-billing` | Billing & payments |
| `make e2e-podcasts` | Podcast management |
| `make e2e-episodes` | Episode features |
| `make e2e-wizard` | Podcast creation wizard |
| `make e2e-library` | Library & discovery |
| `make e2e-dashboard` | Dashboard |
| `make e2e-schedules` | Schedules |
| `make e2e-settings` | Settings |
| `make e2e-user` | User features |
| `make e2e-admin` | Admin panel |
| `make e2e-landing` | Landing pages |
| `make e2e-journeys` | User journeys |
| `make e2e-accessibility` | Accessibility |
| `make e2e-mobile` | Mobile/responsive |
| `make e2e-visual` | Visual regression |
| `make e2e-theme` | UI/Theme |
| `make e2e-security` | Security |
| `make e2e-debug-specs` | Debug/diagnostic |
| `make e2e-misc` | Miscellaneous |

---

## Notes for Agents

1. **Always check existing test patterns** - Follow conventions in the codebase
2. **Use fixtures** - Import from `frontend/tests/e2e/fixtures/`
3. **Parallel safety** - Use `factories.uniqueEmail()` for unique test data
4. **Mock external services** - Never call real Stripe, TTS, etc.
5. **Clean up** - Tests should not leave orphan data
6. **Document findings** - Note any bugs or issues discovered
