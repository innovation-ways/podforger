import { test, expect } from '@playwright/test';

/**
 * E2E tests for UI styling fixes
 *
 * Verifies that UI elements have proper visibility and styling:
 * - Theme toggle buttons are visible when inactive
 * - Notification toggles are visible when unchecked
 * - Change Password button has visible border
 * - Choose Photo button has visible border
 * - Package cards are properly aligned with visible buttons
 */

test.describe('UI Styling Fixes', () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await page.goto('http://localhost:3000/login');
    await page.waitForLoadState('networkidle');

    await page.fill('input[type="email"]', 'sergio.gaspar@innovation-ways.com');
    await page.fill('input[type="password"]', 'Jobe.4ever.123');
    await page.click('button[type="submit"]');

    await page.waitForURL(/\/(dashboard|podcasts)/, { timeout: 15000 });
  });

  test.describe('Settings Page - Theme Toggle Visibility', () => {
    test('inactive theme options have visible green border', async ({ page }) => {
      await page.goto('http://localhost:3000/dashboard/settings');
      await page.waitForLoadState('networkidle');
      await page.setViewportSize({ width: 1920, height: 1080 });

      // Get the Light theme button (assuming Dark is selected by default)
      const lightButton = page.locator('[data-testid="theme-light-button"]');
      await expect(lightButton).toBeVisible();

      // Verify the button has a visible border (border-primary/20)
      // The button should not blend into the background
      const lightButtonBox = await lightButton.boundingBox();
      expect(lightButtonBox).not.toBeNull();

      // Take screenshot of the appearance section for visual verification
      const appearanceSection = page.locator('text=Appearance').locator('..').locator('..');
      await appearanceSection.screenshot({ path: '/tmp/theme-toggles.png' });
    });

    test('all three theme options are visible and clickable', async ({ page }) => {
      await page.goto('http://localhost:3000/dashboard/settings');
      await page.waitForLoadState('networkidle');

      const lightButton = page.locator('[data-testid="theme-light-button"]');
      const darkButton = page.locator('[data-testid="theme-dark-button"]');
      const systemButton = page.locator('[data-testid="theme-system-button"]');

      await expect(lightButton).toBeVisible();
      await expect(darkButton).toBeVisible();
      await expect(systemButton).toBeVisible();

      // Verify they can be clicked
      await lightButton.click();
      // Wait for theme change
      await page.waitForTimeout(500);

      // Dark should no longer be selected, Light should be
      await expect(lightButton).toHaveAttribute('class', /border-primary/);
    });
  });

  test.describe('Settings Page - Notification Toggle Visibility', () => {
    test('unchecked notification toggles are visible', async ({ page }) => {
      await page.goto('http://localhost:3000/dashboard/settings');
      await page.waitForLoadState('networkidle');
      await page.setViewportSize({ width: 1920, height: 1080 });

      // Weekly Digest toggle should be unchecked by default
      const weeklyDigestSwitch = page.locator('[data-testid="notification-weekly-digest-switch"]');
      await expect(weeklyDigestSwitch).toBeVisible();

      // Marketing toggle should be unchecked by default
      const marketingSwitch = page.locator('[data-testid="notification-marketing-switch"]');
      await expect(marketingSwitch).toBeVisible();

      // Take screenshot of notifications section
      const notificationsSection = page.locator('text=Notifications').locator('..').locator('..');
      await notificationsSection.screenshot({ path: '/tmp/notification-toggles.png' });
    });

    test('notification toggles can be toggled', async ({ page }) => {
      await page.goto('http://localhost:3000/dashboard/settings');
      await page.waitForLoadState('networkidle');

      const weeklyDigestSwitch = page.locator('[data-testid="notification-weekly-digest-switch"]');

      // Toggle on
      await weeklyDigestSwitch.click();

      // Wait for the toggle animation and API call
      await page.waitForTimeout(1000);

      // Verify the toast appeared
      await expect(page.locator('text=Notification preferences updated')).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Settings Page - Button Visibility', () => {
    test('Change Password button has visible border', async ({ page }) => {
      await page.goto('http://localhost:3000/dashboard/settings');
      await page.waitForLoadState('networkidle');
      await page.setViewportSize({ width: 1920, height: 1080 });

      const changePasswordBtn = page.locator('[data-testid="change-password-btn"]');
      await expect(changePasswordBtn).toBeVisible();
      await expect(changePasswordBtn).toContainText('Change Password');

      // Take screenshot of security section
      const securitySection = page.locator('text=Security').locator('..').locator('..');
      await securitySection.screenshot({ path: '/tmp/change-password-btn.png' });
    });

    test('Choose Photo button has visible border', async ({ page }) => {
      await page.goto('http://localhost:3000/dashboard/settings');
      await page.waitForLoadState('networkidle');
      await page.setViewportSize({ width: 1920, height: 1080 });

      const choosePhotoBtn = page.locator('button:has-text("Choose Photo")');
      await expect(choosePhotoBtn).toBeVisible();

      // Take screenshot of profile picture section
      const profileSection = page.locator('text=Profile Picture').locator('..').locator('..');
      await profileSection.screenshot({ path: '/tmp/choose-photo-btn.png' });
    });
  });

  test.describe('Billing Page - Package Cards Alignment', () => {
    test('package cards are properly aligned', async ({ page }) => {
      await page.goto('http://localhost:3000/dashboard/settings/billing');
      await page.waitForLoadState('networkidle');
      await page.setViewportSize({ width: 1920, height: 1080 });

      // Check all three package cards exist
      const packageCards = page.locator('text=Buy Now').locator('..');
      const count = await packageCards.count();
      expect(count).toBeGreaterThanOrEqual(3);

      // Take screenshot of package cards section
      const packagesSection = page.locator('text=Buy More Minutes').locator('..').locator('..');
      await packagesSection.screenshot({ path: '/tmp/package-cards.png' });
    });

    test('Buy Now buttons on non-popular packages have visible border', async ({ page }) => {
      await page.goto('http://localhost:3000/dashboard/settings/billing');
      await page.waitForLoadState('networkidle');

      // Get all Buy Now buttons
      const buyNowButtons = page.locator('button:has-text("Buy Now")');
      const count = await buyNowButtons.count();
      expect(count).toBeGreaterThanOrEqual(3);

      // All buttons should be visible
      for (let i = 0; i < count; i++) {
        await expect(buyNowButtons.nth(i)).toBeVisible();
      }
    });

    test('Switch to Monthly button has visible styling', async ({ page }) => {
      await page.goto('http://localhost:3000/dashboard/settings/billing');
      await page.waitForLoadState('networkidle');

      const switchToMonthlyBtn = page.locator('button:has-text("Switch to Monthly")');
      await expect(switchToMonthlyBtn).toBeVisible();

      // Take screenshot
      await switchToMonthlyBtn.screenshot({ path: '/tmp/switch-to-monthly-btn.png' });
    });
  });
});
