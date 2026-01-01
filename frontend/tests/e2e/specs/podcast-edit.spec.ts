/**
 * E2E tests for Podcast Edit Page (DD-F004 Phase 7)
 * Testing podcast edit functionality using wizard
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Edit Page', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user
    const email = `podcast-edit-${Date.now()}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to podcast edit page (using mock podcast ID 1)
    await page.goto('/podcasts/1/edit');
    await page.waitForLoadState('networkidle');
  });

  test('edit page loads with existing podcast data pre-filled', async ({ page }) => {
    await page.waitForSelector('[data-testid="podcast-wizard"]');

    // Step 1 should be pre-filled with existing data
    await expect(page.locator('[data-testid="title-input"]')).toHaveValue('Tech News Daily');
    await expect(page.locator('[data-testid="description-input"]')).toHaveValue(
      'Your daily dose of technology news and AI updates'
    );
    await expect(page.locator('[data-testid="language-select"]')).toHaveValue('en');

    // Cover image preview should show existing image
    const coverPreview = page.locator('[data-testid="cover-image-preview"]');
    await expect(coverPreview).toBeVisible();
  });

  test('wizard shows same 5 steps as create flow', async ({ page }) => {
    await page.waitForSelector('[data-testid="wizard-progress"]');

    // Should show 5 steps
    const steps = page.locator('[data-testid="wizard-step"]');
    await expect(steps).toHaveCount(5);

    // Step names should match create wizard
    await expect(steps.nth(0)).toContainText('Basic Info');
    await expect(steps.nth(1)).toContainText('Episode Config');
    await expect(steps.nth(2)).toContainText('Casters');
    await expect(steps.nth(3)).toContainText('Content Areas');
    await expect(steps.nth(4)).toContainText('Review');
  });

  test('can modify title and save', async ({ page }) => {
    await page.waitForSelector('[data-testid="title-input"]');

    // Change title
    const titleInput = page.locator('[data-testid="title-input"]');
    await titleInput.clear();
    await titleInput.fill('Tech News Daily - Updated');

    // Navigate through wizard to review step
    await page.click('[data-testid="next-button"]'); // Step 2
    await page.click('[data-testid="next-button"]'); // Step 3
    await page.click('[data-testid="next-button"]'); // Step 4
    await page.click('[data-testid="next-button"]'); // Step 5

    // Review step should show updated title
    await expect(page.locator('[data-testid="review-title"]')).toContainText('Tech News Daily - Updated');

    // Submit button should say "Update Podcast"
    await expect(page.locator('[data-testid="submit-button"]')).toHaveText('Update Podcast');

    // Click update
    await page.click('[data-testid="submit-button"]');

    // Should show success toast
    await expect(page.locator('.sonner-toast')).toContainText('Podcast updated successfully');

    // Should redirect to detail page
    await expect(page).toHaveURL('/podcasts/1');
  });

  test('can modify episode configuration', async ({ page }) => {
    await page.waitForSelector('[data-testid="podcast-wizard"]');

    // Go to step 2 (Episode Config)
    await page.click('[data-testid="next-button"]');

    // Current duration should be 20 minutes
    await expect(page.locator('[data-testid="duration-select"]')).toHaveValue('20');

    // Change duration to 30 minutes
    await page.selectOption('[data-testid="duration-select"]', '30');

    // Navigate to review
    await page.click('[data-testid="next-button"]'); // Step 3
    await page.click('[data-testid="next-button"]'); // Step 4
    await page.click('[data-testid="next-button"]'); // Step 5

    // Review should show updated duration
    await expect(page.locator('[data-testid="review-duration"]')).toContainText('30 minutes');
  });

  test('can modify casters selection', async ({ page }) => {
    await page.waitForSelector('[data-testid="podcast-wizard"]');

    // Navigate to step 3 (Casters)
    await page.click('[data-testid="next-button"]'); // Step 2
    await page.click('[data-testid="next-button"]'); // Step 3

    // Host should be pre-selected (Alex Thompson)
    const hostCard = page.locator('[data-testid="caster-card-1"]');
    await expect(hostCard).toHaveAttribute('data-selected', 'true');

    // Change host to Sarah Martinez (ID 2)
    await page.click('[data-testid="caster-card-2"]');
    await page.click('[data-testid="set-as-host-button"]');

    // Navigate to review
    await page.click('[data-testid="next-button"]'); // Step 4
    await page.click('[data-testid="next-button"]'); // Step 5

    // Review should show updated host
    await expect(page.locator('[data-testid="review-host"]')).toContainText('Sarah Martinez');
  });

  test('can modify content areas selection', async ({ page }) => {
    await page.waitForSelector('[data-testid="podcast-wizard"]');

    // Navigate to step 4 (Content Areas)
    await page.click('[data-testid="next-button"]'); // Step 2
    await page.click('[data-testid="next-button"]'); // Step 3
    await page.click('[data-testid="next-button"]'); // Step 4

    // Current selection should be Tech & AI (1) and Finance (2)
    await expect(page.locator('[data-testid="content-area-1"]')).toHaveAttribute('data-selected', 'true');
    await expect(page.locator('[data-testid="content-area-2"]')).toHaveAttribute('data-selected', 'true');

    // Add Gardening (3)
    await page.click('[data-testid="content-area-3"]');

    // Should now have 3 selected
    const selectedCount = page.locator('[data-testid="selected-count"]');
    await expect(selectedCount).toContainText('3 of 5');

    // Navigate to review
    await page.click('[data-testid="next-button"]'); // Step 5

    // Review should show all 3 content areas
    const reviewContentAreas = page.locator('[data-testid="review-content-area"]');
    await expect(reviewContentAreas).toHaveCount(3);
  });

  test('form validation still works in edit mode', async ({ page }) => {
    await page.waitForSelector('[data-testid="title-input"]');

    // Clear required field (title)
    const titleInput = page.locator('[data-testid="title-input"]');
    await titleInput.clear();

    // Try to go to next step
    await page.click('[data-testid="next-button"]');

    // Should show validation error
    await expect(page.locator('[data-testid="title-error"]')).toBeVisible();
    await expect(page.locator('[data-testid="title-error"]')).toContainText('required');

    // Should stay on step 1
    await expect(page.locator('[data-testid="current-step"]')).toHaveText('1');
  });

  test('Update Podcast button instead of Create', async ({ page }) => {
    await page.waitForSelector('[data-testid="podcast-wizard"]');

    // Navigate to review step
    await page.click('[data-testid="next-button"]'); // Step 2
    await page.click('[data-testid="next-button"]'); // Step 3
    await page.click('[data-testid="next-button"]'); // Step 4
    await page.click('[data-testid="next-button"]'); // Step 5

    // Button should say "Update Podcast" not "Create Podcast"
    const submitButton = page.locator('[data-testid="submit-button"]');
    await expect(submitButton).toHaveText('Update Podcast');
    await expect(submitButton).not.toHaveText('Create Podcast');
  });

  test('success redirect back to detail page', async ({ page }) => {
    await page.waitForSelector('[data-testid="podcast-wizard"]');

    // Make a small change
    const titleInput = page.locator('[data-testid="title-input"]');
    await titleInput.clear();
    await titleInput.fill('Updated Title');

    // Navigate to review and submit
    await page.click('[data-testid="next-button"]'); // Step 2
    await page.click('[data-testid="next-button"]'); // Step 3
    await page.click('[data-testid="next-button"]'); // Step 4
    await page.click('[data-testid="next-button"]'); // Step 5
    await page.click('[data-testid="submit-button"]');

    // Should redirect to detail page (not list page)
    await expect(page).toHaveURL('/podcasts/1');

    // Detail page should show updated title
    await expect(page.locator('[data-testid="podcast-title"]')).toContainText('Updated Title');
  });

  test('cancel returns to detail page without saving', async ({ page }) => {
    await page.waitForSelector('[data-testid="podcast-wizard"]');

    // Make a change
    const titleInput = page.locator('[data-testid="title-input"]');
    const originalTitle = await titleInput.inputValue();
    await titleInput.clear();
    await titleInput.fill('Changed Title');

    // Click cancel button
    await page.click('[data-testid="cancel-button"]');

    // Should redirect to detail page
    await expect(page).toHaveURL('/podcasts/1');

    // Title should NOT be changed (original value preserved)
    await expect(page.locator('[data-testid="podcast-title"]')).toContainText('Tech News Daily');
  });

  test('error handling on update failure', async ({ page }) => {
    // Intercept API call to simulate error
    await page.route('**/api/v1/f004/podcasts/1', route => {
      route.fulfill({
        status: 500,
        body: JSON.stringify({ error: 'Internal server error' }),
      });
    });

    await page.waitForSelector('[data-testid="podcast-wizard"]');

    // Navigate to review and submit
    await page.click('[data-testid="next-button"]'); // Step 2
    await page.click('[data-testid="next-button"]'); // Step 3
    await page.click('[data-testid="next-button"]'); // Step 4
    await page.click('[data-testid="next-button"]'); // Step 5
    await page.click('[data-testid="submit-button"]');

    // Should show error toast
    await expect(page.locator('.sonner-toast')).toContainText('Failed to update podcast');

    // Should stay on review step
    await expect(page.locator('[data-testid="current-step"]')).toHaveText('5');
  });

  test('loading state while fetching existing podcast data', async ({ page }) => {
    // Intercept API call to delay response
    await page.route('**/api/v1/f004/podcasts/1', async route => {
      await new Promise(resolve => setTimeout(resolve, 2000));
      await route.continue();
    });

    await page.goto('/podcasts/1/edit');

    // Should show loading skeleton while fetching
    await expect(page.locator('[data-testid="wizard-skeleton"]')).toBeVisible();
  });

  test('handles non-existent podcast gracefully', async ({ page }) => {
    await page.goto('/podcasts/99999/edit');

    // Should show error message
    await expect(page.locator('[data-testid="error-message"]')).toBeVisible();
    await expect(page.locator('[data-testid="error-message"]')).toContainText('Podcast not found');

    // Should offer navigation back to list
    const backButton = page.locator('[data-testid="back-to-list-button"]');
    await expect(backButton).toBeVisible();
  });

  test('can edit from review step using Edit buttons', async ({ page }) => {
    await page.waitForSelector('[data-testid="podcast-wizard"]');

    // Navigate directly to review step
    await page.click('[data-testid="next-button"]'); // Step 2
    await page.click('[data-testid="next-button"]'); // Step 3
    await page.click('[data-testid="next-button"]'); // Step 4
    await page.click('[data-testid="next-button"]'); // Step 5

    // Click "Edit" button for Step 1
    await page.click('[data-testid="edit-step-1-button"]');

    // Should navigate back to Step 1
    await expect(page.locator('[data-testid="current-step"]')).toHaveText('1');

    // Form data should be preserved
    await expect(page.locator('[data-testid="title-input"]')).toHaveValue('Tech News Daily');
  });

  test('preserves changes when navigating between steps', async ({ page }) => {
    await page.waitForSelector('[data-testid="title-input"]');

    // Make changes in Step 1
    const titleInput = page.locator('[data-testid="title-input"]');
    await titleInput.clear();
    await titleInput.fill('Modified Title');

    // Go to Step 2
    await page.click('[data-testid="next-button"]');

    // Go back to Step 1
    await page.click('[data-testid="back-button"]');

    // Changes should be preserved
    await expect(page.locator('[data-testid="title-input"]')).toHaveValue('Modified Title');
  });

  test('is responsive on mobile', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/podcasts/1/edit');
    await page.waitForSelector('[data-testid="podcast-wizard"]');

    // Wizard should be responsive
    await expect(page.locator('[data-testid="wizard-progress"]')).toBeVisible();

    // Form fields should be full width
    const titleInput = page.locator('[data-testid="title-input"]');
    const inputWidth = await titleInput.boundingBox();
    expect(inputWidth!.width).toBeGreaterThan(300); // Should span most of mobile width
  });

  test('supports dark mode', async ({ page }) => {
    // Enable dark mode
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.goto('/podcasts/1/edit');
    await page.waitForSelector('[data-testid="podcast-wizard"]');

    // Elements should have dark mode styles
    const wizard = page.locator('[data-testid="podcast-wizard"]');
    await expect(wizard).toBeVisible();

    // Background should be dark
    const background = await wizard.evaluate(el => window.getComputedStyle(el).backgroundColor);
    expect(background).not.toBe('rgb(255, 255, 255)'); // Not pure white
  });
});
