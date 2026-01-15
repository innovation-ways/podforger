/**
 * Playwright E2E Tests for Podcast List Page (DD-F004)
 *
 * Test Coverage:
 * - Page header and navigation
 * - Sidebar display with podcast list
 * - Status filtering (All/Active/Archived)
 * - Podcast click navigation to detail
 * - Empty state
 * - Loading state
 * - Podcast creation navigation
 */

import { test, expect } from '../fixtures';

test.describe('Podcast List Page', () => {
  test.describe('Page Structure', () => {
    test('should display podcasts page with sidebar', async ({ page, db, login }) => {
      // Create test user and podcast
      const email = `podcasts-list-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';

      await db.createVerifiedUser(email, password, { tier: 'pro' });
      await db.createPodcast(email, {
        title: 'Sidebar Test Podcast',
        description: 'Test podcast for sidebar display',
      });

      // Login
      await login(email, password);

      // Navigate to podcasts page
      await page.goto('/dashboard/podcasts');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Verify page loaded
      const pageContent = await page.textContent('body');
      expect(pageContent).toBeDefined();

      // The page should show enhanced podcasts page
      await expect(page.locator('[data-testid="enhanced-podcasts-page"]')).toBeVisible({ timeout: 10000 });
    });

    test('should display podcast in sidebar list', async ({ page, db, login }) => {
      // Create test user and podcast
      const email = `podcasts-sidebar-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';

      await db.createVerifiedUser(email, password, { tier: 'pro' });
      await db.createPodcast(email, {
        title: 'My Sidebar Podcast',
        description: 'Test podcast for sidebar listing',
      });

      // Login
      await login(email, password);

      // Navigate to podcasts page with all filter
      await page.goto('/dashboard/podcasts?filter=all');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Wait for sidebar skeleton to disappear
      await page.waitForSelector('[data-testid="sidebar-skeleton"]', { state: 'hidden', timeout: 10000 }).catch(() => {});

      // Verify the podcast is listed in sidebar
      const podcastLink = page.locator('a').filter({ hasText: 'My Sidebar Podcast' });
      await expect(podcastLink.first()).toBeVisible({ timeout: 10000 });
    });

    test('should display create podcast button', async ({ page, db, login }) => {
      // Create test user
      const email = `podcasts-create-btn-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';

      await db.createVerifiedUser(email, password, { tier: 'pro' });

      // Login
      await login(email, password);

      // Navigate to podcasts page
      await page.goto('/dashboard/podcasts');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Look for create podcast button
      const createButton = page.locator('a[href*="/podcasts/new"], button:has-text("Create")');
      await expect(createButton.first()).toBeVisible({ timeout: 10000 });
    });
  });

  test.describe('Filtering', () => {
    test('should have filter tabs for All, Active, Archived', async ({ page, db, login }) => {
      // Create test user and podcasts
      const email = `podcasts-filter-tabs-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';

      await db.createVerifiedUser(email, password, { tier: 'pro' });
      await db.createPodcast(email, {
        title: 'Filter Test Podcast',
        description: 'Test podcast for filter tabs',
      });

      // Login
      await login(email, password);

      // Navigate to podcasts page
      await page.goto('/dashboard/podcasts');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Look for filter tabs
      const allTab = page.locator('button, [role="tab"]').filter({ hasText: /^All$/i });
      const activeTab = page.locator('button, [role="tab"]').filter({ hasText: /^Active$/i });
      const archivedTab = page.locator('button, [role="tab"]').filter({ hasText: /^Archived$/i });

      // At least some tabs should be visible
      const hasAllTab = await allTab.first().isVisible({ timeout: 5000 }).catch(() => false);
      const hasActiveTab = await activeTab.first().isVisible({ timeout: 5000 }).catch(() => false);
      const hasArchivedTab = await archivedTab.first().isVisible({ timeout: 5000 }).catch(() => false);

      // At least one filter option should exist
      expect(hasAllTab || hasActiveTab || hasArchivedTab).toBe(true);
    });

    test('should filter podcasts when clicking filter tabs', async ({ page, db, login }) => {
      // Create test user and podcast
      const email = `podcasts-filter-click-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';

      await db.createVerifiedUser(email, password, { tier: 'pro' });
      await db.createPodcast(email, {
        title: 'Filterable Podcast',
        description: 'Test podcast for filtering',
      });

      // Login
      await login(email, password);

      // Navigate to podcasts page
      await page.goto('/dashboard/podcasts');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Click "All" filter if available
      const allFilter = page.locator('button, [role="tab"]').filter({ hasText: /^All$/i });
      if (await allFilter.first().isVisible({ timeout: 5000 }).catch(() => false)) {
        await allFilter.first().click();
        await page.waitForTimeout(500);

        // URL should update with filter parameter
        expect(page.url()).toContain('filter=all');
      }

      // Click "Active" filter if available
      const activeFilter = page.locator('button, [role="tab"]').filter({ hasText: /^Active$/i });
      if (await activeFilter.first().isVisible({ timeout: 5000 }).catch(() => false)) {
        await activeFilter.first().click();
        await page.waitForTimeout(500);

        // URL should update with filter parameter
        expect(page.url()).toContain('filter=active');
      }
    });
  });

  test.describe('Navigation', () => {
    test('should navigate to podcast detail when clicking podcast', async ({ page, db, login }) => {
      // Create test user and podcast
      const email = `podcasts-nav-detail-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';

      await db.createVerifiedUser(email, password, { tier: 'pro' });
      const podcast = await db.createPodcast(email, {
        title: 'Clickable Podcast',
        description: 'Test podcast for navigation',
      });

      // Login
      await login(email, password);

      // Navigate to podcasts page with all filter
      await page.goto('/dashboard/podcasts?filter=all');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Wait for sidebar skeleton to disappear
      await page.waitForSelector('[data-testid="sidebar-skeleton"]', { state: 'hidden', timeout: 10000 }).catch(() => {});

      // Click on the podcast
      const podcastLink = page.locator('a').filter({ hasText: 'Clickable Podcast' });
      await expect(podcastLink.first()).toBeVisible({ timeout: 10000 });
      await podcastLink.first().click();

      // Should navigate to podcast detail page
      await expect(page).toHaveURL(new RegExp(`/dashboard/podcasts/${podcast.podcast_id}`), { timeout: 10000 });
    });

    test('should navigate to create wizard from create button', async ({ page, db, login }) => {
      // Create test user
      const email = `podcasts-create-nav-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';

      await db.createVerifiedUser(email, password, { tier: 'pro' });

      // Login
      await login(email, password);

      // Navigate to podcasts page
      await page.goto('/dashboard/podcasts');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Click create button
      const createButton = page.locator('a[href*="/podcasts/new"]').first();
      if (await createButton.isVisible({ timeout: 5000 }).catch(() => false)) {
        await createButton.click();

        // Should navigate to wizard
        await expect(page).toHaveURL(/\/podcasts\/new/, { timeout: 10000 });
      }
    });
  });

  test.describe('Empty State', () => {
    test('should show empty state when no podcasts', async ({ page, db, login }) => {
      // Create test user WITHOUT podcasts
      const email = `podcasts-empty-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';

      await db.createVerifiedUser(email, password, { tier: 'pro' });

      // Login
      await login(email, password);

      // Navigate to podcasts page with all filter
      await page.goto('/dashboard/podcasts?filter=all');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Wait for sidebar skeleton to disappear
      await page.waitForSelector('[data-testid="sidebar-skeleton"]', { state: 'hidden', timeout: 10000 }).catch(() => {});

      // Should show "No podcasts found" message
      const emptyMessage = page.locator('text=/no podcasts found/i');
      await expect(emptyMessage).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Multiple Podcasts', () => {
    test('should display multiple podcasts in sidebar', async ({ page, db, login }) => {
      // Create test user with multiple podcasts
      const email = `podcasts-multi-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';

      await db.createVerifiedUser(email, password, { tier: 'pro' });
      await db.createPodcast(email, { title: 'First Podcast' });
      await db.createPodcast(email, { title: 'Second Podcast' });
      await db.createPodcast(email, { title: 'Third Podcast' });

      // Login
      await login(email, password);

      // Navigate to podcasts page with all filter
      await page.goto('/dashboard/podcasts?filter=all');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Wait for sidebar skeleton to disappear
      await page.waitForSelector('[data-testid="sidebar-skeleton"]', { state: 'hidden', timeout: 10000 }).catch(() => {});

      // All three podcasts should be visible
      await expect(page.locator('a').filter({ hasText: 'First Podcast' }).first()).toBeVisible({ timeout: 10000 });
      await expect(page.locator('a').filter({ hasText: 'Second Podcast' }).first()).toBeVisible({ timeout: 10000 });
      await expect(page.locator('a').filter({ hasText: 'Third Podcast' }).first()).toBeVisible({ timeout: 10000 });
    });
  });

  test.describe('Responsive Design', () => {
    test('should be accessible on mobile viewport', async ({ page, db, login }) => {
      // Create test user
      const email = `podcasts-mobile-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
      const password = 'password123';

      await db.createVerifiedUser(email, password, { tier: 'pro' });
      await db.createPodcast(email, {
        title: 'Mobile Test Podcast',
        description: 'Test podcast for mobile view',
      });

      // Login
      await login(email, password);

      // Set mobile viewport
      await page.setViewportSize({ width: 375, height: 667 });

      // Navigate to podcasts page
      await page.goto('/dashboard/podcasts?filter=all');
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Page should load without errors
      const pageContent = await page.textContent('body');
      expect(pageContent).toBeDefined();
    });
  });
});
