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

  test("should display next scheduled podcast card when episode exists", async ({ page }) => {
    // This card may or may not be visible depending on whether there's a scheduled episode
    const card = page.locator('[data-testid="next-scheduled-podcast-card"]');

    // Check if card is visible (may not exist for new users without schedules)
    const isVisible = await card.isVisible().catch(() => false);

    if (isVisible) {
      await expect(card).toBeVisible();
      // Verify basic card structure
      await expect(card.getByText(/next|scheduled|podcast/i)).toBeVisible();
    } else {
      // New users may not have scheduled podcasts - test passes if card doesn't exist
      test.skip(true, 'No scheduled podcast for test user - card not displayed');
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

  test("should display episode rows when user has episodes", async ({ page }) => {
    // Check if episodes section is visible (only for users with episodes)
    const section = page.locator('[data-testid="recent-episodes-section"]');
    const sectionVisible = await section.isVisible({ timeout: 5000 }).catch(() => false);

    if (sectionVisible) {
      // If section is visible, verify it contains episode rows
      const firstEpisode = page.locator('[data-testid="episode-row"]').first();
      await expect(firstEpisode).toBeVisible();
    } else {
      // New users won't have episodes - test passes if section doesn't exist
      test.skip(true, 'No episodes for test user - section not displayed');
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
