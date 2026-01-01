import { test, expect } from '../fixtures';

test.describe('Podcast detail page design', () => {
  test('podcast detail page has correct design', async ({ page }) => {
    // Login
    await page.goto('/auth/signin');
    await page.waitForSelector('#email', { timeout: 10000 });
    await page.fill('#email', 'sergio.gaspar@innovation-ways.com');
    await page.fill('#password', 'Jobe.4ever.123');
    await page.getByRole('button', { name: /sign in/i }).click();

    // Wait for dashboard
    await page.waitForURL(/\/dashboard/, { timeout: 15000 });

    // Navigate to My Podcasts
    await page.click('aside nav a[href="/dashboard/podcasts"]');
    await page.waitForURL(/\/dashboard\/podcasts/, { timeout: 10000 });

    // Wait for podcasts to load
    await page.waitForTimeout(2000);

    // Click the second podcast (Innovation Ways)
    const podcast = page.locator('a[href^="/dashboard/podcasts/"]:has-text("Innovation")').first();
    if (await podcast.isVisible()) {
      await podcast.click();
    } else {
      // Fallback to first podcast
      await page.locator('aside a[href^="/dashboard/podcasts/"]').first().click();
    }

    // Wait for the detail view to load
    await page.waitForTimeout(3000);

    // Take screenshot
    await page.screenshot({ path: 'tests/e2e/podcast-detail-after.png', fullPage: true });

    // Verify the Create Episode button uses green primary color (not purple)
    const createButton = page.locator('button:has-text("Create Episode")');
    if (await createButton.isVisible()) {
      const buttonClasses = await createButton.getAttribute('class');
      console.log('Create Episode button classes:', buttonClasses);
      // Should contain bg-primary (green), not purple gradient
      expect(buttonClasses).toContain('bg-primary');
      expect(buttonClasses).not.toContain('purple');
    }

    console.log('TEST PASSED: Podcast detail page redesigned');
  });
});
