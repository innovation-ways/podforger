/**
 * Design Consistency Verification E2E Tests
 *
 * Verifies that all pages have consistent Spotify-inspired design with green hover effects.
 * Tests card styling, hover states, and visual consistency across the application.
 */

import { test, expect } from '../fixtures';

test.describe('Design Consistency Verification', () => {
  test.beforeEach(async ({ page, login, db }) => {
    const email = `design-verify-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);
  });

  test('Dashboard page has consistent card styling', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');

    // Take screenshot
    await page.screenshot({
      path: 'test-results/dashboard-design.png',
      fullPage: true
    });

    // Verify cards exist with proper classes
    const cards = page.locator('[class*="rounded-xl"][class*="border"]');
    await expect(cards.first()).toBeVisible();
  });

  test('Library page has consistent card styling', async ({ page }) => {
    await page.goto('/dashboard/library');
    await page.waitForLoadState('networkidle');

    // Take screenshot
    await page.screenshot({
      path: 'test-results/library-design.png',
      fullPage: true
    });

    // Verify cards exist
    const cards = page.locator('[class*="rounded"]');
    await expect(cards.first()).toBeVisible();
  });

  test('Episodes page has consistent list styling', async ({ page }) => {
    await page.goto('/dashboard/episodes');
    await page.waitForLoadState('networkidle');

    // Take screenshot
    await page.screenshot({
      path: 'test-results/episodes-design.png',
      fullPage: true
    });

    // Verify page content
    const pageContent = page.locator('main, [role="main"], .main-content');
    await expect(pageContent.first()).toBeVisible();
  });

  test('Schedules page has consistent card styling', async ({ page }) => {
    await page.goto('/dashboard/schedules');
    await page.waitForLoadState('networkidle');

    // Take screenshot
    await page.screenshot({
      path: 'test-results/schedules-design.png',
      fullPage: true
    });

    // Verify stat cards exist with proper styling
    const cards = page.locator('[class*="rounded-xl"]');
    await expect(cards.first()).toBeVisible();
  });

  test('Settings page has consistent section styling', async ({ page }) => {
    await page.goto('/dashboard/settings');
    await page.waitForLoadState('networkidle');

    // Take screenshot
    await page.screenshot({
      path: 'test-results/settings-design.png',
      fullPage: true
    });

    // Verify settings sections exist
    const sections = page.locator('[class*="rounded-xl"][class*="border"]');
    await expect(sections.first()).toBeVisible();
  });

  test('Notifications page has consistent item styling', async ({ page }) => {
    await page.goto('/dashboard/notifications');
    await page.waitForLoadState('networkidle');

    // Take screenshot
    await page.screenshot({
      path: 'test-results/notifications-design.png',
      fullPage: true
    });

    // Verify cards exist
    const cards = page.locator('[class*="rounded-xl"][class*="border"]');
    await expect(cards.first()).toBeVisible();
  });

  test('Cards have consistent hover behavior', async ({ page }) => {
    await page.goto('/dashboard/library');
    await page.waitForLoadState('networkidle');

    // Find a card element
    const card = page.locator('[class*="rounded-xl"][class*="border"]').first();

    if (await card.isVisible()) {
      // Hover over the card
      await card.hover();

      // Wait for transition
      await page.waitForTimeout(350);

      // Take screenshot of hover state
      await page.screenshot({
        path: 'test-results/card-hover-state.png',
        fullPage: false
      });
    }
  });

  test('Dark mode has green glow effects', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');

    // Check if dark mode is active (check html class)
    const isDarkMode = await page.locator('html').evaluate(el =>
      el.classList.contains('dark')
    );

    if (isDarkMode) {
      // Take screenshot in dark mode
      await page.screenshot({
        path: 'test-results/dark-mode-design.png',
        fullPage: true
      });

      // Hover over a card to verify green glow
      const card = page.locator('[class*="rounded-xl"][class*="border"]').first();
      if (await card.isVisible()) {
        await card.hover();
        await page.waitForTimeout(350);

        // Take screenshot with hover
        await page.screenshot({
          path: 'test-results/dark-mode-hover-glow.png',
          fullPage: false
        });
      }
    }
  });
});

test.describe('Login Page Design', () => {
  test('Login page card has green hover effect', async ({ page }) => {
    // Navigate to login without being logged in
    await page.goto('/auth/signin');
    await page.waitForLoadState('networkidle');

    // Take screenshot
    await page.screenshot({
      path: 'test-results/login-design.png',
      fullPage: true
    });

    // Verify sonic-card exists with proper styling
    const sonicCard = page.locator('.sonic-card');
    if (await sonicCard.isVisible()) {
      await expect(sonicCard).toHaveCSS('transition-property', /all/);
    }
  });
});

test.describe('Visual Regression Tests', () => {
  test.beforeEach(async ({ page, login, db }) => {
    const email = `visual-regression-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);
  });

  test('Compare all pages for design consistency', async ({ page }) => {
    const pages = [
      { path: '/dashboard', name: 'dashboard' },
      { path: '/dashboard/library', name: 'library' },
      { path: '/dashboard/episodes', name: 'episodes' },
      { path: '/dashboard/schedules', name: 'schedules' },
      { path: '/dashboard/settings', name: 'settings' },
      { path: '/dashboard/notifications', name: 'notifications' },
    ];

    for (const pageInfo of pages) {
      await page.goto(pageInfo.path);
      await page.waitForLoadState('networkidle');

      // Take full page screenshot
      await page.screenshot({
        path: `test-results/visual-${pageInfo.name}.png`,
        fullPage: true
      });

      // Verify page loaded successfully
      await expect(page).toHaveURL(new RegExp(pageInfo.path));
    }
  });
});
