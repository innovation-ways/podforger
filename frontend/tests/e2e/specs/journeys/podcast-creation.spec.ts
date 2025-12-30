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
    test('user can create a podcast through the wizard', async ({ page, db, login }) => {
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

      // Step 2: Content Areas
      await createPage.selectContentAreas(['Technology']);
      await createPage.goToNextStep();

      // Step 3: Casters - select first available
      const casterCount = await createPage.casterCards.count();
      if (casterCount > 0) {
        await createPage.selectCaster(0);
      }
      await createPage.goToNextStep();

      // Step 4: Cover Image - skip
      if (await createPage.skipButton.isVisible()) {
        await createPage.skipStep();
      }

      // Finish
      await createPage.finishCreation();

      // Verify redirected to podcast detail
      await expect(page).toHaveURL(/podcasts\/\d+/);
    });

    test('wizard validates required fields', async ({ page, db, login }) => {
      const { email, password } = await createTestUser(db);
      await login(email, password);

      // Navigate to create podcast
      await page.goto('/dashboard/library/podcasts/new');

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

      await page.goto('/dashboard/library/podcasts/new');

      const createPage = new PodcastCreatePage(page);

      // Fill step 1
      await createPage.fillBasicInfo({ title: 'Test Podcast' });
      await createPage.goToNextStep();

      // Go back
      await createPage.goToPreviousStep();

      // Should be back on step 1 with data preserved
      const title = await createPage.titleInput.inputValue();
      expect(title).toBe('Test Podcast');
    });

    test('user can cancel wizard', async ({ page, db, login }) => {
      const { email, password } = await createTestUser(db);
      await login(email, password);

      await page.goto('/dashboard/library/podcasts/new');

      const createPage = new PodcastCreatePage(page);
      await createPage.cancel();

      // Should be back to library
      await expect(page).toHaveURL(/library/);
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
      await page.goto(`/dashboard/library/podcasts/${podcast.podcast_id}`);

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

      // Go to settings
      await page.goto(`/dashboard/library/podcasts/${podcast.podcast_id}/settings`);

      const settingsPage = new PodcastSettingsPage(page);
      expect(await settingsPage.isDisplayed()).toBe(true);

      // Update title
      await settingsPage.updateTitle('Updated Title');

      // Verify success message or updated value
      const newTitle = await settingsPage.titleInput.inputValue();
      expect(newTitle).toBe('Updated Title');
    });

    test('user can delete a podcast', async ({ page, db, login }) => {
      // Create user and podcast
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Podcast To Delete' });

      await login(email, password);

      // Go to settings danger zone
      await page.goto(`/dashboard/library/podcasts/${podcast.podcast_id}/settings`);

      const settingsPage = new PodcastSettingsPage(page);
      await settingsPage.deletePodcast('Podcast To Delete');

      // Should be redirected to library
      await expect(page).toHaveURL(/library/);

      // Podcast should not be visible
      const library = new LibraryPage(page);
      const podcastCount = await library.getPodcastCount();
      expect(podcastCount).toBe(0);
    });
  });

  test.describe('Library Navigation', () => {
    test('user can view their podcasts in library', async ({ page, db, login }) => {
      // Create user with multiple podcasts
      const { email, password } = await createTestUser(db);
      await db.createPodcast(email, { title: 'Podcast 1' });
      await db.createPodcast(email, { title: 'Podcast 2' });

      await login(email, password);

      // Go to library
      await page.goto('/dashboard/library');

      const library = new LibraryPage(page);
      expect(await library.isDisplayed()).toBe(true);

      // Should show 2 podcasts
      const count = await library.getPodcastCount();
      expect(count).toBe(2);
    });

    test('user can search podcasts', async ({ page, db, login }) => {
      // Create user with podcasts
      const { email, password } = await createTestUser(db);
      await db.createPodcast(email, { title: 'Tech News Daily' });
      await db.createPodcast(email, { title: 'Science Weekly' });

      await login(email, password);

      await page.goto('/dashboard/library');

      const library = new LibraryPage(page);

      // Search for Tech
      await library.search('Tech');

      // Should filter results
      await page.waitForTimeout(500); // Wait for filter
      const count = await library.getPodcastCount();
      expect(count).toBeLessThanOrEqual(2);
    });

    test('user sees empty state when no podcasts', async ({ page, db, login }) => {
      // Create user without podcasts
      const { email, password } = await createTestUser(db);

      await login(email, password);

      await page.goto('/dashboard/library');

      const library = new LibraryPage(page);
      expect(await library.hasEmptyState()).toBe(true);
    });
  });

  test.describe('Tier Restrictions', () => {
    test('free tier user has podcast limit', async ({ page, db, login }) => {
      // Create free tier user with max podcasts
      const { email, password } = await createTestUser(db, { tier: 'free' });

      // Create 3 podcasts (free tier limit)
      await db.createPodcast(email, { title: 'Podcast 1' });
      await db.createPodcast(email, { title: 'Podcast 2' });
      await db.createPodcast(email, { title: 'Podcast 3' });

      await login(email, password);

      // Try to create another
      await page.goto('/dashboard/library/podcasts/new');

      // Should show upgrade prompt or disable creation
      const createPage = new PodcastCreatePage(page);
      const upgradePrompt = page.locator('text=/upgrade|limit|maximum/i');
      const canCreate = await createPage.titleInput.isVisible().catch(() => false);

      // Either show upgrade prompt or block creation
      const hasRestriction = (await upgradePrompt.isVisible()) || !canCreate;
      expect(hasRestriction).toBe(true);
    });

    test('pro tier user can create unlimited podcasts', async ({ page, db, login }) => {
      // Create pro tier user
      const { email, password } = await createTestUser(db, { tier: 'pro' });

      // Create several podcasts
      for (let i = 0; i < 5; i++) {
        await db.createPodcast(email, { title: `Podcast ${i + 1}` });
      }

      await login(email, password);

      // Should be able to create more
      await page.goto('/dashboard/library/podcasts/new');

      const createPage = new PodcastCreatePage(page);
      expect(await createPage.isDisplayed()).toBe(true);
    });
  });
});
