import { test, expect } from '../fixtures';

test.describe('Episode Details Page', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user using fixture
    const email = `episode-detail-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);
  });

  test('can navigate to episode details page after login', async ({ page }) => {
    // Try to navigate to an episode details page
    // The actual episode may not exist, but we should at least be able to navigate
    // without getting redirected to login
    await page.goto('/podcasts/1/episodes/1');
    await page.waitForLoadState('networkidle');

    // Should still be on episode details page (not redirected to login)
    const currentUrl = page.url();
    expect(currentUrl).toContain('/episodes/');

    // Should not be on login page
    expect(currentUrl).not.toContain('/login');
  });

  test('episode details page shows content or error state', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');
    await page.waitForLoadState('networkidle');

    // Wait for page to render
    await page.waitForTimeout(1000);

    // The page should show some content (either episode details or loading/error state)
    // Check that the page has rendered something meaningful
    const body = page.locator('body');
    await expect(body).toBeVisible();

    // Page should not be blank - should have at least some navigation or content
    const hasContent = await page.evaluate(() => {
      return document.body.innerText.length > 20;
    });
    expect(hasContent).toBe(true);
  });
});
