import { test, expect, createTestUser } from '../fixtures';

// Desktop-only sidebar tests - skip on mobile viewports
test.describe('Authenticated Sidebar Navigation', () => {
  test.beforeEach(async ({ page, db, setupMocks }, testInfo) => {
    // Skip on mobile projects - sidebar is hidden behind hamburger menu
    if (testInfo.project.name === 'Mobile Chrome' || testInfo.project.name === 'Mobile Safari') {
      test.skip();
    }

    await setupMocks();

    // Create and login as test user
    const { email, password } = await createTestUser(db);
    await page.goto('/auth/signin');
    await page.locator('#email').fill(email);
    await page.locator('#password').fill(password);
    await Promise.all([
      page.waitForURL(/dashboard/, { timeout: 15000 }),
      page.getByRole('button', { name: /sign in/i }).click(),
    ]);
  });

  test('should display sidebar with navigation links', async ({ page }) => {
    // Verify main navigation links are visible in the page (sidebar or navigation)
    await expect(page.getByRole('link', { name: /home/i }).first()).toBeVisible();
    await expect(page.getByRole('link', { name: /my podcasts/i }).first()).toBeVisible();
  });

  test('should navigate to My Podcasts page', async ({ page }) => {
    // Navigate to My Podcasts
    await page.getByRole('link', { name: /my podcasts/i }).first().click();
    await expect(page).toHaveURL(/\/dashboard\/podcasts/);
  });

  test('should navigate to Schedules page', async ({ page }) => {
    // Navigate to Schedules
    await page.getByRole('link', { name: /schedules/i }).first().click();
    await expect(page).toHaveURL(/\/dashboard\/schedules/);
  });

  test('should navigate to home from sidebar', async ({ page }) => {
    // Navigate away first
    await page.goto('/dashboard/podcasts');
    await expect(page).toHaveURL(/\/dashboard\/podcasts/);

    // Navigate back to Home
    await page.getByRole('link', { name: /home/i }).first().click();
    await expect(page).toHaveURL(/\/dashboard$/);
  });

  test('should display sidebar with brand logo', async ({ page }) => {
    // PodForger logo or brand should be visible
    await expect(page.getByText(/PodForger/i).first()).toBeVisible();
  });
});
