/**
 * E2E Tests for F051: Dynamic Pricing System
 *
 * Tests that pricing information is loaded dynamically from the API
 * and displayed correctly across all pricing-related components.
 */
import { test, expect } from "@playwright/test";

test.describe("F051: Dynamic Pricing - Landing Page", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });
    // Wait for pricing API to load - wait for a pricing card to appear
    await page.waitForSelector('[data-pricing-card="true"]', { state: 'visible', timeout: 15000 });
  });

  test("displays pricing section with tiers", async ({ page }) => {
    // Wait for pricing section to be visible
    await expect(page.getByRole("heading", { name: /simple, transparent pricing/i })).toBeVisible();

    // Verify Free tier displays correctly (displayName is "Free", not "Free Tier")
    // Use data-testid to scope to specific pricing cards to avoid matching other headings
    await expect(page.getByTestId("pricing-card-free").getByRole("heading", { name: "Free" })).toBeVisible();
    // Use exact match to avoid matching description text
    await expect(page.getByText("30 minutes", { exact: true })).toBeVisible();
    await expect(page.getByText("3 podcasts")).toBeVisible();

    // Verify Pro tier displays correctly (displayName is "Pro", not "Pro Tier")
    await expect(page.getByTestId("pricing-card-pro").getByRole("heading", { name: "Pro" })).toBeVisible();
    // Price and interval are in separate spans, so check for $10 only
    await expect(page.getByText("$10")).toBeVisible();
    // Pro tier has 120 minutes per seed data
    await expect(page.getByText("120 minutes", { exact: true })).toBeVisible();
  });

  test("Pro tier is highlighted as most popular", async ({ page }) => {
    await expect(page.getByText("Most Popular")).toBeVisible();
  });

  test("displays billing interval toggle", async ({ page }) => {
    // Verify billing toggle is present
    await expect(page.getByText("Monthly")).toBeVisible();
    await expect(page.getByText("Annual")).toBeVisible();
  });

  test("displays savings badge for annual billing", async ({ page }) => {
    // Should show savings badge
    await expect(page.getByText(/save \d+%/i)).toBeVisible();
  });

  test("displays free tier features", async ({ page }) => {
    // Verify Free tier feature list - use exact match to avoid description text
    await expect(page.getByText("30 minutes", { exact: true })).toBeVisible();
    await expect(page.getByText("3 podcasts")).toBeVisible();
    await expect(page.getByText("15-minute episodes")).toBeVisible();
    await expect(page.getByText("60 days audio retention")).toBeVisible();
  });

  test("displays pro tier features", async ({ page }) => {
    // Verify Pro tier feature list - check for actual values from seed data
    // Pro tier: 120 minutes, 10 podcasts, 60-minute episodes, 365 days retention
    // Use exact match to avoid matching description text
    // Scope to Pro card to avoid matching Pro Max card which has same values
    const proCard = page.getByTestId("pricing-card-pro");
    await expect(proCard.getByText("120 minutes", { exact: true })).toBeVisible();
    await expect(proCard.getByText("10 podcasts")).toBeVisible();
    await expect(proCard.getByText("60-minute episodes")).toBeVisible();
    await expect(proCard.getByText("365 days audio retention")).toBeVisible();
    await expect(proCard.getByText("Public podcast publishing")).toBeVisible();
  });

  test("has CTA buttons for each tier", async ({ page }) => {
    // Verify CTA buttons within the pricing section
    const pricingSection = page.locator("#pricing");
    await expect(pricingSection.getByRole("link", { name: /get started free/i })).toBeVisible();
    await expect(pricingSection.getByRole("link", { name: /upgrade to pro/i })).toBeVisible();
  });

  test("free tier CTA links to registration", async ({ page }) => {
    // Check link destination (within pricing section)
    const freeLink = page.locator("#pricing").getByRole("link", { name: /get started free/i });
    await expect(freeLink).toHaveAttribute("href", "/register");
  });

  test("pro tier CTA links to registration with plan", async ({ page }) => {
    // Check link destination
    const proLink = page.getByRole("link", { name: /upgrade to pro/i });
    await expect(proLink).toHaveAttribute("href", /register.*plan=pro/);
  });
});

test.describe("F051: Dynamic Pricing - Accessibility", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/#pricing");
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });
    // Wait for pricing API to load
    await page.waitForSelector('[data-pricing-card="true"]', { state: 'visible', timeout: 15000 });
  });

  test("pricing section has proper heading hierarchy", async ({ page }) => {
    // Should have section heading
    await expect(page.getByRole("heading", { level: 2, name: /pricing/i })).toBeVisible();

    // Tier headings should be h3 (displayNames are "Free" and "Pro", not "Free Tier"/"Pro Tier")
    // Use data-testid to scope to specific pricing cards to avoid matching other headings
    await expect(page.getByTestId("pricing-card-free").getByRole("heading", { level: 3, name: "Free" })).toBeVisible();
    await expect(page.getByTestId("pricing-card-pro").getByRole("heading", { level: 3, name: "Pro" })).toBeVisible();
  });

  test("pricing toggle is accessible", async ({ page }) => {
    // Should have accessible toggle
    const toggle = page.getByRole("switch", { name: /toggle.*billing/i });
    await expect(toggle).toBeVisible();
  });
});
