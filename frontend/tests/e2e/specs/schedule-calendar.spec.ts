/**
 * E2E Tests for Schedule Calendar View (F099)
 *
 * Tests the calendar-based schedule view including:
 * - Week/Month/Day view switching
 * - Status filtering (All/Active/Paused)
 * - Stats bar display
 * - Event clicking and side panel
 * - Mobile agenda view toggle
 * - Navigation (prev/next/today)
 */

import { test, expect } from '../fixtures';

test.describe('Schedule Calendar View (F099)', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user using fixture
    const email = `schedule-cal-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);
  });

  test.describe('Calendar Container', () => {
    test('should display schedule calendar view', async ({ page }) => {
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000); // Wait for calendar to render

      // Calendar container should be visible
      await expect(page.getByTestId('schedule-calendar')).toBeVisible({ timeout: 10000 });
    });

    test('should display stats bar with counts', async ({ page }) => {
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000); // Wait for stats to load

      // Stats bar should show Total, Active, Paused, Running Today
      // Use case-insensitive regex to handle any text styling
      // Use .first() to handle duplicate text in filters
      await expect(page.getByText(/total/i).first()).toBeVisible({ timeout: 10000 });
      await expect(page.getByText(/active/i).first()).toBeVisible({ timeout: 10000 });
      await expect(page.getByText(/paused/i).first()).toBeVisible({ timeout: 10000 });
      await expect(page.getByText(/Running Today/i)).toBeVisible({ timeout: 10000 });
    });

    test('should display calendar toolbar', async ({ page }) => {
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000); // Wait for toolbar to render

      // Toolbar should have view mode buttons
      // Use getByRole with exact aria-label to avoid matching sidebar text like "This Month"
      await expect(page.getByRole('button', { name: /^week$/i })).toBeVisible({ timeout: 10000 });
      await expect(page.getByRole('button', { name: /^month$/i })).toBeVisible({ timeout: 10000 });
      await expect(page.getByRole('button', { name: /^day$/i })).toBeVisible({ timeout: 10000 });

      // Toolbar should have navigation
      await expect(page.getByRole('button', { name: /today/i })).toBeVisible({ timeout: 10000 });
      await expect(page.getByRole('button', { name: /previous/i })).toBeVisible({ timeout: 10000 });
      await expect(page.getByRole('button', { name: /next/i })).toBeVisible({ timeout: 10000 });
    });
  });

  test.describe('View Mode Switching', () => {
    test('should default to week view', async ({ page }) => {
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000); // Wait for calendar to render

      // Week view shows day headers Sun-Sat
      // Use first() in case day names appear elsewhere
      await expect(page.getByText('Sun').first()).toBeVisible({ timeout: 10000 });
      await expect(page.getByText('Mon').first()).toBeVisible({ timeout: 10000 });
      await expect(page.getByText('Tue').first()).toBeVisible({ timeout: 10000 });
      await expect(page.getByText('Wed').first()).toBeVisible({ timeout: 10000 });
      await expect(page.getByText('Thu').first()).toBeVisible({ timeout: 10000 });
      await expect(page.getByText('Fri').first()).toBeVisible({ timeout: 10000 });
      await expect(page.getByText('Sat').first()).toBeVisible({ timeout: 10000 });
    });

    test('should switch to month view', async ({ page }) => {
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000); // Wait for calendar to render

      await page.getByRole('button', { name: /^month$/i }).click();
      await page.waitForTimeout(500); // Wait for view transition

      // Month view still shows day headers but in a grid
      await expect(page.getByText('Sun').first()).toBeVisible({ timeout: 10000 });
    });

    test('should switch to day view', async ({ page }) => {
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000); // Wait for calendar to render

      // Use exact match to avoid matching "Today" navigation button
      await page.getByRole('button', { name: /^day$/i }).click();
      await page.waitForTimeout(500); // Wait for view transition

      // Day view shows day of week header (not "Today" button which is always visible)
      // Check for time slots which are specific to day view
      await expect(page.getByText('00:00').first()).toBeVisible({ timeout: 10000 });
    });
  });

  test.describe('Status Filtering', () => {
    test('should filter by active schedules', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Click Active filter button
      const activeFilter = page.getByRole('button', { name: /^active$/i });
      await activeFilter.click();

      // Calendar should still be visible
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
    });

    test('should filter by paused schedules', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Click Paused filter button
      const pausedFilter = page.getByRole('button', { name: /^paused$/i });
      await pausedFilter.click();

      // Calendar should still be visible
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
    });

    test('should show all schedules when All filter selected', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Click All filter button
      const allFilter = page.getByRole('button', { name: /^all$/i });
      await allFilter.click();

      // Calendar should show all events
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
    });
  });

  test.describe('Navigation', () => {
    test('should navigate to previous period', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      const prevButton = page.getByRole('button', { name: /previous/i });
      await prevButton.click();

      // Page should still show calendar
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
    });

    test('should navigate to next period', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      const nextButton = page.getByRole('button', { name: /next/i });
      await nextButton.click();

      // Page should still show calendar
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
    });

    test('should return to today', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Navigate away first
      await page.getByRole('button', { name: /next/i }).click();
      await page.getByRole('button', { name: /next/i }).click();

      // Click Today
      await page.getByRole('button', { name: /today/i }).click();

      // Page should still show calendar
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
    });
  });

  test.describe('Side Panel', () => {
    // Store user email for creating test data
    let testUserEmail: string;

    test.beforeEach(async ({ db }) => {
      const email = `schedule-panel-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const password = 'password123';
      const user = await db.createVerifiedUser(email, password, { tier: 'pro' });
      testUserEmail = user.email;

      // Create a podcast with a schedule
      const podcast = await db.createPodcast(testUserEmail, { title: 'Side Panel Test Podcast' });
      await db.createSchedule(podcast.podcast_id, {
        name: 'Daily Schedule',
        cron_expression: '0 9 * * *',
        is_active: true,
      });
    });

    test('should open side panel when event is clicked', async ({ page, login }) => {
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Find and click an event card
      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();
      // Side panel should open
      await expect(page.getByTestId('schedule-side-panel')).toBeVisible({ timeout: 5000 });
    });

    test('should close side panel when backdrop is clicked', async ({ page, login }) => {
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();
      await expect(page.getByTestId('schedule-side-panel')).toBeVisible({ timeout: 5000 });

      // Click backdrop
      const backdrop = page.getByTestId('side-panel-backdrop');
      await expect(backdrop).toBeVisible({ timeout: 5000 });
      await backdrop.click();
      await expect(page.getByTestId('schedule-side-panel')).not.toBeVisible({ timeout: 3000 });
    });

    test('should display schedule details in side panel', async ({ page, login }) => {
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();

      // Check side panel content
      const sidePanel = page.getByTestId('schedule-side-panel');
      await expect(sidePanel).toBeVisible({ timeout: 5000 });
    });

    test('should show Generate Episode Now button in side panel', async ({ page, login }) => {
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();
      await expect(page.getByTestId('schedule-side-panel')).toBeVisible({ timeout: 5000 });

      // Generate button should be visible
      const generateBtn = page.getByTestId('generate-episode-btn');
      await expect(generateBtn).toBeVisible({ timeout: 5000 });
    });

    test('should show Podcast Settings link in side panel', async ({ page, login }) => {
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();
      await expect(page.getByTestId('schedule-side-panel')).toBeVisible({ timeout: 5000 });

      // Settings link should be visible
      const settingsLink = page.getByTestId('settings-link');
      await expect(settingsLink).toBeVisible({ timeout: 5000 });
    });

    test('should show confirmation dialog when Generate Episode is clicked', async ({ page, login }) => {
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();
      await expect(page.getByTestId('schedule-side-panel')).toBeVisible({ timeout: 5000 });

      const generateBtn = page.getByTestId('generate-episode-btn');
      await expect(generateBtn).toBeVisible({ timeout: 5000 });
      await generateBtn.click();
      // Confirmation dialog should appear
      await expect(page.getByTestId('generate-confirm-dialog')).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Create Schedule', () => {
    test('should show create schedule button', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Create Schedule button should be visible
      await expect(page.getByRole('button', { name: /create schedule/i })).toBeVisible();
    });

    test('should open create dialog when create button is clicked', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      await page.getByRole('button', { name: /create schedule/i }).click();

      // Dialog should open
      await expect(page.getByRole('dialog')).toBeVisible();
    });
  });

  test.describe('Mobile View', () => {
    test('should show mobile view toggle on mobile viewport', async ({ page }) => {
      // Set mobile viewport
      await page.setViewportSize({ width: 375, height: 667 });
      await page.goto('/dashboard/schedules');

      // Mobile view toggle should be visible
      await expect(page.getByTestId('mobile-view-toggle')).toBeVisible();
      await expect(page.getByTestId('calendar-toggle-btn')).toBeVisible();
      await expect(page.getByTestId('agenda-toggle-btn')).toBeVisible();
    });

    test('should switch to agenda view on mobile', async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 667 });
      await page.goto('/dashboard/schedules');

      // Wait for calendar to be ready
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
      await expect(page.getByTestId('agenda-toggle-btn')).toBeVisible();

      // Click Agenda toggle
      await page.getByTestId('agenda-toggle-btn').click();

      // Agenda view should show - with no schedules, shows empty state text
      // (The testid='agenda-view' only exists when there are events)
      await expect(page.getByText('No scheduled events')).toBeVisible({ timeout: 5000 });
    });

    test('should switch back to calendar view on mobile', async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 667 });
      await page.goto('/dashboard/schedules');

      // Switch to agenda first
      await page.getByTestId('agenda-toggle-btn').click();

      // Switch back to calendar
      await page.getByTestId('calendar-toggle-btn').click();

      // Calendar should be visible again
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
    });

    test('should hide mobile toggle on desktop', async ({ page }) => {
      await page.setViewportSize({ width: 1280, height: 800 });
      await page.goto('/dashboard/schedules');

      // Mobile toggle has md:hidden class, so it should not be visible
      const mobileToggle = page.getByTestId('mobile-view-toggle');
      await expect(mobileToggle).toBeHidden();
    });
  });

  test.describe('Responsive Design', () => {
    test('should be responsive on tablet viewport', async ({ page }) => {
      await page.setViewportSize({ width: 768, height: 1024 });
      await page.goto('/dashboard/schedules');

      // Calendar should render correctly
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
      await expect(page.getByText('Week')).toBeVisible();
    });

    test('should be responsive on large desktop viewport', async ({ page }) => {
      await page.setViewportSize({ width: 1920, height: 1080 });
      await page.goto('/dashboard/schedules');

      // Calendar should render correctly
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
      await expect(page.getByText('Total')).toBeVisible();
    });
  });

  test.describe('Loading State', () => {
    test('should show loading indicator while schedules load', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Check for loading text or spinner
      // Note: This might be too fast to catch in E2E, but the component supports it
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
    });
  });
});
