import { test, expect } from "@playwright/test";

test.describe("Public Header Navigation", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("should display public header with logo and navigation links", async ({ page }) => {
    const header = page.locator("header");
    await expect(header).toBeVisible();

    // Verify logo
    const logo = header.getByRole("link", { name: /PodForger/i });
    await expect(logo).toBeVisible();
    await expect(logo).toHaveAttribute("href", "/");

    // Verify navigation links (desktop)
    await expect(header.getByRole("link", { name: "Features" })).toBeVisible();
    await expect(header.getByRole("link", { name: "Pricing" })).toBeVisible();
    await expect(header.getByRole("link", { name: "Demo" })).toBeVisible();
  });

  test("should display theme toggle and auth buttons", async ({ page }) => {
    const header = page.locator("header");

    // Verify theme toggle button
    const themeToggle = header.getByRole("button", { name: /Toggle theme/i });
    await expect(themeToggle).toBeVisible();

    // Verify auth buttons
    const loginButton = header.getByRole("link", { name: "Log In" });
    await expect(loginButton).toBeVisible();
    await expect(loginButton).toHaveAttribute("href", "/auth/login");

    const signupButton = header.getByRole("link", { name: "Sign Up" });
    await expect(signupButton).toBeVisible();
    await expect(signupButton).toHaveAttribute("href", "/auth/register");
  });

  test("should navigate to sections when clicking navigation links", async ({ page }) => {
    // Click "Features" link
    await page.getByRole("link", { name: "Features" }).click();

    // Verify scrolled to features section
    const featuresSection = page.locator("#features");
    await expect(featuresSection).toBeInViewport();

    // Click "Pricing" link
    await page.getByRole("link", { name: "Pricing" }).click();

    // Verify scrolled to pricing section
    const pricingSection = page.locator("#pricing");
    await expect(pricingSection).toBeInViewport();
  });

  test("should navigate to auth pages when clicking auth buttons", async ({ page }) => {
    // Click "Log In" button
    await page.getByRole("link", { name: "Log In" }).click();
    await expect(page).toHaveURL("/auth/login");

    // Go back to landing
    await page.goto("/");

    // Click "Sign Up" button
    await page.getByRole("link", { name: "Sign Up" }).click();
    await expect(page).toHaveURL("/auth/register");
  });

  test("should toggle theme when clicking theme toggle button", async ({ page }) => {
    const themeToggle = page.getByRole("button", { name: /Toggle theme/i });

    // Get initial theme
    const initialTheme = await page.evaluate(() => document.documentElement.classList.contains("dark"));

    // Click theme toggle
    await themeToggle.click();

    // Wait for theme change
    await page.waitForTimeout(300);

    // Verify theme changed
    const newTheme = await page.evaluate(() => document.documentElement.classList.contains("dark"));
    expect(newTheme).toBe(!initialTheme);

    // Verify theme persisted in localStorage
    const storedTheme = await page.evaluate(() => localStorage.getItem("theme"));
    expect(storedTheme).toBeTruthy();
  });
});
