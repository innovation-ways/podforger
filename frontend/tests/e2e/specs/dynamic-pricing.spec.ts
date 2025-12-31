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
  });

  test("displays pricing section with tiers", async ({ page }) => {
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Wait for pricing section to be visible
    await expect(page.getByRole("heading", { name: /simple, transparent pricing/i })).toBeVisible();

    // Verify Free tier displays correctly
    await expect(page.getByRole("heading", { name: /free tier/i })).toBeVisible();
    // Use exact match to avoid matching description text
    await expect(page.getByText("30 minutes", { exact: true })).toBeVisible();
    await expect(page.getByText("3 podcasts")).toBeVisible();

    // Verify Pro tier displays correctly
    await expect(page.getByRole("heading", { name: /pro tier/i })).toBeVisible();
    await expect(page.getByText("$10/mo")).toBeVisible();
    await expect(page.getByText("240 minutes", { exact: true })).toBeVisible();
  });

  test("Pro tier is highlighted as most popular", async ({ page }) => {
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    await expect(page.getByText("Most Popular")).toBeVisible();
  });

  test("displays billing interval toggle", async ({ page }) => {
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Verify billing toggle is present
    await expect(page.getByText("Monthly")).toBeVisible();
    await expect(page.getByText("Annual")).toBeVisible();
  });

  test("displays savings badge for annual billing", async ({ page }) => {
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Should show savings badge
    await expect(page.getByText(/save \d+%/i)).toBeVisible();
  });

  test("displays free tier features", async ({ page }) => {
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Verify Free tier feature list - use exact match to avoid description text
    await expect(page.getByText("30 minutes", { exact: true })).toBeVisible();
    await expect(page.getByText("3 podcasts")).toBeVisible();
    await expect(page.getByText("15-minute episodes")).toBeVisible();
    await expect(page.getByText("60 days audio retention")).toBeVisible();
  });

  test("displays pro tier features", async ({ page }) => {
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Verify Pro tier feature list - use exact match to avoid description text
    await expect(page.getByText("240 minutes", { exact: true })).toBeVisible();
    await expect(page.getByText("Unlimited podcasts")).toBeVisible();
    await expect(page.getByText("60-minute episodes")).toBeVisible();
    await expect(page.getByText("365 days audio retention")).toBeVisible();
    await expect(page.getByText("Public podcast publishing")).toBeVisible();
    await expect(page.getByText("Advanced analytics")).toBeVisible();
    await expect(page.getByText("Custom RSS feeds")).toBeVisible();
  });

  test("has CTA buttons for each tier", async ({ page }) => {
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Verify CTA buttons
    await expect(page.getByRole("link", { name: /get started free/i })).toBeVisible();
    await expect(page.getByRole("link", { name: /upgrade to pro/i })).toBeVisible();
  });

  test("free tier CTA links to registration", async ({ page }) => {
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Check link destination (within pricing section)
    const freeLink = page.locator("#pricing").getByRole("link", { name: /get started free/i });
    await expect(freeLink).toHaveAttribute("href", "/register");
  });

  test("pro tier CTA links to registration with plan", async ({ page }) => {
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Check link destination
    const proLink = page.getByRole("link", { name: /upgrade to pro/i });
    await expect(proLink).toHaveAttribute("href", /register.*plan=pro/);
  });
});

test.describe("F051: Dynamic Pricing - Accessibility", () => {
  test("pricing section has proper heading hierarchy", async ({ page }) => {
    await page.goto("/#pricing");

    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Should have section heading
    await expect(page.getByRole("heading", { level: 2, name: /pricing/i })).toBeVisible();

    // Tier headings should be h3
    await expect(page.getByRole("heading", { level: 3, name: /free tier/i })).toBeVisible();
    await expect(page.getByRole("heading", { level: 3, name: /pro tier/i })).toBeVisible();
  });

  test("pricing toggle is accessible", async ({ page }) => {
    await page.goto("/#pricing");

    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Should have accessible toggle
    const toggle = page.getByRole("switch", { name: /toggle.*billing/i });
    await expect(toggle).toBeVisible();
  });
});
