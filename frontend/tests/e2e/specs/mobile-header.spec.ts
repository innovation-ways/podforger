import { test, expect } from '../fixtures';

/**
 * Mobile Header Navigation E2E Tests
 *
 * Tests mobile-specific navigation functionality on the public header
 */

test.describe('Mobile Header Navigation', () => {
  test.beforeEach(async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/');
  });

  test('should display mobile hamburger menu button on small screens', async ({ page }) => {
    // Find the hamburger/toggle menu button by aria-label
    const hamburgerButton = page.getByRole('button', { name: 'Toggle menu' });
    await expect(hamburgerButton).toBeVisible();

    // Desktop auth buttons should be hidden (they're in hidden md:flex div)
    const desktopLoginButton = page.locator('[data-testid="header-login-button"]');
    await expect(desktopLoginButton).toBeHidden();
  });

  test('should open and close mobile menu when clicking hamburger button', async ({ page }) => {
    // Mobile menu uses opacity transition - use aria-expanded on hamburger button
    // as the reliable indicator of menu state
    const hamburgerButton = page.getByRole('button', { name: 'Toggle menu' });
    const mobileMenu = page.locator('[data-testid="mobile-menu"]');

    // Menu container exists but is closed (aria-expanded=false)
    await expect(mobileMenu).toBeAttached();
    await expect(hamburgerButton).toHaveAttribute('aria-expanded', 'false');

    // Click hamburger to open
    await hamburgerButton.click();

    // Menu should be open (aria-expanded=true)
    await expect(hamburgerButton).toHaveAttribute('aria-expanded', 'true');

    // Click hamburger to close
    await hamburgerButton.click();

    // Menu should be closed again (aria-expanded=false)
    await expect(hamburgerButton).toHaveAttribute('aria-expanded', 'false');
  });

  test('should display auth buttons in mobile menu', async ({ page }) => {
    // Open mobile menu
    const hamburgerButton = page.getByRole('button', { name: 'Toggle menu' });
    await hamburgerButton.click();

    // Mobile menu should be visible
    const mobileMenu = page.locator('[data-testid="mobile-menu"]');
    await expect(mobileMenu).toBeVisible();

    // Auth buttons should be visible in mobile menu
    const mobileLoginButton = page.locator('[data-testid="mobile-login-button"]');
    const mobileSignupButton = page.locator('[data-testid="mobile-signup-button"]');
    await expect(mobileLoginButton).toBeVisible();
    await expect(mobileSignupButton).toBeVisible();
  });

  test('should navigate to login page from mobile menu', async ({ page }) => {
    // Open mobile menu
    const hamburgerButton = page.getByRole('button', { name: 'Toggle menu' });
    await hamburgerButton.click();

    // Click login button
    const mobileLoginButton = page.locator('[data-testid="mobile-login-button"]');
    await mobileLoginButton.click();

    // Should navigate to login page (NextAuth.js uses /auth/signin)
    await expect(page).toHaveURL(/\/(auth\/signin|login)/);
  });

  test('should navigate to register page from mobile menu', async ({ page }) => {
    // Open mobile menu
    const hamburgerButton = page.getByRole('button', { name: 'Toggle menu' });
    await hamburgerButton.click();

    // Click signup button
    const mobileSignupButton = page.locator('[data-testid="mobile-signup-button"]');
    await mobileSignupButton.click();

    // Should navigate to register page
    await expect(page).toHaveURL('/register');
  });

  test('hamburger button has correct aria-expanded state', async ({ page }) => {
    const hamburgerButton = page.getByRole('button', { name: 'Toggle menu' });

    // Initially not expanded
    await expect(hamburgerButton).toHaveAttribute('aria-expanded', 'false');

    // Click to open
    await hamburgerButton.click();

    // Should be expanded
    await expect(hamburgerButton).toHaveAttribute('aria-expanded', 'true');

    // Click to close
    await hamburgerButton.click();

    // Should not be expanded
    await expect(hamburgerButton).toHaveAttribute('aria-expanded', 'false');
  });
});
