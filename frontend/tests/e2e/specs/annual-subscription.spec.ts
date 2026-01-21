/**
 * E2E Tests for F082: Annual Subscription
 *
 * Tests that annual billing toggle and pricing displays work correctly
 * across the application.
 */
import { test, expect } from "@playwright/test";

test.describe("F082: Annual Subscription - Landing Page", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });
    // Wait for pricing API to load - wait for a pricing card to appear
    await page.waitForSelector('[data-pricing-card="true"]', { state: 'visible', timeout: 15000 });
  });

  test("pricing page shows billing toggle", async ({ page }) => {
    // Verify toggle components
    await expect(page.getByText("Monthly")).toBeVisible();
    await expect(page.getByText("Annual")).toBeVisible();
    await expect(page.getByRole("switch", { name: /toggle.*billing/i })).toBeVisible();
  });

  test("displays savings badge in toggle", async ({ page }) => {
    // Verify savings badge
    await expect(page.getByText(/save \d+%/i)).toBeVisible();
  });

  test("toggle switches to annual pricing", async ({ page }) => {
    // Initially shows monthly price ($10 with /mo label)
    // Price and interval are in separate spans, so check for $10 only
    await expect(page.getByText("$10")).toBeVisible();

    // Click the toggle to switch to annual
    await page.getByRole("switch", { name: /toggle.*billing/i }).click();

    // Should show annual pricing pattern (billed annually text)
    // Use .first() to avoid strict mode violation (multiple tiers show this text)
    await expect(page.getByText(/billed annually/i).first()).toBeVisible();
  });

  test("free tier always shows Free", async ({ page }) => {
    // Scroll to pricing section first (beforeEach only navigates to /)
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Free tier should show "Free" heading (displayName is "Free", not "Free Tier")
    await expect(page.getByRole("heading", { name: "Free" })).toBeVisible();
    // Use pricing section context to find the Free price text (not "Get Started Free" button)
    await expect(page.locator("#pricing").locator('[data-testid="pricing-amount-free"]').getByText("Free")).toBeVisible();

    // Switch to annual
    await page.getByRole("switch", { name: /toggle.*billing/i }).click();

    // Free tier should still show Free
    await expect(page.getByRole("heading", { name: "Free" })).toBeVisible();
  });

  test("pro tier shows pricing", async ({ page }) => {
    // Pro tier should be visible with price (displayName is "Pro", not "Pro Tier")
    // Use data-testid to scope to the Pro pricing card to avoid matching other headings
    await expect(page.getByTestId("pricing-card-pro").getByRole("heading", { name: "Pro" })).toBeVisible();
    // Price and interval are in separate spans, so check for $10 only
    await expect(page.getByText("$10")).toBeVisible();
  });

  test("CTA buttons are visible", async ({ page }) => {
    // Both tier CTAs should be visible within the pricing section
    const pricingSection = page.locator("#pricing");
    await expect(pricingSection.getByRole("link", { name: /get started free/i })).toBeVisible();
    await expect(pricingSection.getByRole("link", { name: /upgrade to pro/i })).toBeVisible();
  });
});

test.describe("F082: Annual Subscription - Toggle Behavior", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });
    // Wait for pricing API to load
    await page.waitForSelector('[data-pricing-card="true"]', { state: 'visible', timeout: 15000 });
  });

  test("toggle can be clicked multiple times", async ({ page }) => {
    const toggle = page.getByRole("switch", { name: /toggle.*billing/i });

    // Initial state
    await expect(toggle).toBeVisible();

    // Click to annual
    await toggle.click();
    await page.waitForTimeout(300);

    // Click back to monthly
    await toggle.click();
    await page.waitForTimeout(300);

    // Should still be functional - price and interval are in separate spans
    await expect(page.getByText("$10")).toBeVisible();
  });

  test("savings percentage is displayed", async ({ page }) => {
    // Should show savings percentage
    await expect(page.getByText(/save \d+%/i)).toBeVisible();
  });
});

test.describe("F082: Annual Subscription - Accessibility", () => {
  test("billing toggle is keyboard accessible", async ({ page }) => {
    await page.goto("/");

    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Wait for pricing API to load
    await page.waitForSelector('[data-pricing-card="true"]', { state: 'visible', timeout: 15000 });

    // Toggle should have accessible role
    const toggle = page.getByRole("switch", { name: /toggle.*billing/i });
    await expect(toggle).toBeVisible();

    // Focus the toggle
    await toggle.focus();

    // Should be focusable
    await expect(toggle).toBeFocused();
  });

  test("pricing cards have proper structure", async ({ page }) => {
    await page.goto("/");

    // Scroll to pricing section
    await page.evaluate(() => {
      document.querySelector("#pricing")?.scrollIntoView();
    });

    // Wait for pricing API to load
    await page.waitForSelector('[data-pricing-card="true"]', { state: 'visible', timeout: 15000 });

    // Tier headings should be present (displayNames are "Free" and "Pro", not "Free Tier"/"Pro Tier")
    // Use data-testid to scope to specific pricing cards to avoid matching other headings
    await expect(page.getByTestId("pricing-card-free").getByRole("heading", { name: "Free" })).toBeVisible();
    await expect(page.getByTestId("pricing-card-pro").getByRole("heading", { name: "Pro" })).toBeVisible();

    // Features should be in lists - check for minute quotas from API
    // Free tier has 30 minutes, Pro tier has 120 minutes per seed data
    // Use exact match to avoid matching description text
    await expect(page.getByText("30 minutes", { exact: true })).toBeVisible();
    await expect(page.getByText("120 minutes", { exact: true })).toBeVisible();
  });
});
