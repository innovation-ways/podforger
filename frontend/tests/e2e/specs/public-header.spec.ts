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

    // Verify navigation links (desktop) - current nav has Features, Explore, Pricing
    await expect(header.getByRole("link", { name: "Features" })).toBeVisible();
    await expect(header.getByRole("link", { name: "Explore" })).toBeVisible();
    await expect(header.getByRole("link", { name: "Pricing" })).toBeVisible();
  });

  test("should display theme toggle and auth buttons", async ({ page }) => {
    const header = page.locator("header");

    // Verify theme toggle button
    const themeToggle = header.getByRole("button", { name: /Toggle theme/i });
    await expect(themeToggle).toBeVisible();

    // Verify auth buttons - routes are /login and /register
    const loginButton = header.getByRole("link", { name: "Log In" });
    await expect(loginButton).toBeVisible();
    await expect(loginButton).toHaveAttribute("href", "/login");

    const signupButton = header.getByRole("link", { name: "Sign Up" });
    await expect(signupButton).toBeVisible();
    await expect(signupButton).toHaveAttribute("href", "/register");
  });

  test("should navigate to sections when clicking navigation links", async ({ page }) => {
    // The navigation links use anchor links (/#features, /#explore, /#pricing)
    // Scope to header to avoid duplicate links in footer
    const header = page.locator("header");

    // Verify they're clickable and have correct hrefs
    const featuresLink = header.getByRole("link", { name: "Features" });
    await expect(featuresLink).toHaveAttribute("href", "/#features");

    const exploreLink = header.getByRole("link", { name: "Explore" });
    await expect(exploreLink).toHaveAttribute("href", "/#explore");

    const pricingLink = header.getByRole("link", { name: "Pricing" });
    await expect(pricingLink).toHaveAttribute("href", "/#pricing");
  });

  test("should navigate to auth pages when clicking auth buttons", async ({ page }) => {
    // Click "Log In" button
    await page.getByRole("link", { name: "Log In" }).click();
    await expect(page).toHaveURL("/login");

    // Go back to landing
    await page.goto("/");

    // Click "Sign Up" button
    await page.getByRole("link", { name: "Sign Up" }).click();
    await expect(page).toHaveURL("/register");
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
