/**
 * E2E Test: Podcast Settings Navigation Fix
 *
 * Tests that the back button in podcast settings page navigates to the
 * correct previous page based on the 'from' query parameter.
 *
 * Issue: When navigating from Schedules → Podcast Settings → Back,
 * the user should return to Schedules, not Podcast Details.
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Settings Back Navigation', () => {
  test.beforeEach(async ({ page }) => {
    // Login as test user
    await page.goto('/auth/signin');
    await page.waitForSelector('#email', { timeout: 10000 });
    await page.fill('#email', 'sergio.gaspar@innovation-ways.com');
    await page.fill('#password', 'Jobe.4ever.123');
    await page.getByRole('button', { name: /sign in/i }).click();
    await page.waitForURL(/dashboard/, { timeout: 15000 });
  });

  test('should navigate back to Schedules when coming from Schedules page', async ({ page }) => {
    // Step 1: Navigate to Schedules page
    await page.goto('/dashboard/schedules');
    await page.waitForLoadState('networkidle');

    // Verify we're on the schedules page
    await expect(page.locator('h1')).toContainText('All Schedules');

    // Step 2: Click "Manage" button for a podcast
    const manageButton = page.locator('button:has-text("Manage")').first();
    await manageButton.click();

    // Wait for navigation to settings page
    await page.waitForURL(/\/podcasts\/\d+\/settings\?tab=schedules/);

    // Verify the URL contains the 'from' parameter
    expect(page.url()).toContain('from=/dashboard/schedules');

    // Step 3: Click the "Back" button
    const backButton = page.locator('button:has-text("Back to")');
    await backButton.click();

    // Step 4: Verify we're back at the Schedules page
    await page.waitForURL('/dashboard/schedules');
    await expect(page.locator('h1')).toContainText('All Schedules');
  });

  test('should navigate to Podcast Details when accessed directly without from parameter', async ({ page }) => {
    // Navigate directly to settings page without 'from' parameter
    await page.goto('/podcasts/9/settings?tab=schedules');
    await page.waitForLoadState('networkidle');

    // Click the "Back" button
    const backButton = page.locator('button:has-text("Back to")');
    await backButton.click();

    // Should navigate to podcast details page
    await page.waitForURL('/podcasts/9');
    await expect(page.locator('h1')).toContainText('Innovation Ways Podcast');
  });

  test('should handle custom from parameter correctly', async ({ page }) => {
    // Navigate to settings with a custom 'from' parameter
    await page.goto('/podcasts/9/settings?tab=schedules&from=/dashboard/podcasts');
    await page.waitForLoadState('networkidle');

    // Click the "Back" button
    const backButton = page.locator('button:has-text("Back to")');
    await backButton.click();

    // Should navigate to the custom path
    await page.waitForURL('/dashboard/podcasts');
  });

  test('should preserve from parameter in URL after page navigation', async ({ page }) => {
    // Navigate to schedules
    await page.goto('/dashboard/schedules');
    await page.waitForLoadState('networkidle');

    // Click manage button
    const manageButton = page.locator('button:has-text("Manage")').first();
    await manageButton.click();

    // Verify URL has the from parameter
    await page.waitForURL(/\/podcasts\/\d+\/settings\?tab=schedules/);
    const url = new URL(page.url());
    expect(url.searchParams.get('from')).toBe('/dashboard/schedules');
  });

  test('should render back button with correct podcast name', async ({ page }) => {
    await page.goto('/podcasts/9/settings?tab=schedules&from=/dashboard/schedules');
    await page.waitForLoadState('networkidle');

    // Verify back button contains podcast name
    const backButton = page.locator('button:has-text("Back to Innovation Ways Podcast")');
    await expect(backButton).toBeVisible();
  });
});
