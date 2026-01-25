import { test, expect } from "@playwright/test";

test.describe("Landing Page", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("should render hero section with headline and CTAs", async ({ page }) => {
    // Verify headline
    const headline = page.getByRole("heading", { name: /Turn News Into Engaging Podcasts/i });
    await expect(headline).toBeVisible();

    // Verify subheadline
    await expect(page.getByText(/Stay informed with personalized AI podcasts/i)).toBeVisible();

    // Verify CTA buttons
    const startButton = page.getByRole("link", { name: /Start Creating Free/i });
    await expect(startButton).toBeVisible();
    await expect(startButton).toHaveAttribute("href", "/register");

    // Verify sample button exists
    const sampleButton = page.getByRole("button", { name: /Listen to a Sample/i });
    await expect(sampleButton).toBeVisible();
  });

  test("should display Video Intro section with video player", async ({ page }) => {
    // Wait for page to fully load
    await page.waitForLoadState("networkidle");

    const section = page.locator('[data-testid="video-intro-section"]');
    await section.scrollIntoViewIfNeeded();

    const sectionHeading = page.getByRole("heading", { name: /See.*PodForger.*in Action/i });
    await expect(sectionHeading).toBeVisible();

    // Verify video element exists
    const video = page.locator('[data-testid="video-intro-section"] video');
    await expect(video).toBeVisible();
  });

  test("should render How It Works section with 3 steps", async ({ page }) => {
    const howItWorksHeading = page.getByRole("heading", { name: /How It Works/i });
    await expect(howItWorksHeading).toBeVisible();

    // Verify 3 steps
    await expect(page.getByRole("heading", { name: /Choose Your Topics/i })).toBeVisible();
    await expect(page.getByRole("heading", { name: /We Gather & Curate/i })).toBeVisible();
    await expect(page.getByRole("heading", { name: /Listen Anywhere/i })).toBeVisible();
  });

  test("should render feature cards section with 5 features", async ({ page }) => {
    // Verify section heading
    await expect(page.getByRole("heading", { name: /Why Choose PodForger/i })).toBeVisible();

    // Verify feature titles (actual feature names from UI)
    await expect(page.getByRole("heading", { name: /News that matters to you/i })).toBeVisible();
    await expect(page.getByRole("heading", { name: /Conversations, not monotone/i })).toBeVisible();
    await expect(page.getByRole("heading", { name: /Wake up to your podcast/i })).toBeVisible();
    await expect(page.getByRole("heading", { name: /Your podcast, your rules/i })).toBeVisible();
    await expect(page.getByRole("heading", { name: /Verify any story/i })).toBeVisible();
  });

  test("should display personas section with 3 cards", async ({ page }) => {
    // Find section by its heading
    const sectionHeading = page.getByRole("heading", { name: /Perfect For You/i });
    await expect(sectionHeading).toBeVisible();

    // Verify persona cards
    await expect(page.getByRole("heading", { name: /The Commuter/i })).toBeVisible();
    await expect(page.getByRole("heading", { name: /The Busy Professional/i })).toBeVisible();
    await expect(page.getByRole("heading", { name: /The Curious Mind/i })).toBeVisible();
  });

  test("should render pricing section", async ({ page }) => {
    // Verify section heading
    await expect(page.getByRole("heading", { name: /Simple, Transparent Pricing/i })).toBeVisible();

    // Verify billing toggle exists
    await expect(page.getByText("Monthly")).toBeVisible();
    await expect(page.getByText("Annual")).toBeVisible();
  });

  test("should render Creator Mode banner", async ({ page }) => {
    await expect(page.getByRole("heading", { name: /Creator Mode Coming Soon/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /Notify Me/i })).toBeVisible();
  });

  test("should render footer with links and social icons", async ({ page }) => {
    const footer = page.locator("footer");
    await expect(footer).toBeVisible();

    // Verify brand
    await expect(footer.getByRole("link", { name: /PodForger/i }).first()).toBeVisible();

    // Verify link columns
    await expect(footer.getByText("Product")).toBeVisible();
    await expect(footer.getByText("Company")).toBeVisible();
    await expect(footer.getByText("Legal")).toBeVisible();
    await expect(footer.getByText("Connect")).toBeVisible();

    // Verify specific links
    await expect(footer.getByRole("link", { name: /Features/i })).toBeVisible();
    await expect(footer.getByRole("link", { name: /Pricing/i })).toBeVisible();
    await expect(footer.getByRole("link", { name: /Terms/i })).toBeVisible();
    await expect(footer.getByRole("link", { name: /Privacy/i })).toBeVisible();

    // Verify social links
    await expect(footer.getByRole("link", { name: "Twitter" })).toBeVisible();
    await expect(footer.getByRole("link", { name: "GitHub" })).toBeVisible();
    await expect(footer.getByRole("link", { name: "LinkedIn" })).toBeVisible();

    // Verify copyright
    const currentYear = new Date().getFullYear();
    await expect(footer.getByText(new RegExp(`© ${currentYear} PodForger`))).toBeVisible();
  });
});
