/**
 * Podcast Creation Journey Tests
 *
 * E2E tests for creating and managing podcasts using real backend.
 * Tests cover: wizard flow, validation, editing, deletion
 */

import { test, expect, createTestUser, factories } from '../../fixtures';
import {
  LoginPage,
  DashboardPage,
  LibraryPage,
  PodcastCreatePage,
  PodcastDetailPage,
  PodcastSettingsPage,
} from '../../pages';

test.describe('Podcast Creation Journeys', () => {
  // Setup: Login before each test
  test.beforeEach(async ({ page, db, setupMocks }) => {
    await setupMocks();
  });

  test.describe('Podcast Wizard Flow', () => {
    test.skip('user can create a podcast through the wizard', async ({ page, db, login }) => {
      // TODO: Content areas API not loading in E2E environment - times out waiting for content-areas-grid
      // The ContentAreasStep component shows a loader while fetching /api/v1/wizard/content-areas
      // but the API call never completes in test environment. Need to investigate backend or add API mocking.
      // Create and login user
      const { email, password } = await createTestUser(db, { tier: 'free' });
      await login(email, password);

      // Navigate to create podcast
      const dashboard = new DashboardPage(page);
      await dashboard.navigateToLibrary();

      const library = new LibraryPage(page);
      await library.clickCreatePodcast();

      // Fill wizard
      const createPage = new PodcastCreatePage(page);
      expect(await createPage.isDisplayed()).toBe(true);

      // Step 1: Basic Info
      const podcastData = factories.createPodcast();
      await createPage.fillBasicInfo({
        title: podcastData.title,
        description: podcastData.description,
      });
      await createPage.goToNextStep();

      // Step 2: Episode Configuration - skip to next (uses defaults)
      await createPage.goToNextStep();

      // Step 3: Content Areas
      await createPage.selectContentAreas(['Technology']);
      await createPage.goToNextStep();

      // Step 4: Casters - select first available
      const casterCount = await createPage.casterCards.count();
      if (casterCount > 0) {
        await createPage.selectCaster(0);
      }
      await createPage.goToNextStep();

      // Step 5: Review & Submit - finish
      await createPage.finishCreation();

      // Verify redirected to podcast detail
      await expect(page).toHaveURL(/podcasts\/\d+/);
    });

    test('wizard validates required fields', async ({ page, db, login }) => {
      const { email, password } = await createTestUser(db);
      await login(email, password);

      // Navigate to create podcast (correct route is /podcasts/new, not /dashboard/library/podcasts/new)
      await page.goto('/podcasts/new');

      const createPage = new PodcastCreatePage(page);
      expect(await createPage.isDisplayed()).toBe(true);

      // Try to proceed without title
      await createPage.goToNextStep();

      // Should show validation error or stay on step 1
      expect(await createPage.hasValidationError()).toBe(true);
    });

    test('user can navigate back in wizard', async ({ page, db, login }) => {
      const { email, password } = await createTestUser(db);
      await login(email, password);

      await page.goto('/podcasts/new');

      const createPage = new PodcastCreatePage(page);

      // Fill step 1 (title AND description are required)
      await createPage.fillBasicInfo({
        title: 'Test Podcast',
        description: 'A test podcast for navigation testing',
      });
      await createPage.goToNextStep();

      // Wait for step 2 to be visible
      await page.locator('[data-testid="wizard-step-2"]').first().waitFor({ state: 'visible', timeout: 5000 });

      // Go back
      await createPage.goToPreviousStep();

      // Should be back on step 1 with data preserved
      await page.locator('[data-testid="wizard-step-1"]').first().waitFor({ state: 'visible', timeout: 5000 });
      const title = await createPage.titleInput.inputValue();
      expect(title).toBe('Test Podcast');
    });

    test('user can cancel wizard', async ({ page, db, login }) => {
      const { email, password } = await createTestUser(db);
      await login(email, password);

      await page.goto('/podcasts/new');

      const createPage = new PodcastCreatePage(page);
      await createPage.cancel();

      // Should be back to library, dashboard, or podcasts list
      await expect(page).toHaveURL(/library|dashboard|podcasts/);
    });
  });

  test.describe('Podcast Management', () => {
    test('user can view podcast details', async ({ page, db, login }) => {
      // Create user and podcast
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, {
        title: 'My Test Podcast',
        description: 'A podcast for testing',
      });

      await login(email, password);

      // Navigate to podcast
      await page.goto(`/podcasts/${podcast.podcast_id}`);

      const detailPage = new PodcastDetailPage(page);
      expect(await detailPage.isDisplayed()).toBe(true);

      const title = await detailPage.getTitle();
      expect(title).toContain('My Test Podcast');
    });

    test('user can edit podcast settings', async ({ page, db, login }) => {
      // Create user and podcast
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Original Title' });

      await login(email, password);

      // Go to edit page (wizard-style editing)
      await page.goto(`/podcasts/${podcast.podcast_id}/edit`);

      // Wait for wizard to load (shows skeleton first)
      await page.locator('[data-testid="podcast-wizard"]').waitFor({ state: 'visible', timeout: 10000 });

      // Update title on step 1 (Basic Info)
      const titleInput = page.locator('#title, [name="title"]');
      await titleInput.waitFor({ state: 'visible', timeout: 5000 });
      await titleInput.fill('Updated Title');

      // Verify the title was updated
      const newTitle = await titleInput.inputValue();
      expect(newTitle).toBe('Updated Title');
    });

    test('user can delete a podcast', async ({ page, db, login }) => {
      // Create user and podcast
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Podcast To Delete' });

      await login(email, password);

      // Go to podcast detail page (delete button is in the hero)
      await page.goto(`/podcasts/${podcast.podcast_id}`);

      // Wait for page to load by checking for the podcast title
      await page.locator('h1').filter({ hasText: 'Podcast To Delete' }).waitFor({ state: 'visible', timeout: 10000 });

      // Click delete button - find by testid since there's a specific one
      const deleteButton = page.locator('[data-testid="delete-podcast-button"]');
      await deleteButton.waitFor({ state: 'visible', timeout: 5000 });
      await deleteButton.click();

      // Wait for confirmation dialog to appear
      const dialog = page.locator('[data-testid="confirmation-dialog"]');
      await dialog.waitFor({ state: 'visible', timeout: 5000 });

      // Find the confirm button using data-testid
      const confirmButton = page.locator('[data-testid="confirm-button"]');
      await confirmButton.waitFor({ state: 'visible', timeout: 5000 });

      // Focus the button first and wait for animation to settle
      await confirmButton.focus();
      await page.waitForTimeout(200);

      // Try multiple click approaches - Playwright click might be blocked by focus trap
      // 1. First try keyboard Enter (button is focused)
      await page.keyboard.press('Enter');

      // Wait for dialog to close or navigation
      try {
        await Promise.race([
          page.waitForURL(/dashboard\/podcasts/, { timeout: 10000 }),
          dialog.waitFor({ state: 'hidden', timeout: 10000 }),
        ]);
      } catch {
        // If keyboard Enter didn't work, try direct click
        await confirmButton.click({ force: true });
        await page.waitForTimeout(500);
      }

      // Navigate to podcasts list and verify the podcast is gone
      await page.goto('/dashboard/podcasts?filter=all');
      // Use 'load' instead of 'networkidle' to avoid timeout from polling requests
      await page.waitForLoadState('load');
      await page.waitForTimeout(2000);

      // Verify podcast is no longer visible
      const deletedPodcast = page.locator('a').filter({ hasText: 'Podcast To Delete' });
      await expect(deletedPodcast).toHaveCount(0, { timeout: 5000 });
    });
  });

  test.describe('Podcast List Navigation', () => {
    test('user can view their podcasts in My Podcasts page', async ({ page, db, login }) => {
      // Create user with multiple podcasts
      const { email, password } = await createTestUser(db);
      await db.createPodcast(email, { title: 'Podcast 1' });
      await db.createPodcast(email, { title: 'Podcast 2' });

      await login(email, password);

      // Go to My Podcasts page - default filter is "active"
      await page.goto('/dashboard/podcasts?filter=all');
      // Use 'load' instead of 'networkidle' to avoid timeout from polling requests
      await page.waitForLoadState('load');

      // Wait for the sidebar to load (should not show skeleton anymore)
      await page.waitForSelector('[data-testid="sidebar-skeleton"]', { state: 'hidden', timeout: 10000 }).catch(() => {});

      // Wait for content to load
      await page.waitForTimeout(1000);

      // Podcasts are rendered as Links in the sidebar containing the podcast title
      // Look for links that contain our podcast titles
      const podcast1Link = page.locator('a').filter({ hasText: 'Podcast 1' });
      const podcast2Link = page.locator('a').filter({ hasText: 'Podcast 2' });

      // Should find both podcasts
      await expect(podcast1Link).toBeVisible({ timeout: 10000 });
      await expect(podcast2Link).toBeVisible({ timeout: 10000 });
    });

    test('user can navigate to podcast from list', async ({ page, db, login }) => {
      // Create user with podcasts
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Test Navigation Podcast' });

      await login(email, password);

      // Go to My Podcasts page with all filter
      await page.goto('/dashboard/podcasts?filter=all');
      // Use 'load' instead of 'networkidle' to avoid timeout from polling requests
      await page.waitForLoadState('load');

      // Wait for the sidebar to load
      await page.waitForSelector('[data-testid="sidebar-skeleton"]', { state: 'hidden', timeout: 10000 }).catch(() => {});
      await page.waitForTimeout(1000);

      // Click on the podcast
      const podcastLink = page.locator('a').filter({ hasText: 'Test Navigation Podcast' });
      await expect(podcastLink.first()).toBeVisible({ timeout: 10000 });
      await podcastLink.first().click();

      // Should navigate to podcast detail page (within dashboard)
      await expect(page).toHaveURL(new RegExp(`/dashboard/podcasts/${podcast.podcast_id}`), { timeout: 10000 });
    });

    test('user sees empty state when no podcasts', async ({ page, db, login }) => {
      // Create user without podcasts
      const { email, password } = await createTestUser(db);

      await login(email, password);

      // Go to My Podcasts page with all filter
      await page.goto('/dashboard/podcasts?filter=all');
      // Use 'load' instead of 'networkidle' to avoid timeout from polling requests
      await page.waitForLoadState('load');

      // Wait for the sidebar to finish loading
      await page.waitForSelector('[data-testid="sidebar-skeleton"]', { state: 'hidden', timeout: 10000 }).catch(() => {});
      await page.waitForTimeout(1000);

      // Should show empty state - "No podcasts found" message in sidebar
      const emptyState = page.locator('text=/no podcasts found/i');
      await expect(emptyState).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Tier Restrictions', () => {
    // Add retry for tier tests since they involve multiple DB operations
    test.describe.configure({ retries: 1 });

    test.skip('free tier user has podcast limit', async ({ page, db, login }) => {
      // TODO: Tier restriction not showing in test environment - may need backend configuration
      // Create free tier user with max podcasts
      const { email, password } = await createTestUser(db, { tier: 'free' });

      // Create 3 podcasts (free tier limit) - do sequentially to avoid race
      await db.createPodcast(email, { title: 'Free Limit Test 1' });
      await db.createPodcast(email, { title: 'Free Limit Test 2' });
      await db.createPodcast(email, { title: 'Free Limit Test 3' });

      // Small delay before login to let DB settle
      await page.waitForTimeout(500);

      await login(email, password);

      // Try to create another
      await page.goto('/podcasts/new');
      await page.waitForLoadState('domcontentloaded');

      // Should show upgrade prompt or disable creation
      const createPage = new PodcastCreatePage(page);
      const upgradePrompt = page.locator('text=/upgrade|limit|maximum|reached/i');
      const canCreate = await createPage.titleInput.isVisible().catch(() => false);

      // Either show upgrade prompt or block creation
      const hasRestriction = (await upgradePrompt.isVisible().catch(() => false)) || !canCreate;
      expect(hasRestriction).toBe(true);
    });

    test('pro tier user can create unlimited podcasts', async ({ page, db, login }) => {
      // Create pro tier user with several podcasts
      const { email, password } = await createTestUser(db, { tier: 'pro' });

      // Create 3 podcasts (still well under any limit)
      await db.createPodcast(email, { title: 'Pro Test 1' });
      await db.createPodcast(email, { title: 'Pro Test 2' });
      await db.createPodcast(email, { title: 'Pro Test 3' });

      // Small delay before login
      await page.waitForTimeout(500);

      await login(email, password);

      // Should be able to create more
      await page.goto('/podcasts/new');
      await page.waitForLoadState('domcontentloaded');

      const createPage = new PodcastCreatePage(page);
      expect(await createPage.isDisplayed()).toBe(true);
    });
  });
});
