/**
 * E2E Test: Podcast Filter Order
 *
 * Verifies that:
 * - Filter tabs appear in correct order (Active, Archived, All)
 * - Default filter is "Active" when page loads
 * - Filter buttons work correctly
 */

import { test, expect } from "../fixtures";

test.describe("Podcast Filter Order and Default Selection", () => {
  test.beforeEach(async ({ page, loginAndNavigateToDashboard }) => {
    // Login and go to dashboard
    await loginAndNavigateToDashboard();

    // Navigate to My Podcasts page
    await page.goto('/dashboard/podcasts');
    await page.waitForLoadState('networkidle');
  });

  test("should display filter tabs in correct order: Active, Archived, All", async ({ page }) => {
    // Wait for the page to load
    await page.waitForSelector('[role="tablist"]');

    // Get all tab buttons
    const tabs = page.locator('[role="tab"]');
    await expect(tabs).toHaveCount(3);

    // Check order
    await expect(tabs.nth(0)).toContainText('Active');
    await expect(tabs.nth(1)).toContainText('Archived');
    await expect(tabs.nth(2)).toContainText('All');
  });

  test("should have 'Active' filter selected by default", async ({ page }) => {
    // Wait for the page to load
    await page.waitForSelector('[role="tablist"]');

    // Get the Active tab
    const activeTab = page.locator('[role="tab"]', { hasText: 'Active' });

    // Check that Active is selected (aria-selected="true")
    await expect(activeTab).toHaveAttribute('aria-selected', 'true');

    // Verify URL contains filter=active or no filter parameter (defaults to active)
    const url = page.url();
    expect(url.includes('filter=active') || !url.includes('filter=')).toBeTruthy();
  });

  test("should change filter when clicking on a different tab", async ({ page }) => {
    // Wait for the page to load
    await page.waitForSelector('[role="tablist"]');

    // Click on Archived tab
    const archivedTab = page.locator('[role="tab"]', { hasText: 'Archived' });
    await archivedTab.click();

    // Wait for URL to update
    await page.waitForURL(/filter=archived/);

    // Check that Archived is now selected
    await expect(archivedTab).toHaveAttribute('aria-selected', 'true');

    // Verify Active is not selected
    const activeTab = page.locator('[role="tab"]', { hasText: 'Active' });
    await expect(activeTab).toHaveAttribute('aria-selected', 'false');
  });

  test("should change filter to 'All' when clicking on All tab", async ({ page }) => {
    // Wait for the page to load
    await page.waitForSelector('[role="tablist"]');

    // Click on All tab
    const allTab = page.locator('[role="tab"]', { hasText: 'All' });
    await allTab.click();

    // Wait for URL to update
    await page.waitForURL(/filter=all/);

    // Check that All is now selected
    await expect(allTab).toHaveAttribute('aria-selected', 'true');

    // Verify Active is not selected
    const activeTab = page.locator('[role="tab"]', { hasText: 'Active' });
    await expect(activeTab).toHaveAttribute('aria-selected', 'false');
  });

  test("should respect URL parameter for filter when page loads", async ({ page }) => {
    // Navigate to page with archived filter in URL
    await page.goto('/dashboard/podcasts?filter=archived');
    await page.waitForLoadState('networkidle');

    // Wait for the tabs to load
    await page.waitForSelector('[role="tablist"]');

    // Check that Archived is selected
    const archivedTab = page.locator('[role="tab"]', { hasText: 'Archived' });
    await expect(archivedTab).toHaveAttribute('aria-selected', 'true');

    // Verify Active is not selected
    const activeTab = page.locator('[role="tab"]', { hasText: 'Active' });
    await expect(activeTab).toHaveAttribute('aria-selected', 'false');
  });

  test("should persist filter selection when navigating back from a podcast detail", async ({ page }) => {
    // Wait for the page to load
    await page.waitForSelector('[role="tablist"]');

    // Click on Archived tab
    const archivedTab = page.locator('[role="tab"]', { hasText: 'Archived' });
    await archivedTab.click();
    await page.waitForURL(/filter=archived/);

    // If there are podcasts, click on one
    const podcastLink = page.locator('a[href*="/dashboard/podcasts/"]').first();
    const hasPodcasts = await podcastLink.count() > 0;

    if (hasPodcasts) {
      await podcastLink.click();
      await page.waitForLoadState('networkidle');

      // Go back
      await page.goBack();
      await page.waitForLoadState('networkidle');

      // Check that Archived is still selected
      await expect(archivedTab).toHaveAttribute('aria-selected', 'true');
    }
  });

  test("should preserve filter in URL when navigating to podcast detail", async ({ page }) => {
    // Wait for the page to load
    await page.waitForSelector('[role="tablist"]');

    // Click on All tab
    const allTab = page.locator('[role="tab"]', { hasText: 'All' });
    await allTab.click();
    await page.waitForURL(/filter=all/);

    // Verify All tab is selected
    await expect(allTab).toHaveAttribute('aria-selected', 'true');

    // Find a podcast link and verify it contains the filter parameter
    const podcastLink = page.locator('a[href*="/dashboard/podcasts/"]').first();
    const hasPodcasts = await podcastLink.count() > 0;

    if (hasPodcasts) {
      // Get the href attribute to verify it contains the filter
      const href = await podcastLink.getAttribute('href');
      expect(href).toContain('?filter=all');

      // Click on the podcast
      await podcastLink.click();
      await page.waitForLoadState('networkidle');

      // Verify the URL still contains filter=all
      await expect(page).toHaveURL(/filter=all/);

      // Verify the All tab is still selected on the detail page
      await expect(allTab).toHaveAttribute('aria-selected', 'true');

      // Verify the Active tab is NOT selected
      const activeTab = page.locator('[role="tab"]', { hasText: 'Active' });
      await expect(activeTab).toHaveAttribute('aria-selected', 'false');
    }
  });

  test("should preserve 'archived' filter when navigating to podcast detail", async ({ page }) => {
    // Wait for the page to load
    await page.waitForSelector('[role="tablist"]');

    // Click on Archived tab
    const archivedTab = page.locator('[role="tab"]', { hasText: 'Archived' });
    await archivedTab.click();
    await page.waitForURL(/filter=archived/);

    // Find a podcast link and verify it contains the filter parameter
    const podcastLink = page.locator('a[href*="/dashboard/podcasts/"]').first();
    const hasPodcasts = await podcastLink.count() > 0;

    if (hasPodcasts) {
      // Get the href attribute to verify it contains the filter
      const href = await podcastLink.getAttribute('href');
      expect(href).toContain('?filter=archived');

      // Click on the podcast
      await podcastLink.click();
      await page.waitForLoadState('networkidle');

      // Verify the URL still contains filter=archived
      await expect(page).toHaveURL(/filter=archived/);

      // Verify the Archived tab is still selected on the detail page
      await expect(archivedTab).toHaveAttribute('aria-selected', 'true');
    }
  });

  test("should preserve 'active' filter when navigating to podcast detail", async ({ page }) => {
    // Wait for the page to load (Active is default)
    await page.waitForSelector('[role="tablist"]');

    // Active tab should be selected by default
    const activeTab = page.locator('[role="tab"]', { hasText: 'Active' });
    await expect(activeTab).toHaveAttribute('aria-selected', 'true');

    // Find a podcast link
    const podcastLink = page.locator('a[href*="/dashboard/podcasts/"]').first();
    const hasPodcasts = await podcastLink.count() > 0;

    if (hasPodcasts) {
      // Get the href attribute to verify it contains the filter
      const href = await podcastLink.getAttribute('href');
      // It should contain either ?filter=active or just the podcast ID (active is default)
      expect(href).toMatch(/\?filter=active|\/dashboard\/podcasts\/\d+\?filter=/);

      // Click on the podcast
      await podcastLink.click();
      await page.waitForLoadState('networkidle');

      // Verify the Active tab is still selected on the detail page
      await expect(activeTab).toHaveAttribute('aria-selected', 'true');

      // Verify the All tab is NOT selected
      const allTab = page.locator('[role="tab"]', { hasText: 'All' });
      await expect(allTab).toHaveAttribute('aria-selected', 'false');
    }
  });
});
