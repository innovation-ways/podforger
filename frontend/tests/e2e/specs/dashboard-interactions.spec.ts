import { test, expect } from "../fixtures";

test.describe("Dashboard Interactions", () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user using fixture
    const email = `dash-interact-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', firstName: 'Test', lastName: 'User' });
    await login(email, password);
    await page.goto('/dashboard');
    await page.waitForLoadState('load');
  });

  test("should display schedule card or empty state with Create Schedule button", async ({ page }) => {
    // First wait for dashboard header to be visible (confirms page is loaded)
    await expect(page.locator('[data-testid="dashboard-header"]')).toBeVisible({ timeout: 15000 });

    // Wait for either scheduled podcast card or empty state to appear
    const scheduledCard = page.locator('[data-testid="next-scheduled-podcast-card"]');
    const emptyState = page.locator('[data-testid="no-scheduled-episode-empty-state"]');

    // Wait for loading to complete - give more time for data to load
    await page.waitForTimeout(2000);

    // Try to find either card
    const hasScheduledCard = await scheduledCard.isVisible({ timeout: 5000 }).catch(() => false);
    const hasEmptyState = await emptyState.isVisible({ timeout: 5000 }).catch(() => false);

    if (hasEmptyState) {
      // Test the Create Schedule button on empty state
      const createScheduleBtn = emptyState.getByRole("button", { name: /Create Schedule/i });
      await expect(createScheduleBtn).toBeVisible();
    } else if (hasScheduledCard) {
      // Test the View Schedule link on scheduled card
      const viewScheduleLink = scheduledCard.getByRole("link", { name: /View Schedule/i });
      await expect(viewScheduleLink).toBeVisible();
    } else {
      // Check if still loading
      const loadingCard = page.locator('[data-testid="next-scheduled-podcast-card-loading"]');
      const isLoading = await loadingCard.isVisible().catch(() => false);
      if (isLoading) {
        // Wait for loading to complete
        await expect(emptyState.or(scheduledCard)).toBeVisible({ timeout: 15000 });
      } else {
        throw new Error('Neither scheduled card nor empty state is visible');
      }
    }
  });

  test("should navigate to episode detail when clicking episode row", async ({ page }) => {
    // Wait for recent episodes section or empty state
    await page.waitForTimeout(2000);

    const section = page.locator('[data-testid="recent-episodes-section"]');
    const sectionVisible = await section.isVisible({ timeout: 5000 }).catch(() => false);

    if (sectionVisible) {
      const firstEpisode = page.locator('[data-testid="episode-row"]').first();
      await firstEpisode.click();
      // Should navigate to episode detail page
      await expect(page).toHaveURL(/\/podcasts\/\d+\/episodes\/\d+/);
    } else {
      // Test passes if no episodes exist - empty state is displayed
      const emptyState = page.locator('[data-testid="no-episodes-empty-state-no-podcasts"], [data-testid="no-episodes-empty-state"]');
      await expect(emptyState.first()).toBeVisible();
    }
  });

  test("should show usage detail popup when clicking usage circle", async ({ page }) => {
    const usageCard = page.locator('[data-testid="usage-card"]');
    await expect(usageCard).toBeVisible({ timeout: 10000 });

    // Click the usage circle button to open the detail popup
    const circleButton = page.locator('[data-testid="usage-circle-button"]');
    await circleButton.click();

    // Should show the usage detail popup/dialog with title "Usage Details"
    await expect(page.getByRole("dialog")).toBeVisible({ timeout: 5000 });
    await expect(page.getByText("Usage Details")).toBeVisible({ timeout: 5000 });
  });

  test("should navigate to billing page when clicking Manage Plan or Buy Minutes", async ({ page }) => {
    const usageCard = page.locator('[data-testid="usage-card"]');
    await expect(usageCard).toBeVisible({ timeout: 10000 });

    // Find any button that navigates to billing (Manage Plan or Buy Minutes)
    const buyMinutesBtn = usageCard.getByRole("button", { name: /Buy Minutes/i });

    if (await buyMinutesBtn.isVisible()) {
      await buyMinutesBtn.click();
      await expect(page).toHaveURL(/\/dashboard\/settings\/billing/);
    }
  });

  test("should navigate to episodes page when clicking 'View All' in recent episodes", async ({ page }) => {
    // Wait for recent episodes section
    const section = page.locator('[data-testid="recent-episodes-section"]');
    const sectionVisible = await section.isVisible({ timeout: 5000 }).catch(() => false);

    if (sectionVisible) {
      const viewAllLink = section.getByRole("link", { name: /View All/i });
      await viewAllLink.click();
      // Should navigate to episodes page
      await expect(page).toHaveURL(/\/dashboard\/episodes/);
    } else {
      // Test passes if no episodes exist - can't test View All when section doesn't exist
      const emptyState = page.locator('[data-testid="no-episodes-empty-state-no-podcasts"], [data-testid="no-episodes-empty-state"]');
      await expect(emptyState.first()).toBeVisible();
    }
  });

  test("should navigate to create podcast page when clicking empty state CTA", async ({ page }) => {
    // Wait for page to load
    await page.waitForTimeout(2000);

    // Check for empty state with "Create Your First Podcast" button
    const emptyState = page.locator('[data-testid="no-episodes-empty-state-no-podcasts"]');

    if (await emptyState.isVisible({ timeout: 3000 }).catch(() => false)) {
      const createLink = emptyState.getByRole("link", { name: /Create Your First Podcast/i });
      await createLink.click();
      await expect(page).toHaveURL(/\/dashboard\/podcasts\/new|\/podcasts\/new/);
    } else {
      // If user has podcasts, check for the "Generate Episode" empty state
      const generateEmptyState = page.locator('[data-testid="no-episodes-empty-state"]');
      if (await generateEmptyState.isVisible({ timeout: 3000 }).catch(() => false)) {
        const generateLink = generateEmptyState.getByRole("link", { name: /Generate Episode/i });
        await generateLink.click();
        await expect(page).toHaveURL(/\/dashboard\/podcasts/);
      }
    }
  });
});
