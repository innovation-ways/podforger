/**
 * Test to verify the Browse tab error fix in Library page.
 * Issue: "Cannot read properties of undefined (reading 'forEach')"
 * at episode.podcast.content_areas.forEach
 */
import { test, expect } from '../fixtures';

test.describe('Library Browse Tab Fix', () => {
  test.beforeEach(async ({ page, login, db }) => {
    const email = `library-browse-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);
  });

  test('should not throw error when navigating to Browse tab', async ({ page }) => {
    // Capture any page errors
    const errors: string[] = [];
    page.on('pageerror', (error) => {
      errors.push(error.message);
    });

    // Navigate to Library Browse tab
    await page.goto('/dashboard/library?tab=browse');
    await page.waitForLoadState('networkidle');

    // Wait for React to render
    await page.waitForTimeout(3000);

    // Take screenshot for debugging
    await page.screenshot({ path: 'test-results/library-browse-test.png', fullPage: true });

    // Check that the Browse tab content is visible (not an error page)
    const pageContent = await page.content();

    // Should NOT contain runtime error
    expect(pageContent).not.toContain('Cannot read properties of undefined');
    expect(pageContent).not.toContain('TypeError');

    // Should not have captured any page errors about undefined properties
    const relevantErrors = errors.filter(e =>
      e.includes('Cannot read properties of undefined') ||
      e.includes('forEach')
    );
    expect(relevantErrors).toHaveLength(0);

    // The tab should be visible and active
    const browseTab = page.locator('[data-state="active"]').filter({ hasText: 'Browse' });
    await expect(browseTab).toBeVisible();
  });

  test('should display episodes grid or empty state without errors', async ({ page }) => {
    // Navigate to Library Browse tab
    await page.goto('/dashboard/library?tab=browse');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(3000);

    // Should see either episodes grid OR empty state, not an error
    const hasEpisodes = await page.locator('[class*="grid"]').first().isVisible();
    const hasEmptyState = await page.locator('text=No episodes found').isVisible();
    const hasLoadingState = await page.locator('text=Loading episodes').isVisible();

    // At least one of these states should be true
    expect(hasEpisodes || hasEmptyState || hasLoadingState).toBeTruthy();
  });
});
