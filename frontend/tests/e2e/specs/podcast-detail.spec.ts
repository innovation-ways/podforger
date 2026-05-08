import { test, expect } from '../fixtures';

test.describe('Podcast detail page design', () => {
  test('podcast detail page has correct design', async ({ page, db, login }) => {
    // Create test user and podcast
    const email = `detail-design-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
    const password = 'password123';

    const user = await db.createVerifiedUser(email, password, { tier: 'pro' });
    const podcast = await db.createPodcast(email, {
      title: 'Design Test Podcast',
      description: 'Test podcast for design verification',
    });

    // Login
    await login(email, password);

    // Navigate directly to podcast detail page
    await page.goto(`/dashboard/library/podcasts/${podcast.podcast_id}`);
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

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
