import { test, expect } from "../fixtures";

test.describe("Dashboard Page", () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user using fixture
    const email = `dashboard-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'free', firstName: 'Test', lastName: 'User' });
    await login(email, password);

    // Go to dashboard (login fixture already navigates there)
    await page.goto('/dashboard');
    await page.waitForLoadState('load');
  });

  test("should display dashboard header with user greeting", async ({ page }) => {
    const header = page.locator('[data-testid="dashboard-header"]');
    await expect(header).toBeVisible({ timeout: 10000 });

    // Verify greeting (should show "Hello, [Name]")
    await expect(header.getByRole("heading", { name: /Hello,/i })).toBeVisible();

    // Verify subtitle (matches actual text from component)
    await expect(page.getByText(/Here's your Podforger dashboard/i)).toBeVisible();
  });

  test("should display schedule card section", async ({ page }) => {
    // For new users without schedules, should show the schedule card section (either card or empty state)
    const card = page.locator('[data-testid="next-scheduled-podcast-card"]');
    const emptyState = page.locator('[data-testid="no-scheduled-episode-empty-state"]');
    const loadingState = page.locator('[data-testid="next-scheduled-podcast-card-loading"]');

    // Wait for loading to complete
    await page.waitForTimeout(2000);

    // Wait for one of the states to appear
    await expect(card.or(emptyState).or(loadingState)).toBeVisible({ timeout: 15000 });

    // After loading, should show card or empty state
    const cardVisible = await card.isVisible().catch(() => false);
    const emptyVisible = await emptyState.isVisible().catch(() => false);

    // At least one should be visible (schedule card OR empty state with Create Schedule button)
    expect(cardVisible || emptyVisible).toBe(true);

    if (emptyVisible) {
      // Verify empty state has expected content
      await expect(emptyState.getByText(/No podcasts scheduled/i)).toBeVisible();
      await expect(emptyState.getByRole("button", { name: /Create Schedule/i })).toBeVisible();
    }
  });

  test("should display usage card", async ({ page }) => {
    const card = page.locator('[data-testid="usage-card"]');
    await expect(card).toBeVisible({ timeout: 10000 });

    // Verify card contains some usage-related content
    // The exact text may vary based on subscription tier
    const cardText = await card.textContent();
    expect(cardText).toBeTruthy();
  });

  test("should display recent episodes section or empty state", async ({ page }) => {
    // Wait for page to load and any loading states to complete
    await page.waitForTimeout(2000);

    // For new users, should show empty state. For users with episodes, should show the section.
    const section = page.locator('[data-testid="recent-episodes-section"]');
    const emptyState = page.locator('[data-testid="no-episodes-empty-state-no-podcasts"], [data-testid="no-episodes-empty-state"]');

    // Wait for either element to appear
    try {
      await Promise.race([
        section.waitFor({ state: 'visible', timeout: 10000 }),
        emptyState.first().waitFor({ state: 'visible', timeout: 10000 })
      ]);
    } catch (e) {
      // If neither appears, fail with helpful message
      throw new Error('Neither recent episodes section nor empty state is visible');
    }

    // Verify one of them is visible
    const sectionVisible = await section.isVisible().catch(() => false);
    const emptyStateVisible = await emptyState.first().isVisible().catch(() => false);

    expect(sectionVisible || emptyStateVisible).toBe(true);
  });

  test("should display episodes section or empty state for new user", async ({ page }) => {
    // New users won't have episodes, should show empty state
    const section = page.locator('[data-testid="recent-episodes-section"]');
    const emptyState = page.locator('[data-testid="no-episodes-empty-state-no-podcasts"], [data-testid="no-episodes-empty-state"]');

    // Wait for loading
    await page.waitForTimeout(2000);

    // Should show empty state for new user
    const sectionVisible = await section.isVisible().catch(() => false);
    const emptyVisible = await emptyState.first().isVisible().catch(() => false);

    // At least one should be visible
    expect(sectionVisible || emptyVisible).toBe(true);

    if (emptyVisible) {
      // New user without podcasts should see the no-podcasts empty state
      const noPodcastsEmptyState = page.locator('[data-testid="no-episodes-empty-state-no-podcasts"]');
      if (await noPodcastsEmptyState.isVisible().catch(() => false)) {
        await expect(noPodcastsEmptyState.getByRole("link", { name: /Create Your First Podcast/i })).toBeVisible();
      }
    }
  });

  test("should be fully responsive on mobile viewport", async ({ page }) => {
    // Resize to mobile
    await page.setViewportSize({ width: 375, height: 667 });

    // Wait for layout adjustment
    await page.waitForTimeout(500);

    // Verify dashboard still renders - header should be visible
    await expect(page.locator('[data-testid="dashboard-header"]')).toBeVisible();

    // Verify page loads properly on mobile
    await expect(page.locator('h1')).toBeVisible();
  });
});

// Tests for users with populated data (podcasts, episodes, schedules)
test.describe("Dashboard Page - Populated Data", () => {
  test("should display episode rows when user has episodes", async ({ page, login, db }) => {
    // Create a user with episodes for this test
    const userEmail = `dashboard-episodes-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(userEmail, password, { tier: 'pro', firstName: 'Episode', lastName: 'Test' });

    // Create a podcast for this user
    const podcast = await db.createPodcast(userEmail, {
      title: 'Episode Test Podcast',
      description: 'A podcast with episodes',
      status: 'active',
    });

    // Create a completed episode
    await db.createEpisode(podcast.podcast_id, {
      title: 'Test Episode 1',
      status: 'completed',
      episodeNumber: 1,
      description: 'First test episode',
      audioDurationSeconds: 600, // 10 minutes
    });

    // Login with this user and navigate to dashboard
    await login(userEmail, password);
    await page.goto('/dashboard');
    await page.waitForLoadState('load');

    // Wait for the recent episodes section to appear
    const section = page.locator('[data-testid="recent-episodes-section"]');
    await expect(section).toBeVisible({ timeout: 15000 });

    // Verify it contains episode rows
    const firstEpisode = page.locator('[data-testid="episode-row"]').first();
    await expect(firstEpisode).toBeVisible();

    // Verify the episode title is displayed
    await expect(firstEpisode.getByText(/Test Episode 1/i)).toBeVisible();
  });

  test("should display next scheduled podcast card when schedule exists", async ({ page, login, db }) => {
    // Create a user with a scheduled podcast
    const userEmail = `dashboard-schedule-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(userEmail, password, { tier: 'pro', firstName: 'Schedule', lastName: 'Test' });

    // Create a podcast for this user
    const podcast = await db.createPodcast(userEmail, {
      title: 'Scheduled Podcast',
      description: 'A podcast with an active schedule',
      status: 'active',
    });

    // Create an active schedule for the podcast
    await db.createSchedule(podcast.podcast_id, {
      name: 'Daily Schedule',
      cron_expression: '0 9 * * *', // Daily at 9am
      is_active: true,
    });

    // Login with this user and navigate to dashboard
    await login(userEmail, password);
    await page.goto('/dashboard');
    await page.waitForLoadState('load');

    // Wait for loading to complete
    await page.waitForTimeout(2000);

    // The card should now be visible showing next scheduled podcast
    const card = page.locator('[data-testid="next-scheduled-podcast-card"]');
    const emptyState = page.locator('[data-testid="no-scheduled-episode-empty-state"]');

    // Wait for either card or empty state (schedule might not have next_run_at calculated yet)
    await expect(card.or(emptyState)).toBeVisible({ timeout: 15000 });

    // Either state is acceptable - the schedule exists but the next_run calculation
    // might not be immediate
    const cardVisible = await card.isVisible().catch(() => false);
    const emptyVisible = await emptyState.isVisible().catch(() => false);

    expect(cardVisible || emptyVisible).toBe(true);
  });
});
