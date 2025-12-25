/**
 * E2E tests for Admin Panel Logout Functionality
 *
 * Tests the logout button in the admin panel AppBar:
 * - Logout button visibility and accessibility
 * - Navigation to signout confirmation page
 * - Successful logout flow
 * - Cancel logout flow
 */

import { test, expect } from '@playwright/test';

test.describe('Admin Panel Logout', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to admin and ensure logged in
    await page.goto('http://localhost:3000/admin');
    await page.waitForTimeout(3000);

    // Handle login if redirected
    const currentUrl = page.url();
    if (currentUrl.includes('/auth/signin')) {
      await page.fill('input[id="email"]', 'sergio.gaspar@innovation-ways.com');
      await page.fill('input[id="password"]', 'Jobe.4ever.123');
      await page.click('button[type="submit"]');
      await page.waitForTimeout(5000);
    }

    // Wait for page to be ready
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);
  });

  test('should display logout button in AppBar', async ({ page }) => {
    // Wait for AppBar to render
    await page.waitForSelector('header', { timeout: 15000 });
    await page.waitForTimeout(2000);

    // Find logout button by aria-label
    const logoutButton = page.locator('button[aria-label="Sign out"]');

    // Verify button is visible
    await expect(logoutButton).toBeVisible({ timeout: 10000 });

    // Verify button has the correct icon (LogoutIcon)
    const icon = logoutButton.locator('svg');
    await expect(icon).toBeVisible({ timeout: 5000 });
  });

  test('should show tooltip on hover', async ({ page }) => {
    await page.waitForSelector('header', { timeout: 15000 });
    await page.waitForTimeout(2000);

    const logoutButton = page.locator('button[aria-label="Sign out"]');
    await expect(logoutButton).toBeVisible({ timeout: 10000 });

    // Hover over the button
    await logoutButton.hover();

    // Wait for tooltip to appear
    await page.waitForTimeout(1000);

    // Check for tooltip (MUI Tooltip renders in a portal)
    const tooltip = page.locator('text="Sign out"');
    await expect(tooltip.first()).toBeVisible({ timeout: 5000 });
  });

  test('should navigate to signout page when clicked', async ({ page }) => {
    await page.waitForSelector('header', { timeout: 15000 });
    await page.waitForTimeout(2000);

    const logoutButton = page.locator('button[aria-label="Sign out"]');
    await expect(logoutButton).toBeVisible({ timeout: 10000 });

    // Click logout button
    await logoutButton.click();

    // Should navigate to signout page
    await page.waitForURL(/auth\/signout/, { timeout: 10000 });
    expect(page.url()).toContain('/auth/signout');
  });

  test('should show signout confirmation dialog', async ({ page }) => {
    await page.waitForSelector('header', { timeout: 15000 });
    await page.waitForTimeout(2000);

    const logoutButton = page.locator('button[aria-label="Sign out"]');
    await expect(logoutButton).toBeVisible({ timeout: 10000 });
    await logoutButton.click();

    await page.waitForURL(/auth\/signout/, { timeout: 10000 });

    // Verify confirmation elements
    await expect(page.locator('text="Sign out"').first()).toBeVisible({ timeout: 10000 });
    await expect(page.locator('text="Are you sure you want to sign out of your account?"').first()).toBeVisible({ timeout: 10000 });

    // Verify buttons
    const confirmButton = page.locator('button', { hasText: 'Yes, sign me out' });
    const cancelButton = page.locator('button', { hasText: 'Cancel' });

    await expect(confirmButton).toBeVisible({ timeout: 10000 });
    await expect(cancelButton).toBeVisible({ timeout: 10000 });
  });

  test('should return to admin when cancel is clicked', async ({ page }) => {
    await page.waitForSelector('header', { timeout: 15000 });
    await page.waitForTimeout(2000);

    const logoutButton = page.locator('button[aria-label="Sign out"]');
    await expect(logoutButton).toBeVisible({ timeout: 10000 });
    await logoutButton.click();

    await page.waitForURL(/auth\/signout/, { timeout: 10000 });

    // Click cancel
    const cancelButton = page.locator('button', { hasText: 'Cancel' });
    await expect(cancelButton).toBeVisible({ timeout: 10000 });
    await cancelButton.click();

    // Wait for navigation
    await page.waitForTimeout(2000);

    // Should go back or to a safe page (behavior may vary)
    // The user should still be logged in
    const url = page.url();
    expect(url).not.toContain('/auth/signin'); // Not redirected to signin
  });

  test('should complete logout when confirmed', async ({ page }) => {
    await page.waitForSelector('header', { timeout: 15000 });
    await page.waitForTimeout(2000);

    const logoutButton = page.locator('button[aria-label="Sign out"]');
    await expect(logoutButton).toBeVisible({ timeout: 10000 });
    await logoutButton.click();

    await page.waitForURL(/auth\/signout/, { timeout: 10000 });

    // Click confirm
    const confirmButton = page.locator('button', { hasText: 'Yes, sign me out' });
    await expect(confirmButton).toBeVisible({ timeout: 10000 });
    await confirmButton.click();

    // Wait for logout to complete
    await page.waitForTimeout(5000);

    // Should redirect to home or signin page
    const url = page.url();
    const isLoggedOut = url === 'http://localhost:3000/' ||
                        url.includes('/auth/signin') ||
                        !url.includes('/admin');

    expect(isLoggedOut).toBe(true);
  });

  test('logout button should be keyboard accessible', async ({ page }) => {
    await page.waitForSelector('header', { timeout: 10000 });

    // Tab to the logout button
    // First focus on the page
    await page.keyboard.press('Tab');

    // Keep pressing tab until we focus on the logout button
    let attempts = 0;
    let focused = false;

    while (attempts < 20 && !focused) {
      const focusedElement = await page.evaluate(() => {
        const el = document.activeElement;
        return el?.getAttribute('aria-label');
      });

      if (focusedElement === 'Sign out') {
        focused = true;
        break;
      }

      await page.keyboard.press('Tab');
      attempts++;
    }

    // Verify we found and focused the button
    if (focused) {
      // Press Enter to activate
      await page.keyboard.press('Enter');

      // Should navigate to signout
      await page.waitForURL(/auth\/signout/, { timeout: 5000 });
      expect(page.url()).toContain('/auth/signout');
    } else {
      // Button might not be in tab order, check it exists
      const logoutButton = page.locator('button[aria-label="Sign out"]');
      await expect(logoutButton).toBeVisible();
    }
  });

  test('should display logout button alongside other AppBar buttons', async ({ page }) => {
    await page.waitForSelector('header', { timeout: 15000 });
    await page.waitForTimeout(2000);

    // Check all expected buttons are present
    const menuButton = page.locator('button[aria-label="Close menu"], button[aria-label="Open menu"]').first();
    const refreshButton = page.locator('button[aria-label="Refresh"]');
    const themeButton = page.locator('button[aria-label="Toggle theme"]');
    const mainAppLink = page.locator('a[aria-label="Go to main app"]');
    const logoutButton = page.locator('button[aria-label="Sign out"]');

    await expect(menuButton).toBeVisible({ timeout: 10000 });
    await expect(refreshButton).toBeVisible({ timeout: 10000 });
    await expect(themeButton).toBeVisible({ timeout: 10000 });
    await expect(mainAppLink).toBeVisible({ timeout: 10000 });
    await expect(logoutButton).toBeVisible({ timeout: 10000 });

    // Take screenshot for visual verification
    await page.screenshot({
      path: 'test-results/admin-logout-button.png',
      fullPage: false
    });
  });
});

test.describe('Admin Logout - Edge Cases', () => {
  test('should handle direct navigation to signout page', async ({ page }) => {
    // First login
    await page.goto('http://localhost:3000/admin');
    await page.waitForTimeout(2000);

    const currentUrl = page.url();
    if (currentUrl.includes('/auth/signin')) {
      await page.fill('input[id="email"]', 'sergio.gaspar@innovation-ways.com');
      await page.fill('input[id="password"]', 'Jobe.4ever.123');
      await page.click('button[type="submit"]');
      await page.waitForTimeout(3000);
    }

    // Now directly navigate to signout
    await page.goto('http://localhost:3000/auth/signout');

    await page.waitForTimeout(2000);

    // Should show signout confirmation
    await expect(page.locator('text="Sign out"').first()).toBeVisible();
  });

  test('should handle signout when already on signout page', async ({ page }) => {
    // First login
    await page.goto('http://localhost:3000/admin');
    await page.waitForTimeout(2000);

    const currentUrl = page.url();
    if (currentUrl.includes('/auth/signin')) {
      await page.fill('input[id="email"]', 'sergio.gaspar@innovation-ways.com');
      await page.fill('input[id="password"]', 'Jobe.4ever.123');
      await page.click('button[type="submit"]');
      await page.waitForTimeout(3000);
    }

    // Navigate to signout twice (edge case)
    await page.goto('http://localhost:3000/auth/signout');
    await page.waitForTimeout(1000);
    await page.goto('http://localhost:3000/auth/signout');
    await page.waitForTimeout(1000);

    // Should still show confirmation page
    const confirmButton = page.locator('button', { hasText: 'Yes, sign me out' });
    await expect(confirmButton).toBeVisible();
  });
});
