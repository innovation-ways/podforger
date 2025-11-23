import { test, expect } from '@playwright/test';

/**
 * Public Header Navigation E2E Tests
 *
 * Tests public header functionality on desktop viewports
 */

test.describe('Public Header Navigation', () => {
  test.beforeEach(async ({ page }) => {
    // Set desktop viewport
    await page.setViewportSize({ width: 1280, height: 720 });
    await page.goto('/');
  });

  test('should display logo and brand name', async ({ page }) => {
    // Look for "PodForger" text in the header
    const header = page.locator('header');
    await expect(header.getByText('PodForger')).toBeVisible();
  });

  test('should display navigation links on landing page', async ({ page }) => {
    // Navigation links should be visible on landing page - use header scope
    const header = page.locator('header');
    await expect(header.getByText('Features')).toBeVisible();
    await expect(header.getByText('Explore')).toBeVisible();
    await expect(header.getByText('Pricing')).toBeVisible();
  });

  test('should display auth buttons on desktop', async ({ page }) => {
    // Desktop auth buttons should be visible
    const header = page.locator('header');
    await expect(header.getByText('Log In')).toBeVisible();
    await expect(header.getByText('Sign Up')).toBeVisible();
  });

  test('should navigate to login page when clicking Log In', async ({ page }) => {
    // Click login link in header
    const header = page.locator('header');
    await header.getByText('Log In').click();
    await expect(page).toHaveURL('/login');
  });

  test('should navigate to register page when clicking Sign Up', async ({ page }) => {
    // Click signup link in header
    const header = page.locator('header');
    await header.getByText('Sign Up').click();
    await expect(page).toHaveURL('/register');
  });

  test('should have sticky header on scroll', async ({ page }) => {
    const header = page.locator('header');
    await expect(header).toHaveClass(/sticky/);
  });

  test('should hide hamburger menu on desktop', async ({ page }) => {
    // Hamburger should not be visible on desktop
    const hamburgerButton = page.getByRole('button', { name: 'Toggle menu' });
    await expect(hamburgerButton).toBeHidden();
  });
});
