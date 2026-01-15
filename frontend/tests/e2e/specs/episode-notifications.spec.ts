/**
 * E2E tests for F097 Episode Notifications settings
 *
 * Tests that email notification toggles are properly disabled for free users
 * and enabled for pro users with appropriate visual indicators.
 */

import { test, expect } from '../fixtures';

test.describe('Episode Notification Settings', () => {
  test.describe('Free User', () => {
    test.beforeEach(async ({ page, db, login }) => {
      // Create free tier user
      const email = `free-user-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';

      await db.createVerifiedUser(email, password, { tier: 'free' });
      await login(email, password);

      // Navigate to settings page
      await page.goto('/dashboard/settings');
      await page.waitForSelector('[data-testid="settings-page"]').catch(() => page.waitForTimeout(2000));
    });

    test('email notification toggle is disabled for free users', async ({ page }) => {
      // Find the episode complete notification toggle
      const toggle = page.locator('[data-testid="notification-episode-complete-switch"]');

      // Assert it's disabled
      await expect(toggle).toBeDisabled();
    });

    test('PRO badge appears next to email toggles for free users', async ({ page }) => {
      // Find PRO badge near the episode complete toggle
      const notificationRow = page.locator('[data-testid="notification-episode-complete"]');
      const proBadge = notificationRow.getByText('PRO', { exact: true });

      await expect(proBadge.first()).toBeVisible();
    });

    test('shows upgrade message for free users', async ({ page }) => {
      // Check description text for upgrade message
      await expect(page.getByText('Upgrade to Pro to receive email notifications').first()).toBeVisible();
    });

    test('all email notification toggles are disabled for free users', async ({ page }) => {
      // Episode Complete
      await expect(page.locator('[data-testid="notification-episode-complete-switch"]')).toBeDisabled();

      // Episode Error
      await expect(page.locator('[data-testid="notification-episode-error-switch"]')).toBeDisabled();

      // Podcast Invite
      await expect(page.locator('[data-testid="notification-podcast-invite-switch"]')).toBeDisabled();

      // Weekly Digest
      await expect(page.locator('[data-testid="notification-weekly-digest-switch"]')).toBeDisabled();
    });

    test('marketing toggle remains enabled for free users', async ({ page }) => {
      // Marketing toggle should be enabled
      const marketingToggle = page.locator('[data-testid="notification-marketing-switch"]');
      await expect(marketingToggle).toBeEnabled();

      // No PRO badge for marketing
      const marketingRow = page.locator('[data-testid="notification-marketing"]');
      await expect(marketingRow.locator('text=PRO')).not.toBeVisible();
    });

    test('disabled toggles have reduced opacity', async ({ page }) => {
      // Check that the notification row has opacity class
      const notificationRow = page.locator('[data-testid="notification-episode-complete"]');

      // Check for opacity-60 class
      const classes = await notificationRow.getAttribute('class');
      expect(classes).toContain('opacity-60');
    });

    test('attempting to click disabled toggle does nothing', async ({ page }) => {
      const toggle = page.locator('[data-testid="notification-episode-complete-switch"]');

      // Get initial state (should be unchecked because user is free)
      const initialState = await toggle.getAttribute('data-state');

      // Try to click
      await toggle.click({ force: true }); // force click on disabled element

      // Wait a bit to ensure no state change
      await page.waitForTimeout(500);

      // State should remain the same
      const finalState = await toggle.getAttribute('data-state');
      expect(finalState).toBe(initialState);
    });
  });

  test.describe('Pro User', () => {
    test.beforeEach(async ({ page, db, login }) => {
      // Create and login as pro user
      const email = `pro-user-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';
      await db.createVerifiedUser(email, password, { tier: 'pro' });
      await login(email, password);
    });

    test('email notification toggle is enabled for pro users', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');
      const toggle = page.locator('[data-testid="notification-episode-complete-switch"]');
      await expect(toggle).toBeEnabled();
    });

    test('PRO badge does not appear for pro users', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');
      const notificationRow = page.locator('[data-testid="notification-episode-complete"]');
      const proBadge = notificationRow.locator('text=PRO');
      await expect(proBadge).not.toBeVisible();
    });

    test('pro user can toggle email notification setting', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');
      const toggle = page.locator('[data-testid="notification-episode-complete-switch"]');

      // Get initial state
      const initialState = await toggle.getAttribute('data-state');

      // Click to toggle
      await toggle.click();

      // Wait for state change
      await page.waitForTimeout(500);

      // Verify state changed
      const newState = await toggle.getAttribute('data-state');
      expect(newState).not.toBe(initialState);
    });

    test('shows normal description for pro users', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');

      // Should show normal description, not upgrade message
      await expect(page.getByText('Email when an episode finishes generating')).toBeVisible();
      await expect(page.getByText('Upgrade to Pro to receive email notifications')).not.toBeVisible();
    });
  });

  test.describe('Visual Consistency', () => {
    test.beforeEach(async ({ page, db, login }) => {
      // Create free tier user
      const email = `visual-test-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';

      await db.createVerifiedUser(email, password, { tier: 'free' });
      await login(email, password);

      // Navigate to settings
      await page.goto('/dashboard/settings');
      await page.waitForSelector('[data-testid="settings-page"]').catch(() => page.waitForTimeout(2000));
    });

    test('all email toggles show PRO badge consistently', async ({ page }) => {
      // Check all email notification rows for PRO badge
      const emailToggleIds = [
        'notification-episode-complete',
        'notification-episode-error',
        'notification-podcast-invite',
        'notification-weekly-digest',
      ];

      for (const testId of emailToggleIds) {
        const row = page.locator(`[data-testid="${testId}"]`);
        const proBadge = row.getByText('PRO', { exact: true });
        await expect(proBadge.first()).toBeVisible();
      }

      // Marketing should not have PRO badge
      const marketingRow = page.locator('[data-testid="notification-marketing"]');
      await expect(marketingRow.locator('text=PRO')).not.toBeVisible();
    });

    test('notification section is visually organized', async ({ page }) => {
      // Wait for the settings page to fully load (not just the selector to exist, but content to render)
      await page.waitForSelector('[data-testid="notification-episode-complete"]', { timeout: 15000 });

      // Check that notifications section title exists in the section header
      const notificationsSection = page.locator('h2:has-text("Notifications")').first();
      await expect(notificationsSection).toBeVisible();

      // All toggles should be present
      await expect(page.locator('[data-testid="notification-episode-complete"]')).toBeVisible();
      await expect(page.locator('[data-testid="notification-episode-error"]')).toBeVisible();
      await expect(page.locator('[data-testid="notification-podcast-invite"]')).toBeVisible();
      await expect(page.locator('[data-testid="notification-weekly-digest"]')).toBeVisible();
      await expect(page.locator('[data-testid="notification-marketing"]')).toBeVisible();
    });
  });
});
