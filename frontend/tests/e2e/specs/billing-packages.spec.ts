/**
 * E2E Tests for Minute Packages (F084)
 *
 * Tests for the A La Carte minute package purchase flow
 */

import { test, expect } from '@playwright/test';
import { fixtures } from '../fixtures';

test.describe('Minute Packages - F084', () => {
  test.describe('Authenticated User', () => {
    test.beforeEach(async ({ page }) => {
      await fixtures.login(page);
    });

    test('should display package cards on billing page', async ({ page }) => {
      await page.goto('/dashboard/settings/billing');

      // Wait for packages to load
      await page.waitForLoadState('networkidle');

      // Should see all three packages
      await expect(page.getByText('30 Minutes')).toBeVisible({ timeout: 10000 });
      await expect(page.getByText('100 Minutes')).toBeVisible();
      await expect(page.getByText('250 Minutes')).toBeVisible();
    });

    test('should display package prices', async ({ page }) => {
      await page.goto('/dashboard/settings/billing');

      await page.waitForLoadState('networkidle');

      // Should see prices
      await expect(page.getByText('$15.00')).toBeVisible({ timeout: 10000 });
      await expect(page.getByText('$40.00')).toBeVisible();
      await expect(page.getByText('$87.50')).toBeVisible();
    });

    test('should show popular badge on standard package', async ({ page }) => {
      await page.goto('/dashboard/settings/billing');

      await page.waitForLoadState('networkidle');

      // Should see "Most Popular" badge
      await expect(page.getByText('Most Popular')).toBeVisible({ timeout: 10000 });
    });

    test('should show savings badges on eligible packages', async ({ page }) => {
      await page.goto('/dashboard/settings/billing');

      await page.waitForLoadState('networkidle');

      // Should see savings badges
      await expect(page.getByText('Save 20%')).toBeVisible({ timeout: 10000 });
      await expect(page.getByText('Save 30%')).toBeVisible();
    });

    test('should display per-minute pricing', async ({ page }) => {
      await page.goto('/dashboard/settings/billing');

      await page.waitForLoadState('networkidle');

      // Should see per-minute pricing
      // $15 / 30 min = 50¢
      await expect(page.getByText('50¢ per minute')).toBeVisible({ timeout: 10000 });
      // $40 / 100 min = 40¢
      await expect(page.getByText('40¢ per minute')).toBeVisible();
      // $87.50 / 250 min = 35¢
      await expect(page.getByText('35¢ per minute')).toBeVisible();
    });

    test('should have buy now buttons for each package', async ({ page }) => {
      await page.goto('/dashboard/settings/billing');

      await page.waitForLoadState('networkidle');

      // Should have buy buttons
      const buyButtons = page.getByRole('button', { name: /buy now/i });
      await expect(buyButtons).toHaveCount(3);
    });

    test('should display expiration period', async ({ page }) => {
      await page.goto('/dashboard/settings/billing');

      await page.waitForLoadState('networkidle');

      // Should see expiration info
      await expect(page.getByText('Valid for 12 months').first()).toBeVisible({ timeout: 10000 });
    });

    test('should display minutes of audio feature', async ({ page }) => {
      await page.goto('/dashboard/settings/billing');

      await page.waitForLoadState('networkidle');

      // Should see minutes features
      await expect(page.getByText('30 minutes of audio')).toBeVisible({ timeout: 10000 });
      await expect(page.getByText('100 minutes of audio')).toBeVisible();
      await expect(page.getByText('250 minutes of audio')).toBeVisible();
    });

    test('should have manage billing button', async ({ page }) => {
      await page.goto('/dashboard/settings/billing');

      await page.waitForLoadState('networkidle');

      // Should have manage billing button
      await expect(
        page.getByRole('button', { name: /manage billing/i })
      ).toBeVisible({ timeout: 10000 });
    });
  });

  test.describe('Success/Cancel Redirects', () => {
    test.beforeEach(async ({ page }) => {
      await fixtures.login(page);
    });

    test('should show success toast on successful return', async ({ page }) => {
      await page.goto('/dashboard/settings/billing?success=true');

      // Should show success message
      await expect(page.getByText(/package purchased|purchase successful|successfully/i)).toBeVisible({
        timeout: 10000,
      });
    });

    test('should show cancelled message on cancelled return', async ({ page }) => {
      await page.goto('/dashboard/settings/billing?cancelled=true');

      // Should show cancelled message
      await expect(page.getByText(/cancelled|not completed/i)).toBeVisible({
        timeout: 10000,
      });
    });
  });

  test.describe('Accessibility', () => {
    test.beforeEach(async ({ page }) => {
      await fixtures.login(page);
    });

    test('should have accessible buy buttons', async ({ page }) => {
      await page.goto('/dashboard/settings/billing');

      await page.waitForLoadState('networkidle');

      // Buy buttons should be accessible
      const buyButtons = page.getByRole('button', { name: /buy now/i });
      const count = await buyButtons.count();
      expect(count).toBe(3);

      for (let i = 0; i < count; i++) {
        const button = buyButtons.nth(i);
        await expect(button).toBeEnabled();
      }
    });

    test('should have accessible package section heading', async ({ page }) => {
      await page.goto('/dashboard/settings/billing');

      await page.waitForLoadState('networkidle');

      // Should have package section heading
      await expect(
        page.getByRole('heading', { name: /minute packages|a la carte|add minutes/i })
      ).toBeVisible({ timeout: 10000 });
    });
  });
});
