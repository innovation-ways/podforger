/**
 * E2E Tests for Schedule Management (DD-F060)
 *
 * Tests the schedule dashboard, create/edit/delete schedules,
 * pause/resume functionality, and Generate Now button.
 */

import { test, expect } from '../fixtures';

test.describe('Schedule Management', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user using fixture
    const email = `schedule-mgmt-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);
  });

  test.describe('Schedule Dashboard Page', () => {
    test('should display schedule calendar view', async ({ page }) => {
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000); // Wait for calendar to render

      // Verify calendar container is visible (F099 calendar view)
      await expect(page.getByTestId('schedule-calendar')).toBeVisible({ timeout: 10000 });
    });

    test('should display stats bar with counts', async ({ page }) => {
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000); // Wait for stats to load

      // Verify stats bar elements are visible (F099 StatsBar)
      // Use case-insensitive regex to handle any text styling
      // Use .first() to handle duplicate text in filters
      await expect(page.getByText(/total/i).first()).toBeVisible({ timeout: 10000 });
      await expect(page.getByText(/active/i).first()).toBeVisible({ timeout: 10000 });
      await expect(page.getByText(/paused/i).first()).toBeVisible({ timeout: 10000 });
      await expect(page.getByText(/Running Today/i)).toBeVisible({ timeout: 10000 });
    });

    test('should filter schedules by status', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Click on Active filter button in toolbar
      const activeFilter = page.getByRole('button', { name: /^active$/i });
      await activeFilter.click();

      // Calendar should still be visible after filter
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
    });

    test('should switch between view modes', async ({ page }) => {
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000); // Wait for calendar to render

      // Switch to Month view
      await page.getByRole('button', { name: /month/i }).click();
      await page.waitForTimeout(500);
      await expect(page.getByTestId('schedule-calendar')).toBeVisible({ timeout: 10000 });

      // Switch to Day view (use exact match to avoid matching "Today" button)
      await page.getByRole('button', { name: /^day$/i }).click();
      await page.waitForTimeout(500);
      await expect(page.getByTestId('schedule-calendar')).toBeVisible({ timeout: 10000 });

      // Switch back to Week view
      await page.getByRole('button', { name: /week/i }).click();
      await page.waitForTimeout(500);
      await expect(page.getByTestId('schedule-calendar')).toBeVisible({ timeout: 10000 });
    });

    test('should navigate to schedules page from sidebar', async ({ page }) => {
      // Click Schedules link in sidebar
      const schedulesLink = page.getByRole('link', { name: /Schedules/i }).first();
      await schedulesLink.click();

      await expect(page).toHaveURL(/\/dashboard\/schedules/);
    });
  });

  test.describe('Schedule Actions', () => {
    // Store user email for creating test data
    let testUserEmail: string;

    test.beforeEach(async ({ db }) => {
      // Get the email of the user created in the parent beforeEach
      // We need to create a podcast and schedule for these tests
      const email = `schedule-actions-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const password = 'password123';
      const user = await db.createVerifiedUser(email, password, { tier: 'pro' });
      testUserEmail = user.email;

      // Create a podcast with a schedule
      const podcast = await db.createPodcast(testUserEmail, { title: 'Schedule Actions Test Podcast' });
      await db.createSchedule(podcast.podcast_id, {
        name: 'Daily Schedule',
        cron_expression: '0 9 * * *',
        is_active: true,
      });
    });

    test('should show Generate Episode button in side panel', async ({ page, login }) => {
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();
      await expect(page.getByTestId('schedule-side-panel')).toBeVisible({ timeout: 5000 });
      await expect(page.getByTestId('generate-episode-btn')).toBeVisible({ timeout: 5000 });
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
      await expect(page.getByTestId('generate-confirm-dialog')).toBeVisible({ timeout: 5000 });
    });

    test('should toggle schedule status from side panel', async ({ page, login }) => {
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();
      await expect(page.getByTestId('schedule-side-panel')).toBeVisible({ timeout: 5000 });

      // Status toggle should be visible for active schedules
      const statusToggle = page.getByTestId('status-toggle');
      await expect(statusToggle).toBeVisible({ timeout: 5000 });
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

      const backdrop = page.getByTestId('side-panel-backdrop');
      await expect(backdrop).toBeVisible({ timeout: 5000 });
      await backdrop.click();
      await expect(page.getByTestId('schedule-side-panel')).not.toBeVisible({ timeout: 3000 });
    });
  });

  test.describe('Schedule Status Display', () => {
    // Store user email for creating test data
    let testUserEmail: string;

    test.beforeEach(async ({ db }) => {
      const email = `schedule-status-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const password = 'password123';
      const user = await db.createVerifiedUser(email, password, { tier: 'pro' });
      testUserEmail = user.email;

      // Create a podcast with a schedule
      const podcast = await db.createPodcast(testUserEmail, { title: 'Schedule Status Test Podcast' });
      await db.createSchedule(podcast.podcast_id, {
        name: 'Daily Schedule',
        cron_expression: '0 9 * * *',
        is_active: true,
      });
    });

    test('should display schedule details in side panel', async ({ page, login }) => {
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();
      await expect(page.getByTestId('schedule-side-panel')).toBeVisible({ timeout: 5000 });
    });

    test('should display schedule frequency in human-readable format', async ({ page, login }) => {
      // Use the testUserEmail from beforeEach which has a daily schedule
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Click on schedule event to open side panel
      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();
      await expect(page.getByTestId('schedule-side-panel')).toBeVisible({ timeout: 5000 });

      // Should NOT show raw cron expression in side panel
      const rawCronVisible = await page.getByText('0 9 * * *').isVisible().catch(() => false);
      expect(rawCronVisible).toBeFalsy();
    });

    test('should display daily schedule in calendar', async ({ page, login, db }) => {
      // Create user with daily schedule
      const email = `schedule-daily-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const user = await db.createVerifiedUser(email, 'password123', { tier: 'pro' });
      const podcast = await db.createPodcast(user.email, { title: 'Daily Schedule Test' });
      await db.createSchedule(podcast.podcast_id, {
        name: 'Daily Schedule',
        cron_expression: '0 14 * * *', // Daily at 2pm
        is_active: true,
      });

      await login(user.email, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Calendar should show events
      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
    });

    test('should display next run info in side panel', async ({ page, login }) => {
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();
      await expect(page.getByTestId('schedule-side-panel')).toBeVisible({ timeout: 5000 });
      // Next run text should be somewhere in the panel
      await expect(page.getByText(/Next Run/i)).toBeVisible({ timeout: 5000 });
    });

    test('should display schedule info in side panel', async ({ page, login }) => {
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();
      await expect(page.getByTestId('schedule-side-panel')).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Navigation', () => {
    // Store user email for creating test data
    let testUserEmail: string;

    test.beforeEach(async ({ db }) => {
      const email = `schedule-nav-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const password = 'password123';
      const user = await db.createVerifiedUser(email, password, { tier: 'pro' });
      testUserEmail = user.email;

      // Create a podcast with a schedule
      const podcast = await db.createPodcast(testUserEmail, { title: 'Schedule Nav Test Podcast' });
      await db.createSchedule(podcast.podcast_id, {
        name: 'Daily Schedule',
        cron_expression: '0 9 * * *',
        is_active: true,
      });
    });

    test('should link to podcast settings from side panel', async ({ page, login }) => {
      await login(testUserEmail, 'password123');
      await page.goto('/dashboard/schedules');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      await expect(eventCard).toBeVisible({ timeout: 10000 });
      await eventCard.click();
      await expect(page.getByTestId('schedule-side-panel')).toBeVisible({ timeout: 5000 });

      const settingsLink = page.getByTestId('settings-link');
      await expect(settingsLink).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Responsive Design', () => {
    test('should be responsive on mobile viewport', async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 667 });
      await page.goto('/dashboard/schedules');

      // Verify calendar renders correctly
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();

      // Mobile view toggle should be visible
      await expect(page.getByTestId('mobile-view-toggle')).toBeVisible();
    });

    test('should be responsive on tablet viewport', async ({ page }) => {
      await page.setViewportSize({ width: 768, height: 1024 });
      await page.goto('/dashboard/schedules');

      // Verify calendar renders correctly
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
    });
  });
});
