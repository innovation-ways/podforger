import { test, expect, devices } from "@playwright/test";

test.use({ ...devices["iPhone 12"] }); // 390x844

test.describe("Mobile Header Navigation", () => {

  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("should display mobile hamburger menu button on small screens", async ({ page }) => {
    const header = page.locator("header");

    // Verify hamburger button visible
    const hamburgerButton = header.getByRole("button", { name: /Toggle menu/i });
    await expect(hamburgerButton).toBeVisible();

    // Verify desktop navigation links hidden
    const desktopNav = header.locator("nav > div").nth(1);
    await expect(desktopNav).toBeHidden();
  });

  test("should open and close mobile menu when clicking hamburger button", async ({ page }) => {
    const hamburgerButton = page.getByRole("button", { name: /Toggle menu/i });

    // Initially mobile menu should not exist
    await expect(page.locator('[data-testid="mobile-menu"]')).not.toBeVisible();

    // Click hamburger to open menu
    await hamburgerButton.click();

    // Verify mobile menu visible
    const mobileMenu = page.locator('[data-testid="mobile-menu"]');
    await expect(mobileMenu).toBeVisible();

    // Verify navigation links in mobile menu
    await expect(mobileMenu.getByRole("link", { name: "Features" })).toBeVisible();
    await expect(mobileMenu.getByRole("link", { name: "Pricing" })).toBeVisible();
    await expect(mobileMenu.getByRole("link", { name: "Demo" })).toBeVisible();

    // Click hamburger again to close menu
    await hamburgerButton.click();

    // Verify mobile menu hidden
    await expect(mobileMenu).not.toBeVisible();
  });

  test("should close mobile menu when clicking a navigation link", async ({ page }) => {
    // Open mobile menu
    await page.getByRole("button", { name: /Toggle menu/i }).click();

    const mobileMenu = page.locator('[data-testid="mobile-menu"]');
    await expect(mobileMenu).toBeVisible();

    // Click "Features" link in mobile menu
    await mobileMenu.getByRole("link", { name: "Features" }).click();

    // Verify mobile menu closed
    await expect(mobileMenu).not.toBeVisible();

    // Verify scrolled to features section
    const featuresSection = page.locator("#features");
    await expect(featuresSection).toBeInViewport();
  });

  test("should display auth buttons in mobile menu", async ({ page }) => {
    // Open mobile menu
    await page.getByRole("button", { name: /Toggle menu/i }).click();

    const mobileMenu = page.locator('[data-testid="mobile-menu"]');

    // Verify auth buttons
    const loginButton = mobileMenu.getByRole("link", { name: "Log In" });
    await expect(loginButton).toBeVisible();

    const signupButton = mobileMenu.getByRole("link", { name: "Sign Up" });
    await expect(signupButton).toBeVisible();

    // Click login button
    await loginButton.click();
    await expect(page).toHaveURL("/auth/login");
  });
});
