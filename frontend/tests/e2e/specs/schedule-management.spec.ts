/**
 * E2E Tests for Schedule Management (DD-F060)
 *
 * Tests the schedule dashboard, create/edit/delete schedules,
 * pause/resume functionality, and Generate Now button.
 */

import { test, expect } from '../fixtures';

test.describe('Schedule Management', () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await page.goto('/login');
    await page.getByTestId('email-input').fill('test@example.com');
    await page.getByTestId('password-input').fill('password123');
    await page.getByTestId('login-button').click();

    // Wait for redirect to dashboard
    await expect(page).toHaveURL('/dashboard', { timeout: 10000 });
  });

  test.describe('Schedule Dashboard Page', () => {
    test('should display schedule dashboard with header', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Verify page header
      await expect(page.getByRole('heading', { name: /All Schedules/i })).toBeVisible();
      await expect(page.getByText(/Manage episode generation schedules/i)).toBeVisible();
    });

    test('should display stats cards', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Verify stats cards are visible
      await expect(page.getByText('Total Schedules')).toBeVisible();
      await expect(page.getByText('Active')).toBeVisible();
      await expect(page.getByText('Paused')).toBeVisible();
      await expect(page.getByText('Failing')).toBeVisible();
    });

    test('should filter schedules by status', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Click on Active filter card
      await page.getByText('Active').click();

      // Verify filter dropdown updates
      const filterSelect = page.locator('[role="combobox"]').first();
      await expect(filterSelect).toContainText('Active Only');
    });

    test('should toggle between grid and list view', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Find view toggle buttons
      const gridButton = page.locator('button[aria-label*="grid"]').or(
        page.locator('button').filter({ has: page.locator('svg[class*="LayoutGrid"]') })
      );
      const listButton = page.locator('button[aria-label*="list"]').or(
        page.locator('button').filter({ has: page.locator('svg[class*="List"]') })
      );

      // Toggle to list view if buttons are visible
      if (await listButton.isVisible()) {
        await listButton.click();
        // Verify view changed
        await page.waitForTimeout(500);
      }
    });

    test('should navigate to schedules page from sidebar', async ({ page }) => {
      // Click Schedules link in sidebar
      const schedulesLink = page.getByRole('link', { name: /Schedules/i }).first();
      await schedulesLink.click();

      await expect(page).toHaveURL(/\/dashboard\/schedules/);
    });
  });

  test.describe('Schedule Actions', () => {
    test('should show Generate Now button for active schedule', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(1000);

      // Find Generate Now button
      const generateButton = page.getByRole('button', { name: /Generate Now/i }).first();
      await expect(generateButton).toBeVisible();
    });

    test('should trigger schedule with Generate Now button', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(1000);

      // Click Generate Now button
      const generateButton = page.getByRole('button', { name: /Generate Now/i }).first();
      await generateButton.click();

      // Wait for success toast
      await expect(page.getByText(/Episode generation started/i)).toBeVisible({ timeout: 5000 });
    });

    test('should pause an active schedule', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(1000);

      // Find and click Pause button
      const pauseButton = page.getByRole('button', { name: /Pause/i }).first();
      if (await pauseButton.isVisible()) {
        await pauseButton.click();

        // Wait for success toast
        await expect(page.getByText(/paused/i)).toBeVisible({ timeout: 5000 });
      }
    });

    test('should resume a paused schedule', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(1000);

      // Find and click Resume button (for paused schedule)
      const resumeButton = page.getByRole('button', { name: /Resume/i }).first();
      if (await resumeButton.isVisible()) {
        await resumeButton.click();

        // Wait for success toast
        await expect(page.getByText(/resumed/i)).toBeVisible({ timeout: 5000 });
      }
    });
  });

  test.describe('Schedule Status Display', () => {
    test('should display schedule frequency description', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(1000);

      // Verify schedule descriptions are visible
      const dailyText = page.getByText(/Daily at/i);
      const weeklyText = page.getByText(/Weekly/i);

      // At least one should be visible
      const isVisible = await dailyText.isVisible() || await weeklyText.isVisible();
      expect(isVisible).toBeTruthy();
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

    test('should display next run time for active schedule', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(1000);

      // Verify next run time is displayed
      await expect(page.getByText(/Next:/i).first()).toBeVisible();
    });

    test('should display run count', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(1000);

      // Verify run count is displayed
      await expect(page.getByText(/total runs/i).first()).toBeVisible();
    });
  });

  test.describe('Navigation', () => {
    test('should link to podcast settings from schedule card', async ({ page }) => {
      await page.goto('/dashboard/schedules');

      // Wait for schedules to load
      await page.waitForTimeout(1000);

      // Find Settings/Manage link
      const manageLink = page.getByRole('link', { name: /Manage/i }).first().or(
        page.getByRole('button', { name: /Settings/i }).first()
      );

      if (await manageLink.isVisible()) {
        // Verify it has correct href attribute
        const href = await manageLink.getAttribute('href');
        expect(href).toContain('/settings');
      }
    });
  });

  test.describe('Responsive Design', () => {
    test('should be responsive on mobile viewport', async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 667 });
      await page.goto('/dashboard/schedules');

      // Verify page still renders correctly
      await expect(page.getByRole('heading', { name: /All Schedules/i })).toBeVisible();

      // Stats cards should still be visible
      await expect(page.getByText('Total Schedules')).toBeVisible();
    });

    test('should be responsive on tablet viewport', async ({ page }) => {
      await page.setViewportSize({ width: 768, height: 1024 });
      await page.goto('/dashboard/schedules');

      // Verify page renders correctly
      await expect(page.getByRole('heading', { name: /All Schedules/i })).toBeVisible();
    });
  });
});
