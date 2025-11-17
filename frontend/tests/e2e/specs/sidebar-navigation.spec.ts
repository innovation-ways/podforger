import { test, expect } from '../fixtures';

/**
 * Sidebar Navigation E2E Tests (TDD RED Phase)
 *
 * Tests sidebar navigation functionality on authenticated pages following
 * DD-F002 specification (lines 1106-1210).
 *
 * Test Coverage:
 * 1. Sidebar visibility on authenticated pages
 * 2. Active route highlighting
 * 3. Navigation between authenticated pages
 * 4. Sidebar collapse/expand functionality
 * 5. Mobile responsive behavior (<1024px)
 */

test.describe('Sidebar Navigation', () => {
  /**
   * Setup: Create authenticated session for all tests
   * Sidebar only appears on authenticated pages
   */
  test.beforeEach(async ({ page, context }) => {
    // Mock authenticated session
    await context.addCookies([
      {
        name: 'access_token',
        value: 'mock-jwt-token',
        domain: 'localhost',
        path: '/',
      },
    ]);

    // Start on dashboard page (authenticated route)
    await page.goto('/dashboard');
  });

  test('should display sidebar with all navigation items on authenticated pages', async ({ page }) => {
    // Verify sidebar is visible and has correct testid
    const sidebar = page.locator('[data-testid="sidebar"]');
    await expect(sidebar).toBeVisible();

    // Verify all navigation items are present (DD-F002 lines 1126-1147)
    const navItems = [
      { name: /Dashboard/i, href: '/dashboard' },
      { name: /My Podcasts/i, href: '/podcasts' },
      { name: /Create Podcast/i, href: '/podcasts/new' },
      { name: /Settings/i, href: '/settings' },
    ];

    for (const item of navItems) {
      const link = sidebar.getByRole('link', { name: item.name });
      await expect(link).toBeVisible();
      await expect(link).toHaveAttribute('href', item.href);
    }

    // Verify all icons are present and visible
    // Icons should have w-5 h-5 classes and shrink-0
    const icons = sidebar.locator('svg.w-5.h-5.shrink-0');
    await expect(icons).toHaveCount(4); // One icon per nav item
  });

  test('should highlight active navigation item with aria-current and background color', async ({ page }) => {
    const sidebar = page.locator('[data-testid="sidebar"]');

    // Test 1: Dashboard should be active initially
    const dashboardLink = sidebar.getByRole('link', { name: /Dashboard/i });
    await expect(dashboardLink).toHaveAttribute('aria-current', 'page');
    await expect(dashboardLink).toHaveClass(/bg-purple-100/); // Active state class (DD-F002 line 1186)
    await expect(dashboardLink).toHaveClass(/text-purple-600/);

    // Test 2: Navigate to My Podcasts
    await sidebar.getByRole('link', { name: /My Podcasts/i }).click();
    await expect(page).toHaveURL('/podcasts');

    // My Podcasts should now be active
    const podcastsLink = sidebar.getByRole('link', { name: /My Podcasts/i });
    await expect(podcastsLink).toHaveAttribute('aria-current', 'page');
    await expect(podcastsLink).toHaveClass(/bg-purple-100/);

    // Dashboard should no longer be active
    const dashboardLinkAfter = sidebar.getByRole('link', { name: /Dashboard/i });
    await expect(dashboardLinkAfter).not.toHaveAttribute('aria-current', 'page');
    await expect(dashboardLinkAfter).toHaveClass(/hover:bg-gray-100/); // Inactive state

    // Test 3: Navigate to Settings
    await sidebar.getByRole('link', { name: /Settings/i }).click();
    await expect(page).toHaveURL('/settings');

    const settingsLink = sidebar.getByRole('link', { name: /Settings/i });
    await expect(settingsLink).toHaveAttribute('aria-current', 'page');
    await expect(settingsLink).toHaveClass(/bg-purple-100/);
  });

  test('should navigate between dashboard, podcasts, and settings pages', async ({ page }) => {
    const sidebar = page.locator('[data-testid="sidebar"]');

    // Test navigation flow: Dashboard → Podcasts → Settings → Dashboard

    // 1. Navigate to My Podcasts
    await sidebar.getByRole('link', { name: /My Podcasts/i }).click();
    await expect(page).toHaveURL('/podcasts');
    await expect(page.locator('h1')).toContainText(/My Podcasts|Podcasts/i);

    // 2. Navigate to Create Podcast
    await sidebar.getByRole('link', { name: /Create Podcast/i }).click();
    await expect(page).toHaveURL('/podcasts/new');
    await expect(page.locator('h1')).toContainText(/Create|New Podcast/i);

    // 3. Navigate to Settings
    await sidebar.getByRole('link', { name: /Settings/i }).click();
    await expect(page).toHaveURL('/settings');
    await expect(page.locator('h1')).toContainText(/Settings/i);

    // 4. Navigate back to Dashboard
    await sidebar.getByRole('link', { name: /Dashboard/i }).click();
    await expect(page).toHaveURL('/dashboard');
    await expect(page.locator('h1')).toContainText(/Dashboard|Hello/i);

    // Verify smooth navigation (no page refreshes, SPA behavior)
    // All navigations should complete within 500ms (fast client-side routing)
    const startTime = Date.now();
    await sidebar.getByRole('link', { name: /My Podcasts/i }).click();
    await expect(page).toHaveURL('/podcasts');
    const navigationTime = Date.now() - startTime;
    expect(navigationTime).toBeLessThan(500); // Fast SPA navigation
  });

  test('should collapse and expand sidebar when clicking toggle button', async ({ page }) => {
    const sidebar = page.locator('[data-testid="sidebar"]');

    // Desktop viewport (1024px+) - sidebar should be visible and expanded
    await page.setViewportSize({ width: 1280, height: 720 });

    // Verify initial state: expanded (w-64)
    await expect(sidebar).toHaveClass(/w-64/);

    // Verify toggle button exists
    const toggleButton = sidebar.locator('button[aria-label*="Collapse sidebar"]');
    await expect(toggleButton).toBeVisible();

    // Verify labels are visible when expanded
    const dashboardLabel = sidebar.locator('span.text-sm.font-medium', { hasText: /Dashboard/i });
    await expect(dashboardLabel).toBeVisible();

    // Click to collapse
    await toggleButton.click();

    // Verify collapsed state (w-16)
    await expect(sidebar).toHaveClass(/w-16/);

    // Verify toggle button changes to "Expand sidebar"
    const expandButton = sidebar.locator('button[aria-label*="Expand sidebar"]');
    await expect(expandButton).toBeVisible();

    // Verify labels are hidden when collapsed
    await expect(dashboardLabel).not.toBeVisible();

    // Verify icons remain visible when collapsed
    const icons = sidebar.locator('svg.w-5.h-5.shrink-0');
    await expect(icons.first()).toBeVisible();

    // Click to expand again
    await expandButton.click();

    // Verify expanded state restored
    await expect(sidebar).toHaveClass(/w-64/);
    await expect(dashboardLabel).toBeVisible();
  });

  test('should be responsive on mobile viewport (<1024px)', async ({ page }) => {
    const sidebar = page.locator('[data-testid="sidebar"]');

    // Mobile viewport (< 1024px)
    await page.setViewportSize({ width: 375, height: 667 }); // iPhone SE size

    // On mobile, sidebar should be hidden by default or overlay
    // According to DD-F002 line 1210: "Hidden by default, toggle with hamburger menu"

    // Option 1: Sidebar has display: none or is off-screen
    const isVisible = await sidebar.isVisible();

    if (isVisible) {
      // If visible on mobile, it should be collapsed (icon-only)
      await expect(sidebar).toHaveClass(/w-16/);

      // Labels should be hidden on mobile
      const labels = sidebar.locator('span.text-sm.font-medium');
      const labelCount = await labels.count();

      for (let i = 0; i < labelCount; i++) {
        await expect(labels.nth(i)).not.toBeVisible();
      }
    } else {
      // Sidebar is hidden - verify there's a mobile menu toggle
      // Mobile menu should be accessible via hamburger button in header
      const mobileMenuToggle = page.locator('button[aria-label*="menu" i]');
      await expect(mobileMenuToggle).toBeVisible();
    }

    // Icons should always be visible (shrink-0 prevents hiding)
    if (isVisible) {
      const icons = sidebar.locator('svg.w-5.h-5.shrink-0');
      await expect(icons.first()).toBeVisible();
    }

    // Test tablet viewport (768px)
    await page.setViewportSize({ width: 768, height: 1024 });

    // Sidebar behavior at tablet size
    const sidebarAtTablet = page.locator('[data-testid="sidebar"]');
    const isVisibleAtTablet = await sidebarAtTablet.isVisible();

    if (isVisibleAtTablet) {
      // If visible on tablet, should be appropriately sized
      const hasClass = await sidebarAtTablet.evaluate((el) =>
        el.className.includes('w-16') || el.className.includes('w-64')
      );
      expect(hasClass).toBeTruthy();
    }
  });

  test('should maintain keyboard navigation accessibility', async ({ page }) => {
    const sidebar = page.locator('[data-testid="sidebar"]');

    // Tab through all navigation links
    await page.keyboard.press('Tab'); // First focusable element

    // Find all links in sidebar
    const links = sidebar.getByRole('link');
    const linkCount = await links.count();

    // Each link should be keyboard navigable
    for (let i = 0; i < linkCount; i++) {
      const link = links.nth(i);

      // Focus the link with Tab
      await link.focus();

      // Verify link is focused
      await expect(link).toBeFocused();

      // Press Enter to navigate
      if (i === 0) {
        await link.press('Enter');
        const href = await link.getAttribute('href');
        await expect(page).toHaveURL(href || '/dashboard');
        break; // Test first link navigation, then exit
      }
    }

    // Verify toggle button is keyboard accessible
    const toggleButton = sidebar.locator('button[aria-label*="sidebar" i]').first();
    await toggleButton.focus();
    await expect(toggleButton).toBeFocused();

    // Press Enter to toggle
    await toggleButton.press('Enter');

    // Verify collapse/expand works with keyboard
    await expect(sidebar).toHaveClass(/w-16/); // Should be collapsed
  });

  test('should display sidebar on all authenticated pages (dashboard, podcasts, settings)', async ({ page }) => {
    // Test sidebar presence on each authenticated route

    // 1. Dashboard page
    await page.goto('/dashboard');
    let sidebar = page.locator('[data-testid="sidebar"]');
    await expect(sidebar).toBeVisible();

    // 2. Podcasts page
    await page.goto('/podcasts');
    sidebar = page.locator('[data-testid="sidebar"]');
    await expect(sidebar).toBeVisible();

    // 3. Create Podcast page
    await page.goto('/podcasts/new');
    sidebar = page.locator('[data-testid="sidebar"]');
    await expect(sidebar).toBeVisible();

    // 4. Settings page
    await page.goto('/settings');
    sidebar = page.locator('[data-testid="sidebar"]');
    await expect(sidebar).toBeVisible();

    // Verify sidebar maintains consistent position across pages
    // Sidebar should be fixed left position
    const sidebarOnSettings = page.locator('[data-testid="sidebar"]');
    await expect(sidebarOnSettings).toHaveClass(/fixed/);
    await expect(sidebarOnSettings).toHaveClass(/left-0/);

    // Verify it's below header (top-16 = 64px header height)
    await expect(sidebarOnSettings).toHaveClass(/top-16/);
  });

  test('should apply dark mode styling when system theme is dark', async ({ page }) => {
    // Set system preference to dark mode
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.reload();

    const sidebar = page.locator('[data-testid="sidebar"]');

    // Verify dark mode classes are applied
    await expect(sidebar).toHaveClass(/dark:bg-gray-900/);
    await expect(sidebar).toHaveClass(/dark:border-gray-800/);

    // Active link should have dark mode purple color
    const dashboardLink = sidebar.getByRole('link', { name: /Dashboard/i });
    await expect(dashboardLink).toHaveClass(/dark:bg-purple-900\/30/);
    await expect(dashboardLink).toHaveClass(/dark:text-purple-400/);

    // Inactive links should have dark hover state
    const podcastsLink = sidebar.getByRole('link', { name: /My Podcasts/i });
    await expect(podcastsLink).toHaveClass(/dark:hover:bg-gray-800/);
  });
});
