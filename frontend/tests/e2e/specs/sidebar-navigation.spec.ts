import { test, expect } from '../fixtures';

/**
 * Dashboard Navigation E2E Tests
 *
 * Tests navigation functionality on authenticated pages using the top navigation bar
 * Note: The dashboard uses AuthenticatedHeader (top nav), not a left sidebar
 */

test.describe('Dashboard Navigation', () => {
  /**
   * Setup: Login for all tests - Navigation only appears on authenticated pages
   */
  test.beforeEach(async ({ page }) => {
    // Set desktop viewport
    await page.setViewportSize({ width: 1280, height: 720 });

    // Login first
    await page.goto('/login');
    await page.getByTestId('email-input').fill('test@example.com');
    await page.getByTestId('password-input').fill('password123');
    await page.getByTestId('login-button').click();

    // Wait for redirect to dashboard
    await expect(page).toHaveURL('/dashboard', { timeout: 10000 });
  });

  test('should display navigation items on authenticated pages', async ({ page }) => {
    // Verify header navigation is visible
    const header = page.locator('header');
    await expect(header).toBeVisible();

    // Verify navigation items are present (from AuthenticatedHeader)
    await expect(page.getByRole('link', { name: 'Home' })).toBeVisible();
    await expect(page.getByRole('link', { name: /My Podcasts/i })).toBeVisible();
    await expect(page.getByRole('link', { name: /Create Podcast/i })).toBeVisible();
  });

  test('should navigate between dashboard pages', async ({ page }) => {
    // Navigate to My Podcasts
    await page.getByRole('link', { name: /My Podcasts/i }).click();
    await expect(page).toHaveURL('/dashboard/podcasts');

    // Navigate to Create Podcast
    await page.getByRole('link', { name: /Create Podcast/i }).click();
    await expect(page).toHaveURL('/dashboard/podcasts/new');

    // Navigate back to Dashboard (Home)
    await page.getByRole('link', { name: 'Home' }).click();
    await expect(page).toHaveURL('/dashboard');
  });

  test('should display navigation on all authenticated pages', async ({ page }) => {
    // Dashboard page - already there
    await expect(page.getByRole('link', { name: 'Home' })).toBeVisible();

    // Podcasts page
    await page.goto('/dashboard/podcasts');
    await expect(page.getByRole('link', { name: 'Home' })).toBeVisible();
  });

  test('should show user profile dropdown in header', async ({ page }) => {
    // User dropdown should exist in header
    const header = page.locator('header');
    await expect(header).toBeVisible();

    // User avatar/profile area should be visible - use more specific selector
    const userButton = page.getByRole('button', { name: /test/i }).first();
    await expect(userButton).toBeVisible();
  });

  test('should display logo link in header', async ({ page }) => {
    // Logo should be visible
    const header = page.locator('header');
    const logoLink = header.getByRole('link', { name: /podforger/i });
    await expect(logoLink).toBeVisible();
  });

  test('should display PodForger logo image in sidebar', async ({ page }) => {
    // The sidebar should have the PodForger logo image (not a headphones icon)
    const sidebar = page.getByTestId('sidebar');
    await expect(sidebar).toBeVisible();

    // Find the logo image within the sidebar
    const logoImage = sidebar.locator('img[alt="PodForger Logo"]');
    await expect(logoImage).toBeVisible();

    // Verify the logo image source is the correct PodForger logo
    const src = await logoImage.getAttribute('src');
    expect(src).toContain('default_podcast_logo');
  });

  test('should not display standalone "CREATE" label in sidebar', async ({ page }) => {
    // The sidebar should not have a standalone "CREATE" text label
    const sidebar = page.getByTestId('sidebar');
    await expect(sidebar).toBeVisible();

    // Check for any standalone "Create" text (case-insensitive)
    // This regex matches "Create" or "CREATE" as standalone text, not part of "Create Podcast"
    const standaloneCreateText = sidebar.getByText(/^Create$/i);

    // The standalone "CREATE" text should not exist
    await expect(standaloneCreateText).toHaveCount(0);

    // But "Create Podcast" link should still exist
    await expect(page.getByRole('link', { name: /Create Podcast/i })).toBeVisible();
  });
});
