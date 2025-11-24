import { test, expect } from '@playwright/test';

test.describe('Settings page with tabs', () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await page.goto('http://localhost:3000/login');
    await page.waitForLoadState('networkidle');

    await page.fill('input[type="email"]', 'sergio.gaspar@innovation-ways.com');
    await page.fill('input[type="password"]', 'Jobe.4ever.123');
    await page.click('button[type="submit"]');

    await page.waitForURL(/\/(dashboard|podcasts)/, { timeout: 15000 });
  });

  test('Settings link removed from sidebar', async ({ page }) => {
    // Navigate to podcasts page
    await page.goto('http://localhost:3000/dashboard/podcasts');
    await page.waitForLoadState('networkidle');
    await page.setViewportSize({ width: 1920, height: 1080 });

    // Check that sidebar exists
    const sidebar = page.locator('[data-testid="sidebar"]');
    await expect(sidebar).toBeVisible();

    // Check that Settings nav link is NOT in sidebar anymore
    const settingsLink = sidebar.locator('a[href="/dashboard/settings"]');
    // Only the user profile link should exist (bottom section)
    const linkCount = await settingsLink.count();
    console.log('Settings links in sidebar:', linkCount);

    // Should only be 1 (the user profile section, not a nav item)
    expect(linkCount).toBe(1);
  });

  test('User avatar click navigates to settings', async ({ page }) => {
    // Navigate to podcasts page
    await page.goto('http://localhost:3000/dashboard/podcasts');
    await page.waitForLoadState('networkidle');
    await page.setViewportSize({ width: 1920, height: 1080 });

    // Click on user profile in sidebar (bottom section)
    const sidebar = page.locator('[data-testid="sidebar"]');
    const userProfileLink = sidebar.locator('a[href="/dashboard/settings"]');
    await userProfileLink.click();

    // Wait for navigation to settings
    await page.waitForURL('**/dashboard/settings', { timeout: 10000 });

    // Verify we're on the settings page
    expect(page.url()).toContain('/dashboard/settings');
  });

  test('Settings page has Account and Billing tabs', async ({ page }) => {
    // Navigate directly to settings
    await page.goto('http://localhost:3000/dashboard/settings');
    await page.waitForLoadState('networkidle');
    await page.setViewportSize({ width: 1920, height: 1080 });

    // Take screenshot of settings page
    await page.screenshot({ path: '/tmp/settings-tabs.png', fullPage: false });

    // Check for user profile header with avatar (use more specific selector)
    const profileSection = page.locator('p:has-text("PROFILE")');
    await expect(profileSection).toBeVisible();

    // Check for Account tab
    const accountTab = page.locator('a[href="/dashboard/settings"]').filter({ hasText: 'Account' });
    await expect(accountTab).toBeVisible();

    // Check for Billing tab
    const billingTab = page.locator('a[href="/dashboard/settings/billing"]').filter({ hasText: 'Billing' });
    await expect(billingTab).toBeVisible();

    // Account tab should be active (has specific styling)
    const accountTabSelected = await accountTab.getAttribute('aria-selected');
    expect(accountTabSelected).toBe('true');

    console.log('Account tab visible:', await accountTab.isVisible());
    console.log('Billing tab visible:', await billingTab.isVisible());
  });

  test('Switching between tabs works', async ({ page }) => {
    // Navigate to settings
    await page.goto('http://localhost:3000/dashboard/settings');
    await page.waitForLoadState('networkidle');
    await page.setViewportSize({ width: 1920, height: 1080 });

    // Click on Billing tab
    const billingTab = page.locator('a[href="/dashboard/settings/billing"]').filter({ hasText: 'Billing' });
    await billingTab.click();

    // Wait for navigation
    await page.waitForURL('**/dashboard/settings/billing', { timeout: 10000 });

    // Verify we're on billing page
    expect(page.url()).toContain('/dashboard/settings/billing');

    // Check that billing content is visible
    const billingContent = page.locator('[data-testid="billing-page"]');
    await expect(billingContent).toBeVisible();

    // Take screenshot
    await page.screenshot({ path: '/tmp/settings-billing.png', fullPage: false });

    // Click back to Account tab
    const accountTab = page.locator('a[href="/dashboard/settings"]').filter({ hasText: 'Account' });
    await accountTab.click();

    // Wait for navigation
    await page.waitForURL(/\/dashboard\/settings$/, { timeout: 10000 });

    // Verify we're back on account settings
    const settingsContent = page.locator('[data-testid="settings-page"]');
    await expect(settingsContent).toBeVisible();

    console.log('Tab switching works correctly!');
  });

  test('Logout button is visible in sidebar', async ({ page }) => {
    // Navigate to podcasts page
    await page.goto('http://localhost:3000/dashboard/podcasts');
    await page.waitForLoadState('networkidle');
    await page.setViewportSize({ width: 1920, height: 1080 });

    // Check that sidebar exists
    const sidebar = page.locator('[data-testid="sidebar"]');
    await expect(sidebar).toBeVisible();

    // Check that logout button is visible
    const logoutButton = page.locator('[data-testid="sidebar-logout-button"]');
    await expect(logoutButton).toBeVisible();

    // Check logout text is visible
    await expect(logoutButton).toContainText('Log out');

    // Take screenshot for verification
    await page.screenshot({ path: '/tmp/sidebar-logout.png', fullPage: false });

    console.log('Logout button is visible in sidebar');
  });

  test('Back to Podcasts link works', async ({ page }) => {
    // Navigate to settings
    await page.goto('http://localhost:3000/dashboard/settings');
    await page.waitForLoadState('networkidle');
    await page.setViewportSize({ width: 1920, height: 1080 });

    // Click on "Back to Podcasts" link
    const backLink = page.locator('text=Back to Podcasts');
    await expect(backLink).toBeVisible();
    await backLink.click();

    // Wait for navigation
    await page.waitForURL('**/dashboard/podcasts', { timeout: 10000 });

    // Verify we're back on podcasts page
    expect(page.url()).toContain('/dashboard/podcasts');

    console.log('Back navigation works!');
  });
});
