import { test, expect } from "@playwright/test";

test.describe("Landing Page", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("should render hero section with headline and CTAs", async ({ page }) => {
    // Verify headline
    const headline = page.getByRole("heading", { name: /Your AI-Powered Podcast Studio/i });
    await expect(headline).toBeVisible();

    // Verify subheadline
    await expect(page.getByText(/Transform news feeds into engaging multi-speaker podcasts/i)).toBeVisible();

    // Verify CTA buttons
    const startButton = page.getByRole("link", { name: /Start Creating Free/i });
    await expect(startButton).toBeVisible();
    await expect(startButton).toHaveAttribute("href", "/register");

    const demoButton = page.getByRole("link", { name: /Watch Demo/i });
    await expect(demoButton).toBeVisible();
    await expect(demoButton).toHaveAttribute("href", "#demo");
  });

  test("should display featured podcast card with play button", async ({ page }) => {
    const featuredCard = page.locator('[data-testid="featured-podcast-card"]').first();
    await expect(featuredCard).toBeVisible();

    // Verify podcast title
    await expect(featuredCard.getByText("Tech News Daily")).toBeVisible();

    // Verify play button exists (non-functional)
    const playButton = featuredCard.getByRole("button", { name: /Play/i });
    await expect(playButton).toBeVisible();

    // Click play button and verify toast
    await playButton.click();
    await expect(page.getByText(/Audio player coming soon/i)).toBeVisible();
  });

  test("should render feature cards section with 3 features", async ({ page }) => {
    const featuresSection = page.locator("#features");
    await expect(featuresSection).toBeVisible();

    // Verify section heading
    await expect(featuresSection.getByRole("heading", { name: /Why Choose PodForger/i })).toBeVisible();

    // Verify 3 feature cards
    const featureCards = featuresSection.locator('[data-testid="feature-card"]');
    await expect(featureCards).toHaveCount(3);

    // Verify feature titles
    await expect(page.getByText("AI-Powered Generation")).toBeVisible();
    await expect(page.getByText("Multi-Voice Conversations")).toBeVisible();
    await expect(page.getByText("Automated Scheduling")).toBeVisible();
  });

  test("should display sample podcasts section with 4 podcast cards", async ({ page }) => {
    // Find section by its heading (more resilient than data-testid)
    const sectionHeading = page.getByRole("heading", { name: /Explore Sample Podcasts/i });
    await expect(sectionHeading).toBeVisible();

    // Verify 4 podcast cards by their play buttons (each card has one)
    // This is more resilient than relying on data-testid attributes
    const playButtons = page.getByRole("button", { name: /^Play / });
    await expect(playButtons).toHaveCount(5); // 1 featured + 4 sample podcasts

    // Verify specific podcast titles are present
    await expect(page.getByText("AI Weekly")).toBeVisible();
    await expect(page.getByText("Climate Chronicles")).toBeVisible();
    await expect(page.getByText("Space Exploration")).toBeVisible();
    await expect(page.getByText("Health & Wellness")).toBeVisible();

    // Verify CTA button (route changed from /auth/register to /register)
    const ctaButton = page.getByRole("link", { name: /Create Your Own Podcast/i });
    await expect(ctaButton).toBeVisible();
    await expect(ctaButton).toHaveAttribute("href", "/register");
  });

  test("should render pricing section with 3 tiers", async ({ page }) => {
    const pricingSection = page.locator("#pricing");
    await expect(pricingSection).toBeVisible();

    // Verify section heading
    await expect(pricingSection.getByRole("heading", { name: /Simple, Transparent Pricing/i })).toBeVisible();

    // Verify 3 pricing cards (Free, Pro from API + Enterprise static)
    const pricingCards = pricingSection.locator('.pricing-card');
    await expect(pricingCards).toHaveCount(3);

    // Verify tier names within pricing cards to avoid strict mode violations
    await expect(pricingCards.filter({ hasText: "Free" }).first()).toBeVisible();
    await expect(pricingCards.filter({ hasText: "Pro" }).first()).toBeVisible();
    await expect(pricingCards.filter({ hasText: "Enterprise" }).first()).toBeVisible();

    // Verify Pro tier is highlighted
    const proCard = pricingSection.locator('[data-testid="pricing-card-pro"][data-highlighted="true"]');
    await expect(proCard).toHaveClass(/border-primary/);
    await expect(proCard.getByText("Most Popular")).toBeVisible();
  });

  test("should render footer with links and social icons", async ({ page }) => {
    const footer = page.locator("footer");
    await expect(footer).toBeVisible();

    // Verify brand (using link to avoid strict mode violation with copyright text)
    await expect(footer.getByRole("link", { name: "PodForger" })).toBeVisible();

    // Verify link columns
    await expect(footer.getByText("Product")).toBeVisible();
    await expect(footer.getByText("Company")).toBeVisible();
    await expect(footer.getByText("Connect")).toBeVisible();

    // Verify specific links
    await expect(footer.getByRole("link", { name: /Features/i })).toBeVisible();
    await expect(footer.getByRole("link", { name: /Pricing/i })).toBeVisible();
    await expect(footer.getByRole("link", { name: /Terms of Service/i })).toBeVisible();
    await expect(footer.getByRole("link", { name: /Privacy Policy/i })).toBeVisible();

    // Verify connect links (GitHub and Email) - updated from Twitter/LinkedIn
    await expect(footer.getByRole("link", { name: "GitHub" })).toBeVisible();
    await expect(footer.getByRole("link", { name: "Email" })).toBeVisible();

    // Verify copyright
    const currentYear = new Date().getFullYear();
    await expect(footer.getByText(new RegExp(`© ${currentYear} PodForger`))).toBeVisible();
  });
});
