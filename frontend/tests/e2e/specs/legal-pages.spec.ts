/**
 * Legal Pages E2E Tests
 *
 * Tests for publicly accessible legal pages:
 * - Privacy Policy (/privacy)
 * - Terms of Service (/terms)
 * - Cookie Policy (/cookies)
 *
 * These tests verify:
 * 1. Pages are accessible without authentication
 * 2. Content renders correctly
 * 3. Navigation between legal pages works
 * 4. Links from footer work correctly
 */

import { test, expect } from "@playwright/test";

test.describe("Legal Pages - Public Access", () => {
  test.describe("Privacy Policy Page", () => {
    test("should be accessible without authentication", async ({ page }) => {
      await page.goto("/privacy");

      // Page should load without redirect to signin
      await expect(page).toHaveURL("/privacy");
      await expect(page).toHaveTitle(/privacy policy/i);
    });

    test("should display Privacy Policy heading", async ({ page }) => {
      await page.goto("/privacy");

      const heading = page.getByRole("heading", { level: 1, name: /privacy policy/i });
      await expect(heading).toBeVisible();
    });

    test("should have navigation to other legal pages", async ({ page }) => {
      await page.goto("/privacy");

      // Privacy page links to Terms and Cookies (not itself)
      const termsLink = page.getByRole("link", { name: /terms of service/i });
      const cookiesLink = page.getByRole("link", { name: /cookie policy/i });

      await expect(termsLink).toBeVisible();
      await expect(cookiesLink).toBeVisible();
    });

    test("should navigate to Terms page", async ({ page }) => {
      await page.goto("/privacy");

      await page.getByRole("link", { name: /terms of service/i }).click();
      await expect(page).toHaveURL("/terms");
    });

    test("should navigate to Cookies page", async ({ page }) => {
      await page.goto("/privacy");

      await page.getByRole("link", { name: /cookie policy/i }).click();
      await expect(page).toHaveURL("/cookies");
    });

    test("should have Home link", async ({ page }) => {
      await page.goto("/privacy");

      // Find Home link in bottom navigation
      const homeLink = page.locator("main").getByRole("link", { name: /^home$/i });
      await expect(homeLink).toBeVisible();

      await homeLink.click();
      await expect(page).toHaveURL("/");
    });

    test("should display contact information", async ({ page }) => {
      await page.goto("/privacy");

      // Use first() since email appears multiple times on the page
      await expect(page.getByRole("link", { name: /privacy@podforger\.com/i }).first()).toBeVisible();
    });
  });

  test.describe("Terms of Service Page", () => {
    test("should be accessible without authentication", async ({ page }) => {
      await page.goto("/terms");

      // Page should load without redirect to signin
      await expect(page).toHaveURL("/terms");
      await expect(page).toHaveTitle(/terms of service/i);
    });

    test("should display Terms of Service heading", async ({ page }) => {
      await page.goto("/terms");

      const heading = page.getByRole("heading", { level: 1, name: /terms of service/i });
      await expect(heading).toBeVisible();
    });

    test("should display last updated date", async ({ page }) => {
      await page.goto("/terms");

      await expect(page.getByText(/last updated:/i)).toBeVisible();
    });

    test("should have navigation to other legal pages", async ({ page }) => {
      await page.goto("/terms");

      // Check bottom navigation links
      const privacyLink = page.getByRole("link", { name: /privacy policy/i });
      const cookiesLink = page.getByRole("link", { name: /cookie policy/i });

      await expect(privacyLink).toBeVisible();
      await expect(cookiesLink).toBeVisible();
    });

    test("should navigate to Privacy page", async ({ page }) => {
      await page.goto("/terms");

      await page.getByRole("link", { name: /privacy policy/i }).click();
      await expect(page).toHaveURL("/privacy");
    });

    test("should have Home link", async ({ page }) => {
      await page.goto("/terms");

      // Find Home link in bottom navigation
      const homeLink = page.locator("main").getByRole("link", { name: /^home$/i });
      await expect(homeLink).toBeVisible();

      await homeLink.click();
      await expect(page).toHaveURL("/");
    });

    test("should display contact information", async ({ page }) => {
      await page.goto("/terms");

      await expect(page.getByRole("link", { name: /legal@podforger\.com/i })).toBeVisible();
    });
  });

  test.describe("Cookie Policy Page", () => {
    test("should be accessible without authentication", async ({ page }) => {
      await page.goto("/cookies");

      // Page should load without redirect to signin
      await expect(page).toHaveURL("/cookies");
      await expect(page).toHaveTitle(/cookie policy/i);
    });

    test("should display Cookie Policy heading", async ({ page }) => {
      await page.goto("/cookies");

      const heading = page.getByRole("heading", { level: 1, name: /cookie policy/i });
      await expect(heading).toBeVisible();
    });

    test("should display last updated date", async ({ page }) => {
      await page.goto("/cookies");

      await expect(page.getByText(/last updated:/i)).toBeVisible();
    });

    test("should have navigation to other legal pages", async ({ page }) => {
      await page.goto("/cookies");

      // Check bottom navigation links - use exact match to avoid Stripe/Google privacy policy links
      const privacyLink = page.getByRole("link", { name: "Privacy Policy", exact: true });
      const termsLink = page.getByRole("link", { name: "Terms of Service", exact: true });

      await expect(privacyLink).toBeVisible();
      await expect(termsLink).toBeVisible();
    });

    test("should display cookie tables", async ({ page }) => {
      await page.goto("/cookies");

      // Check for cookie type sections
      await expect(page.getByRole("heading", { name: /essential cookies/i })).toBeVisible();
      await expect(page.getByRole("heading", { name: /functional cookies/i })).toBeVisible();

      // Check for table structure
      await expect(page.getByRole("table").first()).toBeVisible();
    });

    test("should have Home link", async ({ page }) => {
      await page.goto("/cookies");

      // Find Home link in bottom navigation
      const homeLink = page.locator("main").getByRole("link", { name: /^home$/i });
      await expect(homeLink).toBeVisible();

      await homeLink.click();
      await expect(page).toHaveURL("/");
    });
  });
});

test.describe("Legal Pages - Footer Navigation", () => {
  test("should navigate to Privacy from landing page footer", async ({ page }) => {
    await page.goto("/");

    // Scroll to footer
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));

    // Find and click Privacy link in footer
    const privacyLink = page.locator("footer").getByRole("link", { name: "Privacy" });
    await expect(privacyLink).toBeVisible();
    await privacyLink.click();

    await expect(page).toHaveURL("/privacy");
    await expect(page.getByRole("heading", { level: 1, name: /privacy policy/i })).toBeVisible();
  });

  test("should navigate to Terms from landing page footer", async ({ page }) => {
    await page.goto("/");

    // Scroll to footer
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));

    // Find and click Terms link in footer
    const termsLink = page.locator("footer").getByRole("link", { name: "Terms" });
    await expect(termsLink).toBeVisible();
    await termsLink.click();

    await expect(page).toHaveURL("/terms");
    await expect(page.getByRole("heading", { level: 1, name: /terms of service/i })).toBeVisible();
  });

  test("should navigate to Cookies from landing page footer", async ({ page }) => {
    await page.goto("/");

    // Scroll to footer
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));

    // Find and click Cookies link in footer
    const cookiesLink = page.locator("footer").getByRole("link", { name: "Cookies" });
    await expect(cookiesLink).toBeVisible();
    await cookiesLink.click();

    await expect(page).toHaveURL("/cookies");
    await expect(page.getByRole("heading", { level: 1, name: /cookie policy/i })).toBeVisible();
  });
});

test.describe("Legal Pages - Cross Navigation", () => {
  test("should navigate through all legal pages from Privacy", async ({ page }) => {
    // Start at Privacy
    await page.goto("/privacy");
    await expect(page).toHaveURL("/privacy");

    // Go to Terms - use exact match for bottom nav link
    await page.getByRole("link", { name: "Terms of Service", exact: true }).click();
    await expect(page).toHaveURL("/terms");

    // Go to Cookies - use exact match for bottom nav link
    await page.getByRole("link", { name: "Cookie Policy", exact: true }).click();
    await expect(page).toHaveURL("/cookies");

    // Go back to Privacy - use exact match to avoid Stripe/Google privacy policy links
    await page.getByRole("link", { name: "Privacy Policy", exact: true }).click();
    await expect(page).toHaveURL("/privacy");
  });

  test("should return to home from each legal page", async ({ page }) => {
    const pages = ["/privacy", "/terms", "/cookies"];

    for (const legalPage of pages) {
      await page.goto(legalPage);
      await page.locator("main").getByRole("link", { name: /^home$/i }).click();
      await expect(page).toHaveURL("/");
    }
  });
});
