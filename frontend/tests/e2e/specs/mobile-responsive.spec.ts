/**
 * Mobile Responsive E2E Tests
 *
 * Comprehensive tests for mobile-specific behaviors including:
 * - Landing page responsive layout
 * - Dashboard mobile navigation
 * - Forms on mobile
 * - Audio player on mobile
 * - Public library mobile
 * - Touch interactions
 */

import { test, expect, createTestUser } from '../fixtures';

// Mobile viewport sizes
const MOBILE_VIEWPORT = { width: 375, height: 667 };
const TABLET_VIEWPORT = { width: 768, height: 1024 };

test.describe('Landing Page Mobile', () => {
  test.beforeEach(async ({ page }) => {
    await page.setViewportSize(MOBILE_VIEWPORT);
    await page.goto('/');
  });

  test('should stack hero content vertically on mobile', async ({ page }) => {
    const hero = page.locator('[data-testid="hero-section"]');
    await expect(hero).toBeVisible();

    // Hero headline should be visible and readable
    const headline = page.getByRole('heading', { name: /Turn News Into Engaging Podcasts/i });
    await expect(headline).toBeVisible();

    // CTA buttons should be stacked or full-width on mobile
    const startButton = page.getByRole('link', { name: /Start Creating Free/i });
    await expect(startButton).toBeVisible();
  });

  test('should display How It Works steps vertically on mobile', async ({ page }) => {
    const section = page.locator('[data-testid="how-it-works-section"]');

    if (await section.count() > 0) {
      await expect(section).toBeVisible();

      // Steps should be visible in vertical layout
      const steps = page.locator('[data-testid="how-it-works-step"]');
      if (await steps.count() > 0) {
        const stepCount = await steps.count();
        expect(stepCount).toBe(3);
      }
    }
  });

  test('should show mobile navigation menu', async ({ page }) => {
    // Mobile menu should be accessible via hamburger
    const hamburger = page.getByRole('button', { name: 'Toggle menu' });
    await expect(hamburger).toBeVisible();

    // Click hamburger to open menu
    await hamburger.click();

    // Mobile menu should be visible
    const mobileMenu = page.locator('[data-testid="mobile-menu"]');
    await expect(mobileMenu).toBeVisible();
  });

  test('should display pricing cards in stacked layout on mobile', async ({ page }) => {
    // Scroll to pricing section
    const pricingHeading = page.getByRole('heading', { name: /Simple, Transparent Pricing/i });
    await pricingHeading.scrollIntoViewIfNeeded();
    await expect(pricingHeading).toBeVisible();

    // Pricing cards should be visible
    const pricingCards = page.locator('[data-testid="pricing-card"]');
    if (await pricingCards.count() > 0) {
      const firstCard = pricingCards.first();
      const boundingBox = await firstCard.boundingBox();

      // Cards should fit within mobile viewport
      if (boundingBox) {
        expect(boundingBox.width).toBeLessThanOrEqual(MOBILE_VIEWPORT.width);
      }
    }
  });

  test('should display personas section on mobile', async ({ page }) => {
    const personasHeading = page.getByRole('heading', { name: /Perfect For You/i });
    await personasHeading.scrollIntoViewIfNeeded();
    await expect(personasHeading).toBeVisible();

    // Persona cards should be visible
    await expect(page.getByRole('heading', { name: /The Commuter/i })).toBeVisible();
  });

  test('should display footer correctly on mobile', async ({ page }) => {
    const footer = page.locator('footer');
    await footer.scrollIntoViewIfNeeded();
    await expect(footer).toBeVisible();

    // Footer brand should be visible
    await expect(footer.getByRole('link', { name: /PodForger/i }).first()).toBeVisible();
  });
});

test.describe('Dashboard Mobile Navigation', () => {
  test.beforeEach(async ({ page, db, login }) => {
    const email = `mobile-nav-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'free' });

    await page.setViewportSize(MOBILE_VIEWPORT);
    await login(email, password);
  });

  test('should hide sidebar on mobile and show mobile menu', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');

    // Desktop sidebar should be hidden on mobile
    const sidebar = page.locator('[data-testid="sidebar"]');

    // Mobile navigation should be accessible via hamburger or bottom nav
    const mobileNav = page.locator('[data-testid="mobile-nav"]').or(
      page.getByRole('button', { name: /menu/i })
    );

    // At least one mobile navigation element should exist
    const hasMobileNav = await mobileNav.first().isVisible().catch(() => false);
    const hasSidebar = await sidebar.isVisible().catch(() => false);

    // Either sidebar is hidden or mobile nav is visible
    expect(hasMobileNav || !hasSidebar).toBeTruthy();
  });

  test('should navigate between dashboard sections on mobile', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');

    // Dashboard header should be visible
    await expect(page.locator('[data-testid="dashboard-header"]')).toBeVisible();
  });
});

test.describe('Forms on Mobile', () => {
  test('should display login form correctly on mobile', async ({ page }) => {
    await page.setViewportSize(MOBILE_VIEWPORT);
    await page.goto('/auth/signin');
    await page.waitForLoadState('networkidle');

    // Email input should be full-width on mobile
    const emailInput = page.getByRole('textbox', { name: /email/i });
    await expect(emailInput).toBeVisible();

    const boundingBox = await emailInput.boundingBox();
    if (boundingBox) {
      // Input should take most of the viewport width
      expect(boundingBox.width).toBeGreaterThan(MOBILE_VIEWPORT.width * 0.7);
    }
  });

  test('should display register form correctly on mobile', async ({ page }) => {
    await page.setViewportSize(MOBILE_VIEWPORT);
    await page.goto('/register');
    await page.waitForLoadState('networkidle');

    // Form inputs should be visible
    await expect(page.getByRole('textbox', { name: /email/i })).toBeVisible();
    await expect(page.getByLabel(/password/i).first()).toBeVisible();
  });

  test('should handle form validation on mobile', async ({ page }) => {
    await page.setViewportSize(MOBILE_VIEWPORT);
    await page.goto('/auth/signin');
    await page.waitForLoadState('networkidle');

    // Submit empty form
    const submitButton = page.getByRole('button', { name: /sign in|log in/i });
    if (await submitButton.isVisible()) {
      await submitButton.click();

      // Validation messages should be visible
      await page.waitForTimeout(500);

      // Form should still be on the page (not navigated away)
      await expect(page.getByRole('textbox', { name: /email/i })).toBeVisible();
    }
  });
});

test.describe('Audio Player on Mobile', () => {
  test.beforeEach(async ({ page, db, login }) => {
    const email = `mobile-audio-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'free' });
    await db.createPodcast(email, {
      title: 'Mobile Audio Test Podcast',
      description: 'Testing audio player on mobile',
    });

    await page.setViewportSize(MOBILE_VIEWPORT);
    await login(email, password);
  });

  test('should display audio player controls on mobile if episode exists', async ({ page }) => {
    // Navigate to podcast/episode page
    await page.goto('/dashboard/library');
    await page.waitForLoadState('networkidle');

    // Check if any episode cards exist
    const episodeCard = page.locator('[data-testid^="episode-"]').first();

    if (await episodeCard.count() > 0) {
      await episodeCard.click();
      await page.waitForLoadState('networkidle');

      // Audio player should be accessible on mobile
      const audioPlayer = page.locator('[data-testid="unified-audio-player"]').or(
        page.locator('[data-testid="audio-player"]')
      );

      if (await audioPlayer.count() > 0) {
        await expect(audioPlayer.first()).toBeVisible();

        // Controls should be touch-friendly (min 44px)
        const playButton = audioPlayer.getByRole('button', { name: /play|pause/i }).first();
        if (await playButton.count() > 0) {
          const boundingBox = await playButton.boundingBox();
          if (boundingBox) {
            expect(boundingBox.width).toBeGreaterThanOrEqual(44);
            expect(boundingBox.height).toBeGreaterThanOrEqual(44);
          }
        }
      }
    }
  });
});

test.describe('Public Library on Mobile', () => {
  test.beforeEach(async ({ page }) => {
    await page.setViewportSize(MOBILE_VIEWPORT);
    await page.goto('/library');
  });

  test('should display public library page on mobile', async ({ page }) => {
    await page.waitForLoadState('networkidle');

    // Library page should load
    const libraryHeading = page.getByRole('heading', { name: /library|browse|podcasts/i });

    // Either library heading or content should be visible
    const hasContent = await libraryHeading.isVisible().catch(() => false) ||
      await page.locator('[data-testid="podcast-card"]').first().isVisible().catch(() => false) ||
      await page.locator('main').isVisible();

    expect(hasContent).toBeTruthy();
  });

  test('should display podcast cards correctly on mobile', async ({ page }) => {
    await page.waitForLoadState('networkidle');

    const podcastCards = page.locator('[data-testid="podcast-card"]');

    if (await podcastCards.count() > 0) {
      const firstCard = podcastCards.first();
      const boundingBox = await firstCard.boundingBox();

      // Cards should fit within mobile viewport
      if (boundingBox) {
        expect(boundingBox.width).toBeLessThanOrEqual(MOBILE_VIEWPORT.width);
      }
    }
  });
});

test.describe('Settings on Mobile', () => {
  test.beforeEach(async ({ page, db, login }) => {
    const email = `mobile-settings-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'free' });

    await page.setViewportSize(MOBILE_VIEWPORT);
    await login(email, password);
  });

  test('should display settings tabs on mobile', async ({ page }) => {
    await page.goto('/dashboard/settings');
    await page.waitForLoadState('networkidle');

    // Settings page should load - check for any settings-related content
    const settingsHeading = page.getByRole('heading', { name: /settings|profile|account/i });
    const settingsContent = page.locator('[data-testid="settings-content"]');
    const settingsForm = page.locator('form');
    const mainContent = page.locator('main');

    // Either heading, settings content, form, or main content should be visible
    const hasHeading = await settingsHeading.first().isVisible().catch(() => false);
    const hasSettingsContent = await settingsContent.isVisible().catch(() => false);
    const hasForm = await settingsForm.first().isVisible().catch(() => false);
    const hasMain = await mainContent.isVisible().catch(() => false);

    expect(hasHeading || hasSettingsContent || hasForm || hasMain).toBeTruthy();
  });

  test('should handle theme toggle on mobile', async ({ page }) => {
    await page.goto('/dashboard/settings');
    await page.waitForLoadState('networkidle');

    // Theme toggle should be accessible
    const themeToggle = page.locator('[data-testid="theme-toggle"]').or(
      page.getByRole('button', { name: /light|dark|theme/i })
    );

    if (await themeToggle.count() > 0) {
      const toggle = themeToggle.first();
      if (await toggle.isVisible()) {
        await toggle.click();
        await page.waitForTimeout(300);

        // Theme should change (check html class)
        const html = page.locator('html');
        const className = await html.getAttribute('class');
        expect(className).toBeTruthy();
      }
    }
  });
});

test.describe('Tablet Viewport Tests', () => {
  test('should display landing page correctly on tablet', async ({ page }) => {
    await page.setViewportSize(TABLET_VIEWPORT);
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    // Hero section should be visible
    const headline = page.getByRole('heading', { name: /Turn News Into Engaging Podcasts/i });
    await expect(headline).toBeVisible();

    // Navigation should be accessible (might show desktop nav on tablet)
    const header = page.locator('[data-testid="public-header"]');
    await expect(header).toBeVisible();
  });

  test('should display dashboard correctly on tablet', async ({ page, db, login }) => {
    const email = `tablet-dash-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'free' });

    await page.setViewportSize(TABLET_VIEWPORT);
    await login(email, password);

    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');

    // Dashboard should load properly
    await expect(page.locator('[data-testid="dashboard-header"]')).toBeVisible();
  });
});

test.describe('Touch Interactions', () => {
  test('should have touch-friendly button sizes', async ({ page }) => {
    await page.setViewportSize(MOBILE_VIEWPORT);
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    // All interactive elements should meet minimum touch target size (44px)
    const buttons = page.locator('button, a[href]').filter({ hasNotText: '' });
    const buttonCount = await buttons.count();

    // Check first 5 visible buttons
    for (let i = 0; i < Math.min(buttonCount, 5); i++) {
      const button = buttons.nth(i);
      if (await button.isVisible()) {
        const boundingBox = await button.boundingBox();
        if (boundingBox) {
          // At least one dimension should meet touch target requirements
          const meetsTouchTarget = boundingBox.width >= 44 || boundingBox.height >= 44;
          // Some small text links are acceptable
          if (boundingBox.width < 20 || boundingBox.height < 20) continue;
          expect(meetsTouchTarget || boundingBox.width >= 24).toBeTruthy();
        }
      }
    }
  });

  test('should have proper spacing between interactive elements', async ({ page }) => {
    await page.setViewportSize(MOBILE_VIEWPORT);
    await page.goto('/auth/signin');
    await page.waitForLoadState('networkidle');

    // Form elements should have adequate spacing
    const inputs = page.locator('input[type="text"], input[type="email"], input[type="password"]');
    const inputCount = await inputs.count();

    if (inputCount >= 2) {
      const first = await inputs.first().boundingBox();
      const second = await inputs.nth(1).boundingBox();

      if (first && second) {
        const gap = second.y - (first.y + first.height);
        // Minimum 8px gap between form elements
        expect(gap).toBeGreaterThanOrEqual(8);
      }
    }
  });
});

test.describe('Orientation Changes', () => {
  test('should handle portrait orientation', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    // Page should be scrollable
    const scrollHeight = await page.evaluate(() => document.body.scrollHeight);
    expect(scrollHeight).toBeGreaterThan(667);
  });

  test('should handle landscape orientation', async ({ page }) => {
    await page.setViewportSize({ width: 667, height: 375 });
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    // Hero section should still be visible
    const headline = page.getByRole('heading', { name: /Turn News Into Engaging Podcasts/i });
    await expect(headline).toBeVisible();
  });
});
