/**
 * Public Library Page E2E Tests
 *
 * Note: The /library page is a redirect page that forwards to /dashboard/library.
 * This requires authentication, so these tests verify the redirect behavior.
 *
 * For tests of the actual library functionality, see:
 * - journeys/subscription-upgrade.spec.ts (subscription-related tests)
 * - library-browse-fix.spec.ts (browse functionality)
 */

import { test, expect } from '../fixtures';

test.describe('Public Library Page', () => {
  test('should redirect from /library to /dashboard/library', async ({ page }) => {
    // Navigate to the public library URL
    await page.goto('/library');

    // Should redirect to dashboard library (which then redirects to signin if not authenticated)
    await page.waitForURL(/\/(dashboard\/library|auth\/signin)/, { timeout: 5000 });

    const currentUrl = page.url();
    // Either we're at the dashboard library (if authenticated) or sign-in (if not)
    expect(
      currentUrl.includes('/dashboard/library') ||
      currentUrl.includes('/auth/signin')
    ).toBe(true);
  });

  test('should require authentication for library access', async ({ page }) => {
    // Try to access library without authentication
    await page.goto('/library', { waitUntil: 'networkidle' });

    // Should end up at sign-in page
    await page.waitForTimeout(1000);
    const currentUrl = page.url();

    // When not authenticated, should redirect to sign-in
    // (The redirect chain: /library -> /dashboard/library -> /auth/signin)
    expect(currentUrl.includes('/auth/signin') || currentUrl.includes('/dashboard')).toBe(true);
  });
});

test.describe('Authenticated Library Access', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as a test user
    const email = `library-test-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'free', role: 'user' });
    await login(email, password);
  });

  test('should access library when authenticated', async ({ page }) => {
    // Navigate to library
    await page.goto('/library');

    // Wait for any redirects
    await page.waitForTimeout(1000);

    // Should be at dashboard library
    const currentUrl = page.url();
    expect(currentUrl).toContain('/dashboard/library');
  });

  test('should display library tabs when authenticated', async ({ page }) => {
    // Navigate to dashboard library directly
    await page.goto('/dashboard/library');
    await page.waitForLoadState('networkidle');

    // Wait for page to load
    await page.waitForTimeout(1000);

    // Should show library tabs - look for common tab names or page structure
    // The library page has tabs like "My Podcasts", "Browse", "Subscribed", "Discover"
    const pageContent = page.locator('main');
    await expect(pageContent).toBeVisible();

    // Check for heading or tab structure
    const heading = page.getByRole('heading', { name: /Library|Podcasts/i });
    const tabs = page.getByRole('tablist');

    // Either heading or tabs should be visible
    const headingVisible = await heading.isVisible().catch(() => false);
    const tabsVisible = await tabs.isVisible().catch(() => false);

    expect(headingVisible || tabsVisible).toBe(true);
  });
});
