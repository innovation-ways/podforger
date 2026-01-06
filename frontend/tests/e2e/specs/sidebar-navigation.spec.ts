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
  test.beforeEach(async ({ page, login, db }) => {
    // Set desktop viewport
    await page.setViewportSize({ width: 1280, height: 720 });

    // Login using fixtures
    const email = `sidebar-nav-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to dashboard
    await page.goto('/dashboard');
    await expect(page).toHaveURL('/dashboard', { timeout: 10000 });
  });

  test('should display navigation items on authenticated pages', async ({ page }) => {
    // Verify sidebar navigation is visible (dashboard uses sidebar, not header)
    const sidebar = page.getByTestId('sidebar');
    await expect(sidebar).toBeVisible();

    // Verify navigation items are present in sidebar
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

  test('should show user profile dropdown in sidebar', async ({ page }) => {
    // User dropdown should exist in sidebar
    const sidebar = page.getByTestId('sidebar');
    await expect(sidebar).toBeVisible();

    // User profile link should be visible in sidebar (links to /dashboard/settings)
    // The user name is derived from email (username part before @)
    // Since we create users with random emails like "sidebar-nav-123456-abc@test.com",
    // the display name will be the email prefix
    const userProfileLink = sidebar.locator('a[href="/dashboard/settings"]');
    await expect(userProfileLink).toBeVisible();
  });

  test('should display logo link in sidebar', async ({ page }) => {
    // Logo should be visible in sidebar
    const sidebar = page.getByTestId('sidebar');
    const logoLink = sidebar.getByRole('link', { name: /podforger/i });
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
