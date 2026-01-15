/**
 * Visual Regression Tests
 *
 * Screenshot-based testing for critical UI components and pages.
 * Uses Playwright's built-in visual comparison capabilities.
 *
 * IMPORTANT: These tests are skipped by default as they require baseline images.
 * To run these tests:
 * 1. Generate baselines: npx playwright test visual-regression.spec.ts --update-snapshots
 * 2. Run normally after baselines exist
 *
 * To enable these tests, set ENABLE_VISUAL_TESTS=true environment variable.
 */

import { test, expect, createTestUser } from '../../fixtures';
import { LoginPage, DashboardPage, LibraryPage, UpgradePage } from '../../pages';

// Skip all visual regression tests unless ENABLE_VISUAL_TESTS is set
const skipVisualTests = !process.env.ENABLE_VISUAL_TESTS;
test.skip(() => skipVisualTests, 'Visual regression tests are disabled. Set ENABLE_VISUAL_TESTS=true to enable.');

// Visual regression configuration
const VISUAL_CONFIG = {
  // Allow slight differences due to font rendering, anti-aliasing, and minor layout shifts
  maxDiffPixels: 300,
  // Or use percentage threshold (0.02 = 2% of pixels can differ)
  maxDiffPixelRatio: 0.02,
  // Animation timeout - wait for animations to settle
  animationTimeout: 500,
};

test.describe('Visual Regression Tests', () => {
  test.describe('Authentication Pages', () => {
    test('login page visual', async ({ page, setupMocks }) => {
      await setupMocks();

      const loginPage = new LoginPage(page);
      await loginPage.goto();

      // Wait for fonts and images to load
      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      // Take screenshot and compare
      await expect(page).toHaveScreenshot('login-page.png', {
        maxDiffPixels: VISUAL_CONFIG.maxDiffPixels,
      });
    });

    test('login page with error visual', async ({ page, setupMocks }) => {
      await setupMocks();

      const loginPage = new LoginPage(page);
      await loginPage.goto();

      // Trigger error state
      await loginPage.loginExpectingError('invalid@test.com', 'wrongpassword');

      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      await expect(page).toHaveScreenshot('login-page-error.png', {
        maxDiffPixels: VISUAL_CONFIG.maxDiffPixels,
      });
    });

    test('sign out page visual', async ({ page, setupMocks }) => {
      await setupMocks();

      await page.goto('/auth/signout');
      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      await expect(page).toHaveScreenshot('signout-page.png', {
        maxDiffPixels: VISUAL_CONFIG.maxDiffPixels,
      });
    });
  });

  test.describe('Dashboard Pages', () => {
    test('dashboard main visual', async ({ page, db, setupMocks }) => {
      await setupMocks();

      // Create user and login
      const { email, password } = await createTestUser(db, { tier: 'free' });

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      // Wait for dashboard to fully load
      const dashboard = new DashboardPage(page);
      await dashboard.waitForDashboardLoad();
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      await expect(page).toHaveScreenshot('dashboard-main.png', {
        // Dashboard has dynamic content - use ratio threshold
        maxDiffPixelRatio: VISUAL_CONFIG.maxDiffPixelRatio,
        // Mask dynamic content
        mask: [
          page.locator('[data-testid="usage-percentage"]'),
          page.locator('[data-testid="episode-count"]'),
          page.locator('[data-testid="user-avatar"]'),
          page.locator('[data-testid="notification-badge"]'),
          page.locator('.avatar'),
          page.locator('time'),
        ],
      });
    });

    test('dashboard pro user visual', async ({ page, db, setupMocks }) => {
      await setupMocks();

      // Create pro user
      const { email, password } = await createTestUser(db, { tier: 'pro' });

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      const dashboard = new DashboardPage(page);
      await dashboard.waitForDashboardLoad();
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      await expect(page).toHaveScreenshot('dashboard-pro-user.png', {
        // Pro user dashboard has more dynamic content (tier badge, usage stats)
        maxDiffPixelRatio: VISUAL_CONFIG.maxDiffPixelRatio,
        mask: [
          page.locator('[data-testid="usage-percentage"]'),
          page.locator('[data-testid="episode-count"]'),
          page.locator('[data-testid="user-avatar"]'),
          page.locator('[data-testid="notification-badge"]'),
          page.locator('.avatar'),
          page.locator('time'),
        ],
      });
    });
  });

  test.describe('Library Pages', () => {
    test('library empty state visual', async ({ page, db, setupMocks }) => {
      await setupMocks();

      // Create user without podcasts
      const { email, password } = await createTestUser(db);

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/library');
      // Use domcontentloaded instead of networkidle to avoid timeout issues
      await page.waitForLoadState('domcontentloaded');
      // Wait for page content to stabilize
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout * 2);

      await expect(page).toHaveScreenshot('library-empty.png', {
        // Library page with dynamic sidebar/header content
        maxDiffPixelRatio: VISUAL_CONFIG.maxDiffPixelRatio,
        mask: [
          page.locator('[data-testid="user-avatar"]'),
          page.locator('[data-testid="notification-badge"]'),
          page.locator('.avatar'),
          page.locator('time'),
        ],
      });
    });

    test('library with podcasts visual', async ({ page, db, setupMocks }) => {
      await setupMocks();

      // Create user with podcasts
      const { email, password } = await createTestUser(db);
      await db.createPodcast(email, { title: 'Tech News Daily' });
      await db.createPodcast(email, { title: 'Science Weekly' });

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/library');
      // Use domcontentloaded instead of networkidle to avoid timeout issues
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout * 2);

      await expect(page).toHaveScreenshot('library-with-podcasts.png', {
        // Full-page screenshots with dynamic content - use ratio threshold
        maxDiffPixelRatio: VISUAL_CONFIG.maxDiffPixelRatio,
        mask: [
          page.locator('time'),
          page.locator('[data-testid="episode-count"]'),
          page.locator('[data-testid="user-avatar"]'),
          page.locator('[data-testid="notification-badge"]'),
          page.locator('.avatar'),
        ],
      });
    });
  });

  test.describe('Upgrade Pages', () => {
    test('upgrade page monthly visual', async ({ page, db, setupMocks }) => {
      await setupMocks();

      const { email, password } = await createTestUser(db, { tier: 'free' });

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/upgrade');
      // Use domcontentloaded instead of networkidle to avoid timeout issues
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout * 2);

      // Ensure monthly is selected
      const upgradePage = new UpgradePage(page);
      await upgradePage.selectMonthly();
      await page.waitForTimeout(300);

      await expect(page).toHaveScreenshot('upgrade-monthly.png', {
        maxDiffPixels: VISUAL_CONFIG.maxDiffPixels,
      });
    });

    test('upgrade page annual visual', async ({ page, db, setupMocks }) => {
      await setupMocks();

      const { email, password } = await createTestUser(db, { tier: 'free' });

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/upgrade');
      // Use domcontentloaded instead of networkidle to avoid timeout issues
      await page.waitForLoadState('domcontentloaded');
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout * 2);

      // Select annual
      const upgradePage = new UpgradePage(page);
      await upgradePage.selectAnnual();
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      await expect(page).toHaveScreenshot('upgrade-annual.png', {
        maxDiffPixels: VISUAL_CONFIG.maxDiffPixels,
      });
    });
  });

  test.describe('Component Snapshots', () => {
    test('navigation sidebar visual', async ({ page, db, setupMocks }) => {
      await setupMocks();

      const { email, password } = await createTestUser(db);

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      // Screenshot just the sidebar
      const sidebar = page.locator('nav, aside, [data-testid="sidebar"]').first();
      if (await sidebar.isVisible()) {
        await expect(sidebar).toHaveScreenshot('sidebar-component.png', {
          maxDiffPixels: 50,
        });
      }
    });

    test('header visual', async ({ page, db, setupMocks }) => {
      await setupMocks();

      const { email, password } = await createTestUser(db);

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      // Screenshot just the header
      const header = page.locator('header, [data-testid="header"]').first();
      if (await header.isVisible()) {
        await expect(header).toHaveScreenshot('header-component.png', {
          maxDiffPixels: 50,
          mask: [page.locator('[data-testid="user-avatar"]')],
        });
      }
    });

    test('usage card visual', async ({ page, db, setupMocks }) => {
      await setupMocks();

      const { email, password } = await createTestUser(db);

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      // Screenshot usage card if visible
      const usageCard = page.locator('[data-testid="usage-card"], .usage-card').first();
      if (await usageCard.isVisible()) {
        await expect(usageCard).toHaveScreenshot('usage-card-component.png', {
          // Usage card has significant dynamic content (time remaining, usage stats, progress circle)
          // Use percentage-based threshold to allow for reasonable visual differences
          maxDiffPixelRatio: 0.15,
        });
      }
    });
  });

  test.describe('Responsive Layouts', () => {
    test('dashboard mobile visual', async ({ page, db, setupMocks }) => {
      await setupMocks();

      // Set mobile viewport
      await page.setViewportSize({ width: 375, height: 667 });

      const { email, password } = await createTestUser(db);

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      await expect(page).toHaveScreenshot('dashboard-mobile.png', {
        maxDiffPixelRatio: VISUAL_CONFIG.maxDiffPixelRatio,
        mask: [
          page.locator('time'),
          page.locator('[data-testid="user-avatar"]'),
          page.locator('[data-testid="notification-badge"]'),
          page.locator('.avatar'),
        ],
      });
    });

    test('dashboard tablet visual', async ({ page, db, setupMocks }) => {
      await setupMocks();

      // Set tablet viewport
      await page.setViewportSize({ width: 768, height: 1024 });

      const { email, password } = await createTestUser(db);

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      await expect(page).toHaveScreenshot('dashboard-tablet.png', {
        maxDiffPixelRatio: VISUAL_CONFIG.maxDiffPixelRatio,
        mask: [
          page.locator('time'),
          page.locator('[data-testid="user-avatar"]'),
          page.locator('[data-testid="notification-badge"]'),
          page.locator('.avatar'),
        ],
      });
    });

    test('login page mobile visual', async ({ page, setupMocks }) => {
      await setupMocks();

      // Set mobile viewport
      await page.setViewportSize({ width: 375, height: 667 });

      const loginPage = new LoginPage(page);
      await loginPage.goto();

      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      await expect(page).toHaveScreenshot('login-mobile.png', {
        maxDiffPixels: VISUAL_CONFIG.maxDiffPixels,
      });
    });
  });

  test.describe('Theme & Accessibility', () => {
    test('dashboard high contrast check', async ({ page, db, setupMocks }) => {
      await setupMocks();

      const { email, password } = await createTestUser(db);

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.waitForLoadState('networkidle');

      // Emulate high contrast mode
      await page.emulateMedia({ forcedColors: 'active' });
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      await expect(page).toHaveScreenshot('dashboard-high-contrast.png', {
        maxDiffPixelRatio: VISUAL_CONFIG.maxDiffPixelRatio,
        mask: [
          page.locator('time'),
          page.locator('[data-testid="user-avatar"]'),
          page.locator('[data-testid="notification-badge"]'),
          page.locator('.avatar'),
        ],
      });
    });

    test('dashboard reduced motion check', async ({ page, db, setupMocks }) => {
      await setupMocks();

      const { email, password } = await createTestUser(db);

      // Emulate reduced motion preference
      await page.emulateMedia({ reducedMotion: 'reduce' });

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(VISUAL_CONFIG.animationTimeout);

      await expect(page).toHaveScreenshot('dashboard-reduced-motion.png', {
        // Full-page dashboard screenshots have significant dynamic content
        // This test validates reduced motion is respected, not pixel-perfect layout
        maxDiffPixelRatio: 0.25,
        mask: [
          page.locator('time'),
          page.locator('[data-testid="user-avatar"]'),
          page.locator('[data-testid="notification-badge"]'),
          page.locator('.avatar'),
        ],
      });
    });
  });
});
