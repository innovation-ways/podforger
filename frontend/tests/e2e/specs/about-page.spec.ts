/**
 * About Page E2E Tests
 *
 * Tests for the publicly accessible About page (/about):
 * - Page accessibility without authentication
 * - Content sections (Mission, How It Works, Technology, Team)
 * - Navigation links
 * - CTA buttons
 */

import { test, expect } from "@playwright/test";

test.describe("About Page - Public Access", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/about");
  });

  test("should be accessible without authentication", async ({ page }) => {
    // Page should load without redirect to signin
    await expect(page).toHaveURL("/about");
    await expect(page).toHaveTitle(/about/i);
  });

  test("should display About PodForger heading", async ({ page }) => {
    const heading = page.getByRole("heading", { level: 1 });
    await expect(heading).toBeVisible();
    await expect(heading).toContainText("About");
    await expect(heading).toContainText("PodForger");
  });

  test("should display hero description", async ({ page }) => {
    await expect(
      page.getByText(/transforming how you consume news/i)
    ).toBeVisible();
  });
});

test.describe("About Page - Mission Section", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/about");
  });

  test("should display Our Mission section", async ({ page }) => {
    const missionHeading = page.getByRole("heading", { name: /our mission/i });
    await expect(missionHeading).toBeVisible();
  });

  test("should display mission description", async ({ page }) => {
    await expect(
      page.getByText(/world overflowing with information/i)
    ).toBeVisible();
  });
});

test.describe("About Page - How It Works Section", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/about");
  });

  test("should display How It Works heading", async ({ page }) => {
    const heading = page.getByRole("heading", { name: /how it works/i });
    await expect(heading).toBeVisible();
  });

  test("should display pipeline steps", async ({ page }) => {
    // Check for the 4 pipeline steps
    await expect(page.getByText("RSS Collection")).toBeVisible();
    await expect(page.getByText("AI Curation")).toBeVisible();
    await expect(page.getByText("Script Generation")).toBeVisible();
    await expect(page.getByText("TTS Synthesis")).toBeVisible();
  });

  test("should display step descriptions", async ({ page }) => {
    // Check descriptions - use partial matching for flexibility
    await expect(
      page.getByText(/aggregate content from.*RSS feeds/i)
    ).toBeVisible();
    await expect(
      page.getByText(/advanced LLMs analyze/i)
    ).toBeVisible();
    await expect(
      page.getByText(/natural conversational scripts/i)
    ).toBeVisible();
    await expect(
      page.getByText(/state-of-the-art voice synthesis/i)
    ).toBeVisible();
  });
});

test.describe("About Page - Technology Section", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/about");
  });

  test("should display Built with Modern Tech section", async ({ page }) => {
    const heading = page.getByRole("heading", {
      name: /built with modern tech/i,
    });
    await expect(heading).toBeVisible();
  });

  test("should display technology stack items", async ({ page }) => {
    await expect(page.getByText("FastAPI")).toBeVisible();
    await expect(page.getByText("Next.js 16")).toBeVisible();
    await expect(page.getByText("PostgreSQL")).toBeVisible();
    await expect(page.getByText("Custom TTS")).toBeVisible();
  });

  test("should display tech stack descriptions", async ({ page }) => {
    await expect(
      page.getByText(/high-performance async backend/i)
    ).toBeVisible();
    await expect(page.getByText(/React 19 with App Router/i)).toBeVisible();
    await expect(page.getByText(/reliable data persistence/i)).toBeVisible();
    await expect(
      page.getByText(/GPU-accelerated voice synthesis/i)
    ).toBeVisible();
  });
});

test.describe("About Page - Team Section", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/about");
  });

  test("should display Our Team heading", async ({ page }) => {
    const heading = page.getByRole("heading", { name: /our team/i });
    await expect(heading).toBeVisible();
  });

  test("should display Innovation-Ways mention", async ({ page }) => {
    await expect(page.getByText(/Innovation-Ways/i)).toBeVisible();
  });

  test("should display team description", async ({ page }) => {
    await expect(
      page.getByText(/passionate about leveraging cutting-edge AI/i)
    ).toBeVisible();
  });
});

test.describe("About Page - CTA Section", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/about");
  });

  test("should display Ready to Get Started heading", async ({ page }) => {
    const heading = page.getByRole("heading", {
      name: /ready to get started/i,
    });
    await expect(heading).toBeVisible();
  });

  test("should display Start Creating Free button", async ({ page }) => {
    const ctaButton = page.getByRole("link", { name: /start creating free/i });
    await expect(ctaButton).toBeVisible();
    await expect(ctaButton).toHaveAttribute("href", "/register");
  });

  test("should display Contact Us button", async ({ page }) => {
    const contactButton = page.getByRole("link", { name: /contact us/i });
    await expect(contactButton).toBeVisible();
    await expect(contactButton).toHaveAttribute("href", "/contact");
  });

  test("should navigate to register page when clicking Start Creating Free", async ({
    page,
  }) => {
    await page.getByRole("link", { name: /start creating free/i }).click();
    await expect(page).toHaveURL("/register");
  });

  test("should navigate to contact page when clicking Contact Us", async ({
    page,
  }) => {
    await page.getByRole("link", { name: /contact us/i }).click();
    await expect(page).toHaveURL("/contact");
  });
});

test.describe("About Page - Footer Navigation", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/about");
  });

  test("should have Home link in footer nav", async ({ page }) => {
    const homeLink = page.locator("main").getByRole("link", { name: /^home$/i });
    await expect(homeLink).toBeVisible();
    await homeLink.click();
    await expect(page).toHaveURL("/");
  });

  test("should have Contact link in footer nav", async ({ page }) => {
    // Use exact match to avoid matching "Contact Us" CTA button
    const contactLink = page
      .locator("main")
      .getByRole("link", { name: "Contact", exact: true });
    await expect(contactLink).toBeVisible();
  });

  test("should have Privacy Policy link in footer nav", async ({ page }) => {
    const privacyLink = page
      .locator("main")
      .getByRole("link", { name: /privacy policy/i });
    await expect(privacyLink).toBeVisible();
  });

  test("should have Terms of Service link in footer nav", async ({ page }) => {
    const termsLink = page
      .locator("main")
      .getByRole("link", { name: /terms of service/i });
    await expect(termsLink).toBeVisible();
  });

  test("should navigate to Privacy from About page", async ({ page }) => {
    await page
      .locator("main")
      .getByRole("link", { name: /privacy policy/i })
      .click();
    await expect(page).toHaveURL("/privacy");
  });

  test("should navigate to Terms from About page", async ({ page }) => {
    await page
      .locator("main")
      .getByRole("link", { name: /terms of service/i })
      .click();
    await expect(page).toHaveURL("/terms");
  });
});
