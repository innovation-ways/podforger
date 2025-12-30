/**
 * E2E tests for Content Segment Validation (News/Topics)
 *
 * Tests the requirement that at least one content segment (News or Topics)
 * must be enabled for podcast generation.
 */

import { test, expect } from '@playwright/test';

test.describe('Content Segment Validation', () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await page.goto('/auth/signin');
    await page.getByRole('textbox', { name: 'Email address' }).fill('sergio.gaspar@innovation-ways.com');
    await page.getByRole('textbox', { name: 'Password' }).fill('Jobe.4ever.123');
    await page.getByRole('button', { name: 'Sign in' }).click();

    // Wait for dashboard
    await page.waitForURL('/dashboard');

    // Navigate to podcast creation
    await page.goto('/podcasts/new');

    // Fill Step 1 and proceed to Step 2
    await page.getByTestId('title-input').fill('Content Segment Test Podcast');
    await page.getByTestId('description-input').fill('Testing content segment validation');
    await page.getByTestId('wizard-next-button').click();

    // Wait for Step 2 to load
    await expect(page.getByText('Step 2 of 5: Episode Configuration')).toBeVisible();
  });

  test('News and Topics toggles should be enabled (not disabled)', async ({ page }) => {
    // Both toggles should be clickable (not disabled)
    const newsToggle = page.getByTestId('segment-toggle-news');
    const topicsToggle = page.getByTestId('segment-toggle-topics');

    await expect(newsToggle).toBeEnabled();
    await expect(topicsToggle).toBeEnabled();
  });

  test('News and Topics should show Content badge', async ({ page }) => {
    // Both segments should show "Content" badge
    const contentBadges = page.locator('text=Content');
    await expect(contentBadges).toHaveCount(2);
  });

  test('should allow disabling Topics when News is enabled', async ({ page }) => {
    // Initial state: both News and Topics are enabled
    const topicsToggle = page.getByTestId('segment-toggle-topics');

    // Click to disable Topics
    await topicsToggle.click();

    // Verify Topics is now disabled (switch should be unchecked)
    await expect(topicsToggle).not.toBeChecked();

    // Total duration should have decreased (Topics was 12 min)
    await expect(page.getByText('11 min')).toBeVisible();
  });

  test('should show toast when trying to disable last content segment (Topics only)', async ({ page }) => {
    const newsToggle = page.getByTestId('segment-toggle-news');
    const topicsToggle = page.getByTestId('segment-toggle-topics');

    // First disable News (should work since Topics is still enabled)
    await newsToggle.click();
    await expect(newsToggle).not.toBeChecked();

    // Now try to disable Topics - should show toast and prevent toggle
    await topicsToggle.click();

    // Toast should appear with the validation message
    await expect(page.getByText('At least one content segment required')).toBeVisible();
    await expect(page.getByText('Your podcast must have either News or Topics enabled to generate content.')).toBeVisible();

    // Topics should still be checked (toggle prevented)
    await expect(topicsToggle).toBeChecked();
  });

  test('should show toast when trying to disable last content segment (News only)', async ({ page }) => {
    const newsToggle = page.getByTestId('segment-toggle-news');
    const topicsToggle = page.getByTestId('segment-toggle-topics');

    // First disable Topics (should work since News is still enabled)
    await topicsToggle.click();
    await expect(topicsToggle).not.toBeChecked();

    // Now try to disable News - should show toast and prevent toggle
    await newsToggle.click();

    // Toast should appear with the validation message
    await expect(page.getByText('At least one content segment required')).toBeVisible();
    await expect(page.getByText('Your podcast must have either News or Topics enabled to generate content.')).toBeVisible();

    // News should still be checked (toggle prevented)
    await expect(newsToggle).toBeChecked();
  });

  test('should allow re-enabling a disabled content segment', async ({ page }) => {
    const topicsToggle = page.getByTestId('segment-toggle-topics');

    // Disable Topics first
    await topicsToggle.click();
    await expect(topicsToggle).not.toBeChecked();

    // Re-enable Topics
    await topicsToggle.click();
    await expect(topicsToggle).toBeChecked();

    // Duration should be back to 23 min
    await expect(page.getByText('23 min')).toBeVisible();
  });

  test('should allow podcast with only News segment', async ({ page }) => {
    const topicsToggle = page.getByTestId('segment-toggle-topics');

    // Disable Topics
    await topicsToggle.click();
    await expect(topicsToggle).not.toBeChecked();

    // Should be able to proceed to next step with only News
    await page.getByTestId('wizard-next-button').click();

    // Should now be on Step 3
    await expect(page.getByText('Step 3 of 5')).toBeVisible();
  });

  test('should allow podcast with only Topics segment', async ({ page }) => {
    const newsToggle = page.getByTestId('segment-toggle-news');

    // Disable News
    await newsToggle.click();
    await expect(newsToggle).not.toBeChecked();

    // Should be able to proceed to next step with only Topics
    await page.getByTestId('wizard-next-button').click();

    // Should now be on Step 3
    await expect(page.getByText('Step 3 of 5')).toBeVisible();
  });
});
