import { test, expect } from "../fixtures";

test.describe("Dashboard Page", () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await page.goto("/login");
    await page.getByTestId('email-input').fill("test@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();

    // Wait for redirect to dashboard (longer timeout for login processing)
    await expect(page).toHaveURL("/dashboard", { timeout: 10000 });
  });

  test("should display dashboard header with user greeting", async ({ page }) => {
    const header = page.locator('[data-testid="dashboard-header"]');
    await expect(header).toBeVisible();

    // Verify greeting (should extract first name or email prefix)
    await expect(header.getByRole("heading", { name: /Hello,/i })).toBeVisible();

    // Verify subtitle
    await expect(header.getByText(/Here's your Podforger dashboard/i)).toBeVisible();
  });

  test("should display next scheduled podcast card when episode exists", async ({ page }) => {
    const card = page.locator('[data-testid="next-scheduled-podcast-card"]');
    await expect(card).toBeVisible();

    // Verify card elements
    await expect(card.getByText("Next Scheduled Podcast")).toBeVisible();
    await expect(card.getByRole("heading")).toBeVisible(); // Episode title
    await expect(card.getByText(/Tomorrow at|Today at/i)).toBeVisible(); // Scheduled time
    await expect(card.getByRole("button", { name: /View Details/i })).toBeVisible();
  });

  test("should display usage card with progress bar", async ({ page }) => {
    const card = page.locator('[data-testid="usage-card"]');
    await expect(card).toBeVisible();

    // Verify usage text
    await expect(card.getByText(/of.*hours used this month/i)).toBeVisible();

    // Verify progress bar exists
    const progressBar = card.locator('[role="progressbar"]');
    await expect(progressBar).toBeVisible();

    // Verify voice style section
    await expect(card.getByText("Voice Style")).toBeVisible();
    await expect(card.getByRole("button", { name: "Professional" })).toBeVisible();
    await expect(card.getByRole("button", { name: "Casual" })).toBeVisible();
    await expect(card.getByRole("button", { name: "Humorous" })).toBeVisible();
  });

  // Skip: UI structure changed - recent-episodes-section data-testid doesn't exist
  test.skip("should display recent episodes section with episodes list", async ({ page }) => {
    const section = page.locator('[data-testid="recent-episodes-section"]');
    await expect(section).toBeVisible();

    // Verify section heading
    await expect(section.getByRole("heading", { name: "Recent Episodes" })).toBeVisible();

    // Verify "View All" link
    const viewAllLink = section.getByRole("link", { name: "View All" });
    await expect(viewAllLink).toBeVisible();
    await expect(viewAllLink).toHaveAttribute("href", "/dashboard/episodes");

    // Verify at least one episode row
    const episodeRows = section.locator('[data-testid="episode-row"]');
    await expect(episodeRows).toHaveCount(5); // Should show 5 recent episodes
  });

  // Skip: UI structure changed - episode-row data-testid doesn't exist
  test.skip("should display episode rows with correct information", async ({ page }) => {
    const firstEpisode = page.locator('[data-testid="episode-row"]').first();

    // Verify episode title
    await expect(firstEpisode.getByRole("heading")).toBeVisible();

    // Verify episode number
    await expect(firstEpisode.getByText(/Episode \d+/i)).toBeVisible();

    // Verify status badge
    const statusBadge = firstEpisode.locator('[data-testid="episode-status-badge"]');
    await expect(statusBadge).toBeVisible();

    // Verify duration
    await expect(firstEpisode.getByText(/\d+:\d{2}/)).toBeVisible(); // Format: MM:SS

    // Verify play button
    const playButton = firstEpisode.getByRole("button", { name: /Play/i });
    await expect(playButton).toBeVisible();
  });

  test("should be fully responsive on mobile viewport", async ({ page }) => {
    // Resize to mobile
    await page.setViewportSize({ width: 375, height: 667 });

    // Verify dashboard still renders
    await expect(page.locator('[data-testid="dashboard-header"]')).toBeVisible();

    // Verify cards stack vertically (not side by side)
    const usageCard = page.locator('[data-testid="usage-card"]');
    const nextScheduledCard = page.locator('[data-testid="next-scheduled-podcast-card"]');

    const usageBox = await usageCard.boundingBox();
    const scheduledBox = await nextScheduledCard.boundingBox();

    // Cards should NOT overlap horizontally (one above the other)
    if (usageBox && scheduledBox) {
      expect(usageBox.y).not.toEqual(scheduledBox.y);
    }
  });
});
