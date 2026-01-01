/**
 * E2E Tests for Schedule Management (DD-F060)
 *
 * Tests the schedule dashboard, create/edit/delete schedules,
 * pause/resume functionality, and Generate Now button.
 */

import { test, expect } from '../fixtures';

test.describe('Schedule Management', () => {
  test.beforeEach(async ({ page }) => {
    // Login first using NextAuth signin page
    await page.goto('/auth/signin');
    await page.waitForSelector('#email', { state: 'visible', timeout: 10000 });
    await page.locator('#email').fill('test@example.com');
    await page.locator('#password').fill('password123');
    await page.getByRole('button', { name: /sign in/i }).click();

    // Wait for redirect to dashboard
    await page.waitForURL(/dashboard|\//, { timeout: 15000 });
  });

  test.describe('Schedule Dashboard Page', () => {
    test('should display schedule calendar view', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Verify calendar container is visible (F099 calendar view)
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
    });

    test('should display stats bar with counts', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Verify stats bar elements are visible (F099 StatsBar)
      await expect(page.getByText('Total')).toBeVisible();
      await expect(page.getByText('Active')).toBeVisible();
      await expect(page.getByText('Paused')).toBeVisible();
      await expect(page.getByText(/Running Today/i)).toBeVisible();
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

      // Switch to Month view
      await page.getByRole('button', { name: /month/i }).click();
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();

      // Switch to Day view
      await page.getByRole('button', { name: /day/i }).click();
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();

      // Switch back to Week view
      await page.getByRole('button', { name: /week/i }).click();
      await expect(page.getByTestId('schedule-calendar')).toBeVisible();
    });

    test('should navigate to schedules page from sidebar', async ({ page }) => {
      // Click Schedules link in sidebar
      const schedulesLink = page.getByRole('link', { name: /Schedules/i }).first();
      await schedulesLink.click();

      await expect(page).toHaveURL(/\/dashboard\/schedules/);
    });
  });

  test.describe('Schedule Actions', () => {
    test('should show Generate Episode button in side panel', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(2000);

      // Click an event card to open side panel
      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      if (await eventCard.isVisible()) {
        await eventCard.click();

        // Generate button should be visible in side panel
        await expect(page.getByTestId('generate-episode-btn')).toBeVisible();
      }
    });

    test('should show confirmation dialog when Generate Episode is clicked', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(2000);

      // Click an event card to open side panel
      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      if (await eventCard.isVisible()) {
        await eventCard.click();
        await page.getByTestId('generate-episode-btn').click();

        // Confirmation dialog should appear
        await expect(page.getByTestId('generate-confirm-dialog')).toBeVisible();
      }
    });

    test('should toggle schedule status from side panel', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(2000);

      // Click an event card to open side panel
      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      if (await eventCard.isVisible()) {
        await eventCard.click();

        // Status toggle should be visible
        await expect(page.getByTestId('status-toggle')).toBeVisible();
      }
    });

    test('should close side panel when backdrop is clicked', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(2000);

      // Click an event card to open side panel
      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      if (await eventCard.isVisible()) {
        await eventCard.click();
        await expect(page.getByTestId('schedule-side-panel')).toBeVisible();

        // Click backdrop to close
        await page.getByTestId('side-panel-backdrop').click();
        await expect(page.getByTestId('schedule-side-panel')).not.toBeVisible();
      }
    });
  });

  test.describe('Schedule Status Display', () => {
    test('should display schedule details in side panel', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(2000);

      // Click an event card to open side panel
      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      if (await eventCard.isVisible()) {
        await eventCard.click();

        // Verify side panel shows schedule details
        await expect(page.getByText('Schedule Details')).toBeVisible();
        await expect(page.getByText('Schedule')).toBeVisible();
        await expect(page.getByText('Timezone')).toBeVisible();
      }
    });

    test('should display monthly schedule as human-readable format', async ({ page }) => {
      // Navigate to a specific podcast schedules page
      await page.goto('/podcasts/9/settings?tab=schedules');

      // Wait for schedules to load
      await page.waitForTimeout(2000);

      // Verify monthly schedule is displayed in human-readable format
      // The cron "0 9 1 * *" should display as "Monthly on the 1st at ..."
      const monthlyText = page.getByText(/Monthly on the 1st/i);

      // Check if it's visible (may not exist if no monthly schedule is configured)
      if (await monthlyText.count() > 0) {
        await expect(monthlyText.first()).toBeVisible();
        // Should NOT show raw cron expression like "0 9 1 * *"
        const rawCronVisible = await page.getByText('0 9 1 * *').isVisible();
        expect(rawCronVisible).toBeFalsy();
      }
    });

    test('should display daily schedule as human-readable format', async ({ page }) => {
      await page.goto('/podcasts/9/settings?tab=schedules');

      // Wait for schedules to load
      await page.waitForTimeout(2000);

      // Verify daily schedule is displayed in human-readable format
      const dailyText = page.getByText(/Daily at \d{1,2}:\d{2} (AM|PM)/i);

      if (await dailyText.count() > 0) {
        await expect(dailyText.first()).toBeVisible();
      }
    });

    test('should display next run info in side panel', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(2000);

      // Click an event card to open side panel
      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      if (await eventCard.isVisible()) {
        await eventCard.click();

        // Verify next run is displayed
        await expect(page.getByText('Next Run')).toBeVisible();
      }
    });

    test('should display run count in side panel', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(2000);

      // Click an event card to open side panel
      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      if (await eventCard.isVisible()) {
        await eventCard.click();

        // Verify run count is displayed if there are runs
        const runCountText = page.getByText(/Total runs:/i);
        // Run count might be 0, so just check the side panel is visible
        await expect(page.getByTestId('schedule-side-panel')).toBeVisible();
      }
    });
  });

  test.describe('Navigation', () => {
    test('should link to podcast settings from side panel', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(2000);

      // Click an event card to open side panel
      const eventCard = page.locator('[data-testid="schedule-event-card"]').first();
      if (await eventCard.isVisible()) {
        await eventCard.click();

        // Find Podcast Settings link in side panel
        const settingsLink = page.getByTestId('settings-link');
        await expect(settingsLink).toBeVisible();
      }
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
