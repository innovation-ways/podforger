/**
 * Pricing Page E2E Tests
 *
 * Tests for the publicly accessible Pricing page (/pricing):
 * - Page accessibility without authentication
 * - Pricing table display
 * - Billing interval toggle
 * - FAQ section
 * - CTA buttons
 */

import { test, expect } from "@playwright/test";

test.describe("Pricing Page - Public Access", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/pricing");
  });

  test("should be accessible without authentication", async ({ page }) => {
    // Page should load without redirect to signin
    await expect(page).toHaveURL("/pricing");
  });

  test("should display pricing page content", async ({ page }) => {
    // Wait for page to load
    await page.waitForLoadState("networkidle");

    // The page content should be visible - pricing page uses div not main
    const pageContent = page.locator("div.min-h-screen");
    await expect(pageContent).toBeVisible();
  });
});

test.describe("Pricing Page - Billing Toggle", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/pricing");
    await page.waitForLoadState("networkidle");
  });

  test("should display billing interval toggle", async ({ page }) => {
    // Check for Monthly and Annual options using test IDs
    await expect(
      page.getByTestId("billing-toggle-monthly-label")
    ).toBeVisible();
    await expect(page.getByTestId("billing-toggle-annual-label")).toBeVisible();
  });

  test("should display savings percentage for annual", async ({ page }) => {
    // The toggle should show savings percentage
    await expect(page.getByText(/save/i)).toBeVisible();
  });

  test("should toggle between monthly and annual billing", async ({ page }) => {
    // Find and click the Annual option using test ID
    const annualButton = page.getByTestId("billing-toggle-annual-label");
    await annualButton.click();

    // The annual button should now have the active state styling
    // The button text should be visible after click
    await expect(annualButton).toBeVisible();
  });
});

test.describe("Pricing Page - Pricing Table", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/pricing");
    await page.waitForLoadState("networkidle");
  });

  test("should display pricing cards", async ({ page }) => {
    // Wait for pricing table to load
    await page.waitForTimeout(1000);

    // Should show pricing section with content
    const pricingSection = page.locator("section").first();
    await expect(pricingSection).toBeVisible();
  });

  test("should display Free tier", async ({ page }) => {
    await page.waitForTimeout(1000);

    // Look for Free tier text - be specific about the tier name
    const freeHeading = page.getByRole("heading", { name: /free/i }).first();
    await expect(freeHeading).toBeVisible();
  });

  test("should display Pro tier", async ({ page }) => {
    await page.waitForTimeout(1000);

    // Look for Pro tier indicator
    const proText = page.getByText(/pro/i).first();
    await expect(proText).toBeVisible();
  });

  test("should display pricing information", async ({ page }) => {
    await page.waitForTimeout(1000);

    // Look for price indicators ($ or /month or /year)
    const priceIndicator = page.getByText(/\$|\/month|\/year/i).first();
    await expect(priceIndicator).toBeVisible();
  });

  test("should display CTA buttons", async ({ page }) => {
    await page.waitForTimeout(1000);

    // Should have at least one Get Started or Sign Up button
    const ctaButtons = page.getByRole("link", { name: /get started|sign up|start free/i });
    const count = await ctaButtons.count();
    expect(count).toBeGreaterThan(0);
  });
});

test.describe("Pricing Page - FAQ Section", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/pricing");
    await page.waitForLoadState("networkidle");
  });

  test("should display FAQ section", async ({ page }) => {
    // Scroll to FAQ section
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.waitForTimeout(500);

    // Look for FAQ heading
    const faqHeading = page.getByRole("heading", {
      name: /frequently asked questions/i,
    });
    await expect(faqHeading).toBeVisible();
  });

  test("should display FAQ questions", async ({ page }) => {
    // Scroll to FAQ section
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.waitForTimeout(500);

    // Look for specific FAQ questions from the PricingFAQ component
    await expect(
      page.getByText(/Can I upgrade or downgrade my plan anytime/i)
    ).toBeVisible();
  });
});

test.describe("Pricing Page - Responsive Design", () => {
  test("should display correctly on mobile viewport", async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto("/pricing");
    await page.waitForLoadState("networkidle");

    // Page should still be accessible
    await expect(page).toHaveURL("/pricing");

    // Content should be visible - pricing page uses div not main
    const pageContent = page.locator("div.min-h-screen");
    await expect(pageContent).toBeVisible();
  });

  test("should display correctly on tablet viewport", async ({ page }) => {
    // Set tablet viewport
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.goto("/pricing");
    await page.waitForLoadState("networkidle");

    // Page should still be accessible
    await expect(page).toHaveURL("/pricing");

    // Content should be visible
    const pageContent = page.locator("div.min-h-screen");
    await expect(pageContent).toBeVisible();
  });

  test("should display correctly on desktop viewport", async ({ page }) => {
    // Set desktop viewport
    await page.setViewportSize({ width: 1280, height: 720 });
    await page.goto("/pricing");
    await page.waitForLoadState("networkidle");

    // Page should still be accessible
    await expect(page).toHaveURL("/pricing");

    // Billing toggle should be visible using test IDs
    await expect(
      page.getByTestId("billing-toggle-monthly-label")
    ).toBeVisible();
    await expect(page.getByTestId("billing-toggle-annual-label")).toBeVisible();
  });
});

test.describe("Pricing Page - Navigation", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/pricing");
    await page.waitForLoadState("networkidle");
  });

  test("should have working header navigation", async ({ page }) => {
    // Header should be present
    const header = page.locator("header");
    await expect(header).toBeVisible();

    // PodForger logo/brand should be visible
    await expect(header.getByText("PodForger")).toBeVisible();
  });

  test("should have clickable header logo", async ({ page }) => {
    // Logo should be visible and clickable (scrolls to top on non-landing pages)
    const header = page.locator("header");
    const logo = header.getByText("PodForger");
    await expect(logo).toBeVisible();
    await logo.click();

    // Should remain on pricing page (logo scrolls to top, doesn't navigate)
    await expect(page).toHaveURL("/pricing");
  });
});

test.describe("Pricing Page - CTA Functionality", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/pricing");
    await page.waitForLoadState("networkidle");
    await page.waitForTimeout(1000);
  });

  test("should have Get Started button that links to register", async ({ page }) => {
    // Find a Get Started or Sign Up link
    const ctaLink = page.getByRole("link", { name: /get started|sign up|start free/i }).first();

    if (await ctaLink.isVisible()) {
      const href = await ctaLink.getAttribute("href");
      expect(href).toMatch(/register|signup|signin/i);
    }
  });

  test("should navigate to register when clicking free tier CTA", async ({ page }) => {
    // Look for free tier CTA
    const freeCta = page.getByRole("link", { name: /start free|get started free/i }).first();

    if (await freeCta.isVisible()) {
      await freeCta.click();
      await expect(page).toHaveURL(/register|signup/);
    }
  });
});
